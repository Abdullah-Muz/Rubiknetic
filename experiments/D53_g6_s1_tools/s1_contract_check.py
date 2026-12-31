"""D53 T-6: the adapter contract on ONE current-executor record (UNSCORED; DRAFT PROPOSAL; read-only; no MuJoCo).

``g6_adapter_contract.contract_report`` (D49) was only ever run on the six D10 records, which predate the D42
executor (``carry_logs`` missing; ``REAL_EXECUTOR_INTEGRATION.md`` §5). This script runs the contract on one record
written by the CURRENT executor - a G4 ``run.py`` record (after the G4 pilot) or the record of an approved dev-seed
tour - and adds what the D10 records could not show:

  C1 ``contract_report({tid: record})``: every executor field of the table present ("derivable"); no field outside
     the table (``unclassified_fields``: a new executor field must be classified first);
  C2 the D42 fields: ``carry_logs`` a dict keyed by op index, an entry for every executed carry op; ``online_rules``
     holds the registered D42 settings (``criteria.D42_ONLINE_RULES``, read-only from the frozen criteria) and
     ``retry_max_tour``; ``criteria.d42_record`` true;
  C3 the frozen criteria's own D42 consistency check ``criteria.d42_online_failures`` on the record (reported; a
     NOT_CHECKABLE finding about a D42 field is a problem, other findings are listed as information);
  C4 the mapping: the record's executor part through ``g6_exec.run_job`` (a replay executor; a synthetic g6 block,
     labelled so) and ``contract_report(..., g6=...)``: nothing the contract lists missing in the G6 record, no
     executor value changed, ``g6.execution_order`` derivable.
Exit 0 = the contract holds on this record; 1 = problems (listed); 2 = refused (input).

The record path may not contain ``pilot_r2`` unless ``--allow-pilot-r2`` is given (P-203: PR2 records are read only
after the PR2 report is final). Usage (WSL, worktree root, PYTHONPATH=src):
  python -B experiments/D53_g6_s1_tools/s1_contract_check.py --record PATH [--json OUT]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

import d53_common as C  # noqa: F401  (D49 on sys.path)
import d49_readonly as RO  # noqa: E402
import g6_adapter_contract as AC  # noqa: E402
import g6_exec as GX  # noqa: E402

from rubiknetic.g6 import record_order as RORD, seq_tour_adapter as STA  # noqa: E401,E402

LABEL = "UNSCORED D53 adapter contract check on one current-executor record (no simulation)"


class ReplayExecutor:
    """Returns the given executor record once (no simulation); the runner interface of g6_exec.run_job."""

    def __init__(self, rec: dict, retry: int):
        self.rec, self.retry, self._started = rec, retry, False

    def reset_phase(self):
        self._started = False

    def simulation_started(self):
        return self._started

    def teardown(self):
        pass

    def retry_max_tour(self):
        return self.retry

    @staticmethod
    def artifact_paths():
        return []

    def run_tour(self, view, guard_seeds):
        import numpy as np
        self._started = True
        return json.loads(json.dumps(self.rec)), {"trace": {"tr": np.zeros((1, 1))}}


def executor_part(rec: dict) -> dict:
    return {k: v for k, v in rec.items() if AC.SOURCE_OF.get(k) in ("executor", "legacy")}


def d42_problems(rec: dict, crit) -> tuple[list[str], list[str]]:
    """(problems C2 + C3, information)."""
    probs, info = [], []
    cl = rec.get("carry_logs")
    kinds = crit.op_kinds(rec)
    oc = rec.get("ops_completed") if isinstance(rec.get("ops_completed"), int) else 0
    ss = rec.get("safe_stop") if isinstance(rec.get("safe_stop"), dict) else None
    last = oc + (1 if ss and ss.get("op") == oc else 0)
    if not isinstance(cl, dict):
        probs.append("C2 carry_logs missing or not a dict (the D42 executor writes it; P-197 needs it on scored records)")
    else:
        bad = sorted(k for k in cl if not (isinstance(k, str) and k.isdigit()))
        if bad:
            probs.append(f"C2 carry_logs keys {bad[:5]} are not op indices")
        want = [str(i) for i in range(min(last, len(kinds))) if kinds[i] == "carry"]
        miss = [k for k in want if k not in cl]
        if miss:
            probs.append(f"C2 carry_logs has no entry for executed carry op(s) {miss}")
        extra = sorted(set(cl) - set(want), key=lambda x: (len(x), x))
        if extra:
            info.append(f"carry_logs entries for ops not counted as executed carries: {extra}")
    orl = rec.get("online_rules") if isinstance(rec.get("online_rules"), dict) else {}
    for k, v in crit.D42_ONLINE_RULES.items():
        got = orl.get(k)
        if (list(got) if isinstance(got, (list, tuple)) else got) != v:
            probs.append(f"C2 online_rules[{k}] = {got!r} != registered {v!r}")
    if orl.get("retry_max_tour") != GX.RETRY_MAX_TOUR_IN_FORCE:
        probs.append(f"C2 online_rules[retry_max_tour] = {orl.get('retry_max_tour')!r} != "
                     f"{GX.RETRY_MAX_TOUR_IN_FORCE} (C7)")
    if not crit.d42_record(rec):
        probs.append("C2 criteria.d42_record is false (not a D42-executor record)")
    for f in crit.d42_online_failures(rec):
        (probs if "NOT_CHECKABLE" in f else info).append(f"C3 {f}")
    return probs, info


def round4_problems(rec: dict, crit) -> list[str]:
    """C5: what the robot since round 4 writes (P-277). The angles themselves need the plan; the two scorers judge them."""
    probs = [f"C5 {x}" for x in STA.round4_field_problems(rec)]
    orl, aim, places = (rec.get(k) if isinstance(rec.get(k), dict) else {} for k in ("online_rules", "aim", "turn_places"))
    if orl.get("aim") != crit.AIM_NUMBERS_SHA256:
        probs.append(f"C5 online_rules[aim] = {orl.get('aim')!r} is not the registered SHA-256 of the fixed numbers")
    want = crit.aim_places(rec.get("ops") or [])
    if tuple(set(aim.get(k) or {}) for k in STA.AIM_FIELDS) != want:
        probs.append(f"C5 aim: angles at {sorted(aim.get('angles_deg') or {})}, none at {sorted(aim.get('not_aimed') or {})}; the plan's half turns ask for {[sorted(x) for x in want]}")
    miss = [t for t in rec.get("turn_logs") or {} if f"TURN_{t}" not in places]
    if miss:
        probs.append(f"C5 turn_places has no entry for the executed turn(s) {miss}")
    return probs


def mapping_report(rec: dict, tid: str = "rec") -> tuple[list[str], dict]:
    """C4: run_job on the executor part; contract_report with the mapped G6 record."""
    ex = executor_part(rec)
    with tempfile.TemporaryDirectory() as td:
        plan = Path(td) / "plan.json"
        plan.write_text("{}", encoding="utf-8")            # only its SHA-256 is checked by run_job's preflight
        block = {f: f"SYNTHETIC ({f})" for f, src, _ in AC.G6_BLOCK_FIELDS if src == "g6_spec"}
        j = {"exp": "T6", "tid": "t6_check", "seed": ex.get("seed"), "hold": ex.get("hold"), "scored": False,
             "draw_rule": None, "draw_seed": None, "r": 0, "scramble": None, "solution": None, "plan_spec": None,
             "plan_spec_sha256": None, "plan": ex.get("plan"), "plan_path": str(plan),
             "plan_sha256": hashlib.sha256(b"{}").hexdigest(), "commit": "t6+smoke", "head": "t6", "start_k": 1,
             "guard_seeds": None, "failure_reason_map": {}, "g6_block": block, "estimate": None,
             "seed_guard": "dev", "retry_max_tour": GX.RETRY_MAX_TOUR_IN_FORCE, "per_solve_wall_cap_h": 8.0,
             "load_retry_sleep_s": 0.0}
        _key, g6rec, _arr = GX.run_job(j, ReplayExecutor(ex, GX.RETRY_MAX_TOUR_IN_FORCE))
    rep = AC.contract_report({tid: rec}, {"t6_check": (tid, g6rec)})
    m = rep["g6_records"]["t6_check"]
    probs = []
    if g6rec.get("harness_exception"):
        probs.append(f"C4 run_job turned the record into a harness exception: {g6rec.get('harness_exception')}")
    # array_files is written by G4 write_trial_files after run_job (FILES_FIELDS), so run_job alone cannot carry it
    miss = [f for f in m["missing_in_g6_record"] if f not in {f for f, _ in AC.FILES_FIELDS}]
    if miss:
        probs.append(f"C4 fields missing in the mapped G6 record: {miss}")
    if m["executor_values_changed"]:
        probs.append(f"C4 executor values changed by the mapping: {m['executor_values_changed']}")
    try:
        order = RORD.execution_order(ex)
        if (g6rec.get("g6") or {}).get(RORD.ORDER_KEY) != order:
            probs.append("C4 g6.execution_order differs from record_order.execution_order(record)")
    except Exception as e:  # noqa: BLE001
        probs.append(f"C4 execution order not derivable: {type(e).__name__}: {e}")
    return probs, m


def check_record(rec: dict, tid: str = "rec") -> dict:
    crit = RO.criteria()
    rep = AC.contract_report({tid: rec})
    probs = []
    if rep["unclassified_fields"]:
        probs.append(f"C1 fields outside the contract table (classify them first): {rep['unclassified_fields']}")
    nd = rep["needed_but_not_derivable_from_executor"]
    if nd:
        probs.append(f"C1 executor fields the G6 checks need, absent from the record: {nd}")
    missing_any = sorted(f for f, row in rep["fields"].items() if row["source"] == "executor"
                         and row["status"] != "derivable")
    if missing_any:
        probs.append(f"C1 executor fields absent: {missing_any}")
    p2, info = d42_problems(rec, crit)
    p4, mapped = mapping_report(rec, tid)
    probs += p2 + round4_problems(rec, crit) + p4
    return {"label": LABEL, "ok": not probs, "problems": probs, "information": info,
            "by_status": rep["by_status"], "mapped": mapped, "n_fields": len(rec)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=LABEL)
    ap.add_argument("--record", type=Path, required=True)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--allow-pilot-r2", action="store_true", help="only after the PR2 report is final (P-203)")
    a = ap.parse_args(argv)
    if "pilot_r2" in a.record.as_posix() and not a.allow_pilot_r2:
        print("refused: a pilot_r2 record (pass --allow-pilot-r2 only after the PR2 report is final, P-203)",
              file=sys.stderr)
        return 2
    if a.json is not None and a.json.exists():
        print(f"refused: {a.json} exists", file=sys.stderr)
        return 2
    try:
        raw = a.record.read_bytes()
        rec = json.loads(raw)
    except (OSError, ValueError) as e:
        print(f"refused: record unreadable: {e}", file=sys.stderr)
        return 2
    rep = check_record(rec, a.record.stem)
    rep["record"] = {"path": os.fspath(a.record), "sha256": hashlib.sha256(raw).hexdigest()}
    text = json.dumps(rep, indent=1, default=str)
    if a.json is not None:
        with open(a.json, "x", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(text)
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
