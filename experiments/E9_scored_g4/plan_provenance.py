"""Freeze-time plan provenance check of the registered scored G4 list (G4 review 1 NR2; UNSCORED tool; the freeze step
is decided, P-192 NR2 a, and this file and its tests are in run.py FROZEN_PATHS).

For every scored trial and every skipped draw of the list it recompiles the draw with the frozen compiler, exactly as
compile_batch does per sequence (compile_batch._init(k, exclude_ranks) then compile_batch._one_inner((0, length,
draw_seed, <temporary dir>, allowed_tag, note)), the same call D39 compile_one.py makes), with the args the list's
provenance records (scored_list.py R10), and compares:
  * a trial: the recompile must plan and compile (fail None), its plan file must be BYTE-IDENTICAL to the hashed plan
    file the trial names, its moves must equal the trial's sequence, and (fault trials) its first eligible fault op
    (P-183 D7) must equal the trial's fault_op;
  * a skipped draw: the recompile must reproduce the listed reason: not_plannable (the planner gives no plan over the
    allowed set), compile_failure (the compile's fail dict equal to the evidence's, and the failed plan file's SHA-256
    equal to it), no_eligible_fault_op (compiles, no operation of the seed's fault kind after the first turn, op kinds
    and plan SHA-256 equal to the evidence's).
  * a draw skipped with path_touches (P-278) or target_out_of_reach (user decision, Y2): the compiler accepts it, so the recompile must plan and compile and give the
    plan file whose SHA-256 the evidence names.
Before the recompile it checks the gap result (P-278), which it takes from its registered place (scored_list.
GAP_RESULT_FILE; the programs' checksum from scored_list.GAP_PROGRAMS; neither is an option):
  * rule R11 of the list, and gap_check.py confirm as a program of its own, both ways;
  * the DECISION_LOG rows the list relies on: the programs' checksum, and with a gap below 5 mm the user's decision;
  * it measures every plan again with gap_check.py measure (a program of its own, about 20 minutes for 30 plans, with the
    plan list of the first measurement, --gap-table) and compares everything but the commit: gaps, words, planner files,
    scene, programs and settings. An edited result, or one of another planner or scene, differs.
It also checks that the compiler code the recompile loaded (every repository source file in sys.modules after the
compile, plus coverage_coax_L6.json) is unchanged from the recorded compiler_commit to HEAD and clean in the work tree.

Why byte identity (not canonical JSON): run.py hashes the plan file's bytes (plan_sha256), so "the hashed plan is what
the frozen compiler gives" is a statement about bytes. compile_batch._one_inner writes json.dumps(out, default=float):
no indent, insertion-ordered keys fixed by the code, float repr (round-trip exact), and no timestamp, runtime, host or
path field in the per-sequence file (the runtime lives only in the batch summary's "s", and compile.py main()'s
meta.runtime_s is not on this path). The bytes are therefore a function of the code, the inputs (draw seed, args) and
the floating-point results. When bytes differ the report also says whether the parsed JSON is equal and gives the
first differing JSON path, as a diagnostic only; a canonical-only match is still a mismatch.

No simulation: static kinematics (MuJoCo model loads and IK) only, as compile_batch. Each compile takes about 18-20 min
and about 0.62 GB (D39: 1079 s / 617 MB for 528146); --workers N runs N compiles at once (N x memory).

Usage (WSL, repo root, OMP_NUM_THREADS=1):
  python experiments/E9_scored_g4/plan_provenance.py [LIST] [--plan-root DIR] [--workers N] [--only KEY ...]
                                                     [--out REPORT.json]
                                                     --gap-table TABLE.json [--gap-work DIR]
  KEY is a trial key "<exp>/<tid>" or a skipped-draw key "skipped/<seed>/r<r>". The report (JSON) goes to --out, or
  to stdout without it.
Exit codes: 0 every check matches, 1 any mismatch or problem, 2 unusable input (unreadable list, unknown --only key).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing
import os
import platform
import resource
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
D28 = REPO / "experiments" / "D28_g4_planner"
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
from experiments.E9_scored_g4 import scored_list as SL  # noqa: E402  (standard library only; no executor import)

GAP_CHECK = REPO / "experiments" / "D64_scored_plan_checks" / "gap_check.py"      # P-239, P-278; run as a program
COMPILER_DATA = ("experiments/D28_g4_planner/results/coverage_coax_L6.json",)   # read by compile_batch.greedy_edges
RESULTS = ("ok", "not_plannable", "compile_failure", "no_eligible_fault_op", "harness_exception", "refused")


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


# ---- the recompile (worker side) -------------------------------------------------------------------------------------
_W: dict = {}


def recompile_real(draw_seed: int, args: dict) -> dict:
    """One draw through the frozen compiler as compile_batch does. Returns {"plannable", "fail", "moves", "bytes"
    (the per-sequence plan file, None when the planner gave no plan), "loaded" (repo files of the loaded modules),
    "wall_s", "peak_rss_mb"} or {"harness": repr} / {"refused": why}."""
    t0 = time.perf_counter()
    if str(D28) not in sys.path:
        sys.path.insert(0, str(D28))
    import compile_batch as CB                       # noqa: E402  (D28 compiler; imports MuJoCo)
    if args.get("carry_stand_gate_mm") != CB.CP.CARRY_STAND_GATE_MM:
        return {"refused": f"args carry_stand_gate_mm {args.get('carry_stand_gate_mm')!r} != the compiler's "
                           f"CARRY_STAND_GATE_MM {CB.CP.CARRY_STAND_GATE_MM!r}: compile_batch cannot compile it"}
    key = (args["k"], tuple(args["exclude_ranks"]))
    try:
        if _W.get("key") != key:
            CB._init(args["k"], tuple(args["exclude_ranks"]))
            _W["key"] = key
        with tempfile.TemporaryDirectory(prefix="g4_plan_prov_") as td:
            rec = CB._one_inner((0, args["length"], draw_seed, td, args["allowed_tag"], args["note"]))
            f = Path(td) / f"seq_{draw_seed}.json"
            data = f.read_bytes() if f.exists() else None
    except Exception as ex:                          # reported as a mismatch, never a reason
        return {"harness": repr(ex)[:500], "wall_s": round(time.perf_counter() - t0, 1)}
    loaded = set()
    own = {Path(__file__).resolve(), Path(SL.__file__).resolve()}     # this tool and the list rules: not the compiler
    for m in list(sys.modules.values()):
        fn = getattr(m, "__file__", None)
        if fn:
            p = Path(fn).resolve()
            if p.is_relative_to(REPO) and p not in own:
                loaded.add(str(p.relative_to(REPO)).replace(os.sep, "/"))
    return {"plannable": "cost" in rec, "fail": rec.get("fail"), "moves": rec.get("moves"), "bytes": data,
            "loaded": sorted(loaded), "wall_s": round(time.perf_counter() - t0, 1),
            "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)}


def _call(job):
    fn, draw_seed, args = job
    return fn(draw_seed, args)


# ---- tasks from the list -----------------------------------------------------------------------------------------------
def skipped_key(s: dict) -> str:
    return f"skipped/{s.get('seed')}/r{s.get('r')}"


def tasks_from_list(doc: dict) -> list[dict]:
    """One task per trial (key "<exp>/<tid>") and per skipped draw (key "skipped/<seed>/r<r>"), in list order."""
    trials = [t for t in doc.get("trials") or [] if isinstance(t, dict)]
    prov = doc.get("compile_provenance") if isinstance(doc.get("compile_provenance"), dict) else {}
    fault_by_seed = {t.get("seed"): t.get("fault") for t in trials}
    out = []
    for t in trials:
        k = f"{t.get('exp')}/{t.get('tid')}"
        out.append({"key": k, "kind": "trial", "seed": t.get("seed"), "r": t.get("r"), "draw_seed": t.get("draw_seed"),
                    "provenance": prov.get(k), "fault": t.get("fault"),
                    "expect": {"result": "ok", "plan": t.get("plan"), "sequence": t.get("sequence"),
                               "fault_op": t.get("fault_op")}})
    for s in doc.get("skipped_draws") or []:
        if not isinstance(s, dict):
            continue
        ds = s.get("draw_seed")
        if ds is None and SL._int(s.get("seed")) and SL._int(s.get("r")):
            ds = s["seed"] + SL.DRAW_OFFSET + SL.DRAW_STEP * s["r"]
        out.append({"key": skipped_key(s), "kind": "skipped", "seed": s.get("seed"), "r": s.get("r"), "draw_seed": ds,
                    "provenance": s.get("compile"), "fault": fault_by_seed.get(s.get("seed")),
                    "expect": {"result": s.get("reason"), "evidence": s.get("evidence")}})
    return out


def task_problems(task: dict, reg: dict) -> list[str]:
    """Why a task cannot be recompiled as registered (missing or malformed provenance, bad draw seed)."""
    probs = SL.provenance_entry_problems(task["provenance"], reg, task["key"])
    if not SL._int(task["draw_seed"]):
        probs.append(f"{task['key']}: draw_seed {task['draw_seed']!r} is not an integer")
    elif SL._int(task["seed"]) and SL._int(task["r"]) \
            and task["draw_seed"] != task["seed"] + SL.DRAW_OFFSET + SL.DRAW_STEP * task["r"]:
        probs.append(f"{task['key']}: draw_seed {task['draw_seed']} != seed + {SL.DRAW_OFFSET} + {SL.DRAW_STEP} r")
    return probs


# ---- comparison ---------------------------------------------------------------------------------------------------------
def op_kinds(data: bytes | None) -> list | None:
    try:
        ops = json.loads(data).get("ops")
    except (TypeError, ValueError, AttributeError):
        return None
    return [o.get("op") if isinstance(o, dict) else None for o in ops] if isinstance(ops, list) else None


def classify(out: dict, fault) -> str:
    """The reason the recompile gives (RESULTS)."""
    if "refused" in out:
        return "refused"
    if "harness" in out:
        return "harness_exception"
    if not out.get("plannable"):
        return "not_plannable"
    if out.get("fail") is not None:
        return "compile_failure"
    kinds = op_kinds(out.get("bytes"))
    if fault is not None and (kinds is None or SL.first_eligible_fault_op(kinds, fault) is None):
        return "no_eligible_fault_op"
    return "ok"


def first_diff(a, b, path: str = "$") -> str | None:
    """The first JSON path where two parsed documents differ (None if equal)."""
    if type(a) is not type(b):
        return path
    if isinstance(a, dict):
        for k in list(a) + [k for k in b if k not in a]:
            if k not in a or k not in b:
                return f"{path}.{k}"
            d = first_diff(a[k], b[k], f"{path}.{k}")
            if d:
                return d
        return None
    if isinstance(a, list):
        for i, (x, y) in enumerate(zip(a, b)):
            d = first_diff(x, y, f"{path}[{i}]")
            if d:
                return d
        return None if len(a) == len(b) else f"{path}[{min(len(a), len(b))}]"
    return None if a == b else path


def _canon(x) -> str:
    return json.dumps(x, sort_keys=True, default=float)


def bytes_comparison(new: bytes | None, old: bytes | None) -> dict:
    out = {"new_sha256": _sha(new) if new is not None else None, "old_sha256": _sha(old) if old is not None else None,
           "byte_identical": new is not None and old is not None and new == old}
    if new is not None and old is not None and new != old:
        try:
            a, b = json.loads(new), json.loads(old)
            out.update(canonical_equal=_canon(a) == _canon(b), first_diff=first_diff(a, b))
        except ValueError:
            out.update(canonical_equal=False, first_diff="unparseable")
    return out


def compare(task: dict, out: dict, plan_root: Path) -> dict:
    """The task's report entry: what the recompile gave, against what the list records, and every mismatch."""
    got = classify(out, task["fault"])
    want = task["expect"]["result"]
    ent = {"key": task["key"], "kind": task["kind"], "draw_seed": task["draw_seed"], "expected": want, "got": got,
           "moves": out.get("moves"), "wall_s": out.get("wall_s"), "peak_rss_mb": out.get("peak_rss_mb"),
           "problems": []}
    pr = ent["problems"]
    if "harness" in out:
        ent["harness"] = out["harness"]
    if "refused" in out:
        ent["refused"] = out["refused"]
    touching = task["kind"] == "skipped" and want in SL.GAP_REASONS      # the compiler accepts such a plan
    if got != ("ok" if touching else want):
        pr.append(f"{task['key']}: recompile gives {got!r}, the list records {want!r}")
    if task["kind"] == "trial":
        rel = str(task["expect"]["plan"])
        try:
            old = (Path(plan_root) / rel).read_bytes()
        except (OSError, TypeError) as ex:
            old = None
            pr.append(f"{task['key']}: hashed plan {rel} unreadable ({type(ex).__name__})")
        cmp = bytes_comparison(out.get("bytes"), old)
        ent["plan"] = {"path": rel, **cmp}
        if old is not None and not cmp["byte_identical"]:
            pr.append(f"{task['key']}: recompiled plan is not byte-identical to {rel} (canonical JSON equal: "
                      f"{cmp.get('canonical_equal')}, first difference {cmp.get('first_diff')})")
        if got == "ok" and out.get("moves") != task["expect"]["sequence"]:
            pr.append(f"{task['key']}: recompiled moves {out.get('moves')!r} != the trial's sequence "
                      f"{task['expect']['sequence']!r}")
        if got == "ok" and task["fault"] is not None:
            fe = SL.first_eligible_fault_op(op_kinds(out.get("bytes")) or [], task["fault"])
            ent["first_eligible_fault_op"] = fe
            if fe != task["expect"]["fault_op"]:
                pr.append(f"{task['key']}: recompiled first eligible fault op {fe} != fault_op "
                          f"{task['expect']['fault_op']!r} (P-183 D7)")
        return ent
    ev = task["expect"]["evidence"] if isinstance(task["expect"]["evidence"], dict) else {}
    data = out.get("bytes")
    if got == want == "compile_failure":
        ent["fail"] = out.get("fail")
        if _canon(out.get("fail")) != _canon(ev.get("fail")):
            pr.append(f"{task['key']}: compile fail {out.get('fail')!r} != the evidence's {ev.get('fail')!r}")
    if got == want == "no_eligible_fault_op":
        ent["op_kinds"] = op_kinds(data)
        if op_kinds(data) != ev.get("op_kinds"):
            pr.append(f"{task['key']}: recompiled op kinds differ from the evidence's")
    if got == want and want in ("compile_failure", "no_eligible_fault_op") or touching and got == "ok":
        ent["plan_sha256"] = _sha(data) if data is not None else None
        if ent["plan_sha256"] != ev.get("plan_sha256"):
            pr.append(f"{task['key']}: recompiled plan SHA-256 {ent['plan_sha256']} != the evidence's "
                      f"{ev.get('plan_sha256')!r}")
    return ent


