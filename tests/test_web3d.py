from __future__ import annotations

import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web3d"


class Web3DPackageTests(unittest.TestCase):
    def test_standalone_assets_exist(self) -> None:
        self.assertTrue((WEB / "index.html").is_file())
        self.assertTrue((WEB / "vendor" / "three.min.js").is_file())
        self.assertGreater((WEB / "vendor" / "three.min.js").stat().st_size, 500_000)

    def test_built_page_has_no_template_markers(self) -> None:
        page = (WEB / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("/*__CYBERTWIN_", page)
        self.assertIn("window.CYBERTWIN_MODEL=", page)
        self.assertIn('src="vendor/three.min.js"', page)
        self.assertIn('id="ct-drive-mode"', page)
        self.assertIn('id="ct-inject"', page)
        self.assertIn('id="ct-shield"', page)
        self.assertIn('id="ct-twin-value"', page)
        self.assertIn('id="ct-stage"', page)

    def test_driving_profiles_and_safety_states_are_separate(self) -> None:
        template = (WEB / "fragment-template.html").read_text(encoding="utf-8")
        app = (WEB / "app.js").read_text(encoding="utf-8")
        for profile in ("AUTONOMOUS", "ECO", "SPORT", "MANUAL", "PARK"):
            self.assertIn(f'value="{profile}"', template)
            self.assertIn(f"{profile}:", app)
        self.assertIn('driveMode: "AUTONOMOUS"', app)
        self.assertIn('"Safety: " + modeLabel(state.mode)', app)
        for safety_state in ("DEGRADED", "LIMP_MODE", "SAFE_STOP"):
            self.assertIn(f'state.mode === "{safety_state}"', app)

    def test_advanced_resilience_layers_are_present(self) -> None:
        template = (WEB / "fragment-template.html").read_text(encoding="utf-8")
        app = (WEB / "app.js").read_text(encoding="utf-8")
        for sensor in ("speed", "steer", "brake", "gps", "lidar", "bms"):
            self.assertIn(f'id="ct-trust-{sensor}"', template)
        for scenario in ("SPEED_SENSOR_FAULT", "LIDAR_DEGRADATION"):
            self.assertIn(f'value="{scenario}"', template)
        self.assertIn("function updateTrust(", app)
        self.assertIn("function updateTrustedTwin(", app)
        self.assertIn('state.diagnosis = "PHYSICAL_FAULT"', app)
        self.assertIn('state.diagnosis = "CYBER_ATTACK"', app)
        self.assertIn("barrierSpeedKmh", app)
        self.assertTrue((ROOT / "NOVELTY_AND_RESEARCH_GAP.md").is_file())

    def test_exported_model_metrics(self) -> None:
        metrics = json.loads((WEB / "model_metrics.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(metrics["accuracy"], 0.95)
        self.assertGreaterEqual(metrics["macro_f1"], 0.95)
        self.assertEqual(metrics["rf_trees"], 36)
        self.assertEqual(metrics["isolation_trees"], 28)
        self.assertIn("Synthetic", metrics["limitations"])


if __name__ == "__main__":
    unittest.main()
