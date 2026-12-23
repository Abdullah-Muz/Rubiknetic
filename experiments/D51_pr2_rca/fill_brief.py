"""D51 (UNSCORED): fill the result slots of the G4 scope brief mechanically, after PR2 has ended (FAIL path).

Written 2026-12-20 while PR2 was still running (PILOT_DONE absent); tested on synthetic report JSONs only. It reads
no record and nothing under pilot_r2/; it runs no simulation.

Inputs (all read only):
  REPORT                     the D36 report JSON for PR2 (report.py on g4-pr2-report, AFTER_PILOT_FAIL_PATH step 1)
  --predictions              check_predictions.py output (predictions_T1_T4.json, step 4)
  --predictions-t5t7         check_predictions_t5_t7.py output (predictions_T5_T7.json, step 4)
  --tables-dir               the t10 offline tables (default: the predictions' tables_dir; if given, it must be that
                             folder, review L6); used for the S6 tail
                             sketch of option_numbers.py (turns.csv, handoff_decisions.csv)
  --replay-dir               optional: folder with <tag>/d51_checks.json (analyse_replay.py, step 7); without it the
                             four replay rows are filled as "not run when this brief was filled"
  --draft                    default docs/G4_SCOPE_DECISION_BRIEF_DRAFT.md (never edited)
Output: a NEW file, default docs/G4_SCOPE_DECISION_BRIEF_FILLED.md (refuses an existing file); a diff summary is
printed.

What it fills (every `⟦FILL...⟧` slot of the draft) and inserts:
  * the PILOT_DONE time (report b_kill_resume.logs.pilot_done_mtime_utc), the rows s28157-s28160 of the §1.1 table
    (result, first cause, detail) and the s28161/s28162 row (not in the trial list);
  * the P-200 (1) line: final count k of 10, run state, kill-and-resume, D8, plus a mechanical reading of rows 1-6;
  * §1.2: T1-T4 and T5-T7 outcomes with their values; §1.3: Q1, Q1c, Q2, Q2c (or "not run"); option D's k of 10;
  * a new §1.1a "Final counts": the per-tour table for all 10 tours, counts by hold, per-operation failure estimates
    with exact two-sided 95 % Clopper-Pearson intervals (any failure and tour-ending only, the G6 note's two counts);
  * a new §3.0: the failure-count-dependent numbers of the brief and of option_numbers.py recomputed from PR2 final
    counts (per-tour P(10 of 10), P(30 of 30), P(>= 16 of 20); option B's c1 numbers; G6 solve projections; S6).
Everything else in the draft is copied unchanged (it was written at 6 of 10 tours and says so).

Refuses (exit 2, nothing written): report run state not COMPLETE; report seeds (pilot.seeds, counting.trial_seeds,
tour seeds) not exactly 28151-28160; pilot label not PR2; a section error in a, b, g or h; a smoke verdict, D8 gate or
kill-and-resume state outside the P-200 (1) rule (the user decides those); a mechanical P-200 (1) reading of PASS (this
is the FAIL-path brief); prediction files whose new trials are not s28157-s28160 or that lack an outcome; the two
prediction files naming different table folders; a T5-T7 file without checker_sha256 or new_trials_with_rows
(review L3/L4; the brief states the checker's hash, the new tours with no scorable turn and any unscored new turn);
--tables-dir not the predictions' folder (L6); a draft slot not found exactly once (the draft changed); any
`⟦FILL` left after filling; an output that exists, equals the draft, or lies under pilot_r2/; any input under pilot_r2/.

Definitions (INFERENCE; as the G6 reliability note, RELIABILITY_UPDATE_PR2_INTERIM.md on g6-offline-tools):
  exposure n = executed operations (report h_round2 per-op "attempted": b_receive, a_receive, turn, carry, the stopped
    op included) + one t0 per tour;
  k_end = tour-ending failures (the op a SAFE_STOP ended the tour at; report per_op "failed");
  k_any = k_end + turns with a §5.2 failure that are not the stopped op (report section g criteria_5.2_failures) +
    handoff retries (§5.3 retries naming a handoff other than the stopped one). Any other criteria failure id that this
    tool cannot attribute to an operation is listed, and k_any is then marked as a lower bound; so is a SAFE_STOP that
    the report counts in no per-operation failure (review L2);
  solve projections S = (1 - p)^n, n = 49.7 ops (10-move scramble) and 98.4 ops (full solve), G6 note §4;
  tour ops m = mean planned ops per tour + 1 (t0), from the report's tours.

Usage (WSL, repo root of the g4-pr2-rca worktree; AFTER_PILOT_FAIL_PATH.md step 4b):
  python -B experiments/D51_pr2_rca/fill_brief.py \\
      /mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D36_pilot_report/out_pr2_final/pr2_pilot_final.json \\
      --predictions experiments/D51_pr2_rca_t10/results/predictions_T1_T4.json \\
      --predictions-t5t7 experiments/D51_pr2_rca_t10/results/predictions_T5_T7.json
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import difflib
import hashlib
import importlib.util
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DRAFT = REPO / "docs" / "G4_SCOPE_DECISION_BRIEF_DRAFT.md"
OUT = REPO / "docs" / "G4_SCOPE_DECISION_BRIEF_FILLED.md"

SEEDS = list(range(28151, 28161))
NEW = [f"s{s}" for s in range(28157, 28161)]
DRAFT_HOLDS = {"s28157": "straddle", "s28158": "c1", "s28159": "straddle", "s28160": "c1"}
INTERIM = {"s28151": False, "s28152": True, "s28153": False, "s28154": True, "s28155": True, "s28156": True}
T14, T57 = ("T1", "T2", "T3", "T4"), ("T5a", "T5b", "T5c", "T6", "T7")
OUTCOMES = {"HELD", "FALSIFIED", "UNDECIDABLE", "NOT_TESTED"}
REPLAYS = ("Q1", "Q1c", "Q2", "Q2c")
T5T7_CHECKER = HERE / "check_predictions_t5_t7.py"     # L4: its SHA-256 is read from the T5-T7 output, not hard-coded
OPS_10_MOVE, OPS_FULL, TARGET = 49.7, 98.4, 0.80          # G6 note §4 (4.87 ops per move + 1)
OP_KINDS = ("b_receive", "a_receive", "turn", "carry")
KIND_NAME = {"b_receive": "A→B handoff (B receives)", "a_receive": "B→A handoff (A receives)", "turn": "turn",
             "carry": "carry", "t0": "t0"}
SMOKE_STATUSES, D8_GATES, KR_STATES = {"PASS", "NOT PASSED"}, {"PASS", "FAIL", "NOT_CHECKABLE"}, {"PASS", "FAIL"}


class Refused(Exception):
    pass


# ---------------------------------------------------------------------------------------------- exact binomial
def binom_cdf(k: int, n: int, p: float) -> float:
    """P(X <= k), X ~ Binomial(n, p), summed in log space."""
    if k < 0:
        return 0.0
    if k >= n or p <= 0.0:
        return 1.0
    if p >= 1.0:
        return 0.0
    lp, lq = math.log(p), math.log1p(-p)
    t = [math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq for i in range(k + 1)]
    m = max(t)
    return min(1.0, math.exp(m) * sum(math.exp(x - m) for x in t))


def _bisect(f, lo=0.0, hi=1.0, it=200):
    for _ in range(it):
        mid = 0.5 * (lo + hi)
        if f(mid) > 0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def clopper_pearson(k: int, n: int, conf: float = 0.95):
    """Exact two-sided Clopper-Pearson interval (each tail (1 - conf) / 2); (None, None) if n = 0."""
    if not n:
        return None, None
    a = 1.0 - conf
    lo = 0.0 if k == 0 else _bisect(lambda p: a / 2 - (1.0 - binom_cdf(k - 1, n, p)))
    hi = 1.0 if k == n else _bisect(lambda p: binom_cdf(k, n, p) - a / 2)
    return lo, hi


def upper_one_sided(k: int, n: int, conf: float = 0.95):
    return clopper_pearson(k, n, 2 * conf - 1)[1]


def p_at_least(k: int, n: int, p: float) -> float:
    return 1.0 - binom_cdf(k - 1, n, p)


# ---------------------------------------------------------------------------------------------- formatting
def pct(x, nd=1):
    return "-" if x is None else f"{100 * x:.{nd}f} %"


def ci(lo, hi, nd=2):
    return "-" if lo is None else f"[{100 * lo:.{nd}f}, {100 * hi:.{nd}f}] %"


def prob(x):
    if x is None:
        return "-"
    if x == 0:
        return "0"
    if x >= 0.01:
        return f"{x:.2f}"
    e = math.floor(math.log10(x))
    return f"{x / 10 ** e:.1f} × 10^{e}"


def f3(x):
    return "-" if x is None else f"{x:.3f}"


def kn(k, n):
    return f"{k}/{n}"


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ---------------------------------------------------------------------------------------------- inputs
def need(d, *keys, what="report"):
    cur = d
    for k in keys:
        if not isinstance(cur, dict) or k not in cur:
            raise Refused(f"{what}: missing {'.'.join(map(str, keys))}")
        cur = cur[k]
    return cur


def under_pilot_r2(p: Path) -> bool:
    return "pilot_r2" in Path(p).resolve().parts


def load_json(p: Path, what: str) -> dict:
    if under_pilot_r2(p):
        raise Refused(f"{what} {p} is under pilot_r2/ (never read here)")
    try:
        d = json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Refused(f"{what} {p}: {type(e).__name__}: {e}") from e
    if not isinstance(d, dict):
        raise Refused(f"{what} {p}: not a JSON object")
    return d


def tid(x: str) -> str:
    return str(x).split("/")[-1]


def check_report(r: dict) -> None:
    st = need(r, "status", "run_state", "state")
    if st != "COMPLETE":
        raise Refused(f"report run state is {st!r}, not COMPLETE (P-188 O-2: the pilot is not closed; the "
                      f"resume-or-abandon choice goes to the user)")
    errs = sorted(k for k in ("a_verdict_criteria", "b_kill_resume", "g_labels_turns_oracle", "h_round2")
                  if not isinstance(r.get(k), dict) or "error" in r[k])
    if errs:
        raise Refused(f"report section error or missing section: {errs} (outside the rule: the user decides)")
    if need(r, "pilot", "label") != "PR2":
        raise Refused(f"report pilot label is {r['pilot']['label']!r}, not PR2")
    seeds = need(r, "pilot", "seeds")
    tseeds = need(r, "h_round2", "counting", "trial_seeds")
    tours = need(r, "h_round2", "tours")
    tour_seeds = sorted(t.get("seed") for t in tours if isinstance(t, dict))
    for name, s in (("pilot.seeds", seeds), ("h_round2.counting.trial_seeds", tseeds), ("tour seeds", tour_seeds)):
        if list(s) != SEEDS:
            raise Refused(f"report {name} = {s}, not exactly 28151-28160")
    per = need(r, "a_verdict_criteria", "per_trial")
    if sorted(tid(x.get("id")) for x in per if isinstance(x, dict)) != [f"s{s}" for s in SEEDS]:
        raise Refused("report a_verdict_criteria.per_trial is not exactly s28151-s28160")
    g = need(r, "g_labels_turns_oracle", "per_trial")
    if sorted(tid(x.get("id")) for x in g if isinstance(x, dict)) != [f"s{s}" for s in SEEDS]:
        raise Refused("report g_labels_turns_oracle.per_trial is not exactly s28151-s28160")


def check_predictions(p: dict, keys, what: str) -> None:
    if list(p.get("new_trials") or []) != NEW:
        raise Refused(f"{what}: new_trials = {p.get('new_trials')}, not {NEW}")
    for k in keys:
        o = (p.get(k) or {}).get("outcome")
        if o not in OUTCOMES:
            raise Refused(f"{what}: {k} has no valid outcome ({o!r})")


def check_t5t7_extra(p: dict) -> None:
    """L3/L4: the T5-T7 output must name the tours that gave scorable rows and carry its checker's SHA-256."""
    if not isinstance(p.get("new_trials_with_rows"), list):
        raise Refused("predictions T5-T7: no new_trials_with_rows list (output of an older checker?)")
    if not re.fullmatch(r"[0-9a-f]{64}", str(p.get("checker_sha256") or "")):
        raise Refused("predictions T5-T7: no checker_sha256 (output of an older checker? re-run the current one)")


