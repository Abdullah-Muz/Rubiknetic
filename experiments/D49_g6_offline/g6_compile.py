"""D49 S1 driver: compile G6 solve plans with the G4 round-2 compile semantics (UNSCORED; DRAFT PROPOSAL).

**UNTESTED AGAINST A REAL COMPILE.** Every test of this file replaces the MuJoCo compiler (``compile.Compiler``) by a
fake; no compile was ever run through it. ``--dry-run`` (pure Python: planner only) is the only path exercised end to
end. A real compile needs MuJoCo kinematics, 40-53 CPU-min per ~98-op plan (D48 §1.2), and must not run while a
scored or pilot tour runs (the PR2 pilot runs alone): the driver refuses unless ``--confirm-compile`` is given and no
other G4 job (seq_tour / E9 run.py / compile_batch / run_pilot.sh) is found in ``/proc``.

Problem (D49 finding 2, ``FACT``): ``compile.py --moves`` builds its allowed set from ``--allowed k8`` without rank
exclusions (``compile.py:653-660``), and ``compile_batch.py`` compiles only ``random_scramble(L, seed)`` draws
(``compile_batch.py:62-65``). Neither compiles a G6 solution with the G4 allowed set. Both files are under G4
FROZEN_PATHS (``E9_scored_g4/run.py`` lines 121-160) and are not edited.

How (``FACT``: what this code does). ``compile_batch.py`` is loaded read-only from source under a private module name
(bytecode writing off, nothing written next to it). The driver then calls compile_batch's OWN worker initialiser
``_init(k, exclude_ranks)`` -- so the allowed set (``PL.run_edges() | greedy_edges(k, exclude_ranks)``), the graph
(``PL.load("coax")``) and the compiler (``CP.Compiler()``, default 10 mm carry stand gate) are built by the frozen code
itself -- and runs a per-plan function that is ``compile_batch._one`` / ``_one_inner`` line for line, except that the
move string is SUPPLIED instead of drawn by ``random_scramble(L, seed)``. Round-2 semantics are fixed constants
(``G4_R2``), as in the pilot_r2 README compile command: ``--k 8 --exclude-ranks 5,6,8 --allowed-tag k8-x568-sg10``.

Equivalence with compile_batch (argument on paper; each line is also a unit test in ``test_d49_compile.py``):
  E1 allowed set: compile_batch ``_init(8, [5, 6, 8])`` (``_ints("5,6,8")`` is that list) -> the same function is
     called with the same arguments, so ``W["allow"]`` is the same set (test: equal to ``allowed_set(8, [5,6,8])``,
     to ``g6_pipeline.Planner()``'s set, run edges + ranks 1-4, 7, and no rank 5, 6, 8 edge).
  E2 compiler: ``CP.Compiler()`` with no argument in both (stand gate ``CARRY_STAND_GATE_MM = 10.0``, compile.py:137,
     187); P1 continuity (``CONTINUITY_TOL = 0.2``, compile.py:71) and ``MAX_EXPANSIONS = 400`` are module constants
     applied inside ``Compiler.compile`` unconditionally -- no argument can change them (test: the fake compiler
     receives identical constructor arguments, i.e. none).
  E3 planner call: ``PL.plan(W["B"], W["G"], W["start"], mv, allowed=W["allow"])`` with ``mv = parse(moves)``; for a
     G4 draw ``parse(" ".join(map(str, random_scramble(6, seed))))`` equals ``random_scramble(6, seed)`` element by
     element (test, every pilot_r2 draw and 200 random draws).
  E4 compile call: ``W["C"].compile(p["steps"])`` with the planner's own steps (test: identical argument lists).
  E5 output: the same summary record (``j, moves, cost, n_ops, fail, unrun_edges, min_pose_clear_m, search, branches,
     s``; ``_min_pose`` is compile_batch's) and, with ``--keep``, the same file ``seq_<seed>.json`` written by the same
     ``json.dumps(out, default=float)`` (test: byte-identical to the committed round-2 plans
     ``results/compiled/pilot_r2/seq_528151-528162.json`` when the fake compiler returns their recorded ops).
  E6 process model: ``Pool(workers, initializer=_init, initargs=(k, excl))`` and one plan per task, as compile_batch.
Deliberate differences (none reaches the compiler): (D1) moves supplied; (D2) a G6 plan file gets one extra trailing
key ``g6`` (provenance: spec hash, draw, solution, scramble), removable to recover the compile_batch layout byte for
byte; (D3) never overwrites a plan file (compile_batch does); (D4) after compiling, a G6 gate: turn ops = solution, and
the pilot_r2 ``check_plans.check_plan`` gates G2-G5 (tag, 10 mm gate recorded, no rank 5/6/8 edge, no 2*pi wrap
mismatch, P1 continuity 0.2 rad) with its G1 moves check replaced by "meta.moves = the G6 solution"; (D5) the summary
meta records driver and spec hashes.
``ASSUMPTION`` (shared with compile_batch, not introduced here): a worker's Compiler is reused across plans and a
plan's result does not depend on which plans that worker compiled before (``compile`` resets its search memo; the
stand scene is a lazily built cache).

Usage (WSL, worktree root, PYTHONPATH=src):
  python -B experiments/D49_g6_offline/g6_compile.py --specs a.json,b.json --keep DIR --out SUMMARY.json --dry-run
  python -B experiments/D49_g6_offline/g6_compile.py --specs ... --keep DIR --out SUMMARY.json --workers 3 \
      --confirm-compile                                  # UNTESTED: real MuJoCo compile, run only when allowed
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import sys
import time
import types
from collections import Counter
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import d49_readonly as RO  # noqa: E402

from rubiknetic.cube_logic import parse, to_string  # noqa: E402

D28 = RO.REPO / "experiments" / "D28_g4_planner"
CB_PATH = D28 / "compile_batch.py"
CHECK_PLANS_PATH = RO.REPO / "experiments" / "E9_scored_g4" / "pilot_r2" / "check_plans.py"
COMPILED_DIR = D28 / "results" / "compiled"
# sha256 of compile_batch.py at main da155ab (the code the round-2 plans were compiled with, P-196); a change of the
# frozen file invalidates the equivalence argument above and the tests say so.
CB_SHA256 = "d50f7def717016f46e1c984a86e89223fc4eaefd3d71f00f86d684b7594e2113"

G4_R2 = {"k": 8, "exclude_ranks": [5, 6, 8], "allowed_tag": "k8-x568-sg10", "gate_mm": 10.0, "tol_rad": 0.2}
R2_NOTE = ("G4 pre-freeze pilot round 2 (P-193 (b),(e)); allowed = run + greedy ranks 1-4,7; 10 mm carry stand gate "
           "(P-188 G-1 c); P1 continuity 0.2 rad (P-195)")
G6_NOTE = ("G6 solve-plan compile (D49 g6_compile; UNSCORED); allowed = run + greedy ranks 1-4,7; 10 mm carry stand "
           "gate (P-188 G-1 c); P1 continuity 0.2 rad (P-195)")
CPU_S_PER_OP = (24.2, 32.2)            # D48 §1.1: CPU-s per compiled op, one process per plan (FACT, 3 summaries)
COMPILE_RSS_GB = 0.66                  # pilot_r2 README: a gated compile uses about 659 MB per process (D39, D42)
G4_JOB_MARKERS = ("seq_tour.py", "E9_scored_g4/run.py", "compile_batch.py", "run_pilot.sh", "g6_compile.py")
COMPILED_SCHEMA = "d49-g6-compiled-v1"
# Decision G-25 (open; review R15): the S1 pass / RCA line for the stage-S specs. STRICT DEFAULT "all": S1 reads PASS
# only if every plan compiled and passed the G6 gate; anything else is RCA (option b, >= 8/10, is not implemented).
S1_PASS_RULES = ("all",)
S1_PASS_RULE = "all"

_CB: dict[str, types.ModuleType] = {}


# ----------------------------------------------------------------------------------------------- read-only loading
def load_compile_batch(compile_module: types.ModuleType | None = None,
                       name: str = "d49_ro_compile_batch") -> types.ModuleType:
    """Load compile_batch.py from source under ``name`` (bytecode off). ``compile_module``: a stand-in for the D28
    ``compile`` module (tests, dry run) put in ``sys.modules["compile"]`` only during the load; None = the real
    compile.py (imports MuJoCo)."""
    prev_dwb, prev_path = sys.dont_write_bytecode, list(sys.path)
    missing = object()
    saved = sys.modules.get("compile", missing)
    sys.dont_write_bytecode = True
    try:
        if str(D28) not in sys.path:
            sys.path.insert(0, str(D28))
        if compile_module is not None:
            sys.modules["compile"] = compile_module
        spec = importlib.util.spec_from_file_location(name, str(CB_PATH))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = prev_dwb
        if compile_module is not None:
            if saved is missing:
                sys.modules.pop("compile", None)
            else:
                sys.modules["compile"] = saved
        if compile_module is not None:
            sys.path[:] = prev_path
    return mod


def use_compile_batch(mod: types.ModuleType) -> None:
    """Select the compile_batch module the worker functions use (tests inject a copy loaded with a fake compiler)."""
    _CB["mod"] = mod


def _cb() -> types.ModuleType:
    if "mod" not in _CB:
        _CB["mod"] = load_compile_batch()
    return _CB["mod"]


class _NoCompile(types.ModuleType):
    """Stand-in ``compile`` module for the dry run: any use of the compiler is an error."""

    def __init__(self):
        super().__init__("compile")

    class Compiler:  # noqa: D106
        def __init__(self, *a, **k):
            raise RuntimeError("dry run: the compiler must not be constructed")


def sha256_file(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ------------------------------------------------------------------------------------------------------------ tasks
class Task(NamedTuple):
    j: int
    moves: str
    seed: int
    keep: str | None
    tag: str
    note: str
    g6: dict | None = None


def task_from_spec(spec: dict, j: int, keep: str | None, note: str = G6_NOTE, spec_path: str | None = None,
                   spec_sha256: str | None = None) -> Task:
    """A compile task for a D49 plan spec: moves = the G6 solution (must equal meta.moves), seed = the G6 draw."""
    g = spec.get("g6") or {}
    sol = g.get("solution")
    if not sol or spec.get("meta", {}).get("moves") != sol:
        raise ValueError("spec has no solution or meta.moves != g6.solution")
    if to_string(parse(sol)) != sol:
        raise ValueError("solution string is not in canonical form")
    draw = g.get("draw_seed")
    if not isinstance(draw, int):
        raise ValueError("spec has no integer g6.draw_seed")
    prov = {"schema": COMPILED_SCHEMA, "label": "UNSCORED DRAFT (D49 g6_compile)", "spec_path": spec_path,
            "spec_sha256": spec_sha256, "trial_seed": g.get("trial_seed"), "r": g.get("r"),
            "draw_rule": g.get("draw_rule"), "draw_seed": draw, "solution": sol, "scramble": g.get("scramble"),
            "recolouring": g.get("recolouring"), "solver": {k: (g.get("solver") or {}).get(k)
                                                             for k in ("settings", "status", "length", "reproducible")},
            "spec_allowed": g.get("allowed"), "compile_semantics": dict(G4_R2)}
    return Task(j, sol, draw, keep, G4_R2["allowed_tag"], note, prov)


# ----------------------------------------------------------------------------------------------- worker (mirror)
def _init(k: int, exclude_ranks) -> None:
    """compile_batch's own initialiser on the selected compile_batch module (E1, E2, E6)."""
    _cb()._init(k, exclude_ranks)


