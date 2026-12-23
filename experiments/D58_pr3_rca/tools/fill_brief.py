"""D58 (UNSCORED): pilot-aware copy of D51's fill_brief.py (gap G-8 of docs/G4_AFTER_PR3_RUNBOOK.md).

Written on 2026-12-22 AFTER PR3 launched (2026-12-22T17:16:02Z, main 49cac47) and BEFORE any PR3 record was read:
nothing under pilot_r3/run/ or pilot_r3/logs/ was listed or read (only an existence check for logs/PILOT_DONE); tested
on synthetic inputs only. It changes none of the pre-stated readings (b5c5f14) and only reports them.

--pilot PR2 (default) is D51's filler: the code path is D51's (experiments/D51_pr2_rca/fill_brief.py on g4-pr2-rca,
last changed in baeb035), unchanged except that its D51 inputs (check_predictions_t5_t7.py, option_numbers.py, the
draft) are found from D51's folder, PR3-mode options and pilot_r3/ paths are refused, and its output is byte for byte
D51's (including the banner's
"`experiments/D51_pr2_rca/fill_brief.py`", kept so that the PR2 output is identical; test_fill_brief_d58.py and the
runbook's G-8 row record the proof). D51 itself is not edited.

--pilot PR3 writes the PR3 scope brief (a NEW file, default docs/G4_SCOPE_BRIEF_PR3.md): the c1-only outcome and what
each outcome triggers under P-209..P-212 and docs/G4_AFTER_PR3_RUNBOOK.md (sections 2, 3, 3.0 and 3.3). It is
generated, not filled into a draft (no PR3 draft exists). Inputs (all read only, nothing under pilot_r2/ or pilot_r3/):
  REPORT        the D36 report JSON for PR3 (experiments/D36_pilot_report/results/pr3_pilot_final.json, step S1)
  --check       the mechanical PR3 reading of tools/post_pr3.sh (results/pr3_pilot_final_pr3_check.json, step S1)
  --outcome     PASS, FAIL or INCOMPLETE: the user's accepted reading (step S2); must equal the check's
  --readings    check_pr3_readings.py output (D58 pre-stated readings, runbook F4); required for FAIL, optional
                otherwise; its checker_sha256 must be the one recorded in PR3_PRESTATED_READINGS.md (b5c5f14), its
                records_dir the PR3 record folder, and its missing records those of the report (none if COMPLETE)
  --rulings     apply_rulings.py output made from exactly that readings file (with --readings): the brief quotes the
                checker's reading and the ruled reading (R1-R7) side by side, with every difference
Guards (exit 2, nothing written): BEFORE any input is opened, experiments/E9_scored_g4/pilot_r3/logs/PILOT_DONE of
the main tree must exist (existence only; the marker is never read; fixed path, no command-line override), or, for an
interrupted or abandoned run, the main tree's experiments/D36_pilot_report/results/pr3_run_ended.json written by
tools/post_pr3.sh --declare-ended (validated by run_ended.py; the brief says so); PR2-mode
options in PR3 mode and PR3-mode options in PR2 mode; any input or output under pilot_r2/ or pilot_r3/; an existing
output. After opening: a report whose pilot label is not PR3, whose registered seeds (pilot.seeds,
counting.trial_seeds) are not exactly 28163-28172, whose section-a rows are not exactly s28163-s28172 (ruling V3;
rows with present false are registered trials without a record, review finding 5), whose tours and rows with a
record are not the same seeds (all of them if COMPLETE, a subset if INCOMPLETE) or any hold other than c1
(P-211 (a)); a section error in a, b, g or h; a state outside the P-200 (1) rule; a check file that is UNDECIDABLE,
whose re-judge is not AGREE (V1), is not for PR3 c1, or disagrees with --outcome, with this tool's own reading of the
report or with the report's failing or missing trials; a readings file that is not the PR3 set (trials
s28163-s28172, c1, the PR3 record folder) or not from the pre-stated checker; a rulings file not made by the committed
apply_rulings.py from that readings file. The brief has no recommendation (written afterwards, labelled PROPOSAL).
The review fixes (findings 5, 8, 10, 12; rulings V1-V4, R1-R7) were added 2026-12-22 after PR3 launched and before
any PR3 record was read.

Usage (WSL, the main tree after PR3's PILOT_DONE; one Python process; no MuJoCo):
  python -B /mnt/c/dev/Rubiknetic_wt_post_pr3/experiments/D58_pr3_rca/tools/fill_brief.py --pilot PR3 \\
      experiments/D36_pilot_report/results/pr3_pilot_final.json \\
      --check experiments/D36_pilot_report/results/pr3_pilot_final_pr3_check.json --outcome FAIL \\
      --readings /mnt/c/dev/Rubiknetic_wt_post_pr3/experiments/D58_pr3_rca/results/pr3_readings.json \\
      --rulings /mnt/c/dev/Rubiknetic_wt_post_pr3/experiments/D58_pr3_rca/results/pr3_readings_ruled.json \\
      --out /mnt/c/dev/Rubiknetic_wt_post_pr3/docs/G4_SCOPE_BRIEF_PR3.md

----- D51's docstring (PR2 mode), unchanged:

D51 (UNSCORED): fill the result slots of the G4 scope brief mechanically, after PR2 has ended (FAIL path).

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
REPO = HERE.parents[2]                                   # D51: experiments/D51_pr2_rca -> parents[1]
D51 = REPO / "experiments" / "D51_pr2_rca"               # D51's inputs are read from D51's folder (not copied)
DRAFT = REPO / "docs" / "G4_SCOPE_DECISION_BRIEF_DRAFT.md"
OUT = REPO / "docs" / "G4_SCOPE_DECISION_BRIEF_FILLED.md"

SEEDS = list(range(28151, 28161))
NEW = [f"s{s}" for s in range(28157, 28161)]
DRAFT_HOLDS = {"s28157": "straddle", "s28158": "c1", "s28159": "straddle", "s28160": "c1"}
INTERIM = {"s28151": False, "s28152": True, "s28153": False, "s28154": True, "s28155": True, "s28156": True}
T14, T57 = ("T1", "T2", "T3", "T4"), ("T5a", "T5b", "T5c", "T6", "T7")
OUTCOMES = {"HELD", "FALSIFIED", "UNDECIDABLE", "NOT_TESTED"}
REPLAYS = ("Q1", "Q1c", "Q2", "Q2c")
T5T7_CHECKER = D51 / "check_predictions_t5_t7.py"       # L4: its SHA-256 is read from the T5-T7 output, not hard-coded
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


def v7_pending_with_failing_tour(r: dict) -> bool:
    """PR3 only, ruling V7 (addendum 3, d5193258): a kill-and-resume check that is neither PASS nor FAIL, with at
    least one tour with a record failing, reads FAIL (P-212 (2) needs every tour to pass)."""
    kr = ((r.get("h_round2") or {}).get("kill_resume_check") or {}).get("overall")
    rows = (r.get("a_verdict_criteria") or {}).get("per_trial") or []
    return kr not in KR_STATES and any(isinstance(x, dict) and x.get("present") is not False
                                       and x.get("pass_") is not True for x in rows)


def p200(r: dict, pr3_v7: bool = False) -> dict:
    a = r["a_verdict_criteria"]
    h = r["h_round2"]
    smoke = need(a, "verdict", "status")
    d8 = need(a, "d8_judged_summary", "gate")
    kr = need(h, "kill_resume_check", "overall")
    if smoke not in SMOKE_STATUSES:
        raise Refused(f"smoke verdict status {smoke!r} is outside the P-200 (1) rule (integrity status): the user decides")
    if d8 not in D8_GATES:
        raise Refused(f"D8 gate {d8!r} is outside the P-200 (1) rule: the user decides")
    if kr not in KR_STATES and not (pr3_v7 and v7_pending_with_failing_tour(r)):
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
    spec = importlib.util.spec_from_file_location("option_numbers_d51", D51 / "option_numbers.py")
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


# ============================================================================================== PR3 mode (D58)
PR3_SEEDS = list(range(28163, 28173))                     # P-212 (1)
PR3_IDS = [f"s{s}" for s in PR3_SEEDS]
PR3_PILOT_DONE = Path("/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3/logs/PILOT_DONE")  # main tree; fixed
PR3_OUT = REPO / "docs" / "G4_SCOPE_BRIEF_PR3.md"
PR3_OUTCOMES = ("PASS", "FAIL", "INCOMPLETE")
# review findings 5, 8, 10, 12 and rulings V1-V4, R1-R7 (added 2026-12-22 after PR3 launched, before any PR3 record
# was read): the run-ended declaration for an interrupted or abandoned run (no PILOT_DONE; tools/run_ended.py),
# the record folder the readings must come from, and apply_rulings.py's output quoted beside the checker's
PR3_ENDED = Path("/mnt/c/dev/Rubiknetic/experiments/D36_pilot_report/results/pr3_run_ended.json")   # main tree
# ruling V8 (PR3_CRASH_EXCEPTION_BEFORE_READING.md; added 2026-12-23 after PR3's start 2 was killed at 00:57:19Z and
# before any PR3 record was opened): PILOT_DONE alone is no proof of the end (run_ended.pilot_ended, PROC), and the
# kill-and-resume waiver is decided by tools/v8.py from the cause file below (main tree; fixed)
PR3_PROC = "/proc"
PR3_V8_CAUSE = HERE.parent / "PR3_V8_CAUSE.json"      # this tree's, committed on g4-post-pr3-plan (V8 review M4)
PR3_GIT_REPO = Path("/mnt/c/dev/Rubiknetic")           # its commit time: the main repository's ref of that branch
V8_DISCLOSURE = (
    "PR3 was interrupted by an unplanned stop (`FACT`, PR3_CRASH_EXCEPTION_BEFORE_READING.md): start 2 ended at "
    "2026-12-23T00:57:19Z during tour 3, with \"BrokenProcessPool: A process in the process pool was terminated "
    "abruptly\" and exit 3; 2 of 10 tours had a record; s28165's first attempt was lost and was re-run from its "
    "beginning in start 3, the one manual resume (from about 01:52Z). The likely cause was memory exhaustion by "
    "another project on the same machine (polypanda_v43train, 561 runaway helper processes); PR3 ran beside that "
    "project by choice (P-218). This project's own assistant agents held about 0.6 GB of resident memory when they "
    "were stopped at about 00:50Z, seven minutes before the kill, after running in the hour before; with the PR3 "
    "worker they held about 7 % of memory and swap (`INFERENCE`, independent review), so they made the shortage come "
    "somewhat sooner: the cause is external to the simulation, not unrelated to this project. The user approved an "
    "exception, ruling V8, which loosens a rule after launch: V2 (a start k >= 3 or start 2 not exiting 0 fails PR3) "
    "was itself written after launch and before the crash, and V8 relaxes it for this one event; the tools that apply "
    "V8 were changed after the crash. Exactly two kill-and-resume items (\"one scripted resume only (no start k >= 3)\", "
    "\"start 2 ended with exit 0\") are waived in this project's own reading, only if the cause was confirmed "
    "external from the kernel log and committed before start 3 ended, nothing else deviates and every other item "
    "passes; all 10 tours must still pass. The cause file holds the raw kernel-log lines only; the tool reads the "
    "process, its size and time from them. It was to be committed as early as possible, because start 3 printed one "
    "line per finished tour long before it ended; its commit time and the number of ledger lines (finished tours) at "
    "writing are stated below; the D36 report's own FAIL of that check is unchanged and is shown beside "
    "the waiver. V8 was decided before any PR3 result was seen. That no record had been opened rests on the project's "
    "own statement and commit times; lines of start2.log were read to diagnose the crash (the exception file says "
    "they named no tour outcome), which an outsider cannot check. The strongest objection, in plain words: \"You wrote "
    "down that a manual resume can never pass. Hours later it happened to you, and you changed the rule for your own "
    "run. You decide yourselves whether the cause was external, your own jobs were using memory too, and only your "
    "word says that nobody had looked.\" A PR3 pass under V8 is therefore an unscored pilot result with this "
    "exception attached; \"passed 10 of 10\" without it would mislead.")
PR3_RECORDS = {"experiments/E9_scored_g4/pilot_r3/run/results/PR3",
               "/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3/run/results/PR3"}
APPLY_RULINGS = HERE.parent / "apply_rulings.py"
V2_TEXT = ("Ruling V2 (PR3_RULINGS_BEFORE_READING.md): after an unplanned interruption and a manual resume PR3 cannot "
           "pass: the kill-and-resume check fails (a start k >= 3, or start 2 not exiting 0) and that fails PR3 "
           "(P-212 (2)); it is not loosened. A pause without a process exit (the laptop sleeping) is not a start.")
READINGS_CHECKER_SHA = "dc57851bd2df168fbc1c3c999b4c2680e7d79b3f0dcfcc521d8cb491f626ee85"   # b5c5f14 (PRESTATED §0)
P_KEYS = ("P1_c1_closures_le_55p90", "P2_no_A2I1_safe_stop", "P3_T4_failures_have_offset", "P4_T5a_y_half_vs_quarter",
          "P5_T6_offset_persistence", "P6_T5b_plus_x_prime_offset", "P7_T10_plus_x_half_line")
P_TEXT = {  # PR3_PRESTATED_READINGS.md §3 (prediction) and "What they mean" (stated in b5c5f14, before PR3)
    "P1_c1_closures_le_55p90": ("every c1 first B closure ≤ 55.90 mm",
                                "c1-only did not remove the closure problem (the F4 readings say how)"),
    "P2_no_A2I1_safe_stop": ("no SAFE_STOP \"A2/I1\" in PR3 (variant B's premise)",
                             "c1-only did not remove the closure problem (the F4 readings say how)"),
    "P3_T4_failures_have_offset": ("T4 restated: every core-rotation or drift failure has a_par ≥ 1.0° (C1)",
                                   "weakens C1 as the general driver"),
    "P4_T5a_y_half_vs_quarter": ("T5a restated: ±y half turns rotate the core ≥ 0.3° more than quarter turns (C5)",
                                 "weakens C5"),
    "P5_T6_offset_persistence": ("T6 restated: slope of z1 on z0 in [0.5, 0.95] and sd ratio < 1 (partial "
                                 "persistence)", "contradicts partial persistence of offsets"),
    "P6_T5b_plus_x_prime_offset": ("T5b restated: within +x prime turns corr(core rotation, |y0|) ≥ 0.5 (C1, t2's "
                                   "class)", "weakens C1 in s28153 t2's class"),
    "P7_T10_plus_x_half_line": ("T10 line out of sample: +x half turns, slope < -1.0 and intercept < -0.2°",
                                "withdraws the T10 line (it was post hoc)"),
}
READING_MEANING = {  # PR3_PRESTATED_READINGS.md §2 "What each reading means for the RCA" (b5c5f14)
    "C1": "the inherited offset is still the driver at c1; c1-only did not address it (points to squaring the cube "
          "in A's grip before turns or receives, option A family)",
    "C5": "the ±y half-turn class is the driver; squaring would not remove it (points to a planner cost or exclusion "
          "for that edge class)",
    "C1+C5": "the s28151 t18 pattern; both families are needed",
    "NONE": "a core-rotation excess with neither signature; the PR2 RCA does not explain it; replay needed before any "
            "fix family is named",
    "DRIFT_WITH_CORE": "one event, read by its core rotation (C3)",
    "DRIFT_WITHOUT_CORE": "the non-target layers rotated on their own; new (D51 cause 3 does not apply)",
    "A2_WIDE_OFFSET": "c1-only removed C2's straddle baseline but not its inherited-offset tail (C1 class again)",
    "A2_WIDE_BASELINE": "the premise of variant B (c1 closures have about 10 sd of margin) is wrong for PR3's plans",
    "A2_EMPTY": "a cube loss: the carry fixes did not hold",
    "OUTSIDE_PR2_MECHANISMS": "a failure class PR2 did not show; reported as such, not re-read as a PR2 class",
    "CHECK_BY_HAND": "a turn's ok_* flag disagrees with its value (F1): check by hand",
}
NO_MEANING = "no meaning was pre-stated for this reading (PR3_PRESTATED_READINGS.md §2); not a PR2 mechanism (F6)"
SET_READINGS = {"EXPLAINED_BY_PR2_MECHANISMS", "NOT_EXPLAINED_BY_PR2_MECHANISMS", "PARTLY_EXPLAINED",
                "NO_FAILURE_EVENT_IN_RECORDS", "NOT_DECIDABLE_FROM_RECORDS"}


def under_pilot_r3(p: Path) -> bool:
    parts = Path(str(p).replace("\\", "/")).parts
    return "pilot_r3" in parts or "pilot_r3" in Path(p).resolve().parts


def under_pilot(p: Path) -> bool:
    return under_pilot_r2(p) or under_pilot_r3(p)


def check_report_pr3(r: dict) -> str:
    """PR3 report checks (refuses anything but the PR3 block 28163-28172, all c1). Returns the run state."""
    st = need(r, "status", "run_state", "state")
    errs = sorted(k for k in ("a_verdict_criteria", "b_kill_resume", "g_labels_turns_oracle", "h_round2")
                  if not isinstance(r.get(k), dict) or "error" in r[k])
    if errs:
        raise Refused(f"report section error or missing section: {errs} (outside the rule: the user decides)")
    if need(r, "pilot", "label") != "PR3":
        raise Refused(f"report pilot label is {r['pilot']['label']!r}, not PR3")
    for name, s in (("pilot.seeds", need(r, "pilot", "seeds")),
                    ("h_round2.counting.trial_seeds", need(r, "h_round2", "counting", "trial_seeds"))):
        if list(s) != PR3_SEEDS:
            raise Refused(f"report {name} = {s}, not exactly 28163-28172 (P-212 (1))")
    tours = [t for t in need(r, "h_round2", "tours") if isinstance(t, dict)]
    ts = sorted(t.get("seed") for t in tours)
    a_rows = [x for x in need(r, "a_verdict_criteria", "per_trial") if isinstance(x, dict)]
    a_all = sorted(tid(x.get("id")) for x in a_rows)
    if a_all != PR3_IDS:                                   # ruling V3: one row per registered trial, present or not
        raise Refused(f"report section a lists {a_all}, not exactly s28163-s28172 once each (ruling V3)")
    # review finding 5: section a also lists registered trials without a record (present false); compared apart
    ids = {"a": sorted(tid(x.get("id")) for x in a_rows if x.get("present") is not False),
           "g": sorted(tid(x.get("id")) for x in need(r, "g_labels_turns_oracle", "per_trial") if isinstance(x, dict))}
    if len(set(ts)) != len(ts) or not set(ts) <= set(PR3_SEEDS) or (st == "COMPLETE" and ts != PR3_SEEDS):
        raise Refused(f"report tour seeds {ts} are not {'exactly' if st == 'COMPLETE' else 'a subset of'} "
                      f"28163-28172")
    for k, v in ids.items():
        if v != [f"s{s}" for s in ts]:
            raise Refused(f"report per-trial ids of section {k} {v} are not the tours' seeds")
    holds = sorted({str(h) for h in (r["pilot"].get("holds") or [])} | {str(t.get("hold")) for t in tours})
    if holds != ["c1"]:
        raise Refused(f"report holds {holds}: PR3 is c1 only (P-211 (a))")
    smoke = need(r, "a_verdict_criteria", "verdict", "status")
    d8 = need(r, "a_verdict_criteria", "d8_judged_summary", "gate")
    if st == "COMPLETE":
        kr = need(r, "h_round2", "kill_resume_check", "overall")
        if (smoke not in SMOKE_STATUSES or d8 not in D8_GATES
                or (kr not in KR_STATES and not v7_pending_with_failing_tour(r))):          # V7: FAIL
            raise Refused(f"smoke verdict {smoke!r}, D8 {d8!r} or kill-and-resume {kr!r} is outside the P-200 (1) "
                          f"rule: the user decides")
    elif smoke in ("INVALID", "RERUN_REQUIRED") or d8 in ("NO_HANDOFF", "NO_RECORDS"):
        raise Refused(f"smoke verdict {smoke!r} or D8 {d8!r} is outside the rule: the user decides")
    return st


def report_missing(r: dict) -> list[str]:
    return sorted(tid(x.get("id")) for x in r["a_verdict_criteria"]["per_trial"]
                  if isinstance(x, dict) and x.get("present") is False)


def check_check_file(chk: dict, outcome: str, own: str, failing: list[str], missing: list[str],
                     ended_row: str | None = None, ended_decl: dict | None = None) -> None:
    mech = chk.get("mechanical_outcome")
    if mech == "UNDECIDABLE" or mech not in PR3_OUTCOMES:
        raise Refused(f"the mechanical PR3 reading is {mech!r} ({chk.get('undecidable_why')}): the user decides "
                      f"outside this tool")
    reg = (chk.get("fields") or {}).get("11_registered_trials") or {}
    if reg.get("n") != 10 or reg.get("labels") != ["PR3"] or reg.get("holds") != ["c1"]:
        raise Refused(f"the check file's registered trials {reg} are not the PR3 list (10, PR3, c1)")
    if outcome != mech:
        raise Refused(f"--outcome {outcome} disagrees with the mechanical reading {mech} (post_pr3.sh refuses this "
                      f"too)")
    if own != mech:
        raise Refused(f"this tool reads the report as {own}, the check file says {mech}: inconsistent inputs")
    if sorted(tid(x) for x in chk.get("failing_trials") or []) != failing:
        raise Refused(f"the check file's failing trials {chk.get('failing_trials')} are not the report's {failing}")
    if sorted(tid(x) for x in chk.get("missing_trials") or []) != missing:
        raise Refused(f"the check file's trials without a record {chk.get('missing_trials')} are not the report's "
                      f"{missing}")
    if chk.get("independent_rejudge") != "AGREE":                                     # ruling V1
        raise Refused(f"the independent re-judge is {chk.get('independent_rejudge')!r}, not AGREE (ruling V1)")
    eb = (chk.get("fields") or {}).get("15_run_ended_by")                            # ruling V5 (second review)
    want = ({"pilot_done_present": True} if ended_row is None else
            {"pilot_done_present": bool((ended_decl or {}).get("pilot_done_present")), "declaration_row": ended_row})
    if not isinstance(eb, dict) or any(eb.get(k) != v for k, v in want.items()):
        raise Refused(f"the check file's run_ended_by {eb} does not match how the run ended ({want}; ruling V5)")


def check_readings(rd: dict, st: str | None = None, missing: list[str] | None = None) -> list[str]:
    """Returns the PR3 trials the readings leave out (an explicit --trials list for an exception record, runbook
    F4; second review, finding 11); the brief names them."""
    if rd.get("checker_sha256") != READINGS_CHECKER_SHA:
        raise Refused(f"readings checker_sha256 {str(rd.get('checker_sha256'))[:16]} is not the pre-stated checker's "
                      f"(b5c5f14, {READINGS_CHECKER_SHA[:16]})")
    tr = rd.get("trials")
    if (not isinstance(tr, list) or not tr or tr != [t for t in PR3_IDS if t in tr] or rd.get("is_pr3_set") is not True
            or rd.get("expect_hold") != "c1"):
        raise Refused("the readings file is not the PR3 set (trials s28163-s28172 or an ordered part of them, "
                      "is_pr3_set, expect_hold c1)")
    omitted = [t for t in PR3_IDS if t not in tr]
    if (rd.get("set_reading") or {}).get("reading") not in SET_READINGS:
        raise Refused("the readings file has no valid set reading")
    if str(rd.get("records_dir")).replace("\\", "/").rstrip("/") not in PR3_RECORDS:       # review finding 12
        raise Refused(f"the readings come from {rd.get('records_dir')!r}, not the PR3 record folder")
    if st is not None:
        rm = sorted(rd["set_reading"].get("missing_records") or [])
        if st == "COMPLETE" and rm:
            raise Refused(f"the readings miss records {rm} but the report is COMPLETE: inconsistent inputs")
        if missing is not None and st != "COMPLETE" and rm != missing:
            raise Refused(f"the readings miss records {rm}, the report {missing}: inconsistent inputs")
    for k in P_KEYS:
        if ((rd.get("population") or {}).get(k) or {}).get("outcome") not in OUTCOMES:
            raise Refused(f"the readings file has no valid outcome for {k}")
    return omitted


def check_rulings(ru: dict, readings: Path, report: Path | None = None, omitted: list[str] = ()) -> None:
    """apply_rulings.py's output: written by the committed apply_rulings.py from exactly this readings file."""
    if ru.get("checker_sha256") != READINGS_CHECKER_SHA:
        raise Refused("the rulings file does not name the pre-stated checker")
    if ru.get("apply_rulings_sha256") != sha256(APPLY_RULINGS):
        raise Refused(f"the rulings file was written by another apply_rulings.py (sha256 "
                      f"{str(ru.get('apply_rulings_sha256'))[:16]}, this one {sha256(APPLY_RULINGS)[:16]})")
    if (ru.get("inputs") or {}).get("readings_sha256") != sha256(readings):
        raise Refused("the rulings file was made from another readings file")
    if report is not None and (ru.get("inputs") or {}).get("report_sha256") != sha256(report):     # finding 10
        raise Refused("the rulings file was made from another D36 report (inputs.report_sha256; second review, "
                      "finding 10)")
    if list(ru.get("omitted_trials") or []) != list(omitted):
        raise Refused(f"the rulings file's omitted trials {ru.get('omitted_trials')} are not the readings' {omitted}")
    if ((ru.get("ruled") or {}).get("set_reading") or {}).get("reading") not in SET_READINGS:
        raise Refused("the rulings file has no valid ruled set reading")
    for k in P_KEYS:
        if ((ru["ruled"].get("population") or {}).get(k) or {}).get("outcome") not in OUTCOMES | {"PROVISIONAL"}:
            raise Refused(f"the rulings file has no valid ruled outcome for {k}")


