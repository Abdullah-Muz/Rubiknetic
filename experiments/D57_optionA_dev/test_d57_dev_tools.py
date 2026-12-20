"""D57 seeds, plan-side candidates, the development runner wrapper and the evaluator, with fakes (no MuJoCo)."""
from __future__ import annotations

import ast
import json
import sys
import types
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
import dev_compile as DC  # noqa: E402
import dev_eval as DE  # noqa: E402
import dev_seeds as DS  # noqa: E402
import seq_tour_dev as SD  # noqa: E402
from test_d57_hooks import CALIB  # noqa: E402


# ---- seeds --------------------------------------------------------------------------------------------------------
def seeds_ok():
    t = ast.parse((REPO / "experiments/D28_g4_planner/seq_tour.py").read_text(encoding="utf-8"))
    for n in t.body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "SEEDS_OK":
            return ast.literal_eval(n.value)


def test_dev_blocks_inside_seeds_ok_and_outside_forbidden_ranges():
    ok = seeds_ok()
    seeds = DS.all_dev_seeds()
    assert seeds == list(range(29875, 29899))
    assert all(any(lo <= s <= hi for lo, hi in ok) for s in seeds)
    assert not any(28151 <= s <= 28199 or 28100 <= s <= 28150 or s == 29899 for s in seeds)
    lo = [b for b in DS.BLOCKS.values()]
    assert all(a[1] < b[0] for a, b in zip(sorted(lo), sorted(lo)[1:]))            # disjoint blocks


def test_parity_holds_and_draws():
    assert [DS.hold_for(s) for s in DS.block_seeds("D1")] == ["straddle", "c1"] * 3
    assert DS.draw_for(29875) == 529875


@pytest.mark.parametrize("seed", [28153, 28120, 29899, 33000, 52000, 29874, 30000])
def test_check_seed_refuses(seed):
    with pytest.raises(ValueError):
        DS.check_seed(seed)


def test_check_seed_block():
    DS.check_seed(29881, "A1S")
    with pytest.raises(ValueError):
        DS.check_seed(29881, "D1")


# ---- dev_compile -------------------------------------------------------------------------------------------------
def test_coverage_verdicts():
    v = DC.coverage_verdict
    assert v({"plannable_frac": 1.0, "d_handoffs_mean": 0.0, "orthogonal_frac": 1.0}, "A3p") == "PASS"
    assert v({"plannable_frac": 1.0, "d_handoffs_mean": 0.0, "orthogonal_frac": 0.725}, "A3p") == "BETWEEN"
    assert v({"plannable_frac": 1.0, "d_handoffs_mean": 1.91, "orthogonal_frac": 0.798}, "A3p") == "BETWEEN"
    assert v({"plannable_frac": 1.0, "d_handoffs_mean": 2.0, "orthogonal_frac": 1.0}, "A3p") == "FAIL"
    assert v({"plannable_frac": 0.94, "d_handoffs_mean": 0.0}, "A5") == "FAIL"
    assert v({"plannable_frac": 0.97, "d_handoffs_mean": 0.0}, "A5") == "BETWEEN"
    assert v({"plannable_frac": 0.995, "d_handoffs_mean": 0.8}, "A5") == "PASS"
    assert DC.compile_failure_verdict(0, 6) == "PASS" and DC.compile_failure_verdict(1, 6) == "FAIL"
    assert DC.compile_failure_verdict(1, 20) == "PASS" and DC.compile_failure_verdict(0, 0) == "FAIL"


def test_a5_exclusions_refuse_unknown_edges():
    allowed = set(DC.A5_EDGES["y2x2"])
    assert DC.a5_exclusions("y2", allowed) == DC.A5_EDGES["y2"]
    with pytest.raises(SystemExit, match="not in the allowed set"):
        DC.a5_exclusions("x2", set(DC.A5_EDGES["y2"]))
    with pytest.raises(SystemExit, match="variant"):
        DC.a5_exclusions("zz", allowed)


def test_a5_edges_are_in_pr2s_allowed_set():
    """Offline: run edges (D22 graph.json) + greedy ranks 1-4, 7 (coverage_coax_L6.json), as compile_batch builds it."""
    sys.path.insert(0, str(REPO / "experiments/D28_g4_planner"))
    import planner as PL                       # noqa: E402  (D22 graph + cube_logic; no MuJoCo)
    cov = json.loads((REPO / "experiments/D28_g4_planner/results/coverage_coax_L6.json").read_text("utf-8"))
    greedy = {tuple(int(x) if x.isdigit() else x for x in e) for r, (e, _) in enumerate(cov["greedy_order"][:8], 1)
              if r not in DC.PR2_EXCLUDE}
    allowed = PL.run_edges() | greedy
    for e in DC.A5_EDGES["all2"]:
        assert e in allowed, e


