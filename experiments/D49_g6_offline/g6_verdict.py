"""D49 C5: offline G6 per-solve criteria and solve-level verdict (UNSCORED; DRAFT PROPOSAL; not in force).

A G6 record is ASSUMED (no G6 record exists yet) to be a seq_tour/G4 record of the executed solution plus a ``g6``
block (scramble in both models, its draw rule, the solution, the recolouring). With recolouring (D48 D-3 a) the
cube is physically home at t0, so every G4 criterion that judges the PHYSICAL cube applies unchanged; only the
tour-level sequence and final-state checks (G4: six moves from ``random_scramble(6, draw)``) are replaced by G6
versions. G4 criteria are reused READ-ONLY by import (``d49_readonly.criteria()``; criteria.py is G4-frozen):

  per solve:  5.1 integrity (criteria.integrity), 8 thresholds (criteria.thresholds_in_force),
              5.2 every turn incl. the per-turn physical state chain (criteria.all_turns, clean rules),
              5.3 every handoff / carry phase (criteria.handoff_criteria, clean rules),
              5.4 (G6 versions, this module): ops-completed, safe-stop, missed-detections, scramble (recomputed from
                  the draw rule, both models), sequence (record moves == solution == plan turn ops; scramble o
                  solution = identity in both models), final-state (observed moves and final_observed_state equal
                  the physical expectation inverse(X); colour-solved by the cubie check AND the geometric sticker
                  check), residual-end;
              5.1 hidden-reset (this module): one t0, monotonic stage / phase / A7d times, magnet step counters.
  PASS = no failure, including recolouring status COLOUR_SOLVED (cubie, facelet and geometric paths agree it is
  colour-solved; review R6). PATHS_DISAGREE (cubie / facelet paths disagree) fails the solve and voids the run (G-26);
  STATE_DISCONTINUITY fails the solve only, the run is flagged (G-28 (c), P-202). Every started solve counts (G4 P-183
  D5 (a); a begun trial without a record, decision G-27: aggregate).

Per-op exposure and failure attribution (D48 §3): each executed op (t0, A->B = b_receive, B->A = a_receive, carry,
turn) is attributed the failures of its own phases, turn checks, retries, A7d decisions, handoff pose (D8) and the
SAFE_STOP that ends at it. Reasons use criteria.FAILURE_REASON_TABLE (G4, P-187 #8 a) with one G6 row prepended.

Solve level (D48 D-2 a): k/N with a two-sided exact Clopper-Pearson interval and the one-sided lower bound.
FINDING (INFERENCE, D10 records): under the G4 table every online SAFE_STOP in a clean tour gets reason OTHER,
because its first failing criterion is '5.1 ops-recorded'; the per-op reason (e.g. HANDOFF_FAILURE) is reported
beside it here so the G6 taxonomy keeps the information (decision for the user, README Q).
"""
from __future__ import annotations

import copy
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import d49_readonly as RO  # noqa: E402
import g6_pipeline as PIPE  # noqa: E402

from rubiknetic.cube_logic import SOLVED, geometric_to_cubie, parse, to_string  # noqa: E402
from rubiknetic.g6 import recolour as RCL  # noqa: E402
from rubiknetic.g6 import record_order as RORD  # noqa: E402
from rubiknetic.g6 import stats  # noqa: E402
from rubiknetic.g6.cube import Recolouring, cubie_from_record, geometric_from_record  # noqa: E402

C = RO.criteria()
G6_FAILURE_REASON_TABLE = [[r"5\.4 scramble", "OTHER"]] + [list(r) for r in C.FAILURE_REASON_TABLE]
OP_KIND = {"b_receive": "a_to_b", "a_receive": "b_to_a", "carry": "carry", "turn": "turn"}
KINDS = ("t0", "a_to_b", "b_to_a", "carry", "turn")
T0 = -1


def _f(cid, msg):
    return f"[{cid}] {msg}"


def _ordered(rec):
    """The record with phases / phase_end_core_pose / turn_logs / handoff_logs in g6.execution_order (review IR-11);
    unchanged when the order block is unusable (evaluate_solve and g6_integrity reject such a record first)."""
    return RORD.ordered_view(rec)[0] if isinstance(rec, dict) else rec


# -------------------------------------------------------------------------------------------- phase -> op attribution
_TURN_RE = re.compile(r"^[A-Za-z0-9]+_(t\d+)(#\d+)?$")
_HANDOFF_RE = re.compile(r"^[A-Za-z0-9]+_(\d+)(#\d+)?$")
_C1_RE = re.compile(r"^C1_park(#(\d+))?$")
_CX_RE = re.compile(r"^C[23]_[A-Za-z]+(#\d+)?$")


