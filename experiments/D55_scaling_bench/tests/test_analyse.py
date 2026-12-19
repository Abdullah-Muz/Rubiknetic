"""D55 analysis tests on synthetic data (no simulation)."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import analyse as AN  # noqa: E402

SIM = 96.6


def mk_entry(rep, c, rtfs, status="completed", sim=SIM, **wkw):
    ws = []
    for i, r in enumerate(rtfs):
        w = {"i": i, "exit_code": 0, "sim_time_s": sim, "rec_wall_s": sim / r, "wall_process_s": sim / r + 3,
             "ru_maxrss_mb": 560.0 + i, "harness_error": None}
        w.update(wkw)
        ws.append(w)
    agg_mk = c * sim / max(w["wall_process_s"] for w in ws)
    return {"entry": f"r{rep}_c{c}", "rep": rep, "c": c, "status": status, "workers": ws,
            "summary": {"aggregate_rtf_makespan": agg_mk, "peak_rss_mb_max": 560.0 + c,
                        "foreign_busy_cores_mean": 1.5}}


def curve(S: dict, rtf1=0.07, reps=2, drift=None, jitter=None):
    """Entries whose aggregate RTF at level c is rtf1 * S[c] (times a per-rep host factor and per-level jitter)."""
    out = []
    for rep in range(1, reps + 1):
        f = (drift or {}).get(rep, 1.0)
        for c, s in S.items():
            j = (jitter or {}).get((rep, c), 1.0)
            per = rtf1 * f * s * j / c
            out.append(mk_entry(rep, c, [per] * c))
    return out


def test_speedup_efficiency_paired_against_drift():
    S = {1: 1.0, 2: 1.8, 3: 2.4, 4: 3.0}
    res = AN.analyse(curve(S, drift={2: 0.8}))                         # rep 2's host 20 % slower everywhere
    assert res["verdict"] == "analysed" and res["n_valid"] == 8
    for c, s in S.items():
        L = res["levels"][str(c)]
        assert L["point"] == pytest.approx(s) and L["efficiency"] == pytest.approx(s / c)
        assert L["min"] == pytest.approx(s) and L["max"] == pytest.approx(s) and L["pairing"] == ["paired"] * 2
        assert L["ci95_low"] == pytest.approx(s) and L["ci95_high"] == pytest.approx(s)
    assert res["reference"]["rtf1_pooled"] == pytest.approx(0.07 * 0.9)


def test_uncertainty_from_repetitions():
    S = {1: 1.0, 2: 1.8, 4: 3.0}
    res = AN.analyse(curve(S, jitter={(1, 4): 1.1, (2, 4): 0.9}))
    L = res["levels"]["4"]
    vals = [3.3, 2.7]
    assert L["values"] == pytest.approx(vals)
    assert L["point"] == pytest.approx(math.sqrt(3.3 * 2.7))
    sd = abs(math.log(3.3) - math.log(2.7)) / math.sqrt(2)
    h = 12.706 * sd / math.sqrt(2)
    assert L["ci95_low"] == pytest.approx(L["point"] * math.exp(-h))
    assert L["ci95_high"] == pytest.approx(L["point"] * math.exp(h))
    assert L["ci95_low"] < 2.7 < 3.3 < L["ci95_high"]
    one = AN.analyse(curve(S, reps=1))
    assert one["levels"]["4"]["ci95_low"] is None and "no interval" in one["caveats"][0]


def test_recommendation_memory_cap_and_rules():
    S = {1: 1.0, 2: 1.9, 3: 2.7, 4: 3.5, 6: 3.6}
    ents = curve(S)
    assert AN.memory_cap(9.0, 2.0, 1.3) == 5 and AN.memory_cap(6.0, 2.0, 1.3) == 3 and AN.memory_cap(2.5, 2, 1.3) == 0
    r = AN.analyse(ents, mem_available_gb=9.0)                          # c_mem 5: levels 1-4 allowed; best 3.5
    assert r["memory"]["c_mem"] == 5 and r["recommendation"]["c"] == 4
    r = AN.analyse(ents, mem_available_gb=12.0)                         # c_mem 7: 6 allowed, 3.5 >= 0.9 x 3.6
    assert r["recommendation"]["c"] == 4 and r["recommendation"]["throughput_max_c"] == 6
    r = AN.analyse(ents, mem_available_gb=6.0)                          # c_mem 3
    assert r["recommendation"]["c"] == 3
    r = AN.analyse(ents, mem_available_gb=2.5)
    assert r["recommendation"]["c"] is None
    assert r["by_memory"]["8.0"] == {"c_mem": 4, "recommended_c": 4}
    flat = AN.analyse(curve({1: 1.0, 2: 1.3, 3: 1.4, 4: 1.45}))         # D48 D-1: S(2) < 1.5 -> c = 1
    assert flat["recommendation"]["c"] == 1 and "D-1" in flat["recommendation"]["reason"]
    sat = AN.analyse(curve({1: 1.0, 2: 1.6, 3: 2.0, 4: 2.1}))           # 2.0 >= 0.9 x 2.1 -> 3
    assert sat["recommendation"]["c"] == 3


def test_nearest_scenario_and_calendar():
    r = AN.analyse(curve({1: 1.0, 2: 1.25, 4: 1.5}, rtf1=0.08))
    assert r["nearest_d48_scenario"] == {"2": "pessimistic", "4": "pessimistic"}
    r = AN.analyse(curve({1: 1.0, 2: 1.9, 4: 3.4}, rtf1=0.08), mem_available_gb=9.0)
    assert r["nearest_d48_scenario"] == {"2": "optimistic", "4": "optimistic"}
    cal = r["calendar"]
    assert cal["c"] == 4
    rows = {(x["basis"][:5], x["solves"]): x for x in cal["rows"]}
    h1 = AN.SIM_S_SOLVE / 0.08 / 3600
    assert rows[("bench", 30)]["machine_days"] == pytest.approx(30 * h1 / 3.4 / 24)
    assert rows[("D48 6", 100)]["machine_days"] == pytest.approx(100 * 6.4 / 3.4 / 24)


def test_invalid_entries_excluded():
    ents = curve({1: 1.0, 2: 1.8, 4: 3.0})
    ents.append(mk_entry(3, 4, [0.07] * 4, status="aborted_low_mem"))
    ents.append(mk_entry(3, 2, [0.06, 0.06], sim=50.0))                # a different workload
    bad = mk_entry(3, 1, [0.07], exit_code=1)
    ents.append(bad)
    ents.append({**mk_entry(4, 3, [0.05] * 3), "workers": mk_entry(4, 3, [0.05] * 2)["workers"]})
    r = AN.analyse(ents)
    reasons = {x["entry"]: " ".join(x["reasons"]) for x in r["invalid"]}
    assert set(reasons) == {"r3_c4", "r3_c2", "r3_c1", "r4_c3"}
    assert "status aborted_low_mem" in reasons["r3_c4"] and "workload" in reasons["r3_c2"]
    assert r["n_valid"] == 6 and r["levels"]["4"]["n"] == 2


def test_pooled_reference_when_rep_lacks_c1():
    ents = [e for e in curve({1: 1.0, 2: 1.8}) if e["entry"] != "r2_c1"]
    r = AN.analyse(ents)
    assert r["levels"]["2"]["pairing"] == ["paired", "pooled"]
    assert r["levels"]["2"]["point"] == pytest.approx(1.8)


def test_insufficient_without_c1():
    r = AN.analyse([e for e in curve({1: 1.0, 2: 1.8}) if e["c"] != 1])
    assert r["verdict"].startswith("insufficient")


def test_foreign_load_caveat():
    ents = curve({1: 1.0, 2: 1.8})
    ents[0]["summary"]["foreign_busy_cores_mean"] = 5.0
    assert any("foreign CPU load" in c for c in AN.analyse(ents)["caveats"])


def test_main_on_run_folder(tmp_path, capsys):
    for e in curve({1: 1.0, 2: 1.7, 3: 2.3, 4: 2.8}):
        d = tmp_path / "runs" / e["entry"]
        d.mkdir(parents=True)
        (d / "result.json").write_text(json.dumps(e))
    stale = tmp_path / "runs" / "r1_c2.interrupted.1"
    stale.mkdir()
    (stale / "result.json").write_text(json.dumps(mk_entry(1, 2, [0.001, 0.001])))
    assert AN.main([str(tmp_path), "--mem-available-gb", "9"]) == 0
    res = json.loads((tmp_path / "analysis.json").read_text())
    assert res["n_entries"] == 8 and res["levels"]["2"]["point"] == pytest.approx(1.7)
    assert res["recommendation"]["c"] == 4
    assert "rtf1 pooled" in capsys.readouterr().out
