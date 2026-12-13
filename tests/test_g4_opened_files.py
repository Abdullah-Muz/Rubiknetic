"""Opened-files coverage of the G4 scored path (pre-registration text §2; addendum R3-59; G4 review 1 NB2 item 3).

The static coverage test (tests/test_scored_g4_runner.py) checks the modules the scored path may load. This test checks
the files it OPENS at run time: a fresh interpreter installs `sys.addaudithook` before anything is imported, then runs
the offline parts of the scored path on a synthetic run folder written by run.py's own execute() with a fake executor
(no MuJoCo scene, no tour, no simulation):

  import     run.py, integrity.py, verdict.py (criteria.py, scored_list.py) and selfcheck.py are imported;
  load       run.load_trials on the registered list file, run.scored_list_problems (the registered rules);
  runner     run.execute (the parent: manifest, STARTS, LEDGER, records, arrays; the fake tour runs in process);
  integrity  integrity.check_reproduced (scored and smoke), with code_problems' git stubbed;
  verdict    verdict.run_and_keep (scored and smoke; carries are computed from the trace arrays; the records are clean,
             so criteria's source execution of analyze_faults.py, used for fault records, is not reached here: the
             static scan covers it);
  selfcheck  selfcheck.reference_problems and selfcheck.compare_files (its offline parts; `rerun` executes a tour).

Every `open` audit event (builtin open, io.open_code for imports, os.open) is logged with its phase. Rule (R3-59): a
file opened inside the repository must be in run.FROZEN_PATHS (a cached .pyc counts as its source); any other data
file must be a file of the run (the results folder or the verdict_runs/ beside it), the registered list, or a
manifest-hashed artifact (a plan or the model file of the synthetic manifest). Files outside both the repository and
the synthetic folder (the interpreter's own library, site-packages, /proc, /dev) are environment, recorded by version
in the manifest, and not judged here. A control phase opens one unfrozen repository file and one stray data file:
both must be flagged, so a hook that saw nothing cannot pass.

Not covered here: the real worker (seq_tour, the robot model, meshes, the magnet table), which needs MuJoCo. Its
opened-files run rides on the pre-freeze smoke runs through run.py (text §2, §10 item 11; P-188 D-3 a).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import importlib  # noqa: E402

R = importlib.import_module("experiments.E9_scored_g4.run")

DRIVER = r'''
import json, os, sys
from pathlib import Path

REPO, WORK, OUTJ = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
EVENTS, PHASE = [], [None]


def _hook(event, args):
    if event != "open" or PHASE[0] is None or not args:
        return
    p = args[0]
    if isinstance(p, int) or p is None:
        return                                                    # an already-open file descriptor
    try:
        p = os.path.abspath(os.fsdecode(p))
    except TypeError:
        return
    EVENTS.append([PHASE[0], p, None if len(args) < 2 else str(args[1])])


sys.addaudithook(_hook)                                           # before any import below
sys.path.insert(0, str(REPO))

PHASE[0] = "import"
import importlib
R = importlib.import_module("experiments.E9_scored_g4.run")
I = importlib.import_module("experiments.E9_scored_g4.integrity")
V = importlib.import_module("experiments.E9_scored_g4.verdict")
S = importlib.import_module("experiments.E9_scored_g4.selfcheck")
import numpy as np
PHASE[0] = None

# ---- setup (not audited): synthetic registered lists, plans and model file; criteria-passing fake records ---------
import importlib.util
spec = importlib.util.spec_from_file_location("g4_opened_files_criteria_helpers", REPO / "tests" / "test_g4_criteria.py")
H = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = H
spec.loader.exec_module(H)

CFG = {"min_free_mem_gb": 1.0, "min_free_disk_gb": 1.0, "void_policy": "fail",
       "failure_reason_map": {"harness_exception": "OTHER", "void_start": "OTHER"}, "seed_ranges": [[1, 99]]}
ENV = {"mujoco": "x", "numpy": "x", "scipy": "x", "python": "3", "cpu": "test",
       "threads": {v: "1" for v in R.THREAD_VARS}}
root = WORK / "repo"
(root / "plans").mkdir(parents=True)
(root / "model.xml").write_text("<mujoco/>")


def plan_ops(rec_ops):
    return [{"op": "turn", "move": o.split(":", 1)[1]} if o.startswith("turn:") else {"op": o} for o in rec_ops]


def trial_doc(mode, n):
    trials = []
    for i, s in enumerate(range(1, n + 1)):
        ds = s + R.DRAW_OFFSET
        seq = R.scramble_string(ds)
        hold = ("c1", "straddle")[i % 2]
        plan = root / "plans" / f"seq_{ds}.json"
        plan.write_text(json.dumps({"meta": {"moves": seq, "seed": ds},
                                    "ops": plan_ops(H.clean_record(s, hold)["ops"]), "fail": None}))
        trials.append({"exp": "G4-1" if mode == "scored" else "SMOKE", "tid": f"tour_s{s}", "seed": s, "hold": hold,
                       "sequence": seq, "plan": f"plans/seq_{ds}.json", "fault": None, "fault_op": None,
                       "scored": mode == "scored", "draw_seed": ds, "r": 0})
    doc = {"mode": mode, "config": dict(CFG), "skipped_draws": [], "trials": trials}
    if mode == "scored":
        doc["selfcheck_rerun"] = ["G4-1/tour_s1"]
    return doc


class Exec:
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
        rec = H.clean_record(trial["seed"], trial["hold"])
        rec["plan"] = "/abs/repo/" + trial["plan"]
        return rec, {"trace": {"tr": np.arange(12.0).reshape(3, 4) * trial["seed"], "phases": np.array(["H0", "T"])},
                     "signals": {"apB": np.full(5, 55.0), "t": np.linspace(0, 1, 5)}}

    @staticmethod
    def teardown():
        pass


def fake_git(*args):
    return ""


folders = {}
for mode in ("scored", "smoke"):
    tf = WORK / f"{mode}_trials.json"
    tf.write_text(json.dumps(trial_doc(mode, 2)))
    out = WORK / mode / "results"
    PHASE[0] = "load"
    doc = R.load_trials(tf, plan_root=root)
    R.scored_list_problems(doc, root)                             # the registered rules (they refuse this list)
    PHASE[0] = None
    arts = {"model.xml": R._sha((root / "model.xml").read_bytes()), **doc["plan_hashes"]}
    PHASE[0] = "runner"
    R.execute(out, doc, "abc", ENV, "abc", executor=Exec, arts=arts, check_git=False, log=lambda s: None,
              in_process=True, mem_available=lambda: 64.0, find_workers=lambda o: [])
    PHASE[0] = "integrity"
    kw = dict(mode=mode, trials_file=tf, plan_root=root, repo=root, check_code=True, git=fake_git)
    res_i = I.check_reproduced(out, frozen_paths=R.FROZEN_PATHS if mode == "scored" else None, **kw)
    PHASE[0] = "verdict"
    res_v = V.run_and_keep(out, frozen_paths=R.FROZEN_PATHS if mode == "scored" else None, **kw)[0]
    PHASE[0] = "selfcheck"
    key = (doc["trials"][0]["exp"], doc["trials"][0]["tid"])
    S.reference_problems(out, key)
    S.compare_files(I.arr_path(out, key, "trace"), I.arr_path(out, key, "trace"))
    PHASE[0] = None
    folders[mode] = {"out": str(out), "trials_file": str(tf), "integrity": res_i["status"], "verdict": res_v["status"],
                     "artifacts": sorted(json.loads((out / "MANIFEST.json").read_text())["artifacts"])}

PHASE[0] = "control"                                              # must be flagged by the classifier
(REPO / "docs" / "VALIDATION_PLAN.md").read_bytes()
stray = WORK / "stray.json"
PHASE[0] = None
stray.write_text("{}")
PHASE[0] = "control"
stray.read_bytes()
PHASE[0] = None
OUTJ.write_text(json.dumps({"events": EVENTS, "folders": folders, "root": str(root)}))
'''


def _rel_source(rel: str) -> str:
    """A cached bytecode file counts as its source: a/__pycache__/m.cpython-312.pyc -> a/m.py."""
    p = Path(rel)
    if p.parent.name == "__pycache__" and p.suffix == ".pyc":
        return (p.parent.parent / (p.name.split(".", 1)[0] + ".py")).as_posix()
    return rel


def _covered(rel: str, frozen) -> bool:
    return any(rel == f or rel.startswith(f.rstrip("/") + "/") for f in frozen)


def classify(events, work: Path, folders: dict, root: Path, repo: Path = REPO, frozen=None):
    """(violations [(phase, path, why)], judged [(phase, kind, path)])."""
    frozen = R.FROZEN_PATHS if frozen is None else frozen
    repo, work = repo.resolve(), work.resolve()
    data_ok = set()
    for f in folders.values():
        data_ok.add(Path(f["trials_file"]).resolve())
        data_ok |= {(root / a).resolve() for a in f["artifacts"]}         # the manifest's hashed artifacts
    run_dirs = [Path(f["out"]).resolve() for f in folders.values()]
    data_ok |= {d.parent / f".{d.name}.MANIFEST.json.tmp" for d in run_dirs}   # run.write_manifest's temporary file
    run_dirs += [d.parent / "verdict_runs" for d in run_dirs]           # integrity.keep_verdict_run writes here
    bad, judged = [], []
    for phase, path, mode in events:
        p = Path(path).resolve()
        if p.is_relative_to(repo):
            rel = _rel_source(p.relative_to(repo).as_posix())
            judged.append((phase, "repo", rel))
            if not _covered(rel, frozen):
                bad.append((phase, rel, "repository file not in FROZEN_PATHS"))
        elif p.is_relative_to(work):
            judged.append((phase, "data", str(p)))
            if not (p in data_ok or any(p.is_relative_to(d) for d in run_dirs)):
                bad.append((phase, str(p), "data file neither a run file nor a manifest-hashed artifact"))
    return bad, judged


def test_classifier_rules(tmp_path):
    work = tmp_path / "w"
    root = work / "repo"
    out = work / "scored" / "results"
    folders = {"scored": {"out": str(out), "trials_file": str(work / "t.json"), "artifacts": ["plans/p.json"]}}
    ev = [["import", str(REPO / "experiments/E9_scored_g4/__pycache__/run.cpython-312.pyc"), "r"],
          ["load", str(work / "t.json"), "r"], ["load", str(root / "plans/p.json"), "r"],
          ["runner", str(out / "LEDGER.txt"), "a"], ["verdict", str(out.parent / "verdict_runs" / "V.json"), "x"],
          ["control", str(REPO / "docs/VALIDATION_PLAN.md"), "r"], ["control", str(root / "plans/q.json"), "r"],
          ["import", "/usr/lib/python3.12/json/__init__.py", "r"]]
    bad, judged = classify(ev, work, folders, root)
    assert [(b[0], b[1]) for b in bad] == [("control", "docs/VALIDATION_PLAN.md"),
                                           ("control", str((root / "plans/q.json").resolve()))]
    assert ("import", "repo", "experiments/E9_scored_g4/run.py") in judged
    assert len(judged) == 7                                              # the stdlib file is not judged


def test_offline_scored_path_opens_only_frozen_or_hashed_files(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    driver = tmp_path / "driver.py"
    driver.write_text(DRIVER, encoding="utf-8")
    outj = tmp_path / "events.json"
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    env["PYTHONPATH"] = os.pathsep.join([str(REPO / "src")] + [x for x in env.get("PYTHONPATH", "").split(os.pathsep)
                                                               if x])
    p = subprocess.run([sys.executable, "-B", str(driver), str(REPO), str(work), str(outj)], capture_output=True,
                       text=True, env=env, cwd=str(tmp_path), timeout=900)
    assert p.returncode == 0, p.stderr[-4000:]
    got = json.loads(outj.read_text())
    folders, root = got["folders"], Path(got["root"])
    # the offline path ran end to end: integrity holds on the synthetic runs; the smoke verdict passes, the scored one
    # is refused by the registered list rules (seeds 1-2 are not the D3 range): both read every file of the run
    assert folders["smoke"]["integrity"] is None and folders["smoke"]["verdict"] == "PASS", folders
    assert folders["scored"]["integrity"] is None and folders["scored"]["verdict"] == "INVALID", folders
    bad, judged = classify(got["events"], work, folders, root)
    real = [b for b in bad if b[0] != "control"]
    assert not real, "opened by the scored path but neither frozen nor a run file / hashed artifact:\n" + "\n".join(
        f"  [{ph}] {path}: {why}" for ph, path, why in real)
    # controls: the hook sees opens, and the classifier flags an unfrozen repository file and a stray data file
    assert sorted(b[1] for b in bad if b[0] == "control") == sorted(
        ["docs/VALIDATION_PLAN.md", str((work / "stray.json").resolve())])
    phases = {(ph, kind) for ph, kind, _ in judged}
    for want in (("import", "repo"), ("load", "data"), ("runner", "data"), ("integrity", "data"), ("verdict", "data"),
                 ("verdict", "repo"), ("selfcheck", "data")):
        assert want in phases, (want, sorted(phases))
    repo_files = {rel for ph, kind, rel in judged if kind == "repo"}
    for f in ("experiments/E9_scored_g4/run.py", "experiments/E9_scored_g4/verdict.py",   # (analyze_faults.py is
              "experiments/E9_scored_g4/selfcheck.py", "experiments/E9_scored_g4/criteria.py"):  # read for fault
        assert f in repo_files, f                                       # records only; these runs are clean)