def phase_ops(rec: dict) -> tuple[dict, list[str]]:
    """{phase name: op index (T0 = -1 for the start) or None (tour end)} and the names that could not be attributed.
    seq_tour phase names (FACT, D10 records): H0 start; <X>_<k>(#n) handoff k; <X>_t<j>(#n) turn log t<j>;
    C1_park(#n) opens carry n, C2_carry / C3_unpark belong to the current carry; SAFE_STOP / HOLD_end end the tour.
    Phase order = g6.execution_order.phases (review IR-11), never the JSON key order."""
    rec = _ordered(rec)
    kinds = C.op_kinds(rec)
    hk = {k: i for i, k in C.handoff_numbers(rec).items()}
    tt = {tag: i for i, _, tag, _ in C.turn_entries(rec)}
    carries = [i for i, k in enumerate(kinds) if k == "carry"]
    ss = rec.get("safe_stop") if isinstance(rec.get("safe_stop"), dict) else None
    out, bad, cur = {}, [], None
    for name in (rec.get("phases") or {}):
        n = str(name)
        if n == "H0":
            out[n] = T0
        elif (m := _TURN_RE.match(n)) and m.group(1) in tt:
            out[n] = tt[m.group(1)]
        elif (m := _HANDOFF_RE.match(n)) and int(m.group(1)) in hk:
            out[n] = hk[int(m.group(1))]
        elif m := _C1_RE.match(n):
            j = int(m.group(2) or 1)
            cur = carries[j - 1] if j <= len(carries) else None
            out[n] = cur
            if cur is None:
                bad.append(n)
        elif _CX_RE.match(n) and cur is not None:
            out[n] = cur
        elif n == "SAFE_STOP":
            sop = ss.get("op") if ss else None
            out[n] = sop if isinstance(sop, int) else None
        elif n == "HOLD_end":
            out[n] = None
        else:
            out[n] = None
            bad.append(n)
    return out, bad


def executed_ops(rec: dict) -> list[int]:
    """Op indices exposed in the tour: the completed ops plus the op a SAFE_STOP ended at."""
    oc = rec.get("ops_completed")
    n = len(rec.get("ops") or [])
    ex = list(range(min(oc, n))) if isinstance(oc, int) else []
    ss = rec.get("safe_stop") if isinstance(rec.get("safe_stop"), dict) else None
    sop = ss.get("op") if ss else None
    if isinstance(sop, int) and 0 <= sop < n and sop not in ex:
        ex.append(sop)
    return ex


def op_failures(rec: dict) -> dict:
    """Per-op attribution: {"ops": [{index, op, kind, failures, reason}], "unattributed_phases": [...]}; t0 first."""
    rec = _ordered(rec)
    kinds = C.op_kinds(rec)
    ops = rec.get("ops") or []
    fails: dict[int, list[str]] = {T0: list(C._pre_t0(rec))}
    for i in executed_ops(rec):
        fails[i] = []
    pmap, bad = phase_ops(rec)
    P = rec.get("phases") or {}
    for name, i in pmap.items():
        if i is None or i not in fails:
            continue
        fails[i] += C._phase_failures(P, [name])
    for i, _mv, _tag, _tl in C.turn_entries(rec):
        if i in fails:
            fails[i] += C.all_turns(rec, clean=True, after_op=i - 1, before_op=i + 1)
    hk = {k: i for i, k in C.handoff_numbers(rec).items()}
    for k, v in C.retry_counts(rec).items():
        i = hk.get(k)
        if i not in fails:
            continue
        r = v["from_phases"]
        if r > C.RETRY_MAX_HANDOFF:
            fails[i].append(_f("5.3 retries", f"handoff {k}: {r} retries > {C.RETRY_MAX_HANDOFF}"))
        if r and v["last_attempt_ok"] is not True:
            fails[i].append(_f("5.3 retries", f"handoff {k}: retry not followed by a passing attempt"))
    for a in C._a7d_entries(rec):
        if a.get("result") == "drop":
            i = hk.get(int(a["k"])) if str(a.get("k", "")).isdigit() else None
            if i in fails:
                fails[i].append(_f("5.3 A7d-drop", f"handoff {a.get('k')}: A7d drop decision"))
    if C.JUDGE_HANDOFF_POSE:
        for h in C.handoff_pose_changes(rec)["handoffs"]:
            i = hk.get(h.get("k"))
            if i in fails and h.get("status") != "PASS":
                fails[i].append(_f("5.3 handoff-pose", f"handoff {h.get('k')}: {h.get('status')}"))
    ss = rec.get("safe_stop") if isinstance(rec.get("safe_stop"), dict) else None
    if ss and isinstance(ss.get("op"), int) and ss["op"] in fails:
        fails[ss["op"]].append(_f("5.4 safe-stop", f"op {ss['op']}: {ss.get('reason')} (state {ss.get('state')})"))
    out = []
    for i in sorted(fails):
        kind = "t0" if i == T0 else OP_KIND.get(kinds[i], kinds[i])
        fl = list(dict.fromkeys(fails[i]))          # de-duplicate, keep order
        out.append({"index": i, "op": "t0" if i == T0 else ops[i], "kind": kind, "failures": fl,
                    "reason": C.failure_reason(fl, G6_FAILURE_REASON_TABLE) if fl else None})
    return {"ops": out, "unattributed_phases": bad}


def exposure_counts(per_op: list[dict]) -> dict:
    exp, fail = Counter(), Counter()
    for o in per_op:
        exp[o["kind"]] += 1
        fail[o["kind"]] += bool(o["failures"])
    return {k: {"exposed": exp[k], "failed": fail[k]} for k in KINDS}


