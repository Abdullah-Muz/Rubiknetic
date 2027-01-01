"""Tests for the G4 scored runner and its run-integrity checker (experiments/E9_scored_g4; pre-registration DRAFT §7).

Every test uses a FAKE executor: no MuJoCo scene, no tour, no simulation. Seeds and config values below are synthetic
test values (no G4 seed is approved, draft §3.4).
"""
from __future__ import annotations

import ast
import hashlib
import importlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
E9 = REPO / "experiments" / "E9_scored_g4"
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
# imported by package path (experiments/ is a namespace package) so spawned workers can unpickle run_job
R = importlib.import_module("experiments.E9_scored_g4.run")
I = importlib.import_module("experiments.E9_scored_g4.integrity")

ENV = {"mujoco": "x", "numpy": "x", "scipy": "x", "python": "3", "cpu": "test"}
CFG = {"min_free_mem_gb": 1.0, "min_free_disk_gb": 1.0, "void_policy": "fail",
       "failure_reason_map": {"harness_exception": "OTHER", "void_start": "OTHER"}, "seed_ranges": [[1, 99]]}
OPS = [{"op": "b_receive"}, {"op": "turn", "move": "U"}, {"op": "carry"}, {"op": "b_receive"},
       {"op": "turn", "move": "R2"}]
OPS_REC = ["b_receive", "turn:U", "carry", "b_receive", "turn:R2"]     # seq_tour's rec["ops"] encoding of OPS


class _Killed(BaseException):
    """Simulates SIGKILL of the runner at a stop point (files stay as they are)."""


def _kill():
    raise _Killed()


# ---- fake executors ---------------------------------------------------------------------------------------------------
def _tour(trial):
    """The fields seq_tour writes that bind a record to its trial (pre-review B2): fault, ops, plan."""
    f = trial["fault"]
    return {"fault": None if f is None else {"id": f, "op": trial["fault_op"], "op_kind": R.FAULT_OP_KIND[f]},
            "ops": list(OPS_REC), "plan": "/mnt/c/dev/Rubiknetic/" + trial["plan"]}


def _arrays(seed):
    return {"trace": {"tr": np.arange(12.0).reshape(3, 4) * seed, "phases": np.array(["H0", "T"])},
            "signals": {"apB": np.full(5, 55.0 + seed), "t": np.linspace(0, 1, 5)}}


def make_exec(behaviour=None):
    """behaviour(trial, calls, cls) -> (rec, arrays) or raises; cls.started marks the first control step."""
    class Exec:
        started = False
        calls = {"n": 0}
        seeds_seen = []

        @classmethod
        def reset_phase(cls):
            cls.started = False

        @classmethod
        def simulation_started(cls):
            return cls.started

        @classmethod
        def run_tour(cls, trial, scored_seeds):
            cls.calls["n"] += 1
            cls.seeds_seen.append(scored_seeds)
            if behaviour is not None:
                return behaviour(trial, cls.calls, cls)
            cls.started = True
            return {"seed": trial["seed"], "hold": trial["hold"], "void": False, "safe_stop": None,
                    "turn_logs": {"t1": {"move": {"core_rot_deg": np.float64(0.5)}}}, **_tour(trial)}, \
                _arrays(trial["seed"])

        @staticmethod
        def teardown():
            pass
    return Exec


class SpawnExec:
    """Module level, so spawned workers can import it."""
    started = False

    @classmethod
    def reset_phase(cls):
        cls.started = False

    @classmethod
    def simulation_started(cls):
        return cls.started

    @classmethod
    def run_tour(cls, trial, scored_seeds):
        cls.started = True
        return {"seed": trial["seed"], "hold": trial["hold"], "void": False, "worker_pid": os.getpid(),
                "worker_env_mark": os.environ.get(R.RUNNER_ENV), **_tour(trial)}, _arrays(trial["seed"])

    @staticmethod
    def teardown():
        pass


# ---- trial files --------------------------------------------------------------------------------------------------------
def _doc(root: Path, n=4, mode="smoke", cfg=None, seeds=None, faults=None, exps=None):
    root.mkdir(parents=True, exist_ok=True)
    seeds = seeds or list(range(1, n + 1))
    trials = []
    for i, s in enumerate(seeds):
        ds = s + R.DRAW_OFFSET
        seq = R.scramble_string(ds)
        plan = root / "plans" / f"seq_{ds}.json"
        plan.parent.mkdir(exist_ok=True)
        plan.write_text(json.dumps({"meta": {"moves": seq, "seed": ds}, "ops": OPS, "fail": None}))
        f, fo = (faults[i] if faults else (None, None))
        trials.append({"exp": exps[i] if exps else ("G4-1" if mode == "scored" else "SMOKE"), "tid": f"tour_s{s}",
                       "seed": s, "hold": ("c1", "straddle")[i % 2], "sequence": seq,
                       "plan": f"plans/seq_{ds}.json", "fault": f, "fault_op": fo, "scored": mode == "scored",
                       "draw_seed": ds, "r": 0})
    return {"mode": mode, "config": dict(cfg or CFG), "skipped_draws": [], "trials": trials}


def _arts(root: Path, doc: dict) -> dict:
    a = root / "model.xml"
    if not a.exists():
        a.write_text("<mujoco/>")
    return {"model.xml": R._sha(a.read_bytes()), **doc["plan_hashes"]}


def _setup(tmp_path, **kw):
    root = tmp_path / "repo"
    raw = _doc(root, **kw)
    doc = R.load_trials(raw, plan_root=root)
    return root, raw, doc


def _ex(out, doc, root, executor=None, **kw):
    kw.setdefault("mem_available", lambda: 64.0)
    kw.setdefault("find_workers", lambda out: [])
    kw.setdefault("in_process", True)
    return R.execute(out, doc, "abc", ENV, "abc", executor=executor or make_exec(), arts=_arts(root, doc),
                     check_git=False, log=lambda s: None, **kw)


def _integrity(out, raw, root, mode="smoke", **kw):
    return I.integrity(out, mode=mode, registered=raw["trials"], plan_root=root, repo=root, check_code=False, **kw)


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch):
    monkeypatch.setattr(R.time, "sleep", lambda s: None)


@pytest.fixture(autouse=True)
def _restore_thread_env(monkeypatch):
    """main() and execute() pin the §7.3 thread variables in os.environ: each test gets them back as they were."""
    for v in R.THREAD_VARS:
        old = os.environ.get(v)
        monkeypatch.setenv(v, "x")                                    # records the old state (set or unset)
        if old is None:
            monkeypatch.delenv(v)
        else:
            monkeypatch.setenv(v, old)


# ---- copies and static checks -------------------------------------------------------------------------------------------
def test_integrity_copies_agree_with_runner():
    assert I.runner_frozen_paths() == R.FROZEN_PATHS
    assert (I.MANIFEST, I.STARTS, I.LEDGER, I.INTERRUPTED) == (R.MANIFEST, R.STARTS, R.LEDGER, R.INTERRUPTED)
    assert I.ARRAY_NAMES == R.ARRAY_NAMES and I.MAX_STARTS == R.MAX_STARTS == 6
    assert I.TRIAL_FIELDS == R.TRIAL_FIELDS and I.CONFIG_REQUIRED == R.CONFIG_REQUIRED
    assert I.TMP_SUFFIXES == R.TMP_SUFFIXES and R.LOAD_ATTEMPTS == 3
    assert I.RUNNER_FAILURE_REASON == R.RUNNER_FAILURE_REASON == "OTHER"          # P-187 #8 a
    assert I.SCORED_WORKERS == R.SCORED_WORKERS == 1                              # P-187 #15 a
    assert I.CHAIN_KEYS == R.CHAIN_KEYS == ("manifest_sha256", "prev_starts_sha256")   # §7.3 (R3-69)


def _literal(path: Path, name: str):
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise KeyError(name)


def test_runner_copies_agree_with_executor_and_validation_plan():
    """Read by parsing the sources: nothing from the executor is imported or run."""
    assert tuple(_literal(REPO / "experiments/D26_handoff_pilot/handoff.py", "HOLDS")) == R.HOLDS
    assert _literal(REPO / "experiments/D28_g4_planner/seq_tour.py", "FAULTS") == R.FAULT_OP_KIND
    vp = (REPO / "docs/VALIDATION_PLAN.md").read_text(encoding="utf-8")
    tax = vp.split("## Failure taxonomy", 1)[1].split("##", 1)[0]
    import re
    assert tuple(re.findall(r"`([A-Z_]+)`", tax)) == R.TAXONOMY


def test_integrity_imports_no_executor_or_runner():
    tree = ast.parse((E9 / "integrity.py").read_text(encoding="utf-8"))
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add((node.module or "").split(".")[0])
    assert not mods & {"seq_tour", "handoff", "signals", "two_arm", "tour", "run", "mujoco", "experiments"}, mods


def test_runner_holds_no_seed_values():
    """§3.4: no seed is approved; the runner must take every seed from the trial file."""
    src = (E9 / "run.py").read_text(encoding="utf-8")
    for bad in ("33000", "33500", "533000", "28145", "SEEDS_OK"):
        assert bad not in src, bad


# ---- frozen-path coverage (draft §2 / §10 item 3, as G2 §6; FREEZE_READINESS_PROPOSAL §9 contradiction 8) ------------
# Static only: every source file is parsed with ast, nothing from the executor is imported or run. The scan follows
#   * import / from-import statements anywhere in a file (module level or inside functions), resolved against the
#     directories the file puts on sys.path (sys.path.insert/append of a path expression built from __file__), the
#     file's own directory, the directories any scanned file put on sys.path, and src/ (the rubiknetic package);
#   * files loaded from a path: any absolute path expression ending in ".py" that the scan can evaluate (an assigned
#     value or a call argument, e.g. spec_from_file_location(name, REPO / "x.py"), exec of a module constant), and a
#     repo-relative string literal ending in ".py" passed as a call argument (e.g. _load(name, "experiments/x.py"));
#   * __import__ / importlib.import_module with a literal name.
# A loader call (spec_from_file_location, exec, run_path, ...) whose path the scan cannot evaluate must be a reviewed
# site below, with the files it loads; a sys.path entry it cannot evaluate fails the test. Data files the scored path
# opens (robot model, calibration, meshes, magnet table, plans) are hashed artifacts of the manifest (run.artifacts),
# not checked here.
SCORED_PATH_ENTRIES = ("experiments/E9_scored_g4/run.py",          # runner; its worker imports seq_tour
                       "experiments/E9_scored_g4/criteria.py",     # verdict; executes analyze_faults.py from source
                       "experiments/E9_scored_g4/integrity.py",    # run-integrity check
                       "experiments/E9_scored_g4/verdict.py",      # verdict driver (§2: roots extended, R3-10)
                       "experiments/E9_scored_g4/selfcheck.py")    # §7.6 re-run tool (§2: roots extended, R3-10)
LOADER_CALLS = {"spec_from_file_location", "import_module", "run_path", "exec", "__import__", "load_source",
                "SourceFileLoader"}
_CALLERS = "path parameter; every call passes an evaluable path or a repo-relative literal (followed)"
# (file, enclosing function) -> (why the unevaluated path is covered, files it loads that the scan cannot see)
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


class _Scan(ast.NodeVisitor):
    """One source file: sys.path entries, imports, evaluable .py paths and unevaluated loader calls."""

    def __init__(self, path: Path, repo: Path):
        self.path, self.repo, self.env, self.func = path, repo, {}, "<module>"
        self.sys_path, self.imports, self.py_paths, self.problems, self.loader_sites = [], [], [], [], set()

    def ev(self, n):
        """Value of a path expression built from __file__, Path(), .resolve(), .parent, .parents[i], '/', str(),
        string literals and names assigned such values; None otherwise."""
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
        if literal_ok and isinstance(v, str) and (self.repo / v).is_file():      # repo-relative literal
            self.py_paths.append((self.repo / v).resolve())
            return True
        return False

    def visit_FunctionDef(self, node):
        """Function scope: parameters shadow module names; local assignments do not leak out."""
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


def _module_file(d: Path, dotted: str) -> Path | None:
    p = d.joinpath(*dotted.split("."))
    if p.with_suffix(".py").is_file():
        return p.with_suffix(".py")
    return p / "__init__.py" if (p / "__init__.py").is_file() else None


def static_closure(entries, repo: Path = REPO, reviewed: dict | None = None) -> tuple[set[str], list[str],
                                                                                    set[tuple[str, str]]]:
    """(repo files the entries may load, problems, unevaluated loader sites (file, function)). Modules outside the
    repo (stdlib, numpy, mujoco, ...) are not followed. reviewed: {(file, function): (reason, files it loads)}."""
    files, problems, sites, global_dirs = {}, [], set(), []
    todo = [(repo / e).resolve() for e in entries]
    src = (repo / "src").resolve()
    reviewed = REVIEWED_LOADER_SITES if reviewed is None else reviewed

    def rel(p: Path) -> str:
        return p.resolve().relative_to(repo.resolve()).as_posix()

    while todo:
        f = todo.pop()
        if f in files or not f.is_file() or not f.resolve().is_relative_to(repo.resolve()):
            continue
        s = _Scan(f, repo.resolve())
        s.visit(ast.parse(f.read_text(encoding="utf-8")))
        files[f] = s
        global_dirs += [d for d in s.sys_path if d not in global_dirs]
        problems += [f"{rel(f)}: {p}" for p in s.problems]
        sites |= {(rel(f), fn) for fn in s.loader_sites}
        todo += s.py_paths
        todo += [(repo / x).resolve() for fn in s.loader_sites for x in reviewed.get((rel(f), fn), ("", ()))[1]]
        for mod, names, level in s.imports:
            if level:                                       # relative import inside a package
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
                continue                                    # not a repo module
            parts = mod.split(".")
            todo += [m for m in (_module_file(d, ".".join(parts[:i])) for i in range(1, len(parts) + 1)) if m]
            todo += [m for m in (_module_file(d, f"{mod}.{n}") for n in names) if m]
    return {rel(f) for f in files}, problems, sites


def _covered(path: str, frozen) -> bool:
    return any(path == p or path.startswith(p.rstrip("/") + "/") for p in frozen)


def test_frozen_paths_cover_the_scored_path_static_closure():
    closure, problems, sites = static_closure(SCORED_PATH_ENTRIES)
    assert not problems, problems
    assert sites == set(REVIEWED_LOADER_SITES), sites ^ set(REVIEWED_LOADER_SITES)
    missing = sorted(p for p in closure if not _covered(p, R.FROZEN_PATHS))
    assert not missing, f"loaded by the scored path but not frozen: {missing}"