def t5t7_note(p57: dict) -> str:
    """The §1.2 note on how T5-T7 were scored (L4 checker hash; L3 tours without scorable turns; M2 unscored turns)."""
    sha = p57["checker_sha256"]
    try:
        same = "same as" if sha256(T5T7_CHECKER) == sha else "**DIFFERENT from**"
    except OSError:
        same = "not compared with"
    s = (f"T5-T7 were scored by `check_predictions_t5_t7.py` (sha256 `{sha[:16]}`, from the T5-T7 output; {same} the "
         f"file in this worktree at fill time), with the README §7 rules, the X1-X3 definitions and the readings of "
         f"`PRESTATED_READINGS.md` (T5c: one correlation over the +y and -y half turns, per-side values shown).")
    nt = list(p57.get("new_trials") or [])
    withr = set(p57.get("new_trials_with_rows") or [])
    missing = [t for t in nt if t not in withr]
    s += (f" New tours with no scorable turn: **{', '.join(missing)}** (not represented in T5-T7)." if missing else
          f" Every new tour contributed scorable turns ({p57.get('n_new_turns')} in all).")
    un = p57.get("unscored_new_turns") or []
    if un:
        s += (f" **{len(un)} new turn(s) without a `turn_pose.csv` row were not scored** (T7 is reported on scorable "
              f"turns): " + "; ".join(f"{u.get('trial')} {u.get('tag')} core {f3(u.get('core_rot_deg'))}°"
                                      for u in un[:8]) + ".")
    return s


