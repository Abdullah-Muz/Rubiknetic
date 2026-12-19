"""Shared helpers of the D52 tests (smoke lists, fake runs in temporary folders). No render, no simulation."""
from __future__ import annotations

from pathlib import Path

from rubiknetic.g5_scoring import attempts as A
from rubiknetic.g5_scoring import runner as R
from rubiknetic.g5_scoring import trials as T
from rubiknetic.g5_scoring import verdict as V

SMOKE_BLOCK = {"lo": 990000, "hi": 990049}      # SMOKE ONLY: never a registered block
SMALL_CELLS = {"non_bright": {"n": 6, "conditions": {"clean": 1, "light_shade": 1, "pose_jitter": 1}, "bump": False},
               "bright": {"n": 3, "conditions": {"bright": 1}, "bump": False},
               "bump": {"n": 3, "conditions": {"clean": 1}, "bump": True}}
FIXED_CODE = {"src/rubiknetic/g5_scoring/fixed.py": "0" * 64}
FIXED_ENV = {"python": "3.x", "numpy": "n", "scipy": "s", "mujoco": None, "threads": {"OMP_NUM_THREADS": "1"}}


class Kill(Exception):
    """A simulated hard kill (raised instead of os._exit)."""


def kill():
    raise Kill("simulated kill")


def small_doc(cells=None, block=None) -> dict:
    doc, probs, _ = T.build_s2("smoke", block=block or SMOKE_BLOCK, cells=cells or SMALL_CELLS)
    assert doc is not None, probs
    return doc


def declare(reg: Path, doc: dict, out: Path) -> dict:
    return A.declare_attempt(reg, doc["registered_list_sha256"], doc["mode"], doc["stage"], out, "2026-12-19T00:00:00Z")


def run_kw(**over) -> dict:
    kw = dict(commit="c0ffee", head="c0ffee", env=FIXED_ENV, code=FIXED_CODE, tree_status_fn=lambda: [],
              mem_available=lambda: 10.0, log=lambda *a: None, sleep=lambda s: None)
    kw.update(over)
    return kw


def run(out: Path, doc: dict, ex, reg: Path, **over) -> int:
    return R.execute(out, doc, executor=ex, registry=reg, **run_kw(**over))


def verdict(out: Path, doc: dict, reg: Path, **kw) -> dict:
    return V.verdict(out, doc, reg, code=FIXED_CODE, **kw)


def fresh_run(tmp: Path, ex, doc=None, **over):
    doc = doc or small_doc()
    out, reg = tmp / "run", tmp / "reg" / "G5_RUN_ATTEMPTS.jsonl"
    declare(reg, doc, out)
    n = run(out, doc, ex, reg, **over)
    return doc, out, reg, n