# The frozen compiler and planner (§2, R3-58), the §7.7 independence check and every frozen test file: what they load is
# frozen too, so a frozen file never runs unfrozen code. Loader sites reached only from these roots (test helpers whose
# path argument is evaluable at every call site, so the scan follows the files they load):
SUPPORT_ENTRIES = ("experiments/D28_g4_planner/compile.py", "experiments/D28_g4_planner/planner.py",
                   "experiments/D28_g4_planner/indep_check.py")
REVIEWED_SUPPORT_SITES = {
    ("tests/test_g4_criteria.py", "_load"): (_CALLERS, ()),
    ("tests/test_g4_handoff_pose.py", "_load"): (_CALLERS, ()),
    ("tests/test_g4_selfcheck.py", "_load_cmp_prefix"): ("exec of CMP_PREFIX (a constant, followed)", ()),
    ("tests/test_d42_memory_fixes.py", "_exec_defs"): (
        "exec of single definitions parsed from SEQ / HANDOFF (constants: seq_tour.rca_log_off, handoff.TraceBlocks)",
        ("experiments/D28_g4_planner/seq_tour.py", "experiments/D26_handoff_pilot/handoff.py")),
    ("tests/test_g4_criteria.py", "test_c2c_window_rule_matches_the_executor"): (
        "exec of single definitions parsed from SEQ_SRC (seq_tour.a7d_window_decision and the A7D_ constants; P-198)",
        ("experiments/D28_g4_planner/seq_tour.py",)),
}


def test_frozen_paths_cover_the_frozen_tests_and_compiler():
    frozen_tests = tuple(p for p in R.FROZEN_PATHS if p.startswith("tests/") and p.endswith(".py"))
    assert {"tests/test_g4_verdict.py", "tests/test_g4_selfcheck.py", "tests/test_g4_frames.py",
            "tests/test_g4_opened_files.py"} <= set(frozen_tests)
    for p in SUPPORT_ENTRIES:
        assert p in R.FROZEN_PATHS, p
    reviewed = {**REVIEWED_LOADER_SITES, **REVIEWED_SUPPORT_SITES}
    closure, problems, sites = static_closure(SUPPORT_ENTRIES + frozen_tests, reviewed=reviewed)
    assert not problems, problems
    assert sites <= set(reviewed), sites - set(reviewed)
    assert set(REVIEWED_SUPPORT_SITES) <= sites, set(REVIEWED_SUPPORT_SITES) - sites      # no stale review entry
    missing = sorted(p for p in closure if not _covered(p, R.FROZEN_PATHS))
    assert not missing, f"loaded by a frozen test, the compiler or the planner but not frozen: {missing}"


def test_frozen_paths_hold_the_review1_files():
    """Review 1 NB2 item 2 (text §2, R3-10, R3-58): the files the text names are frozen."""
    for p in ("experiments/E9_scored_g4/verdict.py", "experiments/E9_scored_g4/selfcheck.py",
              "tests/test_g4_verdict.py", "tests/test_g4_selfcheck.py", "tests/test_g4_frames.py",
              "experiments/D28_g4_planner/indep_check.py", "experiments/D28_g4_planner/compile.py",
              "experiments/D28_g4_planner/planner.py", "experiments/E9_scored_g4/scored_list.py",
              "experiments/E9_scored_g4/scored_trials.json", "tests/test_g4_scored_list.py"):
        assert p in R.FROZEN_PATHS, p
    for p in ("experiments/E9_scored_g4/verdict.py", "experiments/E9_scored_g4/selfcheck.py"):
        assert p in SCORED_PATH_ENTRIES, p


def test_static_closure_finds_the_known_chain():
    """Positive control on the real tree: the scan reaches the executor chain and the source-loaded files."""
    closure, _, _ = static_closure(SCORED_PATH_ENTRIES)
    for p in ("experiments/D28_g4_planner/seq_tour.py", "experiments/D26_handoff_pilot/handoff.py",
              "experiments/G3_env/diagnostics/squaring/fresh_check_b1c/fresh_run.py",
              "experiments/G3_env/diagnostics/squaring/offset_fix/of_run.py",
              "experiments/D18_two_arm_m7/two_arm.py", "experiments/D17_real_holder_m7/hold.py",
              "experiments/E7_scored_m7/run.py",                  # loaded from a path by D16 grip_probe.load_e7
              "experiments/D28_g4_planner/analyze_faults.py",     # executed from source by criteria.py
              "src/rubiknetic/cube_physics/rig.py", "src/rubiknetic/cube_logic/cubie.py"):
        assert p in closure, p


def test_static_closure_on_a_synthetic_tree(tmp_path):
    """Each resolution rule, and the two failure modes (unevaluable sys.path entry, unreviewed loader call)."""
    (tmp_path / "src" / "pkg").mkdir(parents=True)
    (tmp_path / "src" / "pkg" / "__init__.py").write_text("from . import sub\n", encoding="utf-8")
    (tmp_path / "src" / "pkg" / "sub.py").write_text("", encoding="utf-8")
    (tmp_path / "a" / "lib").mkdir(parents=True)
    (tmp_path / "b").mkdir()
    (tmp_path / "a" / "main.py").write_text(
        "import sys, json\nfrom pathlib import Path\nHERE = Path(__file__).resolve().parent\n"
        "sys.path.insert(0, str(HERE / 'lib'))\nimport helper\nimport pkg.sub\n"
        "def f():\n    import importlib.util as u\n"
        "    s = u.spec_from_file_location('x', HERE.parent / 'b' / 'loaded.py')\n"
        "    _load('y', 'b/rel.py')\n", encoding="utf-8")
    (tmp_path / "b").mkdir(exist_ok=True)
    (tmp_path / "b" / "rel.py").write_text("", encoding="utf-8")
    (tmp_path / "a" / "lib" / "helper.py").write_text("import sibling\n__import__('dyn')\n", encoding="utf-8")
    (tmp_path / "a" / "lib" / "sibling.py").write_text("", encoding="utf-8")
    (tmp_path / "a" / "lib" / "dyn.py").write_text("", encoding="utf-8")
    (tmp_path / "b" / "loaded.py").write_text("import os\n", encoding="utf-8")
    (tmp_path / "b" / "unused.py").write_text("", encoding="utf-8")
    closure, problems, sites = static_closure(["a/main.py"], repo=tmp_path)
    assert closure == {"a/main.py", "a/lib/helper.py", "a/lib/sibling.py", "a/lib/dyn.py", "b/loaded.py", "b/rel.py",
                       "src/pkg/__init__.py", "src/pkg/sub.py"}
    assert not problems and not sites
    (tmp_path / "b" / "loaded.py").write_text(
        "import sys, os\nsys.path.insert(0, os.environ['X'])\n"
        "def g(p):\n    exec(open(p).read())\n", encoding="utf-8")
    closure, problems, sites = static_closure(["a/main.py"], repo=tmp_path)
    assert len(problems) == 1 and "sys.path entry not evaluable" in problems[0] and sites == {("b/loaded.py", "g")}
    assert "b/unused.py" not in closure
    closure, _, _ = static_closure(["a/main.py"], repo=tmp_path,
                                   reviewed={("b/loaded.py", "g"): ("test", ("b/unused.py",))})
    assert "b/unused.py" in closure                          # a reviewed site's listed files are followed
    assert not _covered("b/unused.py", ["b/loaded.py"]) and _covered("src/pkg/sub.py", ["src/pkg"])
    assert not _covered("src/pkgx/a.py", ["src/pkg"])


def test_frozen_paths_after_series_s():
    """Freeze commit FC3 (edit P16's name check in a freeze-test group; review of the freeze fixes 2026-12-22, question 2):
    round 4 (P-277) brought five, the first below; series S three; the gap check (D64, P-239) five; the SHA-256 of the list (in order, joined by newlines)
    pins it, so a swapped entry fails too."""
    frozen = list(R.FROZEN_PATHS)
    assert len(frozen) == 97 and len(set(frozen)) == 97
    assert {"tools/verify_g4.py", "tools/verify_g1.py"} <= set(frozen)                     # the second judge (Y3d)
    closure, problems, _ = static_closure(("tools/verify_g4.py",))
    assert {p for p in closure if p.startswith("tools/")} == {"tools/verify_g4.py", "tools/verify_g1.py"}
    assert all(_covered(p, frozen) for p in closure)                          # whatever else it loads is frozen, too; the two
    assert sorted(problems) == [f"tools/{x}.py: main: sys.path entry not evaluable: sys.path.insert(0, str(repo / 'src'))"    # places the scan
                                for x in ("verify_g1", "verify_g4")]            # cannot follow lead to the frozen package src/rubiknetic
    assert {"experiments/E9_scored_g4/aim_check.py", *("experiments/D28_g4_planner/" + x for x in (
        "aim.py", "aim_numbers.json", "aim_numbers.sha256", "turn_log.py"))} <= set(frozen)
    assert {"experiments/E9_scored_g4/pilot_r2/check_plans.py", "experiments/E9_scored_g4/pilot_r2/make_trials.py",
            "tests/test_g4_check_plans.py"} <= set(frozen)
    assert {"experiments/D64_scored_plan_checks/" + x for x in (
        "gap_check.py", "gap_measure.py", "plan_table.py", "test_d64_plan_checks.py", "results/scored_g4_gaps.json")} <= set(frozen)
    assert hashlib.sha256("\n".join(frozen).encode()).hexdigest() == \
        "a28ef8a63b51f1dd26215cb500287caa94f5df1720a0516050dac3810addda7d"


def test_frozen_paths_exist_and_keep_the_provisional_note():
    """Every frozen path exists, except the registered scored list, which is written at the freeze (pre-review B4).
    Until then a scored start is refused (test_scored_start_needs_the_registered_list); a frozen path that does not
    exist matches nothing in `git diff` / `git status`, and an uncommitted list is refused by require_clean_commit."""
    assert set(R.WRITTEN_AT_FREEZE) <= set(R.FROZEN_PATHS)
    assert R.WRITTEN_AT_FREEZE == (R.SCORED_TRIALS_FILE.relative_to(REPO).as_posix(),
                                   "experiments/D64_scored_plan_checks/results/scored_g4_gaps.json")     # D64: gap result
    assert "experiments/E9_scored_g4/scored_list.py" in R.FROZEN_PATHS
    for p in R.FROZEN_PATHS:
        assert (REPO / p).exists() or p in R.WRITTEN_AT_FREEZE, p
    assert len(set(R.FROZEN_PATHS)) == len(R.FROZEN_PATHS)
    assert "PROVISIONAL" in (E9 / "run.py").read_text(encoding="utf-8").split("FROZEN_PATHS = [", 1)[0][-1600:]


# ---- trial file validation ----------------------------------------------------------------------------------------------
def _refused(raw, root, match):
    with pytest.raises(SystemExit, match=match) as e:
        R.load_trials(raw, plan_root=root)
    assert e.value.code == 2


def test_trial_file_validation(tmp_path):
    root = tmp_path / "repo"
    raw = _doc(root)
    doc = R.load_trials(raw, plan_root=root)
    assert all(len(t["plan_sha256"]) == 64 for t in doc["trials"]) and len(doc["plan_hashes"]) == 4
    for k in R.CONFIG_REQUIRED:
        bad = json.loads(json.dumps(raw))
        bad["config"][k] = None
        _refused(bad, root, f"{k} is required")
    bad = json.loads(json.dumps(raw))
    bad["config"]["void_policy"] = "replace"                        # D5 (b): not chosen, not implemented
    _refused(bad, root, "not implemented")
    bad = json.loads(json.dumps(raw))
    bad["config"]["failure_reason_map"]["void_start"] = "VOID"
    _refused(bad, root, "taxonomy")
    bad = json.loads(json.dumps(raw))
    bad["trials"][0]["draw_seed"] += 1
    _refused(bad, root, "draw_seed")
    bad = json.loads(json.dumps(raw))
    bad["trials"][1]["sequence"] = "U U U U U U"
    _refused(bad, root, "random_scramble")
    bad = json.loads(json.dumps(raw))
    bad["trials"][2]["seed"] = 500
    _refused(bad, root, "outside the config's seed_ranges")
    bad = json.loads(json.dumps(raw))
    bad["trials"][1]["seed"] = bad["trials"][0]["seed"]
    _refused(bad, root, "used twice")
    bad = json.loads(json.dumps(raw))
    bad["trials"][0]["fault"], bad["trials"][0]["fault_op"] = "TF1", 0      # before any turn
    _refused(bad, root, "at least one turn")
    bad["trials"][0]["fault"], bad["trials"][0]["fault_op"] = "TF3", 3      # op 3 is a b_receive
    _refused(bad, root, "not a turn op")
    bad = json.loads(json.dumps(raw))
    bad["trials"][0]["scored"] = True
    _refused(bad, root, "does not match the file's mode")
    bad = json.loads(json.dumps(raw))
    bad["trials"][0]["hold"] = "c2"
    _refused(bad, root, "hold")
    p = root / raw["trials"][3]["plan"]
    pl = json.loads(p.read_text())
    pl["meta"]["moves"] = "U"
    p.write_text(json.dumps(pl))
    _refused(raw, root, "plan meta")


def test_scored_conditions_and_faults(tmp_path):
    root = tmp_path / "repo"
    raw = _doc(root, n=2, mode="scored", exps=["G4-1", "G4-2"], faults=[(None, None), ("TF1", 3)])
    R.load_trials(raw, plan_root=root)
    raw["trials"][1]["exp"] = "G4-4"                               # TF3's condition with TF1
    _refused(raw, root, "requires fault TF3")
    raw["trials"][1]["exp"] = "SMOKE"
    _refused(raw, root, "not a scored G4 condition")


