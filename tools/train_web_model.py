from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "web3d"
SEED = 20260728

FEATURE_NAMES = [
    "speed_residual_kmh",
    "steer_residual_rad",
    "brake_drop_ratio",
    "gps_residual_m",
    "lidar_residual_m",
    "soc_residual_pct",
    "message_rate_z",
    "repetition_ratio",
    "bus_load",
    "cross_sensor_score",
]

CLASSES = [
    "NORMAL",
    "SPEED_SPOOF",
    "STEERING_INJECTION",
    "BRAKE_DOS",
    "GPS_SPOOF",
    "LIDAR_PHANTOM",
    "BMS_FDIA",
    "COORDINATED",
]


def _normal_features(rng: np.random.Generator, count: int) -> np.ndarray:
    speed = np.abs(rng.normal(0.28, 0.22, count))
    steer = np.abs(rng.normal(0.008, 0.007, count))
    brake = np.clip(rng.beta(1.0, 55.0, count), 0.0, 0.12)
    gps = np.abs(rng.normal(0.045, 0.035, count))
    lidar = np.abs(rng.normal(0.22, 0.18, count))
    soc = np.abs(rng.normal(0.16, 0.12, count))
    rate = np.abs(rng.normal(0.22, 0.20, count))
    repeat = np.clip(rng.beta(1.1, 28.0, count), 0.0, 0.18)
    load = np.clip(rng.normal(0.29, 0.045, count), 0.12, 0.48)
    cross = (
        0.025 * speed
        + 2.8 * steer
        + 0.8 * brake
        + 0.5 * gps
        + 0.04 * lidar
        + 0.035 * soc
        + 0.1 * rate
        + rng.normal(0.03, 0.02, count)
    )
    return np.column_stack(
        [speed, steer, brake, gps, lidar, soc, rate, repeat, load, cross]
    )


def _attack_features(
    rng: np.random.Generator,
    label: str,
    count: int,
) -> np.ndarray:
    x = _normal_features(rng, count)
    if label == "SPEED_SPOOF":
        x[:, 0] = rng.uniform(16.0, 42.0, count)
        x[:, 6] = rng.uniform(1.0, 3.8, count)
        x[:, 8] = rng.uniform(0.36, 0.66, count)
    elif label == "STEERING_INJECTION":
        x[:, 1] = rng.uniform(0.14, 0.48, count)
        x[:, 3] = rng.uniform(0.45, 2.4, count)
        x[:, 6] = rng.uniform(0.8, 2.8, count)
    elif label == "BRAKE_DOS":
        x[:, 2] = rng.uniform(0.76, 1.0, count)
        x[:, 6] = rng.uniform(3.2, 7.5, count)
        x[:, 7] = rng.uniform(0.45, 0.94, count)
        x[:, 8] = rng.uniform(0.66, 0.98, count)
    elif label == "GPS_SPOOF":
        x[:, 3] = rng.uniform(1.35, 4.8, count)
        x[:, 1] = rng.uniform(0.025, 0.13, count)
        x[:, 6] = rng.uniform(0.7, 2.2, count)
    elif label == "LIDAR_PHANTOM":
        x[:, 4] = rng.uniform(9.0, 46.0, count)
        x[:, 6] = rng.uniform(1.1, 3.9, count)
        x[:, 7] = rng.uniform(0.12, 0.52, count)
    elif label == "BMS_FDIA":
        x[:, 5] = rng.uniform(14.0, 62.0, count)
        x[:, 6] = rng.uniform(0.5, 2.0, count)
    elif label == "COORDINATED":
        x[:, 0] = rng.uniform(18.0, 48.0, count)
        x[:, 1] = rng.uniform(0.16, 0.52, count)
        x[:, 2] = rng.uniform(0.72, 1.0, count)
        x[:, 3] = rng.uniform(1.2, 5.2, count)
        x[:, 4] = rng.uniform(7.0, 42.0, count)
        x[:, 5] = rng.uniform(10.0, 55.0, count)
        x[:, 6] = rng.uniform(4.0, 9.0, count)
        x[:, 7] = rng.uniform(0.5, 0.98, count)
        x[:, 8] = rng.uniform(0.72, 1.0, count)

    x[:, 9] = (
        0.025 * x[:, 0]
        + 2.8 * x[:, 1]
        + 0.8 * x[:, 2]
        + 0.5 * x[:, 3]
        + 0.04 * x[:, 4]
        + 0.035 * x[:, 5]
        + 0.1 * x[:, 6]
        + rng.normal(0.04, 0.025, count)
    )
    return x


def _build_dataset(
    rng: np.random.Generator,
    per_class: int = 900,
) -> tuple[np.ndarray, np.ndarray]:
    samples: list[np.ndarray] = []
    labels: list[np.ndarray] = []
    for label in CLASSES:
        frame = (
            _normal_features(rng, per_class)
            if label == "NORMAL"
            else _attack_features(rng, label, per_class)
        )
        samples.append(frame)
        labels.append(np.full(per_class, label, dtype=object))
    return np.vstack(samples), np.concatenate(labels)


