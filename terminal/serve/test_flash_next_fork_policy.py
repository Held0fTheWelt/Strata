"""Start-path checks for fork defaults; never starts an engine."""
import os
import unittest
from pathlib import Path
from unittest import mock
from serve import server


class FlashNextForkStartTest(unittest.TestCase):
    def test_child_environment_keeps_explicit_override_and_other_families_out(self):
        cfg = {"model_name": "qwen3.8-flash-next-iq3_s", "backend": "hip", "args": [],
               "env": {"STRATA_PCIE_RECHECK": "0"}}
        with mock.patch.dict(os.environ, {}, clear=True), \
             mock.patch("strata_control.engine_component.windows_amd_cards", return_value=[{"arch": "gfx1201"}]), \
             mock.patch.object(server, "hip_env_guard"), mock.patch.object(server, "hip_auto_devices", return_value=None):
            env = server.child_env(cfg)
            self.assertEqual(env["STRATA_PCIE_RECHECK"], "0")
            self.assertEqual(env["STRATA_HIP_WDDM_RECOVERY"], "1")
            self.assertEqual(env["STRATA_PCIE_EVIDENCE_TUNER"], "1")
            other = server.child_env({**cfg, "model_name": "ornith-1.5", "env": {}})
            self.assertNotIn("STRATA_HIP_WDDM_RECOVERY", other)
            self.assertNotIn("STRATA_PCIE_EVIDENCE_TUNER", other)

    def test_engine_arguments_add_only_supported_model_cache(self):
        pack = Path("D:/Models/strata/packs/gyro-gyro-s")
        cfg = {"model_name": "qwen3.8-flash-next-gyro-gyro-s", "backend": "hip", "args": ["--pack", str(pack)]}
        with mock.patch.object(server, "engine_has_text", return_value=True):
            out = server.engine_args(cfg, exe="synthetic-engine", announce=False)
        self.assertIn("--conversation-spill-persist", out)
        self.assertEqual(out[out.index("--conversation-spill-dir") + 1], str(pack.parent.parent / "conversation-spill" / pack.name))


if __name__ == "__main__":
    unittest.main()
