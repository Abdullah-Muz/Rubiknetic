"""Tests for experiments/D31_rl_qualification/ledger.py (P-168 R-3 ledger; offline, no simulation).

Wilson values were computed by hand from the score-interval formula (z = 1.959964, z^2 = 3.841459):
  0/10  -> upper z^2/(n+z^2) = 3.841459/13.841459 = 0.277533
  10/10 -> lower n/(n+z^2)   = 10/13.841459       = 0.722467
  10/100 -> centre 0.119207/1.038415 = 0.114797, half 0.061856/1.038415 = 0.059568 -> (0.055230, 0.174365)
  8/80  -> lower 0.118328 - 0.066780 = 0.051548 (passes the R-3 screen: 10 %, LB > 5 %)
  7/70  -> lower 0.120809 - 0.071520 = 0.049289 (rate 10 % but LB <= 5 %: fails)
  5/50  -> centre 0.128539, half 0.085063 -> (0.043476, 0.213602)
  0/35  -> upper 3.841459/38.841459 = 0.098900 (< 10 %); 0/34 -> 0.101513
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("d31_ledger", REPO / "experiments" / "D31_rl_qualification" / "ledger.py")
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)


# ---- Wilson interval ---------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("k,n,lo,hi", [
    (0, 10, 0.0, 0.277533),
    (10, 10, 0.722467, 1.0),
    (10, 100, 0.055230, 0.174365),
    (5, 50, 0.043476, 0.213602),
    (0, 35, 0.0, 0.098900),
    (0, 34, 0.0, 0.101513),
])
def test_wilson_hand_values(k, n, lo, hi):
    a, b = L.wilson(k, n)
    assert a == pytest.approx(lo, abs=2e-6)
    assert b == pytest.approx(hi, abs=2e-6)


def test_wilson_lower_8_of_80_and_7_of_70():
    assert L.wilson(8, 80)[0] == pytest.approx(0.051548, abs=2e-6)
    assert L.wilson(7, 70)[0] == pytest.approx(0.049289, abs=2e-6)


def test_wilson_empty_and_invalid():
    assert L.wilson(0, 0) == (None, None)
    with pytest.raises(ValueError):
        L.wilson(3, 2)


# ---- R-3 screen edge cases ---------------------------------------------------------------------------------------------
@pytest.mark.parametrize("k,n,passes,why", [
    (10, 100, True, "10 % and LB 0.0552 > 0.05"),
    (8, 80, True, "10 % and LB 0.0515"),
    (7, 70, False, "10 % but LB 0.0493 <= 0.05"),
    (5, 50, False, "10 % but LB 0.0435"),
    (99, 1000, False, "LB 0.082 > 0.05 but rate 9.9 % < 10 %"),
    (0, 0, False, "no data never passes"),
    (0, 500, False, "no failures"),
    (100, 100, True, "all failures"),
])
def test_r3_screen(k, n, passes, why):
    assert L.r3_screen(k, n)["passes"] is passes, why


def test_r3_screen_components():
    s = L.r3_screen(99, 1000)
    assert s["lb_gt_5pct"] and not s["rate_ge_10pct"]
    s = L.r3_screen(7, 70)
    assert s["rate_ge_10pct"] and not s["lb_gt_5pct"]


def test_sample_sizes():
    assert L.n_to_exclude(0, 0) == 35                 # 0/35 upper 0.0989 < 0.10; 0/34 upper 0.1015
    assert L.n_to_exclude(0, 20) == 35
    assert L.n_to_exclude(2, 10) is None              # observed 20 % >= 10 %: cannot be excluded at that rate
    assert L.n_to_qualify(0.10) == 80                 # 7/70 fails, 71..79 have floor rate < 10 %, 8/80 passes
    assert L.n_to_qualify(0.05) is None
    assert L.power_qualify(0.0, 100) == 0.0
    assert L.power_exclude(0.0, 35) == pytest.approx(1.0)
    assert L.power_exclude(0.0, 34) == pytest.approx(0.0)


# ---- authority screen ----------------------------------------------------------------------------------------------------
def test_authority_rule():
    I, O, U = L.INSIDE, L.OUTSIDE, L.UNDET
    assert L.authority([]) is None
    assert L.authority([("turn error", I)]) == I
    assert L.authority([("turn error", I), ("x", U)]) == U
    assert L.authority([("turn error", I), ("guard stop", O)]) == O


def test_first_attempt_category():
    band = [54.68, 56.18]
    assert L._first_attempt_cat([{"aperture_end_mm": 69.95, "band": band}]) == L.OUTSIDE   # TF1-like 70 mm
    assert L._first_attempt_cat([{"aperture_end_mm": 4.37, "band": band}]) == L.OUTSIDE    # closed on nothing
    assert L._first_attempt_cat([{"aperture_end_mm": 57.50, "band": band}]) == L.INSIDE    # 1.3 mm off the band
    assert L._first_attempt_cat([{"aperture_end_mm": None, "band": band}]) == L.UNDET


# ---- turn checks from raw values ---------------------------------------------------------------------------------------
def _pm(**kw):
    pm = {"move": "U", "observed_move": "U", "turn_error_deg": 0.1, "nontarget_drift_deg": 0.1, "pen_cubie_mm": 0.1,
          "t_tip_force_s": 1.0, "t_layer_motion_rel_core_s": 1.1, "drive_impulse_Nms": 0.04,
          "rollback_rot_deg": 0.01, "rollback_state_unchanged": True, "core_rot_deg": 0.3, "core_slip_mm": 0.1,
          "jam_stop": None, "ok_all": True, "ok_oracle": True}
    pm.update({c: 0 for c in L.MOVE_CONTACTS})
    pm.update(kw)
    return pm


def test_move_clean():
    assert L.check_move(_pm(), "U") == []


def test_move_core_slip_judged_although_ok_all_true():
    """D28 README correction: ok_all omits G2's 1.0 mm per-move core slip; the ledger judges the raw value."""
    bad = L.check_move(_pm(core_slip_mm=1.2, ok_all=True), "U")
    assert [r for r, _ in bad] == ["core slip"]
    assert L.authority(bad) == L.INSIDE


