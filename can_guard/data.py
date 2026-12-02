from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np
import pandas as pd


ATTACK_LABELS = ("NORMAL", "DOS", "FUZZY", "SPOOFING", "REPLAY", "TIMING")
UNKNOWN_LABEL = "UNKNOWN"
PAYLOAD_COLUMNS = [f"d{i}" for i in range(8)]


@dataclass
class _VehicleState:
    payloads: dict[int, np.ndarray]
    history: dict[int, list[np.ndarray]]


def _new_vehicle_state() -> _VehicleState:
    base = {
        0x120: [32, 4, 0, 0, 18, 0, 0, 0],   # steering-like signal
        0x180: [45, 0, 12, 0, 0, 0, 0, 0],   # accelerator-like signal
        0x220: [52, 0, 0, 0, 20, 0, 0, 0],   # speed-like signal
        0x2A0: [0, 0, 40, 0, 0, 0, 0, 0],    # brake-like signal
        0x310: [70, 70, 70, 70, 1, 0, 0, 0], # wheel-like signal
        0x420: [82, 0, 25, 0, 0, 0, 0, 0],   # battery-like signal
    }
    payloads = {can_id: np.asarray(values, dtype=np.int16) for can_id, values in base.items()}
    return _VehicleState(payloads=payloads, history={can_id: [] for can_id in base})


def _normal_payload(
    rng: np.random.Generator,
    state: _VehicleState,
    can_id: int,
) -> np.ndarray:
    previous = state.payloads[can_id]
    payload = previous.copy()

    # Normal signals evolve slowly and preserve strong per-ID structure.
    active_bytes = {
        0x120: (0, 1),
        0x180: (0, 2),
        0x220: (0, 4),
        0x2A0: (2,),
        0x310: (0, 1, 2, 3),
        0x420: (0, 2),
    }[can_id]
    for byte_index in active_bytes:
        payload[byte_index] += int(rng.integers(-2, 3))
    payload = np.clip(payload, 0, 255).astype(np.uint8)
    state.payloads[can_id] = payload.astype(np.int16)
    state.history[can_id].append(payload.copy())
    state.history[can_id] = state.history[can_id][-40:]
    return payload


def _append_message(
    rows: list[dict[str, float | int | str]],
    *,
    session_id: int,
    timestamp: float,
    can_id: int,
    payload: Iterable[int],
    label: str,
    dlc: int = 8,
) -> None:
    clean_payload = list(payload)[:8]
    clean_payload += [0] * (8 - len(clean_payload))
    row: dict[str, float | int | str] = {
        "session_id": session_id,
        "timestamp": float(timestamp),
        "can_id": int(can_id),
        "dlc": int(dlc),
        "label": label,
    }
    row.update({column: int(value) for column, value in zip(PAYLOAD_COLUMNS, clean_payload)})
    rows.append(row)