@pytest.mark.parametrize("argv, msg", [
    (["compile", "--candidate", "off", "--variant", "y2", "--seeds", "29875", "--keep", "x"], "off takes"),
    (["compile", "--candidate", "A5", "--seeds", "29875", "--keep", "x"], "A5 needs"),
    (["coverage", "--candidate", "A5", "--variant", "y2", "--set", "all", "--out", "x"], "A5 needs"),
    (["coverage", "--candidate", "A3p", "--variant", "base", "--out", "x"], "A3p needs"),
])
def test_dev_compile_args_refused(argv, msg):
    with pytest.raises(SystemExit, match=msg):
        DC.check_args(DC.build_parser().parse_args(argv))


class FakeCB(types.ModuleType):
    def __init__(self):
        super().__init__("compile_batch")
        self.W, self.calls = {}, []

    def _init(self, k, excl):
        self.calls.append(("init", k, tuple(excl)))
        self.W["allow"] = set(DC.A5_EDGES["y2x2"]) | {("handoff", "A", "g1", "B", "g2")}

    def _one_inner(self, args):
        self.calls.append(("one", args))
        return {"j": args[0], "fail": None, "cost": (1, 0)}


@pytest.mark.parametrize("cand, variant, tag, removed", [
    ("off", None, "k8-x568-sg10", []), ("A5", "x2", "k8-x568-sg10-a5x2", DC.A5_EDGES["x2"])])
def test_compile_off_uses_pr2_settings_and_a5_removes_edges(tmp_path, monkeypatch, cand, variant, tag, removed):
    cb = FakeCB()
    monkeypatch.setitem(sys.modules, "compile_batch", cb)
    argv = ["compile", "--candidate", cand, "--seeds", "29875,29876", "--keep", str(tmp_path / "plans")]
    if variant:
        argv[3:3] = ["--variant", variant]
    assert DC.main(argv) == 0
    assert cb.calls[0] == ("init", 8, (5, 6, 8))
    ones = [c[1] for c in cb.calls if c[0] == "one"]
    assert [o[2] for o in ones] == [529875, 529876] and all(o[4] == tag for o in ones)
    assert all(e not in cb.W["allow"] for e in removed) and len(cb.W["allow"]) == 3 - len(removed)
    s = json.loads((tmp_path / "plans" / "dev_compile_summary.json").read_text("utf-8"))
    assert s["p183_d6"] == "PASS" and s["draws"] == [529875, 529876]


def test_compile_refuses_non_dev_seed(tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "compile_batch", FakeCB())
    with pytest.raises(ValueError):
        DC.main(["compile", "--candidate", "off", "--seeds", "28153", "--keep", str(tmp_path)])


# ---- seq_tour_dev ------------------------------------------------------------------------------------------------
def fake_seq_tour(called):
    m = types.ModuleType("seq_tour")
    m.OPTA, m.RUNNER_ENV, m.APPROACH = None, "E9_SCORED_G4_RESULTS", 0.03
    m.LY = types.SimpleNamespace(calib=lambda: CALIB)
    m.H = types.SimpleNamespace(CLOSE_RATE=1.0)
    m.bm = types.SimpleNamespace(DRIVE_RANGE=(0.0, 0.85), ARM_JOINTS=[f"joint{i}" for i in range(1, 8)])
    m.HO = types.SimpleNamespace(HOLDS={"c1": 0.014, "straddle": 0.025})
    m.__file__ = str(REPO / "experiments/D28_g4_planner/seq_tour.py")
    m.main = lambda: called.append((list(sys.argv), m.OPTA))
    return m


TOUR = ["--seed", "29875", "--hold", "straddle", "--plan", "p.json", "--out", "/tmp/d57_out", "--tag", "x"]


@pytest.mark.parametrize("argv, msg", [
    (["--candidate", "A2", "--param", "mode=b"] + TOUR, "after '--'"),
    (["--candidate", "A2", "--", *TOUR[:1], "28153", *TOUR[2:]], "forbidden"),
    (["--candidate", "A2", "--", "--seed", "29899", *TOUR[2:]], "forbidden"),
    (["--candidate", "A2", "--param", "mode=b", "--", "--seed", "29881", *TOUR[2:]], "reserved for the A1"),
    (["--candidate", "off", "--", *TOUR, "--fault", "TF1", "--fault-op", "3"], "faults"),
    (["--candidate", "off", "--param", "x=1", "--", *TOUR], "no --param"),
    (["--candidate", "off", "--", *TOUR[:7], str(REPO / "experiments/E9_scored_g4/pilot_r2/x"), *TOUR[8:]], "E9"),
    (["--candidate", "A2", "--param", "mode", "--", *TOUR], "key=value"),
])
def test_seq_tour_dev_refusals(argv, msg, monkeypatch):
    called = []
    monkeypatch.setitem(sys.modules, "seq_tour", fake_seq_tour(called))
    with pytest.raises(SystemExit, match=msg):
        SD.main(argv)
    assert not called