def compile_one(task: Task) -> dict:
    """Mirror of compile_batch._one: a harness exception is recorded, not raised (D1: moves from the task)."""
    try:
        return _compile_one_inner(task)
    except Exception as ex:                       # record, do not kill the batch
        import traceback
        return {"j": task.j, "moves": task.moves,
                "fail": {"kind": "harness", "why": repr(ex), "tb": traceback.format_exc()[-800:]}, "s": 0.0}


def plan_file(keep: str | Path, seed: int) -> Path:
    return Path(keep) / f"seq_{seed}.json"


def _compile_one_inner(task: Task) -> dict:
    """compile_batch._one_inner line for line with ``mv = parse(task.moves)`` instead of ``random_scramble(L, seed)``
    (E3-E5); plus D2 (trailing g6 key) and D3 (no overwrite)."""
    CB = _cb()
    W = CB.W
    j, moves, seed, keep, tag, note, g6 = task
    t = time.perf_counter()
    mv = parse(moves)
    moves = " ".join(map(str, mv))
    p = CB.PL.plan(W["B"], W["G"], W["start"], mv, allowed=W["allow"])
    if p is None:
        return {"j": j, "moves": moves, "fail": {"kind": "graph"}, "s": time.perf_counter() - t}
    c = W["C"].compile(p["steps"])
    rec = {"j": j, "moves": moves, "cost": p["cost"], "n_ops": len(c["ops"]), "fail": c["fail"],
           "unrun_edges": [list(map(str, s["edge"])) for s in p["steps"] if s["edge"] not in W["RUN"]],
           "min_pose_clear_m": CB._min_pose(c["ops"]), "search": c.get("search"),
           "branches": [o["plan"].get("branch") for o in c["ops"] if "branch" in o["plan"]],
           "s": round(time.perf_counter() - t, 1)}
    if keep:
        out = {"meta": {"moves": moves, "allowed": tag, "seed": seed, "note": note},
               "plan_cost": p["cost"], "steps": p["steps"], "unrun_edges": rec["unrun_edges"], **c}
        if g6 is not None:
            out["g6"] = {**g6, "status": "COMPILED" if c["fail"] is None else "COMPILE_FAILED"}
        Path(keep).mkdir(parents=True, exist_ok=True)
        with open(plan_file(keep, seed), "x", encoding="utf-8", newline="") as fh:     # D3: never overwrite
            fh.write(json.dumps(out, default=float))
    return rec


