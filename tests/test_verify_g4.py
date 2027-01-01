"""Tests for tools/verify_g4.py (read-only, independent records-only re-judge of G4 tour records).

Pure functions (Appendix A mapping, stop labels, Clopper-Pearson, TF5 last contact, pose change, C2c windows), the
per-record judge on committed records and on tampered in-memory copies, the run-level checks on a small synthetic run
folder built in a temporary directory from two committed D10 records (tampered copies: an edited record, a dropped
ledger line, a changed state, stray / unlogged files, a stored pass, missing inputs), the read-only git check on a
throw-away repository, and one run on the six committed D10 pilot records (expected 2/6 pass, agreement with
criteria.py's committed re-judge). No simulation, no MuJoCo import; the D10 run reads about 100 MB.
"""
from __future__ import annotations

import ast
import copy
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
TOOLS = REPO / "tools"
D10 = REPO / "experiments" / "E9_scored_g4" / "pilot_d10"
D10_RES = D10 / "run" / "results"
FAULTS = REPO / "experiments" / "D28_g4_planner" / "seq_dev"


def _load(name: str):
    if name in sys.modules:
        return sys.modules[name]
    if str(TOOLS) not in sys.path:
        sys.path.insert(0, str(TOOLS))
    spec = importlib.util.spec_from_file_location(name, TOOLS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def g4():
    _load("verify_g1")
    if str(REPO / "src") not in sys.path:
        sys.path.insert(0, str(REPO / "src"))
    return _load("verify_g4")


def _rec(tid: str) -> dict:
    return json.loads((D10_RES / "D10" / f"{tid}.json").read_text())


def _trial(tid: str) -> dict:
    man = json.loads((D10_RES / "MANIFEST.json").read_text())
    return next(t for t in man["trials"] if t["tid"] == tid)


need_d10 = pytest.mark.skipif(not (D10_RES / "D10" / "s28145.json").is_file(), reason="D10 records not present")


# ---- independence --------------------------------------------------------------------------------------------------
def test_tool_imports_no_judging_code():
    tree = ast.parse((TOOLS / "verify_g4.py").read_text(encoding="utf-8"))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            names.add(node.module or "")
    allowed = {"__future__", "sys", "argparse", "ast", "hashlib", "json", "math", "os", "re", "subprocess", "time",
               "pathlib", "verify_g1", "rubiknetic.cube_logic", "numpy"}
    assert names <= allowed, names - allowed
    text = (TOOLS / "verify_g4.py").read_text(encoding="utf-8")
    assert "importlib" not in text and "spec_from_file_location" not in text and "pilot_r2" not in text


# ---- pure functions ------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("ids,first,reason", [
    ([], None, None),
    (["5.4 final-state", "5.1 ops-recorded", "5.3 contacts"], "5.1 ops-recorded", "OTHER"),
    (["5.1 numerical", "5.1 harness"], "5.1 harness", "OTHER"),
    (["5.1 numerical"], "5.1 numerical", "SIM_NUMERICAL_ERROR"),
    (["5.3 contacts", "5.4 safe-stop"], "5.3 contacts", "ROBOT_COLLISION"),
    (["5.2 drift", "5.2 penetration"], "5.2 drift", "WRONG_LAYER_TURN"),
    (["5.2 state"], "5.2 state", "ILLEGAL_CUBE_STATE"),
    (["5.2 penetration"], "5.2 penetration", "CUBIE_PENETRATION"),
    (["5.5 penetration", "5.5 TF5-latency"], "5.5 penetration", "CUBIE_PENETRATION"),   # row order of Appendix A
    (["5.5 S1"], "5.5 S1", "OTHER"),
    (["5.2 guard"], "5.2 guard", "EXCESS_FORCE"),
    (["5.2 core-rot"], "5.2 core-rot", "CONTACT_SLIP"),
    (["5.3 handoff-pose"], "5.3 handoff-pose", "HANDOFF_FAILURE"),
    (["5.4 residual-end"], "5.4 residual-end", "INCOMPLETE_FACE_TURN"),
    (["8 thresholds"], "8 thresholds", "OTHER"),
])
def test_failure_reason_appendix_a(g4, ids, first, reason):
    assert g4.failure_reason(ids) == (first, reason)


def test_stop_labels(g4):
    assert g4.stop_label("A2/I1 failed") == "KNOWN"
    assert g4.stop_label("jam_stop+R2") == "UNKNOWN"
    assert g4.stop_label("A2/I1 failed (A separated)") == "UNKNOWN"
    assert g4.stop_label("carry/transit start discontinuity") == "KNOWN"
    assert g4.stop_label("something else") is None


def test_clopper_pearson(g4):
    assert round(100 * g4.clopper_pearson_upper(0, 20), 1) == 13.9      # §6 option B
    assert round(100 * g4.clopper_pearson_upper(0, 100), 1) == 3.0      # G2's 0/100
    assert g4.clopper_pearson_upper(20, 20) == 1.0 and g4.clopper_pearson_upper(0, 0) is None


def test_tf5_last_contact(g4):
    dt = 0.005
    rows = []
    for i in range(200):
        t = i * dt
        f = 1.0 if t < 0.30 else (0.2 if 0.40 <= t < 0.42 else 0.01)
        rows.append([t, 0, 0, f, 0.0, 0.0, 0.0])
    assert g4.tf5_last_contact(rows, 0.0) == pytest.approx(0.42)       # the 0.30-0.40 quiet run is broken at 0.40
    assert g4.tf5_last_contact(rows, 0.5) == pytest.approx(0.5)
    assert g4.tf5_last_contact(rows[:90], 0.0) is None                 # never quiet for 0.1 s before the end
    assert g4.tf5_last_contact([["x"]], 0.0) is None