def _tree_payload(estimator) -> dict[str, object]:
    tree = estimator.tree_
    values = tree.value[:, 0, :]
    totals = values.sum(axis=1, keepdims=True)
    probabilities = np.divide(
        values,
        totals,
        out=np.zeros_like(values, dtype=float),
        where=totals != 0,
    )
    return {
        "left": tree.children_left.tolist(),
        "right": tree.children_right.tolist(),
        "feature": tree.feature.tolist(),
        "threshold": np.round(tree.threshold, 7).tolist(),
        "probability": np.round(probabilities, 7).tolist(),
    }


def _isolation_tree_payload(estimator) -> dict[str, object]:
    tree = estimator.tree_
    return {
        "left": tree.children_left.tolist(),
        "right": tree.children_right.tolist(),
        "feature": tree.feature.tolist(),
        "threshold": np.round(tree.threshold, 7).tolist(),
        "samples": tree.n_node_samples.tolist(),
    }


def _average_path_length(sample_count: int) -> float:
    if sample_count <= 1:
        return 0.0
    if sample_count == 2:
        return 1.0
    return 2.0 * (math.log(sample_count - 1.0) + 0.5772156649) - (
        2.0 * (sample_count - 1.0) / sample_count
    )


def _isolation_path_score(model: IsolationForest, row: np.ndarray) -> float:
    total = 0.0
    for estimator in model.estimators_:
        tree = estimator.tree_
        node = 0
        depth = 0
        while tree.children_left[node] != tree.children_right[node]:
            feature = tree.feature[node]
            if row[feature] <= tree.threshold[node]:
                node = tree.children_left[node]
            else:
                node = tree.children_right[node]
            depth += 1
        total += depth + _average_path_length(int(tree.n_node_samples[node]))
    average = total / len(model.estimators_)
    return 2.0 ** (-average / _average_path_length(int(model.max_samples_)))


def main() -> None:
    rng = np.random.default_rng(SEED)
    x, y = _build_dataset(rng)
    x_train, x_test, y_train, y_test = train_test_split(
        x,
        y,
        test_size=0.25,
        random_state=SEED,
        stratify=y,
    )

    classifier = RandomForestClassifier(
        n_estimators=36,
        max_depth=6,
        min_samples_leaf=4,
        class_weight="balanced_subsample",
        random_state=SEED,
        n_jobs=-1,
    )
    classifier.fit(x_train, y_train)
    predictions = classifier.predict(x_test)

    normal_train = x_train[y_train == "NORMAL"]
    anomaly = IsolationForest(
        n_estimators=28,
        max_samples=min(128, len(normal_train)),
        contamination=0.015,
        random_state=SEED,
        n_jobs=-1,
    )
    anomaly.fit(normal_train)

    normal_scores = np.array(
        [_isolation_path_score(anomaly, row) for row in normal_train]
    )
    anomaly_threshold = float(np.quantile(normal_scores, 0.985))

    model = {
        "version": 1,
        "seed": SEED,
        "features": FEATURE_NAMES,
        "classes": classifier.classes_.tolist(),
        "rf": {
            "trees": [_tree_payload(tree) for tree in classifier.estimators_],
        },
        "isolation": {
            "maxSamples": int(anomaly.max_samples_),
            "threshold": round(anomaly_threshold, 7),
            "trees": [
                _isolation_tree_payload(tree) for tree in anomaly.estimators_
            ],
        },
    }

    report = classification_report(
        y_test,
        predictions,
        labels=classifier.classes_,
        output_dict=True,
        zero_division=0,
    )
    metrics = {
        "dataset": "Deterministic synthetic digital-twin feature set",
        "seed": SEED,
        "train_rows": int(len(x_train)),
        "test_rows": int(len(x_test)),
        "accuracy": float(accuracy_score(y_test, predictions)),
        "macro_f1": float(report["macro avg"]["f1-score"]),
        "classes": classifier.classes_.tolist(),
        "confusion_matrix": confusion_matrix(
            y_test,
            predictions,
            labels=classifier.classes_,
        ).tolist(),
        "rf_trees": len(classifier.estimators_),
        "isolation_trees": len(anomaly.estimators_),
        "isolation_threshold": anomaly_threshold,
        "limitations": (
            "Synthetic laboratory model. Results are not evidence of real-vehicle safety."
        ),
    }

    OUTPUT.mkdir(parents=True, exist_ok=True)
    model_json = json.dumps(model, separators=(",", ":"), ensure_ascii=True)
    (OUTPUT / "model-data.js").write_text(
        "window.CYBERTWIN_MODEL=" + model_json + ";\n",
        encoding="utf-8",
    )
    (OUTPUT / "model_metrics.json").write_text(
        json.dumps(metrics, indent=2),
        encoding="utf-8",
    )
    print(
        f"Exported {len(classifier.estimators_)} RF trees and "
        f"{len(anomaly.estimators_)} isolation trees; "
        f"test accuracy={metrics['accuracy']:.4f}, "
        f"macro-F1={metrics['macro_f1']:.4f}."
    )


if __name__ == "__main__":
    main()