# -------------------------------------------------------------------------------------------------- G6 tour criteria
def hidden_reset(rec: dict) -> list[str]:
    """What a record can show about a hidden mid-episode reset or state edit (beyond criteria.integrity's
    audit_violations / model_audit / magnets / t0 checks): exactly one start phase H0, first; recorded times never go
    backwards (stages, phase_end_core_pose, A7d decisions); magnets.sim_steps == magnets.steps. Not checkable from a
    record: a reset that rewinds and replays bit-identically (README limits). Orders from g6.execution_order (IR-11)."""
    rec = _ordered(rec)
    cid = "5.1 hidden-reset"
    out = []
    names = [str(n) for n in (rec.get("phases") or {})]
    starts = [n for n in names if n == "H0" or n.startswith("H0#")]
    if not names:
        out.append(_f(cid, "NOT_CHECKABLE: phases not recorded"))
    elif starts != ["H0"] or names[0] != "H0":
        out.append(_f(cid, f"start phases {starts} (first phase {names[0]!r}): expected exactly one H0, first"))

    def mono(seq, what):
        prev = None
        for j, t in enumerate(seq):
            if not C._num(t):
                return [_f(cid, f"NOT_CHECKABLE: {what}[{j}] time {t!r}")]
            if prev is not None and t < prev - C.TIME_EPS_S:
                return [_f(cid, f"{what}: time goes back at entry {j} ({prev} -> {t})")]
            prev = t
        return []

    st = rec.get("stages")
    if not isinstance(st, list):
        out.append(_f(cid, "NOT_CHECKABLE: stages not recorded"))
    else:
        out += mono([s.get("t") if isinstance(s, dict) else None for s in st], "stages")
    pe = rec.get("phase_end_core_pose")
    if not isinstance(pe, dict):
        out.append(_f(cid, "NOT_CHECKABLE: phase_end_core_pose not recorded"))
    else:
        out += mono([v.get("t") if isinstance(v, dict) else None for v in pe.values()], "phase_end_core_pose")
    out += mono([a.get("t_sep") for a in C._a7d_entries(rec) if "t_sep" in a], "A7d t_sep")
    mg = rec.get("magnets")
    if isinstance(mg, dict) and "sim_steps" in mg and mg.get("sim_steps") != mg.get("steps"):
        out.append(_f(cid, f"magnets.sim_steps {mg.get('sim_steps')} != magnets.steps {mg.get('steps')}"))
    return out


def g6_tour(rec: dict, trial: dict | None = None) -> list[str]:
    rec = _ordered(rec)
    out = []
    ops = rec.get("ops") or []
    kinds = C.op_kinds(rec)
    if rec.get("ops_completed") != len(ops) or not ops:
        out.append(_f("5.4 ops-completed", f"{rec.get('ops_completed')} of {len(ops)} planned operations"))
    if rec.get("handoffs_completed") != C.n_handoffs_in(kinds):
        out.append(_f("5.4 ops-completed", f"handoffs_completed {rec.get('handoffs_completed')} of "
                                           f"{C.n_handoffs_in(kinds)} planned"))
    if rec.get("safe_stop", "missing") is not None:
        out.append(_f("5.4 safe-stop", f"safe_stop = {rec.get('safe_stop', 'not recorded')}"))
    md = rec.get("missed_detections")
    if not isinstance(md, list) or md:
        out.append(_f("5.4 missed-detections", f"missed_detections = {md}"))
    r = rec.get("residual_end_max_deg")
    if not C._num(r) or r > C.RESIDUAL_END_MAX_DEG:
        out.append(_f("5.4 residual-end", f"residual_end_max_deg {r} (limit {C.RESIDUAL_END_MAX_DEG})"))
    g = rec.get("g6")
    if not isinstance(g, dict):
        return out + [_f("5.4 scramble", "g6 block not recorded: scramble, solution and recolouring unknown")]
    # ---- scramble (both models; recomputed from the draw rule) and recolouring
    sc = g.get("scramble") or {}
    try:
        x = cubie_from_record(sc["cubie"])
        rc = Recolouring.from_record(g["recolouring"])
    except (KeyError, ValueError, TypeError) as e:
        return out + [_f("5.4 scramble", f"scramble / recolouring unreadable: {e}")]
    if rc.logical_t0 != x:
        out.append(_f("5.4 scramble", "recolouring logical_t0 != recorded scramble state"))
    if sc.get("moves") is not None:
        if SOLVED.apply_all(parse(sc["moves"])) != x:
            out.append(_f("5.4 scramble", "scramble moves do not realise the scramble state"))
        try:
            if geometric_to_cubie(geometric_from_record(sc["geometric"])) != x:
                out.append(_f("5.4 scramble", "scramble geometric state != cubie state"))
        except (KeyError, ValueError, TypeError) as e:
            out.append(_f("5.4 scramble", f"scramble geometric state unreadable: {e}"))
    try:
        rule = PIPE.DrawRule(**g["draw_rule"])
        draw = rule.draw_seed(g["trial_seed"], g.get("r", 0))
        if draw != sc.get("draw") or draw != g.get("draw_seed"):
            out.append(_f("5.4 scramble", f"draw {sc.get('draw')} / {g.get('draw_seed')} != rule value {draw}"))
        elif PIPE.scramble_cubie(rule, draw) != sc["cubie"]:          # no solver at verdict time (review IR-6)
            out.append(_f("5.4 scramble", f"scramble != state recomputed from draw {draw} ({rule.kind})"))
    except (KeyError, TypeError, ValueError) as e:
        out.append(_f("5.4 scramble", f"draw rule not recomputable: {e}"))
    if trial is not None:
        if (trial.get("scramble") or {}).get("cubie") != sc.get("cubie") or trial.get("draw_seed") != g.get(
                "draw_seed"):
            out.append(_f("5.4 scramble", "record scramble / draw != trial list"))
    # ---- sequence
    sol = g.get("solution")
    try:
        sol_mv = parse(str(sol))
    except (ValueError, IndexError):
        sol_mv = []
    if not sol_mv:
        return out + [_f("5.4 sequence", f"solution {sol!r} not a move sequence")]
    s = to_string(sol_mv)
    if C._norm_seq(rec.get("moves")) != s:
        out.append(_f("5.4 sequence", f"moves {rec.get('moves')!r} != g6 solution {s!r}"))
    if trial is not None and trial.get("solution") is not None and C._norm_seq(trial["solution"]) != s:      # null: camera list, bound by g6_integrity
        out.append(_f("5.4 sequence", f"solution {s!r} != trial list {trial.get('solution')!r}"))
    planned = [C._norm_move(m) for _, m in C.turn_op_moves(rec)]
    if planned != [str(m) for m in sol_mv]:
        out.append(_f("5.4 sequence", f"plan turn ops {planned} != solution {s!r}"))
    if x.apply_all(sol_mv) != SOLVED:
        out.append(_f("5.4 sequence", "scramble o solution != identity (cubie model)"))
    if sc.get("geometric") is not None:
        try:
            if not geometric_from_record(sc["geometric"]).apply_all(sol_mv).is_solved():
                out.append(_f("5.4 sequence", "scramble o solution != identity (geometric model)"))
        except (ValueError, TypeError, KeyError):
            pass                                           # reported under 5.4 scramble above
    # ---- final state: physical expectation, colour-solved by both models
    exp_phys = rc.expected_physical_final()
    if SOLVED.apply_all(sol_mv) != exp_phys:
        out.append(_f("5.4 final-state", "physical state after the solution != inverse(scramble)"))
    obs = [C._norm_move(((tl.get("move") or {}) if isinstance(tl.get("move"), dict) else {}).get("observed_move"))
           for _, _, _, tl in C.turn_entries(rec)]
    if any(m is None for m in obs) or len(obs) != len(sol_mv):
        out.append(_f("5.4 final-state", f"observed moves {obs} do not form the {len(sol_mv)}-move solution"))
    else:
        cs = rc.colour_solved_after(" ".join(obs))
        if SOLVED.apply_all(parse(" ".join(obs))) != exp_phys:
            out.append(_f("5.4 final-state", "state from observed moves != inverse(scramble)"))
        if not (cs["cubie"] and cs["geometric"] and cs["physical_models_agree"]):
            out.append(_f("5.4 final-state", f"observed moves do not colour-solve the cube: {cs}"))
    fin, why = C.observed_cube(rec, "final_observed_state")
    if fin is None:
        out.append(_f("5.4 final-state", why))
    else:
        if fin != exp_phys:
            out.append(_f("5.4 final-state", "final_observed_state != inverse(scramble) (expected physical state)"))
        if not rc.colour_solved(fin):
            out.append(_f("5.4 final-state", "final_observed_state is not colour-solved (logical = X * final)"))
    if rec.get("state_valid_after") is not True:
        out.append(_f("5.4 final-state", f"state_valid_after = {rec.get('state_valid_after')}"))
    if rec.get("state_matches_expected") is not True:
        out.append(_f("5.4 final-state", f"physical state_matches_expected = {rec.get('state_matches_expected')}"))
    return out