def run_ended_or_refuse() -> tuple[str, str | None, dict | None]:
    """PILOT_DONE (existence only), or for an interrupted or abandoned run the declaration (review finding 8), checked
    against the main tree's pilot_r3/logs (second review, finding 2). Returns (text, declaration row or None)."""
    sys.path.insert(0, str(HERE))
    import run_ended
    why = None
    if PR3_PILOT_DONE.exists():
        ok, why = run_ended.pilot_ended(PR3_PILOT_DONE.parent, PR3_PROC)      # ruling V8
        if ok:
            return f"`PILOT_DONE` present", None, None
    try:                                     # no PILOT_DONE, or a dead start (V8 review H2): the declaration
        d = run_ended.check(PR3_ENDED, PR3_PILOT_DONE.parent)
    except run_ended.NotDeclared as e:
        raise Refused((f"{PR3_PILOT_DONE} exists but PR3 has not ended (ruling V8; nothing opened): {why}" if why else
                       f"{PR3_PILOT_DONE} does not exist: PR3 has not ended (nothing opened)")
                      + f"; and no valid run-ended declaration: {e}") from None
    if d.get("dead_start") is not None:
        return (f"start {d['dead_start']} died without its exit line (declared under {d['row']}, "
                f"{d.get('declared_utc')}): a second event; V8 does not cover it; ruling V5: a declared run never "
                f"reads PASS", d["row"], d)
    return (f"ended WITHOUT `PILOT_DONE` (interrupted or abandoned), declared under {d['row']} "
            f"({d.get('declared_utc')}); ruling V5: a declared run never reads PASS", d["row"], d)


