"""Tests of the D58 copies of D51's offline RCA scripts (pilot_cfg.py, run_offline.sh and the six scripts) on
SYNTHETIC records in tmp_path only: no real PR2/PR3 record is opened, no simulation, nothing is written outside
tmp_path. The scripts run in this process (one Python process at a time); run_offline.sh is tested with a fake
Python (D58_PY) and a fake process list (D58_PS). The PR2 byte-identity check on the real PR2 records is not a test
here (it reads the real records): see docs/G4_AFTER_PR3_RUNBOOK.md, gap G-8. Run (WSL, repo root):

  python -B -m pytest -p no:cacheprovider -o addopts="" -q experiments/D58_pr3_rca/tools/test_offline_tools.py
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import csv  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
SCRIPTS = ["extract_tables", "history_scan", "closure_settle", "closure_pose", "turn_pose", "analyse"]
PR3_IDS = [f"s{s}" for s in range(28163, 28173)]
PR2_SIX = [f"s{s}" for s in range(28151, 28157)]
D10_IDS = [f"s{s}" for s in range(28145, 28151)]
ENV_KEYS = ("D58_PILOT", "D58_TRIALS", "D58_RESULTS", "D58_OUT", "D58_PILOT_DONE", "D58_D10", "D58_HISTORY_ROOTS",
            "D58_G2", "D58_RUN_ENDED", "D58_PROC")


def ended_logs(logs: Path) -> None:
    """Ruling V8: PR3 has ended only with the highest start log's exit line (and no runner in the fake /proc)."""
    (logs / "start1.log").write_text("start1 exit 3\n")
    (logs / "start2.log").write_text("start2 exit 0\n")


def load(name: str):
    """Fresh import of a tool module from this folder (pilot_cfg re-reads os.environ)."""
    for m in ("pilot_cfg", "closure_pose", name):
        sys.modules.pop(m, None)
    sys.path.insert(0, str(HERE))
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def clean_env(monkeypatch):
    for k in ENV_KEYS:
        monkeypatch.delenv(k, raising=False)
    return monkeypatch


# ---- synthetic records -------------------------------------------------------------------------------------------
def rot(rng, deg=1.0):
    v = rng.normal(size=3)
    v = v / np.linalg.norm(v) * np.radians(deg * rng.uniform(0.1, 1.0))
    a = np.linalg.norm(v)
    k = v / a
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return (np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K).tolist()


def pose(rng):
    return {"A": {"R": rot(rng), "p_mm": rng.normal(size=3).tolist()},
            "B": {"R": rot(rng), "p_mm": rng.normal(size=3).tolist()}}


def move(rng):
    return {"core_rot_deg": float(rng.uniform(0.1, 1.5)), "nontarget_drift_deg": float(rng.uniform(0.05, 0.8)),
            "turn_error_deg": 0.3, "core_slip_mm": 0.1, "drive_impulse_Nms": 0.5, "ft_tau_z_max_Nm": 0.2,
            "max_tool_torque_on_layer_Nm": 0.3, "max_roll_torque_Nm": 0.4, "j7_budget_used_Nm": 0.5,
            "pen_pad_mm": 0.01, "pen_cubie_mm": 0.02, "grasp_err_mm": 0.3, "armB_track_err_mm": 0.4,
            "rollback_rot_deg": 0.1, "ok_oracle": True, "ok_all": True}


