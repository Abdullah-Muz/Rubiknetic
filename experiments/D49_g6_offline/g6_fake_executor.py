"""D49 C4 TEST SUPPORT: a FAKE executor and D10-based G6 fixture trials for the G6 runner (``g6_exec.py``).

UNSCORED. NOT AN EXECUTOR. Nothing here steps a simulation, imports MuJoCo or runs a controller. ``FakeExecutor``
replays committed D10 pilot records (``experiments/E9_scored_g4/pilot_d10/run/results/D10``, read in place, never
copied or modified; no pilot_r2 file is read) through the executor interface the runner uses, so that the runner's
bookkeeping (manifest, STARTS chain, ledger, resume, memory gate, compute cap) and the C5 verdict can be exercised end
to end. Outcomes per trial id:

  "replay"         the D10 record as recorded (s28145 / s28146 complete their plans; s28147-s28150 end in a SAFE_STOP)
  "harness_error"  an exception after the first control step (the runner writes a failing harness record)
  "interrupt"      MemoryError after the first control step (the runner stops: an interruption, no record)
  "interrupt_once" as "interrupt" the first time (a marker file in ``state_dir``), then "replay"
  "oserror"        OSError after the first control step (interruption)
  "load_error"     an exception before the first control step, every attempt (load error: retried, then interruption)
  "void"           the D10 record with ``void`` set (the runner's void policy fails it)

The seed guard of ``seq_tour.scored_tour`` / ``seq_tour.run`` is emulated from copies (``SEEDS_OK_COPY``,
``RUNNER_ENV_COPY``, ``RETRY_MAX_TOUR_COPY``) that a test checks against the frozen source by a static parse.

The fixture trials (``d10_fixture_trials``) treat each D10 six-move plan as a G6 "solve" of the inverse scramble
(draw rule ``inverse_of_g4_draw``; a fixture kind of ``g6_pipeline``): physically identical to the D10 tour (the cube
is home at t0 and executes the six moves), logically recoloured to X = inverse(sequence). They are NOT G6 plans.
"""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import asdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
import d49_readonly as RO  # noqa: E402
import g6_draws as GD, g6_pipeline as PIPE  # noqa: E401,E402

from rubiknetic.g6.cube import Recolouring, cubie_from_record  # noqa: E402

D10_RECORDS = RO.REPO / "experiments" / "E9_scored_g4" / "pilot_d10" / "run" / "results" / "D10"
D10_PLANS = RO.REPO / "experiments" / "D28_g4_planner" / "results" / "compiled" / "pilot_d10"
D10_TIDS = ("s28145", "s28146", "s28147", "s28148", "s28149", "s28150")
SEEDS_OK_COPY = ((29875, 29899), (28100, 28199))     # seq_tour.SEEDS_OK (static-parse test)
RUNNER_ENV_COPY = "E9_SCORED_G4_RESULTS"            # seq_tour.RUNNER_ENV (static-parse test)
RETRY_MAX_TOUR_COPY = 3                             # seq_tour.RETRY_MAX_TOUR (static-parse test)
# fields the G4 runner added to the D10 records (metadata(), run_job(), write_trial_files()); an executor record never
# carries them, so the fake strips them before returning a record
RUNNER_FIELDS = ("experiment", "trial_id", "spec", "scored", "smoke", "manifest_commit", "start_head", "start_k",
                 "draw_seed", "replacement_r", "plan_sha256", "runner", "loadavg_start", "free_mem_gb_start",
                 "peak_rss_mb", "load_retries", "wall_s", "mem_wait", "array_files", "failure_reason")
OUTCOMES = ("replay", "harness_error", "interrupt", "interrupt_once", "oserror", "load_error", "void")


def _sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def plan_op_strings(plan: dict) -> list[str]:
    """seq_tour.run's record "ops" for a compiled plan (op, plus ':move' for turns)."""
    return [o["op"] + (":" + o["move"] if o["op"] == "turn" else "") for o in plan["ops"]]


