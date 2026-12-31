"""D49 C4 TEST SUPPORT: a FAKE executor and G6 fixture trials for the G6 runner (``g6_exec.py``).

UNSCORED. NOT AN EXECUTOR. Nothing here steps a simulation, imports MuJoCo or runs a controller. ``FakeExecutor``
replays six tours made from committed records of round 4 (``pilot_r4/run/results/PR4``: today's robot, which aims and
has the more patient drop check, P-277; read in place, never modified) through the executor interface the runner uses,
so that the runner's bookkeeping (manifest, STARTS chain, ledger, resume, memory gate, compute cap) and the C5 verdict
can be exercised end to end.

THE NAMES. Until 2026-12-31 the six tours were those of round D10, and many tests, reviewers' tests too, know them by
those names. The names stayed (``D10_TIDS``, ``d10_fixture_trials``, offset 500000), the tours behind them did not:
s28145 ... s28150 stand for the tours s28173 ... s28178 of round 4 (``TOUR_OF``). Their draws are 28 higher, so the
draw rule of a fixture has the offset asked for plus 28 (``SHIFT``).
THE FAILURES. All ten tours of round 4 passed. s28145 and s28146 are such tours as recorded. s28147 to s28150 are
MADE UP from good ones: cut off at a release to arm B with the decision "drop" written in, s28147 also with a contact
between the arms in its first carry (``stopped_tour``). They say nothing about how today's robot fails.

Outcomes per trial id:

  "replay"         the tour as above (s28145 / s28146 complete their plans; s28147-s28150 end in a SAFE_STOP)
  "harness_error"  an exception after the first control step (the runner writes a failing harness record)
  "interrupt"      MemoryError after the first control step (the runner stops: an interruption, no record)
  "interrupt_once" as "interrupt" the first time (a marker file in ``state_dir``), then "replay"
  "oserror"        OSError after the first control step (interruption)
  "load_error"     an exception before the first control step, every attempt (load error: retried, then interruption)
  "void"           the tour's record with ``void`` set (the runner's void policy fails it)

The seed guard of ``seq_tour.scored_tour`` / ``seq_tour.run`` is emulated from copies (``SEEDS_OK_COPY``,
``RUNNER_ENV_COPY``, ``RETRY_MAX_TOUR_COPY``) that a test checks against the frozen source by a static parse.

The fixture trials (``d10_fixture_trials``) treat each six-move plan of round 4 as a G6 "solve" of the inverse scramble
(draw rule ``inverse_of_g4_draw``; a fixture kind of ``g6_pipeline``): physically identical to the recorded tour (the cube
is home at t0 and executes the six moves), logically recoloured to X = inverse(sequence). They are NOT G6 plans.
"""
from __future__ import annotations

import copy
import functools
import hashlib
import json
import os
from dataclasses import asdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
import d49_readonly as RO  # noqa: E402
import g6_draws as GD, g6_pipeline as PIPE  # noqa: E401,E402

from rubiknetic.cube_logic import SOLVED, parse  # noqa: E402
from rubiknetic.g6.cube import Recolouring, cubie_from_record, cubie_record  # noqa: E402

D10_RECORDS = RO.REPO / "experiments" / "E9_scored_g4" / "pilot_d10" / "run" / "results" / "D10"
D10_TIDS = ("s28145", "s28146", "s28147", "s28148", "s28149", "s28150")          # names of the fixture tours, see THE NAMES above
R4_RECORDS = RO.REPO / "experiments" / "E9_scored_g4" / "pilot_r4" / "run" / "results" / "PR4"
R4_PLANS = RO.REPO / "experiments" / "D28_g4_planner" / "results" / "compiled" / "pilot_r4"
SHIFT = 28
TOUR_OF = {t: f"s{int(t[1:]) + SHIFT}" for t in D10_TIDS}
STOPS = {"s28147": 20, "s28148": 9, "s28149": 13, "s28150": 7}                    # made-up: the release to arm B (plan step) that "drops" the cube
SEEDS_OK_COPY = ((29875, 29899), (28100, 28199))     # seq_tour.SEEDS_OK (static-parse test)
RUNNER_ENV_COPY = "E9_SCORED_G4_RESULTS"            # seq_tour.RUNNER_ENV (static-parse test)
RETRY_MAX_TOUR_COPY = 3                             # seq_tour.RETRY_MAX_TOUR (static-parse test)
# fields the G4 runner added to the records (metadata(), run_job(), write_trial_files()); an executor record never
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


