"""D36 section h: per-tour summaries for a pre-freeze pilot other than D10 (round 2, label PR2; UNSCORED; JSON only).

Called by report.py for a runner folder whose manifest label is not D10 (the D10 report is unchanged). Pure functions
over the records (as written by experiments/E9_scored_g4/run.py around experiments/D28_g4_planner/seq_tour.py's
`run`), the trial list, the compiled plans and the sections a-g that report.py has already built. No MuJoCo, no git,
no file is written.

Record fields read (seq_tour.py `run`, run.py `run_job`; field names checked against seq_tour.py at main b585661 and
against the real C2c record experiments/D46_c2c_check/s28148/tour_28148_straddle.json):
  ops, ops_completed, handoffs_completed, safe_stop {k, op, reason, t, state}, retries, missed_detections,
  online_rules (A7d_c2c, carry_loss, start_guard_rad, a_empty_mm), A7d_log (release entries {k, result, sep_mm, t_sep,
  windows [{t0, t1, n, mean_N, slope_N_s, decision, ...}], t_decision, failsafe?}; watch entries {k, mode: "watch",
  result, min_mean_N, ...}), carry_logs {op index: {start_guard {shift_rad, shifted, start_dev_rad, joint, ok},
  phases, fired}}, phases[<C2_carry name>].carry_rule {fired, samples, apA_min_mm, apA_max_mm, dF_max_N,
  track_max_mm} and .slowed_segments, handoff_logs[k].start_guard (A receives), turn_logs, peak_rss_mb, wall_s,
  sim_time_s, free_mem_gb_start, mem_wait, start_k.

Labels: every count here is FACT read from the records; the per-op failure attribution (the op a tour stopped at is
that op's failure) and the D28 wall model are this report's definitions (INFERENCE), not pre-registered metrics.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

E_Z_GID = ":n+z:"                       # check_plans.py: an A->B handoff whose A grasp is n+z (A from above)
HANDOFF_OPS = ("b_receive", "a_receive")
OP_KINDS = ("b_receive", "a_receive", "turn", "carry")
START_STOP = "carry/transit start discontinuity"     # seq_tour.START_STOP (P-195 P2)
CARRY_STOP = "carry loss suspected"                  # seq_tour.CARRY_STOP (P-195 P4)
A_EMPTY_STOP = "A2/I1 failed (A empty)"              # seq_tour b_receive (P-195 P4)
A7D_STOP = "A7d: drop suspected"
P195_A_BAND_MM = (55.01, 56.51)                      # P-195: A aperture band of the P4 carry-loss rule
MEM_RECORDED_GB = 2.0                                # P-193: scored min_free_mem_gb (six-move G4 tours)
MEM_FLOOR_GB, MEM_FACTOR, MEM_STEP_GB = 2.0, 1.5, 0.5   # P-186 (2)

# P-199 (1) (DECISION_LOG, 2026-12-18), quoted: "every round-2 tour that runs counts for the pilot's pass/fail and its
# PILOT values, including 28161/28162 if the P-196 E_z top-up adds them (the top-up is decided from plan content only,
# before any tour runs); the 10-seed core (28151-28160) figures are reported alongside."
COUNTING_RULES = {
    "PR2": {"decided_by": "P-199 (1)", "core_seeds": [28151, 28160], "topup_seeds": [28161, 28162],
            "rule": "every round-2 tour that runs counts for the pilot's pass/fail and its PILOT values, including "
                    "28161/28162 if the P-196 E_z top-up adds them (the top-up is decided from plan content only, "
                    "before any tour runs); the 10-seed core (28151-28160) figures are reported alongside"},
}


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


# ---- exact binomial bounds -------------------------------------------------------------------------------------------
def _binom_cdf(k: int, n: int, p: float) -> float:
    """P(X <= k), X ~ Binomial(n, p), summed in log space (n up to a few thousand)."""
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    if p <= 0.0:
        return 1.0
    if p >= 1.0:
        return 0.0
    lp, lq = math.log(p), math.log1p(-p)
    terms = [math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq
             for i in range(k + 1)]
    m = max(terms)
    return min(1.0, math.exp(m) * sum(math.exp(t - m) for t in terms))


def _bisect(f, lo: float = 0.0, hi: float = 1.0, it: int = 200) -> float:
    """Root of a function decreasing in p on [lo, hi]."""
    for _ in range(it):
        mid = 0.5 * (lo + hi)
        if f(mid) > 0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def clopper_pearson(k: int, n: int, conf: float = 0.95) -> tuple[float | None, float | None]:
    """Exact two-sided Clopper-Pearson interval for k events in n trials (each tail (1 - conf) / 2); (None, None) if
    n = 0. lower: P(X >= k | p) = a/2; upper: P(X <= k | p) = a/2."""
    if not n:
        return None, None
    a = 1.0 - conf
    lo = 0.0 if k == 0 else _bisect(lambda p: a / 2 - (1.0 - _binom_cdf(k - 1, n, p)))
    hi = 1.0 if k == n else _bisect(lambda p: _binom_cdf(k, n, p) - a / 2)
    return lo, hi


def mem_rule_a(p_gb: float) -> float:
    """P-186 (2): max(2.0, 1.5 P) rounded up to 0.5 GB (as report.memory_rule)."""
    return max(MEM_FLOOR_GB, math.ceil(round(MEM_FACTOR * p_gb / MEM_STEP_GB, 9)) * MEM_STEP_GB)


# ---- plan helpers ----------------------------------------------------------------------------------------------------
def plan_index(plan: dict | None) -> dict:
    """Per op of a compiled plan: kind, handoff number k (seq_tour counts b_receive and a_receive ops in order), E_z."""
    ops = (plan or {}).get("ops") or []
    k, kinds, k_of_op, ez_ops = 0, [], {}, []
    for i, o in enumerate(ops):
        kinds.append(o.get("op"))
        if o.get("op") in HANDOFF_OPS:
            k += 1
            k_of_op[i] = k
            if o.get("op") == "b_receive" and E_Z_GID in str(o.get("A_gid", "")):
                ez_ops.append(i)
    return {"kinds": kinds, "k_of_op": k_of_op, "ez_ops": ez_ops, "ez_k": [k_of_op[i] for i in ez_ops],
            "n_handoffs": k, "n_b_receive": sum(x == "b_receive" for x in kinds),
            "n_turns": sum(x == "turn" for x in kinds), "n_carries": sum(x == "carry" for x in kinds)}


def _kind(op: str | None) -> str | None:
    return None if op is None else str(op).split(":")[0]


# ---- one tour --------------------------------------------------------------------------------------------------------
def a7d_summary(rec: dict, ez_k: list[int]) -> dict:
    """C2c (P-198) decisions of one record: every release entry of A7d_log (entries without mode "watch")."""
    log = rec.get("A7d_log")
    if not isinstance(log, list):
        return {"available": False, "note": "no A7d_log in the record"}
    rel = [a for a in log if isinstance(a, dict) and a.get("mode") != "watch"]
    watch = [a for a in log if isinstance(a, dict) and a.get("mode") == "watch"]
    rows = []
    for a in rel:
        w = a.get("windows") if isinstance(a.get("windows"), list) else None
        lat = (a["t_decision"] - a["t_sep"]) if _num(a.get("t_decision")) and _num(a.get("t_sep")) else None
        res = a.get("result")
        n_w = len(w) if w is not None else None
        outcome = ("no separation seen (undecided)" if res is None else
                   "fail-safe drop" if (res == "drop" and a.get("failsafe")) else
                   f"{res} after {n_w} windows" if (n_w or 0) > 1 else f"{res} in the first window" if n_w else
                   f"{res} (no window log: runner before C2c)")
        rows.append({"k": a.get("k"), "e_z": a.get("k") in ez_k, "result": res, "failsafe": bool(a.get("failsafe")),
                     "n_windows": n_w, "recheck": (n_w or 0) > 1, "latency_s": lat, "sep_mm": a.get("sep_mm"),
                     "outcome": outcome, "fingers_waited": a.get("fingers_waited", 0),              # P-277 (way 4)
                     "false_alarm_prevented": res == "ok" and (a.get("present_rule") or {}).get("result") == "drop",
                     "windows": [{x: v.get(x) for x in ("mean_N", "slope_N_s", "decision")} for v in w or []
                                 if isinstance(v, dict)]})
    decided = [r for r in rows if r["result"] is not None]
    lat = [r["latency_s"] for r in decided if _num(r["latency_s"])]

    def split(rs):
        return {"n": len(rs), "decided": sum(r["result"] is not None for r in rs),
                "recheck": sum(r["recheck"] for r in rs), "drop": sum(r["result"] == "drop" for r in rs),
                "failsafe": sum(r["failsafe"] for r in rs)}
    has_windows = any(r["n_windows"] is not None for r in rows)
    return {"available": True, "c2c_window_log": has_windows, "n_releases": len(rows), "n_decided": len(decided),
            "n_recheck": sum(r["recheck"] for r in rows),
            "recheck_outcomes": [{"k": r["k"], "e_z": r["e_z"], "outcome": r["outcome"], "latency_s": r["latency_s"]}
                                 for r in rows if r["recheck"]],
            "n_drop": sum(r["result"] == "drop" for r in rows), "n_failsafe": sum(r["failsafe"] for r in rows),
            "n_fingers_waited": sum(r["fingers_waited"] > 0 for r in rows),
            "n_false_alarms_prevented": sum(r["false_alarm_prevented"] for r in rows),
            "latency_s_max": max(lat, default=None), "latency_s_mean": (sum(lat) / len(lat)) if lat else None,
            "e_z": split([r for r in rows if r["e_z"]]), "other": split([r for r in rows if not r["e_z"]]),
            "e_z_executed": sum(r["e_z"] and r["result"] is not None for r in rows),
            "n_watch": len(watch), "watch_results": [w.get("result") for w in watch], "releases": rows}


def carry_summary(rec: dict) -> dict:
    """P-195 P2 (start guard, speed caps) and P4 (carry-loss rule, A empty) as recorded."""
    cl = rec.get("carry_logs")
    if not isinstance(cl, dict):
        return {"available": False, "note": "no carry_logs in the record (runner before the P-195 carry fixes)"}
    phases = rec.get("phases") or {}
    rows = []
    for op, c in sorted(cl.items(), key=lambda x: int(x[0]) if str(x[0]).isdigit() else 0):
        if not isinstance(c, dict):
            continue
        sg = c.get("start_guard") or {}
        names = c.get("phases") or []
        c2 = next((phases.get(n) for n in names if str(n).startswith("C2_carry")), None) or {}
        rule = c2.get("carry_rule") if isinstance(c2.get("carry_rule"), dict) else {}
        rows.append({"op": int(op) if str(op).isdigit() else op, "start_shifted": bool(sg.get("shifted")),
                     "start_ok": sg.get("ok"), "start_dev_rad": sg.get("start_dev_rad"), "fired": c.get("fired"),
                     "executed": len(names) >= 2, "samples": rule.get("samples"),
                     "apA_min_mm": rule.get("apA_min_mm"), "apA_max_mm": rule.get("apA_max_mm"),
                     "dF_max_N": rule.get("dF_max_N"), "track_max_mm": rule.get("track_max_mm"),
                     "slowed_segments": len(c2.get("slowed_segments") or [])})
    tr = [(k, (v or {}).get("start_guard")) for k, v in (rec.get("handoff_logs") or {}).items()
          if isinstance(v, dict) and isinstance(v.get("start_guard"), dict)]
    ss = rec.get("safe_stop") if isinstance(rec.get("safe_stop"), dict) else {}
    reason = str(ss.get("reason") or "")
    ex = [r for r in rows if r["executed"]]

    def ext(key, f):
        v = [r[key] for r in ex if _num(r[key])]
        return f(v) if v else None
    return {"available": True, "n_carry_logs": len(rows), "n_carries_executed": len(ex),
            "start_guard_shifts_carry": sum(r["start_shifted"] for r in rows),
            "start_guard_shifts_transit": sum(bool(g.get("shifted")) for _, g in tr),
            "n_transit_guards": len(tr),
            "start_guard_stop": reason == START_STOP, "carry_rule_fires": sum(r["fired"] is not None for r in rows),
            "carry_loss_stop": reason == CARRY_STOP, "a_empty_stop": reason == A_EMPTY_STOP,
            "slowed_segments": sum(r["slowed_segments"] for r in rows),
            "margins": {"apA_min_mm": ext("apA_min_mm", min), "apA_max_mm": ext("apA_max_mm", max),
                        "dF_max_N": ext("dF_max_N", max), "track_max_mm": ext("track_max_mm", max),
                        "start_dev_rad_max": max((r["start_dev_rad"] for r in rows if _num(r["start_dev_rad"])),
                                                 default=None),
                        "band_mm (P-195)": list(P195_A_BAND_MM),
                        "carry_loss_rule (online_rules)": (rec.get("online_rules") or {}).get("carry_loss")},
            "carries": rows}


def tour_summary(it: dict, plan: dict | None, a_row: dict | None, mem_threshold_gb: float | None) -> dict:
    """One record: ops attempted/completed, stop, C2c, carry rules, missed detections, memory, wall."""
    rec = it["record"]
    t = it.get("trial") or {}
    pi = plan_index(plan)
    ops = [str(x) for x in rec.get("ops") or []]
    n_done = rec.get("ops_completed") if isinstance(rec.get("ops_completed"), int) else None
    ss = rec.get("safe_stop") if isinstance(rec.get("safe_stop"), dict) else None
    stop_op = ss.get("op") if ss and isinstance(ss.get("op"), int) else None
    attempted = [_kind(o) for o in ops[:n_done]] if n_done is not None else []
    failed_kind = None
    if stop_op is not None and stop_op < len(ops):
        failed_kind = _kind(ops[stop_op])
        if n_done is not None and stop_op == n_done:
            attempted.append(failed_kind)
    per_kind = {k: {"attempted": attempted.count(k), "failed": int(failed_kind == k)} for k in OP_KINDS}
    hc = rec.get("handoffs_completed")
    md = rec.get("missed_detections") if isinstance(rec.get("missed_detections"), list) else []
    pk = rec.get("peak_rss_mb")
    P = pk / 1024.0 if _num(pk) else None
    a7 = a7d_summary(rec, pi["ez_k"])
    reached_ez = [k for k in pi["ez_k"] if _num(hc) and k <= hc + (1 if ss and ss.get("k") == k else 0)]
    return {
        "id": it["id"], "seed": t.get("seed", rec.get("seed")), "hold": t.get("hold", rec.get("hold")),
        "plan": t.get("plan"), "start_k": rec.get("start_k"),
        "n_ops": len(ops), "ops_completed": n_done, "complete": n_done is not None and n_done == len(ops) and not ss,
        "handoffs_planned": pi["n_handoffs"] if plan else None, "handoffs_completed": hc,
        "turns_planned": pi["n_turns"] if plan else None, "turns_executed": len(rec.get("turn_logs") or {}),
        "carries_planned": pi["n_carries"] if plan else None,
        "safe_stop": ({"reason": ss.get("reason"), "op": stop_op, "k": ss.get("k"), "state": ss.get("state"),
                       "op_kind": failed_kind} if ss else None),
        "stop_after": rec.get("stop_after") if _num(rec.get("stop_after")) and rec["stop_after"] < 10 ** 6 else None,
        "harness_exception": bool(rec.get("harness_exception") or rec.get("harness_error")),
        "per_op_kind": per_kind, "retries": rec.get("retries"),
        "pass": (a_row or {}).get("pass_"), "failure_ids": (a_row or {}).get("failure_ids"),
        "d8_gate": ((a_row or {}).get("d8_judged") or {}).get("gate"),
        "e_z_planned": len(pi["ez_ops"]), "e_z_planned_k": pi["ez_k"], "e_z_reached_k": reached_ez,
        "e_z_releases_executed": a7.get("e_z_executed") if a7.get("available") else None,
        "c2c": a7, "carry": carry_summary(rec),
        "missed_detections": {"n": len(md), "turn": sum("turn" in (m or {}) for m in md),
                              "carry": sum("carry" in (m or {}) for m in md), "entries": md},
        "online_rules_d42": {k: (rec.get("online_rules") or {}).get(k)
                             for k in ("A7d_c2c", "carry_loss", "start_guard_rad", "a_empty_mm")},
        "memory": {"peak_rss_mb": pk, "P_gb": P, "rule_a_gb": mem_rule_a(P) if P is not None else None,
                   "within_recorded_2_0_gb": (mem_rule_a(P) <= MEM_RECORDED_GB) if P is not None else None,
                   "headroom_mb_to_2_0_gb_rule": (MEM_RECORDED_GB / MEM_FACTOR * 1024.0 - pk) if _num(pk) else None,
                   "free_mem_gb_start": rec.get("free_mem_gb_start"),
                   "free_at_start_ge_threshold": ((rec["free_mem_gb_start"] >= mem_threshold_gb)
                                                  if _num(rec.get("free_mem_gb_start")) and _num(mem_threshold_gb)
                                                  else None),
                   "mem_wait": rec.get("mem_wait", "absent")},
        "wall_s": rec.get("wall_s"), "sim_time_s": rec.get("sim_time_s"),
    }


# ---- aggregates ------------------------------------------------------------------------------------------------------
def op_failure_table(rows: list[dict]) -> dict:
    """Per op kind: attempted, failed (= the op a tour stopped at), rate and exact 95 % Clopper-Pearson bounds."""
    out = {}
    groups = {**{k: (k,) for k in OP_KINDS}, "handoff": HANDOFF_OPS, "all": OP_KINDS}
    for name, kinds in groups.items():
        n = sum(r["per_op_kind"][k]["attempted"] for r in rows for k in kinds)
        k_ = sum(r["per_op_kind"][k]["failed"] for r in rows for k in kinds)
        lo, hi = clopper_pearson(k_, n)
        out[name] = {"attempted": n, "failed": k_, "rate": (k_ / n) if n else None, "cp95": [lo, hi]}
    return out


def figures(rows: list[dict]) -> dict:
    stops: dict = {}
    for r in rows:
        if r["safe_stop"]:
            stops[str(r["safe_stop"]["reason"])] = stops.get(str(r["safe_stop"]["reason"]), 0) + 1
    passed = [r for r in rows if r["pass"] is True]
    failed = [r for r in rows if r["pass"] is False]
    n = len(rows)
    lo, hi = clopper_pearson(len(failed), len(passed) + len(failed))
    hp = sum(r["handoffs_planned"] or 0 for r in rows)
    hcs = [r["handoffs_completed"] for r in rows if _num(r["handoffs_completed"])]
    c2 = [r["c2c"] for r in rows if r["c2c"].get("available")]
    ca = [r["carry"] for r in rows if r["carry"].get("available")]
    lat = [x for c in c2 for x in [c["latency_s_max"]] if _num(x)]
    pk = [r["memory"]["peak_rss_mb"] for r in rows if _num(r["memory"]["peak_rss_mb"])]
    wl = [r["wall_s"] for r in rows if _num(r["wall_s"])]
    return {
        "n_tours": n, "n_pass": len(passed), "n_fail": len(failed),
        "n_not_evaluated": n - len(passed) - len(failed), "tour_failure_cp95": [lo, hi], "n_complete_all_ops": sum(r["complete"] for r in rows),
        "n_safe_stop": sum(bool(r["safe_stop"]) for r in rows), "stop_reasons": stops,
        "n_harness_exception": sum(r["harness_exception"] for r in rows),
        "handoffs_planned": hp, "handoffs_completed": sum(hcs),
        "per_op": op_failure_table(rows),
        "e_z": {"planned": sum(r["e_z_planned"] for r in rows),
                "executed": sum(r["e_z_releases_executed"] or 0 for r in rows)},
        "c2c": {"releases": sum(c["n_releases"] for c in c2), "decided": sum(c["n_decided"] for c in c2),
                "recheck": sum(c["n_recheck"] for c in c2), "drop": sum(c["n_drop"] for c in c2),
                "failsafe": sum(c["n_failsafe"] for c in c2), "latency_s_max": max(lat, default=None),
                "fingers_waited": sum(c["n_fingers_waited"] for c in c2),
                "false_alarms_prevented": sum(c["n_false_alarms_prevented"] for c in c2),
                "e_z_recheck": sum(c["e_z"]["recheck"] for c in c2),
                "other_recheck": sum(c["other"]["recheck"] for c in c2),
                "watch": sum(c["n_watch"] for c in c2), "records_with_window_log": sum(c["c2c_window_log"] for c in c2)},
        "carry": {"records_with_carry_logs": len(ca),
                  "carries_executed": sum(c["n_carries_executed"] for c in ca),
                  "start_guard_shifts": sum(c["start_guard_shifts_carry"] + c["start_guard_shifts_transit"]
                                            for c in ca),
                  "start_guard_stops": sum(c["start_guard_stop"] for c in ca),
                  "carry_rule_fires": sum(c["carry_rule_fires"] for c in ca),
                  "a_empty_stops": sum(c["a_empty_stop"] for c in ca),
                  "slowed_segments": sum(c["slowed_segments"] for c in ca)},
        "missed_detections": sum(r["missed_detections"]["n"] for r in rows),
        "peak_rss_mb_max": max(pk, default=None),
        "tours_over_2_0_gb_rule": [r["id"] for r in rows if r["memory"]["within_recorded_2_0_gb"] is False],
        "wall_h_total": sum(wl) / 3600 if wl else None,
    }


def counting(label: str, rows: list[dict], trial_seeds: list[int]) -> dict:
    """P-199 (1) for PR2: all tours that ran count; the core 28151-28160 figures are reported alongside."""
    rule = COUNTING_RULES.get(label)
    if rule is None:
        return {"rule": None, "note": f"no counting rule recorded for label {label!r}: all records are reported",
                "all": figures(rows)}
    lo, hi = rule["core_seeds"]
    core = [r for r in rows if isinstance(r["seed"], int) and lo <= r["seed"] <= hi]
    top = [s for s in trial_seeds if s in rule["topup_seeds"]]
    return {"rule": rule, "trial_seeds": trial_seeds, "topup_seeds_in_trials": top,
            "core_equals_all": len(core) == len(rows) and not top,
            "all": figures(rows), "core": figures(core)}


def kill_resume_check(b: dict, items: list[dict], kill_resume_expected: bool | None) -> dict:
    """The deliberate stop after record 1 (start 1) and the one scripted resume (start 2), from section b. Each check
    PASS / FAIL / PENDING (not observable yet)."""
    checks = []

    def add(name, state, detail):
        checks.append({"check": name, "state": state, "detail": detail})
    if not isinstance(b, dict) or not b.get("applicable"):
        return {"checks": [], "overall": "n/a", "note": "section b not applicable or failed"}
    starts = b.get("starts") or []
    files = (b.get("logs") or {}).get("files") or []
    pr4 = any(tuple(it.get("key") or ("",))[0] == "PR4" for it in items)          # P-277: the stop belongs to the first start that
    k0 = min([it["record"]["start_k"] for it in items if isinstance(it.get("record"), dict) and it["record"].get("start_k")],   # wrote a record
             default=1) if pr4 else 1                                             # (an earlier one may have been killed from outside)
    def log_of(k):                                    # PR4: by the runner's own line "start k:", because a start that never reached the
        if pr4:                                       # runner (no memory, window closed) has a log of its own and shifts the names
            return next((f for f in files if any(x.get("k") == k for x in f.get("start_lines") or [])), None)
        return next((f for f in files if f.get("file") == f"start{k}.log"), None)
    f1, f2 = log_of(k0), log_of(k0 + 1)
    s1 = [it for it in items if isinstance(it.get("record"), dict) and it["record"].get("start_k") == k0]
    if f1 is None or f1.get("exit") is None:
        add("start 1 stopped by --stop-after 1 (exit 3)", "PENDING", "start1.log has no 'start1 exit N' line yet")
    else:
        add("start 1 stopped by --stop-after 1 (exit 3)", "PASS" if f1["exit"] == 3 else "FAIL",
            f"start1 exit {f1['exit']}")
    if f1 is not None and f1.get("exit") is not None:
        add("start 1 wrote exactly one record", "PASS" if len(s1) == 1 else "FAIL",
            f"records with start_k 1: {[it['id'] for it in s1]}")
        add("no RECORD line in start 1 (os._exit inside write_trial_files; D36 finding 2)",
            "PASS" if not f1.get("records") else "FAIL", f"RECORD lines: {[r['key'] for r in f1.get('records', [])]}")
    else:
        add("start 1 wrote exactly one record", "PENDING", f"records with start_k 1 so far: {len(s1)}")
    st2 = next((s for s in starts if s.get("k") == k0 + 1), None)
    inter = b.get("interrupted_trials") or []
    if st2 is None:
        add("start 2 reconciled the interrupted record", "PENDING", "no start 2 in STARTS.txt yet")
    else:
        rk = [r.get("key") for r in st2.get("reconciled") or []]
        ok = len(rk) == 1 and len(s1) == 1 and list(rk[0]) == list(s1[0]["key"])
        add("start 2 reconciled the interrupted record", "PASS" if ok else "FAIL", f"reconciled {rk}")
        x = next((x for x in inter if x.get("reconciled_at_start") == k0 + 1), None)
        if x is None:
            add("interrupted record not re-run on resume", "FAIL", "no interrupted trial reconciled at start 2")
        else:
            add("interrupted record not re-run on resume", "PASS" if x.get("re_run_on_resume") is False and
                not x.get("RECORD_log_lines") and x.get("record_start_k") == k0 else "FAIL",
                f"re_run_on_resume {x.get('re_run_on_resume')}, RECORD lines {x.get('RECORD_log_lines')}, record "
                f"start_k {x.get('record_start_k')}")
            add("ledger SHA equals the reconciled SHA", "PASS" if x.get("ledger_sha_equals_reconciled_sha") else
                "FAIL", str(x.get("ledger_line")))
            orph = x.get("orphans_of_this_key") or []
            add("orphan (temporary hard link) SHA equals the record", "PASS" if orph and all(
                o.get("sha_equals_record") for o in orph) else ("FAIL" if orph else "PASS"),
                f"orphans {[(o.get('moved_to'), o.get('sha_equals_record')) for o in orph]}"
                + ("" if orph else " (none moved)"))
            tl = x.get("resume_todo_line") or {}
            n = tl.get("of")
            add("resume todo line 'N-1 of N trials to run'", "PASS" if _num(n) and tl.get("todo") == n - 1 else
                "FAIL", f"{tl.get('todo')} of {n}")
    if pr4:                                                            # up to six starts, by a rule fixed before the launch
        add("no more than six starts", "PASS" if len(starts) <= 6 else "FAIL", f"starts {[s.get('k') for s in starts]}")
        f2 = max((f for f in files if str(f.get("file")).startswith("start")), key=lambda f: int("".join(filter(str.isdigit, f["file"]))), default=None)
        add("the last start ended with exit 0", "PENDING" if f2 is None or f2.get("exit") is None else "PASS" if f2["exit"] == 0 else "FAIL",
            f"{(f2 or {}).get('file')} exit {(f2 or {}).get('exit')}")
        states = [c["state"] for c in checks]
        return {"expected": kill_resume_expected, "checks": checks, "decided_by": "P-196 with the start rule of PR4 (DESIGN_ROUND4.md, section 4)",
                "overall": "FAIL" if "FAIL" in states else "PENDING" if "PENDING" in states else "PASS"}
    add("one scripted resume only (no start k >= 3)", "PASS" if not any((s.get("k") or 0) >= 3 for s in starts) else
        "FAIL", f"starts {[s.get('k') for s in starts]}")
    if f2 is not None and f2.get("exit") is not None:
        add("start 2 ended with exit 0", "PASS" if f2["exit"] == 0 else "FAIL", f"start2 exit {f2['exit']}")
    else:
        add("start 2 ended with exit 0", "PENDING", "start2.log has no 'start2 exit N' line yet")
    states = [c["state"] for c in checks]
    overall = "FAIL" if "FAIL" in states else "PENDING" if "PENDING" in states else "PASS"
    return {"expected": kill_resume_expected, "checks": checks, "overall": overall,
            "decided_by": "P-196 (kill-and-resume repeated)"}


def c2c_d42_fill_text(rows: list[dict]) -> str:
    """A suggested text for the candidate's hand-filled `FILL: c2c_d42_fires` marker (§8), from the records."""
    f = figures(rows)
    parts = [f"over {len(rows)} records: A7d releases {f['c2c']['releases']} ({f['c2c']['decided']} decided; E_z "
             f"{sum(r['c2c'].get('e_z', {}).get('n', 0) for r in rows if r['c2c'].get('available'))})"]
    rech = [(r["id"], o) for r in rows if r["c2c"].get("available") for o in r["c2c"]["recheck_outcomes"]]
    parts.append(f"re-checked (windows > 1) {len(rech)}" + (": " + "; ".join(
        f"{i} k{o['k']} ({'E_z' if o['e_z'] else 'other'}) {o['outcome']}, "
        f"{o['latency_s']:.2f} s" if _num(o["latency_s"]) else f"{i} k{o['k']} {o['outcome']}" for i, o in rech)
        if rech else ""))
    parts.append(f"drops {f['c2c']['drop']} (fail-safe {f['c2c']['failsafe']}); max time from separation to decision "
                 + (f"{f['c2c']['latency_s_max']:.2f} s" if _num(f['c2c']['latency_s_max']) else "n/a"))
    parts.append(f"finger rule (way 4) acted in {f['c2c']['fingers_waited']} release(s); P-198 alone would have stopped "
                 f"{f['c2c']['false_alarms_prevented']} release(s) that ended ok")
    parts.append(f"P2 start-guard shifts {f['carry']['start_guard_shifts']}, stops {f['carry']['start_guard_stops']}"
                 + "".join(f" ({r['id']})" for r in rows if r["carry"].get("start_guard_stop")))
    parts.append(f"P4 carry-rule fires {f['carry']['carry_rule_fires']}"
                 + "".join(f" ({r['id']})" for r in rows if r["carry"].get("carry_rule_fires")))
    parts.append(f"\"A empty\" stops {f['carry']['a_empty_stops']}"
                 + "".join(f" ({r['id']})" for r in rows if r["carry"].get("a_empty_stop")))
    ca = [(r["id"], m) for r in rows for m in r["missed_detections"]["entries"] if "carry" in (m or {})]
    parts.append(f"carry audits in missed_detections {len(ca)}"
                 + "".join(f" ({i} op {m.get('op')}: {m.get('failed')})" for i, m in ca))
    return "; ".join(parts)