# ---------------------------------------------------------------------------------------------- per tour
def turn_failures(g_row: dict) -> list[dict]:
    out = []
    for t in g_row.get("turns") or []:
        f = t.get("criteria_5.2_failures") or []
        if f:
            out.append({"op": t.get("op"), "tag": t.get("tag"), "commanded": t.get("commanded"), "failures": f})
    return out


def short_fail(s: str, tag: str | None) -> str:
    m = re.match(r"^\[5\.2 ([^\]]+)\] (.*)$", s)
    if not m:
        return s[:90]
    body = m[2]
    if tag and body.startswith(f"{tag} "):
        body = body[len(tag) + 1:]
    return f"{m[1]} {body}"[:90]


def classify_ids(a_row: dict, stop: dict | None, n_turn_fail: int) -> tuple[list[int], list[str]]:
    """(handoff ks with a retry other than the stopped handoff, failure strings not attributed to an operation)."""
    stop_k = (stop or {}).get("k")
    retry_ks, other = set(), []
    for s in a_row.get("failures") or []:
        s = str(s)
        m = re.match(r"^\[([^\]]+)\]", s)
        fid = m[1] if m else "?"
        if fid.startswith("5.2 "):
            continue
        if stop and (fid == "5.1 ops-recorded" or fid in ("5.4 ops-completed", "5.4 safe-stop", "5.4 final-state")):
            continue
        if fid == "5.4 missed-detections" and n_turn_fail:
            continue
        if fid == "5.3 retries":
            mk = re.search(r"handoff (\d+)", s)
            if mk:
                k = int(mk[1])
                if stop is None or k != stop_k:
                    retry_ks.add(k)
                continue
        other.append(s[:160])
    return sorted(retry_ks), other


def tour_rows(r: dict) -> list[dict]:
    a = {tid(x["id"]): x for x in r["a_verdict_criteria"]["per_trial"]}
    g = {tid(x["id"]): x for x in r["g_labels_turns_oracle"]["per_trial"]}
    rows = []
    for t in sorted(r["h_round2"]["tours"], key=lambda x: x["seed"]):
        i = f"s{t['seed']}"
        stop = t.get("safe_stop")
        tf = turn_failures(g[i])
        stop_op = (stop or {}).get("op")
        tf_other = [x for x in tf if x["op"] != stop_op]
        retry_ks, other = classify_ids(a[i], stop, len(tf))
        pk = t.get("per_op_kind") or {}
        attempted = sum((pk.get(k) or {}).get("attempted", 0) for k in OP_KINDS)
        k_end = sum((pk.get(k) or {}).get("failed", 0) for k in OP_KINDS)
        if stop and k_end == 0:          # L2: a SAFE_STOP counted in no per-op failure: listed, so "any" is a bound
            other.append(f"SAFE_STOP \"{stop.get('reason')}\" (op {stop_op}, handoff {stop.get('k')}) not attributed "
                         f"to an executed operation: counted in no per-operation failure")
        events = [(x["op"], f"turn {x['tag']} ({x['commanded']}, op {x['op']}): "
                            + "; ".join(short_fail(f, x["tag"]) for f in x["failures"][:3])) for x in tf]
        if stop:
            events.append((stop_op, f"op {stop_op} ({stop.get('op_kind')}, handoff {stop.get('k')}): SAFE_STOP "
                                    f"\"{stop.get('reason')}\", state {stop.get('state')}"))
        events.sort(key=lambda e: (e[0] if isinstance(e[0], int) else 10 ** 9))
        res = {True: "PASS", False: "FAIL"}.get(t.get("pass"), "NOT EVALUATED")
        fin = (g[i].get("final_state") or {}).get("eq_full_sequence")
        md = (t.get("missed_detections") or {}).get("n", 0)
        detail = [f"ops {t.get('ops_completed')}/{t.get('n_ops')}", f"handoffs {t.get('handoffs_completed')}/"
                  f"{t.get('handoffs_planned')}", f"final state = full sequence: {fin}", f"missed detections {md}"]
        if res == "FAIL":
            detail += [e[1] for e in events[1:]]
            if retry_ks:
                detail.append(f"retries at handoff(s) {retry_ks}")
            if other:
                detail.append(f"{len(other)} other failure id(s): " + "; ".join(o[:70] for o in other[:3]))
            if not events and not other:
                detail.append("failure ids: " + ", ".join(sorted((a[i].get("failure_ids") or {}).keys())))
        if res == "PASS":
            first = ""
        elif res == "FAIL":
            first = events[0][1] if events else "not attributed to an operation (see detail)"
        else:
            first = "no criteria result"
        rows.append({"id": i, "hold": t.get("hold"), "result": res, "pass": t.get("pass"), "first": first,
                     "detail": "; ".join(detail), "n_ops": t.get("n_ops"), "attempted": attempted, "k_end": k_end,
                     "k_turn": len(tf_other), "k_retry": len(retry_ks), "other": other,
                     "turn_attempted": (pk.get("turn") or {}).get("attempted", 0),
                     "per_kind": {k: dict(pk.get(k) or {"attempted": 0, "failed": 0}) for k in OP_KINDS},
                     "stop": stop})
    return rows