# ---- run procedure --------------------------------------------------------------------------------------------------------
def test_happy_path_manifest_records_ledger_arrays(tmp_path):
    root, raw, doc = _setup(tmp_path)
    out = tmp_path / "results"
    ex = make_exec()
    assert _ex(out, doc, root, ex) == 4
    man = json.loads((out / R.MANIFEST).read_text())
    assert man["gate"] == "G4" and man["mode"] == "smoke" and man["config"] == CFG
    assert all(t["plan_sha256"] == doc["plan_hashes"][t["plan"]] for t in man["trials"])
    assert set(doc["plan_hashes"]) <= set(man["artifacts"]) and man["frozen_paths"] == R.FROZEN_PATHS
    lines = R.read_lines(out / R.LEDGER)
    assert len(lines) == 4 and len(R.read_lines(out / R.STARTS)) == 1
    for line in lines:
        k = (line["exp"], line["tid"])
        assert R._sha(R.record_path(out, k).read_bytes()) == line["sha256"]
        assert set(line["arrays"]) == {"trace", "signals"}
        for n, h in line["arrays"].items():
            assert R._sha(R.array_path(out, k, n).read_bytes()) == h
        rec = json.loads(R.record_path(out, k).read_text())
        for f in ("experiment", "trial_id", "scored", "smoke", "manifest_commit", "start_head", "draw_seed",
                  "replacement_r", "plan_sha256", "loadavg_start", "free_mem_gb_start", "peak_rss_mb",
                  "failure_reason", "array_files"):
            assert f in rec, f
        assert rec["failure_reason"] is None and rec["smoke"] is True and rec["scored"] is False
        with np.load(R.array_path(out, k, "trace")) as z:
            assert np.array_equal(z["tr"], np.arange(12.0).reshape(3, 4) * rec["seed"])
    assert ex.seeds_seen == [None] * 4                              # smoke: seq_tour's own guard applies
    assert _integrity(out, raw, root)[0] is None


def test_scored_run_passes_manifest_seeds_to_the_executor(tmp_path):
    root, raw, doc = _setup(tmp_path, n=2, mode="scored", exps=["G4-1", "G4-1"])
    ex = make_exec()
    _ex(tmp_path / "results", doc, root, ex)
    assert ex.seeds_seen == [[1, 2], [1, 2]]
    status, probs, _, recs = _integrity(tmp_path / "results", raw, root, mode="scored", frozen_paths=R.FROZEN_PATHS)
    assert status is None, probs
    assert all(r["scored"] and not r["smoke"] for r in recs.values())


def test_one_tour_per_spawned_worker(tmp_path):
    root, raw, doc = _setup(tmp_path, n=2)
    out = tmp_path / "results"
    assert _ex(out, doc, root, SpawnExec, in_process=False) == 2
    recs = [json.loads(R.record_path(out, ("SMOKE", t["tid"])).read_text()) for t in doc["trials"]]
    pids = {r["worker_pid"] for r in recs}
    assert len(pids) == 2 and os.getpid() not in pids
    assert all(r["worker_env_mark"] == str(out.resolve()) for r in recs)
    assert R.RUNNER_ENV not in os.environ
    assert _integrity(out, raw, root)[0] is None


@pytest.mark.parametrize("stop_point", R.STOP_POINTS)
def test_kill_and_resume(tmp_path, stop_point):
    root, raw, doc = _setup(tmp_path)
    out = tmp_path / "results"
    with pytest.raises(_Killed):
        _ex(out, doc, root, stop_after=2, stop_point=stop_point, kill=_kill)
    st = _integrity(out, raw, root)[0]
    assert st == ("INCOMPLETE" if stop_point == "after_ledger" else "INVALID")
    assert _ex(out, doc, root) in (2, 3)
    starts = R.read_lines(out / R.STARTS)
    assert len(starts) == 2
    orphans, rec = starts[1]["orphans"], starts[1]["reconciled"]
    n_orph = {"after_array_tmp": 2, "after_array_link": 3, "after_tmp": 3, "after_link": 1, "after_ledger": 0}
    assert len(orphans) == n_orph[stop_point]
    assert len(rec) == (1 if stop_point == "after_link" else 0)
    assert all(R._sha((out / o["moved_to"]).read_bytes()) == o["sha256"] for o in orphans)
    assert not list(out.glob("*/.*.tmp"))                          # the rerun wrote fresh files in their place
    assert len(R.read_lines(out / R.LEDGER)) == 4
    status, probs, _, recs = _integrity(out, raw, root)
    assert status is None and len(recs) == 4, probs


def test_interrupt_then_resume_completes(tmp_path):
    root, raw, doc = _setup(tmp_path)
    out = tmp_path / "results"
    with pytest.raises(R.Interrupted):
        _ex(out, doc, root, stop_after=1)
    assert _integrity(out, raw, root)[0] == "INCOMPLETE"
    assert _ex(out, doc, root) == 3
    assert _integrity(out, raw, root)[0] is None


def test_load_errors_are_retried_at_most_three_times(tmp_path):
    root, raw, doc = _setup(tmp_path, n=1)
    j = {**doc["trials"][0], "commit": "abc", "head": "abc", "start_k": 1, "scored_seeds": None,
         "failure_reason_map": CFG["failure_reason_map"]}

    def flaky(trial, calls, cls):
        if calls["n"] < 3:
            raise FileNotFoundError("empty mesh file")             # before the first control step
        cls.started = True
        return {"seed": trial["seed"]}, {}
    ex = make_exec(flaky)
    key, rec, arrays = R.run_job(j, ex)
    assert ex.calls["n"] == 3 and len(rec["load_retries"]) == 2 and "harness_exception" not in rec

    def never(trial, calls, cls):
        raise ValueError("ParseXML: empty file")
    ex = make_exec(never)
    with pytest.raises(OSError, match="model load failed 3 times"):
        R.run_job(j, ex)
    assert ex.calls["n"] == 3
    out = tmp_path / "results"
    with pytest.raises(R.Interrupted, match="model load failed"):   # an interruption, never a record
        _ex(out, doc, root, make_exec(never))
    assert not R.record_path(out, ("SMOKE", "tour_s1")).exists() and not R.read_lines(out / R.LEDGER)


@pytest.mark.parametrize("exc", [MemoryError(), OSError("disk"), FileNotFoundError("x.npz")],
                         ids=lambda e: type(e).__name__)
def test_memory_and_os_errors_after_start_interrupt(tmp_path, exc):
    root, raw, doc = _setup(tmp_path, n=2)
    out = tmp_path / "results"

    def boom(trial, calls, cls):
        cls.started = True
        raise exc
    ex = make_exec(boom)
    with pytest.raises(R.Interrupted, match=type(exc).__name__):
        _ex(out, doc, root, ex)
    assert ex.calls["n"] == 1 and not R.read_lines(out / R.LEDGER)
    assert _ex(out, doc, root) == 2                                  # resumable
    assert _integrity(out, raw, root)[0] is None


def test_other_exception_after_start_is_a_failing_record(tmp_path):
    root, raw, doc = _setup(tmp_path, n=2)
    out = tmp_path / "results"

    def bug(trial, calls, cls):
        cls.started = True
        if trial["seed"] == 2:
            raise ValueError("a genuine bug")
        return {"seed": trial["seed"], **_tour(trial)}, _arrays(trial["seed"])
    ex = make_exec(bug)
    assert _ex(out, doc, root, ex) == 2 and ex.calls["n"] == 2          # not retried
    rec = json.loads(R.record_path(out, ("SMOKE", "tour_s2")).read_text())
    assert "ValueError: a genuine bug" in rec["fail_reasons"][0] and "Traceback" in rec["harness_exception"]
    assert rec["failure_reason"] == "OTHER" and rec["array_files"] == {} and rec["load_retries"] == []
    assert _integrity(out, raw, root)[0] is None


def test_tour_record_may_not_carry_runner_fields(tmp_path):
    root, raw, doc = _setup(tmp_path, n=1)

    def clash(trial, calls, cls):
        cls.started = True
        return {"seed": trial["seed"], "experiment": "forged"}, _arrays(1)
    _ex(tmp_path / "results", doc, root, make_exec(clash))
    rec = json.loads(R.record_path(tmp_path / "results", ("SMOKE", "tour_s1")).read_text())
    assert "runner fields" in rec["harness_exception"] and rec["experiment"] == "SMOKE"


def test_void_start_fails_the_trial(tmp_path):
    """P-183 D5 (a): a void start is a failing record (flagged, taxonomy reason), never replaced."""
    root, raw, doc = _setup(tmp_path, n=2)
    out = tmp_path / "results"

    def void(trial, calls, cls):
        cls.started = True
        if trial["seed"] == 1:
            return {"seed": 1, "void": True, "t0": {"void_reasons": ["t0 offset"]}, **_tour(trial)}, {}
        return {"seed": trial["seed"], "void": False, **_tour(trial)}, _arrays(trial["seed"])
    ex = make_exec(void)
    assert _ex(out, doc, root, ex) == 2 and ex.calls["n"] == 2
    rec = json.loads(R.record_path(out, ("SMOKE", "tour_s1")).read_text())
    assert rec["void_start"] is True and rec["failure_reason"] == "OTHER"
    assert "void_start" not in json.loads(R.record_path(out, ("SMOKE", "tour_s2")).read_text())
    assert _integrity(out, raw, root)[0] is None


def test_record_never_overwritten(tmp_path):
    out = tmp_path / "results"
    R.write_trial_files(out, ("X", "t1"), {"a": 1}, {}, 1)
    with pytest.raises(FileExistsError):
        R.write_trial_files(out, ("X", "t1"), {"a": 2}, {}, 1)


# ---- refusals -----------------------------------------------------------------------------------------------------------
def test_free_memory_refusal(tmp_path):
    root, raw, doc = _setup(tmp_path, n=1)
    out = tmp_path / "results"
    with pytest.raises(SystemExit, match="memory available < min_free_mem_gb") as e:
        _ex(out, doc, root, mem_available=lambda: 0.5)
    assert e.value.code == 2 and not out.exists()
    with pytest.raises(SystemExit, match="cannot be read"):
        _ex(out, doc, root, mem_available=lambda: None)
    nocfg = json.loads(json.dumps(doc))
    nocfg["config"]["min_free_mem_gb"] = None
    with pytest.raises(SystemExit, match="min_free_mem_gb is required"):
        _ex(out, nocfg, root)
    with pytest.raises(R.Interrupted):
        _ex(out, doc, root, stop_after=1)
    with pytest.raises(SystemExit, match="memory available"):        # a resume is refused as well
        _ex(out, doc, root, mem_available=lambda: 0.9)


# ---- low memory before a tour: wait, then interrupt (P-186 (3), brief #3 a) ----------------------------------------------
class _MemSim:
    """Scripted MemAvailable reader, run log and fake monotonic clock. Until the run log shows the "start k:" line (the
    start check and the STARTS line) every reading is `start_gb`; after it, readings come from `script`, one per call,
    then `after_gb`. sleep() only advances the clock."""

    def __init__(self, script, start_gb=64.0, after_gb=64.0, started=False):
        self.script, self.start_gb, self.after_gb, self.started = list(script), start_gb, after_gb, started
        self.t, self.sleeps, self.lines, self.reads = 0.0, [], [], 0

    def mem(self):
        if not self.started:
            return self.start_gb
        self.reads += 1
        return self.script.pop(0) if self.script else self.after_gb

    def log(self, s):
        self.lines.append(s)
        if s.startswith("start "):
            self.started = True

    def sleep(self, s):
        self.sleeps.append(s)
        self.t += s

    def clock(self):
        return self.t

    def waits(self):
        return [x for x in self.lines if x.startswith("MEMWAIT")]

    def kw(self):
        return {"mem_available": self.mem, "log": self.log, "sleep": self.sleep, "clock": self.clock}


def _exm(out, doc, root, sim, executor=None, **kw):
    kw.setdefault("find_workers", lambda out: [])
    kw.setdefault("in_process", True)
    return R.execute(out, doc, "abc", ENV, "abc", executor=executor or make_exec(), arts=_arts(root, doc),
                     check_git=False, **sim.kw(), **kw)


def _rec(out, tid, exp="SMOKE"):
    return json.loads(R.record_path(out, (exp, tid)).read_text())


def test_mem_wait_constants_and_defaults():
    import inspect
    assert R.MEM_POLL_S == 60.0 and R.MEM_WAIT_MAX_S == 6 * 3600.0
    ex, wf = inspect.signature(R.execute).parameters, inspect.signature(R.wait_for_memory).parameters
    assert ex["mem_poll_s"].default == wf["poll_s"].default == 60.0
    assert ex["mem_wait_max_s"].default == wf["max_s"].default == 21600.0
    assert ex["mem_available"].default is wf["mem_available"].default is R.mem_available_gb   # the start check's reader


def test_no_wait_when_memory_is_ample(tmp_path):
    root, raw, doc = _setup(tmp_path, n=3)
    out = tmp_path / "results"
    sim = _MemSim([])
    assert _exm(out, doc, root, sim) == 3
    assert sim.sleeps == [] and sim.waits() == [] and sim.reads == 3     # one reading before each tour, nothing else
    assert all(_rec(out, t["tid"])["mem_wait"] is None for t in doc["trials"])
    assert len(R.read_lines(out / R.STARTS)) == 1
    assert _integrity(out, raw, root)[0] is None


def test_mem_wait_recovers_after_polls(tmp_path):
    root, raw, doc = _setup(tmp_path, n=2)
    out = tmp_path / "results"
    sim = _MemSim([0.5, 0.6, 0.7, 1.5])          # tour 1: three readings below 1.0 GB, the fourth above; tour 2: ample
    ex = make_exec()
    assert _exm(out, doc, root, sim, ex) == 2 and ex.calls["n"] == 2
    assert sim.sleeps == [60.0] * 3
    w = sim.waits()
    assert len(w) == 4 and all(x.startswith(f"MEMWAIT SMOKE/tour_s1 poll {i + 1}: ") for i, x in enumerate(w))
    assert all("min_free_mem_gb 1.0 GB" in x for x in w)
    assert [x.rsplit("-> ", 1)[1] for x in w] == ["wait 60 s"] * 3 + ["continue"]
    assert "free 0.50 GB" in w[0] and "free 1.50 GB, min_free_mem_gb 1.0 GB, waited 180 s of max 21600 s" in w[3]
    assert sim.lines.index(w[-1]) < next(i for i, x in enumerate(sim.lines) if x.startswith("RECORD SMOKE/tour_s1"))
    mw = _rec(out, "tour_s1")["mem_wait"]
    assert (mw["threshold_gb"], mw["waited_s"], mw["poll_s"], mw["max_s"]) == (1.0, 180.0, 60.0, 21600.0)
    assert [(p["free_gb"], p["waited_s"]) for p in mw["polls"]] == [(0.5, 0), (0.6, 60), (0.7, 120), (1.5, 180)]
    for p, line in zip(mw["polls"], w):
        assert datetime.fromisoformat(p["time"]).tzinfo is not None and f": {p['time']} free " in line
    assert _rec(out, "tour_s2")["mem_wait"] is None
    assert len(R.read_lines(out / R.STARTS)) == 1                    # a recovered wait uses no start
    assert _integrity(out, raw, root)[0] is None