def own_reading(st: str, P: dict | None, v8: dict | None = None) -> str:
    if st != "COMPLETE":
        return "INCOMPLETE"
    if v8 is not None and v8["decision"] == "WAIVED":
        return "PASS"
    if v8 is not None and v8["decision"] in ("CAUSE_NOT_CONFIRMED", "CAUSE_LATE"):
        return "UNDECIDABLE"
    return P["verdict"]


def v8_assess(r: dict, P: dict | None) -> dict | None:
    """Ruling V8 through tools/v8.py (the implementation post_pr3_lib.reading uses), for a COMPLETE run whose D36
    kill-and-resume check is FAIL; every other P-200 (1) row must hold (W5)."""
    if P is None or P["kr"] != "FAIL":
        return None
    sys.path.insert(0, str(HERE))
    import v8
    return v8.assess(r, PR3_V8_CAUSE, all(ok for k, ok in P["rows"].items() if k != 5), logs=PR3_PILOT_DONE.parent,
                     git_repo=PR3_GIT_REPO)


def check_v8(chk: dict, v8d: dict | None) -> None:
    """The check file's V8 decision must be this tool's (same report, same cause file)."""
    c = chk.get("v8")
    mine = None if v8d is None else v8d["decision"]
    theirs = None if not isinstance(c, dict) else c.get("decision")
    if mine != theirs:
        raise Refused(f"the check file's V8 decision {theirs!r} is not this tool's {mine!r} (ruling V8; same report "
                      f"and cause file {PR3_V8_CAUSE} expected)")
    sha = v8d["cause_sha256"] if v8d is not None else None
    if v8d is not None and (c.get("cause_sha256") != sha or chk.get("v8_cause_sha256") != sha):     # V8 review H1
        raise Refused(f"the check file was made with another V8 cause file (sha256 {str(c.get('cause_sha256'))[:16]}, "
                      f"now {str(sha)[:16]}): re-read under a new --name")


