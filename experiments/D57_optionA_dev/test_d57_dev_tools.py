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
        if args[2] == getattr(self, "boom", None):
            raise RuntimeError("compile exploded")
        return {"j": args[0], "fail": None, "cost": (1, 0)}

    def _one(self, args):                        # compile_batch._one: _one_inner inside an exception record
        try:
            return self._one_inner(args)
        except Exception as ex:
            return {"j": args[0], "fail": {"kind": "harness", "why": repr(ex)}, "s": 0.0}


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


def tour(hold="straddle", optA=None, log=None, turns=None, handoffs=None, phases=None, pose=None, stop=None,
         plan="/nonexistent/plans/base/seq_529875.json"):
    r = {"hold": hold, "void": False, "safe_stop": stop, "state_matches_expected": True,
         "turn_logs": turns or {}, "handoff_logs": handoffs or {}, "phases": phases or {},
         "phase_end_core_pose": pose or {}, "plan": plan}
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
    on = tour(turns={"t1": {"move": {"core_rot_deg": 1.0, "ok_all": True}}}, plan=str(tmp_path / "seq_529875.json"))
    assert DE.evaluate("A5", [(29875, on, tour())], str(tmp_path), DC.A5_EDGES["x2"])["verdict"] == "PASS"
    plan["steps"].append({"edge": ["turn", "COAX-p97:n-x:y+y", "COAX-c1:n+x:y+y", 2]})
    (tmp_path / "seq_529875.json").write_text(json.dumps(plan), encoding="utf-8")
    assert DE.evaluate("A5", [(29875, on, tour())], str(tmp_path), DC.A5_EDGES["x2"])["verdict"] == "FAIL"


def test_a3p_reads_compile_summary(tmp_path):
    (tmp_path / "dev_compile_summary.json").write_text(json.dumps(
        {"records": [{"receives": 10, "parallel": 1}], "p183_d6": "PASS", "compiled_ok": 1}), encoding="utf-8")
    on = tour(optA="A1", log={"k1": {"a1": {}}}, pose={"R2_1": {"A": {"R": R_about(0, 0.1)}}}, plan="a3p/seq.json")
    assert DE.evaluate("A3p", [(29875, on, tour())], str(tmp_path))["verdict"] == "PASS"


def test_eval_cli_refuses_non_dev_seed(tmp_path):
    with pytest.raises(ValueError):
        DE.main(["--candidate", "A2", "--on", str(tmp_path), "--on-tag", "a", "--off", str(tmp_path), "--off-tag", "b",
                 "--seeds", "28153", "--out", str(tmp_path / "o.json")])


# ---- revision 1 ------------------------------------------------------------------------------------------------------
import sweep as SW  # noqa: E402


def op(kind, a="A:n-x:y+y", b="B:n+x:y+y", move=None, side=None):
    o = {"op": kind, "A_gid": a}
    if kind in ("b_receive", "a_receive"):
        o["B_gid"] = b
    if kind == "turn":
        o.update({"move": move, "side": side})
    return o


def write_plan(tmp_path, name, ops):
    f = tmp_path / name
    f.write_text(json.dumps({"ops": ops}), encoding="utf-8")
    return str(f)


def test_plan_identity_uses_seq_tours_numbering():
    ops = [op("turn", move="U", side="+x"), op("turn", move="R", side="+x"), op("b_receive"), op("carry", a="A:n+z"),
           op("a_receive", a="A:n+y"), op("turn", move="L", side="-y", a="A:n+y"), op("b_receive")]
    ident = DE.plan_identity(ops)
    assert list(ident["turn"]) == ["t0", "t0+", "t2"]                 # seq_tour: tag t<k>, "+" for further turns
    assert ident["handoff"][1] == ("b_receive", "A:n-x:y+y", "B:n+x:y+y", 0)
    assert ident["handoff"][3] == ("b_receive", "A:n-x:y+y", "B:n+x:y+y", 1)   # second occurrence
    assert ident["op"][3][0] == "carry" and 3 not in ident["handoff"].values()