# ---------------------------------------------------------------------------------------------- counts
def op_counts(rows: list[dict]) -> dict:
    n = sum(x["attempted"] for x in rows) + len(rows)                 # + one t0 per tour
    k_end = sum(x["k_end"] for x in rows)
    k_any = k_end + sum(x["k_turn"] + x["k_retry"] for x in rows)
    other = [f"{x['id']}: {o}" for x in rows for o in x["other"]]
    m = (sum(x["n_ops"] for x in rows if isinstance(x["n_ops"], int)) / len(rows) + 1) if rows else None
    return {"n": n, "k_end": k_end, "k_any": k_any, "k_turn_limit": sum(x["k_turn"] for x in rows),
            "k_retry": sum(x["k_retry"] for x in rows), "other": other, "lower_bound": bool(other),
            "p_any": k_any / n if n else None, "p_end": k_end / n if n else None,
            "cp_any": clopper_pearson(k_any, n), "cp_end": clopper_pearson(k_end, n),
            "upper1_any": upper_one_sided(k_any, n) if n else None, "tour_ops_m": m,
            "n_tours": len(rows), "n_pass": sum(x["pass"] is True for x in rows),
            "n_fail": sum(x["pass"] is False for x in rows)}


def compute(r: dict, rows: list[dict]) -> dict:
    cnt = r["h_round2"]["counting"]["all"]
    tot = op_counts(rows)
    po = cnt.get("per_op", {}).get("all", {})
    if po.get("attempted") != tot["n"] - len(rows) or po.get("failed") != tot["k_end"]:
        raise Refused(f"report counting.all.per_op.all ({po.get('failed')}/{po.get('attempted')}) does not equal the "
                      f"sum over its tours ({tot['k_end']}/{tot['n'] - len(rows)}): inconsistent report")
    if (cnt.get("n_pass"), cnt.get("n_fail")) != (tot["n_pass"], tot["n_fail"]):
        raise Refused("report counting.all n_pass/n_fail does not equal its per-tour pass values")
    by_hold = {h: op_counts([x for x in rows if x["hold"] == h]) for h in ("c1", "straddle")}
    kinds = {}
    for k in OP_KINDS:
        n_k = sum(x["per_kind"][k]["attempted"] for x in rows)
        e_k = sum(x["per_kind"][k]["failed"] for x in rows)
        a_k = e_k + (sum(x["k_turn"] for x in rows) if k == "turn" else 0)    # retries are reported apart
        kinds[k] = {"n": n_k, "k_end": e_k, "k_any": a_k, "cp_any": clopper_pearson(a_k, n_k)}
    if tot["n_pass"] + tot["n_fail"] == 0:
        raise Refused("no tour has a criteria result (all not evaluated)")
    return {"tot": tot, "by_hold": by_hold, "kinds": kinds, "cnt": cnt}


def p200(r: dict) -> dict:
    a = r["a_verdict_criteria"]
    h = r["h_round2"]
    smoke = need(a, "verdict", "status")
    d8 = need(a, "d8_judged_summary", "gate")
    kr = need(h, "kill_resume_check", "overall")
    if smoke not in SMOKE_STATUSES:
        raise Refused(f"smoke verdict status {smoke!r} is outside the P-200 (1) rule (integrity status): the user decides")
    if d8 not in D8_GATES:
        raise Refused(f"D8 gate {d8!r} is outside the P-200 (1) rule: the user decides")
    if kr not in KR_STATES:
        raise Refused(f"kill-and-resume check {kr!r} with run state COMPLETE is outside the rule: the user decides")
    c = h["counting"]["all"]
    per = [x.get("pass_") for x in a["per_trial"]]
    rows = {1: r["status"]["run_state"]["state"] == "COMPLETE", 2: smoke == "PASS", 3: all(x is True for x in per),
            4: c.get("n_pass") == c.get("n_tours") and c.get("n_fail") == 0 and c.get("n_not_evaluated", 0) == 0,
            5: kr == "PASS", 6: d8 == "PASS"}
    n_rca = (((r.get("e_carry_slip") or {}).get("summary") or {}).get("n_rca_required"))
    return {"rows": rows, "verdict": "PASS" if all(rows.values()) else "FAIL", "smoke": smoke, "d8": d8, "kr": kr,
            "n_rca": n_rca, "counting": c}


# ---------------------------------------------------------------------------------------------- S6 (option_numbers)
def s6_from_tables(tables: Path) -> dict:
    spec = importlib.util.spec_from_file_location("option_numbers_d51", HERE / "option_numbers.py")
    on = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(on)

    def rd(name):
        p = tables / "tables" / name
        if not p.is_file():
            raise Refused(f"t10 table {p} missing (needed for option_numbers S6)")
        with open(p, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))
    turns = rd("turns.csv")
    trials = sorted({t["trial"] for t in turns if t.get("set") == "PR2"})
    if not set(NEW) <= set(trials):
        raise Refused(f"t10 turns.csv has PR2 trials {trials}: tours 7-10 missing (not the t10 re-run?)")
    return {"trials_pr2": trials, "s6": on.s6_tails(turns, rd("handoff_decisions.csv"))}