# ---------------------------------------------------------------------------------------------------- recolouring
def colour_block(rec: dict, trial: dict | None = None) -> dict | None:
    """The recolouring adapter (``rubiknetic.g6.recolour``) on a record: X from the record's g6 block (or, if the
    record has none, from the trial list entry's), the oracle's physical states mapped to the logical state X * P.
    None when no scramble is available. Turn order from g6.execution_order (IR-11)."""
    rec = _ordered(rec)
    g = rec.get("g6") if isinstance(rec.get("g6"), dict) else (trial if isinstance(trial, dict) else None)
    if g is None:
        return None
    try:
        x, mv = RCL.scramble_from_g6_block(g)
    except (KeyError, ValueError, TypeError) as e:
        return {"status": "NOT_CHECKABLE", "notes": [f"scramble unreadable: {e}"], "colour_solved": False}
    sol = g.get("solution")
    try:
        return RCL.recolour_record(rec, x, mv, sol if isinstance(sol, str) and sol.strip() else None)
    except (ValueError, IndexError) as e:
        return {"status": "NOT_CHECKABLE", "notes": [f"recolouring failed: {e}"], "colour_solved": False}


# ---------------------------------------------------------------------------------------------------- per solve
def evaluate_solve(rec, trial: dict | None = None, *, flown_as: str = "G6") -> dict:  # flown_as: see with_angles below
    if not isinstance(rec, dict):
        return {"pass": False, "failures": [_f("5.6 parse", "record is not a JSON object")], "ops": [],
                "exposures": exposure_counts([]), "reason_g4_table": "OTHER", "reason_first_failed_op": None}
    if rec.get("start_failed"): return start_failure(rec)  # noqa: E701  (camera route: nothing was turned)
    # review IR-11: the order comes from g6.execution_order; a record without a usable one is rejected, never read in JSON key order
    rec, fmt = RORD.ordered_view(rec)
    if fmt:
        return {"tid": rec.get("trial_id"), "pass": False, "failures": [_f(RORD.FAILURE_ID, p) for p in fmt],
                "colour": None, "reason_g4_table": "OTHER", "first_failed_op": None, "reason_first_failed_op": None,
                "ops": [], "unattributed_phases": [], "exposures": exposure_counts([]), "record_format_rejected": True}
    if rec.get("fault") is not None:
        failures = [_f("5.1 harness", f"fault injection {rec.get('fault')} in a G6 solve record")]
    else:
        failures = []
    failures += C.integrity(rec) + C.thresholds_in_force(rec, getattr(trial, "aim_angles", None), flown_as) + aim_failures(rec, trial, flown_as) + hidden_reset(rec)
    void = rec.get("void") or any(rec.get(k) for k in ("harness_exception", "harness_error", "aborted"))
    if not void:
        failures += C.all_turns(rec, clean=True) + C.handoff_criteria(rec, clean=True) + g6_tour(rec, trial)
    elif rec.get("void"):
        failures.append(_f("5.1 pre-t0", "void start (counted as a failed solve, P-183 D5 (a) as G4)"))
    colour = colour_block(rec)
    if not void and colour is not None and colour.get("status") == "PATHS_DISAGREE":
        failures.append(_f("5.4 final-state", "recolouring: colour-solved paths disagree (oracle-model "
                                              f"inconsistency): {colour.get('colour_solved_paths')}"))
    elif not void and colour is not None and colour.get("status") != "COLOUR_SOLVED":
        failures.append(_f("5.4 final-state", f"recolouring status {colour.get('status')}: a PASS needs "
                                              "COLOUR_SOLVED by all three paths (review R6)"))
    po = op_failures(rec) if not void or rec.get("phases") else {"ops": [], "unattributed_phases": []}
    first = next((o for o in po["ops"] if o["failures"]), None)
    return {"tid": rec.get("trial_id"), "pass": not failures, "failures": failures,
            "colour": None if colour is None else RCL.summary(colour),
            "reason_g4_table": C.failure_reason(failures, G6_FAILURE_REASON_TABLE) if failures else None,
            "first_failed_op": None if first is None else {k: first[k] for k in ("index", "op", "kind", "reason")},
            "reason_first_failed_op": None if first is None else first["reason"],
            "ops": po["ops"], "unattributed_phases": po["unattributed_phases"],
            "exposures": exposure_counts(po["ops"])}


