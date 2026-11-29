"""Tests for the G3 pilot analysis script `experiments/G3_env/pilot_analysis/analyze_pilot.py`.

Synthetic data only (no MuJoCo, no SB3, standard library only); runs in about a second. Run in WSL:

    ~/.venvs/rubiknetic/bin/python -m pytest -q tests/test_g3_pilot_analysis.py
"""
from __future__ import annotations

import csv
import json
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

PA_DIR = Path(__file__).resolve().parents[1] / "experiments" / "G3_env" / "pilot_analysis"
sys.path.insert(0, str(PA_DIR))

import analyze_pilot as A  # noqa: E402

HEADER = ["phase", "timesteps", "wall_s", "env", "seed", "moves", "mis_bound_deg", "g2_pass", "return", "decisions",
          "early_terminal", "void"]


def row(phase, ts, wall, env, seed, g2="True", mis=4.5, ret=5.0, dec=215, early="", void=""):
    return [phase, ts, wall, env, seed, "U U U", mis, g2, ret, dec, early, void]


def csv_text(rows, partial_tail: str | None = None) -> str:
    import io
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(HEADER)
    for r in rows:
        w.writerow(r)
    return buf.getvalue() + (partial_tail or "")


def parse(rows):
    return A.parse_episodes_text(csv_text(rows))[0]


# ---------------------------------------------------------------------------------------------------- statistics
def test_wilson_known_values():
    lo, hi = A.wilson(0, 10)
    assert lo == 0.0 and hi == pytest.approx(A.Z95 ** 2 / (10 + A.Z95 ** 2), abs=1e-12)   # 0.2775
    lo, hi = A.wilson(10, 10)
    assert hi == pytest.approx(1.0, abs=1e-12) and lo == pytest.approx(10 / (10 + A.Z95 ** 2), abs=1e-12)
    lo, hi = A.wilson(24, 33)                       # P-150's B0 rate
    assert lo < 24 / 33 < hi and lo == pytest.approx(0.5579, abs=1e-3) and hi == pytest.approx(0.8494, abs=1e-3)
    assert all(math.isnan(v) for v in A.wilson(0, 0))


def test_mcnemar_exact():
    assert A.mcnemar_exact(0, 0) == 1.0
    assert A.mcnemar_exact(6, 0) == pytest.approx(2 / 64)
    assert A.mcnemar_exact(0, 6) == A.mcnemar_exact(6, 0)            # symmetric
    assert A.mcnemar_exact(5, 1) == pytest.approx(2 * 7 / 64)
    assert A.mcnemar_exact(3, 3) == 1.0                              # capped at 1
    assert A.mcnemar_exact(5, 0) == pytest.approx(2 / 32)            # 0.0625: not significant
    assert A.min_discordant_for_significance() == 6
    # against an independent brute-force sign test: P(|X - n/2| >= |b - n/2|)
    for b, c in [(7, 2), (9, 3), (1, 8), (4, 4), (10, 0)]:
        n = b + c
        p = sum(math.comb(n, i) for i in range(n + 1) if abs(i - n / 2) >= abs(b - n / 2) - 1e-12) / 2 ** n
        assert A.mcnemar_exact(b, c) == pytest.approx(min(1.0, p))


def test_mis_bin_edges():
    assert A.mis_bin(3.0) == "3-4" and A.mis_bin(3.999) == "3-4" and A.mis_bin(4.0) == "4-5"
    assert A.mis_bin(5.5) == "5-6" and A.mis_bin(6.0) == "5-6"
    assert A.mis_bin(2.9) == "other" and A.mis_bin(None) is None


def test_ols_slope_exact_line():
    s = A.ols_slope([0, 1, 2, 3], [1, 3, 5, 7])
    assert s["slope"] == pytest.approx(2.0) and s["se"] == pytest.approx(0.0, abs=1e-12)
    assert A.ols_slope([1, 1, 1], [0, 1, 0]) is None