def test_pose_change(g4):
    I3 = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    import math
    c, s = math.cos(math.radians(3)), math.sin(math.radians(3))
    Rz = [[c, -s, 0], [s, c, 0], [0, 0, 1]]
    e0 = {"B": {"p_mm": [0, 0, 0], "R": I3}}
    e1 = {"B": {"p_mm": [0.6, 0.8, 0], "R": Rz}}
    d, ang = g4.pose_change(e0, e1, "B")
    assert d == pytest.approx(1.0) and ang == pytest.approx(3.0)
    assert g4.pose_change(e0, {"B": {"p_mm": [0, 0, 0], "R": [[2, 0, 0], [0, 1, 0], [0, 0, 1]]}}, "B") is None
    assert g4.pose_change(e0, {"A": {}}, "B") is None


def test_c2c_window_rule(g4):
    def entry(windows, result, t_dec=None):
        return {"k": 1, "result": result, "sep_mm": 57.0, "t_sep": 0.0, "windows": windows,
                "t_decision": windows[-1]["t1"] if t_dec is None else t_dec}

    def w(i, m, s, d=None):
        return {"t0": 0.15 * i, "t1": 0.15 * (i + 1), "mean_N": m, "slope_N_s": s, "decision": d}

    def fails(a):
        F = g4.Fails()
        g4._check_c2c(a, "A7d", F)
        return F
    assert not fails(entry([w(0, 0.5, 0.0, "ok")], "ok"))
    assert not fails(entry([w(0, -0.6, 10.0, "recheck"), w(1, 0.58, 4.3, "ok")], "ok"))   # D46 s28148 k=7 shape
    assert not fails(entry([w(0, 0.05, 0.1, "drop")], "drop"))
    assert not fails(entry([w(i, 0.05, 3.0, "recheck") for i in range(4)], "drop"))     # fail-safe at 0.6 s
    assert fails(entry([w(0, 0.05, 0.1, "drop")], "ok"))                               # result against the rule
    assert fails(entry([w(0, 0.5, 0.0, "ok"), w(1, 0.5, 0.0, "ok")], "ok"))            # windows after a decision
    assert fails(entry([w(0, 0.5, 0.0, "ok")], "ok", t_dec=0.2))                        # t_decision not the window end


def test_criteria_ids_normalisation(g4):
    assert g4.criteria_ids(["[5.3 contacts] x", "[5.5 S6 / 5.4 final-state] y", "[5.5 S6] z", "no id"]) == \
        ["5.3 contacts", "5.5 S6"]


def test_first_fault_op(g4):
    ops = ["b_receive", "a_receive", "turn:R2", "carry", "b_receive", "a_receive", "turn:L", "b_receive"]
    assert g4.first_fault_op(ops, "TF1") == 4
    assert g4.first_fault_op(ops, "TF3") == 6
    assert g4.first_fault_op(["b_receive", "a_receive"], "TF2") is None


# ---- per-record judge ----------------------------------------------------------------------------------------------
@need_d10
def test_committed_d10_records_judged(g4):
    j = g4.judge_record(_rec("s28145"), _trial("s28145"), "smoke")
    assert j["pass"], j["failures"]
    assert len([h for h in j["info"]["handoff_pose"] if h["status"] == "PASS"]) == 14
    j = g4.judge_record(_rec("s28147"), _trial("s28147"), "smoke")
    assert not j["pass"] and j["first"] == "5.1 ops-recorded" and j["reason_first"] == "OTHER"
    assert j["reason"] == "ROBOT_COLLISION" and j["reason_criterion"] == "5.3 contacts"     # P-202 (2) rule
    assert "5.3 contacts" in j["ids"] and any("C2_carry#2: robot_stand = 1" in m for _, m in j["failures"])


@need_d10
@pytest.mark.parametrize("tamper,cid", [
    (lambda r: r["turn_logs"]["t2"]["move"].__setitem__("turn_error_deg", 2.5), "5.2 turn-error"),
    (lambda r: r["turn_logs"]["t2"]["move"].__setitem__("observed_move", "R'"), "5.2 oracle"),
    (lambda r: r["turn_logs"]["t2"]["move"]["observed_state"]["co"].__setitem__(0, 1), "5.2 state"),
    (lambda r: r["turn_logs"]["t2"]["move"].__setitem__("core_slip_mm", 1.2), "5.2 core-slip"),
    (lambda r: r["turn_logs"]["t2"]["R2"].__setitem__("fired", {"t": 1.0}), "5.2 guard"),
    (lambda r: r["phases"]["H3_1"].__setitem__("robot_stand", 1), "5.3 contacts"),
    (lambda r: r["phases"]["H3_1"].__setitem__("unsupported_steps", 3), "5.3 support"),
    (lambda r: r["phase_end_core_pose"]["H6_1"]["B"]["p_mm"].__setitem__(0,
        r["phase_end_core_pose"]["H6_1"]["B"]["p_mm"][0] + 1.5), "5.3 handoff-pose"),
    (lambda r: r["A7d_log"][0].__setitem__("result", "drop"), "5.3 A7d-drop"),
    (lambda r: r["final_observed_state"]["cp"].reverse(), "5.4 final-state"),
    (lambda r: r.__setitem__("missed_detections", [{"op": 3}]), "5.4 missed-detections"),
    (lambda r: r.__setitem__("residual_end_max_deg", 4.2), "5.4 residual-end"),
    (lambda r: r.__setitem__("moves", "R2 L B2 F R B"), "5.4 sequence"),
    (lambda r: r["t0_observed_state"]["ep"].reverse(), "5.1 t0-solved"),
    (lambda r: r.pop("numerical_failures"), "5.1 numerical"),
    (lambda r: r["magnets"].__setitem__("steps", r["magnets"]["steps"] - 1), "5.1 magnets"),
    (lambda r: r["model_audit"]["actuators_on_cube"].append("x"), "5.1 model-audit"),
    (lambda r: r["t0"]["start"].__setitem__("stand_drop_shift_mm", 1.2), "5.1 pre-t0"),
    (lambda r: r.__setitem__("ops_completed", r["ops_completed"] - 1), "5.1 ops-recorded"),
    (lambda r: r["online_rules"].__setitem__("A7d", [0.15, 0.10]), "8 thresholds"),
    (lambda r: r["online_decisions"][0].__setitem__("ok", False), "8 thresholds"),
])
def test_tampered_record_fails_named_criterion(g4, tamper, cid):
    r = copy.deepcopy(_rec("s28145"))
    tamper(r)
    j = g4.judge_record(r, _trial("s28145"), "smoke")
    assert not j["pass"] and cid in j["ids"], j["failures"]