def comparison_with_d10(d10: dict | None, cur: dict, label: str) -> dict:
    """Side-by-side figures of D10 (computed from its committed records with the same functions; its pass counts and
    smoke verdict as recorded in d10_pilot_final.json, not re-judged, P-193 (a)) and this pilot (all tours)."""
    if not d10 or "figures" not in d10:
        return {"available": False, "note": (d10 or {}).get("error", "D10 reference not loaded")}
    a, b = d10["figures"], cur
    rows = []

    def row(name, x, y):
        rows.append({"item": name, "D10": x, label: y})
    row("tours (records)", a["n_tours"], b["n_tours"])
    row("tours passed (criteria; D10 as recorded)", a["n_pass"], b["n_pass"])
    row("tours completing every planned op", a["n_complete_all_ops"], b["n_complete_all_ops"])
    row("SAFE_STOP tours", a["n_safe_stop"], b["n_safe_stop"])
    row("handoffs completed / planned", f"{a['handoffs_completed']} / {a['handoffs_planned']}",
        f"{b['handoffs_completed']} / {b['handoffs_planned']}")
    for k in ("b_receive", "a_receive", "handoff", "turn", "carry", "all"):
        x, y = a["per_op"][k], b["per_op"][k]
        row(f"per-op failure {k} (k/n, exact 95 % CP)", x, y)
    row("E_z releases executed / planned", f"{a['e_z']['executed']} / {a['e_z']['planned']}",
        f"{b['e_z']['executed']} / {b['e_z']['planned']}")
    row("stop reasons", a["stop_reasons"], b["stop_reasons"])
    row("peak RSS max MB", a["peak_rss_mb_max"], b["peak_rss_mb_max"])
    row("wall total h", a["wall_h_total"], b["wall_h_total"])
    return {"available": True, "rows": rows, "d10_source": d10.get("source"), "d10_verdict": d10.get("verdict"),
            "note": "per-op failure = the op a tour stopped at (SAFE_STOP op index), divided by the ops attempted "
                    "(completed + the stopping op); a report definition (INFERENCE), not a pre-registered metric. D10's "
                    "carry loss (s28149 carry 3) stopped at the next handoff ('A2/I1 failed', no carry rule then), so "
                    "it is attributed to that b_receive. Ops within a tour are correlated, so the bounds are "
                    "optimistic."}