# ---------------------------------------------------------------------------------------------------- parsing
def test_row_classification_and_partial_line():
    text = csv_text([row("prefill", 0, 10, 0, 100, g2="True"),
                     row("prefill", 0, 11, 1, 101, g2="False"),
                     row("train", 8, 12, 0, 102, g2="", early="contact|pen", dec=40),
                     row("train", 16, 13, 1, 103, g2="", void="error", dec=20)],
                    partial_tail="train,24,14,0,104,U U U,4.1,Tr")
    rows, notes = A.parse_episodes_text(text)
    assert notes["dropped_partial_last_line"] and len(rows) == 4
    assert [r["outcome"] for r in rows] == ["pass", "fail", "fail", "void"]
    assert rows[2]["early_terminal"] == ["contact", "pen"]
    s = A.summarise(rows)
    assert (s["scored"], s["pass"], s["early_terminal"], s["void_mid_episode"]) == (3, 1, 1, 1)
    assert s["early_reasons"]["contact"] == 1 and s["early_reasons"]["pen"] == 1 and s["g2_fail_natural_end"] == 1


def test_empty_and_header_only():
    assert A.parse_episodes_text("")[0] == []
    assert A.parse_episodes_text(",".join(HEADER) + "\n")[0] == []


# ---------------------------------------------------------------------------------------------------- void logic
def test_seed_gap_voids_no_prefill():
    # 2 envs, lo = 100: env 0 takes 100, 102, 104, ...; env 1 takes 101, 103, 105, ...
    rows = parse([row("train", 2, 1, 0, 100), row("train", 4, 2, 1, 103),     # 101 void (leading, env 1)
                  row("train", 6, 3, 0, 104),                                  # 102 void
                  row("train", 8, 4, 1, 105), row("train", 10, 5, 0, 110)])   # 106, 108 void
    v = A.infer_void_starts(rows, n_envs=2, seed_lo=100, had_prefill=False)
    assert sorted(x["seed"] for x in v["voids"]) == [101, 102, 106, 108]
    assert v["abandoned"] == [] and v["anomalies"] == []
    assert v["per_env"][0]["void_starts"] == 3 and v["per_env"][1]["void_starts"] == 1
    # trailing (in-progress) seeds leave no gap and are not counted
    assert all(x["seed"] < 110 for x in v["voids"])


def test_seed_gap_prefill_boundary_one_abandoned_per_env():
    rows = parse([row("prefill", 0, 1, 0, 100), row("prefill", 0, 1, 1, 101),
                  row("train", 8, 5, 0, 104),          # gap {102}: the abandoned episode, no void
                  row("train", 8, 5, 1, 107)])         # gap {103, 105}: 1 abandoned + 1 void (phase "boundary")
    v = A.infer_void_starts(rows, n_envs=2, seed_lo=100, had_prefill=True)
    assert len(v["abandoned"]) == 2 and all(a["reason"] == "prefill_to_train_reset" for a in v["abandoned"])
    assert len(v["voids"]) == 1 and v["voids"][0]["phase"] == "boundary" and v["voids"][0]["env"] == 1
    assert v["anomalies"] == []


def test_seed_gap_boundary_env_without_prefill_rows():
    # env 1's first episode was still running when the pre-fill ended: its seed 101 is the abandoned one
    rows = parse([row("prefill", 0, 1, 0, 100), row("train", 8, 5, 0, 102), row("train", 8, 5, 1, 103)])
    v = A.infer_void_starts(rows, n_envs=2, seed_lo=100, had_prefill=True)
    assert v["voids"] == []
    assert len(v["abandoned"]) == 1 and v["abandoned"][0]["env"] == 1


def test_seed_gap_missing_boundary_skip_is_flagged():
    rows = parse([row("prefill", 0, 1, 0, 100), row("train", 8, 5, 0, 102)])   # no seed skipped: unexpected
    v = A.infer_void_starts(rows, n_envs=2, seed_lo=100, had_prefill=True)
    assert any("boundary" in a for a in v["anomalies"])


