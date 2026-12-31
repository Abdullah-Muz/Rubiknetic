"""Fill the PILOT placeholders of the G4 revision-3 candidate from a D36 pilot report (UNSCORED; text tool only).

Reads a D36 report JSON (written by `experiments/D36_pilot_report/report.py`) and the candidate text
(`experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md` by default) and writes a NEW file in which every
`⟦PILOT:<key> — <what>; from D36 report section x⟧` marker that can be filled mechanically from the report is replaced
by its value. Markers it cannot fill are left in place and listed (stdout, and `--list-json` if given). `OPEN`,
`FILL` and `RESULT` markers are never touched: they are filled by hand from the source each one names.

Refusals (exit 2, nothing written):
- the report's run state is not `COMPLETE` (P-188 O-2: the pilot counts as closed only when the D36 report's
  `status.run_state` is `COMPLETE`), unless `--draft` is given; a draft fills what it can and is stamped DRAFT, with
  every filled value prefixed `[DRAFT]`;
- the output path exists, is the candidate itself, or lies inside `experiments/E9_scored_g4/pilot_d10/` or
  `experiments/E9_scored_g4/pilot_r2/` (candidate §11 item 35).

D36 writes `status.run_state` as an object `{state, why[, pilot_done]}`; a plain string is accepted as well.

Key -> D36 report fields (the mapping is the table `FIELDS` below; `fill_<key>` builds the text):
  run_summary        status.run_state, status.n_records/n_trials/n_ledgered, a_verdict_criteria.verdict.status,
                     a_verdict_criteria.per_trial[*].pass_/failure_ids, c_resources.per_trial[*].ops_completed/n_ops
  starts             b_kill_resume.starts[*].k/head/time
  rank8_stand        d_stand_contact.highlight (n_executed, n_robot_stand_contact, occurrences[*], planned_uses_D33),
                     d_stand_contact.stand_contact_outside_carries
  d8                 a_verdict_criteria.d8_summary_reported_only (n_handoffs, statuses, max_translation_mm,
                     max_rotation_deg, limits)
  carry              e_carry_slip.carries[*].d31_mm/static_over_rca_trigger, e_carry_slip.summary,
                     e_carry_slip["rca_trigger_mm ..."]
  wall               c_resources.per_trial[*].wall_s and "wall_model_s (brief, all planned ops)", c_resources.wall_h_total
  mem_rule           c_resources.peak_rss_mb_max, c_resources.memory_rule_candidates_gb.P_gb/.a,
                     c_resources.per_trial[*].peak_rss_mb (every present record must carry it; open-decisions brief
                     §2.10: otherwise the value goes back to the user); `a` is re-derived from P and must agree
  frozen_checks      b_kill_resume.frozen_paths (manifest_commit, n_frozen_paths, runner_resume_check, diff_by_head,
                     integrity_code_problems_now, refusals_in_logs), b_kill_resume.starts[*].head
  online_fires       g_labels_turns_oracle.per_trial[*] (clean records: retries, safe_stop, turns[*].R2_fired,
                     turns[*].jam_stop)
  kill_resume        status.run_state, b_kill_resume (n_starts, starts, interrupted_trials, orphans_moved_total,
                     workers_stopped_total, records_without_ledger_line, runner_checks_now)
  d31_rows           f_d31_ledger.rows_with_source, sequence_rows_with_source, warnings

Round-2 (PR2) reports (D36 with section h, branch g4-pr2-report): `run_summary` adds the P-199 (1) counting (all tours
that ran, and the 10-seed core alongside) from h_round2.counting; `d8` names the run's commit (meta.run_code_commit) and
the JUDGED gate (a_verdict_criteria.d8_judged_summary) instead of D10's fixed `e3fa63b`; `rank8_stand` gives "0 ..."
when no rank-8 carry is planned in the joined plans (the gated round-2 plans). The hand-filled `FILL: c2c_d42_fires`
marker is never touched; D36's suggested text for it (h_round2.fill_c2c_d42_fires) is printed and written to
--list-json as `suggested_fill`.

`field_presence` and `post_pilot_changes` were PILOT keys this helper never filled (no D36 report field gives them).
Since G4 review 1 (NR5) they are `FILL` markers in the candidate, written by hand from the read-only procedure or the
rule each marker states, so they are no longer keys here; a PILOT marker with either key is listed as unknown.

Usage (WSL or Windows, repo root; no simulation, no MuJoCo):
  python -B experiments/E9_scored_g4/fill_rev3_pilot.py REPORT.json --out OUT.md [--candidate FILE] [--draft]
         [--list-json FILE]
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
CANDIDATE = HERE / "PREREG_REV3_CANDIDATE.md"
PILOT_DIR = HERE / "pilot_d10"
PILOT_R2_DIR = HERE / "pilot_r2"
PILOT_DIRS = (PILOT_DIR, PILOT_R2_DIR)

MARKER = re.compile(r"⟦PILOT:(?P<key>[A-Za-z0-9_]*)\s*(?:—(?P<what>[^⟧]*))?⟧")
ANY_PILOT = re.compile(r"⟦PILOT[^⟧]*⟧")

MEM_FLOOR_GB, MEM_FACTOR, MEM_STEP_GB = 2.0, 1.5, 0.5          # P-186 (2)
RCA_TRIGGER_DEFAULT_MM = 0.10                                   # P-187 N-R3-2 A

FIELDS = {
    "run_summary": "status.run_state; status.n_records/n_trials/n_ledgered; a_verdict_criteria.verdict.status; "
                   "a_verdict_criteria.per_trial[*].pass_/failure_ids; c_resources.per_trial[*].ops_completed/n_ops",
    "starts": "b_kill_resume.starts[*].k/head/time",
    "rank8_stand": "d_stand_contact.highlight; d_stand_contact.stand_contact_outside_carries",
    "d8": "a_verdict_criteria.d8_summary_reported_only",
    "carry": "e_carry_slip.carries[*].d31_mm; e_carry_slip.summary; e_carry_slip['rca_trigger_mm ...']",
    "wall": "c_resources.per_trial[*].wall_s / 'wall_model_s (brief, all planned ops)'",
    "mem_rule": "c_resources.peak_rss_mb_max; c_resources.memory_rule_candidates_gb.P_gb/.a; "
                "c_resources.per_trial[*].peak_rss_mb",
    "frozen_checks": "b_kill_resume.frozen_paths; b_kill_resume.starts[*].head",
    "online_fires": "g_labels_turns_oracle.per_trial[*] (retries, safe_stop, turns[*].R2_fired/jam_stop)",
    "kill_resume": "status.run_state; b_kill_resume",
    "d31_rows": "f_d31_ledger.rows_with_source; sequence_rows_with_source",
}


class Unfillable(Exception):
    """The report does not give this value mechanically; the marker stays and the reason is listed."""


class Refusal(Exception):
    pass


# ---------------------------------------------------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------------------------------------------------
def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _f(x, nd=3) -> str:
    return f"{x:.{nd}f}" if _num(x) else "n/a"


def _short(h) -> str:
    h = str(h or "")
    base, _, suf = h.partition("+")
    return (base[:7] + ("+" + suf if suf else "")) if base else "?"


def section(rep: dict, key: str) -> dict:
    sec = rep.get(key)
    if not isinstance(sec, dict):
        raise Unfillable(f"report has no section {key!r}")
    if "error" in sec:
        raise Unfillable(f"section {key!r} failed in D36: {sec['error']}")
    if "skipped" in sec:
        raise Unfillable(f"section {key!r} was skipped in D36 ({sec['skipped']})")
    return sec


def run_state(rep: dict) -> tuple[str | None, str | None]:
    rs = (rep.get("status") or {}).get("run_state")
    if isinstance(rs, dict):
        return rs.get("state"), rs.get("why")
    if isinstance(rs, str):
        return rs, None
    return None, None


def n_records(rep: dict) -> int:
    n = (rep.get("status") or {}).get("n_records")
    return n if isinstance(n, int) else 0


def need_records(rep: dict) -> None:
    if n_records(rep) < 1:
        raise Unfillable("no pilot record in the report (status.n_records = 0)")


def mem_rule_a(p_gb: float) -> float:
    """P-186 (2): max(2.0, 1.5 P) rounded up to a multiple of 0.5 GB (as D36 report.memory_rule computes it)."""
    return max(MEM_FLOOR_GB, math.ceil(round(MEM_FACTOR * p_gb / MEM_STEP_GB, 9)) * MEM_STEP_GB)


# ---------------------------------------------------------------------------------------------------------------------
# one function per key
# ---------------------------------------------------------------------------------------------------------------------
def fill_run_summary(rep: dict) -> str:
    st = rep.get("status") or {}
    state, _ = run_state(rep)
    if state is None:
        raise Unfillable("status.run_state missing")
    a = section(rep, "a_verdict_criteria")
    v = a.get("verdict")
    if not isinstance(v, dict) or not v.get("status"):
        raise Unfillable("a_verdict_criteria.verdict missing (no runner manifest?)")
    present = [r for r in a.get("per_trial") or [] if r.get("present")]
    n_pass = sum(r.get("pass_") is True for r in present)
    ids: dict = {}
    for r in present:
        for k, n in (r.get("failure_ids") or {}).items():
            ids[k] = ids.get(k, 0) + n
    c = rep.get("c_resources") if isinstance(rep.get("c_resources"), dict) else {}
    rows = [r for r in c.get("per_trial") or [] if r.get("present")]
    complete = sum(_num(r.get("n_ops")) and r.get("ops_completed") == r.get("n_ops") for r in rows)
    fails = ", ".join(f"[{k}] x{n}" for k, n in sorted(ids.items())) or "none"
    out = (f"run state {state} ({st.get('n_records')} of {st.get('n_trials')} records, {st.get('n_ledgered')} "
           f"ledgered); {complete} of {st.get('n_trials')} tours completed every planned operation; "
           f"`verdict.py --mode smoke` status {v.get('status')} (smoke: never a G4 verdict); {n_pass} of "
           f"{len(present)} records pass `criteria.evaluate_record`; failures by criterion id: {fails}")
    return out + _counting_clause(rep)


def _counting_clause(rep: dict) -> str:
    """P-199 (1) for a round-2 report (D36 section h): all tours that ran count; the core figures alongside."""
    h = rep.get("h_round2")
    cnt = h.get("counting") if isinstance(h, dict) else None
    if not isinstance(cnt, dict) or not isinstance(cnt.get("rule"), dict):
        return ""
    a, c, rule = cnt.get("all") or {}, cnt.get("core") or {}, cnt["rule"]
    lo, hi = (rule.get("core_seeds") or [None, None])[:2]
    out = (f"; {rule.get('decided_by')}: all {a.get('n_tours')} tours that ran count ({a.get('n_pass')} pass); core "
           f"{lo}-{hi}: {c.get('n_tours')} tours, {c.get('n_pass')} pass")
    top = cnt.get("topup_seeds_in_trials") or []
    return out + (f"; top-up seeds run: {', '.join(map(str, top))}" if top else "; no top-up seed in the trial list")


def fill_starts(rep: dict) -> str:
    b = section(rep, "b_kill_resume")
    starts = b.get("starts") or []
    if not starts:
        raise Unfillable("b_kill_resume.starts is empty")
    return "; ".join(f"start k={s.get('k')} at `{_short(s.get('head'))}`, {s.get('time')}" for s in starts)


def fill_rank8_stand(rep: dict) -> str:
    need_records(rep)
    d = section(rep, "d_stand_contact")
    h = d.get("highlight") or {}
    occ = h.get("occurrences") or []
    planned = sum(v for v in (h.get("planned_uses_D33") or {}).values() if isinstance(v, int))
    if not occ:
        joined = h.get("n_records_joined")
        if not planned and isinstance(joined, int) and joined > 0:       # gated plans: no rank-8 carry at all
            out = (f"0 rank-8 carries planned or executed in the {joined} tours joined to their plans (plans compiled "
                   f"with the G-1 c gate)")
            other = d.get("stand_contact_outside_carries") or []
            out += f"; stand contact outside carries: {len(other)} phase(s)"
            if other:
                out += " (" + ", ".join(f"{o.get('id')} {o.get('phase')}" for o in other) + ")"
            return out
        raise Unfillable("d_stand_contact.highlight.occurrences is empty (no record joined to a plan)")
    per = "; ".join(f"{o.get('id')} op {o.get('op_index')}: "
                    f"{'robot_stand ' + str(o.get('robot_stand_total')) if o.get('executed') else 'not executed'}"
                    for o in occ)
    not_run = [o for o in occ if not o.get("executed")]
    out = (f"{h.get('n_executed')} of {planned or len(occ)} planned rank-8 carries executed; robot_stand contact in "
           f"{h.get('n_robot_stand_contact')} of them (robot_stand total over C1_park/C2_carry/C3_unpark: {per})")
    if not_run:
        out += f"; not run: {', '.join(str(o.get('id')) + ' op ' + str(o.get('op_index')) for o in not_run)}"
    other = d.get("stand_contact_outside_carries") or []
    out += f"; stand contact outside carries: {len(other)} phase(s)"
    if other:
        out += " (" + ", ".join(f"{o.get('id')} {o.get('phase')}" for o in other) + ")"
    return out


def fill_d8(rep: dict) -> str:
    need_records(rep)
    a = section(rep, "a_verdict_criteria")
    s = a.get("d8_summary_reported_only")
    if not isinstance(s, dict) or not s.get("n_handoffs"):
        raise Unfillable("a_verdict_criteria.d8_summary_reported_only has no handoff")
    st = s.get("statuses") or {}
    lim = s.get("limits") or {}
    head = (f"{s['n_handoffs']} handoffs: PASS {st.get('PASS', 0)} / FAIL {st.get('FAIL', 0)} / NOT_CHECKABLE "
            f"{st.get('NOT_CHECKABLE', 0)}; max {_f(s.get('max_translation_mm'))} mm / {_f(s.get('max_rotation_deg'), 2)}° "
            f"(limits {lim.get('translation_mm')} mm / {lim.get('rotation_deg')}°; D36 section a, ")
    js = a.get("d8_judged_summary")
    code = (rep.get("meta") or {}).get("run_code_commit")
    if isinstance(js, dict) and js.get("gate") and code:                # a D36 report with the decision labels
        return head + (f"JUDGED gate {js['gate']} over {js.get('n_handoffs_judged')} judged handoffs, "
                       f"{js.get('n_handoffs_not_completed')} not completed and not judged; run at `{_short(code)}`)")
    return head + "reported only at `e3fa63b`)"


def fill_carry(rep: dict) -> str:
    need_records(rep)
    e = section(rep, "e_carry_slip")
    rows = e.get("carries") or []
    sm = e.get("summary") or {}
    if not rows or not sm.get("n_carries"):
        raise Unfillable("e_carry_slip has no carry")
    trig = next((v for k, v in e.items() if k.startswith("rca_trigger_mm") and _num(v)), RCA_TRIGGER_DEFAULT_MM)
    d31 = [r["d31_mm"] for r in rows if _num(r.get("d31_mm"))]
    trips = [f"{r.get('id')} carry {r.get('carry')}" for r in rows if r.get("static_over_rca_trigger") is True]
    errs = e.get("errors") or []
    out = (f"{sm['n_carries']} carries; per-carry displacement (D31 metric) {_f(min(d31) if d31 else None)}-"
           f"{_f(max(d31) if d31 else None)} mm, end max {_f(sm.get('end_max_mm'))} mm; holding-segment maximum "
           f"{_f(sm.get('segment_max_mm'))} mm; post-carry static drift max {_f(sm.get('static_after_carry_max_mm'))} "
           f"mm against the {trig:.2f} mm trigger: {sm.get('n_static_over_trigger', 0)} trip(s)")
    if trips:
        out += f" ({', '.join(trips)}; each needs a trace RCA before any G4 claim)"
    if errs:
        out += f"; D36 could not analyse {len(errs)} record(s): {', '.join(str(x.get('id')) for x in errs)}"
    return out


def fill_wall(rep: dict) -> str:
    need_records(rep)
    c = section(rep, "c_resources")
    mk = "wall_model_s (brief, all planned ops)"
    allrows = c.get("per_trial") or []
    rows = [r for r in allrows if r.get("present")]
    w = [r["wall_s"] for r in rows if _num(r.get("wall_s"))]
    if not w or len(w) != len(rows):
        raise Unfillable("wall_s missing from a present record")
    m_all = [r[mk] for r in allrows if _num(r.get(mk))]
    ratio = [r["wall_s"] / r[mk] for r in rows if _num(r.get("wall_s")) and _num(r.get(mk)) and r[mk] > 0]
    out = (f"{len(w)} tours, measured wall {min(w) / 60:.0f}-{max(w) / 60:.0f} min per tour ({sum(w) / 3600:.1f} h in "
           f"all)")
    if m_all:
        out += (f"; D28 model {min(m_all) / 60:.0f}-{max(m_all) / 60:.0f} min per plan ({sum(m_all) / 3600:.1f} h for "
                f"the {len(m_all)} plans)")
    if ratio:
        out += f"; measured / model {min(ratio):.2f}-{max(ratio):.2f}"
    return out


def fill_mem_rule(rep: dict) -> str:
    need_records(rep)
    c = section(rep, "c_resources")
    rows = [r for r in c.get("per_trial") or [] if r.get("present")]
    missing = [r.get("id") for r in rows if not _num(r.get("peak_rss_mb"))]
    if missing:
        raise Unfillable(f"peak_rss_mb missing from {missing}: the value goes back to the user (open-decisions brief "
                         f"§2.10)")
    pk = c.get("peak_rss_mb_max")
    cand = c.get("memory_rule_candidates_gb") or {}
    p_gb, a = cand.get("P_gb"), cand.get("a")
    if not (_num(pk) and _num(p_gb) and _num(a)):
        raise Unfillable("c_resources.peak_rss_mb_max / memory_rule_candidates_gb.P_gb / .a missing")
    top = max(rows, key=lambda r: r["peak_rss_mb"])
    if abs(top["peak_rss_mb"] - pk) > 1e-9 or abs(pk / 1024.0 - p_gb) > 1e-9:
        raise Unfillable(f"inconsistent report: peak_rss_mb_max {pk}, per-record max {top['peak_rss_mb']}, P_gb {p_gb}")
    if abs(mem_rule_a(p_gb) - a) > 1e-9:
        raise Unfillable(f"candidate a = {a} differs from max(2.0, ceil(1.5 P / 0.5) x 0.5) = {mem_rule_a(p_gb)}")
    return (f"P = {p_gb:.3f} GB (largest `peak_rss_mb` {pk:.1f} MB, {top.get('id')}, /1024) → scored "
            f"`min_free_mem_gb` = {a:.1f} GB (D36 `c_resources.memory_rule_candidates_gb.a`; P-186 (2), P-188 MEM a)")


def fill_frozen_checks(rep: dict) -> str:
    b = section(rep, "b_kill_resume")
    fz = b.get("frozen_paths")
    if not isinstance(fz, dict):
        raise Unfillable("b_kill_resume.frozen_paths missing (no manifest?)")
    if fz.get("git_error"):
        raise Unfillable(f"git error in D36 section b: {fz['git_error']}")
    diffs = fz.get("diff_by_head")
    if not isinstance(diffs, dict):
        raise Unfillable("b_kill_resume.frozen_paths.diff_by_head missing")
    heads = {s.get("head") for s in b.get("starts") or [] if s.get("head")}
    parts = []
    for h, files in sorted(diffs.items()):
        role = "start head" if h in heads else "HEAD at report time"
        parts.append(f"`{_short(h)}` ({role}): " + ("empty" if not files else ", ".join(f"`{x}`" for x in files)))
    probs = fz.get("integrity_code_problems_now") or []
    refus = fz.get("refusals_in_logs") or []
    return (f"manifest commit `{_short(fz.get('manifest_commit'))}`, {fz.get('n_frozen_paths')} frozen paths; "
            f"independent git diff over them from the manifest commit: {'; '.join(parts)}; runner resume check: "
            f"{fz.get('runner_resume_check')}; `integrity.code_problems`: {'none' if not probs else probs}; "
            f"refusals in logs: {len(refus)}")


def fill_online_fires(rep: dict) -> str:
    need_records(rep)
    g = section(rep, "g_labels_turns_oracle")
    rows = [r for r in g.get("per_trial") or [] if r.get("fault") is None]
    if not rows:
        raise Unfillable("g_labels_turns_oracle has no clean record")
    retries = [r.get("retries") for r in rows]
    if not all(_num(x) for x in retries):
        raise Unfillable("retries missing from a clean record")
    turns = [t for r in rows for t in r.get("turns") or []]
    r2 = sum(t.get("R2_fired") is True for t in turns)
    jam = sum(bool(t.get("jam_stop")) for t in turns)
    stops = [r for r in rows if r.get("safe_stop")]
    reasons = [str((r["safe_stop"] or {}).get("reason") if isinstance(r["safe_stop"], dict) else r["safe_stop"])
               for r in stops]
    a7d = sum("A7d" in x for x in reasons)
    out = (f"over {len(rows)} clean tours: A2/I1 retries {int(sum(retries))} (in {sum(x > 0 for x in retries)} "
           f"tours); R2 fires {r2} and `jam_stop` {jam} over {len(turns)} turns; SAFE_STOP {len(stops)}")
    if stops:
        out += " (" + ", ".join(f"{r.get('id')}: {x}" for r, x in zip(stops, reasons)) + ")"
    out += f"; A7d drop stops {a7d} (SAFE_STOP reasons naming A7d; D36 section g)"
    return out


def fill_kill_resume(rep: dict) -> str:
    state, why = run_state(rep)
    if state is None:
        raise Unfillable("status.run_state missing")
    b = section(rep, "b_kill_resume")
    if not b.get("applicable", True):
        raise Unfillable("D36 section b not applicable (not a runner folder)")
    starts = b.get("starts") or []
    out = (f"run state {state}" + (f" ({why})" if why else "") + f"; {b.get('n_starts', len(starts))} start(s): "
           + ", ".join(f"k={s.get('k')} `{_short(s.get('head'))}` (present {s.get('n_present')})" for s in starts))
    inter = b.get("interrupted_trials") or []
    if inter:
        for it in inter:
            orph = it.get("orphans_of_this_key") or []
            out += (f"; interrupted trial {it.get('key')}: reconciled at start {it.get('reconciled_at_start')}, ledger "
                    f"SHA equals reconciled SHA {it.get('ledger_sha_equals_reconciled_sha')}, in the resume's present "
                    f"list {it.get('in_present_list_of_resume')}, re-run on resume {it.get('re_run_on_resume')}, "
                    f"orphans {len(orph)} (SHA equals record: "
                    f"{[o.get('sha_equals_record') for o in orph] if orph else 'n/a'})")
    else:
        out += "; no interrupted trial reconciled"
    out += (f"; orphans moved {b.get('orphans_moved_total', 0)}, workers stopped {b.get('workers_stopped_total', 0)}, "
            f"records without a ledger line {len(b.get('records_without_ledger_line') or [])}")
    chk = b.get("runner_checks_now")
    if isinstance(chk, dict):
        bad = {k: v for k, v in chk.items()
               if k != "plan_resume_if_resumed_now" and v not in ([], None)}
        out += f"; runner checks now: {'all empty' if not bad else bad}"
    return out


def fill_d31_rows(rep: dict) -> str:
    need_records(rep)
    f = section(rep, "f_d31_ledger")
    if f.get("applicable") is False:
        raise Unfillable("D36 section f not applicable")
    rows = f.get("rows_with_source") or []
    if not rows:
        raise Unfillable("f_d31_ledger.rows_with_source is empty")

    def one(r):
        w = r.get("wilson95") or [None, None]
        lo, hi = (w + [None, None])[:2] if isinstance(w, list) else (None, None)
        return (f"{r.get('skill')}/{r.get('sub')} ({r.get('scope')}): {r.get('k')}/{r.get('n')}, Wilson 95 % "
                f"[{_f(lo)}, {_f(hi)}]")
    out = "; ".join(one(r) for r in rows)
    out += f"; sequence rows: {len(f.get('sequence_rows_with_source') or [])}"
    if f.get("warnings"):
        out += f"; D36 warnings: {f['warnings']}"
    return out


FILLERS = {k: globals()[f"fill_{k}"] for k in FIELDS}


# ---------------------------------------------------------------------------------------------------------------------
# driver
# ---------------------------------------------------------------------------------------------------------------------
def fill_text(text: str, rep: dict, draft: bool = False) -> tuple[str, list[dict], list[dict]]:
    """Replace every fillable PILOT marker. Returns (new text, filled, unfilled); each list entry has key, line and
    value or reason. Markers without a key or with an unknown key are unfilled."""
    filled, unfilled, cache = [], [], {}

    def line_of(pos: int) -> int:
        return text.count("\n", 0, pos) + 1

    def sub(m: re.Match) -> str:
        if is_example(text, m.start()):
            return m.group(0)
        key = m.group("key")
        ln = line_of(m.start())
        if not key:
            unfilled.append({"key": None, "line": ln, "reason": "marker has no key"})
            return m.group(0)
        if key not in FILLERS:
            unfilled.append({"key": key, "line": ln, "reason": "unknown key (no mapping in FIELDS)"})
            return m.group(0)
        if key not in cache:
            try:
                cache[key] = ("ok", FILLERS[key](rep))
            except Unfillable as e:
                cache[key] = ("no", str(e))
            except Exception as e:  # noqa: BLE001  (a malformed report section must not stop the other keys)
                cache[key] = ("no", f"unexpected report shape: {type(e).__name__}: {e}")
        kind, val = cache[key]
        if kind == "no":
            unfilled.append({"key": key, "line": ln, "reason": val})
            return m.group(0)
        filled.append({"key": key, "line": ln, "value": val})
        return ("[DRAFT] " if draft else "") + val

    # any PILOT marker the key syntax does not match (e.g. a malformed one) is listed too
    for m in ANY_PILOT.finditer(text):
        if not MARKER.fullmatch(m.group(0)) and not is_example(text, m.start()):
            unfilled.append({"key": None, "line": line_of(m.start()), "reason": "malformed marker"})
    out = MARKER.sub(sub, text)
    unfilled.sort(key=lambda x: x["line"])
    return out, filled, unfilled


def is_example(text: str, pos: int) -> bool:
    """A marker written inside backticks (the candidate note's syntax examples) is documentation, not a placeholder."""
    return pos > 0 and text[pos - 1] == "`"


def stamp(text: str, report_path: str, rep: dict, draft: bool, n_unfilled: int) -> str:
    state, why = run_state(rep)
    gen = (rep.get("meta") or {}).get("generated_utc")
    note = (f"> **{'DRAFT fill, not for application' if draft else 'Filled'}** by `fill_rev3_pilot.py` from the D36 "
            f"report `{report_path}` (generated {gen}; run state {state}"
            + (f": {why}" if (draft and why) else "") + f"). PILOT markers left unfilled: {n_unfilled}."
            + (" Every filled value is prefixed [DRAFT]." if draft else ""))
    lines = text.split("\n", 1)
    if lines and lines[0].startswith("# "):
        return lines[0] + "\n\n" + note + "\n" + ("\n" + lines[1] if len(lines) > 1 else "")
    return note + "\n\n" + text


def check_out_path(out: Path, candidate: Path) -> None:
    o = out.resolve()
    if o == candidate.resolve():
        raise Refusal(f"refusing: the output {out} is the candidate itself")
    for d in PILOT_DIRS:
        if o.is_relative_to(d.resolve()):
            raise Refusal(f"refusing: the output {out} is inside {d}")
    if o.exists():
        raise Refusal(f"refusing: {out} exists (outputs are never overwritten)")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("report", help="D36 report JSON")
    ap.add_argument("--out", required=True, help="new output file (must not exist)")
    ap.add_argument("--candidate", default=str(CANDIDATE), help="candidate text (default: %(default)s)")
    ap.add_argument("--draft", action="store_true", help="fill an INCOMPLETE report too; the output is stamped DRAFT")
    ap.add_argument("--list-json", help="also write the filled / unfilled lists as JSON (must not exist)")
    a = ap.parse_args(argv)
    out, cand = Path(a.out), Path(a.candidate)
    try:
        check_out_path(out, cand)
        if a.list_json:
            check_out_path(Path(a.list_json), cand)
        rep = json.loads(Path(a.report).read_text(encoding="utf-8"))
        state, why = run_state(rep)
        if state != "COMPLETE" and not a.draft:
            raise Refusal(f"refusing: the report's run state is {state!r} ({why}); P-188 O-2 needs COMPLETE "
                          f"(use --draft for a stamped partial fill)")
        text = cand.read_text(encoding="utf-8")
        new, filled, unfilled = fill_text(text, rep, draft=a.draft)
        new = stamp(new, a.report, rep, a.draft, len(unfilled))
    except Refusal as e:
        print(e, file=sys.stderr)
        return 2
    with open(out, "x", encoding="utf-8", newline="\n") as fh:
        fh.write(new)
    sugg = suggested_fills(rep)
    if a.list_json:
        with open(a.list_json, "x", encoding="utf-8", newline="\n") as fh:
            json.dump({"report": a.report, "run_state": state, "draft": a.draft, "filled": filled,
                       "unfilled": unfilled, "suggested_fill": sugg}, fh, indent=1, ensure_ascii=False)
    print(f"wrote {out} ({'DRAFT, ' if a.draft else ''}run state {state}); filled {len(filled)}, unfilled "
          f"{len(unfilled)} PILOT marker(s)")
    for x in filled:
        print(f"  FILLED   line {x['line']:>5} {x['key']}: {x['value']}")
    for x in unfilled:
        print(f"  UNFILLED line {x['line']:>5} {x['key']}: {x['reason']}")
    for k, v in sugg.items():
        print(f"  SUGGESTED (hand-filled FILL marker, not written) {k}: {v}")
    return 0


def suggested_fills(rep: dict) -> dict:
    """Texts D36 offers for hand-filled FILL markers (printed and listed only; the candidate's FILL markers are never
    touched): c2c_d42_fires from section h (round-2 reports)."""
    h = rep.get("h_round2")
    if isinstance(h, dict) and isinstance(h.get("fill_c2c_d42_fires"), str):
        return {"c2c_d42_fires": h["fill_c2c_d42_fires"]}
    return {}


if __name__ == "__main__":
    sys.exit(main())