def load_plan(path: Path | None) -> dict | None:
    if path is None:
        return None
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


# ---- markdown --------------------------------------------------------------------------------------------------------
def _p(x, nd=3):
    if x is None:
        return "-"
    if isinstance(x, float):
        return f"{x:.{nd}f}"
    return str(x)


def _op(d: dict) -> str:
    lo, hi = d.get("cp95") or [None, None]
    return f"{d['failed']}/{d['attempted']} [{_p(lo)}, {_p(hi)}]"


def render_md(h: dict, label: str) -> list[str]:
    L = ["", f"## h. Round-2 tour summaries ({label}; UNSCORED; not D10)", ""]
    if not isinstance(h, dict):
        return L + [f"- {h}"]
    if "error" in h:
        return L + [f"**Section error:** `{h['error']}`"]
    p = h.get("pilot") or {}
    L.append(f"- pilot (from the run's manifest): label {p.get('label')}, {p.get('n_trials')} trials, seeds "
             f"{p.get('seeds')}, holds {p.get('holds')}, mode {p.get('mode')}, run code {p.get('run_code_commit')}, "
             f"min_free_mem_gb {p.get('min_free_mem_gb')}")
    cnt = h.get("counting") or {}
    rule = cnt.get("rule")
    if rule:
        L.append(f"- counting ({rule['decided_by']}): \"{rule['rule']}\"; top-up seeds in the trial list: "
                 f"{cnt.get('topup_seeds_in_trials') or 'none'}; core figures equal all figures: "
                 f"{cnt.get('core_equals_all')}")
    else:
        L.append(f"- counting: {cnt.get('note')}")
    if h.get("partial"):
        L.append("- **PARTIAL: run state INCOMPLETE; these figures are not a pilot result and are not judged.**")
    for scope in ("all", "core"):
        f = cnt.get(scope)
        if not f:
            continue
        L.append(f"- {scope}: {f['n_tours']} tours, passed {f['n_pass']} (criteria), complete {f['n_complete_all_ops']}, "
                 f"SAFE_STOP {f['n_safe_stop']} {f['stop_reasons']}; tour failure exact 95 % CP "
                 f"[{_p(f['tour_failure_cp95'][0])}, {_p(f['tour_failure_cp95'][1])}]; handoffs "
                 f"{f['handoffs_completed']} / {f['handoffs_planned']}; per-op failures (k/n [CP95]): "
                 + ", ".join(f"{k} {_op(v)}" for k, v in f["per_op"].items())
                 + f"; E_z executed {f['e_z']['executed']} of {f['e_z']['planned']} planned; C2c {f['c2c']}; carry "
                 f"{f['carry']}; missed detections {f['missed_detections']}; peak RSS max {_p(f['peak_rss_mb_max'], 0)} MB, "
                 f"tours over the 2.0 GB rule {f['tours_over_2_0_gb_rule'] or 'none'}")
    L += ["", "| tour | seed | hold | ops | handoffs | stop (op kind) | pass | C2c releases / re-check / max latency s "
              "| E_z exec / planned | carry shifts / fires / A empty | missed det. | peak RSS MB (rule a GB) | wall s |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in h.get("tours", []):
        c, ca, m = r["c2c"], r["carry"], r["memory"]
        stop = "-" if not r["safe_stop"] else f"{r['safe_stop']['reason']} (op {r['safe_stop']['op']} " \
                                              f"{r['safe_stop']['op_kind']}, {r['safe_stop']['state']})"
        c2 = (f"{c['n_releases']} / {c['n_recheck']} / {_p(c['latency_s_max'], 2)}" if c.get("available") else "absent")
        cs = (f"{ca['start_guard_shifts_carry'] + ca['start_guard_shifts_transit']} / {ca['carry_rule_fires']} / "
              f"{ca['a_empty_stop']}" if ca.get("available") else "absent")
        L.append(f"| {r['id']} | {r['seed']} | {r['hold']} | {r['ops_completed']}/{r['n_ops']} | "
                 f"{r['handoffs_completed']}/{r['handoffs_planned']} | {stop} | {r['pass']} | {c2} | "
                 f"{r['e_z_releases_executed']} / {r['e_z_planned']} | {cs} | {r['missed_detections']['n']} | "
                 f"{_p(m['peak_rss_mb'], 0)} ({_p(m['rule_a_gb'], 1)}) | {_p(r['wall_s'], 0)} |")
    for r in h.get("tours", []):
        for o in r["c2c"].get("recheck_outcomes", []) if r["c2c"].get("available") else []:
            L.append(f"- C2c re-check {r['id']} k{o['k']} ({'E_z' if o['e_z'] else 'other'}): {o['outcome']}, "
                     f"{_p(o['latency_s'], 2)} s from separation to decision")
    kr = h.get("kill_resume_check") or {}
    L += ["", f"- kill-and-resume check ({kr.get('decided_by')}): **{kr.get('overall')}**"]
    L += [f"  - {c['state']}: {c['check']} ({c['detail']})" for c in kr.get("checks", [])]
    cmp_ = h.get("comparison_d10") or {}
    if cmp_.get("available"):
        L += ["", f"Side by side with D10 (D10 from `{cmp_['d10_source']}`; D10 smoke verdict as recorded: "
                  f"{cmp_.get('d10_verdict')}):", "", f"| item | D10 | {label} |", "|---|---|---|"]
        for x in cmp_["rows"]:
            a, b = x["D10"], x[label]
            if isinstance(a, dict) and "cp95" in a:
                a, b = _op(a), _op(b)
            L.append(f"| {x['item']} | {_p(a, 2) if isinstance(a, float) else a} | "
                     f"{_p(b, 2) if isinstance(b, float) else b} |")
        L.append(f"- {cmp_['note']}")
    else:
        L.append(f"- comparison with D10: {cmp_.get('note')}")
    L.append(f"- suggested text for the candidate's hand-filled `FILL: c2c_d42_fires` (§8): {h.get('fill_c2c_d42_fires')}")
    return L