def test_seq_tour_dev_sets_hooks_and_passes_args(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["pytest"])
    called = []
    m = fake_seq_tour(called)
    monkeypatch.setitem(sys.modules, "seq_tour", m)
    monkeypatch.delenv("E9_SCORED_G4_RESULTS", raising=False)
    assert SD.main(["--candidate", "A2", "--param", "mode=ab", "--", *TOUR]) == 0
    argv, hooks = called[0]
    assert argv[1:] == TOUR and hooks.cand == "A2" and hooks.cfg["mode"] == "ab"


def test_seq_tour_dev_off_leaves_opta_none_and_refuses_runner_env(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["pytest"])
    called = []
    m = fake_seq_tour(called)
    monkeypatch.setitem(sys.modules, "seq_tour", m)
    SD.main(["--candidate", "off", "--", *TOUR])
    assert called[0][1] is None
    monkeypatch.setenv("E9_SCORED_G4_RESULTS", "/x")
    with pytest.raises(SystemExit, match="E9 runner"):
        SD.main(["--candidate", "off", "--", *TOUR])


def test_seq_tour_dev_refuses_bad_hook_config(monkeypatch):
    monkeypatch.setitem(sys.modules, "seq_tour", fake_seq_tour([]))
    monkeypatch.delenv("E9_SCORED_G4_RESULTS", raising=False)
    with pytest.raises(SystemExit, match="required"):
        SD.main(["--candidate", "A4", "--param", "scope=x_only", "--", *TOUR])


# ---- dev_eval ------------------------------------------------------------------------------------------------------
def R_about(axis, deg):
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    i, j = [(1, 2), (2, 0), (0, 1)][axis]
    R = np.eye(3)
    R[i, i], R[i, j], R[j, i], R[j, j] = c, -s, s, c
    return R.tolist()


def tour(hold="straddle", optA=None, log=None, turns=None, handoffs=None, phases=None, pose=None, stop=None):
    r = {"hold": hold, "void": False, "safe_stop": stop, "state_matches_expected": True,
         "turn_logs": turns or {}, "handoff_logs": handoffs or {}, "phases": phases or {},
         "phase_end_core_pose": pose or {}}
    if optA:
        r["optA"], r["optA_log"] = {"candidate": optA}, log or {}
    return r


def hl(*aps):
    return {"attempts": [{"aperture_end_mm": a, "A2_ok": True} for a in aps], "A2_ok": True}


def test_a2_pass_and_fail():
    on = tour(optA="A2", log={"k1": {"a2": {"final_mis_BA_deg": [0.1, 0.0, 0.2]}}},
              handoffs={"1": hl(55.5), "3": hl(55.6)}, phases={"A2B_1": {"unsupported_steps": 0}})
    off = tour(handoffs={"1": hl(55.8), "3": hl(55.9)})
    on_c1, off_c1 = tour("c1", "A2", handoffs={"1": hl(55.2)}), tour("c1", handoffs={"1": hl(55.1)})
    res = DE.evaluate("A2", [(29875, on, off), (29876, on_c1, off_c1)])
    assert res["verdict"] == "PASS", res["rules"]
    on["optA_log"]["k1"]["a2"]["final_mis_BA_deg"][2] = 0.6
    assert DE.evaluate("A2", [(29875, on, off)])["verdict"] == "FAIL"


def test_common_rules_void_new_stop_contacts_and_modes():
    on, off = tour(optA="A2"), tour()
    assert DE.evaluate("A2", [(29875, {**on, "harness_error": "x"}, off)])["verdict"] == "VOID"
    r = DE.evaluate("A2", [(29875, tour(optA="A2", stop={"reason": "A2/I1 failed", "op": 3}), off)])
    assert r["verdict"] == "FAIL" and any(x["rule"].startswith("S2") and x["status"] == "FAIL" for x in r["rules"])
    r = DE.evaluate("A2", [(29875, tour(optA="A2", phases={"A2B_2": {"arm_arm": 1}}), off)])
    assert any(x["rule"].startswith("S3") and x["status"] == "FAIL" for x in r["rules"])
    r = DE.evaluate("A2", [(29875, tour(optA="A4"), off)])
    assert any(x["rule"].startswith("S5") and x["status"] == "FAIL" for x in r["rules"])
    r = DE.evaluate("A2", [(29875, tour(optA="A2"), tour(optA="A2"))])
    assert any(x["rule"].startswith("S5") and x["status"] == "FAIL" for x in r["rules"])


