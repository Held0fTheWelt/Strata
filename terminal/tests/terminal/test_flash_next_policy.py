import unittest
from pathlib import Path
from strata_control import flash_next_policy as p


class FlashNextPolicyTest(unittest.TestCase):
    def test_exact_families_and_other_shapes(self):
        for name in ("qwen3.8-flash-next-iq3_s", "qwen3.8-flash-next-gyro-gyro-s", "swift-1.5-iq2_xs", "swift-qwen3.8-flash-next"):
            self.assertTrue(p.is_flash_next({"model_name": name}), name)
        for name in ("qwen3.6-35b-a3b", "qwen4-35b", "ornith-1.5-122b", "inkling-2", "hy4-flash"):
            self.assertFalse(p.is_flash_next({"model_name": name, "arch": "qwen4exp"}), name)
        self.assertTrue(p.is_flash_next({"model_name": "my-custom-quant", "arch": "qwen4exp"}))
        self.assertFalse(p.is_flash_next({"model_name": "unknown"}))

    def test_scope_and_explicit_overrides(self):
        cfg = {"model_name": "qwen3.8-flash-next-iq3_s", "backend": "hip"}
        card = [{"arch": "gfx1201"}]
        env = {"STRATA_PCIE_RECHECK": "0"}
        p.apply_env(cfg, env, windows=True, cards=card)
        self.assertEqual(env["STRATA_PCIE_RECHECK"], "0")
        self.assertEqual(env["STRATA_HIP_WDDM_RECOVERY"], "1")
        self.assertEqual(env["STRATA_PCIE_EVIDENCE_TUNER"], "1")
        for c, win, cards in ((cfg, False, card), (cfg, True, []), (cfg, True, card + card),
                              (cfg, True, [{"arch": "gfx1100"}]), ({**cfg, "backend": "cuda"}, True, card),
                              ({**cfg, "model_name": "ornith"}, True, card)):
            self.assertEqual(p.apply_env(c, {}, windows=win, cards=cards), {})

    def test_persistent_roots_are_model_isolated_and_respect_opt_out(self):
        cfg = {"model_name": "qwen3.8-flash-next-iq3_s"}
        pack = Path("D:/Models/strata/packs/iq3_s")
        args = ["--pack", str(pack), "--native", "model.gguf"]
        out = p.persistent_cache_args(cfg, args, supported=True)
        self.assertEqual(out[-3:], ["--conversation-spill-dir", str(pack.parent.parent / "conversation-spill" / pack.name), "--conversation-spill-persist"])
        self.assertEqual(args, ["--pack", str(pack), "--native", "model.gguf"])
        for extra in (["--conversation-cache-mib", "0"], ["--prompt-cache", "0"], ["--conversation-spill-mib", "0"],
                      ["--conversation-spill-dir", "chosen"], ["--conversation-spill-persist"]):
            original = args + extra
            self.assertEqual(p.persistent_cache_args(cfg, original, supported=True), original)
        self.assertEqual(p.persistent_cache_args(cfg, args, supported=False), args)
        self.assertEqual(p.persistent_cache_args({"model_name": "ornith"}, args, supported=True), args)
        self.assertEqual(p.persistent_cache_args(cfg, ["--pack", "elsewhere/iq3"], supported=True), ["--pack", "elsewhere/iq3"])


if __name__ == "__main__":
    unittest.main()