# ---------------------------------------------------------------------------------------------- text pieces
def pred_text(k: str, v: dict) -> str:
    o = v["outcome"]
    why = f" ({v['why']})" if v.get("why") else ""
    g = v.get
    if k == "T1" and g("straddle_minus_c1_mm") is not None:
        s = f"straddle − c1 = {g('straddle_minus_c1_mm'):.3f} mm (n {g('n_straddle')} / {g('n_c1')})"
    elif k == "T2" and g("corr") is not None:
        s = f"corr {g('corr'):.2f}, slope {g('slope_mm_per_deg'):.3f} mm/° (n {g('n')})"
    elif k == "T3" and g("corr_z0_dz") is not None and g("corr_y0_dy_plus_x") is not None:
        s = (f"corr(z0, dz) {g('corr_z0_dz'):.2f} (n {g('n_all')}), at +x corr(y0, dy) {g('corr_y0_dy_plus_x'):.2f} "
             f"(n {g('n_plus_x')})")
    elif k == "T4":
        f = v.get("new_failures") or []
        s = ("no new failure" if not f else "; ".join(
            f"{x['trial']} {x['tag']}: core {x['core_rot_deg']:.3f}°, drift {x['drift_deg']:.3f}°, offset along axis "
            f"{f3(x.get('offset_along_axis_deg'))}°" for x in f))
    elif k == "T5a" and g("diff_deg") is not None:
        s = (f"±y half {g('mean_y_half_deg'):.3f}° vs quarter {g('mean_quarter_deg'):.3f}°, difference "
             f"{g('diff_deg'):.3f}° (n {g('n_y_half')} / {g('n_quarter')})")
    elif k == "T5b" and g("corr_core_abs_y0") is not None:
        s = f"corr {g('corr_core_abs_y0'):.2f} (n {g('n_plus_x_prime')})"
    elif k == "T5c" and g("corr_core_r0") is not None:
        ps = g("per_side_descriptive") or {}
        s = f"corr {g('corr_core_r0'):.2f} (n {g('n_y_half')}; per side " + ", ".join(
            f"{sd} {f3(ps[sd].get('corr_core_r0'))} (n {ps[sd].get('n')})" for sd in ps) + ")"
    elif k == "T6" and g("slope") is not None:
        s = f"slope {g('slope'):.3f}, sd ratio {g('sd_ratio'):.3f} (n {g('n')})"
    elif k == "T7" and v.get("turns"):
        s = (f"no pure re-seat: {g('part1_no_pure_reseat')}; ±y half perpendicular ≥ 1.0°: {g('part2_y_half_perp')}; "
             + ", ".join(f"{t['trial']} {t['tag']} {t['core_rot_deg']:.2f}° (perp {t['perp_deg']:.2f}°)"
                         for t in v["turns"][:6]))
    else:
        s = ""
    note = f" ({v['outcome_note']})" if v.get("outcome_note") else ""   # T5c reading-dependent (R3); T7 scope (R16)
    return f"**{o}**" + (f": {s}" if s else "") + why + note


def replay_text(tag: str, d: dict | None) -> str:
    if d is None:
        return "not run when this brief was filled"
    v1 = (d.get("V1") or {}).get("ok")
    if not v1:
        return "**VOID**: V1 failed (trace or signals not bit-identical, a module differs, or an exception)"
    parts = [f"V1 ok; V2 {'ok' if (d.get('V2') or {}).get('ok') else 'NOT ok'}"]
    t = d.get("turn")
    if isinstance(t, dict):
        if "error" in t:
            parts.append(f"turn checks: {t['error']}")
        else:
            if "P1a" in t:
                parts.append(f"P1a {t['P1a']} (roll fraction {t.get('P1a_roll_fraction', float('nan')):.2f})")
            parts.append(f"P1b {t.get('P1b')} (layer −1 {t.get('P1b_layer_minus1_dyaw', float('nan')):+.2f}°, core "
                         f"{t.get('P1b_core_dz', float('nan')):+.2f}°)")
            if "P1c_roll_dz_below_0p3" in t:
                parts.append(f"P1c roll dz < 0.3°: {t['P1c_roll_dz_below_0p3']} ({t.get('dz_roll', float('nan')):+.2f}°)")
    rc = d.get("receive")
    if isinstance(rc, dict):
        for ph, x in rc.items():
            if ph == "P2c_retry_same_misalignment" and isinstance(x, dict):
                parts.append(f"P2c {'held' if x.get('ok') else 'not held'} ({x.get('z1_deg')}° / {x.get('z2_deg')}°)")
            elif isinstance(x, dict):
                parts.append(f"{ph}: P2b {x.get('P2b')} (twist {x.get('P2b_twist_end_H1_deg', float('nan')):.2f}° / "
                             f"{x.get('P2b_twist_end_H2_deg', float('nan')):.2f}°), aperture {x.get('apB_end_mm', 0):.3f} mm")
            else:
                parts.append(f"{ph}: {x}")
    return "; ".join(parts)


def esc(s: str) -> str:
    return str(s).replace("|", "\\|")


def block_final_counts(r, rows, C, P, when) -> str:
    T, H = C["tot"], C["by_hold"]
    L = ["", f"### 1.1a Final counts (computed from PR2 final counts by `fill_brief.py`, {when})", "",
         "`FACT` per tour (D36 report sections a, g, h); `INFERENCE` for rates and intervals (exact two-sided 95 % "
         "Clopper-Pearson unless stated). Definitions as the G6 reliability note: exposure = executed operations plus "
         "one t0 per tour; *any* = every operation with a failure (tour-ending, §5.2 limit excess on a completed turn, "
         "a handoff retry); *tour-ending* = the operation a SAFE_STOP ended the tour at.", "",
         "| Tour | Hold | Result | First cause | Detail |", "|---|---|---|---|---|"]
    for x in rows:
        L.append(f"| {x['id']} | {x['hold']} | {x['result']} | {esc(x['first'])} | {esc(x['detail'])} |")
    mism = [f"{x['id']} (interim {'PASS' if INTERIM[x['id']] else 'FAIL'}, final {x['result']})"
            for x in rows if x["id"] in INTERIM and x["pass"] is not INTERIM[x["id"]]]
    L += ["", "- Tours 1-6 against the interim read (P-203): " + ("same results as reported at 6 of 10." if not mism else
          "**MISMATCH: " + "; ".join(mism) + ". The draft text written at 6 of 10 does not hold for these tours.**")]
    pt_lo, pt_hi = clopper_pearson(T["n_pass"], T["n_pass"] + T["n_fail"])
    L.append(f"- Tours: **{T['n_pass']} of {T['n_tours']} passed**, {T['n_fail']} failed, "
             f"{T['n_tours'] - T['n_pass'] - T['n_fail']} not evaluated; tour pass rate 95 % CI {ci(pt_lo, pt_hi, 1)}.")
    for h in ("c1", "straddle"):
        x = H[h]
        L.append(f"- {h}: tours {x['n_pass']} of {x['n_tours']} passed; per operation, any failure "
                 f"{kn(x['k_any'], x['n'])} = {pct(x['p_any'], 2)} {ci(*x['cp_any'])} (one-sided 95 % upper "
                 f"{pct(x['upper1_any'], 2)}); tour-ending {kn(x['k_end'], x['n'])} = {pct(x['p_end'], 2)} "
                 f"{ci(*x['cp_end'])}.")
    L.append(f"- **Per operation, all 10 tours: any failure {kn(T['k_any'], T['n'])} = {pct(T['p_any'], 2)} "
             f"{ci(*T['cp_any'])}**{' (LOWER BOUND, see below)' if T['lower_bound'] else ''}; tour-ending only "
             f"{kn(T['k_end'], T['n'])} = {pct(T['p_end'], 2)} {ci(*T['cp_end'])}. Of the {T['k_any']}: "
             f"{T['k_end']} tour-ending, {T['k_turn_limit']} §5.2 limit excesses on completed turns, {T['k_retry']} "
             f"handoff retries. (Interim at 6 of 10, G6 note: 3/150 any, 1/150 tour-ending.)")
    L.append("- Per kind (k any / n; tour-ending in brackets): " + "; ".join(
        f"{KIND_NAME[k]} {kn(v['k_any'], v['n'])} ({v['k_end']}) {ci(*v['cp_any'], 1)}"
        for k, v in C["kinds"].items() if k in OP_KINDS) + f"; t0 0/{T['n_tours']} (a t0 failure would be listed "
                                                             f"below)."
             + (f" Handoff retries not split by kind: {T['k_retry']}." if T["k_retry"] else ""))
    if T["other"]:
        L.append(f"- **{len(T['other'])} criteria failure id(s) not attributed to an operation by `fill_brief.py`** "
                 f"(so *any* is a lower bound; use the G6 attribution `g6_verdict.op_failures` for an exact count): "
                 + "; ".join(esc(o[:120]) for o in T["other"][:8]))
    L.append(f"- P-200 (1) rows read from the report: 1 run state {r['status']['run_state']['state']}; 2 smoke verdict "
             f"{P['smoke']}; 3 every per-trial pass: {P['rows'][3]}; 4 counting all {P['counting'].get('n_pass')} pass / "
             f"{P['counting'].get('n_fail')} fail / {P['counting'].get('n_not_evaluated', 0)} not evaluated of "
             f"{P['counting'].get('n_tours')}; 5 kill-and-resume {P['kr']}; 6 D8 {P['d8']}; 7 n_rca_required "
             f"{P['n_rca']} (a finding, not a pass condition).")
    L.append("- Not in the report, so not filled here: the X9 disclosure (the time the s28157 record was written, "
             "README §7 X9), still to be added by hand.")
    return "\n".join(L) + "\n"