# ---- compiler code at HEAD against the recorded compiler commit ---------------------------------------------------------
def git_real(*args: str) -> tuple[int, str]:
    p = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True)
    return p.returncode, (p.stdout if p.returncode == 0 else p.stderr).strip()


def code_check(commit, files: list[str], git=git_real) -> dict:
    """The loaded compiler files: unchanged from `commit` to HEAD and clean in the work tree."""
    rc, head = git("rev-parse", "HEAD")
    res = {"head": head if rc == 0 else None, "compiler_commit": commit, "files": files, "problems": []}
    if rc != 0:
        res["problems"].append(f"git rev-parse HEAD failed: {head}")
        return res
    if not files:
        res["problems"].append("no compiler file was loaded (nothing recompiled?): the code check cannot run")
        return res
    rc, out = git("rev-parse", "--verify", "--quiet", f"{commit}^{{commit}}")
    if rc != 0:
        res["problems"].append(f"compiler_commit {commit!r} is not a commit of this repository")
        return res
    rc, out = git("diff", "--name-only", str(commit), "HEAD", "--", *files)
    res["changed_since_compiler_commit"] = out.splitlines() if rc == 0 else None
    if rc != 0 or out:
        res["problems"].append(f"compiler files differ between compiler_commit {commit} and HEAD: {out}")
    rc, out = git("status", "--porcelain", "--", *files)
    res["work_tree_status"] = out.splitlines() if rc == 0 else None
    if rc != 0 or out:
        res["problems"].append(f"compiler files are not clean in the work tree: {out}")
    return res