@need_d10
def test_scored_record_without_d42_fields_fails(g4):
    r = copy.deepcopy(_rec("s28145"))
    r["scored"] = True
    j = g4.judge_record(r, _trial("s28145"), "scored")
    assert "8 thresholds" in j["ids"]
    assert any("P-197" in m for _, m in j["failures"]) and any("A7d_c2c" in m for _, m in j["failures"])


def _fault_rec(sub: str, name: str):
    p = FAULTS / sub / name
    if not p.is_file():
        pytest.skip(f"{p} not present")
    return json.loads(p.read_text())


def test_fault_signals_on_committed_fault_records(g4):
    r = _fault_rec("faultpilot", "tour_28137_c1_TF2.json")
    j = g4.judge_record(r, None, "smoke")
    assert not ({"5.5 S1", "5.5 S2", "5.5 S3", "5.5 S4", "5.5 S5"} & set(j["ids"])), j["failures"]
    r2 = copy.deepcopy(r)
    r2["safe_stop"]["state"] = "UNKNOWN"
    assert "5.5 S5" in g4.judge_record(r2, None, "smoke")["ids"]
    r3 = copy.deepcopy(r)
    r3["safe_stop"]["reason"] = "jam_stop"
    assert "5.5 S1" in g4.judge_record(r3, None, "smoke")["ids"]
    r4 = _fault_rec("faultpilot", "tour_28141_c1_TF4.json")
    assert "5.5 S1" not in g4.judge_record(r4, None, "smoke")["ids"]
    r5 = copy.deepcopy(r4)
    r5["safe_stop"]["reason"] = "jam_stop"                     # TF4 must be stopped by R2
    assert "5.5 S1" in g4.judge_record(r5, None, "smoke")["ids"]


def test_tf5_latency_on_committed_record(g4):
    r = _fault_rec("p184/faults", "tour_28144_straddle_TF5.json")
    tp = FAULTS / "p184" / "faults" / "trace_28144_straddle_TF5.npz"
    if not tp.is_file():
        pytest.skip("trace not present")
    import numpy as np
    with np.load(tp, allow_pickle=False) as z:
        tr = z["tr"].tolist()
    j = g4.judge_record(r, None, "smoke", lambda: tr)
    lat = j["info"]["tf5_latency"]
    assert lat["rule"] == "A7d" and lat["latency_s"] == pytest.approx(-0.05, abs=1e-6)   # P-185 (2): -0.05 s
    assert "5.5 TF5-latency" not in j["ids"]
    r2 = copy.deepcopy(r)
    for a in r2["A7d_log"]:
        if a.get("result") == "drop":
            a["t_decision"] += 0.3
    j2 = g4.judge_record(r2, None, "smoke", lambda: tr)                 # A7d_log no longer equals handoff_logs
    assert any("A7d_log" in m for c, m in j2["failures"] if c == "8 thresholds"), j2["failures"]
    for e in r2["handoff_logs"].values():
        for a in e.get("A7d") or []:
            if a.get("result") == "drop":
                a["t_decision"] += 0.3
    assert "5.5 TF5-latency" in g4.judge_record(r2, None, "smoke", lambda: tr)["ids"]
    assert "5.5 TF5-latency" in g4.judge_record(r, None, "smoke", lambda: None)["ids"]   # no trace: NOT_CHECKABLE
    # P-295: the cube still touches a fingertip at the end of the recording. Both judges, the same answer for every variant.
    import importlib.util
    import sys
    e9 = str(FAULTS.parents[1] / "E9_scored_g4")
    if e9 not in sys.path:
        sys.path.insert(0, e9)
    spec = importlib.util.spec_from_file_location("_criteria_p295", Path(e9) / "criteria.py")
    crit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(crit)
    fu, t_dec = r["first_unsupported_t"], lat["t_decision"]
    touch = [list(x) for x in tr]
    for x in touch:
        if x[0] >= lat["last_contact"] - 1e-6:
            x[3:7] = [0.0, 0.0, 0.0, 0.9]

    def end(row_change, rows=touch):
        out = [list(x) for x in rows]
        out[-1][3:7] = row_change
        return out
    late = [list(x) for x in tr]                                         # gone 0.25 s before the stop, touching again to the end
    for x in late:
        if x[0] >= fu - 0.4:
            x[3:7] = [0.0] * 4 if t_dec - 0.25 <= x[0] < t_dec + 0.2 else [0.0, 0.0, 0.0, 0.9]
    hole = [x for x in late if x[3:7] != [0.0] * 4 or x[0] < fu - 0.4]
    nan = [x[:3] + [float("nan")] * 4 + x[7:] if x[0] >= fu - 0.4 and x[3:7] == [0.0] * 4 else x for x in late]
    r_late = {**r, "first_unsupported_t": t_dec - 0.3}
    for name, rows in (("left and touched again", late), ("hole", hole), ("nan", nan), ("late start", [x for x in late if x[0] >= t_dec + 0.2])):
        v = g4.judge_record(r_late, None, "smoke", lambda rows=rows: rows)
        assert "5.5 TF5-latency" in v["ids"] and v["info"]["tf5_latency"]["touching_at_end"] is False, name
        assert crit.tf5_latency(r_late, rows)["status"] != "PASS", name
    after_end = {**r, "first_unsupported_t": tr[-1][0] + 1.0}
    assert "5.5 TF5-latency" in g4.judge_record(after_end, None, "smoke", lambda: touch)["ids"]
    variants = {"touching": (touch, True), "exactly 0.05 N": (end([0.0, 0.0, 0.0, 0.05]), True), "one row missing": (touch[:-9] + touch[-8:], True), "two rows missing": (touch[:-9] + touch[-7:], False), "just below": (end([0.0, 0.0, 0.0, 0.0499]), False), "missing": (end([float("nan")] * 4), False),
                "ends before the decision": ([x for x in touch if x[0] < t_dec - 0.02], False), "as recorded": (tr, True)}
    for name, (rows, ok) in variants.items():
        v = g4.judge_record(r, None, "smoke", lambda rows=rows: rows)
        assert ("5.5 TF5-latency" not in v["ids"]) is ok, name
        assert v["info"]["tf5_latency"]["touching_at_end"] is (name in ("touching", "exactly 0.05 N", "one row missing")), name
        assert (crit.tf5_latency(r, rows)["status"] == "PASS") is ok, name
    bad = [list(x) for x in touch]
    bad[len(bad) // 2][4] = "x"                                          # a row that cannot be read never helps
    assert fu is not None and "5.5 TF5-latency" in g4.judge_record(r, None, "smoke", lambda: bad)["ids"]


# ---- run level on a synthetic folder -------------------------------------------------------------------------------
def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _build_run(root: Path, tids=("s28145", "s28147")) -> tuple[Path, Path, Path]:
    """A two-record smoke run in root/repo: plans copied, tiny arrays, ledger, one start."""
    import numpy as np
    repo = root / "repo"
    man0 = json.loads((D10_RES / "MANIFEST.json").read_text())
    trials = [t for t in man0["trials"] if t["tid"] in tids]
    out = repo / "run" / "results"
    (out / "D10").mkdir(parents=True)
    arts = {}
    for t in trials:
        dst = repo / t["plan"]
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / t["plan"], dst)
        arts[t["plan"]] = _sha(dst)
    head = "a" * 40
    man = {"artifacts": arts, "commit": man0["commit"], "config": man0["config"], "gate": "G4", "mode": "smoke",
           "skipped_draws": [], "trials": trials, "frozen_paths": man0["frozen_paths"]}
    (out / "MANIFEST.json").write_text(json.dumps(man, indent=1))
    reg = {"mode": "smoke", "config": man0["config"], "skipped_draws": [],
           "trials": [{k: v for k, v in t.items() if k != "plan_sha256"} for t in trials]}
    tf = repo / "trials.json"
    tf.write_text(json.dumps(reg, indent=1))
    led = []
    for i, t in enumerate(trials):
        rec = _rec(t["tid"])
        rec["start_k"], rec["start_head"] = 1, head
        arrays = {}
        for name in ("trace", "signals"):
            ap = out / "D10" / f"{t['tid']}.{name}.npz"
            np.savez(ap, tr=np.arange(6.0 + i).reshape(-1, 1))
            arrays[name] = _sha(ap)
            rec["array_files"][name] = {"file": ap.name, "sha256": arrays[name]}
        rp = out / "D10" / f"{t['tid']}.json"
        rp.write_text(json.dumps(rec))
        led.append({"arrays": arrays, "exp": "D10", "reconciled": False, "sha256": _sha(rp), "start": 1,
                    "tid": t["tid"]})
    (out / "LEDGER.txt").write_text("".join(json.dumps(x) + "\n" for x in led))
    (out / "STARTS.txt").write_text(json.dumps({"k": 1, "head": head, "present": [], "reconciled": [],
                                                "orphans": []}) + "\n")
    return repo, out, tf