@pytest.mark.parametrize("max_s, sleeps", [(300.0, [60.0] * 5), (150.0, [60.0, 60.0, 30.0])])
def test_mem_wait_timeout_interrupts_and_uses_a_start(tmp_path, max_s, sleeps):
    root, raw, doc = _setup(tmp_path, n=2)
    out = tmp_path / "results"
    sim = _MemSim([], after_gb=0.5)
    ex = make_exec()
    msg = (rf"low memory before tour SMOKE/tour_s1: free 0\.50 GB < min_free_mem_gb 1\.0 GB after waiting "
           rf"{max_s:.0f} s \({len(sleeps) + 1} readings, every 60 s, max {max_s:.0f} s; §7\.3, P-186 \(3\)\)")
    with pytest.raises(R.Interrupted, match=msg):
        _exm(out, doc, root, sim, ex, mem_wait_max_s=max_s)
    assert sim.sleeps == sleeps and sum(sim.sleeps) == max_s and ex.calls["n"] == 0
    w = sim.waits()
    assert len(w) == len(sleeps) + 1 and w[-1].endswith("-> interrupt")
    assert all(x.endswith("-> wait 60 s") for x in w[:-2])
    assert not R.read_lines(out / R.LEDGER) and not any(out.glob("SMOKE/*"))
    assert len(R.read_lines(out / R.STARTS)) == 1                    # the start is logged, so it counts (§7.3)
    assert _integrity(out, raw, root)[0] == "INCOMPLETE"
    assert _ex(out, doc, root) == 2                                  # resumed when memory is free
    assert len(R.read_lines(out / R.STARTS)) == 2 and _integrity(out, raw, root)[0] is None


def test_mem_wait_timeout_on_a_later_tour_keeps_earlier_records(tmp_path):
    root, raw, doc = _setup(tmp_path, n=3)
    out = tmp_path / "results"
    sim = _MemSim([64.0], after_gb=0.2)
    with pytest.raises(R.Interrupted, match="low memory before tour SMOKE/tour_s2"):
        _exm(out, doc, root, sim, mem_wait_max_s=120.0)
    assert [x["tid"] for x in R.read_lines(out / R.LEDGER)] == ["tour_s1"]
    assert _rec(out, "tour_s1")["mem_wait"] is None
    with pytest.raises(SystemExit, match="memory available < min_free_mem_gb"):   # still low: the resume is refused
        _ex(out, doc, root, mem_available=lambda: 0.2)                       # (exit 2, no start used)
    assert len(R.read_lines(out / R.STARTS)) == 1
    assert _ex(out, doc, root) == 2 and _integrity(out, raw, root)[0] is None


def test_mem_wait_threshold_is_the_config_value(tmp_path):
    cfg = {"min_free_mem_gb": 4.0}
    sim = _MemSim([4.0], started=True)                               # equal to the threshold: enough, as at the start
    assert R.wait_for_memory(cfg, "X/t", **sim.kw()) is None and sim.lines == [] and sim.sleeps == []
    sim = _MemSim([3.99, 4.0], started=True)
    mw = R.wait_for_memory(cfg, "X/t", now=lambda: "T", **sim.kw())
    assert mw["threshold_gb"] == 4.0 and [p["free_gb"] for p in mw["polls"]] == [3.99, 4.0]
    assert sim.lines == ["MEMWAIT X/t poll 1: T free 3.99 GB, min_free_mem_gb 4.0 GB, waited 0 s of max 21600 s "
                         "-> wait 60 s",
                         "MEMWAIT X/t poll 2: T free 4.00 GB, min_free_mem_gb 4.0 GB, waited 60 s of max 21600 s "
                         "-> continue"]
    sim = _MemSim([None, 5.0], started=True)                         # unreadable counts as low, as at the start
    mw = R.wait_for_memory(cfg, "X/t", poll_s=7.0, **sim.kw())
    assert "free unreadable" in sim.lines[0] and sim.sleeps == [7.0] and mw["waited_s"] == 7.0
    # in a run, the threshold is the trial file's config min_free_mem_gb, the same value the start check uses
    root, raw, doc = _setup(tmp_path, n=1, cfg={**CFG, "min_free_mem_gb": 3.0})
    out = tmp_path / "results"
    sim = _MemSim([2.9, 3.0], start_gb=3.0)
    assert _exm(out, doc, root, sim) == 1
    assert len(sim.waits()) == 2 and all("min_free_mem_gb 3.0 GB" in x for x in sim.waits())
    assert _rec(out, "tour_s1")["mem_wait"]["threshold_gb"] == 3.0
    with pytest.raises(SystemExit, match="2.90 GB memory available < min_free_mem_gb 3.0 GB"):
        _ex(tmp_path / "results2", doc, root, mem_available=lambda: 2.9)


class SpawnMarkExec(SpawnExec):
    """SpawnExec that leaves a marker <results>/../started/<tid> when a worker starts a tour (module level, so
    spawned workers can import it)."""

    @classmethod
    def run_tour(cls, trial, scored_seeds):
        d = Path(os.environ[R.RUNNER_ENV]).parent / "started"
        d.mkdir(exist_ok=True)
        (d / trial["tid"]).write_text(str(os.getpid()))
        return super().run_tour(trial, scored_seeds)


def _started(out):
    d = out.parent / "started"
    return sorted(p.name for p in d.iterdir()) if d.is_dir() else []


def _recorded(out):
    return sorted(x["tid"] for x in R.read_lines(out / R.LEDGER))


@pytest.mark.parametrize("workers", [1, 2])
def test_mem_wait_timeout_with_spawned_workers_runs_no_queued_tour(tmp_path, workers):
    """R9 of the pre-review: the check is made when each tour is submitted (tours are not queued in the pool in
    advance), and a wait timeout leaves no tour queued or running whose result would be discarded."""
    root, raw, doc = _setup(tmp_path, n=3)
    out = tmp_path / "results"
    sim = _MemSim([64.0], after_gb=0.5)            # tour 1 starts; memory low from the next reading on
    with pytest.raises(R.Interrupted, match="low memory before tour SMOKE/tour_s2"):
        _exm(out, doc, root, sim, SpawnMarkExec, in_process=False, n_workers=workers, mem_wait_max_s=120.0)
    assert _started(out) == _recorded(out) == ["tour_s1"]           # nothing ran that was not recorded
    deferred = [x for x in sim.lines if " deferred: " in x]
    assert len(deferred) == (1 if workers == 2 else 0)               # 2 workers: tour 2 held while tour 1 ran
    assert sim.lines.index(next(x for x in sim.lines if x.startswith("RECORD SMOKE/tour_s1"))) < \
        sim.lines.index(sim.waits()[-1])                              # the blocking wait came after tour 1's record
    assert R.RUNNER_ENV not in os.environ
    assert _ex(out, doc, root) == 2 and _integrity(out, raw, root)[0] is None


def test_mem_wait_two_workers_defers_then_recovers(tmp_path):
    root, raw, doc = _setup(tmp_path, n=3)
    out = tmp_path / "results"
    sim = _MemSim([64.0, 0.5, 0.5, 2.0])           # tour 1 ok; tour 2 deferred, then waits 1 poll; tour 3 ok
    assert _exm(out, doc, root, sim, SpawnMarkExec, in_process=False, n_workers=2) == 3
    assert _started(out) == _recorded(out) == ["tour_s1", "tour_s2", "tour_s3"]
    assert len([x for x in sim.lines if " deferred: " in x]) == 1 and sim.sleeps == [60.0]
    assert _rec(out, "tour_s2")["mem_wait"]["waited_s"] == 60.0
    assert _rec(out, "tour_s1")["mem_wait"] is None and _rec(out, "tour_s3")["mem_wait"] is None
    assert _integrity(out, raw, root)[0] is None


def test_mem_wait_with_spawned_workers(tmp_path):
    root, raw, doc = _setup(tmp_path, n=2)
    out = tmp_path / "results"
    sim = _MemSim([0.5, 0.5, 2.0])
    assert _exm(out, doc, root, sim, SpawnExec, in_process=False) == 2
    recs = [_rec(out, t["tid"]) for t in doc["trials"]]
    assert len({r["worker_pid"] for r in recs}) == 2 and os.getpid() not in {r["worker_pid"] for r in recs}
    assert len(recs[0]["mem_wait"]["polls"]) == 3 and recs[1]["mem_wait"] is None
    assert sim.sleeps == [60.0, 60.0] and len(sim.waits()) == 3
    assert R.RUNNER_ENV not in os.environ
    assert _integrity(out, raw, root)[0] is None


def test_first_start_refuses_nonempty_folder(tmp_path):
    root, raw, doc = _setup(tmp_path, n=1)
    out = tmp_path / "results"
    out.mkdir()
    (out / "x.json").write_text("{}")
    with pytest.raises(SystemExit, match="not empty"):
        _ex(out, doc, root)


def test_frozen_scored_main_refuses_nonempty_results(tmp_path, monkeypatch):
    root, raw, doc = _setup(tmp_path, n=2, mode="scored", exps=["G4-1", "G4-1"],
                            cfg={**CFG, "min_free_mem_gb": 0.001, "min_free_disk_gb": 0.001})
    tf = tmp_path / "scored_trials.json"
    tf.write_text(json.dumps(raw))
    out = tmp_path / "scored_results"
    out.mkdir()
    (out / "leftover.json").write_text("{}")
    monkeypatch.setattr(R, "FROZEN", True)
    monkeypatch.setattr(R, "SCORED_TRIALS_FILE", tf)
    monkeypatch.setattr(R, "OUT", out)
    monkeypatch.setattr(R, "REPO", root)                          # plan paths resolve under the synthetic root
    monkeypatch.setattr(R, "_git", lambda *a: "")
    monkeypatch.setattr(R, "environment", lambda: ENV)
    monkeypatch.setattr(R, "location_problems", lambda paths: [])
    monkeypatch.setattr(R, "artifacts", lambda **kw: {})
    monkeypatch.setattr(R, "mem_available_gb", lambda: 64.0)
    monkeypatch.setattr(R.load_trials, "__defaults__", (root, True))
    with pytest.raises(SystemExit, match="breaks or lacks its rules") as e:   # B4: the registered rules first
        R.main(["scored"])
    assert e.value.code == 2 and "undecided:" not in str(e.value)    # P-187: every rule parameter decided
    assert any("R1 G4-1/tour_s1: seed 1 outside the scored block 33000-33999" in x for x in str(e.value).split("\n"))
    monkeypatch.setattr(R, "scored_list_problems", lambda doc, plan_root=None: [])
    with pytest.raises(SystemExit, match="not what the pilot of record was flown with"):
        R.main(["scored"])
    monkeypatch.setattr(R, "pilot_differences", lambda *a: [])
    with pytest.raises(SystemExit, match="not empty") as e:
        R.main(["scored"])
    assert e.value.code == 2 and [p.name for p in out.iterdir()] == ["leftover.json"]


def test_scored_start_is_flown_with_what_the_pilot_of_record_was_flown_with():
    """PR4's committed manifest gives the registered values; any other version, shape, table or number of files is named."""
    man = json.loads((E9 / "pilot_r4/run/results/MANIFEST.json").read_text(encoding="utf-8"))
    env, arts, plans = man["environment"], man["artifacts"], {t["plan"] for t in man["trials"]}
    assert len(plans) == 10 and len(arts) == 51 and R.pilot_differences(env, arts, plans) == []
    for k in R.PILOT_ENVIRONMENT:
        (p,) = R.pilot_differences({**env, k: "9.9"}, arts, plans)
        assert p.startswith(f"{k} '9.9'")
        assert R.pilot_differences({x: v for x, v in env.items() if x != k}, arts, plans)
    shape = next(k for k in arts if k.startswith("third_party_cad/"))
    table = next(k for k in arts if "/tables/" in k)
    for other in ({**arts, shape: "0" * 64}, {**arts, table: "0" * 64}, {k: v for k, v in arts.items() if k != shape}, {**arts, "more.stl": "0" * 64}):
        assert any("not the 41 files" in p for p in R.pilot_differences(env, other, plans))
    src = (E9 / "run.py").read_text(encoding="utf-8").split("def _main(a) -> None:", 1)[1]
    assert src.index("pilot_differences(env, arts") < src.index("n = execute(out, doc")                       # before the manifest is written


def test_scored_start_needs_the_registered_list(tmp_path, monkeypatch):
    monkeypatch.setattr(R, "FROZEN", True)
    monkeypatch.setattr(R, "SCORED_TRIALS_FILE", tmp_path / "scored_trials.json")
    with pytest.raises(SystemExit, match="registered list .* does not exist") as e:
        R.main(["scored"])
    assert e.value.code == 2


def test_scored_list_module_is_loaded_once_under_its_package_name():
    SL = R.scored_list_rules()
    assert SL is R.scored_list_rules() and SL is importlib.import_module("experiments.E9_scored_g4.scored_list")
    assert Path(SL.__file__).resolve() == R.SCORED_LIST.resolve()
    assert SL.SCORED_EXP_FAULT == R.SCORED_EXP_FAULT and SL.FAULT_OP_KIND == R.FAULT_OP_KIND == I.FAULT_OP_KIND
    assert SL.HOLDS == R.HOLDS and (SL.DRAW_OFFSET, SL.DRAW_STEP) == (R.DRAW_OFFSET, R.DRAW_STEP)
    assert SL.SCORED_TRIALS_FILE == R.SCORED_TRIALS_FILE


def test_scored_start_refused_until_frozen(monkeypatch):
    monkeypatch.setattr(R, "FROZEN", False)
    with pytest.raises(SystemExit, match="not frozen"):
        R.main(["scored"])
    with pytest.raises(SystemExit, match="smoke' requires"):
        R.main(["smoke"])


def test_smoke_dir_may_not_be_the_scored_folder(tmp_path):
    tf = tmp_path / "t.json"
    tf.write_text("{}")
    with pytest.raises(SystemExit, match="scored folder"):
        R.main(["smoke", "--trials", str(tf), "--smoke-dir", str(R.OUT / "x")])