RUN_INVALID_STATUSES = ("INVALID", "RERUN_REQUIRED")
# Decision G-27 (open; review R2). STRICTEST default: never lets a trial that produced no record leave the denominator.
NO_RECORD_RULES = ("count_as_failure", "exclude")
NO_RECORD_RULE = "count_as_failure"          # a begun trial without a record is a failed solve in k/N (OTHER, no_record)
NEVER_STARTED_AT_END_RULES = ("count_as_failure", "report_separately")
NEVER_STARTED_AT_END_RULE = "count_as_failure"   # once the run has ended, a registered trial never begun is a failure
NO_RECORD_REASON = "OTHER"                   # VALIDATION_PLAN taxonomy, no new label; sub-label "no_record"


# Review IR-3: the stage of a trial = its draw-rule kind (stage S: random_moves; stage R: uniform_state). One key for
# the verdict, the R10 subset (g6_rerun uses stage_of) and the re-scorer (its own copy, checked by a test).
STAGE_KEY = ("draw_rule", "kind")
UNSTAGED = "unstaged"                        # aggregate() called without a stage map (one list, unit tests)
UNKNOWN_STAGE = "<no stage>"                 # a tid missing from the stage map: a C-1 denominator problem


def stage_of(t: dict) -> str:
    x = t
    for k in STAGE_KEY:
        x = x.get(k) if isinstance(x, dict) else None
    return str(x)


