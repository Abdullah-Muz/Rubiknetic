"""D53 TEST SUPPORT: a FAKE ``seq_tour`` module for ``rubiknetic.g6.seq_tour_adapter`` (UNSCORED; NOT AN EXECUTOR).

Nothing here steps a simulation, imports MuJoCo or runs a controller. It has the P-185 interface of the frozen
``experiments/D28_g4_planner/seq_tour.py`` (``reset_phase``, ``simulation_started``, ``scored_tour``, ``RUNNER_ENV``,
``RETRY_MAX_TOUR``, ``SEEDS_OK``, ``TR.MagnetSystem.uninstall``, ``TA.H.M4.table_path``) and REPLAYS a fixture tour of
D49 (``g6_fake_executor.fixture_record``: made from records of round 4, today's robot): the one whose
``plan_meta.seed`` equals the handed plan's ``meta.seed``.

Seed guard, as ``seq_tour.scored_tour`` / ``run`` (copies; a D53 test checks them against the frozen source by a
static parse): the seed must be in ``SEEDS_OK``, or in ``scored_seeds`` when the worker marker ``RUNNER_ENV`` is set.

Behaviour switches (tests only), read from the JSON file named by the environment variable ``D53_FAKE_SEQ_TOUR``
(absent = plain replay): {"outcome": {seed: "replay" | "harness_error" | "load_error" | "unbound" | "bad_arrays" | "void" | "memory_error_once" |
"not_tuple"}, "calls": path of a JSONL call log, "state_dir": folder for once-markers, "robot": "PR3" or "D10" = the
record as that older robot would have written it (``d53_testutil.older_robot``: the adapter refuses it, review D53-M2);
absent = today's robot}.
"""
from __future__ import annotations

import json
import os
import sys
import types
from pathlib import Path

RUNNER_ENV = "E9_SCORED_G4_RESULTS"
SEEDS_OK = ((29875, 29899), (28100, 28199))
RETRY_MAX_TOUR = 3
REPO = Path(__file__).resolve().parents[3]
RUNNER_FIELDS = ("experiment", "trial_id", "spec", "scored", "smoke", "manifest_commit", "start_head", "start_k",
                 "draw_seed", "replacement_r", "plan_sha256", "runner", "loadavg_start", "free_mem_gb_start",
                 "peak_rss_mb", "load_retries", "wall_s", "mem_wait", "array_files", "failure_reason")
_STATE = {"started": False}


def _cfg() -> dict:
    p = os.environ.get("D53_FAKE_SEQ_TOUR")
    return json.loads(Path(p).read_text(encoding="utf-8")) if p else {}


def reset_phase() -> None:
    _STATE["started"] = False


def simulation_started() -> bool:
    return _STATE["started"]


def _uninstall() -> None:
    pass


TR = types.SimpleNamespace(MagnetSystem=types.SimpleNamespace(uninstall=_uninstall))
TA = types.SimpleNamespace(H=types.SimpleNamespace(
    M4=types.SimpleNamespace(table_path=lambda mp: REPO / "experiments" / "D53_g6_s1_tools" / "fake_seq_tour"
                             / "FAKE_MAGNET_TABLE.txt"),
    R=types.SimpleNamespace(magnet_params_for=lambda d: {})))


def scored_tour(seed, hold, plan_path, fault=None, fault_op=None, scored_seeds=None):
    import numpy as np
    cfg = _cfg()
    if cfg.get("calls"):
        with open(cfg["calls"], "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"seed": seed, "hold": hold, "plan_path": str(plan_path), "fault": fault,
                                 "fault_op": fault_op, "scored_seeds": scored_seeds,
                                 "marker": os.environ.get(RUNNER_ENV)}) + "\n")
    outcome = (cfg.get("outcome") or {}).get(str(seed), "replay")
    if scored_seeds is not None and not os.environ.get(RUNNER_ENV):
        raise RuntimeError("scored seeds are accepted only in an E9 runner worker")
    if outcome == "load_error":
        raise RuntimeError("fake seq_tour: model load failed")
    allowed = frozenset(int(s) for s in (scored_seeds or ()))
    assert any(lo <= seed <= hi for lo, hi in SEEDS_OK) or seed in allowed, seed
    plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    assert plan.get("fail") is None and plan.get("ops"), "compiled plan failed or empty"
    _STATE["started"] = True                          # the first control step
    if outcome == "harness_error":
        raise ValueError("fake seq_tour: controller exception after the first step")
    if outcome == "memory_error_once":
        marker = Path(cfg["state_dir"]) / f"oom_{seed}"
        if not marker.exists():
            marker.write_text("1", encoding="utf-8")
            raise MemoryError("fake seq_tour: out of memory during the tour (once)")
    draw = plan["meta"]["seed"]
    if str(REPO / "experiments" / "D49_g6_offline") not in sys.path:
        sys.path.insert(0, str(REPO / "experiments" / "D49_g6_offline"))
    import g6_fake_executor as F
    src = next(r for r in map(F.fixture_record, F.D10_TIDS) if r["plan_meta"]["seed"] == draw)
    rec = {k: v for k, v in src.items() if k not in RUNNER_FIELDS}
    rec.update({"seed": seed, "hold": hold, "plan": str(plan_path)})
    if cfg.get("robot"):
        import d53_testutil as U                      # the D53 test folder (on sys.path under pytest)
        rec = U.older_robot(rec, cfg["robot"])
    if outcome == "void":                             # as the frozen run returns after a void start: no step, no logs of the tour
        rec = {k: v for k, v in rec.items() if k not in ("carry_logs", "turn_places", "phases", "phase_end_core_pose", "turn_logs", "handoff_logs", "stages", "A7d_log", "online_decisions",
                                                         "missed_detections", "state_matches_expected", "handoffs_completed", "state_label")}
        rec.update(void=True, ops_completed=0, safe_stop=None)
    if outcome == "unbound":
        rec["seed"] = seed + 1
    arrays = {"trace": {"tr": np.zeros((4, 3))}, "signals": {"t": np.arange(4.0)}}
    if outcome == "bad_arrays":
        arrays["video"] = {"x": np.zeros(1)}
    if outcome == "not_tuple":
        return [rec, arrays]
    return rec, arrays