@pytest.mark.parametrize("name, tail", [("LEDGER.txt", "cut"), ("LEDGER.txt", "no line end"), ("LEDGER.txt", "zeros"), ("STARTS.txt", "cut"), ("STARTS.txt", "no line end")])
def test_a_power_cut_in_the_middle_of_a_line_is_resumed(tmp_path, name, tail):
    """P-300, rule 6: an interruption from outside is always resumed. Only a torn piece behind the last line end is set aside, kept
    and logged; a line that lacks only its line end is a line."""
    root, raw, doc = _setup(tmp_path, n=3)
    out = tmp_path / "run" / "results"
    kw = dict(executor=make_exec(), arts=_arts(root, doc), check_git=False, log=lambda s: None, mem_available=lambda: 64.0, find_workers=lambda o: [], in_process=True)
    with pytest.raises(R.Interrupted):
        R.execute(out, doc, "abc", ENV, "abc", stop_after=2, kill=lambda: None, **kw)
    f = out / name
    whole = f.read_bytes()
    lines = whole.splitlines(keepends=True)
    if name == "STARTS.txt":                                       # start 2 was writing its line when the power went
        lines.append((json.dumps({**json.loads(lines[0]), "k": 2, "prev_starts_sha256": R._sha(whole), "present": [["SMOKE", "tour_s1"], ["SMOKE", "tour_s2"]]}, sort_keys=True) + "\n").encode())
    piece = {"cut": lines[-1][:25], "no line end": lines[-1][:-1], "zeros": b"\x00" * 40}[tail]
    f.write_bytes(b"".join(lines[:-1]) + piece)
    before = {p: p.read_bytes() for p in out.rglob("*") if p.is_file()}
    with pytest.raises(R.Refusal):                                  # a refused resume changes nothing
        R.execute(out, doc, "abc", {**ENV, "mujoco": "other"}, "abc", **kw)
    assert before == {p: p.read_bytes() for p in out.rglob("*") if p.is_file()} and not (out.parent / "set_aside").exists()
    assert R.execute(out, doc, "abc", ENV, "abc", **kw) == 1
    if tail == "no line end":
        starts = R.read_lines(out / R.STARTS)
        assert [s["k"] for s in starts] == ([1, 2] if name == "LEDGER.txt" else [1, 2, 3]) and starts[-1]["set_aside"] == [{"file": name, "line_end_added": True}]
        assert f.read_bytes().startswith(b"".join(lines)) and not (out.parent / "set_aside").exists() and _integrity(out, raw, root)[:2] == (None, [])
        return
    starts, (kept,) = R.read_lines(out / R.STARTS), (out.parent / "set_aside").iterdir()
    assert [s["k"] for s in starts] == [1, 2] and kept.read_bytes() == piece
    assert starts[1]["set_aside"] == [{"file": name, "bytes": len(piece), "sha256": R._sha(piece), "kept": f"set_aside/{kept.name}"}] and "set_aside" not in starts[0]
    assert _integrity(out, raw, root)[:2] == (None, [])
    assert len(R.read_lines(out / R.LEDGER)) == 3


def _begun(tmp_path, n=3, after=2):
    root, raw, doc = _setup(tmp_path, n=n)
    out = tmp_path / "run" / "results"
    kw = dict(arts=_arts(root, doc), check_git=False, log=lambda s: None, mem_available=lambda: 64.0, find_workers=lambda o: [], in_process=True)
    if after:
        with pytest.raises(R.Interrupted):
            R.execute(out, doc, "abc", ENV, "abc", stop_after=after, kill=lambda: None, executor=make_exec(), **kw)
    return root, raw, doc, out, kw


@pytest.mark.parametrize("what", ["deleted", "changed"])
@pytest.mark.parametrize("line_end", [True, False])
def test_a_missing_line_end_hides_nothing(tmp_path, what, line_end):
    """The second reader's P1, P2: the last ledger line is whole, only its line end is gone. A finished tour is not flown again, a changed record is not accepted."""
    root, raw, doc, out, kw = _begun(tmp_path)
    led = out / R.LEDGER
    last = json.loads(led.read_text().splitlines()[-1])
    rec = R.record_path(out, (last["exp"], last["tid"]))
    if what == "deleted":
        for p in rec.parent.glob(f"*{last['tid']}*"):
            p.unlink()
    else:
        rec.write_text(json.dumps({**json.loads(rec.read_text()), "made_up": 1}))
    if not line_end:
        led.write_bytes(led.read_bytes()[:-1])
    before = {p: p.read_bytes() for p in out.rglob("*") if p.is_file()}
    with pytest.raises(R.Refusal):
        R.execute(out, doc, "abc", ENV, "abc", executor=make_exec(), **kw)
    assert before == {p: p.read_bytes() for p in out.rglob("*") if p.is_file()}


def test_a_missing_line_end_gives_no_seventh_start(tmp_path):
    """The second reader's P3."""
    root, raw, doc, out, kw = _begun(tmp_path, after=0)

    class Low(make_exec()):
        @classmethod
        def run_tour(cls, trial, scored_seeds):
            cls.started = True
            raise MemoryError("x")
    for _ in range(6):
        with pytest.raises(R.Interrupted):
            R.execute(out, doc, "abc", ENV, "abc", executor=Low, **kw)
    st = out / R.STARTS
    for b in (st.read_bytes(), st.read_bytes()[:-1]):
        st.write_bytes(b)
        with pytest.raises(R.Refusal, match="start"):
            R.execute(out, doc, "abc", ENV, "abc", executor=make_exec(), **kw)
        assert st.read_bytes() == b


def test_a_second_power_cut_loses_no_trace(tmp_path, monkeypatch):
    """The second reader's P4, P5: cut between the cutting and the new line of STARTS.txt; the next start names the piece, and both judges take it."""
    root, raw, doc, out, kw = _begun(tmp_path)
    led = out / R.LEDGER
    led.write_bytes(led.read_bytes()[:-9])
    real = R._append_line

    def dies(p, o):
        raise KeyboardInterrupt
    monkeypatch.setattr(R, "_append_line", dies)
    with pytest.raises(KeyboardInterrupt):
        R.execute(out, doc, "abc", ENV, "abc", executor=make_exec(), **kw)
    monkeypatch.setattr(R, "_append_line", real)
    assert R.execute(out, doc, "abc", ENV, "abc", executor=make_exec(), **kw) == 1
    (kept,) = (out.parent / "set_aside").iterdir()
    assert [x["kept"] for x in R.read_lines(out / R.STARTS)[1]["set_aside"]] == [f"set_aside/{kept.name}"]
    assert _integrity(out, raw, root)[:2] == (None, [])
    tools = str(Path(__file__).resolve().parents[1] / "tools")
    monkeypatch.syspath_prepend(tools)
    import verify_g4
    tf = tmp_path / "trials.json"
    tf.write_text(json.dumps(raw))
    assert verify_g4.check_run(root, out, tf, False)["invalid"] == [f"tour_s{i}: record moves None != registered sequence" for i in (1, 2, 3)]          # the made-up records name no moves


@pytest.mark.parametrize("name", ["LEDGER.txt", "STARTS.txt"])
def test_a_finished_line_that_does_not_parse_still_stops_the_resume(tmp_path, name):
    root, raw, doc = _setup(tmp_path, n=3)
    out = tmp_path / "run" / "results"
    kw = dict(executor=make_exec(), arts=_arts(root, doc), check_git=False, log=lambda s: None, mem_available=lambda: 64.0, find_workers=lambda o: [], in_process=True)
    with pytest.raises(R.Interrupted):
        R.execute(out, doc, "abc", ENV, "abc", stop_after=2, kill=lambda: None, **kw)
    f = out / name
    f.write_bytes(f.read_bytes()[:-9] + b"\n")
    with pytest.raises(R.Refusal, match="does not parse"):
        R.execute(out, doc, "abc", ENV, "abc", **kw)
    assert not (out.parent / "set_aside").exists()


def test_resume_refusals(tmp_path):
    root, raw, doc = _setup(tmp_path)
    out = tmp_path / "results"
    _ex(out, doc, root)
    fewer = json.loads(json.dumps(doc))
    fewer["trials"] = fewer["trials"][:3]
    with pytest.raises(SystemExit, match="trials differ"):
        _ex(out, fewer, root)
    other = json.loads(json.dumps(doc))
    other["config"]["min_free_mem_gb"] = 2.0
    with pytest.raises(SystemExit, match="config differ"):
        _ex(out, other, root)
    with pytest.raises(SystemExit, match="environment field mujoco"):
        R.execute(out, doc, "abc", {**ENV, "mujoco": "9"}, "abc", executor=make_exec(), arts=_arts(root, doc),
                  check_git=False, log=lambda s: None, in_process=True, mem_available=lambda: 64.0,
                  find_workers=lambda o: [])
    with pytest.raises(SystemExit, match="artifact SHA-256s differ"):
        R.execute(out, doc, "abc", ENV, "abc", executor=make_exec(), arts={"model.xml": "00"}, check_git=False,
                  log=lambda s: None, in_process=True, mem_available=lambda: 64.0, find_workers=lambda o: [])
    (out / "SMOKE" / "extra.npz").write_text("x")
    with pytest.raises(SystemExit, match="INVALID: SMOKE/extra.npz"):
        _ex(out, doc, root)
    (out / "SMOKE" / "extra.npz").unlink()
    ap = R.array_path(out, ("SMOKE", "tour_s3"), "signals")
    good = ap.read_bytes()
    ap.write_bytes(b"x")
    with pytest.raises(SystemExit, match="array signals missing or differs from the ledger"):
        _ex(out, doc, root)
    ap.write_bytes(good)
    rp = R.record_path(out, ("SMOKE", "tour_s4"))
    good = rp.read_bytes()
    rp.write_bytes(good + b" ")
    with pytest.raises(SystemExit, match="SHA-256 differs from the ledger"):
        _ex(out, doc, root)
    rp.write_bytes(good)
    R.record_path(out, ("SMOKE", "tour_s2")).unlink()
    with pytest.raises(SystemExit, match="has no record"):
        _ex(out, doc, root)


def test_resumes_are_limited_then_not_passed(tmp_path):
    root, raw, doc = _setup(tmp_path, n=2)
    out = tmp_path / "results"

    def never(trial, calls, cls):
        raise OSError("persistent load error")
    for _ in range(R.MAX_STARTS):
        with pytest.raises(R.Interrupted):
            _ex(out, doc, root, make_exec(never))
    with pytest.raises(SystemExit, match="5 resumes"):
        _ex(out, doc, root)
    assert len(R.read_lines(out / R.STARTS)) == 6
    status, probs, _, _ = _integrity(out, raw, root)
    assert status == "NOT PASSED" and "6 starts" in probs[-1]


@pytest.mark.skipif(not Path("/proc/self/environ").exists(), reason="needs Linux /proc")
def test_leftover_workers_are_stopped_before_a_resume(tmp_path):
    root, raw, doc = _setup(tmp_path, n=2)
    out = tmp_path / "results"
    with pytest.raises(R.Interrupted):
        _ex(out, doc, root, stop_after=1)
    env = {**os.environ, R.RUNNER_ENV: str(out.resolve())}
    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"], env=env)
    try:
        t_end = time.time() + 10
        while time.time() < t_end and not R.leftover_workers(out):
            time.sleep(0.05)
        assert [w["pid"] for w in R.leftover_workers(out)] == [p.pid]
        _ex(out, doc, root, find_workers=R.leftover_workers)
        p.wait(timeout=10)
        assert p.returncode is not None
        assert [w["pid"] for w in R.read_lines(out / R.STARTS)[1]["stopped_workers"]] == [p.pid]
    finally:
        if p.poll() is None:
            p.kill()


# ---- integrity checks --------------------------------------------------------------------------------------------------
def _rewrite_ledger(out, lines):
    (out / R.LEDGER).write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in lines))


@pytest.mark.parametrize("tamper", ["record_edit", "array_edit", "array_edit_rehashed", "duplicate_ledger",
                                    "ledger_sha", "extra_file", "orphan_tmp", "root_tmp", "extra_dir",
                                    "interrupted_unlogged", "starts_emptied", "metadata_rehashed", "plan_changed",
                                    "artifact_changed", "list_changed", "array_unlisted", "start_head"])
def test_tamper_is_detected(tmp_path, tamper):
    root, raw, doc = _setup(tmp_path)
    out = tmp_path / "results"
    _ex(out, doc, root)
    k = ("SMOKE", "tour_s2")
    reg = raw["trials"]
    if tamper == "record_edit":
        p = R.record_path(out, k)
        p.write_text(p.read_text().replace('"hold": "straddle"', '"hold": "c1"'))
    elif tamper == "array_edit":
        R.array_path(out, k, "trace").write_bytes(b"not an npz")
    elif tamper == "array_edit_rehashed":                                 # record and ledger made to agree
        data = b"forged"
        R.array_path(out, k, "trace").write_bytes(data)
        rp = R.record_path(out, k)
        rec = json.loads(rp.read_text())
        rec["array_files"]["trace"]["sha256"] = R._sha(data)
        rb = json.dumps(rec, indent=1).encode()
        rp.write_bytes(rb)
        lines = R.read_lines(out / R.LEDGER)
        for x in lines:
            if x["tid"] == k[1]:
                x["sha256"] = R._sha(rb)
        _rewrite_ledger(out, lines)
    elif tamper == "duplicate_ledger":
        R._append_line(out / R.LEDGER, R.read_lines(out / R.LEDGER)[0])
    elif tamper == "ledger_sha":
        lines = R.read_lines(out / R.LEDGER)
        lines[0]["sha256"] = "0" * 64
        _rewrite_ledger(out, lines)
    elif tamper == "extra_file":
        (out / "SMOKE" / "notes.txt").write_text("x")
    elif tamper == "orphan_tmp":
        (out / "SMOKE" / ".tour_s1.json.tmp").write_text("{}")
    elif tamper == "root_tmp":
        (out / ".x.json.tmp").write_text("{}")
    elif tamper == "extra_dir":
        (out / "G4-9").mkdir()
    elif tamper == "interrupted_unlogged":
        (out / R.INTERRUPTED).mkdir()
        (out / R.INTERRUPTED / "k9__SMOKE__.tour_s1.json.tmp").write_text("{}")
    elif tamper == "starts_emptied":
        (out / R.STARTS).write_text("")
    elif tamper == "metadata_rehashed":                                   # consistent hashes, wrong metadata
        rp = R.record_path(out, k)
        rec = json.loads(rp.read_text())
        rec["draw_seed"] += 1000
        rb = json.dumps(rec, indent=1).encode()
        rp.write_bytes(rb)
        lines = R.read_lines(out / R.LEDGER)
        for x in lines:
            if x["tid"] == k[1]:
                x["sha256"] = R._sha(rb)
        _rewrite_ledger(out, lines)
    elif tamper == "plan_changed":
        p = root / raw["trials"][0]["plan"]
        p.write_text(p.read_text() + " ")
    elif tamper == "artifact_changed":
        (root / "model.xml").write_text("<mujoco></mujoco>")
    elif tamper == "list_changed":
        reg = raw["trials"][:3]
    elif tamper == "array_unlisted":
        rp = R.record_path(out, k)
        rec = json.loads(rp.read_text())
        del rec["array_files"]["signals"]
        rb = json.dumps(rec, indent=1).encode()
        rp.write_bytes(rb)
        lines = R.read_lines(out / R.LEDGER)
        for x in lines:
            if x["tid"] == k[1]:
                x["sha256"] = R._sha(rb)
                del x["arrays"]["signals"]
        _rewrite_ledger(out, lines)
    elif tamper == "start_head":
        lines = R.read_lines(out / R.STARTS)
        lines[0]["head"] = "def"
        (out / R.STARTS).write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in lines))
    status, probs, _, _ = I.integrity(out, mode="smoke", registered=reg, plan_root=root, repo=root, check_code=False)
    assert status == "INVALID", (tamper, probs)