class FakeExecutor:
    """TEST FAKE with the runner's executor interface (reset_phase, simulation_started, run_tour, teardown,
    retry_max_tour, artifact_paths). Picklable (module-level class, plain attributes), so it also runs in the
    runner's spawned workers; ``calls`` is only meaningful in-process."""

    def __init__(self, source_of: dict, outcomes: dict | None = None, state_dir=None, records_dir=D10_RECORDS,
                 retry_max_tour: int = RETRY_MAX_TOUR_COPY):
        bad = sorted(set((outcomes or {}).values()) - set(OUTCOMES))
        if bad:
            raise ValueError(f"unknown outcomes {bad}")
        assert "pilot_r2" not in str(records_dir)
        self.source_of = dict(source_of)
        self.outcomes = dict(outcomes or {})
        self.state_dir = None if state_dir is None else str(state_dir)
        self.records_dir = str(records_dir)
        self.retry = retry_max_tour
        self._started = False
        self.calls: list[str] = []

    # ---- interface
    def reset_phase(self) -> None:
        self._started = False

    def simulation_started(self) -> bool:
        return self._started

    def teardown(self) -> None:
        pass

    def retry_max_tour(self) -> int:
        return self.retry

    @staticmethod
    def artifact_paths() -> list[str]:
        return []

    def run_tour(self, trial: dict, guard_seeds) -> tuple[dict, dict]:
        import numpy as np
        tid = trial["tid"]
        self.calls.append(tid)
        outcome = self.outcomes.get(tid, "replay")
        # seq_tour.scored_tour: scored seeds only inside a runner worker (marker in the environment)
        if guard_seeds is not None and not os.environ.get(RUNNER_ENV_COPY):
            raise RuntimeError("scored seeds are accepted only in an E9 runner worker")
        allowed = frozenset(int(s) for s in (guard_seeds or ()))
        if outcome == "load_error":
            raise RuntimeError("fake: model load failed")
        seed = trial["seed"]
        # seq_tour.run's first line (before any model is built: a load error in the runner's terms)
        assert any(lo <= seed <= hi for lo, hi in SEEDS_OK_COPY) or seed in allowed, seed
        plan = json.loads(Path(trial["plan_path"]).read_text(encoding="utf-8"))
        assert plan.get("fail") is None and plan.get("ops"), "compiled plan failed or empty"
        self._started = True                          # the first control step
        if outcome == "interrupt_once":
            marker = Path(self.state_dir) / f"interrupted_{tid}"
            if not marker.exists():
                marker.write_text("1", encoding="utf-8")
                raise MemoryError("fake: out of memory during the tour (once)")
        if outcome == "interrupt":
            raise MemoryError("fake: out of memory during the tour")
        if outcome == "oserror":
            raise OSError("fake: I/O error during the tour")
        if outcome == "harness_error":
            raise ValueError("fake: controller exception after the first step")
        src = json.loads((Path(self.records_dir) / f"{self.source_of[tid]}.json").read_text(encoding="utf-8"))
        rec = {k: v for k, v in src.items() if k not in RUNNER_FIELDS}
        if rec.get("ops") != plan_op_strings(plan):
            raise ValueError("fake: the replayed record's ops differ from the plan handed over")
        rec.update({"seed": seed, "hold": trial["hold"], "plan": trial["plan_path"]})
        if outcome == "void":
            rec["void"] = True
        arrays = {"trace": {"tr": np.zeros((4, 3))}, "signals": {"t": np.arange(4.0)}}
        return rec, arrays


class NondeterministicFakeExecutor(FakeExecutor):
    """TEST FAKE for the R10 re-run (``g6_rerun.py``): as ``FakeExecutor``, but every tour is perturbed by a random
    1-3 ulp step (``os.urandom``) in one place, so no two executions are bitwise equal:
      "record_float"  rec["sim_time_s"] (a deterministic physics field, not a host field)
      "array"         one element of the trace array
      "host_only"     only host / timing fields that the comparison excludes (wall_s is set by the runner, so this
                      perturbs nothing the executor returns: a control that must still REPRODUCE)."""
    PERTURB = ("record_float", "array", "host_only")

    def __init__(self, *a, perturb: str = "record_float", **kw):
        super().__init__(*a, **kw)
        if perturb not in self.PERTURB:
            raise ValueError(f"perturb {perturb!r} not in {self.PERTURB}")
        self.perturb = perturb

    def run_tour(self, trial: dict, guard_seeds) -> tuple[dict, dict]:
        import numpy as np
        rec, arrays = super().run_tour(trial, guard_seeds)
        steps = 1 + os.urandom(1)[0] % 3

        def bump(x: float) -> float:
            for _ in range(steps):
                x = float(np.nextafter(x, np.inf))
            return x
        if self.perturb == "record_float" and isinstance(rec.get("sim_time_s"), float):
            rec["sim_time_s"] = bump(rec["sim_time_s"])
        elif self.perturb == "array":
            tr = arrays["trace"]["tr"].copy()
            tr[0, 0] = bump(float(tr[0, 0]))
            arrays["trace"]["tr"] = tr
        return rec, arrays