def block_options(C, S6, when) -> str:
    T, H = C["tot"], C["by_hold"]
    ne = T["n_pass"] + T["n_fail"]
    pt = T["n_pass"] / ne if ne else None
    m = T["tour_ops_m"]
    q_any = (1 - T["p_any"]) ** m
    q_end = (1 - T["p_end"]) ** m
    pstar = 1 - TARGET ** (1 / OPS_FULL)
    lo, hi = T["cp_any"]
    L = ["", f"### 3.0 Numbers recomputed from PR2 final counts (`fill_brief.py`, {when}; `INFERENCE`)", "",
         "These replace, for the decision, the numbers below that were computed from the interim 4 of 6 tours and "
         "3/150 operations (the text below is unchanged). Independent tours and operations at one rate are an "
         "`ASSUMPTION`.", "",
         f"- Per-tour pass rate {T['n_pass']}/{ne} = {pct(pt)}: P(10 of 10) = {prob(pt ** 10)}, P(30 of 30) = "
         f"{prob(pt ** 30)}, P(at least 16 of 20) = {prob(p_at_least(16, 20, pt))} (interim 4/6: 0.02, 5 × 10^-6, "
         f"0.15).",
         f"- From the per-operation rates over m = {m:.1f} ops per tour (mean planned ops + t0): any failure "
         f"{pct(T['p_any'], 2)} gives a tour pass probability {pct(q_any)}, P(10 of 10) = {prob(q_any ** 10)}, "
         f"P(30 of 30) = {prob(q_any ** 30)}, P(at least 16 of 20) = {prob(p_at_least(16, 20, q_any))}; tour-ending "
         f"only {pct(T['p_end'], 2)} gives {pct(q_end)}, P(10 of 10) = {prob(q_end ** 10)}, P(30 of 30) = "
         f"{prob(q_end ** 30)}, P(at least 16 of 20) = {prob(p_at_least(16, 20, q_end))} (interim: 0.568 / 0.83 per "
         f"tour; 0.03 / 0.75 for 16 of 20)."]
    for h, label in (("c1", "Option B (c1 only)"), ("straddle", "Straddle, for comparison")):
        x = H[h]
        ne_h = x["n_pass"] + x["n_fail"]
        pt_h = x["n_pass"] / ne_h if ne_h else None
        mh = x["tour_ops_m"]
        up2, up1 = x["cp_any"][1], x["upper1_any"]
        p10 = prob(pt_h ** 10) if pt_h is not None else "-"
        L.append(f"- {label}: tours {x['n_pass']}/{ne_h} passed (P(10 of 10) at that rate {p10}; {ne_h} tours cannot "
                 f"predict 10 of 10); "
                 f"per op {kn(x['k_any'], x['n'])}, two-sided 95 % upper {pct(up2)} (one-sided {pct(up1)}); over "
                 f"{mh:.1f} ops a tour passes {pct((1 - x['p_any']) ** mh)} at the point rate and {pct((1 - up2) ** mh)} "
                 f"at the two-sided upper bound; P(10 of 10) {prob(((1 - x['p_any']) ** mh) ** 10)} at the point rate, "
                 f"{prob(((1 - up2) ** mh) ** 10)} at the upper bound." + (" (Interim c1: 0/81, upper 4.5 %, 28 % per "
                                                                         "28-op tour.)" if h == "c1" else ""))
    L.append(f"- G6 projections (S = (1 − p)^n): any failure {pct(T['p_any'], 2)} gives a 10-move scramble "
             f"({OPS_10_MOVE} ops) {pct((1 - T['p_any']) ** OPS_10_MOVE)} [{pct((1 - hi) ** OPS_10_MOVE)}, "
             f"{pct((1 - lo) ** OPS_10_MOVE)}] and a full solve ({OPS_FULL} ops) {pct((1 - T['p_any']) ** OPS_FULL)} "
             f"[{pct((1 - hi) ** OPS_FULL)}, {pct((1 - lo) ** OPS_FULL)}]; tour-ending only {pct(T['p_end'], 2)}: "
             f"{pct((1 - T['p_end']) ** OPS_10_MOVE)} and {pct((1 - T['p_end']) ** OPS_FULL)}. 80 % full-solve "
             f"success needs p ≤ {pct(pstar, 3)}: the final rate is {T['p_any'] / pstar:.1f}× too high "
             f"(interval {lo / pstar:.1f}-{hi / pstar:.1f}×). (Interim: 36.6 % / 13.7 %, 51.8 % tour-ending only, "
             f"8.8×.)" + (" The *any* count is a lower bound (§1.1a), so these are optimistic." if T["lower_bound"]
                          else ""))
    s6 = S6["s6"]

    def g(key, col, f):
        return (s6.get(key) or {}).get(col, {}).get(f)
    L.append(f"- `option_numbers.py` S6 normal-tail sketch, recomputed on the t10 tables (PR2 trials "
             f"{S6['trials_pr2'][0]}-{S6['trials_pr2'][-1]}, plus D10): c1 core rotation (PR2 + D10, n "
             f"{(s6.get('c1/both') or {}).get('n_turns')}) P(10 of 10) = {prob(g('c1/both', 'core_rot_deg', 'P_10_of_10'))}, "
             f"P(30 of 30) = {prob(g('c1/both', 'core_rot_deg', 'P_30_of_30'))}; straddle P(10 of 10) = "
             f"{prob(g('straddle/both', 'core_rot_deg', 'P_10_of_10'))}; c1 drift P(10 of 10) = "
             f"{prob(g('c1/both', 'drift_deg', 'P_10_of_10'))}; A2 per-closure tail c1 "
             f"{(s6.get('A2_c1') or {}).get('p_closure')}, straddle {(s6.get('A2_straddle') or {}).get('p_closure')} "
             f"(OPTION_DESIGNS at 6 of 10: 0.60, 0.21, 0.10).")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------------------------------------- filling
