from __future__ import annotations

from dataclasses import asdict, dataclass
from io import BytesIO
import math
import pickle
import time
from typing import Iterable

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.preprocessing import StandardScaler

from .data import UNKNOWN_LABEL
from .features import FEATURE_COLUMNS


CLASS_ORDER = ["NORMAL", "DOS", "FUZZY", "SPOOFING", "REPLAY", "TIMING", UNKNOWN_LABEL]


@dataclass(frozen=True)
class DetectionResult:
    prediction: str
    known_prediction: str
    confidence: float
    anomaly_score: float
    anomaly_threshold: float
    severity: float
    reasons: tuple[str, ...]
    novelty_score: float = 0.0

    def to_dict(self) -> dict[str, object]:
        output = asdict(self)
        output["reasons"] = list(self.reasons)
        return output


class HybridCANDetector:
    """Known-attack classifier plus one-class detector for novel behavior."""

    _SEVERITY_BASE = {
        "NORMAL": 0.0,
        "DOS": 0.95,
        "FUZZY": 0.85,
        "SPOOFING": 0.78,
        "REPLAY": 0.70,
        "TIMING": 0.68,
        UNKNOWN_LABEL: 0.82,
    }

    _REASON_TEXT = {
        "global_delta": "global message timing is abnormal",
        "id_delta": "this CAN ID arrived outside its normal period",
        "global_rate": "overall bus message rate is abnormal",
        "id_rate": "this CAN ID is appearing too frequently",
        "id_share": "one CAN ID dominates the recent traffic window",
        "payload_entropy": "payload randomness differs from normal traffic",
        "payload_delta_mean": "payload changed too sharply",
        "payload_delta_max": "at least one signal byte jumped sharply",
        "changed_bytes": "too many signal bytes changed together",
        "repeat_ratio": "payload repetition suggests replay or flooding",
        "payload_mean": "payload level is outside the normal range",
        "payload_std": "payload variation is outside the normal range",
    }

    def __init__(self, random_state: int = 42) -> None:
        self.random_state = random_state
        self.classifier = RandomForestClassifier(
            n_estimators=120,
            max_depth=16,
            min_samples_leaf=2,
            class_weight="balanced_subsample",
            n_jobs=-1,
            random_state=random_state,
        )
        self.scaler = StandardScaler()
        self.anomaly_model = IsolationForest(
            n_estimators=100,
            max_samples="auto",
            contamination="auto",
            n_jobs=-1,
            random_state=random_state,
        )
        self.anomaly_threshold = 0.0
        self.anomaly_scale = 0.05
        self.normal_mean = pd.Series(dtype=float)
        self.normal_std = pd.Series(dtype=float)
        self.normal_id_profiles: dict[int, tuple[pd.Series, pd.Series, float]] = {}
        self.class_profiles: dict[str, tuple[pd.Series, pd.Series, float]] = {}
        self._fitted = False

    @staticmethod
    def _select_features(frame: pd.DataFrame) -> pd.DataFrame:
        missing = [column for column in FEATURE_COLUMNS if column not in frame.columns]
        if missing:
            raise ValueError(f"Missing feature columns: {missing}")
        return frame[FEATURE_COLUMNS].astype(float)

    def fit(self, features: pd.DataFrame, labels: pd.Series) -> "HybridCANDetector":
        x = self._select_features(features)
        y = labels.astype(str).str.upper()
        known_mask = y != UNKNOWN_LABEL
        normal_mask = y == "NORMAL"
        if not normal_mask.any():
            raise ValueError("At least one NORMAL sample is required.")

        self.classifier.fit(x.loc[known_mask], y.loc[known_mask])
        normal_x = x.loc[normal_mask]
        scaled_normal = self.scaler.fit_transform(normal_x)
        self.anomaly_model.fit(scaled_normal)

        normal_scores = -self.anomaly_model.decision_function(scaled_normal)
        # A conservative 99.5th-percentile cutoff limits nuisance alerts while
        # the per-ID profiles retain sensitivity to slow, signal-specific drift.
        self.anomaly_threshold = float(np.quantile(normal_scores, 0.995))
        self.anomaly_scale = max(float(np.std(normal_scores)), 0.01)
        self.normal_mean = normal_x.mean()
        self.normal_std = normal_x.std().replace(0.0, 1e-6).fillna(1e-6)

        # A global one-class detector can miss a value that is plausible
        # somewhere on the bus but implausible for one specific CAN ID. Compact
        # ID-conditional and class-conditional profiles close that gap without
        # adding another heavy model.
        profile_features = [column for column in FEATURE_COLUMNS if column != "can_id_norm"]
        global_profile_std = x[profile_features].std()
        id_keys = (normal_x["can_id_norm"] * 0x7FF).round().astype(int)
        self.normal_id_profiles = {}
        for can_id, group in normal_x.groupby(id_keys):
            self.normal_id_profiles[int(can_id)] = self._build_profile(
                group,
                profile_features,
                global_profile_std,
                quantile=0.99,
                margin=0.50,
            )

        global_class_std = x.std()
        self.class_profiles = {}
        for class_name in sorted(y.loc[known_mask].unique()):
            group = x.loc[y == class_name]
            self.class_profiles[str(class_name)] = self._build_profile(
                group,
                FEATURE_COLUMNS,
                global_class_std,
                quantile=0.995,
                margin=0.75,
            )
        self._fitted = True
        return self

    @staticmethod
    def _build_profile(
        group: pd.DataFrame,
        columns: list[str],
        global_std: pd.Series,
        *,
        quantile: float,
        margin: float,
    ) -> tuple[pd.Series, pd.Series, float]:
        mean = group[columns].mean()
        local_std = group[columns].std()
        scale = pd.Series(
            np.maximum(local_std.to_numpy(), global_std[columns].to_numpy() * 0.05),
            index=columns,
        ).clip(lower=0.002)
        distances = np.sqrt((((group[columns] - mean) / scale) ** 2).mean(axis=1))
        threshold = float(np.quantile(distances, quantile) + margin)
        return mean, scale, threshold

    @staticmethod
    def _profile_ratio(
        row: pd.Series,
        profile: tuple[pd.Series, pd.Series, float],
    ) -> float:
        mean, scale, threshold = profile
        distance = float(np.sqrt((((row[mean.index] - mean) / scale) ** 2).mean()))
        return distance / max(threshold, 1e-6)

    def _assert_fitted(self) -> None:
        if not self._fitted:
            raise RuntimeError("Detector has not been fitted.")

    def _reason_codes(self, row: pd.Series, limit: int = 3) -> tuple[str, ...]:
        z_scores = ((row - self.normal_mean) / self.normal_std).abs()
        candidates = [
            (float(z_scores.get(feature, 0.0)), text)
            for feature, text in self._REASON_TEXT.items()
        ]
        candidates.sort(reverse=True, key=lambda item: item[0])
        reasons = [f"{text} (z={score:.1f})" for score, text in candidates if score >= 2.5]
        return tuple(reasons[:limit] or ["combined feature pattern differs from learned normal traffic"])

    def _severity(self, prediction: str, confidence: float, anomaly_score: float) -> float:
        if prediction == "NORMAL":
            return 0.0
        distance = (anomaly_score - self.anomaly_threshold) / self.anomaly_scale
        anomaly_component = 1.0 / (1.0 + math.exp(-float(np.clip(distance, -20, 20))))
        base = self._SEVERITY_BASE.get(prediction, 0.75)
        return float(np.clip(0.65 * base + 0.25 * confidence + 0.10 * anomaly_component, 0, 1))

    def predict_batch(self, features: pd.DataFrame) -> list[DetectionResult]:
        self._assert_fitted()
        x = self._select_features(features)
        probabilities = self.classifier.predict_proba(x)
        best_indices = probabilities.argmax(axis=1)
        known_predictions = self.classifier.classes_[best_indices]
        confidences = probabilities[np.arange(len(x)), best_indices]
        anomaly_scores = -self.anomaly_model.decision_function(self.scaler.transform(x))

        results: list[DetectionResult] = []
        for position, (_, row) in enumerate(x.iterrows()):
            known_prediction = str(known_predictions[position])
            confidence = float(confidences[position])
            anomaly_score = float(anomaly_scores[position])
            is_anomalous = anomaly_score > self.anomaly_threshold
            prediction = known_prediction
            global_novelty = 1.0 + (
                (anomaly_score - self.anomaly_threshold) / max(self.anomaly_scale, 1e-6)
            )
            can_id = int(round(float(row["can_id_norm"]) * 0x7FF))
            id_profile = self.normal_id_profiles.get(can_id)
            id_novelty = self._profile_ratio(row, id_profile) if id_profile else float("inf")
            class_profile = self.class_profiles[known_prediction]
            class_novelty = self._profile_ratio(row, class_profile)

            rejected_by_global = is_anomalous and (
                known_prediction == "NORMAL" or confidence < 0.58
            )
            rejected_by_id = known_prediction == "NORMAL" and id_novelty > 1.0
            rejected_by_class = known_prediction != "NORMAL" and class_novelty > 1.0
            if rejected_by_global or rejected_by_id or rejected_by_class:
                prediction = UNKNOWN_LABEL
            novelty_score = max(
                global_novelty,
                id_novelty if known_prediction == "NORMAL" else class_novelty,
            )

            reasons = () if prediction == "NORMAL" else self._reason_codes(row)
            results.append(
                DetectionResult(
                    prediction=prediction,
                    known_prediction=known_prediction,
                    confidence=confidence,
                    anomaly_score=anomaly_score,
                    anomaly_threshold=self.anomaly_threshold,
                    severity=self._severity(prediction, confidence, anomaly_score),
                    reasons=reasons,
                    novelty_score=float(novelty_score),
                )
            )
        return results

    def predict_one(self, features: pd.Series | dict[str, float]) -> DetectionResult:
        row = pd.DataFrame([features], columns=FEATURE_COLUMNS)
        return self.predict_batch(row)[0]

    def evaluate(self, features: pd.DataFrame, labels: pd.Series) -> dict[str, object]:
        self._assert_fitted()
        y_true = labels.astype(str).str.upper().tolist()
        start = time.perf_counter()
        results = self.predict_batch(features)
        elapsed = time.perf_counter() - start
        y_pred = [result.prediction for result in results]

        present_labels = [label for label in CLASS_ORDER if label in set(y_true) | set(y_pred)]
        report = classification_report(
            y_true,
            y_pred,
            labels=present_labels,
            output_dict=True,
            zero_division=0,
        )
        matrix = confusion_matrix(y_true, y_pred, labels=present_labels)
        normal_positions = [index for index, value in enumerate(y_true) if value == "NORMAL"]
        false_positives = sum(y_pred[index] != "NORMAL" for index in normal_positions)
        fpr = false_positives / max(len(normal_positions), 1)

        return {
            "labels": present_labels,
            "confusion_matrix": matrix.tolist(),
            "classification_report": report,
            "accuracy": float(np.mean(np.asarray(y_true) == np.asarray(y_pred))),
            "macro_f1": float(report["macro avg"]["f1-score"]),
            "weighted_f1": float(report["weighted avg"]["f1-score"]),
            "false_positive_rate": float(fpr),
            "mean_batch_latency_ms": float(elapsed * 1000 / max(len(features), 1)),
            "samples": int(len(features)),
            "unknown_recall": float(report.get(UNKNOWN_LABEL, {}).get("recall", 0.0)),
            "predictions": y_pred,
        }

    def feature_importance(self) -> pd.Series:
        self._assert_fitted()
        return pd.Series(
            self.classifier.feature_importances_,
            index=FEATURE_COLUMNS,
            name="importance",
        ).sort_values(ascending=False)

    def approximate_size_kb(self) -> float:
        self._assert_fitted()
        buffer = BytesIO()
        pickle.dump(self, buffer, protocol=pickle.HIGHEST_PROTOCOL)
        return len(buffer.getvalue()) / 1024.0