def triggers_table(outcome: str) -> list[str]:
    rows = [
        ("PASS", "Only scoring, report and documentation changes may follow without a new pilot; any change under the "
                 "41 frozen controller paths voids PR3 as the pilot of record (P-210 (2)). Order P-212 (6) (P-201 (3) "
                 "with PR2 read as PR3): merge 2 with the variant-B freeze tooling; the D-3 fault smoke tours, all c1, "
                 "on the code to be frozen, before D45 stage 0 (P-210 (3); P-188 D-3 a); D45 stage 0; the 30 scored "
                 "plans and list (20 clean + 10 fault tours, all c1, P-211 (a)); the Revision-3 c1 rewrite and reviews "
                 "(P-211 (e)); the freeze with E4A and E7A (P-212 (6)); the scored run, re-runs and verdict. "
                 "`min_free_mem_gb` from max(PR2, PR3) peak RSS, selfcheck key `PR3/s<N>`, zero-diff base = the PR3 "
                 "launch commit (P-212 (5)). Every G4 pass statement carries \"(c1 one-layer receives only, narrowed "
                 "after PR2)\" (P-211 (b)).",
         "§2, P1-P16; about 80-114 h machine time to the scored verdict (§6)"),
        ("FAIL", "No fourth round (P-209; P-210 (2)). PR3 is kept as a negative result with PR2 (P-207) and D10 "
                 "(P-193 (a)). A root-cause analysis from the records follows: no re-judging to another outcome and no "
                 "re-reading of a subset by hold, edge, turn type or offset (P-211 (d)). The next step returns to the "
                 "user as a scope decision (P-210 (2)).",
         "§3, F1-F9; the options in §3.3 (and below)"),
        ("INCOMPLETE", "The user chooses a manual resume or abandonment (P-188 O-2; P-210 (2)). A resume restarts the "
                       "walk under a new report name; abandonment takes the FAIL path (P-210 (2): \"if PR3 fails or "
                       "ends INCOMPLETE\"), recorded in a decision-log row. " + V2_TEXT,
         "§3.0"),
    ]
    L = ["| Outcome | What it triggers (decision-log rows) | Runbook (`docs/G4_AFTER_PR3_RUNBOOK.md`) |",
         "|---|---|---|"]
    for o, what, where in rows:
        mark = f"**{o} (this outcome)**" if o == outcome else o
        L.append(f"| {mark} | {what} | {where} |")
    return L