@pytest.mark.parametrize("how", ["record_only", "record_and_ledger_line", "record_and_arrays_and_line"])
def test_missing_record_is_detected(tmp_path, how):
    root, raw, doc = _setup(tmp_path)
    out = tmp_path / "results"
    _ex(out, doc, root)
    _ex(out, doc, root)                                     # a second start logs every record as present
    k = ("SMOKE", "tour_s3")
    R.record_path(out, k).unlink()
    if how != "record_only":
        _rewrite_ledger(out, [x for x in R.read_lines(out / R.LEDGER) if x["tid"] != k[1]])
    if how == "record_and_arrays_and_line":
        for n in R.ARRAY_NAMES:
            R.array_path(out, k, n).unlink()
    status, probs, _, _ = _integrity(out, raw, root)
    assert status == "INVALID" and any("tour_s3" in p for p in probs), probs


def test_op_label_and_fault_format_pinned_to_seq_tour_source():
    """integrity's copies of seq_tour's record encoding (source text, no import)."""
    src = (REPO / "experiments/D28_g4_planner/seq_tour.py").read_text(encoding="utf-8")
    assert '"ops": [o["op"] + (":" + o["move"] if o["op"] == "turn" else "") for o in ops]' in src
    assert '"fault": None if FAULT is None else {"id": FAULT, "op": FAULT_OP, "op_kind": FAULTS[FAULT]}' in src
    assert '"plan": str(plan_path)' in src
    assert [I.op_label(o) for o in OPS] == OPS_REC


@pytest.mark.parametrize("tamper", ["match", "fault_null", "fault_missing", "wrong_fault_op", "wrong_fault_id",
                                    "ops_differ", "ops_missing", "plan_other", "plan_hash", "clean_given_fault",
                                    "exception_record"])
def test_fault_and_plan_binding(tmp_path, tamper):
    """Pre-review B2: a record must carry the fault its manifest entry registers and the ops of the hashed plan."""
    root, raw, doc = _setup(tmp_path, n=2, faults=[(None, None), ("TF3", 4)])

    def tour(trial, calls, cls):
        cls.started = True
        rec = {"seed": trial["seed"], "hold": trial["hold"], **_tour(trial)}
        fault_trial = trial["fault"] is not None
        if tamper == "fault_null" and fault_trial:
            rec["fault"] = None
        elif tamper == "fault_missing" and fault_trial:
            del rec["fault"]
        elif tamper == "wrong_fault_op" and fault_trial:
            rec["fault"]["op"] = 1                                    # the other turn op
        elif tamper == "wrong_fault_id" and fault_trial:
            rec["fault"].update(id="TF4")
        elif tamper == "ops_differ" and fault_trial:
            rec["ops"] = rec["ops"][:-1] + ["turn:R"]
        elif tamper == "ops_missing" and fault_trial:
            del rec["ops"]
        elif tamper == "plan_other" and fault_trial:
            rec["plan"] = "/mnt/c/dev/Rubiknetic/plans/seq_500001.json"
        elif tamper == "clean_given_fault" and not fault_trial:
            rec["fault"] = {"id": "TF3", "op": 4, "op_kind": "turn"}
        elif tamper == "exception_record" and fault_trial:
            raise ValueError("a bug after the first step")             # runner exception record: no tour fields
        return rec, _arrays(trial["seed"])
    out = tmp_path / "results"
    _ex(out, doc, root, make_exec(tour))
    if tamper == "plan_hash":                                          # the plan changed after the manifest
        p = root / raw["trials"][1]["plan"]
        p.write_text(p.read_text() + " ")
    status, probs, _, recs = _integrity(out, raw, root, check_artifacts=False)
    if tamper in ("match", "exception_record"):
        assert status is None, probs
        if tamper == "exception_record":
            assert "harness_exception" in recs[("SMOKE", "tour_s2")]
        return
    assert status == "INVALID", (tamper, probs)
    b2 = [p for p in probs if "does not carry its registered trial (B2)" in p]
    assert len(b2) == 1, probs
    assert ("tour_s1" in b2[0]) is (tamper == "clean_given_fault")
    want = {"fault_null": "fault None != registered", "fault_missing": "fault not recorded",
            "wrong_fault_op": "'op': 1", "wrong_fault_id": "'id': 'TF4'", "ops_differ": "ops differ",
            "ops_missing": "ops differ", "plan_other": "is not the manifest's", "plan_hash": "differs from the "
            "manifest's SHA-256", "clean_given_fault": "!= registered None"}[tamper]
    assert want in b2[0], b2


def test_registered_config_and_skipped_draws_are_compared(tmp_path):
    """Pre-review B4: with the list document, the verdict compares config and skipped_draws with the manifest (each
    resume already does, run.resume_problems)."""
    root, raw, doc = _setup(tmp_path, n=2)
    out = tmp_path / "results"
    _ex(out, doc, root)
    assert _integrity(out, raw, root)[0] is None                      # a trial list: trials compared only
    kw = dict(mode="smoke", plan_root=root, repo=root, check_code=False)
    assert I.integrity(out, registered=raw, **kw)[0] is None
    tf = tmp_path / "trials.json"
    tf.write_text(json.dumps(raw))
    assert I.integrity(out, trials_file=tf, **kw)[0] is None
    for field, value in (("config", {**CFG, "workers": 2}), ("skipped_draws", [{"seed": 1, "r": 0, "reason": "x"}])):
        tf.write_text(json.dumps({**raw, field: value}))
        st, probs, _, _ = I.integrity(out, trials_file=tf, **kw)
        assert st == "INVALID" and f"manifest {field} differs from the registered smoke list" in probs, probs
    tf.write_text("{")
    assert I.integrity(out, trials_file=tf, **kw)[:2] == ("INVALID", ["the registered trial list does not parse"])


def test_scored_integrity_checks_frozen_paths_and_code(tmp_path):
    root, raw, doc = _setup(tmp_path, n=2, mode="scored", exps=["G4-1", "G4-1"])
    out = tmp_path / "results"
    _ex(out, doc, root)
    kw = dict(mode="scored", registered=raw["trials"], plan_root=root, repo=root)
    assert I.integrity(out, check_code=False, frozen_paths=R.FROZEN_PATHS, **kw)[0] is None
    assert I.integrity(out, check_code=False, frozen_paths=["other"], **kw)[0] == "INVALID"
    calls = []

    def fake_git(*args):
        calls.append(args)
        return "experiments/D28_g4_planner/seq_tour.py" if args[0] == "diff" else ""
    st, probs, _, _ = I.integrity(out, frozen_paths=R.FROZEN_PATHS, git=fake_git, **kw)
    assert st == "INVALID" and any("differ between the manifest commit and HEAD" in p for p in probs)
    assert calls[0][:3] == ("diff", "--name-only", "abc")
    assert I.integrity(out, mode="smoke", registered=raw["trials"], plan_root=root, repo=root,
                       check_code=False)[0] == "INVALID"                   # mode differs from the manifest


def test_integrity_is_read_only_and_reproducible(tmp_path, monkeypatch):
    root, raw, doc = _setup(tmp_path)
    out = tmp_path / "results"
    _ex(out, doc, root)
    before = {p: (p.stat().st_mtime_ns, R._sha(p.read_bytes())) for p in out.rglob("*") if p.is_file()}
    res = I.check_reproduced(out, mode="smoke", registered=raw["trials"], plan_root=root, repo=root,
                             check_code=False)
    assert res["status"] is None and res["reproduced"] and res["n_records"] == 4
    after = {p: (p.stat().st_mtime_ns, R._sha(p.read_bytes())) for p in out.rglob("*") if p.is_file()}
    assert before == after
    seq = iter([("INVALID", ["record x does not parse"], {}, {}), (None, [], {}, {})])
    monkeypatch.setattr(I, "integrity", lambda out, **kw: next(seq))
    assert I.check_reproduced(out)["status"] == "RERUN_REQUIRED"


def test_verdict_runs_are_exclusive_create(tmp_path):
    out = tmp_path / "results"
    out.mkdir()
    now = datetime(2026, 12, 9, 1, 2, 3, 456789, tzinfo=timezone.utc)
    md, js = I.keep_verdict_run(out, "text", {"status": None}, now)
    assert md.name == "VERDICT_20261209T010203.456789Z.md" and js.name == "VERDICT_20261209T010203.456789Z.json"
    assert md.parent == tmp_path / "verdict_runs"
    with pytest.raises(FileExistsError):
        I.keep_verdict_run(out, "other", {"status": "INVALID"}, now)
    assert md.read_text() == "text\n"
    I.keep_verdict_run(out, "later", {}, now.replace(microsecond=456790))
    assert len(list((tmp_path / "verdict_runs").iterdir())) == 4


# ---- P-187 runner items: #8 a failure reasons, #15 a scored concurrency, #18 a compute cap ----------------------------
def test_runner_failure_reasons_are_other(tmp_path):
    """P-187 #8 a: the runner records harness exceptions and void starts as OTHER (the config map must say so; the
    verdict assigns every other record's reason)."""
    assert R.config_problems(CFG) == []
    for k in R.RUNNER_FAILURES:
        cfg = json.loads(json.dumps(CFG))
        cfg["failure_reason_map"][k] = "SIM_NUMERICAL_ERROR"
        assert R.config_problems(cfg) == [f"config: failure_reason_map[{k}] = 'SIM_NUMERICAL_ERROR': the runner maps "
                                          "harness exceptions and void starts to 'OTHER' (P-187 #8 a)"]
        root = tmp_path / k
        _refused(_doc(root, n=2, cfg=cfg), root, "P-187 #8 a")
    j = {"failure_reason_map": CFG["failure_reason_map"]}
    assert R.exception_record(j, ValueError("x"))["failure_reason"] == "OTHER"
    assert R.void_fail({}, CFG) == {"void_start": True, "failure_reason": "OTHER"}


def test_scored_concurrency_is_one(tmp_path):
    """P-187 #15 a (P-183 D11): a scored list asking for more than one worker is refused, and so is a scored start
    asked to use more; smoke runs may still use more."""
    cfg2 = {**CFG, "workers": 2}
    root = tmp_path / "scored"
    _refused(_doc(root, n=2, mode="scored", cfg=cfg2), root, "scored concurrency 1, P-187 #15 a")
    R.load_trials(_doc(tmp_path / "smoke", n=2, cfg=cfg2), plan_root=tmp_path / "smoke")      # smoke: allowed
    root, raw, doc = _setup(tmp_path / "s1", n=2, mode="scored", exps=["G4-1", "G4-1"], cfg={**CFG, "workers": 1})
    out = tmp_path / "s1" / "results"
    with pytest.raises(R.Refusal, match="2 workers: a scored run uses 1") as e:
        _ex(out, doc, root, n_workers=2)
    assert e.value.code == 2 and not out.exists()                    # refused before anything is written
    assert _ex(out, doc, root) == 2


def test_integrity_scored_config_reasons_and_workers(tmp_path):
    root, raw, doc = _setup(tmp_path, n=2, mode="scored", exps=["G4-1", "G4-1"])
    out = tmp_path / "results"
    _ex(out, doc, root)
    kw = dict(mode="scored", registered=raw["trials"], plan_root=root, repo=root, check_code=False,
              frozen_paths=R.FROZEN_PATHS)
    assert I.integrity(out, **kw)[0] is None
    man = json.loads((out / R.MANIFEST).read_text())
    good = json.dumps(man)
    for change, text in ((("workers", 2), "manifest config workers 2 != 1"),
                         (("failure_reason_map", {"harness_exception": "OTHER", "void_start": "CPU_TIMEOUT"}),
                          "is not all 'OTHER' (P-187 #8 a)")):
        m = json.loads(good)
        m["config"][change[0]] = change[1]
        (out / R.MANIFEST).write_text(json.dumps(m))
        st, probs, _, _ = I.integrity(out, **kw)
        assert st == "INVALID" and any(text in p for p in probs), probs
        st, probs, _, _ = I.integrity(out, **{**kw, "mode": "smoke"})
        assert not any(text in p for p in probs)                     # smoke runs: not checked


def test_compute_line():
    assert R.COMPUTE_CAP_H == 120.0                                   # P-187 #18 a, amended before the freeze (cap row)
    line = R.compute_line(3600.0 * 10, 4, 120.0, None)
    assert line.startswith("COMPUTE compute used 10.0 h of the 120 h cap") and "D10 pilot not set" in line
    line = R.compute_line(3600.0 * 100, 30, 120.0, 21.0)
    assert line.startswith("REPORT-AND-CONTINUE compute used 121.0 h of the 120 h cap: D10 pilot 21.0 h + 100.0 h in 30")
    assert "not a target" in line and "never a per-tour result" in line and "continues to 30 tours" in line
    assert "STOP" not in line and "stop the run" not in line and "unless" not in line and "P-300" in line       # rule 6: no exception
    assert R.compute_line(3600.0 * 99, 30, 120.0, 21.0).startswith("COMPUTE ")      # 120.0 h: not above the cap


