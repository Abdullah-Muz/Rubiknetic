"""Tests of existing_evidence.py on small synthetic fixtures (and, if present, the committed records). Stdlib + pytest.

Run: python -B -m pytest -p no:cacheprovider -o addopts="" -q experiments/G7_ablations/test_existing_evidence.py
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import importlib.util  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("existing_evidence_t", HERE / "existing_evidence.py")
EE = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(EE)
REPO = HERE.parents[1]


# ---------------------------------------------------------------------------------------------------------------------
# statistics
# ---------------------------------------------------------------------------------------------------------------------
def test_wilson_known_values():
    assert EE.wilson(0, 58)[1] == pytest.approx(0.06212, abs=1e-4)
    lo, hi = EE.wilson(4, 34)                        # D31 ledger row: [0.047, 0.266]
    assert lo == pytest.approx(0.04671, abs=1e-4) and hi == pytest.approx(0.26621, abs=1e-4)
    assert EE.wilson(0, 0) is None


def test_clopper_pearson_known_values():
    assert EE.clopper_pearson(0, 58)[1] == pytest.approx(1 - 0.025 ** (1 / 58), abs=1e-9)   # 6.2 %, P-164
    lo, hi = EE.clopper_pearson(5, 10)
    assert lo == pytest.approx(1 - hi, abs=1e-9) and lo == pytest.approx(0.18709, abs=1e-4)
    assert EE.clopper_pearson(3, 3) == [pytest.approx(0.025 ** (1 / 3), abs=1e-9), 1.0]


def test_mcnemar_exact():
    assert EE.mcnemar_exact(5, 0) == pytest.approx(0.0625)
    assert EE.mcnemar_exact(0, 3) == pytest.approx(0.25)
    assert EE.mcnemar_exact(0, 0) is None
    assert EE.mcnemar_exact(3, 3) == 1.0


def test_r3_screen_edges():
    assert not EE.r3_screen(4, 34)["passes"]        # 11.8 % but LB 4.7 % < 5 %
    assert EE.r3_screen(6, 12)["passes"]
    assert not EE.r3_screen(3, 32)["passes"]        # 9.4 % < 10 %
    assert not EE.r3_screen(0, 0)["passes"]


# ---------------------------------------------------------------------------------------------------------------------
# fixtures
# ---------------------------------------------------------------------------------------------------------------------
def _w(root: Path, rel: str, obj) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(obj if isinstance(obj, str) else json.dumps(obj), encoding="utf-8")


def _seq(passed: bool, seed: int, drift_fail: bool = False, arm="magnets"):
    pm = [{"ok_all": not drift_fail, "ok_drift": not drift_fail, "ok_penetration": True, "penetration_mm": 0.28,
           "nontarget_drift_deg": 1.2 if drift_fail else 0.4}]
    return {"pass": passed, "seed": seed, "sequence": "U R", "source_commit": "c" * 40, "integrity_ok": True,
            "per_move": pm, "arm": arm, "fail_reasons": [] if passed else ["M1 criteria"]}


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    P = EE.PATHS
    _w(tmp_path, P["paired_A"],
       "seed,b0_pass,b1c_pass,b0_core_rot,b1c_core_rot\n"
       '1,True,True,"[0.5, 0.6]","[0.2, 0.3]"\n'
       '2,False,True,"[2.4, 0.8]","[0.6, 0.1]"\n'
       '3,True,False,"[0.4]","[2.1]"\n'
       '4,False,True,"[3.0]","[0.3]"\n')
    _w(tmp_path, P["fresh_verdict"], {"paired_n": 4, "b0_pass": 2, "b1c_pass": 3, "mcnemar_exact_p": 1.0})
    _w(tmp_path, P["dev_summary"],
       "## t0 only\nbase    n 24 void  4 | x | pass 99/99 non-void\n## full 3-move episodes\n"
       "base    n 24 void  4 | drop shift med 0.10 | delta0 med 0.63 max 5.42 | pass 17/20 non-void\n"
       "    void 50303: ['start']\n"
       "pre1    n 24 void  4 | drop shift med 0.10 | vs B0 at end med x +0.05 | pass 20/20 non-void\n## other\n")
    rows = ["cell,arm,seed,void,void_reasons,pass,reachable_failure,max_core_rot_deg"]
    for s, (bv, bp, cv, cp) in enumerate([(False, False, False, True), (False, True, False, True),
                                         (True, False, False, False), (False, False, False, False)]):
        rows.append(f"dist80,base,{s},{bv},,{bp},{not bp and not bv},2.0")
        rows.append(f"dist80,b1c,{s},{cv},,{cp},{not cp and not cv},1.0")
    _w(tmp_path, P["stress_episodes"], "\n".join(rows) + "\n")
    for k, (bf, cf) in (("phaseA_57", (6, 3)), ("phaseA_80", (28, 23))):
        _w(tmp_path, P[k], {"base": {"n_run": 40, "n_void": 7, "n_valid": 33, "fail": bf, "reachable_fail": bf},
                            "b1c": {"n_run": 40, "n_void": 8, "n_valid": 32, "fail": cf, "reachable_fail": cf},
                            "paired": {"n": 32, "b1c_pass_b0_fail": 3, "b1c_fail_b0_pass": 0, "mcnemar_exact_p": 0.25},
                            "gate_pass": False, "verdict": "GATE FAILED"})
    same = {"pass": True, "fail": [], "core_rot": [0.3, 0.4], "core_slip": [0.1]}
    _w(tmp_path, P["torsion"], {
        "t0.005": {"fresh base 1": {"new": same, "ref": same}},
        "t0.0": {"fresh base 1": {"new": {**same, "core_rot": [0.2]}, "ref": {**same, "pass": False, "core_rot": [0.4]}},
                 "fresh b1c 1": {"new": {**same, "core_rot": [0.44]}, "ref": same}}})
    for e in EE.MAG_EXPERIMENTS:
        _w(tmp_path, f"{P['e7_mag']}/{e}/a_s1.json", _seq(True, 1))
        _w(tmp_path, f"{P['e7_nomag']}/{e}/a_s1.json", _seq(e != "E1-3", 1, drift_fail=e == "E1-3", arm="no_magnets"))
    _w(tmp_path, f"{P['e7_mag']}/E1-3/b_s2.json", _seq(True, 2))
    _w(tmp_path, f"{P['e7_nomag']}/E1-3/b_s2.json", _seq(False, 2, drift_fail=True, arm="no_magnets"))
    for e, wv, rv in (("E1-1", 0.3, 0.002), ("REST-X", 0.55, 0.003)):
        _w(tmp_path, f"{P['e7_mag']}/{e}/rest_s9.json", {"rest_rotation_deg": rv, "warmup_10s": {"rest_rotation_deg": wv}})
    _w(tmp_path, f"{P['e7_mag']}/E1-7/nominal__rest60.json",
       {"pass": True, "rest_rotation_deg": 0.002, "warmup_10s": {"rest_rotation_deg": 0.26}})
    _w(tmp_path, f"{P['e7_mag']}/E1-7/nominal__6move.json", {**_seq(True, 17000), "spec": {"overrides": {"gap": 5e-05}}})
    _w(tmp_path, f"{P['e7_mag']}/E1-7/timestep=0.00075__6move.json",
       {"pass": False, "spec": {"overrides": {"timestep": 0.00075}}, "fail_reasons": ["M1 criteria"],
        "per_move": [{"ok_all": False, "ok_penetration": False, "penetration_mm": 0.536, "nontarget_drift_deg": 0.5}]})
    _w(tmp_path, f"{P['e7_mag']}/E1-7/magnet=none__6move.json", _seq(True, 17000))
    led = {"rows": [{"skill": "handoff", "sub": "A->B", "source": "D10_pilot", "scope": "all", "n": 34, "k": 4,
                     "k_inside": 0, "k_undetermined": 3, "k_outside": 1, "rate": 4 / 34,
                     "wilson95": EE.wilson(4, 34), "r3_flag": False},
                    {"skill": "turn", "sub": "all", "source": "POOLED_ALL(x)", "n": 10, "k": 0, "rate": 0.0,
                     "wilson95": EE.wilson(0, 10), "r3_flag": False}],
           "claims_check": {"P-173_0_of_55": {"n_trials": 55, "mech_failures": 0, "agrees": True, "wilson95": [0, 0.065]}}}
    _w(tmp_path, P["d31_with_d10"], led)
    return tmp_path


def test_a2_fixture(root):
    r = EE.a2(root)
    f = r["fresh_paired_S"]
    assert f["n_pairs"] == 4 and f["A_pass"]["k"] == 2 and f["B_pass"]["k"] == 3
    assert (f["A_fail_B_pass"], f["A_pass_B_fail"]) == (2, 1) and f["mcnemar_exact_p"] == 1.0
    assert f["cross_check_verdict_json"]["agrees"] is True and f["b0_fail_seeds"] == [2, 4]
    assert f["per_move_max_core_rot_deg"]["B0"]["max"] == 3.0
    d = r["dev_S"]["arms"]
    assert set(d) == {"base", "pre1"} and (d["base"]["k"], d["base"]["n"]) == (17, 20) and d["pre1"]["k"] == 20
    c = r["stress_map"]["cells"]["dist80"]
    assert c["base"]["n_void"] == 1 and c["base"]["fail"]["k"] == 2 and c["b1c"]["reachable_fail"]["k"] == 2
    assert c["paired"]["n_pairs"] == 3 and (c["paired"]["A_fail_B_pass"], c["paired"]["A_pass_B_fail"]) == (1, 0)
    assert r["phaseA_dist57"]["paired"]["mcnemar_exact_p"] == pytest.approx(0.25)


def test_a1_fixture(root):
    r = EE.a1(root, EE.a2(root))
    s = r["B1c_on_S"]
    assert (s["pooled_fail"]["k"], s["pooled_fail"]["n"]) == (1, 24)     # 1 fresh fail of 4 + 0 of 20 dev
    f = r["B1c_reachable_fail_by_force"]
    assert (f["80 N pooled (map + Phase A)"]["k"], f["80 N pooled (map + Phase A)"]["n"]) == (25, 36)
    assert r["d31_ledger_2026_12_10"] is None                          # absent file -> None, not a crash
    d = r["d31_ledger_with_d10_pilot"]
    assert d["any_row_passes_r3_on_all_failures"] is False and not d["wilson_mismatches_vs_recorded"]
    assert d["rows_with_failures"][0]["k_undetermined"] == 3 and d["n_rows_nonpooled"] == 1


def test_d31_wilson_mismatch_is_reported(root):
    p = root / EE.PATHS["d31_with_d10"]
    d = json.loads(p.read_text())
    d["rows"][1]["wilson95"] = [0.0, 0.5]
    p.write_text(json.dumps(d))
    assert EE.d31_rescreen(root, "d31_with_d10")["wilson_mismatches_vs_recorded"]


def test_a3_fixture(root):
    r = EE.a3(root)
    e = r["per_experiment"]["E1-3"]
    assert e["n_pairs"] == 2 and e["B_pass"]["k"] == 0 and e["A_pass_B_fail"] == 2
    assert e["nomag_failure_flags"] == {"ok_drift": 2}
    assert r["pooled_all_listed"]["n_pairs"] == 8 and r["pooled_all_listed"]["A_pass_B_fail"] == 2
    assert r["e1_7_one_seed_screen"] == {"nominal/6move": True, "magnet=none/6move": True}
    assert r["pairing_problems"] == []


def test_a3_flags_unequal_pairs(root):
    p = root / EE.PATHS["e7_nomag"] / "E1-2" / "a_s1.json"
    d = json.loads(p.read_text())
    d["seed"] = 99
    p.write_text(json.dumps(d))
    assert any("seed differs" in x for x in EE.a3(root)["pairing_problems"])


def test_a4_fixture(root):
    r = EE.a4(root)
    sc = r["scored_E1-1_plus_REST-X"]
    assert sc["n"] == 2 and sc["warmup_above_0p5"]["k"] == 1 and sc["rest_above_0p5"]["k"] == 0
    assert r["groups"]["E1-7 rests"]["n"] == 1 and r["groups"]["REST-X"]["pairs_rest_below_warmup"] == 1
    assert r["e1_7_noslip_screen"]["noslip=0/rest60"] == "no record"


def test_a5_fixture(root):
    r = EE.a5(root)["runs"]
    assert r["timestep=0.00075/6move"]["pass"] is False and r["timestep=0.00075/6move"]["failure_flags"] == ["ok_penetration"]
    assert r["nominal/6move"]["pass"] is True and r["nominal/6move"]["max_penetration_mm"] == 0.28


def test_a7_fixture(root):
    r = EE.a7(root)["by_torsion_m"]
    assert r["t0.005"]["identical_to_record"] == 1 and r["t0.005"]["verdict_changes"] == 0
    assert r["t0.0"]["verdict_changes"] == 1
    b = [x for x in r["t0.0"]["runs"] if x["run"] == "fresh b1c 1"][0]
    assert b["rel_change"] == pytest.approx(0.1)


def test_analyse_and_md_on_fixture(root, tmp_path):
    res = EE.analyse(root)
    assert not [k for k, v in res.items() if isinstance(v, dict) and "error" in v]
    md = EE.render_md(res)
    for h in ("### A1", "### A2", "### A3", "### A4", "### A5", "### A7"):
        assert h in md
    out = tmp_path / "o.json"
    assert EE.main(["--root", str(root), "--out", str(out)]) == 0 and json.loads(out.read_text())["simulation"] is False


def test_missing_input_is_reported_not_raised(root):
    (root / EE.PATHS["torsion"]).unlink()
    res = EE.analyse(root)
    assert "error" in res["a7_pad_torsion"] and "error" not in res["a3_magnets"]


@pytest.mark.skipif(not (REPO / EE.PATHS["paired_A"]).is_file() or not (REPO / EE.PATHS["e7_nomag"]).is_dir(),
                    reason="committed records not present")
def test_committed_records_reproduce_cited_counts():
    res = EE.analyse(REPO)
    f = res["a2_b0_vs_b1c"]["fresh_paired_S"]
    assert (f["n_pairs"], f["A_pass"]["k"], f["B_pass"]["k"]) == (38, 33, 38)          # P-163
    assert f["mcnemar_exact_p"] == pytest.approx(0.0625)
    s = res["a1_rl_room"]["B1c_on_S"]["pooled_fail"]
    assert (s["k"], s["n"]) == (0, 58) and s["cp95"][1] == pytest.approx(0.0617, abs=1e-3)   # P-164
    m = res["a3_magnets"]["per_experiment"]
    assert (m["E1-3"]["B_pass"]["k"], m["E1-4"]["B_pass"]["k"], m["E1-5s"]["B_pass"]["k"]) == (11, 22, 8)
    sc = res["a4_noslip"]["scored_E1-1_plus_REST-X"]
    assert sc["warmup_above_0p5"]["k"] == 1 and sc["max_warmup"] == pytest.approx(0.5412, abs=1e-4)
    t = res["a7_pad_torsion"]["by_torsion_m"]
    assert t["t0.009"]["verdict_changes"] == 0 and t["t0.0"]["verdict_changes"] == 1