def sub_once(text: str, old: str, new: str, slot: str, log: list) -> str:
    n = text.count(old)
    if n != 1:
        raise Refused(f"draft slot {slot!r}: expected text found {n} times (the draft changed?): {old[:80]!r}")
    log.append(slot)
    return text.replace(old, new, 1)


def sub_line(text: str, prefix: str, new_last: str, slot: str, log: list, old_last: str = "`⟦FILL⟧` |") -> str:
    lines = text.split("\n")
    hit = [i for i, x in enumerate(lines) if x.startswith(prefix) and x.endswith(old_last)]
    if len(hit) != 1:
        raise Refused(f"draft slot {slot!r}: {len(hit)} table lines start with {prefix!r} and end with {old_last!r}")
    i = hit[0]
    lines[i] = lines[i][: -len(old_last)] + new_last + " |"
    log.append(slot)
    return "\n".join(lines)


def fill(draft: str, r: dict, p14: dict, p57: dict, replays: dict, S6: dict, prov: dict) -> tuple[str, list]:
    rows = tour_rows(r)
    C = compute(r, rows)
    P = p200(r)
    if P["verdict"] == "PASS":
        raise Refused("the mechanical P-200 (1) reading of the report is PASS: this FAIL-path brief does not apply "
                      "(use the PASS path, tools/post_pr2.sh); nothing written")
    T = C["tot"]
    when = prov["filled_utc"]
    log: list = []
    t = draft
    done = need(r, "b_kill_resume", "logs", "pilot_done_mtime_utc")
    if not done:
        raise Refused("report b_kill_resume.logs.pilot_done_mtime_utc is empty")
    t = sub_once(t, "Tours 7-10 and the four prepared replays have not been read or run. Their\nslots are marked "
                    "`⟦FILL⟧`.",
                 "Tours 7-10: their slots were filled mechanically by `fill_brief.py` (see the note below); the "
                 "replays\nare stated as run or not run in §1.3.", "header: FILL marker sentence", log)
    wt = ("The report came from the `g4-pr2-report` worktree: its git checks (section b) are of that worktree's "
          "HEAD." if "Rubiknetic_wt_g4_pr2_report" in prov["report"] else
          "**The report is not from the `Rubiknetic_wt_g4_pr2_report` worktree (AFTER_PILOT_FAIL_PATH step 1): "
          "state where it came from.**")
    banner = (f"\n> **Filled {when} by `experiments/D51_pr2_rca/fill_brief.py`** from the D36 report "
              f"`{prov['report']}` (sha256 `{prov['report_sha'][:16]}`), `{prov['p14']}` (sha256 "
              f"`{prov['p14_sha'][:16]}`), `{prov['p57']}` (sha256 `{prov['p57_sha'][:16]}`), t10 tables "
              f"`{prov['tables']}`, replays: {prov['replays']}. Only the draft's result slots were filled, and §1.1a and "
              f"§3.0 were inserted (labelled as computed from PR2 final counts); all other text is the draft's, "
              f"written at 6 of 10 tours. {wt} Run state {r['status']['run_state']['state']}; final count "
              f"{T['n_pass']} of {T['n_tours']} passed. The recommendation (§5) is still empty: it is written only "
              f"after this, labelled `PROPOSAL`.\n")
    t = sub_once(t, "(DRAFT, 2026-12-19)\n", "(DRAFT, 2026-12-19)\n" + banner, "banner", log)
    t = sub_once(t, "tours 7-10 (about `⟦FILL: date⟧`)", f"tours 7-10 (ended: `PILOT_DONE` written {done}, from the "
                                                         f"D36 report)", "page 1: date", log)
    by_id = {x["id"]: x for x in rows}
    for i, hold in DRAFT_HOLDS.items():
        x = by_id[i]
        if x["hold"] != hold:
            raise Refused(f"report hold of {i} is {x['hold']!r}, the draft (P-196 parity) says {hold!r}")
        t = sub_once(t, f"| {i} | {hold} | `⟦FILL⟧` | `⟦FILL⟧` | `⟦FILL⟧` |",
                     f"| {i} | {hold} | {x['result']} | {esc(x['first'])} | {esc(x['detail'])} |", f"table {i}", log)
    t = sub_once(t, "`⟦FILL: only if the P-196 E_z top-up added them⟧`", "not in the trial list (the report's seeds are "
                                                                         "exactly 28151-28160)", "table s28161/2", log)
    c = P["counting"]
    ne = c.get("n_not_evaluated", 0)
    t = sub_once(t, "Final count: `⟦FILL: k of 10⟧`;", f"Final count: **{c.get('n_pass')} of {c.get('n_tours')} "
                                                       f"passed** ({c.get('n_fail')} failed, {ne} not evaluated);",
                 "P-200: k of 10", log)
    t = sub_once(t, "run state `⟦FILL: COMPLETE / INCOMPLETE⟧`", f"run state **{r['status']['run_state']['state']}**",
                 "P-200: run state", log)
    t = sub_once(t, "kill-and-resume `⟦FILL⟧`; D8 `⟦FILL⟧`.", f"kill-and-resume **{P['kr']}**; D8 **{P['d8']}**.",
                 "P-200: kill-resume, D8", log)
    failing = [str(k) for k, ok in P["rows"].items() if not ok]
    t = sub_once(t, "The verdict is taken only on\n  the complete set (P-203).",
                 "The verdict is taken only on\n  the complete set (P-203). Mechanical reading of P-200 (1) rows 1-6 "
                 f"from the report (`fill_brief.py`): **{P['verdict']}** (rows not holding: {', '.join(failing)}); "
                 f"row 7 n_rca_required = {P['n_rca']} (a finding).", "P-200: mechanical reading", log)
    t = sub_once(t, "0 of 29 carries failed.\n", "0 of 29 carries failed.\n" + block_final_counts(r, rows, C, P, when),
                 "insert §1.1a", log)
    t = sub_once(t, "(D51 §7; `⟦FILL⟧` after `PILOT_DONE`)", "(D51 §7; results filled from "
                                                             "`predictions_T1_T4.json` and `predictions_T5_T7.json`)",
                 "§1.2 heading", log)
    for k in T14:
        t = sub_line(t, f"| {k} |", pred_text(k, p14[k]), f"§1.2 {k}", log)
    for k in T57:
        t = sub_line(t, f"| {k} |", pred_text(k, p57[k]), f"§1.2 {k}", log)
    t = sub_once(t, "\nDisclosure to add after `PILOT_DONE`",
                 f"\n{t5t7_note(p57)}\n\nDisclosure to add after `PILOT_DONE`", "§1.2 T5-T7 code note", log)
    for k in REPLAYS:
        rt = replay_text(k, replays.get(k))
        t = sub_line(t, f"| {k} |", rt if replays.get(k) is not None else f"{rt} ({when})", f"§1.3 {k}", log)
    t = sub_once(t, "(`⟦FILL: k of 10⟧` PR2 tours passed every check)",
                 f"({c.get('n_pass')} of {c.get('n_tours')} PR2 tours passed every check)", "option D: k of 10", log)
    t = sub_once(t, "## 3. The options\n", "## 3. The options\n" + block_options(C, S6, when), "insert §3.0", log)
    left = [f"line {i + 1}: {x.strip()[:100]}" for i, x in enumerate(t.split("\n")) if "⟦FILL" in x]
    if left:
        raise Refused("placeholders would remain unfilled: " + " | ".join(left))
    return t, log


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("report", type=Path)
    ap.add_argument("--predictions", required=True, type=Path)
    ap.add_argument("--predictions-t5t7", required=True, type=Path)
    ap.add_argument("--tables-dir", type=Path, default=None)
    ap.add_argument("--replay-dir", type=Path, default=None)
    ap.add_argument("--draft", type=Path, default=DRAFT)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--now", default=None, help=argparse.SUPPRESS)       # tests: a fixed fill time
    a = ap.parse_args(argv)
    try:
        out = a.out
        if under_pilot_r2(out):
            raise Refused(f"output {out} is under pilot_r2/")
        if out.resolve() == a.draft.resolve():
            raise Refused("the output is the draft (the draft is never edited in place)")
        if out.exists():
            raise Refused(f"{out} exists (never overwritten; move it away or give --out)")
        r = load_json(a.report, "report")
        check_report(r)
        p14 = load_json(a.predictions, "predictions T1-T4")
        p57 = load_json(a.predictions_t5t7, "predictions T5-T7")
        check_predictions(p14, T14, "predictions T1-T4")
        check_predictions(p57, T57, "predictions T5-T7")
        check_t5t7_extra(p57)
        if Path(str(p14.get("tables_dir"))).resolve() != Path(str(p57.get("tables_dir"))).resolve():
            raise Refused(f"the prediction files name different table folders: {p14.get('tables_dir')!r} vs "
                          f"{p57.get('tables_dir')!r}")
        if a.tables_dir is not None and a.tables_dir.resolve() != Path(str(p14.get("tables_dir"))).resolve():
            raise Refused(f"--tables-dir {a.tables_dir} is not the predictions' table folder "
                          f"{p14.get('tables_dir')!r} (L6)")
        tables = a.tables_dir or Path(str(p14.get("tables_dir")))
        if under_pilot_r2(tables):
            raise Refused(f"tables dir {tables} is under pilot_r2/")
        S6 = s6_from_tables(tables)
        replays, rdesc = {}, "none given"
        if a.replay_dir is not None:
            if under_pilot_r2(a.replay_dir):
                raise Refused(f"replay dir {a.replay_dir} is under pilot_r2/")
            for k in REPLAYS:
                f = a.replay_dir / k / "d51_checks.json"
                replays[k] = load_json(f, f"replay {k}") if f.is_file() else None
            rdesc = f"`{a.replay_dir}` ({', '.join(k for k in REPLAYS if replays[k] is not None) or 'none found'})"
        draft = a.draft.read_text(encoding="utf-8")
        prov = {"filled_utc": a.now or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "report": str(a.report), "report_sha": sha256(a.report), "p14": str(a.predictions),
                "p14_sha": sha256(a.predictions), "p57": str(a.predictions_t5t7), "p57_sha": sha256(a.predictions_t5t7),
                "tables": str(tables), "replays": rdesc}
        text, log = fill(draft, r, p14, p57, replays, S6, prov)
    except Refused as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "x", encoding="utf-8", newline="\n") as f:
        f.write(text)
    d = list(difflib.unified_diff(draft.split("\n"), text.split("\n"), lineterm="", n=0))
    rem = sum(1 for x in d if x.startswith("-") and not x.startswith("---"))
    add = sum(1 for x in d if x.startswith("+") and not x.startswith("+++"))
    print(f"written {out}")
    print(f"diff against {a.draft}: {rem} draft lines replaced, {add} lines in their place or inserted; "
          f"{len(log)} slots/insertions:")
    for s in log:
        print(f"  - {s}")
    print("no ⟦FILL⟧ left; the draft was not changed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
