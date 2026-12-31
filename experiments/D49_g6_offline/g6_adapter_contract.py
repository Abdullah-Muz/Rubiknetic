"""D49: the field contract between the frozen G4 executor and a G6 record (UNSCORED; DRAFT PROPOSAL; not in force).

What a G6 record is made of, field by field, and where each field comes from when ``g6_exec.py`` calls the frozen G4
executor (``experiments/D28_g4_planner/seq_tour.py``: ``scored_tour``) after the G4 freeze. No frozen file is edited
or imported here; nothing is simulated. Design text: ``REAL_EXECUTOR_INTEGRATION.md``.

Sources (``FACT`` = code cited; read with ``git show main:<path>`` on 2026-12-19, identical to this branch's copies):
  executor      the dict ``seq_tour.run`` builds and ``scored_tour`` returns (seq_tour.py 293-307, 310-314, 1111-1214;
                ``_trace`` / ``_signals`` are popped into the arrays by ``split_arrays``, 1231-1240)
  runner        written by ``g6_exec.run_job`` with the SAME names and meaning as G4 ``run.py`` ``metadata()`` /
                ``run_job()`` (run.py 532-589): runner metadata, host fields, ``failure_reason`` (setdefault)
  files         ``array_files``, written by G4 ``write_trial_files`` (run.py 684-710), called read-only
  exception     ``harness_exception`` / ``fail_reasons`` of G4 ``exception_record`` (run.py 540-543)
  g6_spec       the ``g6`` block fields ``g6_exec.record_block`` copies from the hashed plan spec / trial entry
  g6_runner     the ``g6`` block fields ``g6_exec.run_job`` adds from the G6 config
  g6_derived    the ``g6`` block fields ``g6_exec.run_job`` computes from the executor record (``execution_order``,
                review IR-11; ``retry_budget.record`` from ``online_rules.retry_max_tour``; ``over_per_solve_wall_cap``
                from ``wall_s``)
  legacy        read by the G4 criteria but written by no part of the scored path (``harness_error``: seq_tour
                ``main()`` only, 1299; ``aborted``: no writer found in seq_tour, run.py or D26) -- absent is correct

``contract_report`` runs this mapping over committed records (tests: the six D10 records, read-only) and reports
which G6 record fields are derivable from them.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# ------------------------------------------------------------------------------------------------- the field table
# (field, source, needed_by): needed_by names the G6 consumers that READ the field ("" = written and compared by R10
# only). Top-level fields; the g6 block's fields are in G6_BLOCK_FIELDS.
EXECUTOR_FIELDS = (
    ("seed", "integrity binding (R3), verdict trial binding"),
    ("hold", "integrity binding (R3), hold parity (R7)"),
    ("t0", "criteria 5.1 pre-t0 / start-contacts (both scorers)"),
    ("void", "both scorers (void start)"),
    ("stop_after", "criteria 5.1 ops-recorded (whole plan)"),
    ("signals_thresholds", "criteria 8 thresholds"),
    ("plan_meta", ""),
    ("rezero", ""), ("recentre", ""), ("fuse", ""),
    ("plan", "integrity binding (plan path)"),
    ("moves", "g6_tour 5.4 sequence (= meta.moves = the G6 solution, g6_compile)"),
    ("ops", "integrity binding (= hashed plan ops), per-op attribution, both scorers"),
    ("stop_mode", ""),
    ("fault", "integrity binding (must be None), 5.1 harness"),
    ("online_rules", "criteria 8 thresholds; g6 retry_budget.record; the adapter (since round 4: A7d_fingers, aim)"),
    ("aim", "criteria 8 thresholds, 8 aim (both scorers); the adapter (since round 4, P-277)"),
    ("model_audit", "criteria 5.1 model-audit, H3"),
    ("t0_solved", "criteria 5.1 t0-solved, recolouring (start home)"),
    ("t0_observed_state", "criteria 5.1 t0-solved, recolouring"),
    ("B_start_posture_minus_plan_rad", ""),
    ("safe_stop", "5.4 safe-stop, per-op attribution, G6 reasons"),
    ("missed_detections", "5.4 missed-detections"),
    ("carry_logs", "criteria 8 thresholds D42 rules (scored records must carry it, P-197)"),
    ("cinA_t0_minus_plan_nominal_mm", ""),
    ("ops_completed", "5.4 ops-completed, per-op exposure"),
    ("retries", "criteria 5.3 retries"),
    ("A7d_log", "criteria 5.3 A7d-drop / 8 thresholds, hidden-reset (t_sep monotonic)"),
    ("state_label", ""),
    ("handoffs_completed", "5.4 ops-completed, 5.3 A7d"),
    ("handoff_logs", "criteria 5.3 retries / A7d (ordered: g6.execution_order)"),
    ("stages", "hidden-reset (times monotonic)"),
    ("phases", "5.3 support / contacts, hidden-reset, per-op attribution (ordered: g6.execution_order)"),
    ("phase_end_core_pose", "5.3 handoff-pose (D8), hidden-reset (ordered: g6.execution_order)"),
    ("turn_logs", "5.2 per turn, state chain, recolouring, H3 (ordered: g6.execution_order)"),
    ("turn_places", "the adapter (present since round 4, P-277; audit, no criterion reads it)"),
    ("state_matches_expected", "5.4 final-state"),
    ("online_decisions", "criteria 8 thresholds, 5.3 A7d"),
    ("first_unsupported_t", "criteria 5.3 support"),
    ("unsupported_steps_total", "criteria 5.3 support"),
    ("state_valid_after", "5.4 final-state"),
    ("state_unchanged", ""),
    ("magnets", "criteria 5.1 magnets, hidden-reset (sim_steps)"),
    ("audit_violations", "criteria 5.1 edit-audit, H3"),
    ("residual_end_max_deg", "5.4 residual-end"),
    ("sim_time_s", "criteria 5.1 magnets (steps = sim_time / dt)"),
    ("numerical_failures", "criteria 5.1 numerical"),
    ("final_observed_state", "5.4 final-state, recolouring, H3"),
)
RUNNER_FIELDS = (
    ("experiment", "integrity record_problems"), ("trial_id", "integrity record_problems, verdict tid"),
    ("spec", "integrity record_problems"), ("scored", "integrity record_problems, criteria D42 rule"),
    ("smoke", "integrity record_problems"), ("manifest_commit", "integrity record_problems"),
    ("start_head", "integrity record_problems"), ("start_k", "integrity record_problems, BEGUN binding"),
    ("draw_seed", "integrity record_problems"), ("replacement_r", "integrity record_problems"),
    ("plan_sha256", "integrity record_problems"), ("runner", ""),
    ("failure_reason", "integrity record_problems (present)"),
    ("loadavg_start", "integrity record_problems (present)"), ("free_mem_gb_start", "integrity record_problems (present)"),
    ("peak_rss_mb", "integrity record_problems (present)"), ("load_retries", "integrity record_problems (present)"),
    ("wall_s", "compute cap, per-solve wall-cap flag"), ("mem_wait", "integrity record_problems (scored: present)"),
)
FILES_FIELDS = (("array_files", "integrity array_problems, R10 array comparison"),)
EXCEPTION_FIELDS = (("harness_exception", "both scorers 5.1 harness, binding exemption"), ("fail_reasons", ""))
LEGACY_FIELDS = (("harness_error", "criteria 5.1 harness (seq_tour main() only)"),
                 ("aborted", "criteria 5.1 harness (no writer in the scored path)"))
G6_BLOCK_FIELDS = (
    ("schema", "g6_spec", ""), ("label", "g6_spec", ""),
    ("trial_seed", "g6_spec", "binding, draw rule recomputation"), ("r", "g6_spec", "binding, draw rule"),
    ("draw_rule", "g6_spec", "binding, 5.4 scramble, stage key"), ("draw_seed", "g6_spec", "binding, 5.4 scramble"),
    ("scramble", "g6_spec", "binding (every field, RS-1), 5.4 scramble, recolouring"),
    ("solution", "g6_spec", "binding, 5.4 sequence"), ("recolouring", "g6_spec", "5.4 scramble / final-state"),
    ("solver", "g6_spec", ""), ("plan_spec", "g6_spec", "binding"), ("plan_spec_sha256", "g6_spec", "binding"),
    ("plan", "g6_spec", "binding"), ("plan_sha256", "g6_spec", "binding"),
    ("seed_guard", "g6_runner", ""), ("estimate", "g6_runner", ""), ("per_solve_wall_cap_h", "g6_runner", ""),
    ("retry_budget", "g6_derived", "C7 check (config vs record)"),
    ("over_per_solve_wall_cap", "g6_derived", "runner log; R10 host field"),
    ("execution_order", "g6_derived", "every order-dependent check (review IR-11)"),
)
SOURCE_OF = {**{f: "executor" for f, _ in EXECUTOR_FIELDS}, **{f: "runner" for f, _ in RUNNER_FIELDS},
             **{f: "files" for f, _ in FILES_FIELDS}, **{f: "exception" for f, _ in EXCEPTION_FIELDS},
             **{f: "legacy" for f, _ in LEGACY_FIELDS}, "g6": "g6 block"}

# Fields absent from the D10 records, with the reason (FACT, cited); a test fails if the D10 records ever disagree.
KNOWN_ABSENT_IN_D10 = {
    "carry_logs": "D10 ran at e3fa63b, before the D42 executor (P-193..P-195) added carry_logs; criteria judge such "
                  "smoke records as before D42 (criteria.d42_online_failures); a SCORED record without it fails "
                  "(P-197 (1)). The current seq_tour writes it.",
    "aim": "D10 flew before arm A aimed (P-277, round 4); criteria exempts that round by name, G6 never does.",
    "turn_places": "D10 flew before round 4 (P-277).",
    "mem_wait": "D10 records were written at e3fa63b without mem_wait (integrity.record_problems accepts that in smoke "
                "mode only); g6_exec.run_job always writes it.",
}
CAMERA_FIELD = "start_failed"      # written by the G6 runner when a camera start failed (draft v3.1 §3.2), never by an executor; not in the dated report
NOT_IN_EXECUTOR_RECORDS = ("harness_exception", "fail_reasons", "harness_error", "aborted")   # exception / legacy


def all_fields() -> dict:
    return dict(SOURCE_OF)


# ------------------------------------------------------------------------------------------------------- the report
def _d10_parts(rec: dict) -> tuple[dict, dict]:
    """(executor part, G4-runner part) of a committed G4 run.py record."""
    ex = {k: v for k, v in rec.items() if SOURCE_OF.get(k) in ("executor", "legacy")}
    rn = {k: v for k, v in rec.items() if SOURCE_OF.get(k) in ("runner", "files", "exception")}
    return ex, rn


def contract_report(d10: dict, g6: dict | None = None) -> dict:
    """``d10``: {tid: committed G4 record}; ``g6``: {G6 tid: (D10 tid, the G6 record g6_exec.run_job wrote from that
    D10 record's executor part)} (optional). Per G6 field: where it comes from and whether the committed records provide it."""
    unclassified = sorted({k for r in d10.values() for k in r} - set(SOURCE_OF))
    rows = {}

    def present(field):
        return [t for t, r in d10.items() if field in r]

    for f, need in EXECUTOR_FIELDS:
        p = present(f)
        status = "derivable" if len(p) == len(d10) else ("missing" if not p else "partial")
        rows[f] = {"source": "executor", "needed_by": need, "status": status, "present_in": len(p)}
        if f in KNOWN_ABSENT_IN_D10 and status != "derivable":
            rows[f]["reason"] = KNOWN_ABSENT_IN_D10[f]
    for f, need in RUNNER_FIELDS + FILES_FIELDS:
        p = present(f)
        rows[f] = {"source": SOURCE_OF[f], "needed_by": need, "present_in": len(p),
                   "status": "runner_writes" + ("" if len(p) == len(d10) else " (absent in the committed records)")}
        if f in KNOWN_ABSENT_IN_D10 and len(p) != len(d10):
            rows[f]["reason"] = KNOWN_ABSENT_IN_D10[f]
    for f, need in EXCEPTION_FIELDS + LEGACY_FIELDS:
        rows[f] = {"source": SOURCE_OF[f], "needed_by": need, "present_in": len(present(f)),
                   "status": "only_on_exception" if SOURCE_OF[f] == "exception" else "legacy_read_only"}
    for f, src, need in G6_BLOCK_FIELDS:
        st = {"g6_spec": "runner_supplied_from_plan_spec", "g6_runner": "runner_supplied_from_config",
              "g6_derived": "derivable_from_executor_record"}[src]
        rows[f"g6.{f}"] = {"source": src, "needed_by": need, "status": st, "present_in": 0}
    mapped = {}
    if g6 is not None:
        for t, (src_tid, r) in g6.items():
            g = r.get("g6") if isinstance(r.get("g6"), dict) else {}
            miss = [f for f, row in rows.items() if row["status"] in ("derivable",) and f not in r]
            miss += [f for f, src, _ in G6_BLOCK_FIELDS if f not in g]
            miss += [f for f, _ in RUNNER_FIELDS + FILES_FIELDS if f not in r]
            src = d10.get(src_tid) or {}
            ex, _rn = _d10_parts(src)
            changed = sorted(k for k in ex if k not in ("seed", "hold", "plan") and k in r
                             and json.dumps(r[k], sort_keys=True) != json.dumps(ex[k], sort_keys=True))
            mapped[t] = {"missing_in_g6_record": sorted(miss), "executor_values_changed": changed}
    by = {}
    for f, row in rows.items():
        by.setdefault(row["status"], []).append(f)
    return {"label": "UNSCORED D49 adapter field contract over committed records (no simulation)",
            "n_records": len(d10), "unclassified_fields": unclassified, "fields": rows,
            "by_status": {k: sorted(v) for k, v in sorted(by.items())},
            "needed_but_not_derivable_from_executor": sorted(
                f for f, row in rows.items() if row["source"] == "executor" and row["needed_by"]
                and row["status"] != "derivable"),
            "g6_records": mapped}


def main(argv=None) -> int:
    """Writes the report over the six fixture tours (made from committed records of round 4) to stdout."""
    sys.path.insert(0, str(HERE))
    import g6_fake_executor as F
    d10 = {t: F.fixture_record(t) for t in F.D10_TIDS}
    print(json.dumps(contract_report(d10), indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