def test_move_oracle_and_guard():
    bad = dict(L.check_move(_pm(observed_move="U2", jam_stop={"roll_done_deg": 40}), "U"))
    assert "oracle: observed move != commanded" in bad
    assert bad["guard stop (jam_stop)"] == L.OUTSIDE


# ---- dedup rule ----------------------------------------------------------------------------------------------------------
def _item(entry, role, seed=29899, hold="c1", fail=False, source="D26_dev", prefix=(("b_receive", "D22"),)):
    o = L._op("handoff", "A->B", ("b_receive",), [("x", L.INSIDE)] if fail else [], prefix=prefix)
    t0 = L._op("t0", "B1c start", ("t0", "g2-b1c"), [])
    return {"file": f"{entry}/tour_{seed}.json", "seed": seed, "hold": hold, "role": role, "source": source,
            "entry": entry, "fault": False, "ops": [t0, o], "seq": None, "integrity": []}


def test_dedup_latest_catalog_entry_wins():
    old = _item("tour_dev5", "rate", fail=True)
    new = _item("tour_dev6", "rate", fail=False)
    pairs, notes = L.dedup([new, old])                # input order must not matter
    hand = [(i, o) for i, o in pairs if o["skill"] == "handoff"]
    assert len(hand) == 1 and hand[0][0]["entry"] == "tour_dev6"
    t0 = [(i, o) for i, o in pairs if o["skill"] == "t0"]
    assert len(t0) == 1                               # one start draw per seed
    assert any(not n["outcomes_agree"] for n in notes)


def test_dedup_rerun_never_wins_and_distinct_keys_kept():
    orig = _item("turn_dev4", "rate")
    rerun = _item("p184_regress", "rerun", fail=True)  # later in the catalog, but a regression rerun
    other_seed = _item("turn_dev4", "rate", seed=29889, hold="straddle")
    other_prefix = _item("turn_dev4", "rate", prefix=(("turn", "U", "D22"), ("b_receive", "D22")))
    pairs, _ = L.dedup([orig, rerun, other_seed, other_prefix])
    hand = [(i, o) for i, o in pairs if o["skill"] == "handoff"]
    assert len(hand) == 3
    assert all(i["role"] == "rate" for i, _ in hand)
    assert not any(o["fail"] for _, o in hand)


def test_dedup_skips_integrity_failures():
    bad = _item("tour_dev6", "rate")
    bad["integrity"] = ["harness_error"]
    pairs, _ = L.dedup([bad])
    assert pairs == []


# ---- runner folder -------------------------------------------------------------------------------------------------------
def _clean_phase():
    return {"pen_pad": 0.4, "pen_cubie": 0.05, "unsupported_steps": 0, **{c: 0 for c in L.CONTACTS}}