# ---------------------------------------------------------------------------------------------- post-compile gate
def _load_check_plans():
    """pilot_r2 check_plans.py, read-only (it imports E9 run.py and make_trials as ``run`` / ``make_trials``; its
    sys.path insertions are undone after the load so that they shadow nothing later)."""
    prev = list(sys.path)
    try:
        return RO.load_frozen(CHECK_PLANS_PATH, "d49_ro_check_plans_r2")
    finally:
        sys.path[:] = prev


def reference_qA0():
    """A's start posture as check_plans derives it: unique first-op nomA over the committed D10 and round-2 plans."""
    CPL = _load_check_plans()
    files = sorted((COMPILED_DIR / "pilot_d10").glob("seq_*.json")) + sorted((COMPILED_DIR / "pilot_r2").glob(
        "seq_*.json"))
    qs = CPL.start_postures(files)
    if len(qs) != 1:
        raise RuntimeError(f"A start posture not unique over committed plans: {len(qs)}")
    return list(next(iter(qs)))


def gate_compiled(plan: dict, expected_moves: str, qA0=None) -> dict:
    """G6 static gate on a compiled plan: check_plans.check_plan G2-G5 with the round-2 values, its G1 six-move check
    replaced by meta.moves == expected_moves, plus compiled turn ops == expected moves."""
    CPL = _load_check_plans()
    qA0 = qA0 if qA0 is not None else reference_qA0()
    a = argparse.Namespace(allowed_tag=G4_R2["allowed_tag"], gate_mm=G4_R2["gate_mm"], tol=G4_R2["tol_rad"])
    excl = CPL.excluded_edges(G4_R2["exclude_ranks"])
    meta = plan.get("meta") or {}
    seed = meta.get("seed")
    res = CPL.check_plan(plan, seed, qA0, a, excl)
    fails = [f for f in res["gates_failed"] if not f.startswith("G1 meta.moves")]   # six-move rule: not G6's
    if meta.get("moves") != expected_moves:
        fails.append(f"G1-G6 meta.moves {meta.get('moves')!r} != solution {expected_moves!r}")
    turns = [str(o.get("move")) for o in plan.get("ops") or [] if o.get("op") == "turn"]
    if plan.get("fail") is None and turns != [str(m) for m in parse(expected_moves)]:
        fails.append("G6 compiled turn ops != solution")
    return {**res, "gates_failed": fails}