# ---- the gap result (P-278) ----------------------------------------------------------------------------------------------
def gap_program_real(*args: str) -> tuple[int, str]:
    """gap_check.py in a process of its own (confirm loads no MuJoCo; measure does, without a simulation step)."""
    p = subprocess.run([sys.executable, "-B", str(GAP_CHECK), *args], capture_output=True, text=True)
    return p.returncode, (p.stdout + p.stderr).strip()


def gap_check(doc: dict, list_path: Path, root: Path, table: Path, work: Path, program=None, rules: dict | None = None) -> dict:
    """What the gap result says about the finished list, and whether a new measurement gives it again."""
    program = gap_program_real if program is None else program
    reg = (SL.current_rules() if rules is None else rules)["gap_check"]
    body, sha, why = SL.read_gap_result(root, reg)
    rep = {"result": reg["file"], "sha256": sha, "programs_sha256": reg["programs_sha256"], "programs_row": SL.GAP_PROGRAMS["row"],
           "list": doc.get("gap_check"), "problems": SL.gap_problems(doc, root, reg)}
    if why:
        rep["problems"] = sorted({*rep["problems"], why})
        return rep
    pr = rep["problems"]
    pr += SL.log_row_problems(root, SL.GAP_PROGRAMS["row"], (reg["programs_sha256"],))
    named = doc.get("gap_check") if isinstance(doc.get("gap_check"), dict) else {}
    if named.get("go_on_row") is not None:
        near = named.get("below_5_mm")
        what, why = SL.user_decision(root, named["go_on_row"], sha, near) if isinstance(near, list) and near else (None, ["no gaps listed"])
        pr += why or ([] if what == "go on" else [f"row {named['go_on_row']}: the user has stopped the freeze for this gap result"])
    first = Path(root) / reg["file"]
    rc, rep["confirm"] = program("confirm", "--code", str(root), "--result", str(first), "--list", str(list_path), "--pin",
                                 reg["programs_sha256"])
    if rc != 0:
        pr.append(f"gap_check.py confirm exit {rc}: {rep['confirm']}")
    again = Path(work) / "again.json"
    s = body["settings"]
    rc, rep["measured_again"] = program("measure", "--code", str(root), "--table", str(table), "--work", str(Path(work) / "parts"),
                                        "--out", str(again), "--grip-depths", str(s.get("grip_depths")),
                                        *(["--planner-view"] if s.get("planner_view") else []))
    try:
        new = json.loads(again.read_bytes())["body"] if rc == 0 else None
    except (OSError, ValueError, KeyError, TypeError):
        new = None
    if new is None:
        pr.append(f"gap_check.py measure exit {rc}: the plans were not measured again: {rep['measured_again'][-500:]}")
        return rep
    diff = sorted(k for k in {*new, *body} if k != "commit" and _canon(new.get(k)) != _canon(body.get(k)))
    if diff:
        plans = sorted(p for p in {*new.get("plans", {}), *body["plans"]} if _canon(new.get("plans", {}).get(p)) != _canon(body["plans"].get(p)))
        pr.append(f"measured again, the gap result differs in {diff}" + (f", plans {plans[:5]}" if plans else ""))
    return rep