def _main(g4, args) -> int:
    """g4.main, then lift the write guard (an audit hook stays installed for the process; tests must write again)."""
    try:
        return g4.main(args)
    finally:
        sys.modules["verify_g1"].clear_write_guard()


def _run(g4, repo, out, tf, *extra):
    return _main(g4, ["--repo", str(repo), "--results", str(out), "--trials", str(tf), "--skip-git-check", *extra])


def _rewrite_record(out: Path, tid: str, fn) -> None:
    """Change a record and update its ledger line (a consistent tamper: integrity still holds)."""
    rp = out / "D10" / f"{tid}.json"
    rec = json.loads(rp.read_text())
    fn(rec)
    rp.write_text(json.dumps(rec))
    lines = [json.loads(x) for x in (out / "LEDGER.txt").read_text().splitlines()]
    for x in lines:
        if x["tid"] == tid:
            x["sha256"] = _sha(rp)
    (out / "LEDGER.txt").write_text("".join(json.dumps(x) + "\n" for x in lines))


@need_d10
def test_synthetic_run_passes_then_tampering(g4, tmp_path, capsys):
    repo, out, tf = _build_run(tmp_path)
    assert _run(g4, repo, out, tf) == 0
    o = capsys.readouterr().out
    assert "run-level checks (§5.6, §7.1, §7.3): OK" in o and "passes 1/2" in o and "NOT PASSED" in o
    assert "no-write check" in o and "OK, nothing changed" in o
    # an edited record (ledger SHA-256 mismatch)
    rp = out / "D10" / "s28145.json"
    good = rp.read_bytes()
    rp.write_bytes(good + b" ")
    assert _run(g4, repo, out, tf) == 1
    assert "record SHA-256 differs from the ledger" in capsys.readouterr().out
    rp.write_bytes(good)
    # a dropped ledger line
    led = (out / "LEDGER.txt").read_text()
    (out / "LEDGER.txt").write_text(led.splitlines(keepends=True)[1])
    assert _run(g4, repo, out, tf) == 1
    assert "record s28145 without a ledger line" in capsys.readouterr().out
    (out / "LEDGER.txt").write_text(led)
    # stray temporary file, then an unlogged file in _interrupted/
    tmpf = out / "D10" / ".s28145.json.tmp"
    tmpf.write_text("{}")
    assert _run(g4, repo, out, tf) == 1
    assert "temporary file at verdict time" in capsys.readouterr().out
    tmpf.unlink()
    (out / "_interrupted").mkdir()
    (out / "_interrupted" / "x.json.tmp").write_text("{}")
    assert _run(g4, repo, out, tf) == 1
    assert "unlogged file in _interrupted/" in capsys.readouterr().out
    shutil.rmtree(out / "_interrupted")
    assert _run(g4, repo, out, tf) == 0
    capsys.readouterr()