def test_seed_gap_resume_skips_and_anomalies():
    rows = parse([row("train", 2, 1, 0, 100), row("train", 4, 2, 0, 106)])     # 102 resume-abandoned, 104 void
    v = A.infer_void_starts(rows, 2, 100, False, known_skips={(0, 102): "abandoned_on_resume"})
    assert [x["seed"] for x in v["voids"]] == [104]
    assert v["abandoned"] == [{"env": 0, "seed": 102, "reason": "abandoned_on_resume"}]
    bad = parse([row("train", 2, 1, 0, 101), row("train", 4, 2, 0, 104), row("train", 6, 3, 0, 102)])
    v = A.infer_void_starts(bad, 2, 100, False)
    assert any("not in this environment's sequence" in a for a in v["anomalies"])
    assert any("not increasing" in a for a in v["anomalies"])


def test_resume_log_parsing(tmp_path):
    (tmp_path / "resume_log.jsonl").write_text(
        json.dumps({"event": "resume", "skipped_in_progress": [{"env": 1, "seed": 205, "steps": 3}]}) + "\n"
        + json.dumps({"event": "ppo_rollout_discarded",
                      "episodes_discarded": [["train", 10, 1.0, 0, 300, "U", 4.0, True, 1, 9, "", ""]]}) + "\n"
        + "not json\n")
    sk = A.load_resume_skips(tmp_path)
    assert sk == {(1, 205): "abandoned_on_resume", (0, 300): "ppo_rollout_discarded"}


# ---------------------------------------------------------------------------------------------------- paired test
def write_ep(d: Path, seed: int, kind: str, mis=4.5, moves="U U U", ret=1.0, reasons=None):
    rec = {"seed": seed, "rewards": [ret], "episode_spec": {"seed": seed, "mis_bound_deg": mis, "moves": moves}}
    if kind in ("pass", "fail"):
        rec.update(terminated=True, truncated=False,
                   info={"seed": seed, "g2_pass": kind == "pass", "fail_reasons": reasons or [], "decisions": 215})
    elif kind == "void":
        rec.update(void_start=f"start {seed}: ['start: cubie penetration 0.8 mm']", rewards=[])
    elif kind == "trunc":
        rec.update(terminated=False, truncated=True, info={"seed": seed, "void": "error", "decisions": 30})
    d.mkdir(parents=True, exist_ok=True)
    (d / f"ep_{seed}.json").write_text(json.dumps(rec))


def make_banks(tmp_path):
    b0, ev = tmp_path / "b0", tmp_path / "ev"
    plan = {  # seed: (B0, pilot)
        10: ("pass", "pass"), 11: ("pass", "pass"), 12: ("fail", "pass"), 13: ("fail", "pass"),
        14: ("fail", "pass"), 15: ("pass", "fail"), 16: ("fail", "fail"), 17: ("void", "void"),
        18: ("void", "pass"),        # void in one arm only: excluded and flagged
        19: ("pass", "trunc"),       # truncated pilot: excluded; counts as a failure in the sensitivity line
        20: ("fail", None),          # missing pilot file
    }
    for s, (k0, k1) in plan.items():
        write_ep(b0, s, k0, mis=3.5 if s < 13 else 5.5, ret=1.0, reasons=["move 1 U: ok_core_rot"] if k0 == "fail" else [])
        if k1:
            write_ep(ev, s, k1, mis=3.5 if s < 13 else 5.5, ret=2.0)
    return b0, ev


