"""Freeze test procedure, grouping and checks (P-187 #16 a, P-188 D-5 a and T-split; draft rev3 R3-36 / addendum R3-51).

"All tests, 0 skipped" at the G4 freeze commit is run as SIX pytest processes (module-cache order effects between
frozen G1/G2 files, FREEZE_READINESS_PROPOSAL.md addendum 2026-12-10; the G3 RL tests need the `rl` group):
  G1    tests/test_scored_m7.py (the frozen G1 runner's tests; test_counts included, unlike CI)
  G2    tests/test_scored_g2.py (listed in the G2 runner's FROZEN_PATHS, experiments/E8_scored_g2/run.py)
  G3    every tests/test_g3_*.py (needs the `rl` dependency group)
  REST  every other tests/test_*.py (pytest testpaths = ["tests"]) plus EXTRA_REST: the D36 pilot-report tests (P-190)
        and the PR2 report, PR2 progress and fill_rev3 tests (P-200 (4)); the other experiments/**/test_*.py files are
        listed, not run (P-190)
  PLANS the tests of the plan checks behind the scored list (P-278): D64 gap check and fill_scored_trials.py. A process of
        their own, because D64 loads the planner's modules under their short names and drops loaded rubiknetic modules
  OFFLINE  the test files that also prove that nothing in them loads MuJoCo (D36 reports, D45 injection). That can only be
        true, and only be seen, in a process in which no other test file has loaded it: in REST two of these proofs
        failed and one was skipped, so "0 failed, 0 skipped" could never be reached there (found 2026-12-30)
Every environment gate is enabled in every process (GATE_ENV; P-188 D-5 a: no test is skipped by design). Any skipped,
failed or errored test, or a non-zero pytest exit, fails the freeze.

Used by tools/freeze_tests.sh. Subcommands:
  list                  the groups, files, environment and preconditions as JSON; exit 1 if the env-gate scan finds a
                        variable this module does not know (a new gate must be added here, not silently skipped)
  collect GROUP         `pytest --collect-only -q` for one group in this process, with every MuJoCo model-building
                        entry point blocked (MjModel.from_*, MjSpec.compile/recompile raise): collection never builds
                        a model; a collection that tries is reported (blocked_model_builds > 0) as a collection error
  summarize XML...      per-group counts from pytest's JUnit XML files; exit 1 unless every group has 0 failed, 0
                        errors, 0 skipped and at least one test
Stdlib only (pytest and mujoco are imported by `collect` only).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
TESTS = "tests"

G1_FILES = ("tests/test_scored_m7.py",)
G2_FILES = ("tests/test_scored_g2.py",)
G3_GLOB = "test_g3_*.py"
GROUPS = ("G1", "G2", "G3", "REST", "PLANS", "OFFLINE")
OFFLINE_FILES = ("experiments/D36_pilot_report/test_report.py",          # P-190: outside testpaths
                 "experiments/D36_pilot_report/test_pr2_report.py",      # P-200 (4): PR2-aware D36 report
                 "tests/test_d45_inject.py")
PLANS_FILES = ("experiments/D64_scored_plan_checks/test_d64_plan_checks.py", "experiments/E9_scored_g4/test_fill_scored_trials.py")
EXTRA_REST = ("experiments/D36_pilot_report/test_pr2_progress.py",      # P-200 (4): outside testpaths, run in REST
              "experiments/E9_scored_g4/test_fill_rev3_pilot.py")

# Every environment variable a test reads to decide whether to run (skipif / pytest.skip), set to enable it.
GATE_ENV = {
    "G2_REQUIRE_SCENE": "1",       # scene tests fail (not skip) without the git-ignored robot model
    "G3_SLOW": "1",                # test_g3_env / test_g3_residual / test_g3_magnets full episodes
    "RUBIKNETIC_SLOW": "1",        # test_cube_logic_solver long batch
    "RUBIKNETIC_VERIFY_G2": "1",   # test_verify_tools: tools/verify_g2.py on the committed G2 records
    "G4_SELFCHECK_REAL_SIM": "1",  # test_g4_selfcheck: one real MuJoCo re-run of a recorded smoke tour (about 3 h)
}
# Environment variables tests read that are not gates (inputs or synthetic names); scan hits outside both sets fail.
NON_GATE_ENV = {
    "G4_SELFCHECK_RESULTS": "input: results folder of the pilot of record whose record the real selfcheck re-runs "
                            "(required by freeze_tests.sh; patch 03R: no default)",
    "G4_SELFCHECK_KEY": "input: the record key (unset: derived from <results>/LEDGER.txt, selfcheck_key())",
    "G3_RUN_DIR": "input: optional scratch folder of test_g3_residual",
    "X": "synthetic name inside a generated script (test_scored_g4_runner static-closure test)",
}
ENV_READ = re.compile(r"""os\.(?:environ(?:\.get)?\s*[\(\[]\s*|getenv\s*\(\s*)["']([A-Za-z_][A-Za-z0-9_]*)["']""")

# Patch 03R (round 3; replaces E3A, which wrote the PR2 key): no default selfcheck record. The pilot of record's
# results folder is passed in G4_SELFCHECK_RESULTS; the key is derived from its LEDGER.txt by the P-200 (3) rule
# (the lowest-seed trial with a ledger line), so no pilot label or seed is written here.
PRECONDITIONS = {           # git-ignored or optional inputs without which a test skips or fails (checked by `list`)
    "robot model (G2 scene tests; G2_REQUIRE_SCENE)": "third_party_cad/robot/generated/xarm7_g2_1305+.xml",
    "magnet near-field tables (test_scored_m7::test_counts, test_scored_m5)":
        "experiments/D8_alignment/results/tables/tilt_4x2_1.19T_s1_r8_h1.5_q16x48.npz",
}
RL_MODULES = ("gymnasium", "stable_baselines3", "torch")

# Test-only names added after the freeze patch series was prepared; kept outside the dict literal so patch 03R's context is unchanged.
NON_GATE_ENV.update({
    "D51_X_DIAGNOSTIC_IMPORT_OK": "set (not a gate) by D51 test_x_t18_variants so its diagnostic module imports",
    "KIT_CALLS": "synthetic: call log of the stub scripts inside pilot_r3 test_kit",
    "D64_CODE": "input: optional checkout with the robot's shapes for the D64 gap-check tests (default: this repository)",
    "KIT_CHECK_RC": "synthetic: exit code of the stub plan check inside pilot_r3 test_kit",
})
# G6's offline test files (branch g6-integration). No group runs them (P-190); they have a script of their own, run_open_tests.sh. Without these names `list` ends with 1
# as soon as G6 is joined with main, and tests/test_freeze_groups.py fails. They are known ONLY in files of these folders: "P", "N" or "PATH" in any other test file is
# still an unknown name, and a file of these folders that comes into a group loses them (its switches would be gates there).
G6_FOLDERS = ("experiments/D49_g6_offline/", "experiments/D53_g6_s1_tools/")
G6_ENV = {
    "RUBIKNETIC_REAL_PROCESSES": "switch of a G6 file that no group runs (real camera processes)",
    "RUBIKNETIC_REAL_CRASH": "switch of a G6 file that no group runs (crashes a real small process)",
    "G6_GUARD_G5_ROOT": "input: optional checkout of G5 for one G6 guard test",
    "G6REV_DIR": "inside a generated worker (G6 review tests)",
    "G6REV_TID": "inside a generated worker (G6 review tests)",
    "G6REV_MODE": "inside a generated worker (G6 review tests)",
    "D49_G6_RESULTS": "input: results folder inside a G6 test's own worker",
    "P": "synthetic name in a made-up source text (G6 compiler reach test)",
    "N": "synthetic name in a made-up source text (G6 compiler reach test)",
    "OMP_NUM_THREADS": "read back inside a child process (G6 long plans test)",
    "PATH": "handed on to a child process (G6 tests)",
    "PYTHONPATH": "handed on to a child process (G6 tests)",
}


def test_files(repo: Path = REPO) -> list[str]:
    return sorted(p.relative_to(repo).as_posix() for p in (repo / TESTS).glob("test_*.py"))


def extra_rest(repo: Path = REPO) -> list[str]:
    """EXTRA_REST when the repository has an experiments/ folder (a missing file is then a partition problem)."""
    return list(EXTRA_REST) if (repo / "experiments").is_dir() else []


def groups(repo: Path = REPO) -> dict[str, list[str]]:
    """The six processes. Every tests/test_*.py, EXTRA_REST, PLANS_FILES and OFFLINE_FILES file is in exactly one group
    (partition_problems checks it)."""
    files = test_files(repo)
    g3 = sorted(f for f in files if Path(f).match(G3_GLOB))
    fixed = set(G1_FILES) | set(G2_FILES) | set(g3) | set(OFFLINE_FILES)
    return {"G1": list(G1_FILES), "G2": list(G2_FILES), "G3": g3,
            "REST": [f for f in files if f not in fixed] + extra_rest(repo),
            **({"PLANS": list(PLANS_FILES), "OFFLINE": list(OFFLINE_FILES)} if (repo / "experiments").is_dir() else {})}


def partition_problems(gr: dict[str, list[str]], repo: Path = REPO) -> list[str]:
    probs = []
    allf = test_files(repo) + extra_rest(repo) + ([*PLANS_FILES, *(f for f in OFFLINE_FILES if not f.startswith(TESTS + "/"))] if (repo / "experiments").is_dir() else [])
    seen: dict[str, str] = {}
    for g, fs in gr.items():
        if not fs:
            probs.append(f"group {g} has no file")
        for f in fs:
            if f in seen:
                probs.append(f"{f} in groups {seen[f]} and {g}")
            seen[f] = g
            if not (repo / f).is_file():
                probs.append(f"{f} (group {g}) does not exist")
    probs += [f"{f} is in no group" for f in allf if f not in seen]
    return probs


def scan_env(repo: Path = REPO) -> dict[str, list[str]]:
    """Environment variable names read by test files (tests/, conftest.py files, experiments/**/test_*.py)."""
    paths = sorted(set((repo / TESTS).glob("*.py")) | set(repo.glob("**/conftest.py"))
                   | set((repo / "experiments").glob("**/test_*.py")))
    found: dict[str, list[str]] = {}
    for p in paths:
        if any(part in (".venv", "node_modules", ".git") for part in p.parts):
            continue
        for i, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            for m in ENV_READ.finditer(line):
                found.setdefault(m.group(1), []).append(f"{p.relative_to(repo).as_posix()}:{i}")
    return found


def unknown_env(found: dict[str, list[str]], run=()) -> dict[str, list[str]]:
    """Names with the places where nobody knows them. ``run``: the files of the groups; a name of G6_ENV is known only in a G6 folder and in a file that no group runs."""
    def known(name: str, place: str) -> bool:
        f = place.rpartition(":")[0]
        return name in GATE_ENV or name in NON_GATE_ENV or (name in G6_ENV and f.startswith(G6_FOLDERS) and f not in run)
    left = {k: [p for p in v if not known(k, p)] for k, v in found.items()}
    return {k: v for k, v in left.items() if v}


def outside_testpaths(repo: Path = REPO) -> list[str]:
    """Test files pytest's testpaths do not collect and EXTRA_REST, PLANS_FILES and OFFLINE_FILES do not add (not part of "all tests", P-190;
    listed for the reader)."""
    return sorted(f for f in (p.relative_to(repo).as_posix() for p in (repo / "experiments").glob("**/test_*.py"))
                  if f not in EXTRA_REST + PLANS_FILES + OFFLINE_FILES)


def selfcheck_key(results: Path) -> str | None:
    """P-200 (3) rule (carried to round 3, PROPOSAL): the key "<exp>/<tid>" of the lowest-seed trial with a line in
    <results>/LEDGER.txt; None when the ledger is missing or empty."""
    led = Path(results) / "LEDGER.txt"
    if not led.is_file():
        return None
    keys = {f"{x['exp']}/{x['tid']}" for x in (json.loads(ln) for ln in led.read_text(encoding="utf-8").splitlines()
                                                 if ln.strip())}

    def seed(k: str) -> int:
        d = re.sub(r"\D", "", k.split("/")[-1])
        return int(d) if d else 10 ** 9
    return min(keys, key=lambda k: (seed(k), k)) if keys else None


def preconditions(repo: Path = REPO, env: dict | None = None) -> dict[str, bool]:
    env = os.environ if env is None else env
    out = {label: (repo / rel).exists() for label, rel in PRECONDITIONS.items()}
    for m in RL_MODULES:
        out[f"rl group module {m} (G3 group)"] = importlib.util.find_spec(m) is not None
    if not env.get("G4_SELFCHECK_RESULTS"):
        out["selfcheck record (G4_SELFCHECK_REAL_SIM): G4_SELFCHECK_RESULTS not set (the pilot of record's results "
            "folder; patch 03R)"] = False
    else:
        res = Path(env["G4_SELFCHECK_RESULTS"])
        res = res if res.is_absolute() else repo / res
        key = env.get("G4_SELFCHECK_KEY") or selfcheck_key(res) or "NONE(no ledger line)"
        out[f"selfcheck record {res}/{key}.json (G4_SELFCHECK_REAL_SIM)"] = (res / f"{key}.json").is_file()
    return out


def listing(repo: Path = REPO) -> dict:
    gr = groups(repo)
    found = scan_env(repo)
    return {"groups": gr, "n_files": {g: len(f) for g, f in gr.items()}, "env": dict(GATE_ENV),
            "env_reads": found, "unknown_env": unknown_env(found, set(sum(gr.values(), []))), "partition_problems": partition_problems(gr, repo),
            "outside_testpaths": outside_testpaths(repo), "preconditions": preconditions(repo)}


# ---- collection with model building blocked ----------------------------------------------------------------------------
def block_model_building() -> list[str]:
    """Replaces MuJoCo's model-building entry points by functions that record the attempt and raise. Returns the list
    the attempts are appended to (empty when mujoco is not importable: nothing could build a model)."""
    attempts: list[str] = []
    try:
        import mujoco
    except ImportError:
        return attempts

    def blocker(name):
        def f(*a, **k):
            attempts.append(name)
            raise RuntimeError(f"freeze_groups collect: {name} blocked (no model building during collection)")
        return f
    for n in [n for n in dir(mujoco.MjModel) if n.startswith("from_")]:
        setattr(mujoco.MjModel, n, staticmethod(blocker(f"MjModel.{n}")))
    for n in ("compile", "recompile"):
        if hasattr(mujoco.MjSpec, n):
            setattr(mujoco.MjSpec, n, blocker(f"MjSpec.{n}"))
    return attempts


class _Counter:
    def __init__(self):
        self.items, self.errors, self.skipped = [], [], []

    def pytest_collection_modifyitems(self, items):
        self.items = [i.nodeid for i in items]

    def pytest_collectreport(self, report):
        if report.failed:
            self.errors.append(report.nodeid)
        elif report.skipped:
            self.skipped.append(report.nodeid)


def collect(group: str, repo: Path = REPO) -> dict:
    attempts = block_model_building()
    import pytest
    files = groups(repo)[group]
    c = _Counter()
    os.chdir(repo)
    code = pytest.main(["--collect-only", "-q", "-p", "no:cacheprovider", "-o", "addopts=", *files], plugins=[c])
    return {"group": group, "files": len(files), "collected": len(c.items), "collection_errors": c.errors,
            "collection_skips": c.skipped, "blocked_model_builds": attempts, "pytest_exit": int(code)}


# ---- summary from JUnit XML ---------------------------------------------------------------------------------------------
def junit_counts(path: Path) -> dict:
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))
    tot = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0}
    for s in suites:
        for k in tot:
            tot[k] += int(s.get(k, 0))
    skipped = [f"{tc.get('classname')}::{tc.get('name')}" for tc in root.iter("testcase") if tc.find("skipped") is not None]
    return {**tot, "passed": tot["tests"] - tot["failures"] - tot["errors"] - tot["skipped"], "skipped_ids": skipped}


def clean(c: dict) -> bool:
    return c["tests"] > 0 and c["failures"] == 0 and c["errors"] == 0 and c["skipped"] == 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    c = sub.add_parser("collect")
    c.add_argument("group", choices=GROUPS)
    s = sub.add_parser("summarize")
    s.add_argument("xml", nargs="+", type=Path)
    k = sub.add_parser("selfcheck-key")
    k.add_argument("results", type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "selfcheck-key":
        key = selfcheck_key(a.results if a.results.is_absolute() else REPO / a.results)
        if key is None:
            print(f"no ledger line in {a.results}/LEDGER.txt", file=sys.stderr)
            return 1
        print(key)
        return 0
    if a.cmd == "list":
        lst = listing()
        print(json.dumps(lst, indent=1))
        return 1 if lst["unknown_env"] or lst["partition_problems"] else 0
    if a.cmd == "collect":
        r = collect(a.group)
        print("FREEZE_COLLECT " + json.dumps(r))
        print(f"FREEZE_SUMMARY collect {r['group']}: {r['collected']} tests in {r['files']} files; collection errors "
              f"{len(r['collection_errors'])}, collection skips {len(r['collection_skips'])}, blocked model builds "
              f"{len(r['blocked_model_builds'])}, pytest exit {r['pytest_exit']}")
        for kind in ("collection_errors", "collection_skips", "blocked_model_builds"):
            for x in r[kind]:
                print(f"FREEZE_SUMMARY     {kind}: {x}")
        return 0 if (r["pytest_exit"] == 0 and not r["collection_errors"] and not r["collection_skips"]
                     and not r["blocked_model_builds"]) else 1
    ok = True
    for x in a.xml:
        cnt = junit_counts(x)
        ok &= clean(cnt)
        print(f"{x.stem}: {cnt['passed']} passed, {cnt['failures']} failed, {cnt['errors']} errors, "
              f"{cnt['skipped']} skipped ({cnt['tests']} tests)" + ("" if clean(cnt) else "  <-- NOT CLEAN"))
        for sid in cnt["skipped_ids"]:
            print(f"  skipped: {sid}")
    print("FREEZE TESTS: " + ("PASS (0 failed, 0 errors, 0 skipped in every group)" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