def s1_reading(summary: dict) -> dict:
    """The S1 reading of a compile summary under S1_PASS_RULE (G-25 open; strict default "all")."""
    if S1_PASS_RULE not in S1_PASS_RULES:
        raise ValueError(f"S1_PASS_RULE {S1_PASS_RULE!r} not in {S1_PASS_RULES}")
    n = (summary.get("meta") or {}).get("n", 0)
    ok = summary.get("compiled_ok", 0)
    gates = list(summary.get("g6_gates_failed") or [])
    passed = n > 0 and ok == n and not gates
    return {"rule": S1_PASS_RULE, "plans": n, "compiled_ok": ok, "g6_gates_failed": gates,
            "result": "PASS" if passed else "RCA",
            "note": "decision G-25 open; strict default: every plan must compile and pass the G6 gate, else RCA"}


# -------------------------------------------------------------------------------------------------------- estimate
def estimate(n_ops_per_plan: list[int], workers: int) -> dict:
    """CPU and wall estimate (INFERENCE; D48 §1.1 linear model, 24.2-32.2 CPU-s per compiled op, one plan per
    process): wall = makespan of longest-first assignment of plans to ``workers`` processes."""
    lo, hi = CPU_S_PER_OP
    cpu = [(n * lo, n * hi) for n in n_ops_per_plan]

    def makespan(vals):
        loads = [0.0] * max(1, workers)
        for v in sorted(vals, reverse=True):
            i = loads.index(min(loads))
            loads[i] += v
        return max(loads) if vals else 0.0

    return {"plans": len(n_ops_per_plan), "ops_total": sum(n_ops_per_plan), "cpu_s_per_op": list(CPU_S_PER_OP),
            "cpu_min_per_plan": [[round(a / 60, 1), round(b / 60, 1)] for a, b in cpu],
            "cpu_h_total": [round(sum(a for a, _ in cpu) / 3600, 2), round(sum(b for _, b in cpu) / 3600, 2)],
            "workers": workers, "wall_h": [round(makespan([a for a, _ in cpu]) / 3600, 2),
                                           round(makespan([b for _, b in cpu]) / 3600, 2)],
            "rss_gb": round(COMPILE_RSS_GB * min(workers, max(1, len(n_ops_per_plan))), 2),
            "label": "INFERENCE: D48 linear model; full-length plans never compiled (S1)"}


