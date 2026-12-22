"""opta_evidence.py: pure helpers on synthetic inputs, plus the committed D51 tables and compiled plans (no records,
no planner, no MuJoCo)."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import opta_evidence as OE  # noqa: E402


def test_gid_axes_and_giver_axis():
    assert OE.gid_axes("COAX-c1:n+x:y+z") == {"x": "y", "y": "z", "z": "x"}
    assert OE.gid_axes("COAX-p97:n-y:y+z") == {"x": "x", "y": "z", "z": "y"}
    # s28153 k2: B c1:n+x:y+y -> A p97:n-y:y+z; A's pad normal (world z) is B's x axis, A's face axis (world y) B's pad
    assert OE.giver_axis_for("COAX-p97:n-y:y+z", "COAX-c1:n+x:y+y", "y") == "x"
    assert OE.giver_axis_for("COAX-p97:n-y:y+z", "COAX-c1:n+x:y+y", "z") == "y"


def test_parallel_and_plan_turns():
    steps = [{"kind": "handoff", "edge": ["handoff", "A", "COAX-p97:n-x:y+y", "B", "COAX-c1:n+x:y+y"]},
             {"kind": "handoff", "edge": ["handoff", "B", "COAX-c1:n+x:y+y", "A", "COAX-p97:n-y:y+z"]},
             {"kind": "reorient", "edge": ["reorient", "A", "COAX-p97:n-y:y+z", "COAX-p97:n-x:y+y"]},
             {"kind": "turn", "move": "R'", "face_dir": "+x", "edge": ["turn", "COAX-p97:n-x:y+y", "COAX-c1:n+x:y+y", 3]}]
    (t,) = OE.plan_turns(steps)
    assert t["tag"] == "t2" and t["q"] == 3
    assert t["recv_Nm1_parallel"] is True and t["recv_N_parallel"] is False
    assert OE.a5_variants_for(t["edge"]) == []                       # a prime turn is never excluded
    assert OE.a5_variants_for(("turn", "COAX-p97:n-x:y+y", "COAX-c1:n+x:y+y", 2)) == ["all2", "x2", "y2x2"]


def test_a4_need_and_along_across():
    assert OE.a4_need(-1.35, 0.26) == {"y": 0.85, "z": 0.0}
    r = OE.along_across(2.0, [0.0, 1.0, 0.0], [0.0, -1.0, 0.0])      # pure re-seat: all along
    assert r["cos"] == 1.0 and r["along"] == 2.0 and r["across"] == 0.0
    r = OE.along_across(2.0, [1.0, 0.0, 0.0], [0.0, -1.0, 0.0])      # perpendicular: all across
    assert r["across"] == 2.0
    assert OE.along_across(1.0, [1, 0, 0], [0, 0, 0])["across"] == 1.0


def test_ols_and_width_after():
    f = OE.ols([0.0, 1.0, 2.0], [55.0, 55.2, 55.4])
    assert math.isclose(f["slope"], 0.2) and math.isclose(f["intercept"], 55.0) and math.isclose(f["corr"], 1.0)
    assert math.isclose(OE.width_after(56.255, 3.3981, 3.3981 - 1.8006, 0.2157), 56.255 - 0.2157 * 1.8006)


def test_sim_at_handoff_and_changed_receives():
    st = [{"k": 0, "t": 1.0}, {"k": "z1", "t": 2.0}, {"k": 1, "t": 3.0}, {"k": 2, "t": 5.0}]
    assert OE.sim_at_handoff(st, 2) == 5.0 and OE.sim_at_handoff(st, 3) is None
    a, b, c = ("h", "A", "1"), ("h", "B", "2"), ("h", "A", "3")
    assert OE.changed_receives([a, b], [a, b]) == 0
    assert OE.changed_receives([a, b], [a, c, b]) == 1


TABLES_OK = (OE.TABLES / "turns.csv").exists() and (OE.PLAN_DIRS["PR2"] / "seq_528151.json").exists()


@pytest.mark.skipif(not TABLES_OK, reason="committed D51 tables / compiled plans not present")
def test_committed_events():
    plans = OE.load_plans()
    assert len(plans) == 20                                          # 12 PR2 + 6 D10 + 2 dev
    ev = OE.turn_events(OE.TABLES, plans)
    fails = {(e["trial"], e["tag"]) for e in ev if e["tier"] == "FAIL"}
    assert fails == {("s28151", "t18"), ("s28153", "t2"), ("s28157", "t8")}
    t18 = next(e for e in ev if e["trial"] == "s28151" and e["tag"] == "t18")
    # D51 README section 1: the +1.55 deg face-axis offset came from B's pad axis at k17 (1.37-1.55 deg)
    ch = t18["handover_chain_inference"]["A_face_axis_z"]
    assert ch["B_axis"] == "y" and not ch["B_cage_could_square"] and 1.37 <= ch["B_abs_residual_at_Nm1"] <= 1.55
    assert t18["candidates"]["A5"]["excluded_by"] == ["all2", "y2", "y2x2", "yy2"]
    t2 = next(e for e in ev if e["trial"] == "s28153" and e["tag"] == "t2")
    assert t2["candidates"]["A5"]["excluded_by"] == [] and t2["candidates"]["A4"]["in_scope_x_only"]


@pytest.mark.skipif(not TABLES_OK, reason="committed D51 tables / compiled plans not present")
def test_committed_k7_and_a5():
    s = OE.stop_events(OE.TABLES, {})
    assert s["K7"]["a2_mm"] == 56.255 and s["closures"]["straddle"]["over_band"] == ["s28153 H2_7"]
    fit = s["closures"]["straddle"]["fit_a2_on_abs_resB_H1_z"]
    assert 0.80 <= fit["corr"] <= 0.90 and 0.18 <= fit["slope"] <= 0.25        # D51: corr 0.84, slope 0.21
    a5 = OE.a5_cost(OE.load_plans(), OE.TABLES, [f"s{n}" for n in range(28145, 28161)])
    assert a5["variants"]["y2"]["executed_removed_failing"] == ["PR2 s28151 t18 D2 2.1949"]
    assert a5["variants"]["all2"]["excluded_turns_run_tours"] >= a5["variants"]["y2x2"]["excluded_turns_run_tours"]