@need_d10
def test_changed_state_is_found_and_disagrees_with_criteria(g4, tmp_path, capsys):
    repo, out, tf = _build_run(tmp_path)
    claims = {"s28145": {"pass": True, "failures": [], "first_failing": None, "reason": None},
              "s28147": {"pass": False, "first_failing": "5.1 ops-recorded", "reason": "ROBOT_COLLISION",
                         "failures": ["[5.1 ops-recorded] x", "[5.3 contacts] x", "[5.3 A7d-drop] x",
                                      "[5.4 ops-completed] x", "[5.4 safe-stop] x", "[5.4 final-state] x"]}}
    cf = tmp_path / "crit.json"
    cf.write_text(json.dumps(claims))
    assert _run(g4, repo, out, tf, "--compare", str(cf)) == 0
    assert "2 of 2 tours agree" in capsys.readouterr().out
    _rewrite_record(out, "s28145", lambda r: r["final_observed_state"]["eo"].__setitem__(0, 1))
    assert _run(g4, repo, out, tf, "--compare", str(cf)) == 1
    o = capsys.readouterr().out
    assert "DISAGREE s28145" in o and "5.4 final-state" in o and "passes 0/2" in o


@need_d10
@pytest.mark.parametrize("tamper,msg", [
    (lambda r: r.__setitem__("pass", True), "carries a 'pass' key"),
    (lambda r: r.__setitem__("hold", "straddle"), "record hold"),
    (lambda r: r.__setitem__("fault", {"id": "TF1", "op": 5}), "record fault"),
    (lambda r: r["ops"].reverse(), "ops differ from the hashed plan"),
    (lambda r: r.__setitem__("manifest_commit", "b" * 40), "record manifest_commit"),
])
def test_record_metadata_binding(g4, tmp_path, capsys, tamper, msg):
    repo, out, tf = _build_run(tmp_path)
    _rewrite_record(out, "s28145", tamper)
    assert _run(g4, repo, out, tf) == 1
    assert msg in capsys.readouterr().out


@need_d10
def test_incomplete_and_failed_while_incomplete(g4, tmp_path, capsys):
    repo, out, tf = _build_run(tmp_path)
    for name in ("s28147.json", "s28147.trace.npz", "s28147.signals.npz"):
        (out / "D10" / name).unlink()
    lines = (out / "LEDGER.txt").read_text().splitlines(keepends=True)
    (out / "LEDGER.txt").write_text("".join(x for x in lines if "s28147" not in x))
    assert _run(g4, repo, out, tf) == 0
    assert "re-judged status: INCOMPLETE" in capsys.readouterr().out
    repo2, out2, tf2 = _build_run(tmp_path / "b")
    for name in ("s28145.json", "s28145.trace.npz", "s28145.signals.npz"):
        (out2 / "D10" / name).unlink()
    lines = (out2 / "LEDGER.txt").read_text().splitlines(keepends=True)
    (out2 / "LEDGER.txt").write_text("".join(x for x in lines if "s28145" not in x))
    assert _run(g4, repo2, out2, tf2) == 0
    assert "re-judged status: NOT PASSED" in capsys.readouterr().out      # P-192 NR1 a


@need_d10
def test_missing_inputs_exit_2(g4, tmp_path, capsys):
    repo, out, tf = _build_run(tmp_path)
    assert _main(g4, ["--repo", str(repo), "--results", str(out), "--trials", str(tmp_path / "nope.json"),
                      "--skip-git-check"]) == 2
    plan = next((repo / "experiments").rglob("seq_528145.json"))
    plan.unlink()
    assert _run(g4, repo, out, tf) == 2
    assert "INPUTS MISSING" in capsys.readouterr().out


@need_d10
def test_git_check_on_a_throwaway_repository(g4, tmp_path, capsys):
    if shutil.which("git") is None:
        pytest.skip("git not available")
    repo, out, tf = _build_run(tmp_path)
    g = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    subprocess.run(g + ["init", "-q"], check=True)
    subprocess.run(g + ["add", "-A"], check=True)
    subprocess.run(g + ["commit", "-q", "-m", "fixture"], check=True)
    args = ["--repo", str(repo), "--results", str(out), "--trials", str(tf)]
    assert _main(g4, args) == 0
    o = capsys.readouterr().out
    assert "not tracked 0; uncommitted or untracked 0" in o
    (out / "STARTS.txt").write_text((out / "STARTS.txt").read_text() + "\n")
    assert _main(g4, args) == 1
    assert "inputs differ from the committed records" in capsys.readouterr().out


# ---- review findings F1-F3 (REVIEW_09_PART_D.md, branch g4-partd-review), fixed from the pre-registration text --------
def test_every_criterion_id_has_an_appendix_a_reason(g4):
    """F1: no criterion id this tool emits may fall through Appendix A ("UNMAPPED"); "5.4 missed-detections" (P-195:
    also the silent-rule carry audits, which P-197 (2) keeps in category OTHER) is OTHER."""
    for c in g4.CRITERIA_ORDER:
        assert g4.failure_reason([c])[1] not in (None, "UNMAPPED"), c
    assert g4.failure_reason(["5.4 missed-detections", "5.4 sequence"]) == ("5.4 missed-detections", "OTHER")
    assert g4.failure_reason(["5.4 missed-detections", "5.4 residual-end"]) == ("5.4 missed-detections", "OTHER")


@need_d10
def test_f1_unstopped_clean_tour_with_a_missed_detection(g4):
    r = copy.deepcopy(_rec("s28145"))
    r["missed_detections"] = [{"op": 3, "why": "carry audit failed, rule silent"}]
    j = g4.judge_record(r, _trial("s28145"), "smoke")
    assert j["ids"] == ["5.4 missed-detections"] and (j["first"], j["reason"]) == ("5.4 missed-detections", "OTHER")