def aggregate(results: list[dict], n_registered: int | None = None, skipped: list[dict] | None = None,
              conf: float = 0.95, integrity_status: str | None = None, no_record: list | None = None,
              never_started: list | None = None, run_ended: bool = False, run_end_reason: str | None = None,
              stages: dict | None = None) -> dict:
    """Solve-level k/N (every started solve; void starts count as failures) with exact intervals, per-kind
    exposures with one-sided exact upper bounds, reasons. ``skipped``: draws skipped before the run (e.g. compile
    failure), reported, not in N (as G4 D6; PROPOSAL). ``integrity_status`` (g6_integrity): INVALID or RERUN_REQUIRED
    makes the run's status that, and no rate or interval is reported (review R1).
    ``no_record``: trials begun (BEGUN.txt) without a record; ``never_started``: trials never begun; ``run_ended``:
    no further start can add a record (start cap used, or a stop stated). Decision G-27 (strict defaults
    NO_RECORD_RULE, NEVER_STARTED_AT_END_RULE): each such trial is a failed solve in N (reason OTHER, sub-label
    no_record / not_started), reported separately; while the run can still resume the status is INCOMPLETE and no
    rate, interval or per-op rate is given (review IR-8). ``stages`` ({tid: stage}): k/N, intervals, per-op rates and
    colour-solved counts are given per stage in ``per_stage``; with more than one stage none of them is pooled
    (review IR-3); with one stage the run-level fields equal that stage's."""
    if NO_RECORD_RULE not in NO_RECORD_RULES or NEVER_STARTED_AT_END_RULE not in NEVER_STARTED_AT_END_RULES:
        raise ValueError("G-27 rule constant not in its option list")
    no_record, never_started = list(no_record or []), list(never_started or [])
    # Coordinator finding C-1: with n_registered given, every registered trial is accounted for exactly once (a
    # result, a NO_RECORD trial or a never-started trial); otherwise N could shrink silently (e.g. run_ended=True with
    # an incomplete never_started list). Fail closed: the aggregate is INVALID and reports no rate.
    den = []
    if set(no_record) & set(never_started):
        den.append(f"trial(s) {sorted(set(no_record) & set(never_started))} listed both as no_record and never_started")
    if len(set(no_record)) != len(no_record) or len(set(never_started)) != len(never_started):
        den.append("a trial is listed twice in no_record or never_started")
    if stages is not None:
        nost = [t for t in [r.get("tid") for r in results] + no_record + never_started if t not in stages]
        if nost:
            den.append(f"trial(s) {nost} have no stage in the stage map (IR-3: k/N is per stage)")
    if n_registered is not None and len(results) + len(no_record) + len(never_started) != n_registered:
        den.append(f"{len(results)} results + {len(no_record)} no_record + {len(never_started)} never_started != "
                   f"{n_registered} registered trials")
    if den:
        return {"label": "UNSCORED offline verdict (D49 DRAFT); no G6 pass threshold is registered",
                "status": "INVALID", "denominator_problems": den, "n_registered": n_registered,
                "n_with_record": len(results), "no_record": no_record, "never_started": never_started,
                "failed_tids": [r.get("tid") for r in results if not r["pass"]],
                "note": "the trial lists do not account for every registered trial exactly once (C-1): no rate"}
    counted = (no_record if NO_RECORD_RULE == "count_as_failure" else []) + (
        never_started if run_ended and NEVER_STARTED_AT_END_RULE == "count_as_failure" else [])
    n = len(results) + len(counted)
    k = sum(bool(r["pass"]) for r in results)
    missing = len(no_record) + len(never_started)
    if n_registered is not None:
        missing = max(missing, n_registered - len(results))
    incomplete = bool(missing) and not run_ended
    out = {"label": "UNSCORED offline verdict (D49 DRAFT); no G6 pass threshold is registered",
           "n_started": n, "k_success": k, "n_registered": n_registered, "n_with_record": len(results),
           "no_record": no_record, "never_started": never_started, "counted_without_record": counted,
           "run_ended": run_ended, "run_end_reason": run_end_reason,
           "rules": {"no_record": NO_RECORD_RULE, "never_started_at_end": NEVER_STARTED_AT_END_RULE},
           "skipped": skipped or [], "status": "INCOMPLETE" if incomplete else "REPORTED",
           "denominator_problems": [], "stage_key": ".".join(STAGE_KEY)}
    if integrity_status in RUN_INVALID_STATUSES:
        out.update(status=integrity_status, failed_tids=[r.get("tid") for r in results if not r["pass"]],
                   note="run-level integrity failure: no solve-level rate, interval or per-op rate is reported")
        return out
    # Review IR-3: k/N, intervals and per-op rates per stage only (draft v1 §5.4 "k/N per stage", §6.1 "stages never
    # pooled"). ``stages``: {tid: stage} for every registered trial (g6_exec.run_verdict builds it with ``stage_of``);
    # None = one stage (unit tests on a single list).
    st_of = (lambda t: stages.get(t, UNKNOWN_STAGE)) if stages is not None else (lambda t: UNSTAGED)
    order = list(dict.fromkeys([st_of(t) for t in (stages or {})] + [st_of(r.get("tid")) for r in results]
                               + [st_of(t) for t in no_record + never_started]))
    per_stage = {}
    for s in order:
        rs = [r for r in results if st_of(r.get("tid")) == s]
        nr_s, ns_s = [t for t in no_record if st_of(t) == s], [t for t in never_started if st_of(t) == s]
        cs = [t for t in counted if st_of(t) == s]
        per_stage[s] = _stage_block(rs, cs, nr_s, ns_s, conf, bool(nr_s or ns_s) and not run_ended)
        per_stage[s]["over_started"]["reason"] = (WHY_NOT_STARTED.get(run_end_reason, run_end_reason) if run_ended else "the run is still open") if ns_s else None
    out["per_stage"] = per_stage
    nr = [NO_RECORD_REASON] * len(counted)
    out["reasons_g4_table"] = dict(Counter([r["reason_g4_table"] for r in results if not r["pass"]] + nr))
    out["reasons_first_failed_op"] = dict(Counter([r["reason_first_failed_op"] for r in results if not r["pass"]]
                                                  + nr))
    out["sub_labels"] = {"no_record": [t for t in counted if t in no_record],
                         "not_started": [t for t in counted if t not in no_record]}
    out["failed_tids"] = [r.get("tid") for r in results if not r["pass"]] + counted
    if len(per_stage) == 1:                       # one stage: its k/N, intervals and rates are the run's
        only = next(iter(per_stage.values()))
        for key in ("solve_success", "per_op", "recolouring", "first_attempt", "over_started"):
            if key in only:
                out[key] = only[key]
        if incomplete:
            out["note"] = INCOMPLETE_NOTE
    else:                                         # never pooled across stages (review IR-3)
        out.pop("k_success")
        out["pooled"] = POOLED_NOTE
    return out


INCOMPLETE_NOTE = ("INCOMPLETE: the run can still resume; no solve-level rate, interval or per-op rate is reported "
                   "over the trials that happen to have records (review IR-8)")
POOLED_NOTE = ("never: k/N, intervals, per-op rates and colour-solved counts are reported per stage only "
               "(per_stage; draft v1 §5.4 / §6.1, review IR-3)")


FIRST_ATTEMPT_NOTE = ("k1: solves that passed on their first attempt. A solve that passed after a restart counts in k, not in k1, and only a solve "
                      "in k1 may carry gate item 4 (draft v3.1 §5.2, §5.4)")


OVER_STARTED_NOTE = ("k of N is the result. This line only shows how many trials were begun at all; a trial that never started stays a failure in k of N "
                     "(draft v3.1 §6.2). No rate and no interval is given over started trials")
WHY_NOT_STARTED = {"compute_cap": "machine time"}           # shown beside the count; any other reason under its own name