def dry_run(tasks: list[Task], workers: int, specs: list[dict] | None = None) -> dict:
    """Plan every task with compile_batch's own allowed set and planner (pure Python; no compiler is constructed) and
    estimate the compile cost. Returns the report (also printed by main)."""
    CB = load_compile_batch(_NoCompile(), name="d49_ro_compile_batch_dry")
    B, G, start = CB.PL.load("coax")
    RUN = CB.PL.run_edges()
    allow = CB.allowed_set(G4_R2["k"], G4_R2["exclude_ranks"])
    rows, n_ops = [], []
    for i, t in enumerate(tasks):
        mv = parse(t.moves)
        p = CB.PL.plan(B, G, start, mv, allowed=allow)
        row = {"j": t.j, "seed": t.seed, "moves": t.moves, "n_moves": len(mv), "plannable": p is not None,
               "plan_file": str(plan_file(t.keep, t.seed)) if t.keep else None,
               "plan_file_exists": bool(t.keep) and plan_file(t.keep, t.seed).exists()}
        if p is not None:
            kinds = Counter(s["kind"] for s in p["steps"])
            row.update({"cost": list(p["cost"]), "n_ops": len(p["steps"]), "handoffs": kinds.get("handoff", 0),
                        "reorients": kinds.get("reorient", 0), "turns": kinds.get("turn", 0),
                        "unrun_edges": sum(s["edge"] not in RUN for s in p["steps"])})
            n_ops.append(len(p["steps"]))
            if specs is not None and "steps" in specs[i]:
                row["spec_steps_equal"] = json.loads(json.dumps(p["steps"])) == specs[i]["steps"]
        rows.append(row)
    return {"mode": "dry-run", "label": "UNSCORED; planner only; nothing compiled", "semantics": dict(G4_R2),
            "compile_batch_sha256": sha256_file(CB_PATH), "compile_batch_sha256_expected": CB_SHA256,
            "plans": rows, "estimate": estimate(n_ops, workers),
            "problems": [f"seed {r['seed']}: not plannable" for r in rows if not r["plannable"]]
            + [f"seed {r['seed']}: plan file exists ({r['plan_file']})" for r in rows if r["plan_file_exists"]]
            + [f"seed {r['seed']}: spec steps differ from the round-2 re-plan" for r in rows
               if r.get("spec_steps_equal") is False]}


