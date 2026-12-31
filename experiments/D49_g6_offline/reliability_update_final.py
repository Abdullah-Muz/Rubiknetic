"""D49: G6 reliability update from the FINAL PR2 records (10 of 10 tours) + D10 (UNSCORED; offline arithmetic only).

Same per-op attribution and definitions as ``reliability_update.py`` (interim, 6 tours; kept unchanged): exposure n =
executed ops (t0, A->B, B->A, carry, turn, the op a SAFE_STOP ended at included); k_any = ops with >= 1 failure under
the G4 per-op criteria (the G6 solve criterion); k_end = the op a tour's SAFE_STOP ended at; k_limit = k_any - k_end.

New here: all ten PR2 records (s28151-s28160; run state COMPLETE, user confirmed FAIL 7/10); a cross-check against the
D36 final report and the filled G4 scope brief §1.1a; per-hold rates (c1 / straddle, post hoc); solve projections at
the planner op counts of the cost-aware study (``results/cost_aware_solve_study_2026-12-20.json``: L_s = 8 / 10 / 12
and uniform states, first solution vs cost-chosen); the per-op rate needed for 80 % solve success; the zero-failure
exposure that would bound the rate below it; and the clean-solve rule chances. Report:
``RELIABILITY_UPDATE_PR2_FINAL.md``; output ``results/reliability_update_pr2_final_2026-12-20.json``.

Reading is restricted as before: PR2 only ``<tid>.json`` for the ten named tids (never a trace / signals array or
``logs/``); SHA-256 of every input is taken before and after and must agree. No simulation.

Run (WSL, worktree root): PYTHONPATH=src OMP_NUM_THREADS=1 python -B experiments/D49_g6_offline/reliability_update_final.py
    --pr2-dir /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2
    [--d36-report /mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D36_pilot_report/out_pr2_final/pr2_pilot_final.json]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reliability_update as RU  # noqa: E402

from rubiknetic.g6 import stats  # noqa: E402

PR2_TIDS_FINAL = tuple(f"s{s}" for s in range(28151, 28161))
COST_STUDY = HERE / "results" / "cost_aware_solve_study_2026-12-20.json"
OUT_DEFAULT = HERE / "results" / "reliability_update_pr2_final_2026-12-20.json"
STAGES = ("L8", "L10", "L12", "uniform")
CHOICES = ("first", "chosen")                    # chosen = objective "ops" (COST_AWARE_SOLVE_STUDY.md §3)
# FACT: docs/G4_SCOPE_DECISION_BRIEF_FILLED.md §1.1a (branch g4-pr2-rca, baeb035e), computed by fill_brief.py from the
# D36 final report: k_any / n per kind and per hold, tour-ending in "end".
BRIEF_1_1A = {"all": (4, 265), "all_end": (1, 265), "c1": (0, 141), "c1_end": (0, 141), "straddle": (4, 124),
              "straddle_end": (1, 124), "a_to_b": (1, 75), "b_to_a": (0, 74), "turn": (3, 56), "carry": (0, 50),
              "t0": (0, 10), "tours_passed": 7}
# FACT: D36 final report, h_round2 "all" line: per-op failures all 1/255 (t0 not counted; tour-ending only)
D36_ALL_END_EXCL_T0 = (1, 255)
RATES = ("PR2:any", "PR2:end", "PR2_c1:any", "PR2_straddle:any", "PR2_straddle:end", "pooled:any", "D10:any")


# ------------------------------------------------------------------------------------------------------- statistics
def mean_success(p: float, ops: list[int]) -> float:
    """Mean over scrambles of (1 - p)^N_i (ASSUMPTION: independent ops, one uniform rate, no retries)."""
    return sum(RU.solve_success(p, n) for n in ops) / len(ops)


def p_needed_mean(ops: list[int], s: float = RU.S_TARGET) -> float:
    """p with mean_i (1 - p)^N_i = s (bisection; mean success is decreasing in p)."""
    lo, hi = 0.0, 0.5
    for _ in range(200):
        mid = (lo + hi) / 2
        if mean_success(mid, ops) > s:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def zero_failure_ops(p: float, conf: float = RU.CONF) -> int:
    """Smallest n with 0 failures in n ops giving a one-sided exact upper bound <= p: (1 - p)^n <= 1 - conf."""
    return math.ceil(math.log(1 - conf) / math.log(1 - p))


def p_all_pass(p: float, ops_per_tour: float, tours: int) -> float:
    return RU.solve_success(p, ops_per_tour) ** tours


# ------------------------------------------------------------------------------------------------------- inputs
def stage_ops(study: dict) -> dict:
    """Per stage: the planner op counts (incl. t0) and handoffs of the first and the cost-chosen solution per scramble."""
    out = {}
    for st in STAGES:
        recs = [r for r in study["stages"][st]["records"] if r.get("status") == "OK"]
        first = [r["first"] for r in recs]
        chosen = [r["chosen"]["ops"] for r in recs]
        out[st] = {"n": len(recs), "rule": study["stages"][st]["rule"],
                   "first": {"ops": [x["ops_incl_t0"] for x in first], "handoffs": [x["handoffs"] for x in first],
                             "a_to_b": [x["a_to_b"] for x in first]},
                   "chosen": {"ops": [x["ops_incl_t0"] for x in chosen], "handoffs": [x["handoffs"] for x in chosen],
                              "a_to_b": [x["a_to_b"] for x in chosen]}}
    return out


def d36_crosscheck(report: dict, pr2: dict, tally_pr2: dict) -> dict:
    """Compare tour results and the tour-ending count with the D36 final report (FACT, read only)."""
    rep_pass = {str(t["id"]).split("/")[-1]: bool(t["pass"]) for t in report["h_round2"]["tours"]}
    crit_pass = {str(t["id"]).split("/")[-1]: bool(t["pass_"]) for t in report["a_verdict_criteria"]["per_trial"]}
    rep_hold = {str(t["id"]).split("/")[-1]: t["hold"] for t in report["h_round2"]["tours"]}
    ours = {t: x["g4_pass"] for t, x in pr2.items()}
    if crit_pass != rep_pass or rep_hold != {t: x["hold"] for t, x in pr2.items()}:
        rep_pass = {**rep_pass, "_inconsistent_sections_or_holds": True}
    a = tally_pr2["all"]
    n_excl_t0 = a["n"] - tally_pr2["t0"]["n"]
    return {"report_pass_by_tid": rep_pass, "ours_pass_by_tid": ours,
            "tour_results_agree": bool(rep_pass) and rep_pass == ours,
            "tour_ending_excl_t0_ours": [a["k_end"], n_excl_t0], "tour_ending_excl_t0_report": list(D36_ALL_END_EXCL_T0),
            "tour_ending_agrees": (a["k_end"], n_excl_t0) == D36_ALL_END_EXCL_T0}


def brief_crosscheck(tal: dict, pr2: dict) -> dict:
    got = {"all": (tal["PR2"]["all"]["k_any"], tal["PR2"]["all"]["n"]),
           "all_end": (tal["PR2"]["all"]["k_end"], tal["PR2"]["all"]["n"]),
           "c1": (tal["PR2_c1"]["all"]["k_any"], tal["PR2_c1"]["all"]["n"]),
           "c1_end": (tal["PR2_c1"]["all"]["k_end"], tal["PR2_c1"]["all"]["n"]),
           "straddle": (tal["PR2_straddle"]["all"]["k_any"], tal["PR2_straddle"]["all"]["n"]),
           "straddle_end": (tal["PR2_straddle"]["all"]["k_end"], tal["PR2_straddle"]["all"]["n"]),
           **{k: (tal["PR2"][k]["k_any"], tal["PR2"][k]["n"]) for k in RU.KINDS},
           "tours_passed": sum(t["g4_pass"] for t in pr2.values())}
    return {"ours": {k: list(v) if isinstance(v, tuple) else v for k, v in got.items()},
            "brief_1_1a": {k: list(v) if isinstance(v, tuple) else v for k, v in BRIEF_1_1A.items()},
            "agree": got == BRIEF_1_1A}


# ------------------------------------------------------------------------------------------------------- build
def build_final(d10: dict, pr2: dict, study: dict) -> dict:
    pooled = {**d10, **pr2}
    tal = {"D10": RU.tally(d10), "PR2": RU.tally(pr2), "pooled": RU.tally(pooled)}
    for src, tours in (("D10", d10), ("PR2", pr2), ("pooled", pooled)):
        for h in ("c1", "straddle"):
            tal[f"{src}_{h}"] = RU.tally(tours, h)
    est = RU.estimates(tal)
    rule = RU.clean_run_rule()
    sops = stage_ops(study)
    rates = {key: est[key.split(":")[0]][{"any": "any", "end": "end_only"}[key.split(":")[1]]] for key in RATES}

    stage_proj = {}
    for st in STAGES:
        stage_proj[st] = {}
        for ch in CHOICES:
            ops = sops[st][ch]["ops"]
            need = p_needed_mean(ops)
            row = {"n_scrambles": len(ops), "mean_ops": sum(ops) / len(ops), "min_ops": min(ops), "max_ops": max(ops),
                   "mean_handoffs": sum(sops[st][ch]["handoffs"]) / len(ops),
                   "mean_a_to_b": sum(sops[st][ch]["a_to_b"]) / len(ops),
                   "p_needed_for_80pct": need, "zero_failure_ops_to_show_p_needed": zero_failure_ops(need),
                   "rates": {}}
            for key, r in rates.items():
                s_pt = mean_success(r["p"], ops)
                row["rates"][key] = {
                    "S": s_pt, "S_cp95": [mean_success(r["cp95"][1], ops), mean_success(r["cp95"][0], ops)],
                    "S_at_one_sided_upper_p": mean_success(r["cp95_upper_one_sided"], ops),
                    "improvement_needed_x": r["p"] / need, "improvement_needed_x_cp95": [r["cp95"][0] / need,
                                                                                          r["cp95"][1] / need],
                    "p_value_if_S_80pct": RU.binom_sf(r["k"], r["n"], need) if r["k"] > 0 else 1.0,
                    "rule_chances": {f"{x['solves']}/{x['solves'] - x['failures_allowed']}": {
                        "point": RU.p_rule_met(s_pt, x["solves"], x["failures_allowed"]),
                        "cp95_low_p": RU.p_rule_met(mean_success(r["cp95"][0], ops), x["solves"],
                                                    x["failures_allowed"]),
                        "cp95_high_p": RU.p_rule_met(mean_success(r["cp95"][1], ops), x["solves"],
                                                     x["failures_allowed"])} for x in rule}}
            stage_proj[st][ch] = row

    tl = {src: {"pass": sum(t["g4_pass"] for t in tours.values()), "n": len(tours),
                "cp95": list(stats.clopper_pearson(sum(t["g4_pass"] for t in tours.values()), len(tours))),
                "mean_planned_ops": sum(t["planned_ops"] for t in tours.values()) / len(tours)}
          for src, tours in (("D10", d10), ("PR2", pr2))}
    ops_tour = tl["PR2"]["mean_planned_ops"]
    pilot = {key: {"P_tour_pass": RU.solve_success(r["p"], ops_tour),
                   "P_10_of_10": p_all_pass(r["p"], ops_tour, 10)} for key, r in rates.items()}
    pilot["ops_per_tour"] = ops_tour
    pilot["p_for_P_10_of_10"] = {f"{s:.2f}": RU.p_needed(s, 10 * ops_tour) for s in (0.5, 0.8)}
    pilot["zero_failure_ops_c1_so_far"] = tal["PR2_c1"]["all"]["n"]
    return {
        "meta": {"unscored": True, "final": "PR2 = all 10 tours (s28151-s28160), run state COMPLETE; FAIL 7/10 "
                 "confirmed by the user", "simulation": "none", "conf": RU.CONF, "s_target": RU.S_TARGET,
                 "mix": RU.MIX, "lengths": RU.LENGTHS, "cost_study": COST_STUDY.name,
                 "hold_split": "post hoc (holds alternate by seed parity; not a pre-registered comparison)"},
        "tours": {"D10": d10, "PR2": pr2},
        "tallies": tal,
        "estimates": est,
        "per_kind_PR2": {k: RU.rate(tal["PR2"][k]["k_any"], tal["PR2"][k]["n"]) for k in RU.KINDS},
        "sensitivity": {"first_failure_PR2": RU.rate(*RU.first_failure_exposure(pr2)),
                        "first_failure_PR2_c1": RU.rate(*RU.first_failure_exposure(
                            {t: x for t, x in pr2.items() if x["hold"] == "c1"})),
                        "first_failure_PR2_straddle": RU.rate(*RU.first_failure_exposure(
                            {t: x for t, x in pr2.items() if x["hold"] == "straddle"})),
                        "first_failure_pooled": RU.rate(*RU.first_failure_exposure(pooled))},
        "tour_level": tl,
        "pilot_arithmetic": pilot,
        "heterogeneity": {
            "PR2_straddle_vs_c1_one_sided_fisher": RU.fisher_one_sided(
                tal["PR2_straddle"]["all"]["k_any"], tal["PR2_straddle"]["all"]["n"],
                tal["PR2_c1"]["all"]["k_any"], tal["PR2_c1"]["all"]["n"]),
            "D10_vs_PR2_any_one_sided_fisher": RU.fisher_one_sided(
                tal["D10"]["all"]["k_any"], tal["D10"]["all"]["n"], tal["PR2"]["all"]["k_any"],
                tal["PR2"]["all"]["n"]),
            "PR2_tours_c1_vs_straddle_pass": [sum(t["g4_pass"] for t in pr2.values() if t["hold"] == "c1"),
                                              sum(1 for t in pr2.values() if t["hold"] == "c1"),
                                              sum(t["g4_pass"] for t in pr2.values() if t["hold"] == "straddle"),
                                              sum(1 for t in pr2.values() if t["hold"] == "straddle")]},
        "clean_run_rule_80pct": rule,
        "projections_generic": {key: RU.projections(r) for key, r in rates.items()},
        "projections_stages": stage_proj,
        "futility_generic": {key: RU.futility(r) for key, r in rates.items()},
        "brief_crosscheck": brief_crosscheck(tal, pr2),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--pr2-dir", required=True, type=Path, help="folder holding s28151.json .. s28160.json")
    ap.add_argument("--d36-report", type=Path, default=None, help="D36 final report JSON (read only, cross-check)")
    ap.add_argument("--out", type=Path, default=OUT_DEFAULT)
    a = ap.parse_args(argv)
    d10_paths = RU.record_paths(RU.D10_DIR, RU.D10_TIDS, RU.D10_TIDS)
    pr2_paths = RU.record_paths(a.pr2_dir, PR2_TIDS_FINAL, PR2_TIDS_FINAL)
    d10_recs, d10_h = RU.load(d10_paths)
    pr2_recs, pr2_h = RU.load(pr2_paths)
    d10 = {t: RU.tour_ops(r) for t, r in d10_recs.items()}
    pr2 = {t: RU.tour_ops(r) for t, r in pr2_recs.items()}
    del d10_recs, pr2_recs
    study = json.loads(COST_STUDY.read_text(encoding="utf-8"))
    out = build_final(d10, pr2, study)
    del study
    extra = []
    if a.d36_report is not None:
        rep_h = RU.sha256(a.d36_report)
        report = json.loads(a.d36_report.read_text(encoding="utf-8"))
        out["d36_crosscheck"] = d36_crosscheck(report, pr2, out["tallies"]["PR2"])
        out["d36_crosscheck"]["report_sha256"] = rep_h
        del report
        extra = [a.d36_report]
    after = {p.name: RU.sha256(p) for p in d10_paths + pr2_paths}
    before = {**d10_h, **pr2_h}
    if after != before or (extra and RU.sha256(extra[0]) != out["d36_crosscheck"]["report_sha256"]):
        raise SystemExit("input file changed while reading")
    out["meta"]["inputs_sha256"] = before
    out["meta"]["inputs_unchanged_after_read"] = True
    out["meta"]["cost_study_sha256"] = RU.sha256(COST_STUDY)
    a.out.write_text(json.dumps(out, indent=1, sort_keys=False) + "\n", encoding="utf-8", newline="\n")
    for name in ("PR2", "PR2_c1", "PR2_straddle", "pooled"):
        t = out["tallies"][name]["all"]
        print(name, (t["k_any"], t["k_end"], t["k_limit"], t["n"]))
    print("brief agree", out["brief_crosscheck"]["agree"], "d36", out.get("d36_crosscheck", {}).get(
        "tour_results_agree"), out.get("d36_crosscheck", {}).get("tour_ending_agrees"))
    for st in STAGES:
        for ch in CHOICES:
            row = out["projections_stages"][st][ch]
            print(st, ch, f"ops {row['mean_ops']:.2f} need {100 * row['p_needed_for_80pct']:.3f}%",
                  " ".join(f"{k}={100 * v['S']:.1f}%" for k, v in row["rates"].items()))
    print("written", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