OPTIONS_AFTER_FAIL = [  # runbook §3.3 (read against docs/G4_SCOPE_DECISION_BRIEF_FILLED.md §3)
    ("D: stop G4, negative result", "available; G4 unsigned; D10, PR2 and PR3 reported"),
    ("C: statistical bar fixed in advance", "available; must be fixed before any new data, disclosing that PR2's "
                                            "interim and PR3's records were seen"),
    ("E: a revised check in a new pre-registration", "available; only with a reason that does not depend on PR2 or "
                                                     "PR3"),
    ("A: fix, then another pilot", "**needs a new amendment** (P-209: round 3 is the last); option-A evidence (F8) "
                                   "would inform it"),
    ("B: narrow to c1", "**used** (P-211); a further narrowing \"requires a new round, which P-209 forbids\" "
                        "(P-211 (d))"),
]


def p_text(k: str, v: dict) -> str:
    keys = ("n", "observed_max_mm", "n_A2I1_stops", "diff_deg", "slope", "sd_ratio", "corr_core_abs_y0",
            "intercept_deg", "n_y_half", "n_quarter", "n_plus_x_prime", "n_plus_x_half")
    nums = ", ".join(f"{x} {f3(v[x]) if isinstance(v[x], float) else v[x]}" for x in keys if x in v)
    extra = ""
    if k == "P2_no_A2I1_safe_stop" and v.get("readings"):
        extra = f"; F4 readings {', '.join(v['readings'])}"
    if k == "P3_T4_failures_have_offset" and v.get("failures"):
        extra = "; " + ", ".join(f"{f['trial']} {f['turn']} {f['kind']} a_par {f3(f.get('a_par_deg'))}°"
                                 for f in v["failures"][:8])
    why = f" ({v['why']})" if v.get("why") else ""
    return f"**{v['outcome']}**" + (f": {nums}" if nums else "") + extra + why