def test_s2_matches_stops_by_identity_not_index(tmp_path):
    """M6: A5's ON plan differs from OFF's. The same event at another index is not new; another event at the same
    index is new (the revision-0 index rule had both the other way round)."""
    off_ops = [op("turn", move="U", side="+x"), op("b_receive"), op("a_receive", a="A:n+y")]
    on_ops = [op("b_receive"), op("a_receive", a="A:n+y"), op("turn", move="F", side="+y", a="A:n+y")]
    p_off, p_on = write_plan(tmp_path, "off.json", off_ops), write_plan(tmp_path, "on.json", on_ops)
    stop = {"reason": "A2/I1 failed"}
    on = tour(stop={**stop, "op": 0}, plan=p_on)                      # ON op 0 = OFF op 1 (the same b_receive)
    off = tour(stop={**stop, "op": 1}, plan=p_off)
    rules = DE.common_rules("A5", [(29875, on, off)])
    assert next(r for r in rules if r["rule"].startswith("S2"))["status"] == "PASS"
    on = tour(stop={**stop, "op": 1}, plan=p_on)                      # ON op 1 = a_receive; OFF stopped at b_receive
    rules = DE.common_rules("A5", [(29875, on, off)])
    s2 = next(r for r in rules if r["rule"].startswith("S2"))
    assert s2["status"] == "FAIL" and s2["detail"]["new"][0]["match"] == "identity"


def test_s2_undecidable_when_plan_changing_plans_are_unreadable():
    on = tour(stop={"reason": "x", "op": 2}, plan="/nonexistent/a5.json")
    rules = DE.common_rules("A5", [(29875, on, tour(stop={"reason": "x", "op": 2}))])
    assert next(r for r in rules if r["rule"].startswith("S2"))["status"] == "UNDECIDABLE"
    rules = DE.common_rules("A2", [(29875, tour(optA="A2", stop={"reason": "x", "op": 2}),
                                    tour(stop={"reason": "x", "op": 2}))])
    assert next(r for r in rules if r["rule"].startswith("S2"))["status"] == "PASS"   # same plan: index = identity


def test_a1_2_matches_retries_by_handoff_identity(tmp_path):
    off_ops = [op("b_receive", b="B:1"), op("a_receive"), op("b_receive", b="B:2")]
    on_ops = [op("b_receive", b="B:2"), op("a_receive"), op("b_receive", b="B:1")]
    p_off, p_on = write_plan(tmp_path, "off.json", off_ops), write_plan(tmp_path, "on.json", on_ops)
    retry = {"attempts": [{"aperture_end_mm": 56.0}, {"aperture_end_mm": 55.5}], "A2_ok": True}
    on = tour(optA="A1", log={"k1": {"a1": {}}}, pose={"R2_1": {"A": {"R": R_about(0, 0.1)}}},
              handoffs={"1": retry}, plan=p_on)                       # ON k1 = OFF k3 (B:2)
    off = tour(handoffs={"3": retry}, plan=p_off)
    r = DE.a1_rules([(29875, on, off)], "A3p")
    assert r[1]["status"] == "PASS", r[1]
    off = tour(handoffs={"1": retry}, plan=p_off)                     # OFF retried at k1 = B:1, not ON's event
    r = DE.a1_rules([(29875, on, off)], "A3p")
    assert r[1]["status"] == "FAIL" and r[1]["detail"]["new"][0]["off_k"] == "3"


def test_s5_checks_plan_files():
    r = DE.common_rules("A2", [(29875, tour(optA="A2", plan="a.json"), tour(plan="b.json"))])
    assert next(x for x in r if x["rule"].startswith("S5"))["status"] == "FAIL"
    r = DE.common_rules("A5", [(29875, tour(plan="a.json"), tour(plan="a.json"))])
    assert next(x for x in r if x["rule"].startswith("S5"))["status"] == "FAIL"
    r = DE.common_rules("A5", [(29875, tour(plan="a5.json"), tour(plan="a.json"))])
    assert next(x for x in r if x["rule"].startswith("S5"))["status"] == "PASS"


def test_eval_records_held_out_status_and_cfg():
    """M5: a D2 evaluation says it is not held out; the ON cfg is copied for sweep.py select."""
    on = tour(optA="A2", log={"k1": {"a2": {"final_mis_BA_deg": [0, 0, 0.1]}}}, handoffs={"1": hl(55.5)})
    on["optA"]["cfg"] = {"candidate": "A2", "mode": "ab"}
    res = DE.evaluate("A2", [(29887, on, tour(handoffs={"1": hl(55.8)}))])
    assert res["blocks"] == ["D2"] and "not held out" in res["held_out"]["D2"]
    assert res["cfg"] == {"candidate": "A2", "mode": "ab"}
    assert DE.evaluate("A2", [(29875, on, tour())])["blocks"] == ["D1"]


