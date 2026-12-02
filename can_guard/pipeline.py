from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from sklearn.model_selection import GroupShuffleSplit

from .data import generate_can_stream
from .detector import HybridCANDetector
from .features import extract_feature_frame


def _json_ready(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _json_ready(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_ready(item) for item in value]
    if isinstance(value, (np.floating, np.integer)):
        return value.item()
    if isinstance(value, np.ndarray):
        return value.tolist()
    return value


def save_evaluation_artifacts(
    output_dir: str | Path,
    *,
    detector: HybridCANDetector,
    metrics: dict[str, object],
) -> dict[str, Path]:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)

    serializable = {key: value for key, value in metrics.items() if key != "predictions"}
    serializable["model_size_kb"] = detector.approximate_size_kb()
    metrics_path = output / "evaluation.json"
    metrics_path.write_text(json.dumps(_json_ready(serializable), indent=2), encoding="utf-8")

    labels = list(metrics["labels"])
    matrix = np.asarray(metrics["confusion_matrix"])
    figure = Figure(figsize=(7.2, 6.0), dpi=120)
    axis = figure.add_subplot(111)
    image = axis.imshow(matrix, cmap="Blues")
    axis.set_title("Hybrid CAN-IDS Confusion Matrix")
    axis.set_xlabel("Predicted")
    axis.set_ylabel("Actual")
    axis.set_xticks(range(len(labels)), labels, rotation=35, ha="right")
    axis.set_yticks(range(len(labels)), labels)
    threshold = matrix.max() / 2 if matrix.size else 0
    for row_index in range(matrix.shape[0]):
        for column_index in range(matrix.shape[1]):
            axis.text(
                column_index,
                row_index,
                str(matrix[row_index, column_index]),
                ha="center",
                va="center",
                color="white" if matrix[row_index, column_index] > threshold else "black",
            )
    figure.colorbar(image, ax=axis, fraction=0.046)
    figure.tight_layout()
    confusion_path = output / "confusion_matrix.png"
    figure.savefig(confusion_path)

    importance = detector.feature_importance().head(12).sort_values()
    importance_figure = Figure(figsize=(8.0, 5.4), dpi=120)
    importance_axis = importance_figure.add_subplot(111)
    importance_axis.barh(importance.index, importance.values, color="#2a9d8f")
    importance_axis.set_title("Top Detection Features")
    importance_axis.set_xlabel("Random Forest importance")
    importance_figure.tight_layout()
    importance_path = output / "feature_importance.png"
    importance_figure.savefig(importance_path)

    model_path = output / "hybrid_can_detector.joblib"
    joblib.dump(detector, model_path, compress=3)
    return {
        "metrics": metrics_path,
        "confusion_matrix": confusion_path,
        "feature_importance": importance_path,
        "model": model_path,
    }


def train_synthetic_project(
    output_dir: str | Path = "artifacts",
    *,
    seed: int = 42,
) -> dict[str, object]:
    train_raw = generate_can_stream(sessions=8, seed=seed, include_unknown=False)
    test_raw = generate_can_stream(sessions=4, seed=seed + 7919, include_unknown=True)
    x_train, y_train = extract_feature_frame(train_raw)
    x_test, y_test = extract_feature_frame(test_raw)

    detector = HybridCANDetector(random_state=seed).fit(x_train, y_train)
    metrics = detector.evaluate(x_test, y_test)
    paths = save_evaluation_artifacts(output_dir, detector=detector, metrics=metrics)
    return {
        "detector": detector,
        "metrics": metrics,
        "paths": paths,
        "train_raw": train_raw,
        "test_raw": test_raw,
        "x_train": x_train,
        "y_train": y_train,
        "x_test": x_test,
        "y_test": y_test,
    }


def train_from_canonical_frame(
    raw: pd.DataFrame,
    output_dir: str | Path = "artifacts_real",
    *,
    seed: int = 42,
) -> dict[str, object]:
    groups = raw["session_id"].astype(str)
    unique_groups = groups.nunique()
    if unique_groups >= 2:
        splitter = GroupShuffleSplit(n_splits=1, test_size=0.30, random_state=seed)
        train_positions, test_positions = next(splitter.split(raw, raw["label"], groups))
        train_raw = raw.iloc[train_positions].copy()
        test_raw = raw.iloc[test_positions].copy()
    else:
        cut = max(int(len(raw) * 0.7), 1)
        train_raw = raw.iloc[:cut].copy()
        test_raw = raw.iloc[cut:].copy()

    train_raw = train_raw.sort_values(["session_id", "timestamp"]).reset_index(drop=True)
    test_raw = test_raw.sort_values(["session_id", "timestamp"]).reset_index(drop=True)
    if test_raw.empty:
        raise ValueError("The dataset is too small to create a test split.")

    x_train, y_train = extract_feature_frame(train_raw)
    x_test, y_test = extract_feature_frame(test_raw)
    detector = HybridCANDetector(random_state=seed).fit(x_train, y_train)
    metrics = detector.evaluate(x_test, y_test)
    paths = save_evaluation_artifacts(output_dir, detector=detector, metrics=metrics)
    return {
        "detector": detector,
        "metrics": metrics,
        "paths": paths,
        "train_raw": train_raw,
        "test_raw": test_raw,
        "x_train": x_train,
        "y_train": y_train,
        "x_test": x_test,
        "y_test": y_test,
    }

