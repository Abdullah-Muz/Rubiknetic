"""Static import graph of the G4 simulation-time code, and the class of every G4 frozen path (tool, not a result).

Question it answers: which repository files can run inside a G4 simulation worker, and is every one of them that is a
G4 `run.FROZEN_PATHS` entry on the controller-path list (`tools/post_pilot_check.py` CONTROLLER_PATHS, used by runbook
step 7's zero-diff rule and by option B of the D-3 frozen check, experiments/E9_scored_g4/fault_smoke_d3/frozen_check.py)?

Static only (standard library): every file is parsed with ast; nothing is imported or run (no MuJoCo, no numpy).

Roots (what a worker process executes):
  * CONTROLLER_ROOT: experiments/D28_g4_planner/seq_tour.py, imported by run.py's executor adapter
    (SeqTourExecutor._mod: sys.path.insert of D28_g4_planner, `import seq_tour`);
  * RUNNER_ROOT: experiments/E9_scored_g4/run.py restricted to its worker side: module-level statements, the functions
    named in RUNNER_WORKER_DEFS and every run.py top-level definition they reference by name (transitively). The
    spawned worker re-imports run.py (module level) and calls run_job, which drives SeqTourExecutor.

Resolution rules (the same as the frozen G4 coverage scan, tests/test_scored_g4_runner.py static_closure, which this
module reimplements so that it can run without pytest, numpy or run.py; tools/test_sim_import_graph.py checks the two
give the same closure from seq_tour.py):
  * import / from-import anywhere in a file (module level or inside functions; conservative), resolved against the
    directories the file puts on sys.path (sys.path.insert/append of a path built from __file__), the file's own
    directory, the directories any scanned file put on sys.path, and src/ (the rubiknetic package);
  * files loaded from a path: an evaluable absolute path ending in ".py" (assigned value or call argument, e.g.
    spec_from_file_location(name, REPO / "x.py")) and a repo-relative ".py" string literal passed as a call argument;
  * __import__ / importlib.import_module with a literal name;
  * a loader call whose path cannot be evaluated must be a reviewed site (REVIEWED_LOADER_SITES, copied from the frozen
    test) with the files it loads; anything else is reported as a problem (exit 2).
Conservative: a module imported only inside a function that a tour never calls is still listed. Data files a tour
opens (robot model, meshes, magnet table, plans) are manifest-hashed artifacts (run.artifacts), not listed here.

Classes of a frozen path (CLASS_* below):
  controller   reachable from CONTROLLER_ROOT (a directory entry: any file under it is reachable), or named by the
               controller-path brief although not reachable (NAMED_CONTROLLER: D26 tour.py);
  runner       reachable only from RUNNER_ROOT (run.py itself: the harness, not a controller; frozen_check.py lists it
               on ALLOWED_TO_DIFFER, so a change to it is a separate user decision);
  compiler     plan compiler / planner code (runs before simulation; its output is a hashed plan artifact);
  scoring      verdict, criteria, integrity, re-run, scored-list and report code (runs after or outside simulation);
  tests-docs   tests, documentation, fixtures, recorded data.

Usage (WSL, repo root):
  python3 -B tools/sim_import_graph.py [--json] [--repo DIR]
Exit codes: 0 every reachable frozen file is on CONTROLLER_PATHS; 1 some are missing (listed); 2 scan problem.
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import ast  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
RUN_PY = "experiments/E9_scored_g4/run.py"
POST_PILOT_CHECK = "tools/post_pilot_check.py"
CONTROLLER_ROOT = "experiments/D28_g4_planner/seq_tour.py"
RUNNER_ROOT = RUN_PY
RUNNER_WORKER_DEFS = ("run_job", "SeqTourExecutor")      # worker side of run.py (execute() spawns run_job)

LOADER_CALLS = {"spec_from_file_location", "import_module", "run_path", "exec", "__import__", "load_source",
                "SourceFileLoader"}
_CALLERS = "path parameter; every call passes an evaluable path or a repo-relative literal (followed)"
# Copied from tests/test_scored_g4_runner.py REVIEWED_LOADER_SITES (frozen; a test checks the copy).
REVIEWED_LOADER_SITES = {
    ("experiments/E7_scored_m7/run.py", "_exec"): (_CALLERS, ()),
    ("experiments/E9_scored_g4/criteria.py", "analyze_faults"): ("exec of ANALYZE_FAULTS_PATH (a constant)", ()),
    ("experiments/D13_rest_slip_mechanism/d13_analyze.py", "_load"): (_CALLERS, ()),
    ("experiments/D13_rest_slip_mechanism/d13_run.py", "_load"): (_CALLERS, ()),
    ("experiments/ER9_anchored_core_layouts/er9g_layouts.py", "_load"): (_CALLERS, ()),
    ("experiments/ER9_anchored_core_layouts/er9g_run.py", "_load"): (_CALLERS, ()),
    ("experiments/ER7_core_magnet_rehearsal/er7_analyze.py", "_load"): (_CALLERS, ()),
    ("experiments/ER7_core_magnet_rehearsal/er7_run.py", "_load"): (_CALLERS, ()),
    ("experiments/ER9_anchored_core_layouts/er9g_scan.py", "_load"): (_CALLERS, ()),
    ("experiments/ER9_anchored_core_layouts/er9_probe.py", "_load"): (_CALLERS, ()),
    ("experiments/E7_scored_m7/analyze.py", "_exec"): (_CALLERS, ()),
    ("experiments/ER9_anchored_core_layouts/er9g_stats.py", "load"): (
        "here / f'{name}.py' with name in ('er9g_layouts', 'er9g_scan') (gs6 d part)",
        ("experiments/ER9_anchored_core_layouts/er9g_layouts.py", "experiments/ER9_anchored_core_layouts/er9g_scan.py")),
}

CLASS_CONTROLLER, CLASS_RUNNER, CLASS_COMPILER, CLASS_SCORING, CLASS_TESTS_DOCS = (
    "controller", "runner", "compiler", "scoring", "tests-docs")
# Frozen code paths not reachable from a worker, by role (PROPOSAL; from the run.py FROZEN_PATHS comments and the
# module docstrings). Any frozen path that is neither reachable, nor here, nor a test/doc/data path is "unclassified"
# and fails the test, so a new frozen file has to be placed by a reviewer.
# Named controller paths that the scan does not reach: brief #14 / FRP 10.5 names D26 tour.py; seq_tour.py is its
# generalised copy ("Controller, monitor and audit are D26 tour.py's", seq_tour docstring) and does not import it
# (run.py FROZEN_PATHS comment: "not in the static import scan"). Kept on the controller list (stricter, never looser).
NAMED_CONTROLLER = ("experiments/D26_handoff_pilot/tour.py",
                    "experiments/D28_g4_planner/aim_numbers.json", "experiments/D28_g4_planner/aim_numbers.sha256")     # P-277: data that aim.py reads
COMPILER_PATHS = (
    "experiments/D28_g4_planner/compile.py", "experiments/D28_g4_planner/planner.py",
    "experiments/D28_g4_planner/compile_batch.py", "experiments/D28_g4_planner/indep_check.py",
    "experiments/D28_g4_planner/cmp_prefix.py", "experiments/D33_edge_precheck/precheck.py",
    "experiments/D22_face_reach/graph.py", "experiments/D22_face_reach/reach.py",
    "experiments/D26_handoff_pilot/tour_plan.py", "experiments/D26_handoff_pilot/transit.py",
    "experiments/D26_handoff_pilot/turn_plan.py", "experiments/E9_scored_g4/plan_provenance.py",
    # D64 (P-239): the gap check of the compiled plans, its modules and tests; frozen since the freeze commit
    "experiments/D64_scored_plan_checks/gap_check.py", "experiments/D64_scored_plan_checks/gap_measure.py",
    "experiments/D64_scored_plan_checks/plan_table.py", "experiments/D64_scored_plan_checks/test_d64_plan_checks.py",
)
# Compiler-role paths that become frozen only when freeze-edit proposal Appendix C is applied (R-30 A: the independent
# plan gate on compiled plans and the module it imports; rehearsal finding F1). Until then they are not in FROZEN_PATHS,
# so they are kept apart from COMPILER_PATHS (whose entries must all be frozen); classified as compiler once frozen.
PENDING_COMPILER_PATHS = (
    "experiments/E9_scored_g4/pilot_r2/check_plans.py", "experiments/E9_scored_g4/pilot_r2/make_trials.py",
)
SCORING_PATHS = (
    "experiments/E9_scored_g4/integrity.py", "experiments/E9_scored_g4/criteria.py",
    "experiments/E9_scored_g4/verdict.py", "experiments/E9_scored_g4/selfcheck.py",
    "experiments/E9_scored_g4/scored_list.py", "experiments/E9_scored_g4/scored_trials.json",
    "experiments/E9_scored_g4/handoff_pose.py", "experiments/E9_scored_g4/aim_check.py",
    "experiments/D28_g4_planner/analyze_faults.py",
    "experiments/D32_carry_slip/carry_slip.py", "experiments/D31_rl_qualification/ledger.py",
    "tools/verify_g4.py", "tools/verify_g1.py",
)


def is_tests_docs(path: str) -> bool:
    return (path.startswith("tests/") or path.endswith((".md", ".txt", ".npz")) or "/fixtures/" in path
            or "/results/" in path)


# ---- scanner (same rules as tests/test_scored_g4_runner.py _Scan / static_closure) ----------------------------------
class _Scan(ast.NodeVisitor):
    """One source file: sys.path entries, imports, evaluable .py paths and unevaluated loader calls."""

    def __init__(self, path: Path, repo: Path):
        self.path, self.repo, self.env, self.func = path, repo, {}, "<module>"
        self.sys_path, self.imports, self.py_paths, self.problems, self.loader_sites = [], [], [], [], set()

    def ev(self, n):
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            return n.value
        if isinstance(n, ast.Name):
            return str(self.path) if n.id == "__file__" else self.env.get(n.id)
        if isinstance(n, ast.Call):
            f = n.func
            if isinstance(f, ast.Name) and f.id in ("Path", "str") and len(n.args) == 1 and not n.keywords:
                v = self.ev(n.args[0])
                return None if v is None else (Path(v) if f.id == "Path" else str(v))
            if isinstance(f, ast.Attribute) and f.attr in ("resolve", "absolute") and not n.args:
                v = self.ev(f.value)
                return None if v is None else Path(v).resolve()
            return None
        if isinstance(n, ast.Attribute) and n.attr == "parent":
            v = self.ev(n.value)
            return None if v is None else Path(v).parent
        if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Attribute) and n.value.attr == "parents" \
                and isinstance(n.slice, ast.Constant) and isinstance(n.slice.value, int):
            v = self.ev(n.value.value)
            return None if v is None else Path(v).parents[n.slice.value]
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div):
            a, b = self.ev(n.left), self.ev(n.right)
            return None if a is None or b is None else Path(a) / b
        return None

    def _py(self, v, literal_ok: bool = False) -> bool:
        if v is None or not str(v).endswith(".py"):
            return False
        if Path(v).is_absolute():
            self.py_paths.append(Path(v).resolve())
            return True
        if literal_ok and isinstance(v, str) and _is_file(self.repo / v):
            self.py_paths.append((self.repo / v).resolve())
            return True
        return False

    def visit_FunctionDef(self, node):
        outer, saved, self.func = self.func, dict(self.env), node.name
        a = node.args
        for arg in a.posonlyargs + a.args + a.kwonlyargs + [x for x in (a.vararg, a.kwarg) if x]:
            self.env.pop(arg.arg, None)
        self.generic_visit(node)
        self.func, self.env = outer, saved

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Assign(self, node):
        self.generic_visit(node)
        v = self.ev(node.value)
        self._py(v)
        for t in node.targets:
            if isinstance(t, ast.Name):
                if v is None:
                    self.env.pop(t.id, None)
                else:
                    self.env[t.id] = v

    def visit_Call(self, node):
        f = node.func
        name = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else None)
        if isinstance(f, ast.Attribute) and f.attr in ("insert", "append") and isinstance(f.value, ast.Attribute) \
                and f.value.attr == "path" and isinstance(f.value.value, ast.Name) and f.value.value.id == "sys":
            v = self.ev(node.args[-1]) if node.args else None
            if v is None:
                self.problems.append(f"{self.func}: sys.path entry not evaluable: {ast.unparse(node)}")
            else:
                self.sys_path.append(Path(v).resolve())
        followed = [self._py(self.ev(a), literal_ok=True) for a in list(node.args) + [k.value for k in node.keywords]]
        if name in ("__import__", "import_module") and node.args and isinstance(node.args[0], ast.Constant):
            self.imports.append((str(node.args[0].value), [], 0))
        elif name in LOADER_CALLS and not any(followed):
            self.loader_sites.add(self.func)
        self.generic_visit(node)

    def visit_Import(self, node):
        self.imports += [(a.name, [], 0) for a in node.names]

    def visit_ImportFrom(self, node):
        self.imports.append((node.module or "", [a.name for a in node.names], node.level))


_LISTING: dict[str, frozenset] = {}


def _listing(d: Path) -> frozenset:
    """Names in directory d (cached: on /mnt/c each stat is a slow 9P call, and every stdlib import is looked up in
    every sys.path directory of the scan)."""
    k = str(d)
    if k not in _LISTING:
        try:
            _LISTING[k] = frozenset(os.listdir(d))
        except OSError:
            _LISTING[k] = frozenset()
    return _LISTING[k]


def _is_file(p: Path) -> bool:
    return p.name in _listing(p.parent) and p.is_file()


def _module_file(d: Path, dotted: str) -> Path | None:
    p = d.joinpath(*dotted.split("."))
    if _is_file(p.with_suffix(".py")):
        return p.with_suffix(".py")
    return p / "__init__.py" if _is_file(p / "__init__.py") else None


def worker_side(tree: ast.Module, defs) -> ast.Module:
    """run.py restricted to module-level statements other than definitions, plus the named top-level definitions and
    every top-level definition they reference by name, transitively."""
    top = {n.name: n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
    keep, todo = set(), [d for d in defs if d in top]
    while todo:
        d = todo.pop()
        if d in keep:
            continue
        keep.add(d)
        todo += [n.id for n in ast.walk(top[d]) if isinstance(n, ast.Name) and n.id in top and n.id not in keep]
    # module-level assignments: kept if their value makes a call (it could load something) or if a kept definition
    # or kept assignment reads a name they bind (transitively); a call-free assignment nobody on the worker side reads
    # loads nothing (e.g. SCORED_LIST = HERE / "scored_list.py", read only by the parent's scored_list_rules)
    names = {n.id for d in keep for n in ast.walk(top[d]) if isinstance(n, ast.Name)}
    assigns = [n for n in tree.body if isinstance(n, (ast.Assign, ast.AnnAssign))]

    def bound(n):
        ts = n.targets if isinstance(n, ast.Assign) else [n.target]
        return {x.id for t in ts for x in ast.walk(t) if isinstance(x, ast.Name)}

    kept_assigns = {id(n) for n in assigns if n.value is not None and any(isinstance(x, ast.Call)
                                                                           for x in ast.walk(n.value))}
    changed = True
    while changed:
        changed = False
        for n in assigns:
            if id(n) not in kept_assigns and bound(n) & names:
                kept_assigns.add(id(n))
                changed = True
        for n in assigns:
            if id(n) in kept_assigns and n.value is not None:
                new = {x.id for x in ast.walk(n.value) if isinstance(x, ast.Name)} - names
                if new:
                    names |= new
                    changed = True
    body = [n for n in tree.body
            if (isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name in keep)
            or (isinstance(n, (ast.Assign, ast.AnnAssign)) and id(n) in kept_assigns)
            or not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Assign, ast.AnnAssign))]
    return ast.Module(body=body, type_ignores=[])


def static_closure(entries, repo: Path = REPO, reviewed: dict | None = None,
                   scoped: dict | None = None) -> tuple[set[str], list[str], set[tuple[str, str]]]:
    """(repo files the entries may load, problems, unevaluated loader sites). scoped: {entry: defs} scans only the
    worker side of that entry (worker_side)."""
    files, problems, sites, global_dirs = {}, [], set(), []
    repo = repo.resolve()
    todo = [(repo / e).resolve() for e in entries]
    src = (repo / "src").resolve()
    reviewed = REVIEWED_LOADER_SITES if reviewed is None else reviewed
    scoped = {(repo / k).resolve(): v for k, v in (scoped or {}).items()}

    def rel(p: Path) -> str:
        return p.resolve().relative_to(repo).as_posix()

    while todo:
        f = todo.pop()
        if f in files or not f.is_relative_to(repo) or not _is_file(f):
            continue
        s = _Scan(f, repo)
        tree = ast.parse(f.read_text(encoding="utf-8"))
        s.visit(worker_side(tree, scoped[f]) if f in scoped else tree)
        files[f] = s
        global_dirs += [d for d in s.sys_path if d not in global_dirs]
        problems += [f"{rel(f)}: {p}" for p in s.problems]
        sites |= {(rel(f), fn) for fn in s.loader_sites}
        todo += s.py_paths
        todo += [(repo / x).resolve() for fn in s.loader_sites for x in reviewed.get((rel(f), fn), ("", ()))[1]]
        for mod, names, level in s.imports:
            if level:
                base = f.parent
                for _ in range(level - 1):
                    base = base.parent
                hits = [_module_file(base, mod)] if mod else [base / "__init__.py"]
                pkg = base.joinpath(*mod.split(".")) if mod else base
                hits += [_module_file(pkg, n) for n in names]
                todo += [h for h in hits if h]
                continue
            local = list(reversed(s.sys_path)) + [f.parent]
            search = local + [d for d in reversed(global_dirs) if d not in local] + [src]
            d = next((d for d in search if _module_file(d, mod.split(".")[0])), None)
            if d is None:
                continue
            parts = mod.split(".")
            todo += [m for m in (_module_file(d, ".".join(parts[:i])) for i in range(1, len(parts) + 1)) if m]
            todo += [m for m in (_module_file(d, f"{mod}.{n}") for n in names) if m]
    unreviewed = {s for s in sites if s not in reviewed}
    problems += [f"{f}: unreviewed loader call in {fn} (path not evaluable)" for f, fn in sorted(unreviewed)]
    return {rel(f) for f in files}, problems, sites


# ---- lists and classes -----------------------------------------------------------------------------------------------
def frozen_paths(repo: Path) -> list[str]:
    tree = ast.parse((repo / RUN_PY).read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "FROZEN_PATHS" for t in node.targets):
            return list(ast.literal_eval(node.value))
    raise ValueError(f"no FROZEN_PATHS assignment in {RUN_PY}")


def controller_paths(repo: Path) -> tuple[str, ...]:
    spec = importlib.util.spec_from_file_location("_sig_post_pilot_check", repo / POST_PILOT_CHECK)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return tuple(mod.CONTROLLER_PATHS)


def under(path: str, entries) -> bool:
    return any(path == e or path.startswith(e.rstrip("/") + "/") for e in entries)


def classify_frozen(frozen, controller_closure, worker_closure) -> dict[str, str]:
    """{frozen path: class}; 'unclassified' for a path no rule places."""
    out = {}
    for p in frozen:
        if any(under(f, [p]) for f in controller_closure) or p in NAMED_CONTROLLER:
            out[p] = CLASS_CONTROLLER
        elif any(under(f, [p]) for f in worker_closure):
            out[p] = CLASS_RUNNER
        elif p in COMPILER_PATHS or p in PENDING_COMPILER_PATHS:
            out[p] = CLASS_COMPILER
        elif p in SCORING_PATHS:
            out[p] = CLASS_SCORING
        elif is_tests_docs(p):
            out[p] = CLASS_TESTS_DOCS
        else:
            out[p] = "unclassified"
    return out


def audit(repo: Path = REPO) -> dict:
    repo = repo.resolve()
    ctrl_closure, p1, s1 = static_closure([CONTROLLER_ROOT], repo)
    worker_closure, p2, s2 = static_closure([CONTROLLER_ROOT, RUNNER_ROOT], repo,
                                            scoped={RUNNER_ROOT: RUNNER_WORKER_DEFS})
    frozen = frozen_paths(repo)
    controller = controller_paths(repo)
    classes = classify_frozen(frozen, ctrl_closure, worker_closure)
    reachable_frozen = sorted(f for f in ctrl_closure if under(f, frozen))
    return {
        "controller_root": CONTROLLER_ROOT, "runner_root": f"{RUNNER_ROOT} ({', '.join(RUNNER_WORKER_DEFS)})",
        "problems": sorted(set(p1 + p2)), "loader_sites": sorted(s1 | s2),
        "controller_closure": sorted(ctrl_closure), "worker_closure": sorted(worker_closure),
        "worker_only": sorted(worker_closure - ctrl_closure),
        "not_frozen_reachable": sorted(f for f in worker_closure if not under(f, frozen)),
        "frozen_classes": classes,
        "reachable_frozen_files": reachable_frozen,
        "controller_entries": list(controller),
        "missing_from_controller_list": sorted(f for f in reachable_frozen if not under(f, controller)),
        "controller_entries_not_reachable": [c for c in controller if not any(under(f, [c]) for f in ctrl_closure)
                                             and c not in NAMED_CONTROLLER],
        "proposed_controller_list": [p for p in frozen if classes[p] == CLASS_CONTROLLER],
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--json", action="store_true", help="print the full audit as JSON")
    ap.add_argument("--repo", default=str(REPO))
    a = ap.parse_args(argv)
    try:
        r = audit(Path(a.repo))
    except Exception as e:  # noqa: BLE001
        print(f"sim_import_graph: ERROR: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(r, indent=1))
    else:
        cls = r["frozen_classes"]
        print(f"controller closure ({r['controller_root']}): {len(r['controller_closure'])} repository files; "
              f"worker closure adds {r['worker_only']}")
        print(f"reachable files not frozen: {r['not_frozen_reachable'] or 'none'}")
        for c in (CLASS_CONTROLLER, CLASS_RUNNER, CLASS_COMPILER, CLASS_SCORING, CLASS_TESTS_DOCS, "unclassified"):
            ps = [p for p in cls if cls[p] == c]
            print(f"{c}: {len(ps)}" + "".join(f"\n  {p}" for p in ps))
        print(f"CONTROLLER_PATHS: {len(r['controller_entries'])} entries; proposed: "
              f"{len(r['proposed_controller_list'])}")
        print(f"reachable frozen files missing from CONTROLLER_PATHS: {len(r['missing_from_controller_list'])}"
              + "".join(f"\n  {p}" for p in r["missing_from_controller_list"]))
        if r["controller_entries_not_reachable"]:
            print(f"CONTROLLER_PATHS entries not reachable: {r['controller_entries_not_reachable']}")
    if r["problems"]:
        print("problems:\n  " + "\n  ".join(r["problems"]), file=sys.stderr)
        return 2
    return 1 if r["missing_from_controller_list"] else 0


if __name__ == "__main__":
    sys.exit(main())