def _runner_record(seed, tid, *, turn_error=0.1, observed_state=None, stand_in_carry=False):
    names = (["H0", "Z_t0", "TP_t0", "TA_t0", "TURN_t0", "TR_t0", "Z_1", "P1_1"]
             + [f"H{j}_1" for j in range(1, 7)] + ["Z_2", "T1_2"] + [f"R{j}_2" for j in range(1, 7)]
             + ["C1_park", "C2_carry", "HOLD_end"])
    phases = {n: _clean_phase() for n in names}
    if stand_in_carry:
        phases["C2_carry"]["robot_stand"] = 3
    pm = _pm(turn_error_deg=turn_error)
    if observed_state is not None:
        pm["observed_state"] = observed_state
    return {"seed": seed, "hold": "c1", "void": False,
            "t0": {"void_reasons": [], "start": {"stand_drop_shift_mm": 0.1, "core_offset_from_nominal_mm": 1.0},
                   "start_contacts": {"pen_cubie": 0.05, **{c: 0 for c in L.CONTACTS}}},
            "ops": ["turn:U", "b_receive", "a_receive", "carry"], "moves": "U", "stop_after": 1000000,
            "ops_completed": 4, "handoffs_completed": 2, "phases": phases,
            "turn_logs": {"t0": {"face": "U", "move": pm, "R2": {"fired": False}}},
            "online_decisions": [{"rule": "A2", "phase": "H2_1", "aperture_end_mm": 55.6, "band": [54.68, 56.18],
                                  "ok": True}],
            "stages": [{"k": "carry", "holder": "A", "residual_max_deg": 0.6}],
            "safe_stop": None, "state_matches_expected": True, "residual_end_max_deg": 0.6,
            "magnets": {"steps": 10, "steps_without_magnet_force": 0, "max_near_tilt_deg": 1.0,
                        "near_perpendicular": 0},
            "audit_violations": [], "experiment": "D10", "trial_id": tid, "scored": False,
            "spec": {"seed": seed, "hold": "c1", "plan": None, "fault": None, "fault_op": None}}


def _write_runner(tmp_path: Path, records: dict, ledgered: list[str]) -> Path:
    res = tmp_path / "run" / "results"
    (res / "D10").mkdir(parents=True)
    (res / "MANIFEST.json").write_text("{}")
    for tid, rec in records.items():
        (res / "D10" / f"{tid}.json").write_text(json.dumps(rec))
    (res / "D10" / ".s9.json.tmp").write_text("{")        # in-flight temporary file: never read
    (res / "LEDGER.txt").write_text("".join(json.dumps({"exp": "D10", "tid": t, "sha256": "0"}) + "\n"
                                            for t in ledgered))
    return res


def test_runner_folder_reading(tmp_path):
    cl = L.cube_logic()
    u = cl.SOLVED.apply(cl.parse("U")[0])
    good_state = {"cp": list(u.cp), "co": list(u.co), "ep": list(u.ep), "eo": list(u.eo)}
    bad_state = {"cp": list(cl.SOLVED.cp), "co": list(cl.SOLVED.co), "ep": list(cl.SOLVED.ep),
                 "eo": list(cl.SOLVED.eo)}
    recs = {"s28145": _runner_record(28145, "s28145", observed_state=good_state),
            "s28146": _runner_record(28146, "s28146", turn_error=3.0, observed_state=bad_state, stand_in_carry=True),
            "s28147": _runner_record(28147, "s28147")}          # no ledger line: in flight, must be skipped
    res = _write_runner(tmp_path, recs, ["s28145", "s28146"])
    out = tmp_path / "ledger.json"
    L.main(["--no-catalog", "--runner", str(res.parent), "--runner-source", "D10_pilot", "--out", str(out)])
    d = json.loads(out.read_text())
    assert d["meta"]["runners"][0]["records"] == 2
    assert [s["why"] for s in d["meta"]["runners"][0]["skipped"]] == ["no ledger line"]
    rows = {(r["skill"], r["sub"], r["source"], r["scope"]): r for r in d["rows"]}
    allr = "all recorded edges"
    turn = rows[("turn", "all", "D10_pilot", allr)]
    assert (turn["n"], turn["k"], turn["k_inside"]) == (2, 1, 1)
    reasons = turn["failures"][0]["reasons"]
    assert "turn error" in reasons
    assert "observed state != solved + commanded moves (cube_logic)" in reasons
    assert rows[("handoff", "A->B", "D10_pilot", allr)]["n"] == 2
    assert rows[("handoff", "B->A", "D10_pilot", allr)]["n"] == 2
    assert rows[("handoff", "all", "D10_pilot", allr)]["k"] == 0
    carry = rows[("carry", "all", "D10_pilot", allr)]
    assert (carry["n"], carry["k"], carry["k_outside"]) == (2, 1, 1)
    assert rows[("reorient", "all", "D10_pilot", allr)]["k"] == 0
    assert rows[("t0", "all", "D10_pilot", allr)]["n"] == 2
    # 1 inside failure of 2: rate 50 %, Wilson LB 0.0945 > 0.05 -> the rate screen passes (a screen, not the oracle)
    assert turn["r3_flag"] is True
    assert carry["r3_flag"] is False                          # its failure is outside the authority
    assert carry["r3_all_failures"]["passes"] is True
