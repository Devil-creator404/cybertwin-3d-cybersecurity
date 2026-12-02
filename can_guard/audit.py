from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any


def _canonical_json(value: dict[str, Any]) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


class HashChainAuditLog:
    """Append-only JSONL log whose entries are linked by SHA-256 hashes."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.previous_hash = self._last_hash()

    def _last_hash(self) -> str:
        if not self.path.exists() or self.path.stat().st_size == 0:
            return "0" * 64
        last_line = ""
        with self.path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    last_line = line
        if not last_line:
            return "0" * 64
        try:
            return str(json.loads(last_line)["entry_hash"])
        except (json.JSONDecodeError, KeyError):
            return "INVALID"

    def append(self, event: dict[str, Any]) -> dict[str, Any]:
        payload = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "event": event,
            "previous_hash": self.previous_hash,
        }
        entry_hash = hashlib.sha256(_canonical_json(payload).encode("utf-8")).hexdigest()
        entry = {**payload, "entry_hash": entry_hash}
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(_canonical_json(entry) + "\n")
        self.previous_hash = entry_hash
        return entry

    @staticmethod
    def verify(path: str | Path) -> tuple[bool, int, str]:
        source = Path(path)
        if not source.exists():
            return False, 0, "file does not exist"
        expected_previous = "0" * 64
        count = 0
        with source.open("r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                count += 1
                try:
                    entry = json.loads(line)
                    claimed_hash = entry.pop("entry_hash")
                except (json.JSONDecodeError, KeyError):
                    return False, count, f"invalid JSON or missing hash at line {line_number}"
                if entry.get("previous_hash") != expected_previous:
                    return False, count, f"broken previous-hash link at line {line_number}"
                calculated = hashlib.sha256(_canonical_json(entry).encode("utf-8")).hexdigest()
                if calculated != claimed_hash:
                    return False, count, f"content hash mismatch at line {line_number}"
                expected_previous = claimed_hash
        return True, count, "hash chain is valid"