def test_a1_geometry_and_displacement_recorded():
    """m6 / m13: displacement across the push in both frames; A1-1 per receive geometry."""
    pose = {"H2_7": {"B": {"R": R_about(0, 0.2)}}, "R2_8": {"A": {"R": R_about(0, 0.4)}},
            "CG2_7": {"A": {"p_mm": [0, 0, 0], "R": np.eye(3).tolist()}, "B": {"p_mm": [0, 0, 0], "R": np.eye(3).tolist()}},
            "CG3_7": {"A": {"p_mm": [0, 0.8, 0], "R": np.eye(3).tolist()}, "B": {"p_mm": [0, 0.1, 0], "R": np.eye(3).tolist()}}}
    on = tour(optA="A1", log={"k7a1": {"a1": {"geometry": "parallel"}}, "k8": {"a1": {"geometry": "orthogonal"}}},
              pose=pose)
    d = DE.a1_rules([(29875, on, tour())])[0]["detail"]
    assert set(d["by_geometry"]) == {"parallel", "orthogonal"} and d["by_geometry"]["parallel"]["n"] == 1
    assert d["displacement_mm"] == [{"seed": 29875, "key": "k7a1", "A": 0.8, "B": 0.1}]


def test_a4_records_max_residual_and_displacement():
    pose = {"TA_t2": {"A": {"R": R_about(1, 0.3)}}, "Z_t2": {"A": {"R": R_about(1, 1.0)}},
            "SQ6_t2": {"A": {"R": R_about(1, 0.2)}},
            "SQ3_t2": {"A": {"p_mm": [0, 0, 0]}, "B": {"p_mm": [0, 0, 0]}},
            "SQ4_t2": {"A": {"p_mm": [0.5, 0, 0]}, "B": {"p_mm": [0, 0, 0]}}}
    on = tour(optA="A4", log={"t2": {"a4": {"b_pad_axis": "z"}}}, turns={"t2": {"move": {"core_rot_deg": 0.9}}},
              pose=pose)
    d = DE.a4_rules([(29875, on, tour(turns={"t2": {"move": {"core_rot_deg": 1.6}}}))])[0]["detail"]
    assert d["max_r0_deg"] == pytest.approx(0.3, abs=1e-6) and d["displacement_mm"][0]["A"] == 0.5


# ---- sweep.py (M1) ---------------------------------------------------------------------------------------------------
def test_sweep_stop_after_includes_first_in_scope_turn():
    ops = [op("turn", move="L", side="-y", a="COAX-p97:n+y:y+z"), op("b_receive"), op("carry"),
           op("a_receive", a="COAX-p97:n-x:y+y"), op("turn", move="U", side="+x", a="COAX-p97:n-x:y+y")]
    assert SW.stop_after_for(ops, "x_only") == 2 and SW.stop_after_for(ops, "all") == 0
    assert SW.stop_after_for(ops[:4], "x_only") is None


def test_sweep_stops_cli(tmp_path):
    plans = tmp_path / "plans"
    plans.mkdir()
    with_x = [op("b_receive"), op("turn", move="U", side="+x", a="COAX-p97:n-x:y+y")]
    without = [op("b_receive"), op("turn", move="L", side="-y", a="COAX-p97:n+y:y+z")]
    for s in range(29881, 29887):
        (plans / f"seq_{s + 500000}.json").write_text(json.dumps({"ops": with_x if s < 29885 else without}), "utf-8")
    out, txt = tmp_path / "s.json", tmp_path / "s.txt"
    argv = ["stops", "--plans", str(plans), "--scope", "x_only", "--out", str(out), "--txt", str(txt)]
    assert SW.main(argv + ["--seeds", "29881,29882,29883,29884,29885,29886"]) == 0
    assert txt.read_text(encoding="utf-8").split("\n")[:4] == ["29881 1", "29882 1", "29883 1", "29884 1"]
    assert json.loads(out.read_text("utf-8"))["excluded_no_in_scope_turn"] == [29885, 29886]
    assert SW.main(argv + ["--seeds", "29883,29884,29885,29886"]) == 3          # 2 of 4 left: UNDECIDABLE
    with pytest.raises(ValueError):
        SW.stops(str(plans), "x_only", [29875])                                    # A1S only