def block_rulings(ru: dict) -> list[str]:
    rs = ru["ruled"]["set_reading"]
    L = ["", "#### Checker reading and ruled reading side by side (rulings R1-R7)", "",
         "`PR3_RULINGS_BEFORE_READING.md` (`f526cb5`) was written after PR3 launched and before any PR3 record was "
         "read; each ruling takes the stricter or less conclusive option. `experiments/D58_pr3_rca/apply_rulings.py` "
         f"(sha256 `{ru['apply_rulings_sha256'][:16]}`) applied them to the checker's unchanged output. Both are "
         "quoted; neither replaces the other.", "",
         f"- Ruled set reading (F6): **{rs['reading']}**; events {rs['n_events']} (explained {rs['n_explained']}, "
         f"not explained {rs['n_unexplained']}, not decidable {rs['n_not_decidable']}); failing tours without an "
         f"event: {', '.join(rs['failing_tours_without_event']) or 'none'}"
         + (f"; rulings {', '.join(rs['rulings'])}" if rs["rulings"] else "") + ".",
         f"- Flag mismatches for a hand check (R2): {len(ru['ruled']['hand_check'])}.", "",
         "| Item | Checker | Ruled | Ruling(s) |", "|---|---|---|---|"]
    for x in ru["side_by_side"]:
        mark = " (differs)" if x["differs"] else ""
        L.append(f"| {esc(str(x['item']))}{mark} | {esc(str(x['checker']))} | {esc(str(x['ruled']))} | "
                 f"{', '.join(x['rulings']) or '-'} |")
    for e in ru["ruled"]["events"]:                                                 # ruling A1
        if e.get("attempts"):
            L.append("")
            L.append(f"A2 attempts of {e.get('trial')} op {e.get('op')} (ruling A1; the deciding one first failing): "
                     + "; ".join(f"{x['phase']}{' (deciding)' if x.get('deciding') else ''} aperture "
                                 f"{f3(x.get('aperture_mm'))} mm, band {x.get('band')}, ok {x.get('ok')}, misB_z "
                                 f"{f3(x.get('misB_z_own_deg'))}° ({x.get('own_pose')})" for x in e["attempts"]) + ".")
    L += ["", f"Differences: {ru['n_differences']}" + (" (" + "; ".join(f"{d['item']}: {d['checker']} -> {d['ruled']}"
                                                                       for d in ru["differences"]) + ")"
                                                         if ru["differences"] else "") + "."]
    return L


def block_readings(rd: dict, ru: dict | None = None, failing: list[str] | None = None) -> list[str]:
    sr = rd["set_reading"]
    ev_trials = {e.get("trial") for e in rd.get("events") or [] if e.get("kind") != "FLAG_MISMATCH"}
    without = [t for t in (failing or []) if t not in ev_trials]
    L = ["### 1.3 Pre-stated readings (D58, `b5c5f14`, committed before any PR3 record existed)", "",
         f"Scored by `experiments/D58_pr3_rca/check_pr3_readings.py` (checker sha256 `{rd['checker_sha256'][:16]}`, "
         f"the value recorded in `PR3_PRESTATED_READINGS.md`). The readings are copied as the checker gives them; "
         f"any later reading that departs from them is labelled post hoc (`PR3_PRESTATED_READINGS.md` §6).", "",
         f"- Set reading (F6): **{sr['reading']}**; events {sr.get('n_events')}, not explained by a PR2 mechanism "
         f"{sr.get('n_unexplained')}, flag mismatches {sr.get('flag_mismatches')}"
         + (f"; missing records {sr['missing_records']}" if sr.get("missing_records") else "")
         + (f"; issues {'; '.join(sr['hold_issues'])}" if sr.get("hold_issues") else "") + "."
         + f" Failing tours without a failure event (review finding 10; ruling R5): {', '.join(without) or 'none'}."]
    omitted = [t for t in PR3_IDS if t not in (rd.get("trials") or [])]
    if omitted:
        L += ["", f"**Tours left out of the readings: {', '.join(omitted)}** (an explicit trial list, runbook F4: a "
                  "record the checker could not read). The readings cover the other tours only; the ruled set reading "
                  "treats the left-out tours as missing records."]
    ev = rd.get("events") or []
    if ev:
        L += ["", "| Tour | Op | Event | Reading | What the reading means (`INFERENCE`, stated before PR3) |",
              "|---|---|---|---|---|"]
        for e in ev:
            what = e.get("kind", "")
            if e.get("turn"):
                what += f" {e['turn']} ({e.get('face')}, {e.get('side')}; core {f3(e.get('core_rot_deg'))}°, drift " \
                        f"{f3(e.get('drift_deg'))}°)"
            L.append(f"| {e.get('trial')} | {e.get('op')} | {esc(what)} | {e.get('reading')} | "
                     f"{esc(READING_MEANING.get(e.get('reading'), NO_MEANING))} |")
    L += ["", "| # | Prediction | Outcome | If FALSIFIED (`INFERENCE`, stated before PR3) |", "|---|---|---|---|"]
    for i, k in enumerate(P_KEYS, 1):
        pred, falsified = P_TEXT[k]
        L.append(f"| P{i} | {esc(pred)} | {esc(p_text(k, rd['population'][k]))} | {esc(falsified)} |")
    L += ["", "T1 and T2 (straddle closures) have no PR3 counterpart: PR3 has no straddle tour. T4, T5a, T5b and T6 "
              "are P3, P4, P6 and P5 with the same thresholds. T3, T5c and T7 were not restated for PR3 (T7's "
              "perpendicular line enters F2 as the C5 signature); they are not scored on PR3 (runbook gap G-8 row)."]
    if ru is not None:
        L += block_rulings(ru)
    return L