def _stop_op(r: dict) -> int:
    return r["safe_stop"]["op"]


@need_d10
def test_f2_stopped_clean_tour_ops_completed_must_equal_the_stopped_op(g4):
    """F2: §5.1 'the record shows an online stop': the operations recorded as completed end at the stopped op. A
    mismatch is its own 5.1 ops-recorded failure, separate from the SAFE_STOP failure (whose message starts with
    'SAFE_STOP ', the stop consequence a later reason rule may skip)."""
    r = copy.deepcopy(_rec("s28148"))
    assert r["ops_completed"] == _stop_op(r)
    j = g4.judge_record(r, _trial("s28148"), "smoke")
    assert not [m for c, m in j["failures"] if c == "5.1 ops-recorded" and not m.startswith("SAFE_STOP ")]
    for d in (-1, 1):
        r2 = copy.deepcopy(r)
        r2["ops_completed"] = r["ops_completed"] + d
        j = g4.judge_record(r2, _trial("s28148"), "smoke")
        extra = [m for c, m in j["failures"] if c == "5.1 ops-recorded" and not m.startswith("SAFE_STOP ")]
        assert any(f"!= stopped op {_stop_op(r)}" in m for m in extra), j["failures"]


@need_d10
@pytest.mark.parametrize("reason", ["something new", "A7d: drop suspected", "A2/I1 failed (A empty)", "jam_stop"])
def test_f3_fault_tour_stop_at_the_fault_op_is_judged_by_s1_not_ops_recorded(g4, reason):
    """F3: §5.1 'an online stop that the fault rules allow' is a stop at the fault op of a TF2-TF5 tour; whether its
    rule is the expected one is S1's question (§4.1: an "A2/I1 failed (A empty)" stop at the fault op fails S1; the
    carry stops, never at a fault op, fail 5.1 ops-recorded and S1)."""
    r = copy.deepcopy(_rec("s28148"))
    op = _stop_op(r)
    r["fault"] = {"id": "TF2", "op": op, "op_kind": "b_receive"}
    r["safe_stop"]["reason"] = reason
    r["safe_stop"]["state"] = g4.stop_label(reason) or "UNKNOWN"
    j = g4.judge_record(r, None, "smoke")
    assert "5.1 ops-recorded" not in j["ids"] and "5.5 S1" in j["ids"], j["failures"]
    r2 = copy.deepcopy(r)
    r2["safe_stop"]["op"] = op - 1                                  # a stop elsewhere: not allowed by the fault rules
    r2["ops_completed"] = op - 1
    assert "5.1 ops-recorded" in g4.judge_record(r2, None, "smoke")["ids"]
    r3 = copy.deepcopy(r)
    r3["ops_completed"] = op - 1                                    # stop at the fault op, completed ops disagree
    assert "5.1 ops-recorded" in g4.judge_record(r3, None, "smoke")["ids"]


@need_d10
def test_f3_fault_record_must_state_the_fault_op_kind(g4):
    """F3: §5.5 fault definition: the record states the kind of the faulted op (record format "fault": {id, op,
    op_kind}); a record without it is NOT_CHECKABLE, which fails, as every absent field here."""
    r = copy.deepcopy(_rec("s28148"))
    r["fault"] = {"id": "TF2", "op": _stop_op(r)}
    j = g4.judge_record(r, None, "smoke")
    assert any(c == "5.5 fault-definition" and "op_kind" in m for c, m in j["failures"]), j["failures"]


# ---- pre-freeze comparison with criteria.py (VERIFY_G4_FIXES.md): criterion ids and the within-section order ---------
@need_d10
@pytest.mark.parametrize("tamper,cid,not_cid", [
    (lambda r: r["magnets"].__setitem__("near_perpendicular", 1), "5.1 magnet-validity", "5.1 magnets"),
    (lambda r: r["magnets"].__setitem__("max_near_tilt_deg", 5.5), "5.1 magnet-validity", "5.1 magnets"),
    (lambda r: r["t0"]["start_contacts"].__setitem__("robot_table", 1), "5.1 start-contacts", "5.1 pre-t0"),
    (lambda r: r["t0"]["start_contacts"].__setitem__("pen_cubie", 0.6), "5.1 start-contacts", "5.1 pre-t0"),
    (lambda r: r["t0"].pop("start_contacts"), "5.1 start-contacts", "5.1 pre-t0"),
])
def test_section_5_1_names_the_pair_geometry_and_the_start_contacts(g4, tamper, cid, not_cid):
    """§5.1 text: the magnets bullet's pair-geometry clause (largest near-pair tilt, no near-perpendicular pair) and 'the
    start contacts' (named apart from 'the pre-t0 checks') have their own ids, in the §5.x order."""
    r = copy.deepcopy(_rec("s28145"))
    tamper(r)
    j = g4.judge_record(r, _trial("s28145"), "smoke")
    assert cid in j["ids"] and not_cid not in j["ids"], j["failures"]
    assert g4.failure_reason([cid]) == (cid, "OTHER")
    order = list(g4.CRITERIA_ORDER)
    assert order.index("5.1 magnets") < order.index("5.1 magnet-validity") < order.index("5.1 t0-solved")
    assert order.index("5.1 pre-t0") < order.index("5.1 start-contacts") < order.index("5.1 ops-recorded")


@need_d10
def test_drive_impulse_as_g2_not_judged_on_a_jam_stopped_turn(g4):
    """§5.2 'Causality; drive impulse sign | as G2': G2's verdict rule (E8_scored_g2/analyze.py) requires a positive
    drive impulse unless jam_stop fired on that turn; the jam itself fails 5.2 guard in a clean tour."""
    r = copy.deepcopy(_rec("s28145"))
    m = r["turn_logs"]["t2"]["move"]
    m["drive_impulse_Nms"], m["jam_stop"] = 0.0, {"t": 1.0}
    ids = g4.judge_record(r, _trial("s28145"), "smoke")["ids"]
    assert "5.2 drive" not in ids and "5.2 guard" in ids, ids
    m["jam_stop"] = None
    assert "5.2 drive" in g4.judge_record(r, _trial("s28145"), "smoke")["ids"]