def ev(cand, f, e, status=None, metric=0.2, seeds=(29881,)):
    st = {p: "PASS" for p in SW.COMMON}
    st.update(status or {})
    rules = [{"rule": f"{p} x", "status": s, "detail": {}} for p, s in st.items()]
    if cand == "A1":
        rules.append({"rule": "A1-1 x", "status": "PASS", "detail": {"mean": metric}})
    else:
        rules += [{"rule": "A4-1 x", "status": "PASS", "detail": {"max_r0_deg": metric}},
                  {"rule": "A4-4 x", "status": st.pop("A4-4", "PASS"), "detail": {}}]
    return {"candidate": cand, "seeds": list(seeds), "rules": rules,
            "cfg": {"f_hold_n": f, "excess_mm": e, "qcage": 0.3}}


def test_sweep_select_rules():
    cells = [("a", ev("A1", 4, 0.5, metric=0.25)), ("b", ev("A1", 8, 0.5, metric=0.20)),
             ("c", ev("A1", 16, 1.0, metric=0.20)), ("d", ev("A1", 4, 1.0, {"S3": "FAIL"}, metric=0.01))]
    r = SW.select("A1", cells)
    assert r["selected"]["eval"] == "b" and "S3" in r["cells"][3]["excluded"]   # tie 0.20: lower f_hold_n
    r = SW.select("A4", [("x", ev("A4", 4, 0.5, {"A4-0": "UNDECIDABLE"}, metric=None)),
                         ("y", ev("A4", 8, 0.5, metric=0.4)), ("z", ev("A4", 16, 0.5, metric=0.3))])
    assert r["selected"]["eval"] == "z" and "A4-0 no squared turn" in r["cells"][0]["excluded"]
    r = SW.select("A1", [("d", ev("A1", 4, 1.0, {"S1": "VOID"}))])
    assert r["verdict"] == "STOP" and r["selected"] is None
    with pytest.raises(SystemExit, match="outside A1S"):
        SW.select("A1", [("e", ev("A1", 4, 0.5, seeds=(29875,)))])


# ---- dev_compile, seq_tour_dev (m2, m9, M1) --------------------------------------------------------------------------
def test_compile_records_an_exception_and_continues(tmp_path, monkeypatch):
    cb = FakeCB()
    cb.boom = 529875
    monkeypatch.setitem(sys.modules, "compile_batch", cb)
    assert DC.main(["compile", "--candidate", "off", "--seeds", "29875,29876", "--keep", str(tmp_path / "p")]) == 1
    s = json.loads((tmp_path / "p" / "dev_compile_summary.json").read_text("utf-8"))
    assert s["records"][0]["fail"]["kind"] == "harness" and s["records"][1]["fail"] is None


@pytest.mark.parametrize("keep", [str(REPO / "experiments/E9_scored_g4"), "/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4",
                                  "/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/x"])
def test_compile_refuses_keep_at_or_under_any_e9(keep, monkeypatch):
    monkeypatch.setitem(sys.modules, "compile_batch", FakeCB())
    with pytest.raises(SystemExit, match="E9_scored_g4"):
        DC.main(["compile", "--candidate", "off", "--seeds", "29875", "--keep", keep])


def test_seq_tour_dev_a1s_for_a1_and_a4_only_and_main_tree_e9(monkeypatch):
    tour_a1s = ["--seed", "29881", *TOUR[2:]]
    assert SD.check_tour_args(tour_a1s, "A4")["seed"] == 29881 and SD.check_tour_args(tour_a1s, "A1")
    with pytest.raises(SystemExit, match="A1 and A4 sweeps"):
        SD.check_tour_args(tour_a1s, "A2")
    for out in ("/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4", "/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/q",
                str(REPO / "experiments/E9_scored_g4")):
        with pytest.raises(SystemExit, match="E9_scored_g4"):
            SD.check_tour_args([*TOUR[:7], out, *TOUR[8:]], "off")