def render_pr3(r, rows, C, P, st, outcome, chk, rd, prov, ru=None) -> str:
    T = C["tot"]
    n_reg = len(PR3_SEEDS)
    cnt = r["h_round2"]["counting"]["all"]
    done = ((r.get("b_kill_resume") or {}).get("logs") or {}).get("pilot_done_mtime_utc")
    kr = ((r["h_round2"].get("kill_resume_check") or {}).get("overall"))
    smoke = r["a_verdict_criteria"]["verdict"]["status"]
    d8 = r["a_verdict_criteria"]["d8_judged_summary"]["gate"]
    n_rca = (((r.get("e_carry_slip") or {}).get("summary") or {}).get("n_rca_required"))
    failing = [x["id"] for x in rows if x["pass"] is not True]
    pt_lo, pt_hi = clopper_pearson(T["n_pass"], T["n_pass"] + T["n_fail"])
    n_no_t0 = T["n"] - T["n_tours"]
    L = [f"# G4 after the round-3 pilot (PR3): scope brief for the user ({outcome})", "",
         f"> **Generated {prov['filled_utc']} by `experiments/D58_pr3_rca/tools/fill_brief.py --pilot PR3`** from "
         f"the D36 report `{prov['report']}` (sha256 `{prov['report_sha'][:16]}`), the mechanical PR3 reading "
         f"`{prov['check']}` (sha256 `{prov['check_sha'][:16]}`)"
         + (f", the D58 readings `{prov['readings']}` (sha256 `{prov['readings_sha'][:16]}`) and their ruled "
            f"version `{prov['rulings']}` (sha256 `{prov['rulings_sha'][:16]}`)" if rd else
            "; the D58 readings were not given") + f". PR3 {prov['ended']}" +
         ". Records only through those files; no simulation; nothing under `pilot_r2/` or `pilot_r3/` was read by "
         "this tool. The generator was written after PR3 launched (2026-12-22T17:16:02Z) and before any PR3 record "
         "was read; its text does not depend on PR3's results.", "",
         "**Status: not a decision.** The outcome is the mechanical reading of `tools/post_pr3.sh` as accepted by the "
         "user (`--outcome`, P-212 (5)). No recommendation is made here; one is written afterwards, labelled "
         "`PROPOSAL`. Labels: `FACT` (from the report or a decision row), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.", "",
         "## Page 1, in plain words", "",
         f"**What PR3 was.** The third and last practice run before the G4 freeze (P-209): {n_reg} six-move tours, seeds "
         f"28163-28172, every receive with the one-layer (c1) grip (P-211 (a); P-212 (1), (2)). It passes only if "
         f"every tour passes, the run is COMPLETE, the kill-and-resume check passes and D8 passes (P-200 (1) as "
         f"carried by P-212 (2)).", "",
         f"**What happened.** {T['n_pass']} of {n_reg} tours passed ({T['n_fail']} failed, "
         f"{T['n_tours'] - T['n_pass'] - T['n_fail']} not evaluated, {n_reg - T['n_tours']} without a record); run "
         f"state {st}; kill-and-resume {kr} in the D36 report"
         + (f" (ruling V8: {prov['v8']['decision']})" if prov.get("v8") else "") + f"; D8 {d8}. Mechanical reading **{chk['mechanical_outcome']}**, accepted as "
         f"**{outcome}**" + (f"; failing tours {', '.join(failing)}" if failing else "")
         + (f"; registered tours without a record {', '.join(prov['missing'])}" if prov.get("missing") else "")
         + ".", "",
         "**What it triggers.** " + {
             "PASS": "The freeze path: merges, D-3 fault smoke tours, D45 stage 0, the freeze and the 30-tour scored "
                     "run, all c1; only scoring, report and documentation changes may follow without a new pilot. "
                     "Any G4 pass is stated \"(c1 one-layer receives only, narrowed after PR2)\".",
             "FAIL": "No fourth round. PR3 is kept as a negative result, a root-cause analysis follows from the "
                     "records, and the next step is your scope decision (options in §3).",
             "INCOMPLETE": "Your choice between a manual resume and abandonment; abandonment takes the FAIL path. "
                           + V2_TEXT}[outcome] + " The table in §2 lists all three outcomes.", "",
         "## 1. Result (`FACT`, D36 report; rates `INFERENCE`)", "",
         "### 1.1 Per tour (all c1)", "", "| Tour | Hold | Result | First cause | Detail |", "|---|---|---|---|---|"]
    for x in rows:
        L.append(f"| {x['id']} | {x['hold']} | {x['result']} | {esc(x['first'])} | {esc(x['detail'])} |")
    L += ["", "### 1.2 Counts", "",
          f"- Tours: **{T['n_pass']} of {T['n_tours']} with a record passed**; tour pass rate 95 % CI "
          f"{ci(pt_lo, pt_hi, 1)} (exact two-sided Clopper-Pearson).",
          f"- Exposure (P-212 (7)): executed operations plus one t0 per tour, n = {T['n']}; without the t0 operations "
          f"(D36's count) n = {n_no_t0}. Per operation, any failure {kn(T['k_any'], T['n'])} = {pct(T['p_any'], 2)} "
          f"{ci(*T['cp_any'])}{' (LOWER BOUND, see below)' if T['lower_bound'] else ''}; tour-ending "
          f"{kn(T['k_end'], T['n'])} = {pct(T['p_end'], 2)} {ci(*T['cp_end'])}, or {kn(T['k_end'], n_no_t0)} without "
          f"t0. Of the {T['k_any']}: {T['k_end']} tour-ending, {T['k_turn_limit']} §5.2 limit excesses on completed "
          f"turns, {T['k_retry']} handoff retries.",
          "- Per kind (k any / n; tour-ending in brackets): " + "; ".join(
              f"{KIND_NAME[k]} {kn(v['k_any'], v['n'])} ({v['k_end']}) {ci(*v['cp_any'], 1)}"
              for k, v in C["kinds"].items()) + ".",
          f"- P-200 (1) rows: 1 run state {st}; 2 smoke verdict {smoke}; 3 every per-trial pass: "
          f"{P['rows'][3] if P else 'not read (INCOMPLETE)'}; 4 counting all {cnt.get('n_pass')} pass "
          f"/ {cnt.get('n_fail')} fail / {cnt.get('n_not_evaluated', 0)} not evaluated of {cnt.get('n_tours')}; "
          f"5 kill-and-resume {kr} (D36 report, unchanged)"
          + (f", after ruling V8 {prov['v8']['decision']}" + (f" (waived: {'; '.join(prov['v8']['waived'])})"
             if prov["v8"]["waived"] else "") if prov.get("v8") else "")
          + f"; 6 D8 {d8}; 7 n_rca_required {n_rca} (a finding, not a pass condition). "
          f"`PILOT_DONE` written {done} (report). Independent re-judge: {chk.get('independent_rejudge')}."
          + (f" Kill-and-resume checks not decided (ruling V7: a failing tour makes PR3 FAIL whatever they read): "
             f"{'; '.join(map(str, chk['kill_resume_pending']))}." if chk.get("kill_resume_pending") else "")]
    if T["other"]:
        L.append(f"- **{len(T['other'])} criteria failure id(s) not attributed to an operation** (so *any* is a lower "
                 f"bound): " + "; ".join(esc(o[:120]) for o in T["other"][:8]))
    L.append("")
    if rd:
        L += block_readings(rd, ru, sorted(failing)) + [""]
    L += ["## 2. What each outcome triggers (P-209..P-212; runbook)", ""] + triggers_table(outcome) + [""]
    if outcome != "PASS":
        L += ["## 3. The decision you would face (runbook §3.3, F9)", "",
              "| Option | Status after a PR3 fail |", "|---|---|"]
        L += [f"| {o} | {s} |" for o, s in OPTIONS_AFTER_FAIL]
        L += ["", "The replays (F6) and option-A development (F8) inform C, E and A; P-210 (2) does not require "
                  "waiting for them (gap G-12)." + (" For INCOMPLETE, this applies only after abandonment."
                                                    if outcome == "INCOMPLETE" else ""), ""]
    L += ["## 4. Disclosures (every PR3 report states them)", "",
          "- " + V8_DISCLOSURE + (f" V8 in this brief: {prov['v8']['text']}" if prov.get("v8") else
                                   " V8 was not needed in this reading (the D36 kill-and-resume check is not FAIL "
                                   "or the run is not COMPLETE)."),
          "- The c1 restriction was chosen after all 10 PR2 records, the D51 root-cause analysis and the interim view "
          "at 6 of 10 (P-203) had been read (P-210; P-211 (d)). PR2's c1 tours are not pooled with PR3.",
          "- No PR3 tour is excluded, re-classified or re-judged by turn type, edge, hold, offset or any other subset "
          "after its record exists (P-211 (d)).",
          f"- Exposure named: per-operation counts above include one t0 per tour (n = {T['n']}); D36's count without "
          f"t0 is n = {n_no_t0} (P-212 (7)).",
          "- Until the freeze commit rewrites it, the pre-registration's hold text (both holds) contradicts "
          "`scored_list.py` (c1 only) (P-211 (e)).",
          "- Context only, stated before PR3 (P-211 (c), `INFERENCE`): P(PR3 10/10) ≈ 0.33-0.38.", ""]
    return "\n".join(L)