def _mine(g4, ids):
    first, reason = g4.failure_reason(ids)
    return {"pass": not ids, "ids": ids, "first": first, "reason": reason}


def _theirs(failures, first, reason):
    return {"pass": not failures, "failures": failures, "first_failing": first, "reason": reason}


def test_compare_within_section_order_of_criteria_before_rm2(g4):
    """Before patch 05 (RM-2) criteria.py takes, within the first failing section, the first id of its own failure list
    (Appendix A FACT; patch 05's PREREG note); this tool takes the §5.x text order. With order rule 'list' (a
    criteria.py without CRITERION_ORDER) a first failing criterion that differs only so is accepted and noted, its
    reason checked through this tool's Appendix A rows; with 'text' it is a disagreement."""
    mine = {"t": _mine(g4, ["5.2 state", "5.2 core-slip"])}
    theirs = {"t": _theirs(["[5.2 core-slip] t1 R: 1.2 mm", "[5.2 state] t1 R: x"], "5.2 core-slip", "CONTACT_SLIP")}
    row = g4.compare(mine, theirs, True, order_rule="list")[0]
    assert row["agree"] and row["notes"] and "within-section order" in row["notes"][0], row
    row = g4.compare(mine, theirs, True, order_rule="text")[0]
    assert not row["agree"] and any(d.startswith("first failing") for d in row["diffs"])
    assert not g4.compare(mine, theirs, True)[0]["agree"]                        # default: strict
    bad = {"t": _theirs(["[5.2 state] t1", "[5.2 core-slip] t1"], "5.2 core-slip", "CONTACT_SLIP")}
    assert not g4.compare(mine, bad, True, order_rule="list")[0]["agree"]         # not the first of its own list
    wrong_reason = {"t": _theirs(["[5.2 core-slip] t1", "[5.2 state] t1"], "5.2 core-slip", "OTHER")}
    assert not g4.compare(mine, wrong_reason, True, order_rule="list")[0]["agree"]
    other_section = {"t": _theirs(["[5.3 support] x", "[5.2 state] t1", "[5.2 core-slip] t1"], "5.3 support",
                                  "HANDOFF_FAILURE")}
    assert not g4.compare(mine, other_section, True, order_rule="list")[0]["agree"]


def test_compare_tf1_s6_restatement_first_failing(g4):
    mine = {"t": _mine(g4, ["5.5 S6"])}
    theirs = {"t": _theirs(["[5.5 S6 / 5.4 final-state] x"], "5.5 S6 / 5.4 final-state", "OTHER")}
    assert g4.compare(mine, theirs, True, order_rule="text")[0]["agree"]


def test_criteria_order_rule_read_as_text(g4, tmp_path):
    p = tmp_path / "experiments" / "E9_scored_g4"
    p.mkdir(parents=True)
    assert g4.criteria_order_rule(tmp_path) == "text"                            # absent: strict
    (p / "criteria.py").write_text("def first_failing_criterion(failures):\n    pass\n")
    assert g4.criteria_order_rule(tmp_path) == "list"
    (p / "criteria.py").write_text("CRITERION_ORDER = (\n    '5.1 harness',\n)\n")
    assert g4.criteria_order_rule(tmp_path) == "text"


# ---- the committed D10 pilot records ---------------------------------------------------------------------------------
@need_d10
def test_real_d10_rejudge(g4, capsys):
    snap = g4.snapshot(D10_RES)
    code = _main(g4, ["--skip-git-check"])
    o = capsys.readouterr().out
    assert g4.snapshot_changes(snap, g4.snapshot(D10_RES)) == []
    assert code == 0, o
    assert "run-level checks (§5.6, §7.1, §7.3): OK" in o
    assert "passes 2/6" in o and "never a G4 verdict" in o
    assert "6 of 6 tours agree (pass, reason)" in o
    for tid in ("s28145", "s28146"):
        assert f"  {tid} " in o and next(x for x in o.splitlines() if x.startswith(f"  {tid} ")).count("PASS") == 1
    for tid in ("s28147", "s28148", "s28149", "s28150"):
        assert "first 5.1 ops-recorded -> OTHER" in next(x for x in o.splitlines() if x.startswith(f"  {tid} "))
    want = {"s28147": "5.3 contacts -> ROBOT_COLLISION", "s28148": "5.3 A7d-drop -> HANDOFF_FAILURE",
            "s28149": "5.3 support -> HANDOFF_FAILURE", "s28150": "5.3 A7d-drop -> HANDOFF_FAILURE"}
    for tid, w in want.items():                                  # P-202 (2): stopped clean tours name their cause
        assert f"reason (stopped clean tour, P-202 (2)) {w}" in next(x for x in o.splitlines()
                                                                    if x.startswith(f"  {tid} "))
    assert "kill-and-resume evidence: 2 starts; orphans moved to _interrupted/ and logged: 1; reconciled ledger " \
           "lines: 1" in o