def stopped_tour(rec: dict, op: int, contact: bool = False) -> dict:
    """MADE UP: the good tour ``rec`` cut off at plan step ``op``, a release to arm B, where the program decides "drop" and stops. ``contact``:
    the first carry also gets a contact between the arms. The steps before stay as recorded."""
    r = copy.deepcopy(rec)
    done = r["ops"][:op]
    assert r["ops"][op] == "b_receive" and r["ops_completed"] == len(r["ops"])
    k = sum(o in ("a_receive", "b_receive") for o in done) + 1
    turns = [o.partition(":")[2] for o in done if o.startswith("turn:")]

    def until(d: dict, last: str) -> dict:
        names = list(d)
        return {n: d[n] for n in names[:names.index(last) + 1]}
    seen = next(a for a in r["A7d_log"] if a["k"] == k)
    look = {**seen["windows"][0], "mean_N": 0.02, "slope_N_s": 0.1, "apB_mm": 40.0, "apB_in_band": False, "decision": "drop"}
    entry = {**{q: v for q, v in seen.items() if q != "fingers_waited"}, "result": "drop", "windows": [look], "mean_N": 0.02, "slope_N_s": 0.1,
             "t_decision": look["t1"], "present_rule": {"result": "drop", "t": look["t1"]}}
    end = r["phase_end_core_pose"][f"H4_{k}"]["t"] + 1.0
    r["phases"] = until(r["phases"], f"H4_{k}")
    r["phases"]["SAFE_STOP"] = {**{q: v for q, v in r["phases"][f"H4_{k}"].items() if q != "gripper_angle_at_release_rad"}, "sim_s": 1.0}
    r["phase_end_core_pose"] = until(r["phase_end_core_pose"], f"H4_{k}")
    r["phase_end_core_pose"]["SAFE_STOP"] = {**r["phase_end_core_pose"][f"H4_{k}"], "t": end}
    r["handoff_logs"] = until(r["handoff_logs"], str(k))
    r["handoff_logs"][str(k)] = {**{q: v for q, v in r["handoff_logs"][str(k)].items()}, "A7d": [entry]}
    r["A7d_log"] = [a for a in r["A7d_log"] if a["k"] < k] + [entry]
    r["stages"] = r["stages"][:[s["k"] for s in r["stages"]].index(f"z{k}") + 1]
    r["turn_logs"] = {q: v for q, v in list(r["turn_logs"].items())[:len(turns)]}
    r["turn_places"] = {q: v for q, v in r["turn_places"].items() if q.partition("_")[2] in r["turn_logs"]}
    r["carry_logs"] = {q: v for q, v in r["carry_logs"].items() if int(q) < op}
    r["online_decisions"] = [d for d in r["online_decisions"] if d["t"] <= seen["t_sep"]]
    r.update(ops_completed=op, handoffs_completed=k - 1, state_label="UNKNOWN", sim_time_s=end,
             safe_stop={"k": k, "op": op, "reason": "A7d: drop suspected", "t": look["t1"], "state": "UNKNOWN"},
             final_observed_state=cubie_record(SOLVED.apply_all(parse(" ".join(turns)))),
             magnets={**r["magnets"], "steps": round(end / 0.0005), "sim_steps": round(end / 0.0005)})
    if contact:
        next(v for q, v in r["phases"].items() if q.startswith("C2_carry"))["arm_arm"] = 3
    return r


@functools.lru_cache(maxsize=None)
def _tour_text(tid: str) -> str:
    rec = json.loads((R4_RECORDS / f"{TOUR_OF[tid]}.json").read_text(encoding="utf-8"))
    return json.dumps(stopped_tour(rec, STOPS[tid], contact=tid == "s28147") if tid in STOPS else rec)


def fixture_record(tid: str) -> dict:
    """The record behind the fixture name ``tid`` (a fresh copy)."""
    return json.loads(_tour_text(tid))


class FakeExecutor:
    """TEST FAKE with the runner's executor interface (reset_phase, simulation_started, run_tour, teardown,
    retry_max_tour, artifact_paths). Picklable (module-level class, plain attributes), so it also runs in the
    runner's spawned workers; ``calls`` is only meaningful in-process."""

    def __init__(self, source_of: dict, outcomes: dict | None = None, state_dir=None, records_dir=None,
                 retry_max_tour: int = RETRY_MAX_TOUR_COPY):
        bad = sorted(set((outcomes or {}).values()) - set(OUTCOMES))
        if bad:
            raise ValueError(f"unknown outcomes {bad}")
        assert "pilot_r2" not in str(records_dir)
        self.source_of = dict(source_of)
        self.outcomes = dict(outcomes or {})
        self.state_dir = None if state_dir is None else str(state_dir)
        self.records_dir = None if records_dir is None else str(records_dir)      # None: the fixture tours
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

    def record_of(self, src: str) -> dict:
        return fixture_record(src) if self.records_dir is None else json.loads((Path(self.records_dir) / f"{src}.json").read_text(encoding="utf-8"))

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
        src = self.record_of(self.source_of[tid])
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
    """Writes a plan spec and a compiled plan per fixture tour into ``d`` and returns (trials document, source_of).
    ``seeds`` maps a name of ``D10_TIDS`` to the fixture's trial seed; seed + ``offset`` must be 500000 + the number in the name; the draw is
    ``SHIFT`` higher (THE NAMES, above)."""
    d = Path(d)
    d.mkdir(parents=True, exist_ok=True)
    trials, source_of = [], {}
    for d10, s in seeds.items():
        rec = fixture_record(d10)
        draw = rec["plan_meta"]["seed"]
        if s + offset + SHIFT != draw:
            raise ValueError(f"seed {s} + offset {offset} + {SHIFT} != draw {draw}")
        plan = json.loads((R4_PLANS / f"seq_{draw}.json").read_text(encoding="utf-8"))
        moves = plan["meta"]["moves"]
        rule = PIPE.DrawRule("inverse_of_g4_draw", offset=offset + SHIFT, length=6)
        sc = PIPE.make_scramble(rule, draw)
        x = cubie_from_record(sc["cubie"])
        g6 = {"schema": PIPE.SPEC_SCHEMA, "status": "PLANNED_NOT_COMPILED",
              "label": "TEST FIXTURE (D49): a six-move plan of round 4 seen as a solve of its inverse; not a G6 plan",
              "trial_seed": s, "r": 0, "draw_rule": asdict(rule), "draw_seed": draw,
              "draw_collisions": PIPE.draw_collisions([draw]), "scramble": sc,
              "solver": {"status": "fixture", "length": 6, "reproducible": True, "timed_out": False, "settings": None,
                         "solution": moves},
              "solution": moves, "alternatives": [], "recolouring": Recolouring(x, sc["moves"]).to_record(),
              "allowed": {"tag": PIPE.ALLOWED_G4_R2["tag"], "k": 8, "exclude_ranks": list(PIPE.ALLOWED_G4_R2["exclude_ranks"])},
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
