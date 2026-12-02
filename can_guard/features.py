from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field
from math import log2
from typing import Any

import numpy as np
import pandas as pd

from .data import PAYLOAD_COLUMNS


FEATURE_COLUMNS = [
    "can_id_norm",
    "dlc_norm",
    "global_delta",
    "id_delta",
    "global_rate",
    "id_rate",
    "id_share",
    "payload_mean",
    "payload_std",
    "payload_range",
    "payload_entropy",
    "payload_delta_mean",
    "payload_delta_max",
    "changed_bytes",
    "repeat_ratio",
    *[f"byte_{index}_norm" for index in range(8)],
]


@dataclass
class _PerIDState:
    times: deque[float] = field(default_factory=lambda: deque(maxlen=24))
    payloads: deque[tuple[int, ...]] = field(default_factory=lambda: deque(maxlen=12))
    last_payload: np.ndarray | None = None


class StreamingFeatureExtractor:
    """Stateful feature extractor shared by offline and streaming modes."""

    def __init__(self) -> None:
        self.global_times: deque[float] = deque(maxlen=96)
        self.global_ids: deque[int] = deque(maxlen=96)
        self.per_id: defaultdict[int, _PerIDState] = defaultdict(_PerIDState)

    def reset(self) -> None:
        self.global_times.clear()
        self.global_ids.clear()
        self.per_id.clear()

    @staticmethod
    def _rate(times: deque[float], fallback: float = 0.0) -> float:
        if len(times) < 2:
            return fallback
        span = times[-1] - times[0]
        return (len(times) - 1) / max(span, 1e-6)

    @staticmethod
    def _entropy(payload: np.ndarray) -> float:
        if payload.size <= 1:
            return 0.0
        _, counts = np.unique(payload, return_counts=True)
        probabilities = counts / counts.sum()
        value = -sum(float(p) * log2(float(p)) for p in probabilities)
        return value / log2(max(payload.size, 2))

    def extract(self, message: dict[str, Any] | pd.Series) -> dict[str, float]:
        timestamp = float(message["timestamp"])
        can_id = int(message["can_id"])
        dlc = int(np.clip(int(message["dlc"]), 0, 8))
        payload_full = np.asarray([int(message[column]) for column in PAYLOAD_COLUMNS], dtype=float)
        payload = payload_full[: max(dlc, 1)]
        state = self.per_id[can_id]

        global_delta = timestamp - self.global_times[-1] if self.global_times else 0.005
        id_delta = timestamp - state.times[-1] if state.times else 0.035
        global_delta = max(float(global_delta), 1e-6)
        id_delta = max(float(id_delta), 1e-6)

        if state.last_payload is None:
            delta = np.zeros(8, dtype=float)
            changed_bytes = 0.0
        else:
            delta = np.abs(payload_full - state.last_payload)
            changed_bytes = float(np.count_nonzero(delta))

        payload_tuple = tuple(int(value) for value in payload_full)
        repeat_ratio = (
            sum(previous == payload_tuple for previous in state.payloads) / len(state.payloads)
            if state.payloads
            else 0.0
        )

        self.global_times.append(timestamp)
        self.global_ids.append(can_id)
        state.times.append(timestamp)
        state.payloads.append(payload_tuple)
        state.last_payload = payload_full.copy()

        id_share = self.global_ids.count(can_id) / max(len(self.global_ids), 1)
        features = {
            "can_id_norm": can_id / 0x7FF,
            "dlc_norm": dlc / 8.0,
            "global_delta": min(global_delta, 1.0),
            "id_delta": min(id_delta, 2.0),
            "global_rate": min(self._rate(self.global_times), 10000.0),
            "id_rate": min(self._rate(state.times), 10000.0),
            "id_share": float(id_share),
            "payload_mean": float(payload.mean()) / 255.0,
            "payload_std": float(payload.std()) / 255.0,
            "payload_range": float(payload.max() - payload.min()) / 255.0,
            "payload_entropy": self._entropy(payload),
            "payload_delta_mean": float(delta.mean()) / 255.0,
            "payload_delta_max": float(delta.max()) / 255.0,
            "changed_bytes": changed_bytes / 8.0,
            "repeat_ratio": float(repeat_ratio),
        }
        features.update(
            {f"byte_{index}_norm": float(value) / 255.0 for index, value in enumerate(payload_full)}
        )
        return features


def extract_feature_frame(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Extract streaming features without leaking state between sessions."""

    extractor = StreamingFeatureExtractor()
    features: list[dict[str, float]] = []
    labels: list[str] = []
    last_session: object | None = None

    for _, row in raw.iterrows():
        session = row.get("session_id", 0)
        if last_session is not None and session != last_session:
            extractor.reset()
        last_session = session
        features.append(extractor.extract(row))
        labels.append(str(row["label"]).upper())

    frame = pd.DataFrame(features, columns=FEATURE_COLUMNS)
    frame = frame.replace([np.inf, -np.inf], np.nan).fillna(0.0)
    return frame, pd.Series(labels, name="label")