def generate_can_stream(
    *,
    sessions: int = 8,
    seed: int = 42,
    include_unknown: bool = False,
    normal_segment: int = 55,
    attack_segment: int = 38,
) -> pd.DataFrame:
    """Generate a reproducible CAN stream with temporal attack scenarios.

    This is a simulation testbed, not a substitute for validation on a real
    vehicle dataset. Each session has independent vehicle state so train and
    test data can be generated with different seeds without sharing frames.
    """

    rng = np.random.default_rng(seed)
    rows: list[dict[str, float | int | str]] = []
    normal_ids = np.asarray([0x120, 0x180, 0x220, 0x2A0, 0x310, 0x420])

    for session_id in range(sessions):
        state = _new_vehicle_state()
        timestamp = float(session_id * 100.0)

        def normal(count: int) -> None:
            nonlocal timestamp
            for index in range(count):
                can_id = int(normal_ids[index % len(normal_ids)])
                timestamp += float(rng.uniform(0.0025, 0.0075))
                _append_message(
                    rows,
                    session_id=session_id,
                    timestamp=timestamp,
                    can_id=can_id,
                    payload=_normal_payload(rng, state, can_id),
                    label="NORMAL",
                )

        def dos(count: int) -> None:
            nonlocal timestamp
            can_id = 0x120
            repeated = state.payloads[can_id].astype(np.uint8)
            for _ in range(count):
                timestamp += float(rng.uniform(0.00008, 0.00035))
                _append_message(
                    rows,
                    session_id=session_id,
                    timestamp=timestamp,
                    can_id=can_id,
                    payload=repeated,
                    label="DOS",
                )

        def fuzzy(count: int) -> None:
            nonlocal timestamp
            for _ in range(count):
                timestamp += float(rng.uniform(0.0002, 0.0014))
                dlc = int(rng.integers(1, 9))
                payload = rng.integers(0, 256, size=8, dtype=np.uint8)
                _append_message(
                    rows,
                    session_id=session_id,
                    timestamp=timestamp,
                    can_id=int(rng.integers(0, 0x800)),
                    payload=payload,
                    label="FUZZY",
                    dlc=dlc,
                )

        def spoofing(count: int) -> None:
            nonlocal timestamp
            can_id = 0x220
            for index in range(count):
                timestamp += float(rng.uniform(0.0012, 0.0038))
                payload = state.payloads[can_id].copy()
                # Plausible CAN ID, but impossible speed-like changes.
                payload[0] = int(np.clip(175 + 3 * np.sin(index / 3), 0, 255))
                payload[4] = int(rng.integers(160, 220))
                _append_message(
                    rows,
                    session_id=session_id,
                    timestamp=timestamp,
                    can_id=can_id,
                    payload=payload,
                    label="SPOOFING",
                )

        def replay(count: int) -> None:
            nonlocal timestamp
            can_id = 0x310
            history = state.history[can_id]
            if len(history) < 6:
                history = [state.payloads[can_id].astype(np.uint8)] * 6
            replay_frames = [frame.copy() for frame in history[:6]]
            for index in range(count):
                timestamp += float(rng.uniform(0.0025, 0.0065))
                _append_message(
                    rows,
                    session_id=session_id,
                    timestamp=timestamp,
                    can_id=can_id,
                    payload=replay_frames[index % len(replay_frames)],
                    label="REPLAY",
                )

        def timing(count: int) -> None:
            nonlocal timestamp
            for index in range(count):
                can_id = int(normal_ids[index % len(normal_ids)])
                timestamp += float(rng.uniform(0.025, 0.085))
                _append_message(
                    rows,
                    session_id=session_id,
                    timestamp=timestamp,
                    can_id=can_id,
                    payload=_normal_payload(rng, state, can_id),
                    label="TIMING",
                )

        def unknown_slow_drift(count: int) -> None:
            nonlocal timestamp
            can_id = 0x420
            for index in range(count):
                timestamp += float(rng.uniform(0.003, 0.007))
                payload = state.payloads[can_id].copy()
                payload[0] = int(np.clip(85 + index * 3, 0, 255))
                payload[2] = int(np.clip(25 + index * 2, 0, 255))
                _append_message(
                    rows,
                    session_id=session_id,
                    timestamp=timestamp,
                    can_id=can_id,
                    payload=payload,
                    label=UNKNOWN_LABEL,
                )

        # Interleaving benign recovery periods stops attacks from being
        # identified only by their absolute position in a session.
        normal(normal_segment)
        dos(attack_segment)
        normal(normal_segment)
        fuzzy(attack_segment)
        normal(normal_segment)
        spoofing(attack_segment)
        normal(normal_segment)
        replay(attack_segment)
        normal(normal_segment)
        timing(attack_segment)
        normal(normal_segment)
        if include_unknown:
            unknown_slow_drift(attack_segment)
            normal(normal_segment)

    columns = ["session_id", "timestamp", "can_id", "dlc", *PAYLOAD_COLUMNS, "label"]
    return pd.DataFrame(rows, columns=columns)