# ----------------------------------------------------------------------------------------------------- safety
def other_g4_jobs(proc: Path = Path("/proc"), self_pid: int | None = None) -> list[str]:
    """Command lines of running G4/compile jobs (read-only scan of /proc/*/cmdline). A missing /proc is reported as a
    blocking entry (the check must not pass because it could not look)."""
    self_pid = os.getpid() if self_pid is None else self_pid
    out = []
    if not proc.is_dir():
        return [f"cannot scan {proc} for running jobs (not a directory); refusing rather than assuming none"]
    for d in proc.iterdir():
        if not d.name.isdigit() or int(d.name) == self_pid:
            continue
        try:
            cmd = (d / "cmdline").read_bytes().replace(b"\0", b" ").decode("utf-8", "replace").strip()
        except OSError:
            continue
        if any(m in cmd for m in G4_JOB_MARKERS):
            out.append(f"{d.name}: {cmd[:200]}")
    return out


# --------------------------------------------------------------------------------------------------------- CLI
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="D49 G6 compile driver (G4 round-2 semantics; UNTESTED real compile)")
    ap.add_argument("--specs", help="comma-separated D49 plan spec files")
    ap.add_argument("--moves", help="a move string to compile instead of specs (development; needs --seed)")
    ap.add_argument("--seed", type=int, help="meta.seed / file name for --moves")
    ap.add_argument("--keep", required=True, help="directory for seq_<draw>.json plan files (never overwritten)")
    ap.add_argument("--out", required=True, help="summary JSON (never overwritten)")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--note", default=None)
    ap.add_argument("--dry-run", action="store_true", help="plan and estimate only; no compiler")
    ap.add_argument("--confirm-compile", action="store_true", help="required for a real (MuJoCo) compile")
    ap.add_argument("--allow-concurrent", action="store_true", help="skip the running-G4-job check (not advised)")
    return ap


def _tasks_from_args(a) -> tuple[list[Task], list[dict] | None, list[dict]]:
    if bool(a.specs) == bool(a.moves):
        raise SystemExit("give exactly one of --specs or --moves")
    if a.moves:
        if a.seed is None:
            raise SystemExit("--moves needs --seed")
        mv = parse(a.moves)
        return [Task(0, " ".join(map(str, mv)), a.seed, a.keep, G4_R2["allowed_tag"], a.note or G6_NOTE)], None, []
    tasks, specs, prov = [], [], []
    for j, f in enumerate(x for x in a.specs.split(",") if x.strip()):
        p = Path(f)
        spec = json.loads(p.read_text(encoding="utf-8"))
        sha = sha256_file(p)
        tasks.append(task_from_spec(spec, j, a.keep, a.note or G6_NOTE, str(p), sha))
        specs.append(spec)
        prov.append({"spec": str(p), "sha256": sha})
    seeds = [t.seed for t in tasks]
    if len(set(seeds)) != len(seeds):
        raise SystemExit("duplicate draw seeds (plan file names would collide)")
    return tasks, specs, prov