def _interval(k: int, n: int, conf: float) -> dict:
    lo, hi = stats.clopper_pearson(k, n, conf)
    return {"point": k / n, f"cp{int(conf * 100)}_two_sided": [lo, hi], f"lower_one_sided_{int(conf * 100)}": stats.lower_bound(k, n, conf)}


def _stage_block(results: list[dict], counted: list, no_record_s: list, never_s: list, conf: float,
                 incomplete: bool) -> dict:
    """k/N, exact intervals, per-op exposure and colour-solved counts of ONE stage. While ``incomplete`` (the run
    can still resume and this stage has a trial without a record) no rate or interval is given (review IR-8)."""
    n, k = len(results) + len(counted), sum(bool(r["pass"]) for r in results)
    b = {"n_started": n, "k_success": k, "n_with_record": len(results), "no_record": no_record_s,
         "never_started": never_s, "counted_without_record": counted,
         "status": "INCOMPLETE" if incomplete else "REPORTED",
         "failed_tids": [r.get("tid") for r in results if not r["pass"]] + counted}
    cols = [r.get("colour") for r in results]
    b["recolouring"] = {"claim_term": RCL.REPORT_WORDING["claim_term"],
                        "colour_solved": sum(bool(c and c.get("colour_solved")) for c in cols),
                        "status_counts": dict(Counter((c or {}).get("status") for c in cols)),
                        "pass_but_not_colour_solved": [r.get("tid") for r in results
                                                       if r["pass"] and not (r.get("colour") or {}).get(
                                                           "colour_solved")],
                        "method_sentence": RCL.REPORT_WORDING["method_sentence"]}
    if all("attempts" in r for r in results):         # draft v3.1 §5.2: k1 beside k; absent where the attempts are not known
        first = [r.get("tid") for r in results if r["pass"] and r["attempts"] == 1]
        b["first_attempt"] = {"k1": len(first), "of": n, "tids": first, "note": FIRST_ATTEMPT_NOTE}
    b["over_started"] = {"k": k, "started": len(results) + len(no_record_s), "not_started": len(never_s), "note": OVER_STARTED_NOTE}
    if incomplete:
        b["note"] = INCOMPLETE_NOTE
        return b
    if n:
        b["solve_success"] = _interval(k, n, conf)
        if "first_attempt" in b:
            b["first_attempt"]["interval"] = _interval(len(first), n, conf)
    tot = {kd: {"exposed": 0, "failed": 0} for kd in KINDS}
    for r in results:
        for kd, v in r["exposures"].items():
            tot[kd]["exposed"] += v["exposed"]
            tot[kd]["failed"] += v["failed"]
    per = {}
    for kd, v in tot.items():
        e, f = v["exposed"], v["failed"]
        per[kd] = {**v, "rate": (f / e) if e else None,
                   f"upper_one_sided_{int(conf * 100)}": stats.upper_bound(f, e, conf) if e else None}
    E, F = sum(v["exposed"] for v in tot.values()), sum(v["failed"] for v in tot.values())
    per["all_ops"] = {"exposed": E, "failed": F, "rate": F / E if E else None,
                      f"upper_one_sided_{int(conf * 100)}": stats.upper_bound(F, E, conf) if E else None}
    b["per_op"] = per
    return b


# ------------------------------------------------------------------------------------------- fixtures (tests only)
def adapt_g4_record(rec: dict) -> dict:
    """FIXTURE ONLY: a G4 six-move record seen as a G6 'solve' of the scramble X = inverse(sequence), i.e. scramble
    draw rule 'inverse_of_g4_draw' (length 6, offset 0, trial seed = the record's random_scramble draw). Physically
    nothing changes (the cube was home at t0 and executed the sequence), so this exercises the G6 verdict on real
    executor records. The result is NOT a G6 record of any real solve."""
    out = copy.deepcopy(rec)
    draw = (rec.get("plan_meta") or {}).get("seed")
    rule = PIPE.DrawRule("inverse_of_g4_draw", offset=0, length=6)
    sc = PIPE.make_scramble(rule, draw)
    x = cubie_from_record(sc["cubie"])
    out["g6"] = {"schema": "d49-g6-record-block-v2 (fixture)", "trial_seed": draw, "r": 0,
                 "draw_rule": {"kind": rule.kind, "offset": 0, "length": 6, "step": rule.step}, "draw_seed": draw,
                 "scramble": sc, "solution": rec.get("moves"),
                 "recolouring": Recolouring(x, sc["moves"]).to_record(),
                 # review IR-11: the committed D10 file's object order is seq_tour's execution order (FACT: written by
                 # json.dump of the executor's insertion-ordered dicts); the fixture records it as the G6 runner would
                 RORD.ORDER_KEY: RORD.execution_order(rec)}
    return out


# ---- camera route (draft v3.1 §3.2): a solve whose start failed has a record with the reason and nothing of a tour --------------------------
START_FAILURE_ID = "5.4 camera-start"


def start_failure(rec: dict) -> dict:
    why = rec["start_failed"]
    return {"tid": rec.get("trial_id"), "pass": False, "failures": [_f(START_FAILURE_ID, f"the start failed: {why}")], "colour": None, "reason_g4_table": "OTHER",
            "first_failed_op": None, "reason_first_failed_op": None, "ops": [], "unattributed_phases": [], "exposures": exposure_counts([])}


# ---- the aiming angles (P-277): what arm A's hand had to be turned by, worked out again from the plan file ----------------------------------
AIM_CHECK_PATH = RO.REPO / "experiments" / "E9_scored_g4" / "aim_check.py"