def write_record(folder: Path, plans: Path, tid: str, hold: str, rng) -> None:
    faces = ["R", "U2", "F'"]
    sides = ["+x", "+y", "+x"]
    ops, tl, pe, dec, hl = [], {}, {}, [], {}
    for k in (1, 2):
        ops.append({"op": "b_receive", "A_gid": "a1", "B_gid": "b1", "pad_axis": "y"})
        pe[f"H1_{k}"], pe[f"H2_{k}"] = pose(rng), pose(rng)
        dec.append({"phase": f"H2_{k}", "rule": "A2", "band": [54.68, 56.18],
                    "aperture_end_mm": float(rng.uniform(55.0, 56.1)), "ok": True, "witness_max_dF_N": 1.0})
        hl[str(k)] = {"B_target_offset_mm": [0.1, 0.0, 0.2]}
    for j, (face, side) in enumerate(zip(faces, sides), start=1):
        ops.append({"op": "turn", "move": face, "side": side, "A_gid": "a1",
                    "plan": {"turn_grasp": "c1:n+y", "qA": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7]}})
        tag = f"t{j}"
        for ph in (f"Z_t{j}", f"TP_{tag}", f"TA_{tag}", f"TURN_{tag}", f"TR_{tag}"):
            pe[ph] = pose(rng)
        tl[tag] = {"face": face, "side": side, "move": move(rng), "R2": {"roll_apB_max_mm": 0.5},
                   "B_target_offset_mm": [0.0, 0.1, 0.0]}
    plan = plans / f"{tid}_plan.json"
    plan.write_text(json.dumps({"meta": {"moves": "R U2 F'"}, "ops": ops}))
    rec = {"trial_id": tid, "seed": int(tid[1:]), "hold": hold, "plan": str(plan), "moves": "R U2 F'",
           "ops_completed": len(ops), "ops": ops, "handoffs_completed": 2, "retries": 0, "safe_stop": None,
           "missed_detections": [], "residual_end_max_deg": 0.2, "peak_rss_mb": 500, "sim_time_s": 100.0,
           "manifest_commit": "0" * 40, "stages": [{"k": j, "residual_max_deg": 0.3} for j in (1, 2, 3)],
           "phase_end_core_pose": pe, "turn_logs": tl, "online_decisions": dec, "handoff_logs": hl}
    (folder / f"{tid}.json").write_text(json.dumps(rec))
    sig = {}
    for k in (1, 2):
        t = np.arange(60) / 200.0
        sig[f"H2_{k}|t"] = t
        sig[f"H2_{k}|apB"] = 55.5 + 0.01 * rng.normal(size=60)
        sig[f"H3_{k}|t"] = t
        sig[f"H3_{k}|apB"] = 55.4 + 0.01 * rng.normal(size=60)
    np.savez(folder / f"{tid}.signals.npz", **sig)


@pytest.fixture
def world(tmp_path, clean_env):
    rng = np.random.default_rng(7)
    plans = tmp_path / "plans"
    plans.mkdir()
    e9 = tmp_path / "repo" / "experiments" / "E9"
    pr3 = e9 / "pilot_r3" / "run" / "results" / "PR3"
    pr2 = e9 / "pilot_r2" / "run" / "results" / "PR2"
    d10 = e9 / "pilot_d10" / "run" / "results" / "D10"
    for d in (pr3, pr2, d10):
        d.mkdir(parents=True)
    for tid in PR3_IDS:
        write_record(pr3, plans, tid, "c1", rng)
    for i, tid in enumerate(PR2_SIX):
        write_record(pr2, plans, tid, ("c1", "straddle")[i % 2], rng)
    for i, tid in enumerate(D10_IDS):
        write_record(d10, plans, tid, ("c1", "straddle")[i % 2], rng)
    hist = tmp_path / "hist"
    hist.mkdir()
    for i in range(8):
        hold = ("c1", "straddle")[i % 2]
        (hist / f"h{i}.json").write_text(json.dumps({
            "hold": hold, "seed": i, "online_decisions": [
                {"phase": "H2_1", "rule": "A2", "band": [54.68, 56.18], "aperture_end_mm": 55.0 + 0.1 * i}],
            "per_turn": [{"move": "R", "core_rot_deg": 0.2 + 0.1 * i, "nontarget_drift_deg": 0.1 + 0.05 * i}]}))
    g2 = tmp_path / "g2"
    for g in ("G2-2", "G2-3", "G2-4"):
        (g2 / g).mkdir(parents=True)
        (g2 / g / "r.json").write_text(json.dumps({"per_move": [
            {"core_rot_deg": float(x), "nontarget_drift_deg": float(x) / 3} for x in rng.uniform(0.1, 1, 4)]}))
    clean_env.setenv("D58_D10", str(d10))
    clean_env.setenv("D58_HISTORY_ROOTS", str(hist))
    clean_env.setenv("D58_G2", str(g2))
    (tmp_path / "proc").mkdir()                                       # ruling V8: a fabricated, empty /proc
    clean_env.setenv("D58_PROC", str(tmp_path / "proc"))
    return {"tmp": tmp_path, "pr3": pr3, "pr2": pr2, "d10": d10, "env": clean_env,
            "marker3": e9 / "pilot_r3" / "logs" / "PILOT_DONE"}