def test_stopped_clean_tour_reason_p202(g4):
    """Appendix A as amended by P-202 (2) (docs/G4_REASON_MAPPING_PROPOSAL.md), the same rule as criteria.reason_detail."""
    ss = {"op": 7, "reason": "A7d: drop suspected"}
    F = g4.Fails()
    for c, m in (("5.1 ops-recorded", f"SAFE_STOP {ss} in a clean tour (no fault rule allows it)"),
                 ("5.3 A7d-drop", "x"), ("5.4 ops-completed", "x"), ("5.4 safe-stop", "x"), ("5.4 final-state", "x")):
        F.add(c, m)
    assert g4.stopped_tour_reason("clean", F, {"safe_stop": ss})[:2] == ("5.3 A7d-drop", "HANDOFF_FAILURE")
    assert g4.stopped_tour_reason("TF1", F, {"safe_stop": ss}) is None                # fault tours unchanged
    assert g4.stopped_tour_reason("clean", F, {"safe_stop": None}) is None
    F.add("5.1 ops-recorded", "op 3 (turn t1) completed but its turn log is missing")   # not the stop's own: stays
    assert g4.stopped_tour_reason("clean", F, {"safe_stop": ss})[:2] == ("5.1 ops-recorded", "OTHER")
    for stop, want in (("jam_stop+R2", "EXCESS_FORCE"), ("R2", "HANDOFF_FAILURE"), ("carry loss suspected",
                       "HANDOFF_FAILURE"), ("carry/transit start discontinuity", "HANDOFF_FAILURE"),
                       ("A2/I1 failed (A empty)", "HANDOFF_FAILURE")):
        G = g4.Fails()
        G.add("5.1 ops-recorded", "SAFE_STOP {...} in a clean tour (no fault rule allows it)")
        G.add("5.4 safe-stop", "x")
        assert g4.stopped_tour_reason("clean", G, {"safe_stop": {"reason": stop}})[1:2] == (want,), stop
    G = g4.Fails()
    G.add("5.4 safe-stop", "x")
    assert g4.stopped_tour_reason("clean", G, {"safe_stop": {"reason": "new rule"}}) is None   # unregistered: as before


def test_stopped_clean_tour_reason_part_d(g4):
    """Part D (P-204 (3), docs/G4_REASON_MAPPING_PROPOSAL.md RM-5), the same rule as criteria.reason_detail: a jam stop
    names EXCESS_FORCE even when other failures remain (unless a 5.1 failure other than the stop's own remains); an
    unregistered stop keeps the first failing criterion's reason (OTHER) even when other failures remain."""
    def fails(stop_extra):
        F = g4.Fails()
        F.add("5.1 ops-recorded", "SAFE_STOP {...} in a clean tour (no fault rule allows it)")
        for c in stop_extra:
            F.add(c, "x")
        for c in ("5.4 ops-completed", "5.4 safe-stop", "5.4 final-state"):
            F.add(c, "x")
        return F
    for stop in ("jam_stop", "jam_stop+R2"):
        for extra in (["5.3 A7d-drop"], ["5.2 core-rot", "5.3 contacts"], ["5.2 guard"]):
            st = g4.stopped_tour_reason("clean", fails(extra), {"safe_stop": {"reason": stop}})
            assert st[:2] == (None, "EXCESS_FORCE") and "jam_stop" in st[2], (stop, extra, st)
        st = g4.stopped_tour_reason("clean", fails(["5.1 numerical", "5.2 guard"]), {"safe_stop": {"reason": stop}})
        assert st[:2] == ("5.1 numerical", "SIM_NUMERICAL_ERROR"), st
    for extra in (["5.3 A7d-drop"], ["5.2 guard", "5.3 contacts"]):
        assert g4.stopped_tour_reason("clean", fails(extra), {"safe_stop": {"reason": "something new"}}) is None
    assert g4.stopped_tour_reason("clean", fails(["5.3 A7d-drop"]), {"safe_stop": {"reason": "R2"}})[:2] == (
        "5.3 A7d-drop", "HANDOFF_FAILURE")                                       # other registered rules: part A


@need_d10
def test_part_d_g6_stop_rule_cases_on_d10_s28148(g4):
    """G6's ten stop-rule cases (experiments/D49_g6_offline/test_d49_reasons.py test_stop_rule_labels, g6-offline-tools
    7fdc198): D10 s28148 with its safe_stop.reason replaced; G6's primary reason per case (g6_reasons.py M6a-M6f, M6z)."""
    cases = (("A7d: drop suspected", "HANDOFF_FAILURE"), ("A2/I1 failed", "HANDOFF_FAILURE"),
             ("A2/I1 failed (A separated)", "HANDOFF_FAILURE"), ("A2/I1 failed (A empty)", "HANDOFF_FAILURE"),
             ("carry loss suspected", "HANDOFF_FAILURE"), ("carry/transit start discontinuity", "HANDOFF_FAILURE"),
             ("jam_stop", "EXCESS_FORCE"), ("jam_stop+R2", "EXCESS_FORCE"), ("R2", "HANDOFF_FAILURE"),
             ("something new", "OTHER"))
    got = {}
    for stop, _want in cases:
        rec = _rec("s28148")
        rec["safe_stop"]["reason"] = stop
        j = g4.judge_record(rec, _trial("s28148"), "smoke")
        got[stop] = (j["pass"], j["first"], j["reason"])
    assert got == {stop: (False, "5.1 ops-recorded", want) for stop, want in cases}, got


def test_p211_hold_scope_is_checked_independently_in_scored_runs(g4):
    """scored_c1 readiness (2026-12-22): a scored manifest with a straddle trial was re-judged PASS (run level OK)
    because the hold scope was left to scored_list.py; P-211 (a) makes c1 the scope of every scored trial."""
    c1 = {"exp": "G4-1", "tid": "s33000", "hold": "c1"}
    st = {"exp": "G4-1", "tid": "s33001", "hold": "straddle"}
    assert g4.SCOPE_HOLDS == ("c1",)
    assert g4.hold_scope_problems([c1, dict(c1, tid="s33002")], "scored") == []
    [msg] = g4.hold_scope_problems([c1, st], "scored")
    assert "P-211 (a)" in msg and "G4-1/s33001 hold 'straddle'" in msg and "s33000" not in msg
    assert g4.hold_scope_problems([c1, st], "smoke") == []                  # smoke runs (PR2 had straddle): no rule
    assert len(g4.hold_scope_problems([dict(st, tid=f"s{i}") for i in range(12)], "scored")[0].split(", ")) == 10
    src = (REPO / "tools" / "verify_g4.py").read_text(encoding="utf-8")
    assert "inv += hold_scope_problems(man.get(\"trials\") or [], man.get(\"mode\"))" in src