def main_pr3(a) -> int:
    try:
        ended, ended_row, ended_decl = run_ended_or_refuse()   # guard first: before any input is opened
        if a.check is None or a.outcome is None:
            raise Refused("--pilot PR3 needs --check and --outcome")
        if a.outcome not in PR3_OUTCOMES:
            raise Refused(f"--outcome must be one of {PR3_OUTCOMES} (UNDECIDABLE goes to the user)")
        if a.outcome == "FAIL" and a.readings is None:
            raise Refused("outcome FAIL needs --readings (check_pr3_readings.py output, runbook F4)")
        if (a.readings is None) != (a.rulings is None):
            raise Refused("--readings and --rulings go together (apply_rulings.py output; both readings are quoted)")
        out = a.out or PR3_OUT
        for p in [out, a.report, a.check] + ([a.readings, a.rulings] if a.readings else []):
            if under_pilot(p):
                raise Refused(f"{p} lies under pilot_r2/ or pilot_r3/")
        if out.exists():
            raise Refused(f"{out} exists (never overwritten; move it away or give --out)")
        r = load_json(a.report, "report")
        st = check_report_pr3(r)
        rows = tour_rows(r)
        C = compute(r, rows)
        P = p200(r, pr3_v7=True) if st == "COMPLETE" else None
        failing = sorted(x["id"] for x in rows if x["pass"] is not True)
        missing = report_missing(r)
        chk = load_json(a.check, "PR3 check")
        v8d = v8_assess(r, P)                                                         # ruling V8
        check_check_file(chk, a.outcome, own_reading(st, P, v8d), failing, missing, ended_row, ended_decl)
        check_v8(chk, v8d)
        rd = ru = None
        omitted = []
        if a.readings is not None:
            rd = load_json(a.readings, "PR3 readings")
            omitted = check_readings(rd, st, missing)
            ru = load_json(a.rulings, "PR3 ruled readings")
            check_rulings(ru, a.readings, a.report, omitted)
        prov = {"filled_utc": a.now or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "report": str(a.report), "report_sha": sha256(a.report), "check": str(a.check),
                "check_sha": sha256(a.check), "readings": str(a.readings) if rd else None,
                "readings_sha": sha256(a.readings) if rd else None, "rulings": str(a.rulings) if rd else None,
                "rulings_sha": sha256(a.rulings) if rd else None, "ended": ended, "missing": missing, "v8": v8d}
        text = render_pr3(r, rows, C, P, st, a.outcome, chk, rd, prov, ru)
    except Refused as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "x", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(f"written {out} (PR3 scope brief, outcome {a.outcome}; {text.count(chr(10))} lines)")
    return 0


PR2_ONLY_OPTS = ("predictions", "predictions_t5t7", "tables_dir", "replay_dir", "draft")
PR3_ONLY_OPTS = ("check", "outcome", "readings", "rulings")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("report", type=Path)
    ap.add_argument("--pilot", choices=("PR2", "PR3"), default="PR2",
                    help="PR2 (default): D51's filler, output byte-identical; PR3: the PR3 scope brief")
    ap.add_argument("--predictions", type=Path, default=None, help="PR2: required")
    ap.add_argument("--predictions-t5t7", type=Path, default=None, help="PR2: required")
    ap.add_argument("--tables-dir", type=Path, default=None)
    ap.add_argument("--replay-dir", type=Path, default=None)
    ap.add_argument("--draft", type=Path, default=None, help=f"PR2 only (default {DRAFT})")
    ap.add_argument("--check", type=Path, default=None, help="PR3: post_pr3.sh's <name>_pr3_check.json (required)")
    ap.add_argument("--outcome", default=None, help="PR3: the user's accepted reading PASS|FAIL|INCOMPLETE (required)")
    ap.add_argument("--readings", type=Path, default=None, help="PR3: check_pr3_readings.py output (FAIL: required)")
    ap.add_argument("--rulings", type=Path, default=None, help="PR3: apply_rulings.py output (with --readings)")
    ap.add_argument("--out", type=Path, default=None, help=f"default PR2 {OUT}, PR3 {PR3_OUT}")
    ap.add_argument("--now", default=None, help=argparse.SUPPRESS)       # tests: a fixed fill time
    a = ap.parse_args(argv)
    paths = [p for p in (a.report, a.predictions, a.predictions_t5t7, a.tables_dir, a.replay_dir, a.draft, a.check,
                         a.readings, a.rulings, a.out) if p is not None]
    if any(under_pilot_r3(p) for p in paths):                             # D58: nothing under pilot_r3/ (either mode)
        print("REFUSED: an input or output path lies under pilot_r3/ (never read or written here)", file=sys.stderr)
        return 2
    if a.pilot == "PR3":
        given = [o for o in PR2_ONLY_OPTS if getattr(a, o) is not None]
        if given:
            print(f"REFUSED: PR2-mode option(s) {given} given with --pilot PR3", file=sys.stderr)
            return 2
        return main_pr3(a)
    given = [o for o in PR3_ONLY_OPTS if getattr(a, o) is not None]
    if given:
        print(f"REFUSED: PR3-mode option(s) {given} given in PR2 mode (add --pilot PR3)", file=sys.stderr)
        return 2
    missing = [f"--{o.replace('_', '-')}" for o in ("predictions", "predictions_t5t7") if getattr(a, o) is None]
    if missing:
        ap.error(f"the following arguments are required: {', '.join(missing)}")   # exit 2, as D51's argparse
    if a.draft is None:
        a.draft = DRAFT
    if a.out is None:
        a.out = OUT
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