def aim_check():
    """G4 aim_check.py: the judge's own reckoning of the aiming angles (P-277; standard library and the registered numbers only). Loaded from here and
    not by ``d49_readonly``: that file is on the list of the compiler's guarded process, and a change of it would make run A count no more."""
    return RO.load_frozen(AIM_CHECK_PATH, "d49_ro_g4_aim_check")


class JudgedTrial(dict):
    """A solve of the trial list plus ``aim_angles``. An attribute, not an entry: no list and no record can bring its own angles along.

    ``evaluate_solve`` hands the angles to G4's judge. Without them (a plain dict, a plan that is missing, altered or unreadable) the judge
    says NOT_CHECKABLE, and the solve fails. ``flown_as`` is the round as the judge knows it: G4 exempts D10, PR2 and PR3 by name, because they
    flew before aiming; a solve of G6 is never exempt, whatever its record calls itself. Only tests on those old records name the old round."""
    aim_angles: dict | None = None
    unknown_steps: tuple | list = ()     # steps of the plan that the table of the aiming does not know (named in the verdict, decides nothing)
    unreadable: str | None = None        # why the plan file could not be read just now (locked, input/output error); not: missing or altered


class _Noting(dict):
    """A table of the fixed numbers that writes down what was looked up in it and is not there (``aim_check.expected`` takes zero then)."""

    def __init__(self, table: dict, kind: str, unknown: list):
        super().__init__(table)
        self.kind, self.unknown = kind, unknown

    def get(self, key, default=None):
        if key not in self and f"{self.kind} {key}" not in self.unknown:
            self.unknown.append(f"{self.kind} {key}")
        return super().get(key, default)


def unknown_steps_report(per: dict) -> dict:
    """The solves whose plan has a handoff pair or a carry that the table of the aiming does not know. Robot and both scorers count such a step
    as zero, so their angles agree and rest on a number nobody chose. Named only: whether it fails a solve is an OPEN question to the user."""
    found = {tid: x["aim_steps_not_in_table"] for tid, x in per.items() if x.get("aim_steps_not_in_table")}
    return {"solves": found, "statement": (f"{len(found)} solve(s) with steps that the table of the aiming angles does not know, counted there as zero: {found}. "
                                           "This changes no verdict; whether it should is an open question to the user") if found else None}


def with_angles(out, manifest: dict, t: dict, rec, plan_root) -> JudgedTrial:
    """The solve ``t`` with the expected angles of ITS plan: the file of the trial list, or with a camera start the plan of the attempt that
    wrote the record. The file must still have the registered SHA-256. Missing, altered or without usable content: no angles, a failure.
    There, but not readable now: ``unreadable``; the callers then decide nothing (second reading, finding 3)."""
    import hashlib
    import json

    import g6_camera_run as CR
    j = JudgedTrial(t)
    try:
        b, root = CR.bound_trial(Path(out), manifest, t, rec, plan_root)
        if CR.CS.is_camera(manifest) and not b["plan"]:                    # the start file gave no plan: missing, or not readable now?
            (CR.attempt_folder(Path(out), (t["exp"], t["tid"]), int(rec["g6"]["camera"]["attempt"])) / "START.json").read_bytes()
        data = (Path(root) / b["plan"]).read_bytes()
        if hashlib.sha256(data).hexdigest() == b["plan_sha256"]:
            numbers, unknown = aim_check().fixed_numbers(), []
            for table, kind in (("added_by_a_pair", "handoff pair"), ("added_by_a_carry", "carry")):
                numbers[table] = _Noting(numbers[table], kind, unknown)
            j.aim_angles, j.unknown_steps = aim_check().expected(json.loads(data), numbers), unknown
    except (FileNotFoundError, NotADirectoryError, IsADirectoryError):
        pass                                             # missing: no angles, NOT_CHECKABLE, a failure
    except OSError as e:
        j.unreadable = f"{type(e).__name__}: {e}"
    except (ValueError, KeyError, TypeError):
        pass
    return j


ANGLES_ONLY = ("[8 aim] NOT_CHECKABLE", "[8 thresholds] NOT_CHECKABLE: the angles were not compared")


def only_angles_missing(ev: dict) -> bool:
    """The solve fails for nothing but the angles that could not be worked out."""
    return bool(ev["failures"]) and all(x.startswith(ANGLES_ONLY) for x in ev["failures"])


def aim_failures(rec: dict, trial, flown_as: str) -> list[str]:
    """The angles once more under an id of their own, "8 aim". G4's judge files them under "8 thresholds" with all other settings, which the
    second scorer does not judge; it does judge the angles (``g6_rescore.aim_problem``), so both must say the same about "8 aim"."""
    if flown_as in C.A7D_FINGERS_BEFORE or rec.get("void") or any(rec.get(k) for k in ("harness_exception", "harness_error", "aborted")):
        return []
    want, a, rules = getattr(trial, "aim_angles", None), rec.get("aim"), rec.get("online_rules")
    if want is None:
        return [_f("8 aim", "NOT_CHECKABLE: no usable plan file of this solve, the angles were not compared")]
    if not isinstance(rules, dict) or rules.get("aim") != C.AIM_NUMBERS_SHA256:
        return [_f("8 aim", "the record does not name the registered numbers of the aiming")]
    return [] if isinstance(a, dict) and a.get("angles_deg") == want else [_f("8 aim", "the recorded angles are not those of the plan")]
