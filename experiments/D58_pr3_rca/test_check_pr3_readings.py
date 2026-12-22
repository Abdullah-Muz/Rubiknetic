"""Tests of check_pr3_readings.py: (1) the guard (G1-G4) refuses PR3 records without --pr3-results-exist and
without PILOT_DONE; (2) classifications and readings on synthetic records in tmp_path; (3) calibration on the PR2
records (committed on main at c1a0584; skipped if absent): the three PR2 core-rotation failures, the drift failure
and the k7 A2 stop read as D51's revised RCA reads them. No PR3 record, no simulation. Run (WSL, repo root):

  python -B -m pytest -p no:cacheprovider -o addopts="" -q experiments/D58_pr3_rca/test_check_pr3_readings.py
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import importlib.util  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
_spec = importlib.util.spec_from_file_location("check_pr3_readings", HERE / "check_pr3_readings.py")
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)

PR2_DIR = REPO / "experiments/E9_scored_g4/pilot_r2/run/results/PR2"
PR2_TRIALS = [f"s{s}" for s in range(28151, 28161)]


# ---------------------------------------------------------------- synthetic records
def expm(v_deg):
    v = np.radians(np.asarray(v_deg, float))
    a = np.linalg.norm(v)
    if a == 0:
        return np.eye(3)
    k = v / a
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def pose(R):
    return {"A": {"R": R.tolist()}, "B": {"R": R.tolist()}}


def make_turn(tag, face, r0, w, drift=0.2, core=None):
    """A turn with pre-turn residual r0 and core rotation w (deg vectors, A's frame)."""
    R0 = expm(r0)
    R1 = expm(w) @ R0
    core = float(np.linalg.norm(w)) if core is None else core
    mv = {"core_rot_deg": core, "nontarget_drift_deg": drift,
          "ok_core_rot": core <= 2.0, "ok_drift": drift <= 1.0, "ok_turn_error": True}
    mv["ok_all"] = mv["ok_core_rot"] and mv["ok_drift"]
    return tag, {"face": face, "move": mv}, {f"TA_{tag}": pose(R0), f"TURN_{tag}": pose(R1)}


def write_set(d: Path, trials: dict, *, experiment="SYN", seed_base=None, hold="c1"):
    """trials: tid -> dict(turns=[(tag, face, side, r0, w, drift, core)], a2=[...], safe_stop=..., extra=...)."""
    d.mkdir(parents=True, exist_ok=True)
    plans = d.parent / "plans"
    plans.mkdir(exist_ok=True)
    for tid, spec in trials.items():
        tl, pe, ops = {}, {}, []
        for (tag, face, side, r0, w, drift, core) in spec.get("turns", []):
            t, log, poses = make_turn(tag, face, r0, w, drift, core)
            tl[t] = log
            pe.update(poses)
            ops.append({"op": "turn", "move": face, "side": side})
        decisions = []
        for (k, ap, misz) in spec.get("a2", []):
            kk = k.split("#")[0]
            pe[f"H1_{kk}"] = {"A": {"R": np.eye(3).tolist()}, "B": {"R": expm([0, 0, misz]).tolist()}}
            decisions.append({"rule": "A2", "phase": f"H2_{k}", "aperture_end_mm": ap, "band": [54.68, 56.18],
                              "ok": 54.68 <= ap <= 56.18})
        plan = {"ops": ops}
        pp = plans / f"{tid}.json"
        pp.write_text(json.dumps(plan))
        rec = {"trial_id": tid, "experiment": experiment, "seed": int(tid[1:]), "hold": spec.get("hold", hold),
               "plan": str(pp), "turn_logs": tl, "phase_end_core_pose": pe, "online_decisions": decisions,
               "safe_stop": spec.get("safe_stop"), "ops": ["x"] * spec.get("n_ops", 10),
               "ops_completed": spec.get("ops_completed", spec.get("n_ops", 10)),
               "state_matches_expected": True, "state_valid_after": True, "numerical_failures": [],
               "audit_violations": [], "void": False, "failure_reason": None}
        rec.update(spec.get("extra", {}))
        (d / f"{tid}.json").write_text(json.dumps(rec))
    return d


def run(d, trials, **kw):
    kw.setdefault("flag", False)
    kw.setdefault("pilot_done", d / "NO_PILOT_DONE")
    kw.setdefault("plan_root", None)
    kw.setdefault("expect_hold", "c1")
    kw.setdefault("label", "SYN")
    return C.evaluate(d, trials, **kw)


QUIET = [("t1", "U", "+x", [0, 0.2, 0], [0, 0, 0.5], 0.2, None)]


# ---------------------------------------------------------------- (1) guard
def test_g1_refuses_pr3_path_before_opening(tmp_path):
    d = tmp_path / "pilot_r3" / "run" / "results" / "PR3"          # does not exist: nothing can be opened
    with pytest.raises(C.Refused, match="G1"):
        run(d, ["s29001"])


def test_g1_refuses_pr3_trial_ids_before_opening(tmp_path):
    with pytest.raises(C.Refused, match="G1"):
        run(tmp_path / "nowhere", ["s28163"])


def test_g1_default_records_and_trials_are_refused(tmp_path):
    assert C.path_is_pr3(Path(C.DEFAULT_RECORDS)) and C.trials_are_pr3(C.parse_trials(None))
    rc = C.main(["--pilot-done", str(tmp_path / "none")])
    assert rc == 2


def test_g2_refuses_pr3_record_in_a_neutral_folder(tmp_path):
    d = write_set(tmp_path / "recs", {"s29001": {"turns": QUIET}}, experiment="PR3")
    with pytest.raises(C.Refused, match="G2"):
        run(d, ["s29001"])


def test_g3_flag_needs_pilot_done(tmp_path):
    d = write_set(tmp_path / "PR3", {"s28163": {"turns": QUIET}}, experiment="PR3")
    with pytest.raises(C.Refused, match="G3"):
        run(d, ["s28163"], flag=True, pilot_done=tmp_path / "PILOT_DONE")
    (tmp_path / "PILOT_DONE").write_text("done\n")
    res = run(d, ["s28163"], flag=True, pilot_done=tmp_path / "PILOT_DONE")
    assert res["is_pr3_set"] and res["set_reading"]["reading"] == "NO_FAILURE_EVENT_IN_RECORDS"


def test_main_refusal_exit_code_and_output_guard(tmp_path):
    d = write_set(tmp_path / "recs", {"s29001": {"turns": QUIET}})
    assert C.main(["--records", str(tmp_path / "PR3"), "--trials", "s29001"]) == 2
    bad = tmp_path / "pilot_r3" / "x.json"
    assert C.main(["--records", str(d), "--trials", "s29001", "--out", str(bad)]) == 2
    ok = tmp_path / "out.json"
    assert C.main(["--records", str(d), "--trials", "s29001", "--out", str(ok)]) == 0
    assert C.main(["--records", str(d), "--trials", "s29001", "--out", str(ok)]) == 2      # existing output


# ---------------------------------------------------------------- (2) synthetic classifications
def test_c1_overshoot_on_x_half_turn(tmp_path):
    # offset +1.1 deg about A's pad normal, rotated -2.3 deg about it: past square (t8-like)
    d = write_set(tmp_path / "recs", {"s29001": {"turns": [("t2", "R2", "+x", [0, 1.1, 0], [0, -2.3, 0], 0.3,
                                                             None)]}})
    res = run(d, ["s29001"])
    e = [x for x in res["events"] if x["kind"] == "TURN_CORE"][0]
    assert e["reading"] == "C1" and e["detail"]["overshoot"] is True
    assert e["detail"]["a_par_deg"] == pytest.approx(1.1, abs=1e-3)
    assert "t10_line_consistent" in e["detail"]
    assert res["set_reading"]["reading"] == "EXPLAINED_BY_PR2_MECHANISMS"
    assert res["population"]["P3_T4_failures_have_offset"]["outcome"] == "HELD"


def test_c5_y_half_turn_across_square(tmp_path):
    # small offset about x; 2.2 deg rotation about y (perpendicular to -r0)
    d = write_set(tmp_path / "recs", {"s29001": {"turns": [("t2", "D2", "+y", [0.3, 0, 0], [0, 2.2, 0], 0.4,
                                                             None)]}})
    e = run(d, ["s29001"])["events"][0]
    assert e["reading"] == "C5" and e["detail"]["perp_deg"] >= 1.0


def test_c1_plus_c5(tmp_path):
    # t18-like: 1.5 deg offset about z, rotation with a back-to-square part and a perpendicular part
    d = write_set(tmp_path / "recs", {"s29001": {"turns": [("t2", "D2", "-y", [0, 0, 1.5], [0, -1.4, -1.6],
                                                             0.5, None)]}})
    e = run(d, ["s29001"])["events"][0]
    assert e["reading"] == "C1+C5"


def test_unexplained_turn_and_drift_without_core(tmp_path):
    d = write_set(tmp_path / "recs", {
        "s29001": {"turns": [("t2", "U", "+x", [0, 0, 0], [0, 0, 2.2], 0.3, None)]},        # no offset: NONE
        "s29002": {"turns": [("t2", "U", "+x", [0, 0.1, 0], [0, 0, 0.6], 1.2, None)]}})     # drift, core 0.6
    res = run(d, ["s29001", "s29002"])
    reads = {(e["trial"], e["kind"]): e["reading"] for e in res["events"]}
    assert reads[("s29001", "TURN_CORE")] == "NONE"
    assert reads[("s29002", "TURN_DRIFT")] == "DRIFT_WITHOUT_CORE"
    assert res["set_reading"]["reading"] == "NOT_EXPLAINED_BY_PR2_MECHANISMS"
    assert res["population"]["P3_T4_failures_have_offset"]["outcome"] == "FALSIFIED"


@pytest.mark.parametrize("ap,misz,label", [(56.30, 3.0, "A2_WIDE_OFFSET"), (56.30, 0.5, "A2_WIDE_BASELINE"),
                                           (4.37, 0.0, "A2_EMPTY"), (54.50, 0.0, "A2_NARROW")])
def test_a2_safe_stop_readings(tmp_path, ap, misz, label):
    d = write_set(tmp_path / "recs", {"s29001": {"turns": QUIET, "a2": [("1", 55.1, 1.0), ("2", ap, misz)],
                                                 "safe_stop": {"k": 2, "op": 5, "reason": "A2/I1 failed",
                                                               "state": "KNOWN"}, "ops_completed": 5}})
    res = run(d, ["s29001"])
    e = [x for x in res["events"] if x["kind"] == "SAFE_STOP_A2I1"][0]
    assert e["reading"] == label
    assert res["population"]["P2_no_A2I1_safe_stop"]["outcome"] == "FALSIFIED"
    assert not any(x["kind"] == "INCOMPLETE_WITHOUT_STOP" for x in res["events"])


def test_i1_only_and_other_stop_and_incomplete(tmp_path):
    d = write_set(tmp_path / "recs", {
        "s29001": {"turns": QUIET, "a2": [("1", 55.1, 1.0)],
                   "safe_stop": {"k": 1, "op": 2, "reason": "A2/I1 failed"}, "ops_completed": 2},
        "s29002": {"turns": QUIET, "safe_stop": {"k": 3, "op": 4, "reason": "jam_stop"}, "ops_completed": 4},
        "s29003": {"turns": QUIET, "ops_completed": 6}})
    res = run(d, ["s29001", "s29002", "s29003"])
    reads = {(e["trial"], e["kind"]): e["reading"] for e in res["events"]}
    assert reads[("s29001", "SAFE_STOP_A2I1")] == "I1_ONLY"
    assert reads[("s29002", "SAFE_STOP_OTHER")] == "OUTSIDE_PR2_MECHANISMS"
    assert reads[("s29003", "INCOMPLETE_WITHOUT_STOP")] == "OUTSIDE_PR2_MECHANISMS"


def test_hold_mismatch_and_missing_record_are_not_decidable(tmp_path):
    d = write_set(tmp_path / "recs", {"s29001": {"turns": QUIET, "hold": "straddle"}})
    res = run(d, ["s29001", "s29002"])
    sr = res["set_reading"]
    assert sr["reading"] == "NOT_DECIDABLE_FROM_RECORDS" and sr["missing_records"] == ["s29002"]
    assert sr["hold_issues"]


def test_flag_mismatch_is_reported(tmp_path):
    d = write_set(tmp_path / "recs", {"s29001": {"turns": [("t2", "U", "+x", [0, 0, 0], [0, 0, 0.5], 0.2, 2.5)]}})
    rec = json.loads((d / "s29001.json").read_text())
    rec["turn_logs"]["t2"]["move"]["ok_core_rot"] = True                      # flag says ok, value says > 2.0
    (d / "s29001.json").write_text(json.dumps(rec))
    kinds = [e["kind"] for e in run(d, ["s29001"])["events"]]
    assert "FLAG_MISMATCH" in kinds and "TURN_CORE" in kinds


def test_population_p1_p4_p5_p6_p7(tmp_path):
    rng = np.random.default_rng(1)
    turns = []
    for i in range(16):
        y0 = float(rng.uniform(-1.2, 1.2))
        z0 = float(rng.uniform(-1.0, 1.0))
        side, face = [("+x", "R2"), ("+x", "R'"), ("+y", "D2"), ("+x", "U")][i % 4]
        if face == "R2":
            w = [0, -0.55 - 1.53 * y0, -0.25 * z0]
        elif face == "R'":
            w = [0, -1.0 * y0, -0.25 * z0]
        elif face == "D2":
            w = [0.3, 1.0, -0.25 * z0]
        else:
            w = [0.05, 0.05, -0.25 * z0]
        turns.append((f"t{i}", face, side, [0.05, y0, z0], w, 0.2, float(np.linalg.norm(w)) if face != "R'"
                      else abs(y0) + 0.1))
    a2 = [(str(k), 55.10 + 0.02 * k, 1.0) for k in range(1, 12)]
    d = write_set(tmp_path / "recs", {"s29001": {"turns": turns, "a2": a2}})
    pop = run(d, ["s29001"])["population"]
    assert pop["P1_c1_closures_le_55p90"]["outcome"] == "HELD"
    assert pop["P5_T6_offset_persistence"]["outcome"] == "HELD"
    assert pop["P6_T5b_plus_x_prime_offset"]["outcome"] == "HELD"
    assert pop["P4_T5a_y_half_vs_quarter"]["outcome"] == "HELD"
    assert pop["P7_T10_plus_x_half_line"]["outcome"] == "UNDECIDABLE"        # 4 +x half turns < 5
    a2.append(("12", 55.95, 1.0))
    d2 = write_set(tmp_path / "recs2", {"s29001": {"turns": turns, "a2": a2}})
    assert run(d2, ["s29001"])["population"]["P1_c1_closures_le_55p90"]["outcome"] == "FALSIFIED"


# ---------------------------------------------------------------- (3) PR2 calibration (records on main, c1a0584)
@pytest.mark.skipif(not (PR2_DIR / "s28151.json").exists(), reason="PR2 records not present")
def test_pr2_calibration():
    res = C.evaluate(PR2_DIR, PR2_TRIALS, flag=False, pilot_done=PR2_DIR / "none", plan_root=REPO,
                     expect_hold="any", label="PR2")
    assert not res["is_pr3_set"]
    reads = {(e["trial"], e.get("turn"), e["kind"]): e["reading"] for e in res["events"]}
    assert reads == {("s28151", "t18", "TURN_CORE"): "C1+C5", ("s28151", "t18", "TURN_DRIFT"): "DRIFT_WITH_CORE",
                     ("s28153", "t2", "TURN_CORE"): "C1", ("s28153", None, "SAFE_STOP_A2I1"): "A2_WIDE_OFFSET",
                     ("s28157", "t8", "TURN_CORE"): "C1"}
    t8 = [e for e in res["events"] if e["trial"] == "s28157"][0]["detail"]
    assert t8["a_par_deg"] == pytest.approx(1.037, abs=2e-3)                 # T4's 1.037 (addendum T10 §2.3)
    assert t8["overshoot"] and t8["t10_line_consistent"]
    pop = res["population"]
    assert pop["P1_c1_closures_le_55p90"]["observed_max_mm"] == pytest.approx(55.540, abs=1e-3)
    assert {k: v["outcome"] for k, v in pop.items()} == {
        "P1_c1_closures_le_55p90": "HELD", "P2_no_A2I1_safe_stop": "FALSIFIED",
        "P3_T4_failures_have_offset": "HELD", "P4_T5a_y_half_vs_quarter": "HELD",
        "P5_T6_offset_persistence": "HELD", "P6_T5b_plus_x_prime_offset": "HELD",
        "P7_T10_plus_x_half_line": "HELD"}
    assert res["set_reading"]["reading"] == "EXPLAINED_BY_PR2_MECHANISMS"
    assert all(p["sha256_matches_record"] for p in res["plans"].values())


@pytest.mark.skipif(not (PR2_DIR / "s28151.json").exists(), reason="PR2 records not present")
def test_residual_equals_d51_on_pr2_records():
    spec = importlib.util.spec_from_file_location("d51_closure_pose", REPO / "experiments/D51_pr2_rca/closure_pose.py")
    D = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(D)
    n = 0
    for tid in ("s28151", "s28157"):
        rec = json.loads((PR2_DIR / f"{tid}.json").read_text(encoding="utf-8"))
        for ph in rec["phase_end_core_pose"].values():
            for fr in ("A", "B"):
                R = np.array(ph[fr]["R"])
                assert np.allclose(C.residual(R), D.residual(R), atol=1e-9)
                n += 1
    assert n > 200


def test_residual_of_exact_synthetic_rotation():
    assert np.allclose(C.residual(expm([0, 1.1, 0])), [0, 1.1, 0], atol=1e-6)


@pytest.mark.skipif(not (PR2_DIR / "s28151.json").exists(), reason="PR2 records not present")
def test_pr2_c1_tours_under_expect_hold_c1_are_flagged():
    res = C.evaluate(PR2_DIR, ["s28151"], flag=False, pilot_done=PR2_DIR / "none", plan_root=REPO,
                     expect_hold="c1", label="PR2")
    assert res["set_reading"]["reading"] == "NOT_DECIDABLE_FROM_RECORDS"


# ---------------------------------------------------------------- markers
def test_every_reading_is_marked_in_code():
    doc = (HERE / "PR3_PRESTATED_READINGS.md").read_text(encoding="utf-8")
    code = (HERE / "check_pr3_readings.py").read_text(encoding="utf-8")
    markers = sorted(set(re.findall(r"\|\s*((?:F|P|G)\d)\s*\|", doc)))
    assert len(markers) >= 17, markers
    for m in markers:
        assert re.search(rf"#.*\b{m}\b", code), f"marker {m} not in code"


def test_thresholds_in_doc_match_code():
    doc = (HERE / "PR3_PRESTATED_READINGS.md").read_text(encoding="utf-8")
    for needle in ("55.90 mm", "2.5°", "a_par ≥ 1.0°", "cos ≥ 0.5", "perp ≥ 1.0°", "1.5°", "50 mm",
                   "[0.5, 0.95]", "≥ 0.3°", "≥ 0.5", "< -1.0", "< -0.2°"):
        assert needle in doc, needle
    assert (C.P1_MAX_MM, C.A2_OFFSET_MIN_DEG, C.C1_APAR_MIN_DEG, C.C1_COS_MIN, C.C5_PERP_MIN_DEG,
            C.DRIFT_CORE_MIN_DEG, C.A2_EMPTY_MM, C.P5_SLOPE, C.P4_MIN_DIFF_DEG, C.P6_MIN_CORR, C.P7_SLOPE_MAX,
            C.P7_INTERCEPT_MAX) == (55.90, 2.5, 1.0, 0.5, 1.0, 1.5, 50.0, (0.5, 0.95), 0.3, 0.5, -1.0, -0.2)