def test_scored_start_logs_compute_against_the_cap(tmp_path, monkeypatch):
    root, raw, doc = _setup(tmp_path, n=3, mode="scored", exps=["G4-1"] * 3)
    out = tmp_path / "results"
    logs = []

    def run(**kw):
        return R.execute(out, doc, "abc", ENV, "abc", executor=make_exec(), arts=_arts(root, doc), check_git=False,
                         log=logs.append, mem_available=lambda: 64.0, find_workers=lambda o: [], in_process=True, **kw)
    with pytest.raises(R.Interrupted):
        run(stop_after=1, kill=lambda: None)
    comp = [x for x in logs if x.startswith(("COMPUTE", "REPORT-AND-CONTINUE"))]
    assert len(comp) == 2 and "in 0 records" in comp[0] and "in 1 records" in comp[1]
    assert all(x.startswith("COMPUTE ") for x in comp)
    rec_s = json.loads(R.record_path(out, ("G4-1", "tour_s1")).read_text())["wall_s"]
    assert R.records_wall_s(out, json.loads((out / R.MANIFEST).read_text())) == (rec_s, 1)
    logs.clear()
    monkeypatch.setattr(R, "D10_COMPUTE_H", 119.0)
    assert run(compute_cap_h=119.0 + 1e-9) == 2                      # resume: the earlier record is counted
    comp = [x for x in logs if x.startswith(("COMPUTE", "REPORT-AND-CONTINUE"))]
    assert len(comp) == 3 and "D10 pilot 119.0 h" in comp[0] and "in 1 records" in comp[0]
    assert comp[-1].startswith("REPORT-AND-CONTINUE") and "in 3 records" in comp[-1]


def test_smoke_run_logs_no_compute_line(tmp_path):
    root, raw, doc = _setup(tmp_path, n=2)
    logs = []
    R.execute(tmp_path / "results", doc, "abc", ENV, "abc", executor=make_exec(), arts=_arts(root, doc),
              check_git=False, log=logs.append, mem_available=lambda: 64.0, find_workers=lambda o: [], in_process=True)
    assert not any(x.startswith(("COMPUTE", "REPORT-AND-CONTINUE")) for x in logs)


# ---- P-188 D-4 a: dirty frozen paths refuse every start; STARTS logs the porcelain --------------------------------------
DIRTY = [" M experiments/D28_g4_planner/seq_tour.py", "?? src/rubiknetic/cube_physics/new.py"]


def _starts(out):
    return R.read_lines(out / R.STARTS)


@pytest.mark.parametrize("mode", ["smoke", "scored"])
def test_dirty_frozen_path_refuses_first_start(tmp_path, mode):
    kw = dict(mode="scored", exps=["G4-1", "G4-1"]) if mode == "scored" else {}
    root, raw, doc = _setup(tmp_path, n=2, **kw)
    out = tmp_path / "results"
    with pytest.raises(SystemExit, match="uncommitted changes in frozen paths .P-188 D-4 a.") as e:
        _ex(out, doc, root, tree_status=lambda: list(DIRTY))
    assert e.value.code == 2 and DIRTY[0] in str(e.value) and DIRTY[1] in str(e.value)
    assert not out.exists()                                           # nothing written: no manifest, no start used


def test_dirty_frozen_path_refuses_smoke_resume_and_clean_tree_is_logged(tmp_path):
    root, raw, doc = _setup(tmp_path)
    out = tmp_path / "results"
    with pytest.raises(R.Interrupted):
        _ex(out, doc, root, stop_after=1, tree_status=lambda: [])
    assert [s["frozen_porcelain"] for s in _starts(out)] == [[]]      # clean tree accepted and logged
    before = {p: p.read_bytes() for p in out.rglob("*") if p.is_file()}
    with pytest.raises(SystemExit, match="refusing start: uncommitted changes in frozen paths") as e:
        _ex(out, doc, root, tree_status=lambda: DIRTY[:1])
    assert e.value.code == 2
    assert {p: p.read_bytes() for p in out.rglob("*") if p.is_file()} == before   # no start used, nothing moved
    assert _ex(out, doc, root, tree_status=lambda: []) == 3
    assert [s["frozen_porcelain"] for s in _starts(out)] == [[], []]
    assert _integrity(out, raw, root)[0] is None


def test_unreadable_git_status_refuses_the_start(tmp_path):
    root, raw, doc = _setup(tmp_path, n=1)

    def broken():
        raise OSError("git not found")
    with pytest.raises(SystemExit, match="git status of the frozen paths cannot be read: OSError") as e:
        _ex(out := tmp_path / "results", doc, root, tree_status=broken)
    assert e.value.code == 2 and not out.exists()


def test_default_status_reader_follows_check_git(tmp_path, monkeypatch):
    root, raw, doc = _setup(tmp_path, n=1)
    calls = []
    monkeypatch.setattr(R, "frozen_status", lambda: calls.append(1) or [])
    _ex(tmp_path / "a", doc, root)                                    # check_git=False, no reader: git not read
    assert calls == [] and _starts(tmp_path / "a")[0]["frozen_porcelain"] is None
    R.execute(tmp_path / "b", doc, "abc", ENV, "abc", executor=make_exec(), arts=_arts(root, doc), log=lambda s: None,
              in_process=True, mem_available=lambda: 64.0, find_workers=lambda o: [])   # check_git=True (default)
    assert calls == [1] and _starts(tmp_path / "b")[0]["frozen_porcelain"] == []


def test_resume_of_a_run_whose_starts_lack_the_key(tmp_path):
    """Backward compatibility: STARTS lines of an earlier runner (no frozen_porcelain key) do not block a resume, and
    integrity only reports them."""
    root, raw, doc = _setup(tmp_path)
    out = tmp_path / "results"
    with pytest.raises(R.Interrupted):
        _ex(out, doc, root, stop_after=1, tree_status=lambda: [])
    old = [{k: v for k, v in s.items() if k != "frozen_porcelain"} for s in _starts(out)]
    (out / R.STARTS).write_text("".join(json.dumps(s, sort_keys=True) + "\n" for s in old))
    assert _ex(out, doc, root, tree_status=lambda: []) == 3
    assert ["frozen_porcelain" in s for s in _starts(out)] == [False, True]
    assert _integrity(out, raw, root)[0] is None
    res = I.check_reproduced(out, mode="smoke", registered=raw["trials"], plan_root=root, repo=root, check_code=False)
    assert res["status"] is None
    assert res["starts_tree_notes"] == ["start 1: frozen-path git status not logged (runner before P-188 D-4 a)"]


def test_dirty_starts_line_is_reported_not_an_integrity_finding(tmp_path):
    """D-4 a (refusal) was chosen over b (integrity finding): a STARTS line listing dirty frozen paths is reported by
    starts_tree_notes and never changes the integrity status."""
    root, raw, doc = _setup(tmp_path, n=2)
    out = tmp_path / "results"
    _ex(out, doc, root, tree_status=lambda: [])
    lines = _starts(out)
    lines[0]["frozen_porcelain"] = DIRTY[:1]
    (out / R.STARTS).write_text("".join(json.dumps(s, sort_keys=True) + "\n" for s in lines))
    assert _integrity(out, raw, root)[0] is None
    res = I.check_reproduced(out, mode="smoke", registered=raw["trials"], plan_root=root, repo=root, check_code=False)
    assert res["status"] is None and len(res["starts_tree_notes"]) == 1
    assert "frozen paths dirty at the start" in res["starts_tree_notes"][0] and DIRTY[0] in res["starts_tree_notes"][0]
    assert I.starts_tree_notes([{"k": 1, "frozen_porcelain": []}, {"k": 2, "frozen_porcelain": None}]) == [
        "start 2: frozen-path git status not read (check_git off)"]


def test_smoke_main_refuses_dirty_frozen_paths_before_loading_anything(tmp_path, monkeypatch):
    root, raw, doc = _setup(tmp_path, n=1, cfg={**CFG, "min_free_disk_gb": 0.001})
    tf = tmp_path / "smoke_trials.json"
    tf.write_text(json.dumps(raw))
    sd = tmp_path / "smoke"
    monkeypatch.setattr(R.load_trials, "__defaults__", (root, True))
    monkeypatch.setattr(R, "location_problems", lambda paths: [])
    monkeypatch.setattr(R, "_git", lambda *a: "\n".join(DIRTY) if a[0] == "status" else "abc")

    def no_env():
        raise AssertionError("environment() called before the frozen-path check")
    monkeypatch.setattr(R, "environment", no_env)
    for resume in (False, True):
        if resume:                                                    # a folder with a manifest: a resume
            (sd / "results").mkdir(parents=True)
            (sd / "results" / R.MANIFEST).write_text("{}")
        with pytest.raises(SystemExit, match=r"refusing smoke start or resume: uncommitted changes in frozen paths") \
                as e:
            R.main(["smoke", "--trials", str(tf), "--smoke-dir", str(sd)])
        assert e.value.code == 2 and DIRTY[0] in str(e.value)


def _git_env_free(monkeypatch):
    for v in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY"):
        monkeypatch.delenv(v, raising=False)


def test_frozen_status_reads_real_git_without_rewriting_the_index(tmp_path, monkeypatch):
    """Real git in a scratch repository: porcelain lines keep their status columns, untracked files under a frozen path
    count, other paths do not, and the read never rewrites the index (--no-optional-locks), unlike a plain
    `git status` (control)."""
    _git_env_free(monkeypatch)
    repo = tmp_path / "repo"
    (repo / "fz").mkdir(parents=True)
    (repo / "fz" / "a.py").write_text("a = 1\n")
    (repo / "other.txt").write_text("x\n")

    def git(*a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(repo), *a],
                              capture_output=True, text=True, check=True).stdout
    git("init", "-q")
    git("add", "-A")
    git("commit", "-q", "-m", "init")
    monkeypatch.setattr(R, "REPO", repo)
    monkeypatch.setattr(R, "FROZEN_PATHS", ["fz"])
    assert R.frozen_status() == []
    (repo / "other.txt").write_text("changed\n")                       # not a frozen path
    assert R.frozen_status() == []
    idx = repo / ".git" / "index"
    t = time.time() + 1000
    os.utime(repo / "fz" / "a.py", (t, t))                            # stat changes, content does not
    before = (idx.stat().st_mtime_ns, idx.read_bytes())
    assert R.frozen_status() == []
    assert R.require_clean_frozen("x") == [] and R.require_clean_commit() == git("rev-parse", "HEAD").strip()
    assert (idx.stat().st_mtime_ns, idx.read_bytes()) == before       # read-only
    git("status", "--porcelain")                                      # control: plain git status refreshes the index
    assert idx.read_bytes() != before[1]
    (repo / "fz" / "a.py").write_text("a = 2\n")
    (repo / "fz" / "b.py").write_text("b = 1\n")
    assert R.frozen_status() == [" M fz/a.py", "?? fz/b.py"]
    with pytest.raises(SystemExit, match=r"refusing smoke: uncommitted changes in frozen paths \(P-188 D-4 a\):\n M fz/a"):
        R.require_clean_frozen("smoke")
    root, raw, doc = _setup(tmp_path / "t", n=1)
    with pytest.raises(SystemExit, match="refusing start: uncommitted changes"):
        R.execute(tmp_path / "res", doc, "abc", ENV, "abc", executor=make_exec(), arts=_arts(root, doc),
                  log=lambda s: None, in_process=True, mem_available=lambda: 64.0, find_workers=lambda o: [])


def test_integrity_git_is_read_only():
    src = (E9 / "integrity.py").read_text(encoding="utf-8")
    assert '"git", "--no-optional-locks"' in src and '"git", "--no-optional-locks"' in (E9 / "run.py").read_text(
        encoding="utf-8")


# ---- review 1 NB2 item 4: `mem_wait` required in scored records (§7.1; P-187 N-R3-6 a) -------------------------------
def _rewrite_record(out, key, edit):
    """Edits a record and rehashes its ledger line, so only the edited field can be found."""
    rp = R.record_path(out, key)
    rec = json.loads(rp.read_text())
    edit(rec)
    rb = json.dumps(rec, indent=1).encode()
    rp.write_bytes(rb)
    lines = R.read_lines(out / R.LEDGER)
    for x in lines:
        if (x["exp"], x["tid"]) == key:
            x["sha256"] = R._sha(rb)
    _rewrite_ledger(out, lines)


@pytest.mark.parametrize("mode", ["scored", "smoke"])
def test_mem_wait_is_required_in_scored_records_only(tmp_path, mode):
    root, raw, doc = _setup(tmp_path, n=2, mode=mode, exps=["G4-1", "G4-1"] if mode == "scored" else None)
    out = tmp_path / "results"
    _ex(out, doc, root)
    key = (doc["trials"][1]["exp"], doc["trials"][1]["tid"])
    kw = dict(mode=mode, registered=raw["trials"], plan_root=root, repo=root, check_code=False,
              frozen_paths=R.FROZEN_PATHS)
    assert I.integrity(out, **kw)[0] is None
    assert "mem_wait" in json.loads(R.record_path(out, key).read_text())          # run_job always writes it
    _rewrite_record(out, key, lambda r: r.pop("mem_wait"))
    st, probs, _, _ = I.integrity(out, **kw)
    if mode == "scored":
        assert st == "INVALID" and any("mem_wait (missing)" in p for p in probs), probs
    else:                                    # the D10 smoke records (runner at e3fa63b) have no mem_wait: accepted
        assert st is None, probs
    _rewrite_record(out, key, lambda r: r.update(mem_wait=5))
    st, probs, _, _ = I.integrity(out, **kw)
    assert (st == "INVALID" and any("mem_wait (not null or an object)" in p for p in probs)) if mode == "scored" \
        else st is None
    _rewrite_record(out, key, lambda r: r.update(mem_wait={"threshold_gb": 1.0, "waited_s": 60.0, "polls": []}))
    assert I.integrity(out, **kw)[0] is None


# ---- review 1 NB2 item 5: thread pins and the python -O refusal (§7.3; R3-64, R3-74) ----------------------------------
class SpawnThreadExec(SpawnExec):
    """Module level (spawned workers import it): the record carries the worker's thread variables."""

    @classmethod
    def run_tour(cls, trial, scored_seeds):
        rec, arr = SpawnExec.run_tour.__func__(cls, trial, scored_seeds)
        return {**rec, "worker_threads": {v: os.environ.get(v) for v in R.THREAD_VARS}}, arr