def test_paired_compare_counts_and_exclusions(tmp_path):
    b0, ev = make_banks(tmp_path)
    p = A.paired_compare(b0, ev, list(range(10, 21)))
    assert (p["a_both_pass"], p["b_b0_fail_pilot_pass"], p["c_b0_pass_pilot_fail"], p["d_both_fail"]) == (2, 3, 1, 1)
    assert p["pairs"] == 7 and p["mcnemar_p"] == pytest.approx(A.mcnemar_exact(3, 1))
    assert p["b0_paired"] == {"pass": 3, "n": 7, "wilson": list(A.wilson(3, 7))}
    assert p["pilot_paired"]["pass"] == 5
    assert sorted(e["seed"] for e in p["excluded"]) == [17, 18, 19, 20]
    assert any("seed 18" in f and "one arm only" in f for f in p["flags"])
    assert not any("seed 17" in f for f in p["flags"])            # void in both arms is expected, not flagged
    sens = p["sensitivity_unscored_pilot_as_fail"]
    assert sens["seeds"] == [19, 20] and (sens["b"], sens["c"]) == (3, 2)   # 19: B0 pass -> c; 20: B0 fail -> d
    assert p["return_diff"]["n"] == 7 and p["return_diff"]["mean"] == pytest.approx(1.0)
    bins = {b["mis_bin_deg"]: b for b in p["by_mis_bin"]}
    assert bins["3-4"]["pairs"] == 3 and bins["5-6"]["pairs"] == 4 and bins["4-5"]["pairs"] == 0
    assert p["b0_all"]["status_counts"] == {"scored": 9, "void_start": 2}
    assert p["pilot_all"]["status_counts"] == {"missing": 1, "scored": 8, "truncated": 1, "void_start": 1}


def test_paired_compare_spec_mismatch_excluded(tmp_path):
    b0, ev = tmp_path / "b0", tmp_path / "ev"
    write_ep(b0, 1, "pass", mis=4.0)
    write_ep(ev, 1, "fail", mis=4.1)
    p = A.paired_compare(b0, ev, [1])
    assert p["pairs"] == 0 and any("start spec differs" in f for f in p["flags"])


def test_real_b0_results_load():
    """The committed B0 reference reads as P-150 states: 33 scored, 24 pass, 7 void (no simulation)."""
    if not A.DEFAULT_B0.exists():
        pytest.skip("B0 results not present")
    r = A.b0_reference_rate(A.DEFAULT_B0, list(range(50000, 50040)))
    assert (r["scored"], r["pass"], r["void_start"], r["missing"]) == (33, 24, 7, 0)


# ---------------------------------------------------------------------------------------------------- end to end
def make_run(tmp_path, with_progress=True, finished=True) -> Path:
    run = tmp_path / "run"
    (run / "sb3_log").mkdir(parents=True)
    cfg = {"steps": 400, "prefill": 80, "n_envs": 2, "seed": 0, "block": "pilot_train", "gamma": 0.995}
    if finished:
        cfg["finished"] = 1.0
        (run / "final_model.zip").write_bytes(b"")
    (run / "config.json").write_text(json.dumps(cfg))
    lo = 200000
    rows, wall = [], 0.0
    nxt = {0: lo, 1: lo + 1}
    for k in range(6):                                  # pre-fill: 3 episodes per env, B0 pass 50 %
        e = k % 2
        wall += 50
        rows.append(row("prefill", 0, wall, e, nxt[e], g2="True" if k % 2 == 0 else "False", mis=3.2 + 0.5 * k))
        nxt[e] += 2
    nxt = {e: s + 2 for e, s in nxt.items()}           # one abandoned seed per env at the boundary
    nxt[1] += 2                                         # plus one void start on env 1
    for k in range(30):                                 # train: rising pass rate, some early terminals
        e = k % 2
        wall += 40
        ts = 12 + 12 * k
        if k % 7 == 3:
            rows.append(row("train", ts, wall, e, nxt[e], g2="", early="guard", dec=60, ret=-5.5))
        else:
            rows.append(row("train", ts, wall, e, nxt[e], g2="True" if k > 10 or k % 3 == 0 else "False",
                            mis=3.0 + (k % 6) * 0.5, ret=6.0 if k > 10 else -3.0))
        nxt[e] += 2
    (run / "episodes.csv").write_text(csv_text(rows))
    if with_progress:
        with open(run / "sb3_log" / "progress.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["time/total_timesteps", "train/actor_loss", "train/critic_loss", "train/ent_coef",
                        "train/ent_coef_loss", "train/n_updates"])
            for i in range(1, 9):
                w.writerow([50 * i, -1.0 - 0.1 * i, 2.0 / i, 1.0 / (1 + i), "", 50 * i])
    else:
        (run / "sb3_log" / "progress.csv").write_text("")
    return run