# ---- the run -------------------------------------------------------------------------------------------------------------
def run(doc: dict, plan_root: Path = REPO, workers: int = 1, only: list[str] | None = None, compile_fn=None,
        git=None, rules: dict | None = None) -> dict:
    """Recompile and compare; returns the report (report["ok"] is True only when nothing differs). compile_fn(draw_seed,
    args) and git(*args) default to recompile_real and git_real (looked up at call time; tests pass fakes)."""
    t0 = time.perf_counter()
    compile_fn = recompile_real if compile_fn is None else compile_fn
    git = git_real if git is None else git
    reg = (SL.current_rules() if rules is None else rules).get("compile_provenance")
    if not (isinstance(reg, dict) and SL._provenance_rule_ok(reg)):
        raise ValueError("no usable registered compile provenance (scored_list R10) to check against")
    tasks = tasks_from_list(doc)
    keys = [t["key"] for t in tasks]
    if only:
        unknown = sorted(set(only) - set(keys))
        if unknown:
            raise KeyError(f"--only names {unknown}, not trials or skipped draws of the list")
        tasks = [t for t in tasks if t["key"] in set(only)]
    entries, jobs = {}, []
    for t in tasks:
        p = task_problems(t, reg)
        if p:
            entries[t["key"]] = {"key": t["key"], "kind": t["kind"], "draw_seed": t["draw_seed"],
                                 "expected": t["expect"]["result"], "got": None, "problems": p}
        else:
            jobs.append(t)
    outs = []
    if workers <= 1 or len(jobs) <= 1:
        outs = [compile_fn(t["draw_seed"], t["provenance"]["args"]) for t in jobs]
    else:
        ctx = multiprocessing.get_context("fork")
        with ctx.Pool(min(workers, len(jobs))) as pool:
            outs = list(pool.imap(_call, [(compile_fn, t["draw_seed"], t["provenance"]["args"]) for t in jobs]))
    loaded = set(COMPILER_DATA) if jobs else set()
    for t, o in zip(jobs, outs):
        entries[t["key"]] = compare(t, o, plan_root)
        loaded |= set(o.get("loaded") or [])
    commits = sorted({str(t["provenance"].get("compiler_commit")) for t in tasks
                      if isinstance(t["provenance"], dict)})
    problems = [p for t in tasks for p in entries[t["key"]]["problems"]]
    if len(commits) > 1:
        problems.append(f"{len(commits)} compiler commits {commits}: the list must come from one (scored_list R10)")
    code = code_check(commits[0], sorted(loaded), git) if len(commits) == 1 and jobs else None
    if code:
        problems += code["problems"]
    return {"tool": "experiments/E9_scored_g4/plan_provenance.py", "status": "UNSCORED; freeze-time check (G4 review 1 "
            "NR2)", "comparison": "plan files byte-identical (canonical JSON and first difference reported as "
            "diagnostics only)", "workers": workers, "only": only or None,
            "host": {"python": platform.python_version(), "machine": platform.machine(),
                     "omp_num_threads": os.environ.get("OMP_NUM_THREADS")},
            "n_tasks": len(tasks), "n_recompiled": len(jobs),
            "n_match": sum(not entries[t["key"]]["problems"] for t in tasks), "code": code,
            "results": [entries[t["key"]] for t in tasks], "problems": problems, "ok": not problems,
            "wall_s": round(time.perf_counter() - t0, 1)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("list", type=Path, nargs="?", default=SL.SCORED_TRIALS_FILE)
    ap.add_argument("--plan-root", type=Path, default=REPO)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--only", nargs="+", default=None, metavar="KEY")
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--gap-table", type=Path, required=True, help="the plan list of the gap measurement (--before-list)")
    ap.add_argument("--gap-work", type=Path, default=None, help="empty folder for the new measurement (default: temporary)")
    a = ap.parse_args(argv)
    try:
        doc = json.loads(Path(a.list).read_text(encoding="utf-8"))
        if not isinstance(doc, dict):
            raise ValueError("not a JSON object")
        if a.workers < 1:
            raise ValueError(f"--workers {a.workers} < 1")
        with tempfile.TemporaryDirectory(prefix="g4_gaps_again_") as td:
            work = a.gap_work or Path(td)
            if a.gap_work is not None and (not work.is_dir() or any(work.iterdir())):
                raise ValueError(f"--gap-work {work} is not an empty folder")
            gaps = gap_check(doc, a.list, a.plan_root, a.gap_table, work)
        rep = run(doc, a.plan_root, a.workers, a.only)
        rep["gaps"] = gaps
        rep["problems"] += gaps["problems"]
        rep["ok"] = not rep["problems"]
    except (OSError, ValueError, KeyError) as e:
        print(f"plan_provenance: unusable input: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    rep["list"] = {"path": str(a.list), "sha256": _sha(Path(a.list).read_bytes())}
    text = json.dumps(rep, indent=1, sort_keys=True, default=str)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    print(f"plan_provenance: {rep['n_match']}/{rep['n_tasks']} match; {len(rep['problems'])} problem(s); "
          f"{'OK' if rep['ok'] else 'MISMATCH'}", file=sys.stderr)
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