def test_thread_pin_helpers(monkeypatch):
    assert R.THREAD_VARS == ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS") and R.THREAD_PIN == "1"
    assert "threads" in R.ENV_COMPARED
    monkeypatch.setenv("OMP_NUM_THREADS", "4")
    monkeypatch.delenv("MKL_NUM_THREADS", raising=False)
    assert R.thread_env()["OMP_NUM_THREADS"] == "4" and R.thread_env()["MKL_NUM_THREADS"] is None
    assert R.pin_threads() == {v: "1" for v in R.THREAD_VARS} == R.thread_env()
    assert all(os.environ[v] == "1" for v in R.THREAD_VARS)
    env = {"OMP_NUM_THREADS": "8"}
    assert R.pin_threads(env) == {v: "1" for v in R.THREAD_VARS} and env == {v: "1" for v in R.THREAD_VARS}


def test_spawned_workers_get_pinned_threads_and_starts_logs_them(tmp_path, monkeypatch):
    monkeypatch.setenv("OMP_NUM_THREADS", "4")
    monkeypatch.delenv("OPENBLAS_NUM_THREADS", raising=False)
    root, raw, doc = _setup(tmp_path, n=1)
    out = tmp_path / "results"
    assert _ex(out, doc, root, SpawnThreadExec, in_process=False) == 1
    rec = json.loads(R.record_path(out, ("SMOKE", "tour_s1")).read_text())
    assert rec["worker_threads"] == {v: "1" for v in R.THREAD_VARS}       # pinned before the worker was spawned
    assert R.thread_env()["OMP_NUM_THREADS"] == "4" and R.thread_env()["OPENBLAS_NUM_THREADS"] is None   # restored
    assert R.read_lines(out / R.STARTS)[0]["threads"]["OMP_NUM_THREADS"] == "4"   # as set at the start (unit test:
    #                                                                     main() is not called, so nothing pinned it)


def test_resume_with_other_thread_pins_is_refused(tmp_path):
    root, raw, doc = _setup(tmp_path, n=2)
    out = tmp_path / "results"
    pinned = {**ENV, "threads": {v: "1" for v in R.THREAD_VARS}}
    kw = dict(executor=make_exec(), arts=_arts(root, doc), check_git=False, log=lambda s: None, in_process=True,
              mem_available=lambda: 64.0, find_workers=lambda o: [])
    with pytest.raises(R.Interrupted):
        R.execute(out, doc, "abc", pinned, "abc", stop_after=1, **kw)
    assert json.loads((out / R.MANIFEST).read_text())["environment"]["threads"] == pinned["threads"]
    assert "threads" in json.loads((out / R.MANIFEST).read_text())["environment_compared"]
    other = {**ENV, "threads": {**pinned["threads"], "OMP_NUM_THREADS": "4"}}
    with pytest.raises(SystemExit, match="environment field threads differs from the manifest"):
        R.execute(out, doc, "abc", other, "abc", **kw)
    assert R.execute(out, doc, "abc", pinned, "abc", **kw) == 1


def test_main_pins_threads_before_anything_else(monkeypatch):
    monkeypatch.setenv("OMP_NUM_THREADS", "4")
    monkeypatch.delenv("MKL_NUM_THREADS", raising=False)
    with pytest.raises(SystemExit, match="smoke' requires"):
        R.main(["smoke"])                                              # refused right after the pin
    assert R.thread_env() == {v: "1" for v in R.THREAD_VARS}
    src = (E9 / "run.py").read_text(encoding="utf-8")
    body = src.split("def _main(a) -> None:", 1)[1]
    assert body.index("optimize_problems()") < body.index("pin_threads()") < body.index("load_trials(")
    assert body.index("pin_threads()") < body.index("environment()") < body.index("artifacts(")


def test_optimize_problems():
    from types import SimpleNamespace
    assert R.optimize_problems(SimpleNamespace(optimize=0)) == []
    for level in (1, 2):
        p = R.optimize_problems(SimpleNamespace(optimize=level))
        assert len(p) == 1 and f"sys.flags.optimize = {level}" in p[0] and "seed guard" in p[0]
    assert R.optimize_problems() == R.optimize_problems(sys.flags)


@pytest.mark.parametrize("mode", ["scored", "smoke"])
def test_main_refuses_optimised_python_in_both_modes(tmp_path, monkeypatch, mode):
    from types import SimpleNamespace
    monkeypatch.setattr(R.sys, "flags", SimpleNamespace(optimize=1))
    monkeypatch.setattr(R, "FROZEN", True)
    argv = ["scored"] if mode == "scored" else ["smoke", "--trials", str(tmp_path / "none.json"),
                                                "--smoke-dir", str(tmp_path / "sd")]
    with pytest.raises(SystemExit, match="optimised") as e:
        R.main(argv)
    assert e.value.code == 2 and not (tmp_path / "sd").exists()


@pytest.mark.parametrize("how", ["-O", "PYTHONOPTIMIZE"])
def test_run_py_under_python_O_exits_2(tmp_path, how):
    """The real interpreter flag (not a monkeypatched sys.flags): refused before any argument or file is read."""
    env = {k: v for k, v in os.environ.items() if k != "PYTHONOPTIMIZE"}
    cmd = [sys.executable, "-B"] + (["-O"] if how == "-O" else []) + [str(E9 / "run.py"), "smoke", "--trials",
                                                                      str(tmp_path / "none.json"), "--smoke-dir",
                                                                      str(tmp_path / "sd")]
    if how == "PYTHONOPTIMIZE":
        env["PYTHONOPTIMIZE"] = "1"
    p = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=str(REPO), timeout=120)
    assert p.returncode == 2 and "REFUSED" in p.stderr and "optimised" in p.stderr, (p.returncode, p.stderr)
    assert not (tmp_path / "sd").exists()


# ---- review 1 NB2 item 6: STARTS hash chain (§7.3; R3-69) --------------------------------------------------------------
def _three_starts(tmp_path, mode="smoke"):
    exps = ["G4-1"] * 4 if mode == "scored" else None
    root, raw, doc = _setup(tmp_path, n=4, mode=mode, exps=exps)
    out = tmp_path / "results"
    for _ in range(2):
        with pytest.raises(R.Interrupted):
            _ex(out, doc, root, stop_after=1)
    assert _ex(out, doc, root) == 2
    kw = dict(mode=mode, registered=raw["trials"], plan_root=root, repo=root, check_code=False,
              frozen_paths=R.FROZEN_PATHS)
    return root, raw, doc, out, kw


def _starts_raw(out):
    return (out / R.STARTS).read_bytes().splitlines(keepends=True)


@pytest.mark.parametrize("mode", ["scored", "smoke"])
def test_starts_lines_carry_the_hash_chain(tmp_path, mode):
    root, raw, doc, out, kw = _three_starts(tmp_path, mode)
    lines = _starts_raw(out)
    man = R._sha((out / R.MANIFEST).read_bytes())
    assert len(lines) == 3
    for i, ln in enumerate(lines):
        obj = json.loads(ln)
        assert obj["k"] == i + 1 and obj["manifest_sha256"] == man
        assert obj["prev_starts_sha256"] == R._sha(b"".join(lines[:i]))
    assert R._sha(b"") == json.loads(lines[0])["prev_starts_sha256"]
    assert I.integrity(out, **kw)[0] is None
    assert R.starts_chain_problems((out / R.STARTS).read_bytes(), (out / R.MANIFEST).read_bytes(), mode) == ([], [])
    res = I.check_reproduced(out, **kw)
    assert res["status"] is None and res["starts_chain_notes"] == []


@pytest.mark.parametrize("tamper", ["edit_line1", "edit_line2", "drop_line2", "swap_lines", "insert_line",
                                    "manifest_bytes", "chain_field_edited"])
def test_tampered_starts_breaks_the_chain(tmp_path, tamper):
    root, raw, doc, out, kw = _three_starts(tmp_path)
    lines = _starts_raw(out)
    sp = out / R.STARTS
    if tamper in ("edit_line1", "edit_line2"):
        i = 0 if tamper == "edit_line1" else 1
        obj = json.loads(lines[i])
        obj["free_mem_gb"] = 99.0                                  # an innocent-looking field, re-serialised alike
        lines[i] = (json.dumps(obj, sort_keys=True) + "\n").encode()
        sp.write_bytes(b"".join(lines))
        want = f"STARTS line {i + 2} (start {i + 2}): prev_starts_sha256"
    elif tamper == "drop_line2":
        sp.write_bytes(lines[0] + lines[2])
        want = "STARTS line 2 (start 3): prev_starts_sha256"
    elif tamper == "swap_lines":
        sp.write_bytes(lines[1] + lines[0] + lines[2])
        want = "STARTS line 1 (start 2): prev_starts_sha256"
    elif tamper == "insert_line":
        sp.write_bytes(lines[0] + lines[0] + lines[1] + lines[2])
        want = "STARTS line 2 (start 1): prev_starts_sha256"
    elif tamper == "manifest_bytes":                               # same JSON, other bytes: only the chain sees it
        (out / R.MANIFEST).write_bytes((out / R.MANIFEST).read_bytes() + b"\n")
        want = "STARTS line 1 (start 1): manifest_sha256"
    else:
        obj = json.loads(lines[2])
        obj["prev_starts_sha256"] = R._sha(b"".join(lines[:1]))
        lines[2] = (json.dumps(obj, sort_keys=True) + "\n").encode()
        sp.write_bytes(b"".join(lines))
        want = "STARTS line 3 (start 3): prev_starts_sha256"
    st, probs, _, _ = I.integrity(out, **kw)
    assert st == "INVALID" and any(p.startswith(want) for p in probs), probs
    assert R.starts_chain_problems(sp.read_bytes(), (out / R.MANIFEST).read_bytes(), "smoke")[0] == \
        I.starts_chain(out, "smoke")[0]
    with pytest.raises(SystemExit, match="refusing resume") as e:   # the resume refuses it too
        _ex(out, doc, root)
    assert want in str(e.value)


def _strip_chain(out, which=None):
    lines = _starts_raw(out)
    new = []
    for i, ln in enumerate(lines):
        obj = json.loads(ln)
        if which is None or i in which:
            for k in R.CHAIN_KEYS:
                obj.pop(k, None)
        new.append((json.dumps(obj, sort_keys=True) + "\n").encode())
    (out / R.STARTS).write_bytes(b"".join(new))


def test_older_starts_without_the_chain_are_accepted_in_smoke_mode_with_a_note(tmp_path):
    """The D10 pilot's STARTS (runner at e3fa63b) has no chain: smoke mode accepts it with a note, and a resume by the
    new runner chains every later line over the old content."""
    root, raw, doc = _setup(tmp_path, n=3)
    out = tmp_path / "results"
    with pytest.raises(R.Interrupted):
        _ex(out, doc, root, stop_after=1)
    _strip_chain(out)
    kw = dict(mode="smoke", registered=raw["trials"], plan_root=root, repo=root, check_code=False)
    st, probs, _, _ = I.integrity(out, **kw)
    assert st == "INCOMPLETE" and probs[0].startswith("2 trials without a record"), probs    # no chain problem
    res = I.check_reproduced(out, **kw)
    assert res["status"] == "INCOMPLETE" and res["starts_chain_notes"] == [
        "start 1: STARTS line without the hash chain (runner before §7.3 R3-69); accepted in smoke mode"]
    assert _ex(out, doc, root) == 2                                 # the resume accepts it
    lines = _starts_raw(out)
    assert json.loads(lines[1])["prev_starts_sha256"] == R._sha(lines[0])
    assert I.integrity(out, **kw)[0] is None and len(I.starts_chain_notes(out, "smoke")) == 1
    _strip_chain(out, which={1})                                    # both lines unchained: an older runner's file
    assert I.integrity(out, **kw)[0] is None and len(I.starts_chain_notes(out, "smoke")) == 2
    lines = _starts_raw(out)                                        # now chain line 1 only: an unchained line
    #                                                                 after a chained one (a runner never drops it)
    obj = json.loads(lines[0])
    obj.update({"manifest_sha256": R._sha((out / R.MANIFEST).read_bytes()), "prev_starts_sha256": R._sha(b"")})
    (out / R.STARTS).write_bytes((json.dumps(obj, sort_keys=True) + "\n").encode() + lines[1])
    st, probs, _, _ = I.integrity(out, **kw)
    assert st == "INVALID" and any("STARTS line 2 (start 2): hash chain keys missing" in p for p in probs), probs


def test_starts_without_the_chain_are_invalid_in_scored_mode(tmp_path):
    root, raw, doc = _setup(tmp_path, n=2, mode="scored", exps=["G4-1", "G4-1"])
    out = tmp_path / "results"
    _ex(out, doc, root)
    kw = dict(mode="scored", registered=raw["trials"], plan_root=root, repo=root, check_code=False,
              frozen_paths=R.FROZEN_PATHS)
    assert I.integrity(out, **kw)[0] is None
    _strip_chain(out)
    st, probs, _, _ = I.integrity(out, **kw)
    assert st == "INVALID" and any("STARTS line 1 (start 1): hash chain keys missing" in p for p in probs), probs


def test_chain_copies_agree():
    man = b'{"gate": "G4"}'
    l1 = (json.dumps({"k": 1, "manifest_sha256": R._sha(man), "prev_starts_sha256": R._sha(b"")}) + "\n").encode()
    l2 = (json.dumps({"k": 2, "manifest_sha256": R._sha(man), "prev_starts_sha256": R._sha(l1)}) + "\n").encode()
    old = (json.dumps({"k": 1}) + "\n").encode()
    half = (json.dumps({"k": 2, "manifest_sha256": R._sha(man)}) + "\n").encode()
    cases = [b"", l1, l1 + l2, l2 + l1, l1 + b"\n" + l2, old, old + l2, l1 + old, half, b"not json\n", b"[1]\n" + l1,
             l1 + l2[:-5]]
    for data in cases:
        for m in (man, None, b"other"):
            for mode in ("scored", "smoke"):
                assert R.starts_chain_problems(data, m, mode) == I.starts_chain_problems(data, m, mode), (data, mode)
    assert R.starts_chain_problems(l1 + l2, man, "scored") == ([], [])
    assert R.starts_chain_problems(old + l2, man, "smoke")[0][0].startswith("STARTS line 2 (start 2): prev_starts")
    assert R.starts_chain_problems(old, man, "smoke") == ([], [
        "start 1: STARTS line without the hash chain (runner before §7.3 R3-69); accepted in smoke mode"])
    assert "hash chain keys missing" in R.starts_chain_problems(half, man, "smoke")[0][0]