def test_end_to_end(tmp_path):
    run = make_run(tmp_path)
    b0, ev = make_banks(tmp_path)
    out = tmp_path / "out"
    A.main(["--run", str(run), "--eval", str(ev), "--b0", str(b0), "--out", str(out), "--seeds", "10", "20",
            "--window", "10", "--ts-bin", "100", "--wall-bin", "300"])
    res = json.loads((out / "summary.json").read_text())
    assert res["prefill"]["scored"] == 6 and res["prefill"]["pass"] == 3
    assert res["train"]["scored"] == 30 and res["train"]["early_terminal"] == 4
    assert res["void_starts"]["total"] == 1 and res["void_starts"]["by_phase"]["boundary"] == 1
    assert res["void_starts"]["abandoned"] == 2 and res["void_starts"]["anomalies"] == []
    assert res["seed_lo"] == 200000 and res["n_envs"] == 2
    assert res["paired"]["pairs"] == 7 and res["sac"]["train/ent_coef"]["n"] == 8
    assert "train/ent_coef_loss" not in res["sac"]                    # empty column: absent, not an error
    assert len(res["train_quarters"]) == 4 and sum(q["scored"] for q in res["train_quarters"]) == 30
    md = (out / "summary.md").read_text()
    assert "UNSCORED" in md and "`FACT`" in md and "`INFERENCE`" in md and "does not recommend a budget" in md
    assert "not finished" not in md
    for f in ("learning_curve.svg", "rolling_pass_by_episode.svg", "rolling_return_by_episode.svg", "throughput.svg",
              "sac_ent_coef.svg", "sac_actor_loss.svg", "sac_critic_loss.svg", "paired_rates.svg"):
        ET.parse(out / f)                                              # well-formed XML
    for f in ("rolling_by_episode.csv", "bins_by_timesteps.csv", "throughput.csv", "void_starts.csv",
              "paired_per_seed.csv", "by_mis_bin_training.csv", "sac_progress.csv"):
        assert (out / f).stat().st_size > 0
    tb = list(csv.DictReader(open(out / "bins_by_timesteps.csv")))
    assert tb[0]["phase"] == "prefill" and sum(int(x["scored"]) for x in tb) == 36
    assert sum(int(x["void_starts"]) for x in tb) == 1


def test_end_to_end_partial_run_without_eval_or_progress(tmp_path):
    run = make_run(tmp_path, with_progress=False, finished=False)
    b0, _ = make_banks(tmp_path)
    out = tmp_path / "out2"
    A.main(["--run", str(run), "--b0", str(b0), "--out", str(out), "--seeds", "10", "20"])
    md = (out / "summary.md").read_text()
    assert "not finished" in md and "No rows yet" in md and "no `--eval` directory" in md
    assert not (out / "paired_rates.svg").exists()
    ET.parse(out / "sac_ent_coef.svg")                                 # "no data yet" placeholder, valid SVG


def test_prefill_only_run(tmp_path):
    run = tmp_path / "r"
    run.mkdir()
    (run / "config.json").write_text(json.dumps({"steps": 100, "prefill": 50, "n_envs": 2, "block": "pilot_train"}))
    (run / "episodes.csv").write_text(csv_text([row("prefill", 0, 10, 0, 200000), row("prefill", 0, 11, 1, 200003)]))
    out = tmp_path / "o"
    res = A.analyse(A.build_parser().parse_args(["--run", str(run), "--out", str(out), "--b0", str(tmp_path / "none")]))
    assert res["void_starts"]["total"] == 1 and res["train"]["scored"] == 0 and res["train_quarters"] == []
    ET.parse(out / "learning_curve.svg")


def test_refuses_output_inside_run(tmp_path):
    run = make_run(tmp_path)
    with pytest.raises(SystemExit):
        A.main(["--run", str(run), "--out", str(run / "analysis")])
    assert not (run / "analysis").exists()
