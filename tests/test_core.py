from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from can_guard.adapters import load_can_csv
from can_guard.audit import HashChainAuditLog
from can_guard.data import generate_can_stream
from can_guard.detector import DetectionResult, HybridCANDetector
from can_guard.features import FEATURE_COLUMNS, extract_feature_frame
from can_guard.response import SafetyResponseEngine


class FeatureTests(unittest.TestCase):
    def test_feature_frame_is_finite_and_aligned(self) -> None:
        raw = generate_can_stream(sessions=1, seed=1, normal_segment=12, attack_segment=8)
        features, labels = extract_feature_frame(raw)
        self.assertEqual(len(features), len(raw))
        self.assertEqual(len(labels), len(raw))
        self.assertEqual(list(features.columns), FEATURE_COLUMNS)
        self.assertTrue(np.isfinite(features.to_numpy()).all())


class DetectorTests(unittest.TestCase):
    def test_hybrid_detector_smoke(self) -> None:
        train = generate_can_stream(
            sessions=2,
            seed=10,
            include_unknown=False,
            normal_segment=24,
            attack_segment=14,
        )
        test = generate_can_stream(
            sessions=1,
            seed=999,
            include_unknown=True,
            normal_segment=24,
            attack_segment=14,
        )
        x_train, y_train = extract_feature_frame(train)
        x_test, y_test = extract_feature_frame(test)
        detector = HybridCANDetector(random_state=10).fit(x_train, y_train)
        metrics = detector.evaluate(x_test, y_test)
        self.assertGreater(metrics["accuracy"], 0.65)
        self.assertEqual(len(metrics["predictions"]), len(test))
        self.assertGreater(detector.approximate_size_kb(), 1)


class ResponseTests(unittest.TestCase):
    def test_repeated_critical_alert_requests_safe_stop(self) -> None:
        engine = SafetyResponseEngine()
        alert = DetectionResult(
            prediction="DOS",
            known_prediction="DOS",
            confidence=0.99,
            anomaly_score=0.4,
            anomaly_threshold=0.1,
            severity=0.95,
            reasons=("message rate is abnormal",),
        )
        decision = None
        for _ in range(4):
            decision = engine.decide(alert)
        self.assertIsNotNone(decision)
        self.assertEqual(decision.state, "SAFE_STOP_REQUESTED")
        self.assertIn("SAFE_STOP", decision.action)


class AuditTests(unittest.TestCase):
    def test_hash_chain_detects_tampering(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "audit.jsonl"
            audit = HashChainAuditLog(path)
            audit.append({"prediction": "DOS"})
            audit.append({"prediction": "NORMAL"})
            valid, entries, _ = HashChainAuditLog.verify(path)
            self.assertTrue(valid)
            self.assertEqual(entries, 2)

            lines = path.read_text(encoding="utf-8").splitlines()
            record = json.loads(lines[0])
            record["event"]["prediction"] = "FUZZY"
            lines[0] = json.dumps(record)
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            valid, _, _ = HashChainAuditLog.verify(path)
            self.assertFalse(valid)


class AdapterTests(unittest.TestCase):
    def test_compact_payload_csv(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.csv"
            path.write_text(
                "timestamp,id,dlc,data,label\n"
                "0.01,0x120,8,0102030405060708,normal\n"
                "0.02,0x000,8,FFFFFFFFFFFFFFFF,DoS\n",
                encoding="utf-8",
            )
            frame = load_can_csv(path)
            self.assertEqual(frame.loc[0, "can_id"], 0x120)
            self.assertEqual(frame.loc[0, "d7"], 8)
            self.assertEqual(frame.loc[1, "label"], "DOS")


if __name__ == "__main__":
    unittest.main()

