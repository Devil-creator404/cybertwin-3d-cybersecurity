from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

from .data import PAYLOAD_COLUMNS, UNKNOWN_LABEL


_ALIASES = {
    "timestamp": ("timestamp", "time", "ts", "datetime"),
    "can_id": ("can_id", "id", "arbitration_id", "identifier"),
    "dlc": ("dlc", "length", "data_length"),
    "label": ("label", "attack", "attack_type", "class", "category"),
    "session_id": ("session_id", "session", "capture_id", "file_id"),
    "data": ("data", "payload", "bytes"),
}


def _find_column(frame: pd.DataFrame, aliases: tuple[str, ...]) -> str | None:
    normalized = {str(column).strip().lower(): str(column) for column in frame.columns}
    return next((normalized[alias] for alias in aliases if alias in normalized), None)


def _parse_can_id(value: object) -> int:
    if pd.isna(value):
        return 0
    if isinstance(value, str):
        text = value.strip().lower()
        try:
            return int(text, 16) if text.startswith("0x") or re.search(r"[a-f]", text) else int(text)
        except ValueError:
            return 0
    return int(value)


def _parse_payload(value: object) -> list[int]:
    if pd.isna(value):
        return [0] * 8
    if isinstance(value, (bytes, bytearray)):
        values = list(value)
    else:
        text = str(value).strip().replace("0x", "")
        tokens = [token for token in re.split(r"[\s,;:\-]+", text) if token]
        if len(tokens) == 1 and len(tokens[0]) >= 2:
            compact = re.sub(r"[^0-9a-fA-F]", "", tokens[0])
            tokens = [compact[index : index + 2] for index in range(0, len(compact), 2)]
        values = []
        for token in tokens[:8]:
            try:
                values.append(int(token, 16))
            except ValueError:
                values.append(0)
    values = [int(np.clip(value, 0, 255)) for value in values[:8]]
    return values + [0] * (8 - len(values))


def _normalize_label(value: object) -> str:
    text = str(value).strip().upper()
    if text in {"0", "NORMAL", "BENIGN", "R"}:
        return "NORMAL"
    if "DOS" in text or "FLOOD" in text:
        return "DOS"
    if "FUZZ" in text:
        return "FUZZY"
    if any(token in text for token in ("SPOOF", "GEAR", "RPM", "INJECT", "MASQUERADE")):
        return "SPOOFING"
    if "REPLAY" in text:
        return "REPLAY"
    if any(token in text for token in ("TIMING", "SUSPENSION", "DELAY")):
        return "TIMING"
    return UNKNOWN_LABEL


def load_can_csv(path: str | Path, *, chunk_size: int = 1000) -> pd.DataFrame:
    """Load common CAN CSV layouts into the project's canonical schema.

    Supported input styles include separate d0..d7 columns and a single
    hexadecimal payload column. Labels are normalized to the project classes.
    """

    source = Path(path)
    frame = pd.read_csv(source)
    if frame.empty:
        raise ValueError("CSV contains no rows.")

    id_column = _find_column(frame, _ALIASES["can_id"])
    if id_column is None:
        raise ValueError("Could not find a CAN ID column (can_id, id, arbitration_id).")
    label_column = _find_column(frame, _ALIASES["label"])
    if label_column is None:
        raise ValueError("Could not find a label column (label, attack, class, category).")

    timestamp_column = _find_column(frame, _ALIASES["timestamp"])
    dlc_column = _find_column(frame, _ALIASES["dlc"])
    session_column = _find_column(frame, _ALIASES["session_id"])
    data_column = _find_column(frame, _ALIASES["data"])

    output = pd.DataFrame(index=frame.index)
    if timestamp_column:
        numeric_time = pd.to_numeric(frame[timestamp_column], errors="coerce")
        if numeric_time.isna().all():
            parsed = pd.to_datetime(frame[timestamp_column], errors="coerce")
            numeric_time = (parsed - parsed.min()).dt.total_seconds()
        output["timestamp"] = numeric_time.ffill().fillna(0.0)
    else:
        output["timestamp"] = np.arange(len(frame), dtype=float) * 0.01

    output["can_id"] = frame[id_column].map(_parse_can_id).clip(0, 0x7FF)
    output["label"] = frame[label_column].map(_normalize_label)
    output["session_id"] = (
        frame[session_column].astype(str)
        if session_column
        else (np.arange(len(frame)) // max(chunk_size, 100))
    )

    existing_payload_columns = {
        str(column).strip().lower(): str(column) for column in frame.columns
    }
    has_separate_payload = all(column in existing_payload_columns for column in PAYLOAD_COLUMNS)
    if has_separate_payload:
        for column in PAYLOAD_COLUMNS:
            source_column = existing_payload_columns[column]
            output[column] = (
                pd.to_numeric(frame[source_column], errors="coerce").fillna(0).clip(0, 255).astype(int)
            )
    elif data_column:
        payloads = frame[data_column].map(_parse_payload)
        for index, column in enumerate(PAYLOAD_COLUMNS):
            output[column] = payloads.map(lambda payload: payload[index])
    else:
        raise ValueError("Could not find d0..d7 columns or a data/payload column.")

    if dlc_column:
        output["dlc"] = (
            pd.to_numeric(frame[dlc_column], errors="coerce").fillna(8).clip(0, 8).astype(int)
        )
    else:
        output["dlc"] = 8

    columns = ["session_id", "timestamp", "can_id", "dlc", *PAYLOAD_COLUMNS, "label"]
    return output[columns].reset_index(drop=True)