def test_a4_rules():
    pose = {"TA_t2": {"A": {"R": R_about(1, 0.3)}}, "Z_t2": {"A": {"R": R_about(1, 1.0)}},
            "SQ6_t2": {"A": {"R": R_about(1, 0.2)}}}
    on = tour(optA="A4", log={"t2": {"a4": {"b_pad_axis": "z"}}, "t3": {"a4": {"skipped": "scope"}}},
              turns={"t2": {"move": {"core_rot_deg": 0.9}}}, pose=pose)
    off = tour(turns={"t2": {"move": {"core_rot_deg": 1.6}}})
    assert DE.evaluate("A4", [(29875, on, off)])["verdict"] == "PASS"
    on["turn_logs"]["t2"]["move"]["core_rot_deg"] = 1.4
    assert DE.evaluate("A4", [(29875, on, off)])["verdict"] == "BETWEEN"
    on["phase_end_core_pose"]["TA_t2"]["A"]["R"] = R_about(2, 0.7)
    assert DE.evaluate("A4", [(29875, on, off)])["verdict"] == "FAIL"
    assert DE.evaluate("A4", [(29875, tour(optA="A4", log={"t1": {"a4": {"skipped": "x"}}}), off)])["verdict"] \
        == "UNDECIDABLE"


def test_a1_rules_b_and_a_receives():
    pose = {"H2_7": {"B": {"R": R_about(0, 0.2)}}, "H2_7#2": {"B": {"R": R_about(2, 0.1)}},
            "R2_8": {"A": {"R": R_about(1, 3.0)}}}         # A's pad normal (y) is not a pad-plane axis: ignored
    on = tour(optA="A1", log={"k7a1": {"a1": {}}, "k7a2": {"a1": {}}, "k8": {"a1": {}}}, pose=pose)
    r = DE.evaluate("A1", [(29875, on, tour())])
    rule = next(x for x in r["rules"] if x["rule"].startswith("A1-1"))
    assert rule["detail"]["n"] == 3 and r["verdict"] == "PASS", r["rules"]
    on["phase_end_core_pose"]["H2_7"]["B"]["R"] = R_about(0, 4.0)
    assert DE.evaluate("A1", [(29875, on, tour())])["verdict"] == "FAIL"


def test_a5_rules(tmp_path):
    plan = {"steps": [{"edge": ["turn", "COAX-p97:n-x:y+y", "COAX-c1:n+x:y+y", 3]}]}
    (tmp_path / "seq_529875.json").write_text(json.dumps(plan), encoding="utf-8")
    on = tour(turns={"t1": {"move": {"core_rot_deg": 1.0, "ok_all": True}}})
    assert DE.evaluate("A5", [(29875, on, tour())], str(tmp_path), DC.A5_EDGES["x2"])["verdict"] == "PASS"
    plan["steps"].append({"edge": ["turn", "COAX-p97:n-x:y+y", "COAX-c1:n+x:y+y", 2]})
    (tmp_path / "seq_529875.json").write_text(json.dumps(plan), encoding="utf-8")
    assert DE.evaluate("A5", [(29875, on, tour())], str(tmp_path), DC.A5_EDGES["x2"])["verdict"] == "FAIL"


def test_a3p_reads_compile_summary(tmp_path):
    (tmp_path / "dev_compile_summary.json").write_text(json.dumps(
        {"records": [{"receives": 10, "parallel": 1}], "p183_d6": "PASS", "compiled_ok": 1}), encoding="utf-8")
    on = tour(optA="A1", log={"k1": {"a1": {}}}, pose={"R2_1": {"A": {"R": R_about(0, 0.1)}}})
    assert DE.evaluate("A3p", [(29875, on, tour())], str(tmp_path))["verdict"] == "PASS"


def test_eval_cli_refuses_non_dev_seed(tmp_path):
    with pytest.raises(ValueError):
        DE.main(["--candidate", "A2", "--on", str(tmp_path), "--on-tag", "a", "--off", str(tmp_path), "--off-tag", "b",
                 "--seeds", "28153", "--out", str(tmp_path / "o.json")])