def main(argv=None) -> int:
    a = build_parser().parse_args(argv)
    out = Path(a.out)
    tasks, specs, prov = _tasks_from_args(a)
    if a.dry_run:
        rep = dry_run(tasks, a.workers, specs)
        for r in rep["plans"]:
            print(f"[dry-run] seed {r['seed']}: {r['n_moves']} moves, plannable {r['plannable']}, ops {r.get('n_ops')}"
                  f" (h {r.get('handoffs')}, ro {r.get('reorients')}, t {r.get('turns')}) -> {r['plan_file']}")
        e = rep["estimate"]
        print(f"[dry-run] would compile {e['plans']} plans, {e['ops_total']} ops, k {G4_R2['k']} exclude "
              f"{G4_R2['exclude_ranks']} tag {G4_R2['allowed_tag']} gate {G4_R2['gate_mm']} mm; CPU "
              f"{e['cpu_h_total'][0]}-{e['cpu_h_total'][1]} h; wall on {a.workers} workers {e['wall_h'][0]}-"
              f"{e['wall_h'][1]} h; RSS about {e['rss_gb']} GB (INFERENCE, D48)")
        for pr in rep["problems"]:
            print(f"[dry-run] PROBLEM {pr}")
        print(json.dumps({k: rep[k] for k in ("semantics", "estimate", "problems")}, indent=1))
        return 0 if not rep["problems"] else 1
    # ---- real compile: UNTESTED against MuJoCo ----
    if not a.confirm_compile:
        print("refused: a real compile needs MuJoCo kinematics and about 40-53 CPU-min per full plan; run --dry-run "
              "first and pass --confirm-compile only when no pilot or scored tour runs", file=sys.stderr)
        return 2
    if out.exists() or any(plan_file(t.keep, t.seed).exists() for t in tasks):
        print("refused: summary or a plan file exists (never overwritten)", file=sys.stderr)
        return 2
    jobs = [] if a.allow_concurrent else other_g4_jobs()
    if jobs:
        print("refused: other G4 jobs are running:\n  " + "\n  ".join(jobs), file=sys.stderr)
        return 3
    return run_compile(tasks, a.workers, out, prov, a.note)


def run_compile(tasks: list[Task], workers: int, out: Path, prov: list[dict], note: str | None,
                pool_factory=None) -> int:
    """compile_batch.main's loop and summary (E5, E6) over supplied tasks. ``pool_factory`` (tests): a callable
    (workers, initializer, initargs) -> context manager with imap_unordered; default multiprocessing.Pool."""
    if pool_factory is None:                       # pragma: no cover - real path, UNTESTED
        from multiprocessing import Pool
        _cb()                                      # load the real compile_batch (MuJoCo) before forking

        def pool_factory(w, initializer, initargs):
            return Pool(w, initializer=initializer, initargs=initargs)
    t0 = time.time()
    recs = []
    with pool_factory(workers, _init, (G4_R2["k"], list(G4_R2["exclude_ranks"]))) as pool:
        for r in pool.imap_unordered(compile_one, tasks):
            recs.append(r)
            print(r["j"], r["moves"], "FAIL" if r["fail"] else "ok", r["fail"] or "", r.get("cost"), r["s"],
                  flush=True)
    recs.sort(key=lambda r: r["j"])
    gates = {}
    for t in tasks:
        f = plan_file(t.keep, t.seed) if t.keep else None
        if f is not None and f.exists():
            gates[str(t.seed)] = gate_compiled(json.loads(f.read_text(encoding="utf-8")), t.moves)
    fails = [r for r in recs if r["fail"]]
    meta = {"n": len(tasks), "k": G4_R2["k"], "runtime_s": round(time.time() - t0, 1), "note": note or G6_NOTE,
            "seeds": [t.seed for t in tasks], "exclude_ranks": list(G4_R2["exclude_ranks"]),
            "allowed_tag": G4_R2["allowed_tag"], "workers": workers, "driver": "D49 g6_compile.py (UNSCORED)",
            "compile_batch_sha256": sha256_file(CB_PATH), "specs": prov}
    summary = {"meta": meta, "compiled_ok": len(tasks) - len(fails),
               "fail_by_kind": {f"{k[0]}: {k[1]}": v for k, v in Counter(
                   (r["fail"]["kind"], r["fail"].get("why")) for r in fails).most_common()},
               "records": recs, "g6_gates": gates,
               "g6_gates_failed": sorted(s for s, g in gates.items() if g["gates_failed"])}
    summary["s1_reading"] = s1_reading(summary)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "x", encoding="utf-8") as fh:
        fh.write(json.dumps(summary, indent=1, default=float))
    print("COMPILED_OK", summary["compiled_ok"], "/", len(tasks), summary["fail_by_kind"],
          "G6 gates failed", summary["g6_gates_failed"], meta["runtime_s"], "s")
    return 0 if not fails and not summary["g6_gates_failed"] else 1


if __name__ == "__main__":
    sys.exit(main())
