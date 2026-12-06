"""Fork defaults for Flash-Next, scoped to the user's supported Windows HIP card.

The engine still checks its cache shape and device; explicit settings always win.
The SSD root is derived from each model's pack so persistent folders do not clean
up another model's cache. No model contents or chat data are inspected.
"""
from __future__ import annotations

from pathlib import Path
import os
import re
import sys


def windows_cards():
    if sys.platform != "win32":
        return []
    from strata_control.engine_component import windows_amd_cards
    return windows_amd_cards()

ENV_DEFAULTS = ("STRATA_HIP_WDDM_RECOVERY", "STRATA_PCIE_RECHECK", "STRATA_PCIE_EVIDENCE_TUNER")


def is_flash_next(cfg: dict) -> bool:
    name = str(cfg.get("model_name") or "").strip().lower()
    arch = str(cfg.get("arch") or "").strip().lower()
    if name.startswith(("qwen3.6", "qwen4", "ornith", "inkling", "hy4", "ling")):
        return False
    return bool(name.startswith("qwen3.8-flash-next") or name.startswith("swift-1.5") or
                name.startswith("swift-qwen3.8-flash-next") or arch == "qwen4exp")


def apply_env(cfg: dict, env: dict, *, windows: bool, cards: list[dict]) -> dict:
    if not windows or cfg.get("backend") != "hip" or not is_flash_next(cfg):
        return env
    if len(cards) != 1 or str(cards[0].get("arch", "")).split(":", 1)[0].lower() != "gfx1201":
        return env
    for name in ENV_DEFAULTS:
        env.setdefault(name, "1")
    return env


def persistent_cache_args(cfg: dict, args: list[str], *, supported: bool) -> list[str]:
    if not supported or not is_flash_next(cfg):
        return args
    # An explicit spill policy or an explicitly disabled conversation cache is
    # the user's choice. Do not silently turn any of those back on.
    if any(x in args for x in ("--conversation-spill-dir", "--conversation-spill-persist", "--conversation-spill-mib")):
        return args
    for option in ("--conversation-cache-mib", "--prompt-cache"):
        if option in args:
            i = args.index(option)
            if i + 1 >= len(args) or args[i + 1] == "0":
                return args
    if "--pack" not in args:
        return args
    i = args.index("--pack")
    if i + 1 >= len(args):
        return args
    pack = Path(str(args[i + 1])).expanduser()
    if pack.parent.name.lower() != "packs" or not re.fullmatch(r"[A-Za-z0-9._-]+", pack.name) or pack.name in (".", ".."):
        return args
    root = pack.parent.parent / "conversation-spill" / pack.name
    return [*args, "--conversation-spill-dir", str(root), "--conversation-spill-persist"]