# ------------------------------------------------------------------------------------------------- fixture trials
def base_config(seeds, seed_guard: str = "dev", **over) -> dict:
    cfg = {"min_free_mem_gb": 4.0, "min_free_disk_gb": 5.0, "void_policy": "fail",
           "failure_reason_map": {"harness_exception": "OTHER", "void_start": "OTHER"},
           "seed_ranges": [[min(seeds), max(seeds)]], "workers": 1, "compute_cap_h": 100.0,
           "per_solve_wall_cap_h": 12.0, "seed_guard": seed_guard, "retry_max_tour": RETRY_MAX_TOUR_COPY}
    cfg.update(over)
    return cfg


def d10_fixture_trials(d: Path, seeds: dict, offset: int, exp: str = "G6fake", mode: str = "smoke",
                       seed_guard: str = "dev", **config_over) -> tuple[dict, dict]:
    """Writes a plan spec and a compiled plan per D10 record into ``d`` and returns (trials document, source_of).
    ``seeds`` maps a D10 tid to the fixture's trial seed; ``offset`` must give draw = seed + offset = the D10 draw."""
    d = Path(d)
    d.mkdir(parents=True, exist_ok=True)
    trials, source_of = [], {}
    for d10, s in seeds.items():
        rec = json.loads((D10_RECORDS / f"{d10}.json").read_text(encoding="utf-8"))
        draw = rec["plan_meta"]["seed"]
        if s + offset != draw:
            raise ValueError(f"seed {s} + offset {offset} != D10 draw {draw}")
        plan = json.loads((D10_PLANS / f"seq_{draw}.json").read_text(encoding="utf-8"))
        moves = plan["meta"]["moves"]
        rule = PIPE.DrawRule("inverse_of_g4_draw", offset=offset, length=6)
        sc = PIPE.make_scramble(rule, draw)
        x = cubie_from_record(sc["cubie"])
        g6 = {"schema": PIPE.SPEC_SCHEMA, "status": "PLANNED_NOT_COMPILED",
              "label": "TEST FIXTURE (D49): a D10 six-move plan seen as a solve of its inverse; not a G6 plan",
              "trial_seed": s, "r": 0, "draw_rule": asdict(rule), "draw_seed": draw,
              "draw_collisions": PIPE.draw_collisions([draw]), "scramble": sc,
              "solver": {"status": "fixture", "length": 6, "reproducible": True, "timed_out": False, "settings": None,
                         "solution": moves},
              "solution": moves, "alternatives": [], "recolouring": Recolouring(x, sc["moves"]).to_record(),
              "allowed": {"tag": PIPE.ALLOWED_D10["tag"], "k": 8, "exclude_ranks": list(PIPE.ALLOWED_D10["exclude_ranks"])},
              "checks": PIPE.solution_checks(sc, moves), "counts": PIPE.plan_counts(plan["steps"]), "pipeline_s": 0.0}
        spec = {"meta": dict(plan["meta"]), "plan_cost": plan["plan_cost"], "steps": plan["steps"],
                "unrun_edges": plan["unrun_edges"], "g6": g6}
        sp = d / f"spec_{s}.json"
        sp.write_text(json.dumps(spec), encoding="utf-8")
        cp = d / f"plan_{s}.json"
        cp.write_text(json.dumps(PIPE.attach_compile(spec, {"ops": plan["ops"], "fail": None,
                                                            "search": plan.get("search")})), encoding="utf-8")
        tid = f"g6f_{s}"
        source_of[tid] = d10
        trials.append({"exp": exp, "tid": tid, "seed": s, "hold": rec["hold"], "scored": mode == "scored",
                       "draw_rule": asdict(rule), "draw_seed": draw, "r": 0,
                       "scramble": {"cubie": sc["cubie"], "moves": sc["moves"]}, "solution": moves,
                       "plan_spec": sp.name, "plan_spec_sha256": _sha(sp), "plan": cp.name, "plan_sha256": _sha(cp)})
    summ = {"meta": {"seeds": [t["draw_seed"] for t in trials], "specs": [], "driver": "TEST FIXTURE (not a compile)", GD.PLANNER_DATA_FIELD: dict(GD.PLANNER_DATA)},
            "records": [{"j": j, "moves": t["solution"], "fail": None} for j, t in enumerate(trials)],
            "g6_gates": {str(t["draw_seed"]): {"gates_failed": []} for t in trials}, "g6_gates_failed": []}
    sp = d / "compile_summary.json"
    sp.write_text(json.dumps(summ), encoding="utf-8")
    doc = {"mode": mode, "config": base_config(list(seeds.values()), seed_guard, **config_over), "skipped_draws": [],
           "compile_summaries": [{"path": sp.name, "sha256": _sha(sp)}], GD.PLANNER_DATA_FIELD: dict(GD.PLANNER_DATA), "trials": trials}
    return doc, source_of
