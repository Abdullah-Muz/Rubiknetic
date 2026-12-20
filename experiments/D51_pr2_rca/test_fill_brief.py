"""Tests of fill_brief.py on SYNTHETIC report JSONs, prediction files and t10 tables in tmp_path. No PR2 record, no
file under pilot_r2/ and no simulation; the real draft brief is read (never written). Expected numbers are computed
here independently (math.comb sums, closed forms) or taken from published values in the G6 reliability note.
Run (WSL, repo root):

  python -B -m pytest -p no:cacheprovider -o addopts="" -q experiments/D51_pr2_rca/test_fill_brief.py
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import copy  # noqa: E402
import csv  # noqa: E402
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("fill_brief", HERE / "fill_brief.py")
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)
DRAFT = HERE.parents[1] / "docs" / "G4_SCOPE_DECISION_BRIEF_DRAFT.md"
SEEDS = list(range(28151, 28161))
NOW = "2026-12-20T09:30:00Z"
CHECKER_SHA = hashlib.sha256((HERE / "check_predictions_t5_t7.py").read_bytes()).hexdigest()


# ------------------------------------------------------------------------------------------ independent arithmetic
def tail_ge(k, n, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


def cp_ref(k, n, conf=0.95):
    """Clopper-Pearson by plain bisection on math.comb sums (independent of fill_brief's log-space code)."""
    a = (1 - conf) / 2

    def bis(f):
        lo, hi = 0.0, 1.0
        for _ in range(100):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if f(mid) else (lo, mid)
        return (lo + hi) / 2
    lo = 0.0 if k == 0 else bis(lambda p: tail_ge(k, n, p) < a)
    hi = 1.0 if k == n else bis(lambda p: 1 - tail_ge(k + 1, n, p) > a)
    return lo, hi


def test_clopper_pearson_published_values():
    # G6 reliability note (RELIABILITY_UPDATE_PR2_INTERIM.md §0, §2.3, §3) and D51 §3
    for (k, n), (lo, hi) in {(3, 150): (0.41, 5.73), (1, 150): (0.02, 3.66), (9, 266): (1.56, 6.33),
                             (6, 116): (1.92, 10.92), (4, 6): (22.28, 95.67), (2, 6): (4.33, 77.72)}.items():
        a, b = F.clopper_pearson(k, n)
        assert (round(100 * a, 2), round(100 * b, 2)) == (lo, hi), (k, n)
    assert round(100 * F.clopper_pearson(0, 81)[1], 1) == 4.5
    assert round(100 * F.upper_one_sided(0, 81), 1) == 3.6
    assert round(F.clopper_pearson(16, 20)[0], 2) == 0.56 and round(F.clopper_pearson(16, 20, 0.90)[0], 2) == 0.60
    for k, n in ((0, 155), (6, 283), (2, 283), (5, 10)):
        assert all(abs(x - y) < 1e-6 for x, y in zip(F.clopper_pearson(k, n), cp_ref(k, n)))
    assert abs(F.p_at_least(16, 20, 0.667) - 0.15) < 0.01 and abs(F.p_at_least(16, 20, 0.83) - 0.75) < 0.01


# ------------------------------------------------------------------------------------------ synthetic inputs
HOLD = {s: ("straddle" if s % 2 else "c1") for s in SEEDS}
FULL = {"b_receive": 8, "a_receive": 7, "turn": 6, "carry": 9}          # 30 ops


def tour(seed, *, pass_=True, attempted=None, failed=None, stop=None, turns=(), failures=(), ops_completed=None):
    att = attempted or FULL
    fl = failed or {}
    pk = {k: {"attempted": att[k], "failed": fl.get(k, 0)} for k in FULL}
    i = f"PR2/s{seed}"
    t = {"id": i, "seed": seed, "hold": HOLD[seed], "n_ops": 30,
         "ops_completed": ops_completed if ops_completed is not None else 30, "handoffs_planned": 15,
         "handoffs_completed": 15 if not stop else 7, "safe_stop": stop, "pass": pass_, "per_op_kind": pk,
         "missed_detections": {"n": 0}}
    a = {"id": i, "pass_": pass_, "failure_ids": {}, "failures": list(failures)}
    for s in failures:
        fid = s[1:s.index("]")]
        a["failure_ids"][fid] = a["failure_ids"].get(fid, 0) + 1
    gturns = [{"tag": f"t{2 * j + 2}", "op": 2 + 4 * j, "commanded": "U", "criteria_5.2_failures": []} for j in range(6)]
    for tag, op, f in turns:
        gturns.append({"tag": tag, "op": op, "commanded": "D2", "criteria_5.2_failures": list(f)})
    g = {"id": i, "turns": gturns, "final_state": {"eq_full_sequence": not stop}}
    return t, a, g


def scenario():
    """6 of 10 pass. Hand count: exposure 8 x 30 + 12 + 21 = 273 ops + 10 t0 = 283; tour-ending 2 (s28153 op 11,
    s28159 op 20); limit excess on completed turns 3 (s28151 t18, s28153 t2, s28157 t6; s28159's turn failure is its
    stopped op, counted once); retry at another handoff 1 (s28157 handoff 3): any = 6."""
    T = {}
    T[28151] = tour(28151, pass_=False, turns=[("t18", 27, ["[5.2 core-rot] t18 2.195 deg > 2.0",
                                                            "[5.2 drift] t18 1.391 deg > 1.0"])],
                    failures=["[5.2 core-rot] t18 2.195 deg > 2.0", "[5.2 drift] t18 1.391 deg > 1.0",
                              "[5.4 missed-detections] missed_detections = [{'turn': 't18'}]"])
    st3 = {"reason": "A2/I1 failed", "op": 11, "k": 7, "state": "KNOWN", "op_kind": "b_receive"}
    T[28153] = tour(28153, pass_=False, attempted={"b_receive": 4, "a_receive": 3, "turn": 2, "carry": 3},
                    failed={"b_receive": 1}, stop=st3, ops_completed=11,
                    turns=[("t2", 3, ["[5.2 core-rot] t2 2.155 deg > 2.0"])],
                    failures=["[5.2 core-rot] t2 2.155 deg > 2.0", "[5.1 ops-recorded] SAFE_STOP ... not allowed",
                              "[5.3 retries] handoff 7: retry in a clean tour", "[5.4 ops-completed] 11 of 30",
                              "[5.4 safe-stop] safe_stop = ...", "[5.4 final-state] final_observed_state != ..."])
    T[28157] = tour(28157, pass_=False, turns=[("t6", 9, ["[5.2 drift] t6 1.050 deg > 1.0"])],
                    failures=["[5.2 drift] t6 1.050 deg > 1.0", "[5.3 retries] handoff 3: retry in a clean tour"])
    st9 = {"reason": "FT_STOP", "op": 20, "k": 10, "state": "KNOWN", "op_kind": "turn"}
    T[28159] = tour(28159, pass_=False, attempted={"b_receive": 6, "a_receive": 5, "turn": 4, "carry": 6},
                    failed={"turn": 1}, stop=st9, ops_completed=20,
                    turns=[("t12", 20, ["[5.2 guard] t12 jam_stop fired in a clean tour"])],
                    failures=["[5.2 guard] t12 jam_stop fired in a clean tour", "[5.1 ops-recorded] SAFE_STOP x",
                              "[5.4 ops-completed] 20 of 30", "[5.4 safe-stop] y", "[5.4 final-state] z"])
    for s in SEEDS:
        T.setdefault(s, tour(s))
    tours = [T[s][0] for s in SEEDS]
    att = sum(sum(v["attempted"] for v in t["per_op_kind"].values()) for t in tours)
    fail = sum(sum(v["failed"] for v in t["per_op_kind"].values()) for t in tours)
    return {
        "meta": {"tool": "synthetic"},
        "status": {"run_state": {"state": "COMPLETE", "why": "10 of 10 records"}},
        "pilot": {"label": "PR2", "seeds": list(SEEDS), "holds": [HOLD[s] for s in SEEDS]},
        "a_verdict_criteria": {"verdict": {"status": "NOT PASSED"}, "d8_judged_summary": {"gate": "PASS"},
                               "per_trial": [T[s][1] for s in SEEDS]},
        "b_kill_resume": {"logs": {"pilot_done_mtime_utc": "2026-12-20T07:12:00+00:00"}},
        "e_carry_slip": {"summary": {"n_rca_required": 0}},
        "g_labels_turns_oracle": {"per_trial": [T[s][2] for s in SEEDS]},
        "h_round2": {"counting": {"trial_seeds": list(SEEDS),
                                  "all": {"n_tours": 10, "n_pass": 6, "n_fail": 4, "n_not_evaluated": 0,
                                          "per_op": {"all": {"attempted": att, "failed": fail}}}},
                     "tours": tours, "kill_resume_check": {"overall": "PASS"}},
    }


def write_csv(p: Path, rows: list[dict]) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def tables(d: Path) -> None:
    turns, hd = [], []
    for sset, trials in (("PR2", [f"s{s}" for s in SEEDS]), ("D10", [f"s{s}" for s in range(28145, 28151)])):
        for j, tr in enumerate(trials):
            hold = "straddle" if (int(tr[1:]) % 2) == (1 if sset == "PR2" else 0) else "c1"
            for k in range(3):
                turns.append({"set": sset, "trial": tr, "hold": hold, "core_rot_deg": 0.5 + 0.1 * ((j + k) % 4),
                              "drift_deg": 0.2 + 0.05 * k})
                hd.append({"set": sset, "trial": tr, "hold": hold, "rule": "A2", "recv": "B",
                           "aperture_end_mm": (55.7 if hold == "straddle" else 55.2) + 0.05 * ((j + k) % 3)})
    write_csv(d / "tables" / "turns.csv", turns)
    write_csv(d / "tables" / "handoff_decisions.csv", hd)


def predictions(d: Path, tdir: str) -> tuple[Path, Path]:
    new = [f"s{s}" for s in range(28157, 28161)]
    p14 = {"label": "synthetic", "tables_dir": tdir, "new_trials": new,
           "T1": {"outcome": "HELD", "straddle_minus_c1_mm": 0.52, "n_straddle": 14, "n_c1": 12},
           "T2": {"outcome": "FALSIFIED", "corr": 0.41, "slope_mm_per_deg": 0.22, "n": 14},
           "T3": {"outcome": "HELD", "corr_z0_dz": -0.45, "corr_y0_dy_plus_x": -0.7, "n_all": 22, "n_plus_x": 6},
           "T4": {"outcome": "HELD", "new_failures": [{"trial": "s28157", "tag": "t6", "core_rot_deg": 1.2,
                                                         "drift_deg": 1.05, "offset_along_axis_deg": 1.31}]}}
    p57 = {"label": "synthetic", "tables_dir": tdir, "new_trials": new, "new_trials_with_rows": new, "n_new_turns": 22,
           "checker_sha256": CHECKER_SHA, "unscored_new_turns": [],
           "T5a": {"outcome": "HELD", "mean_y_half_deg": 1.2, "mean_quarter_deg": 0.5, "diff_deg": 0.7, "n_y_half": 5,
                   "n_quarter": 6},
           "T5b": {"outcome": "UNDECIDABLE", "n_plus_x_prime": 2, "why": "fewer than 4 new +x prime turns"},
           "T5c": {"outcome": "HELD", "corr_core_r0": 0.05, "n_y_half": 5,
                   "per_side_descriptive": {"+y": {"n": 3, "corr_core_r0": 0.1}, "-y": {"n": 2, "corr_core_r0": None}}},
           "T6": {"outcome": "FALSIFIED", "slope": 0.98, "sd_ratio": 1.02, "n": 22},
           "T7": {"outcome": "NOT_TESTED", "turns": [], "why": "no new turn with core rotation > 1.5 deg"}}
    a, b = d / "p14.json", d / "p57.json"
    a.write_text(json.dumps(p14))
    b.write_text(json.dumps(p57))
    return a, b


@pytest.fixture
def env(tmp_path):
    t10 = tmp_path / "t10"
    tables(t10)
    p14, p57 = predictions(tmp_path, str(t10))
    rep = tmp_path / "report.json"
    rep.write_text(json.dumps(scenario()))
    return {"tmp": tmp_path, "rep": rep, "p14": p14, "p57": p57, "out": tmp_path / "out" / "FILLED.md", "t10": t10}


def run(e, *extra, report=None):
    return F.main([str(report or e["rep"]), "--predictions", str(e["p14"]), "--predictions-t5t7", str(e["p57"]),
                   "--out", str(e["out"]), "--now", NOW, *extra])


def with_report(e, mutate):
    r = scenario()
    mutate(r)
    p = e["tmp"] / "report_mut.json"
    p.write_text(json.dumps(r))
    return p


# ------------------------------------------------------------------------------------------ tests
def test_complete_report_fills_every_placeholder(env, capsys):
    before = hashlib.sha256(DRAFT.read_bytes()).hexdigest()
    assert "⟦FILL" in DRAFT.read_text(encoding="utf-8")
    assert run(env) == 0
    text = env["out"].read_text(encoding="utf-8")
    assert "⟦FILL" not in text
    assert hashlib.sha256(DRAFT.read_bytes()).hexdigest() == before          # draft never edited
    assert b"\r\n" not in env["out"].read_bytes()
    out = capsys.readouterr().out
    assert "slots/insertions" in out and "no ⟦FILL⟧ left" in out and "draft lines replaced" in out
    # page 1 date, P-200 line, option D
    assert "`PILOT_DONE` written 2026-12-20T07:12:00+00:00" in text
    assert "**The report is not from the `Rubiknetic_wt_g4_pr2_report` worktree" in text   # tmp path here
    assert "5 tours cannot predict 10 of 10" in text
    assert "Final count: **6 of 10 passed** (4 failed, 0 not evaluated);" in text
    assert "run state **COMPLETE**" in text and "kill-and-resume **PASS**; D8 **PASS**." in text
    assert "Mechanical reading of P-200 (1) rows 1-6 from the report (`fill_brief.py`): **FAIL** (rows not holding: " \
           "2, 3, 4)" in text
    assert "(6 of 10 PR2 tours passed every check)" in text
    # table rows of the draft for tours 7-10 and the top-up row
    assert "| s28157 | straddle | FAIL | turn t6 (D2, op 9): drift 1.050 deg > 1.0 |" in text
    assert "| s28158 | c1 | PASS |  |" in text
    assert "| s28159 | straddle | FAIL | turn t12 (D2, op 20): guard jam_stop fired in a clean tour |" in text
    assert "SAFE_STOP \"FT_STOP\"" in text
    assert "not in the trial list (the report's seeds are exactly 28151-28160)" in text
    # predictions T1-T7
    assert "| **HELD**: straddle − c1 = 0.520 mm (n 14 / 12) |" in text
    assert "**FALSIFIED**: corr 0.41, slope 0.220 mm/° (n 14)" in text
    assert "s28157 t6: core 1.200°, drift 1.050°, offset along axis 1.310°" in text
    assert "**UNDECIDABLE** (fewer than 4 new +x prime turns)" in text
    assert "**NOT_TESTED** (no new turn with core rotation > 1.5 deg)" in text
    assert f"T5-T7 were scored by `check_predictions_t5_t7.py` (sha256 `{CHECKER_SHA[:16]}`, from the T5-T7 output; " \
           f"same as the file in this worktree" in text                     # L4: read from the output, not hard-coded
    assert "Every new tour contributed scorable turns (22 in all)." in text
    # replays not given
    assert text.count(f"not run when this brief was filled ({NOW})") == 4
    # the per-tour table in §1.1a has all 10 tours
    sec = text[text.index("### 1.1a"):text.index("### 1.2")]
    assert all(f"| s{s} |" in sec for s in SEEDS)
    assert "same results as reported at 6 of 10" in sec


def test_numbers_reproduced_against_hand_computation(env):
    assert run(env) == 0
    text = env["out"].read_text(encoding="utf-8")
    # per op: any 6/283, tour-ending 2/283 (scenario docstring)
    lo, hi = cp_ref(6, 283)
    assert f"any failure 6/283 = {100 * 6 / 283:.2f} % [{100 * lo:.2f}, {100 * hi:.2f}] %**" in text
    lo, hi = cp_ref(2, 283)
    assert f"tour-ending only 2/283 = {100 * 2 / 283:.2f} % [{100 * lo:.2f}, {100 * hi:.2f}] %" in text
    assert "2 tour-ending, 3 §5.2 limit excesses on completed turns, 1 handoff retries" in text
    # by hold: c1 0/155 (5 x 30 + 5 t0), straddle 6/128
    up2 = 1 - 0.025 ** (1 / 155)
    up1 = 1 - 0.05 ** (1 / 155)
    assert f"- c1: tours 5 of 5 passed; per operation, any failure 0/155 = 0.00 % [0.00, {100 * up2:.2f}] % " \
           f"(one-sided 95 % upper {100 * up1:.2f} %)" in text
    assert "- straddle: tours 1 of 5 passed; per operation, any failure 6/128" in text
    # tours 6/10: P(10/10), P(30/30), P(>= 16 of 20)
    assert f"P(10 of 10) = {0.6 ** 10 / 1e-3:.1f} × 10^-3, P(30 of 30) = {0.6 ** 30 / 1e-7:.1f} × 10^-7, " \
           f"P(at least 16 of 20) = {tail_ge(16, 20, 0.6):.2f}" in text
    lo, hi = cp_ref(6, 10)
    assert f"tour pass rate 95 % CI [{100 * lo:.1f}, {100 * hi:.1f}] %" in text
    # per-op derived tour pass over m = 31 ops (30 planned + t0)
    p = 6 / 283
    q = (1 - p) ** 31
    assert f"m = 31.0 ops per tour" in text and f"tour pass probability {100 * q:.1f} %" in text
    # G6 projections and the 80 % target
    pstar = 1 - 0.8 ** (1 / 98.4)
    lo, hi = cp_ref(6, 283)
    assert f"10-move scramble (49.7 ops) {100 * (1 - p) ** 49.7:.1f} %" in text
    assert f"full solve (98.4 ops) {100 * (1 - p) ** 98.4:.1f} % [{100 * (1 - hi) ** 98.4:.1f} %, " \
           f"{100 * (1 - lo) ** 98.4:.1f} %]" in text
    assert f"p ≤ {100 * pstar:.3f} %: the final rate is {p / pstar:.1f}× too high (interval " \
           f"{lo / pstar:.1f}-{hi / pstar:.1f}×)" in text
    assert abs(100 * pstar - 0.2265) < 0.001                                  # the G6 note's 0.227 %
    # option B (c1): over 31 ops at the two-sided upper bound
    assert f"over 31.0 ops a tour passes 100.0 % at the point rate and {100 * (1 - up2) ** 31:.1f} % at the " \
           f"two-sided upper bound" in text
    # S6 recomputed on the t10 tables (normal tail of the synthetic c1 core rotation, PR2 + D10)
    assert "recomputed on the t10 tables (PR2 trials s28151-s28160, plus D10)" in text


def test_incomplete_report_refused(env, capsys):
    p = with_report(env, lambda r: r["status"]["run_state"].update(state="INCOMPLETE"))
    assert run(env, report=p) == 2
    assert not env["out"].exists() and "not COMPLETE" in capsys.readouterr().err


@pytest.mark.parametrize("mutate", [
    lambda r: r["pilot"].update(seeds=SEEDS + [28161]),
    lambda r: r["pilot"].update(seeds=SEEDS[:-1]),
    lambda r: r["h_round2"]["counting"].update(trial_seeds=SEEDS[1:] + [28161]),
    lambda r: r["h_round2"]["tours"][9].update(seed=28162),
    lambda r: r["pilot"].update(label="D10"),
])
def test_wrong_seeds_or_label_refused(env, mutate):
    assert run(env, report=with_report(env, mutate)) == 2
    assert not env["out"].exists()


@pytest.mark.parametrize("mutate,msg", [
    (lambda r: r["a_verdict_criteria"]["verdict"].update(status="INVALID"), "outside the P-200 (1) rule"),
    (lambda r: r["a_verdict_criteria"]["d8_judged_summary"].update(gate="NO_RECORDS"), "D8 gate"),
    (lambda r: r.update(h_round2={"error": "boom"}), "section error"),
    (lambda r: r["h_round2"]["kill_resume_check"].update(overall="PENDING"), "kill-and-resume"),
    (lambda r: r["h_round2"]["counting"]["all"]["per_op"]["all"].update(attempted=999), "inconsistent report"),
    (lambda r: r["h_round2"]["tours"][6].update(hold="c1"), "P-196 parity"),
])
def test_outside_rule_or_inconsistent_refused(env, capsys, mutate, msg):
    assert run(env, report=with_report(env, mutate)) == 2
    assert msg in capsys.readouterr().err and not env["out"].exists()


def test_mechanical_pass_refused(env, capsys):
    def allpass(r):
        for x in r["a_verdict_criteria"]["per_trial"]:
            x["pass_"] = True
        for t in r["h_round2"]["tours"]:
            t["pass"] = True
        r["h_round2"]["counting"]["all"].update(n_pass=10, n_fail=0)
        r["a_verdict_criteria"]["verdict"]["status"] = "PASS"
    assert run(env, report=with_report(env, allpass)) == 2
    assert "PASS path" in capsys.readouterr().err


def test_prediction_files_checked(env):
    d = json.loads(env["p14"].read_text())
    bad = copy.deepcopy(d)
    bad["new_trials"] = ["s28157", "s28158", "s28159", "s28160", "s28161"]
    env["p14"].write_text(json.dumps(bad))
    assert run(env) == 2
    bad = copy.deepcopy(d)
    del bad["T4"]["outcome"]
    env["p14"].write_text(json.dumps(bad))
    assert run(env) == 2
    bad = copy.deepcopy(d)
    bad["tables_dir"] = str(env["tmp"] / "elsewhere")
    env["p14"].write_text(json.dumps(bad))
    assert run(env) == 2
    env["p14"].write_text(json.dumps(d))
    assert run(env) == 0


def test_output_guards(env):
    env["out"].parent.mkdir(parents=True)
    env["out"].write_text("user work")
    assert run(env) == 2 and env["out"].read_text() == "user work"           # never overwritten
    assert F.main([str(env["rep"]), "--predictions", str(env["p14"]), "--predictions-t5t7", str(env["p57"]),
                   "--out", str(DRAFT)]) == 2                                  # the draft is never the output
    pr = env["tmp"] / "pilot_r2" / "r.json"
    pr.parent.mkdir()
    pr.write_text(env["rep"].read_text())
    env["out"].unlink()
    assert run(env, report=pr) == 2 and not env["out"].exists()


def test_pilot_r2_output_refused(env):
    assert F.main([str(env["rep"]), "--predictions", str(env["p14"]), "--predictions-t5t7", str(env["p57"]),
                   "--out", str(env["tmp"] / "pilot_r2" / "x.md"), "--now", NOW]) == 2
    assert not (env["tmp"] / "pilot_r2").exists()


def test_leftover_or_changed_draft_refused(env, capsys):
    d = DRAFT.read_text(encoding="utf-8")
    extra = env["tmp"] / "draft_extra.md"
    extra.write_text(d + "\nA new slot: `⟦FILL: something⟧`\n", encoding="utf-8")
    assert run(env, "--draft", str(extra)) == 2
    assert "placeholders would remain unfilled" in capsys.readouterr().err and not env["out"].exists()
    changed = env["tmp"] / "draft_changed.md"
    changed.write_text(d.replace("| s28158 | c1 | `⟦FILL⟧`", "| s28158 | c1 | x"), encoding="utf-8")
    assert run(env, "--draft", str(changed)) == 2
    assert "draft slot" in capsys.readouterr().err


def test_unattributed_failure_marks_lower_bound(env):
    def add(r):
        r["a_verdict_criteria"]["per_trial"][6]["failures"].append("[5.3 contacts] phase C2_carry#2: robot_stand = 1")
    assert run(env, report=with_report(env, add)) == 0
    text = env["out"].read_text(encoding="utf-8")
    assert "(LOWER BOUND, see below)" in text and "1 criteria failure id(s) not attributed" in text
    assert "robot_stand = 1" in text


def test_interim_mismatch_flagged(env):
    def flip(r):
        r["a_verdict_criteria"]["per_trial"][1]["pass_"] = False
        r["h_round2"]["tours"][1]["pass"] = False
        r["h_round2"]["counting"]["all"].update(n_pass=5, n_fail=5)
    assert run(env, report=with_report(env, flip)) == 0
    assert "**MISMATCH: s28152 (interim PASS, final FAIL)" in env["out"].read_text(encoding="utf-8")


def test_replay_dir(env):
    rd = env["tmp"] / "replays"
    (rd / "Q1").mkdir(parents=True)
    (rd / "Q2").mkdir(parents=True)
    (rd / "Q1" / "d51_checks.json").write_text(json.dumps({
        "V1": {"ok": True}, "V2": {"ok": True},
        "turn": {"P1a": "drag (>= 50 % in roll)", "P1a_roll_fraction": 0.72, "P1b": "mixed",
                 "P1b_layer_minus1_dyaw": 0.41, "P1b_core_dz": 1.62}}))
    (rd / "Q2" / "d51_checks.json").write_text(json.dumps({"V1": {"ok": False}}))
    assert run(env, "--replay-dir", str(rd)) == 0
    text = env["out"].read_text(encoding="utf-8")
    assert "V1 ok; V2 ok; P1a drag (>= 50 % in roll) (roll fraction 0.72); P1b mixed (layer −1 +0.41°, core +1.62°)" \
           in text
    assert "| **VOID**: V1 failed" in text
    assert text.count(f"not run when this brief was filled ({NOW})") == 2      # Q1c, Q2c


def test_missing_t10_tables_refused(env, capsys):
    (env["t10"] / "tables" / "handoff_decisions.csv").unlink()
    assert run(env) == 2 and "missing" in capsys.readouterr().err


def test_t5t7_file_without_checker_hash_or_rows_refused(env, capsys):
    d = json.loads(env["p57"].read_text())
    for key in ("checker_sha256", "new_trials_with_rows"):
        bad = copy.deepcopy(d)
        del bad[key]
        env["p57"].write_text(json.dumps(bad))
        assert run(env) == 2 and key in capsys.readouterr().err and not env["out"].exists()
    d["checker_sha256"] = "0" * 64                                          # another checker version: stated, not hidden
    env["p57"].write_text(json.dumps(d))
    assert run(env) == 0
    assert "(sha256 `0000000000000000`, from the T5-T7 output; **DIFFERENT from** the file" in \
        env["out"].read_text(encoding="utf-8")


def test_tables_dir_must_be_the_predictions_folder(env, capsys):
    other = env["tmp"] / "other_t10"
    tables(other)
    assert run(env, "--tables-dir", str(other)) == 2 and "L6" in capsys.readouterr().err
    assert run(env, "--tables-dir", str(env["t10"])) == 0


def test_outcome_notes_and_unscored_turns_shown(env):
    d = json.loads(env["p57"].read_text())
    d["T5c"]["reading_dependent"] = True
    d["T5c"]["outcome_note"] = "T5c reading-dependent: per-side value of +y (n >= 5) lies on the other side of 0.3"
    d["T7"]["outcome_note"] = "NOT_TESTED on scorable turns; 1 unscored new turn(s) (no turn_pose.csv row), 1 of them"
    d["unscored_new_turns"] = [{"trial": "s28159", "tag": "t9", "core_rot_deg": 2.6}]
    env["p57"].write_text(json.dumps(d))
    assert run(env) == 0
    text = env["out"].read_text(encoding="utf-8")
    assert "(T5c reading-dependent: per-side value of +y" in text and "(NOT_TESTED on scorable turns; 1 unscored" in text
    assert "**1 new turn(s) without a `turn_pose.csv` row were not scored** (T7 is reported on scorable turns): " \
           "s28159 t9 core 2.600°." in text