def run_all(monkeypatch, out: Path):
    monkeypatch.setenv("D58_OUT", str(out))
    for s in SCRIPTS:
        mod = load(s)
        monkeypatch.setattr(sys, "argv", [f"{s}.py"])
        mod.main()


def snapshot(folder: Path) -> dict:
    return {str(p.relative_to(folder)): p.stat().st_mtime_ns for p in sorted(folder.rglob("*"))}


# ---- pilot_cfg ---------------------------------------------------------------------------------------------------
def test_default_is_pr2_six(clean_env):
    C = load("pilot_cfg")
    cfg = C.resolve({})
    assert cfg.label == "PR2" and cfg.trials == PR2_SIX
    assert cfg.results == C.MAIN / "experiments/E9_scored_g4/pilot_r2/run/results/PR2"
    assert cfg.history_roots[2] == C.MAIN / "experiments/E9_scored_g4/pilot_d10/run/results/D10"
    assert cfg.g2 == C.WT / "experiments/E8_scored_g2/results"
    assert list(C.sets(cfg)) == ["PR2", "D10"]


def test_pr3_marker_is_the_fixed_pilot_r3_marker(clean_env):
    C = load("pilot_cfg")
    real = C.PILOTS["PR3"]["results"]
    assert C.marker_for(real, {}) == C.MAIN / "experiments/E9_scored_g4/pilot_r3/logs/PILOT_DONE"
    # D58_PILOT_DONE cannot redirect the marker of a pilot_r3 folder
    assert C.marker_for(real, {"D58_PILOT_DONE": "/tmp/x"}) == C.MAIN / "experiments/E9_scored_g4/pilot_r3/logs/PILOT_DONE"
    assert C.marker_for(Path("/a/b"), {"D58_PILOT_DONE": "/tmp/x"}) == Path("/tmp/x")
    assert C.marker_for(Path("/a/b"), {}) is None


def test_pr3_refused_without_marker(world):
    C = load("pilot_cfg")
    env = {"D58_PILOT": "PR3", "D58_RESULTS": str(world["pr3"]), "D58_OUT": str(world["tmp"] / "o"),
           "D58_PILOT_DONE": str(world["tmp"] / "plans" / "s28163_plan.json"),     # an existing file: ignored
           "D58_PROC": str(world["tmp"] / "proc")}
    with pytest.raises(SystemExit) as e:
        C.resolve(env)
    assert e.value.code == 2
    world["marker3"].parent.mkdir(parents=True)
    world["marker3"].write_text("")
    ended_logs(world["marker3"].parent)
    assert C.resolve(env).trials == PR3_IDS


def test_pr3_refused_for_a_synthetic_folder_without_marker(world):
    C = load("pilot_cfg")
    with pytest.raises(SystemExit):
        C.resolve({"D58_PILOT": "PR3", "D58_RESULTS": str(world["tmp"] / "plans")})


@pytest.mark.parametrize("env", [
    {"D58_PILOT": "PR4"},
    {"D58_PILOT": "PR3", "D58_TRIALS": "s28151"},                 # a PR2 id in PR3 mode
    {"D58_PILOT": "PR2", "D58_TRIALS": "s28163"},                 # a PR3 id in PR2 mode
    {"D58_PILOT": "PR2", "D58_TRIALS": "s28172"},
    {"D58_PILOT": "PR2", "D58_TRIALS": "s28200"},
    {"D58_TRIALS": "s28151,s28151"},
    {"D58_TRIALS": ","},
    {"D58_TRIALS": "28151"},
    {"D58_OUT": "/x/pilot_r3/out"},
    {"D58_OUT": "/x/pilot_r2/out"},
    {"D58_PILOT": "PR2", "D58_RESULTS": "/x/pilot_r3/run/results/PR3"},
    {"D58_PILOT": "PR3", "D58_RESULTS": "/x/pilot_r2/run/results/PR2"},
])
def test_refusals(clean_env, env):
    C = load("pilot_cfg")
    with pytest.raises(SystemExit) as e:
        C.resolve(env)
    assert e.value.code == 2


def test_pr2_range_is_d51s_without_the_pr3_block(clean_env):
    C = load("pilot_cfg")
    assert C.parse_trials("s28173 s28162,s28151", "PR2") == ["s28151", "s28162", "s28173"]
    assert C.parse_trials(None, "PR3") == PR3_IDS


def test_pr2_beyond_six_needs_pr2_marker(world):
    C = load("pilot_cfg")
    env = {"D58_RESULTS": str(world["pr2"]), "D58_TRIALS": ",".join(PR2_SIX + ["s28157"])}
    with pytest.raises(SystemExit):
        C.resolve(env)
    m = world["pr2"].parents[2] / "logs" / "PILOT_DONE"
    m.parent.mkdir(parents=True)
    m.write_text("")
    assert C.resolve(env).trials[-1] == "s28157"


def test_script_refuses_at_import(world):
    world["env"].setenv("D58_PILOT", "PR3")
    world["env"].setenv("D58_RESULTS", str(world["pr3"]))
    world["env"].setenv("D58_OUT", str(world["tmp"] / "out"))
    for s in SCRIPTS:
        with pytest.raises(SystemExit) as e:
            load(s)
        assert e.value.code == 2
    assert not (world["tmp"] / "out").exists()


# ---- the six scripts on synthetic records -----------------------------------------------------------------------
def test_pr3_pipeline_synthetic(world):
    world["marker3"].parent.mkdir(parents=True)
    world["marker3"].write_text("")
    ended_logs(world["marker3"].parent)
    before = snapshot(world["tmp"] / "repo" / "experiments" / "E9")
    world["env"].setenv("D58_PILOT", "PR3")
    world["env"].setenv("D58_RESULTS", str(world["pr3"]))
    out = world["tmp"] / "out"
    run_all(world["env"], out)
    assert snapshot(world["tmp"] / "repo" / "experiments" / "E9") == before                   # nothing written next to the records
    with open(out / "tables" / "turns.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    assert {r["set"] for r in rows} == {"PR3", "D10"}
    assert sum(r["set"] == "PR3" for r in rows) == 30
    trials = json.loads((out / "tables" / "trials.json").read_text())
    assert [t["trial"] for t in trials if t["set"] == "PR3"] == PR3_IDS
    for name in ("handoff_decisions", "history_b_closure", "history_turns", "b_closure_settle", "b_closure_pose",
                 "turn_pose", "receive_pose_decomp"):
        assert (out / "tables" / f"{name}.csv").stat().st_size > 0
    S = json.loads((out / "results" / "summary.json").read_text())
    assert S["pilot"] == "PR3" and S["trials"] == PR3_IDS
    assert "PR3_core_rot" in S["margins"] and "PR2_core_rot" not in S["margins"]
    assert S["margins"]["PR3_core_rot"]["n"] == 30
    assert S["margins"]["PR3_core_rot"]["n_nonfinite"] == 0                # review finding 13 (non-PR2 labels only)
    assert "skipped" in S["hold_turns"]["core_rot_deg"]              # PR3 is c1 only: no hold comparison
    assert S["hold_turns"]["core_rot_deg"]["straddle"] == {"n": 0}  # D10's straddle turns are not pooled in
    assert "skipped" in S["hold_closures"] and S["hold_closures"]["c1"]["n"] == 20
    assert S["c1_A2_exceedance"]["n_first_closures"] == 20 and "straddle_A2_exceedance" not in S
    assert S["closure_vs_misalignment"]["c1"]["n"] == 20 and "skipped" in S["closure_vs_misalignment"]["straddle"]
    assert S["turn_reseat"]["n_all"] == 30
    assert "PR2_pass" not in S["tours"] and "note" in S["tours"]


def test_pr2_pipeline_synthetic(world):
    world["env"].setenv("D58_RESULTS", str(world["pr2"]))
    out = world["tmp"] / "out2"
    run_all(world["env"], out)
    S = json.loads((out / "results" / "summary.json").read_text())
    assert list(S)[:2] == ["label", "margins"] and "pilot" not in S                    # D51's keys and order
    assert "n_nonfinite" not in json.dumps(S)                                         # PR2 output unchanged
    assert "PR2_core_rot" in S["margins"] and S["tours"]["PR2_pass"] == {"c1": "3/3", "straddle": "1/3"}
    assert "perm_p_stratified" in S["hold_turns"]["core_rot_deg"]
    assert S["hold_turns"]["core_rot_deg"]["straddle"]["n"] == 18    # PR2 + D10 pooled, as D51
    assert "straddle_A2_exceedance" in S and "c1_A2_exceedance" not in S


# ---- run_offline.sh -----------------------------------------------------------------------------------------------
@pytest.fixture
def sh(tmp_path):
    log = tmp_path / "py.log"
    fake = tmp_path / "fakepy"
    fake.write_text('#!/bin/bash\ncase "$*" in *"--pilot-ended /mnt/c/dev/Rubiknetic/"*) exit 3;;'   # never the real logs
                    ' *--pilot-ended*) exec ' + sys.executable + ' "$@";; esac\n'
                    'echo "$D58_PILOT|$D58_TRIALS|$D58_RESULTS|$D58_OUT|$*" >> "$FAKE_LOG"\nexit 0\n')
    fake.chmod(0o755)
    ps = tmp_path / "ps.txt"
    ps.write_text("PID PPID COMMAND\n1 0 /sbin/init\n")
    env = {k: v for k, v in os.environ.items() if k not in ENV_KEYS}
    (tmp_path / "proc").mkdir()                                       # ruling V8: a fabricated, empty /proc
    env.update(D58_PY=str(fake), D58_PS=f"cat {ps}", FAKE_LOG=str(log), D58_PROC=str(tmp_path / "proc"))
    res = tmp_path / "E9" / "pilot_r3" / "run" / "results" / "PR3"
    res.mkdir(parents=True)
    return {"tmp": tmp_path, "log": log, "env": env, "ps": ps, "res": res,
            "marker": tmp_path / "E9" / "pilot_r3" / "logs" / "PILOT_DONE"}


def run_sh(sh, *args, **extra):
    return subprocess.run(["bash", str(HERE / "run_offline.sh"), *args], env=dict(sh["env"], **extra),
                          capture_output=True, text=True)


def calls(sh):
    return sh["log"].read_text().splitlines() if sh["log"].exists() else []


def test_sh_pr3_refused_without_marker(sh):
    r = run_sh(sh, "--pilot", "PR3", "--results", str(sh["res"]), "--out", str(sh["tmp"] / "o"),
               D58_PILOT_DONE=str(sh["ps"]))                     # an existing file; ignored for a pilot_r3 folder
    assert r.returncode == 2 and "PILOT_DONE does not exist" in r.stderr, r.stderr
    assert calls(sh) == [] and not (sh["tmp"] / "o").exists()


def test_sh_pr3_default_folder_refused_now_or_runs_nothing_early(sh):
    # the real PR3 folder: the refusal (or, after PR3 ends, the fake Python) only; nothing is read either way
    r = run_sh(sh, "--pilot", "PR3", "--out", str(sh["tmp"] / "o"))
    real = Path("/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3/logs/PILOT_DONE")
    if not real.exists():
        assert r.returncode == 2 and str(real) in r.stderr and calls(sh) == []


def test_sh_pr3_with_marker_runs_six_scripts(sh):
    sh["marker"].parent.mkdir(parents=True)
    sh["marker"].write_text("")
    ended_logs(sh["marker"].parent)
    r = run_sh(sh, "--pilot", "PR3", "--results", str(sh["res"]) + "/", "--out", str(sh["tmp"] / "o"))
    assert r.returncode == 0, r.stderr
    c = calls(sh)
    assert [x.split("|")[-1] for x in c] == [f"-B {s}.py" for s in SCRIPTS]
    assert all(x.startswith(f"PR3|{','.join(PR3_IDS)}|{sh['res']}|{sh['tmp'] / 'o'}|") for x in c)
    assert "pilot: PR3" in (sh["tmp"] / "o" / "RUN_INFO.txt").read_text()


def test_sh_pr3_refused_while_pilot_runs(sh):
    sh["marker"].parent.mkdir(parents=True)
    sh["marker"].write_text("")
    ended_logs(sh["marker"].parent)
    sh["ps"].write_text("PID PPID COMMAND\n1 0 /sbin/init\n7 1 bash experiments/E9_scored_g4/pilot_r3/run_pilot.sh\n")
    r = run_sh(sh, "--pilot", "PR3", "--results", str(sh["res"]), "--out", str(sh["tmp"] / "o"))
    assert r.returncode == 2 and "alive" in r.stderr and calls(sh) == []


@pytest.mark.parametrize("args,msg", [
    (["--pilot", "PR4", "--out", "O"], "must be PR2 or PR3"),
    ([], "--out DIR is required"),
    (["--out", "/x/pilot_r3/o"], "lies under"),
    (["--out", "O", "--results", "rel/PR2"], "absolute"),
    (["--out", "O", "--results", "/x/pilot_r3/run/results/PR3"], "under pilot_r3/"),
    (["--out", "O", "--pilot", "PR3", "s28151"], "not a PR3 trial id"),
    (["--out", "O", "s28163"], "not a PR2 trial id"),
    (["--out", "O", "s28172"], "not a PR2 trial id"),
    (["--out", "O", "s28151,s28151"], "duplicate"),
    (["--out", "O", ","], "empty trial list"),
    (["--out", "O", "--bogus"], "unknown option"),
])
def test_sh_refusals(sh, args, msg):
    args = [str(sh["tmp"] / "O") if a == "O" else a for a in args]
    r = run_sh(sh, *args)
    assert r.returncode == 2 and msg in r.stderr, r.stderr
    assert calls(sh) == []


def test_sh_existing_out_refused(sh):
    (sh["tmp"] / "o").mkdir()
    r = run_sh(sh, "--out", str(sh["tmp"] / "o"))
    assert r.returncode == 2 and "exists" in r.stderr and calls(sh) == []


def test_sh_pr2_six_default_needs_no_marker(sh):
    res = sh["tmp"] / "E9" / "pilot_r2" / "run" / "results" / "PR2"
    res.mkdir(parents=True)
    r = run_sh(sh, "--results", str(res), "--out", str(sh["tmp"] / "o"))
    assert r.returncode == 0, r.stderr
    assert calls(sh)[0].startswith(f"PR2|{','.join(PR2_SIX)}|")
    r = run_sh(sh, "--results", str(res), "--out", str(sh["tmp"] / "o2"), "s28157")
    assert r.returncode == 2 and "pilot_r2/logs/PILOT_DONE does not exist" in r.stderr


# ---- the run-ended declaration (review finding 8; added 2026-12-22 after PR3 launched, before any PR3 record was read)
DECL = {"label": "PR3", "row": "P-219", "pilot_done_present": False, "launch_commit": "a" * 40,
        "declared_utc": "2026-12-23T00:00:00Z"}


def test_pr3_run_ended_declaration_replaces_a_missing_marker(world, capsys):
    C = load("pilot_cfg")
    env = {"D58_PILOT": "PR3", "D58_RESULTS": str(world["pr3"]), "D58_OUT": str(world["tmp"] / "o")}
    decl = world["tmp"] / "pr3_run_ended.json"
    with pytest.raises(SystemExit):
        C.resolve(dict(env, D58_RUN_ENDED=str(decl)))                  # absent declaration
    decl.write_text(json.dumps(dict(DECL, pilot_done_present=True)))
    with pytest.raises(SystemExit):
        C.resolve(dict(env, D58_RUN_ENDED=str(decl)))                  # not a declaration of an end without DONE
    decl.write_text(json.dumps(DECL))
    with pytest.raises(SystemExit):
        C.resolve(dict(env, D58_RUN_ENDED=str(decl)))                  # second review, finding 2: no row, no launch
    logs = world["pr3"].parents[2] / "logs"                             # the synthetic repository's pilot_r3/logs
    logs.mkdir()
    (logs / "HEAD_at_launch.txt").write_text(f"launch_utc 2026-12-22T17:16:02Z\nhead {'a' * 40}\n")
    (world["tmp"] / "repo" / "docs").mkdir()
    (world["tmp"] / "repo" / "docs" / "DECISION_LOG.md").write_text("| P-219 | ended |\n")
    sys.path.insert(0, str(HERE))
    import run_ended
    decl.write_text(json.dumps(run_ended.declare(logs, "P-219", "2026-12-23T00:00:00Z")))
    cfg = C.resolve(dict(env, D58_RUN_ENDED=str(decl)))
    assert cfg.trials == PR3_IDS and cfg.pilot_done == decl
    assert "under P-219" in capsys.readouterr().err
    (logs / "start3.log").write_text("a later manual resume\n")
    with pytest.raises(SystemExit):                                     # declared before a later resume: invalid
        C.resolve(dict(env, D58_RUN_ENDED=str(decl)))
    assert "the run moved after the declaration" in capsys.readouterr().err
    (logs / "start3.log").unlink()
    with pytest.raises(SystemExit):                                     # PR2 never takes the declaration
        C.resolve({"D58_PILOT": "PR2", "D58_TRIALS": "s28157", "D58_RESULTS": str(world["pr2"]),
                   "D58_OUT": str(world["tmp"] / "o2"), "D58_RUN_ENDED": str(decl)})


def test_sh_refuses_when_ps_fails_or_prints_nothing(sh):
    """Second review, finding 8: a failed ps is never read as "nothing running"."""
    sh["marker"].parent.mkdir(parents=True)
    sh["marker"].write_text("DONE\n")
    ended_logs(sh["marker"].parent)
    for ps in ("false", "true"):
        r = run_sh(sh, "--pilot", "PR3", "--results", str(sh["res"]), "--out", str(sh["tmp"] / f"o_{ps}"), D58_PS=ps)
        assert r.returncode == 2 and "process list could not be read" in r.stderr and not calls(sh)


def test_sh_pr3_run_ended_declaration_is_validated_first(sh):
    r = run_sh(sh, "--pilot", "PR3", "--results", str(sh["res"]), "--out", str(sh["tmp"] / "o"),
               D58_RUN_ENDED=str(sh["tmp"] / "decl.json"))
    c = calls(sh)
    assert r.returncode == 0, r.stderr                                  # the fake Python accepts the declaration
    assert c[0].endswith(f"run_ended.py {sh['tmp'] / 'decl.json'} {sh['marker'].parent}") and len(c) == 7
    fail = sh["tmp"] / "failpy"
    fail.write_text("#!/bin/bash\nexit 2\n")
    fail.chmod(0o755)
    r = run_sh(sh, "--pilot", "PR3", "--results", str(sh["res"]), "--out", str(sh["tmp"] / "o2"),
               D58_RUN_ENDED=str(sh["tmp"] / "decl.json"), D58_PY=str(fail))
    assert r.returncode == 2 and "not a valid declaration" in r.stderr and not (sh["tmp"] / "o2").exists()


# ---- ruling V8 (added 2026-12-23 after PR3's start 2 was killed and before any PR3 record was opened) -------------
def test_sh_v8_pilot_done_while_start3_runs_or_a_runner_lives_is_refused(sh):
    logs = sh["marker"].parent
    logs.mkdir(parents=True)
    sh["marker"].write_text("DONE\n")
    ended_logs(logs)
    (logs / "start2.log").write_text("INTERRUPTED after 17170 s: BrokenProcessPool: x\nstart2 exit 3\n")
    (logs / "start3.log").write_text("start 3 commit 49cac47f\n")
    r = run_sh(sh, "--pilot", "PR3", "--results", str(sh["res"]), "--out", str(sh["tmp"] / "o"))
    assert r.returncode == 2 and "start3.log has no 'start3 exit N' line" in r.stderr and calls(sh) == []
    (logs / "start3.log").write_text("start 3\nstart3 exit 0\n")
    d = sh["tmp"] / "proc" / "55"
    d.mkdir()
    (d / "cmdline").write_bytes(b"python\0-u\0experiments/E9_scored_g4/run.py\0smoke\0--trials\0"
                                b"experiments/E9_scored_g4/pilot_r3/trials.json\0")
    (d / "stat").write_text("55 (python) S 1 55 55 0\n")
    r = run_sh(sh, "--pilot", "PR3", "--results", str(sh["res"]), "--out", str(sh["tmp"] / "o2"))
    assert r.returncode == 2 and "runner processes are alive" in r.stderr and calls(sh) == []
    (d / "cmdline").unlink()
    (d / "stat").unlink()
    d.rmdir()
    r = run_sh(sh, "--pilot", "PR3", "--results", str(sh["res"]), "--out", str(sh["tmp"] / "o3"))
    assert r.returncode == 0, r.stderr


def test_cfg_v8_pilot_done_while_start3_runs_is_refused(world):
    C = load("pilot_cfg")
    world["marker3"].parent.mkdir(parents=True)
    world["marker3"].write_text("")
    ended_logs(world["marker3"].parent)
    (world["marker3"].parent / "start3.log").write_text("start 3\n")
    env = {"D58_PILOT": "PR3", "D58_RESULTS": str(world["pr3"]), "D58_OUT": str(world["tmp"] / "o"),
           "D58_PROC": str(world["tmp"] / "proc")}
    with pytest.raises(SystemExit) as e:
        C.resolve(env)
    assert e.value.code == 2
    (world["marker3"].parent / "start3.log").write_text("start 3\nstart3 exit 0\n")
    assert C.resolve(env).trials == PR3_IDS
