"""Writes the trial list of the P-188 D-3 fault smoke tours (UNSCORED; smoke mode of run.py; round 4 version, 2026-12-30).

P-188 D-3 a: one fault-kind smoke tour each through `run.py smoke` at the code to be frozen, seeds 28135 TF1,
28137 TF2, 28139 TF3, 28141 TF4, 28143 TF5 (the c1 seeds of the fault pilot, in seq_tour.SEEDS_OK), plans recompiled
with the final allowed set, then `verdict.py --mode smoke`. This script needs the compiled plans: the fault op is a
property of each plan (P-183 D7), so it runs AFTER compile_plans.sh. Same format and construction as
pilot_r2/make_trials.py, with these differences:

- the seeds and their faults are fixed (FAULT_BY_SEED, P-188 D-3 a); no other seed is accepted;
- hold c1 for every tour (P-188 D-3 a; the scored list has c1 only since P-211 (a));
- fault_op = scored_list.first_eligible_fault_op(scored_list.plan_kinds(...), fault), the D7 rule the registered list
  uses (R6; the same function criteria.first_eligible_fault_op applies to records); a plan with no eligible op is
  refused (no replacement rule is decided for D-3; a `--replace` needs the user's decision);
- the seeds were simulated before (fault pilot), so pilot_r2's used-seed refusal does not apply; P-188 D-3 a chose
  them on purpose (README "Seeds");
- beside trials.json it writes two sidecar files (the trial dicts are closed, run.TRIAL_FIELDS):
    compile_provenance.json  R10-format entries {"<exp>/<tid>": {compiler_commit, allowed_set, args}} (P-192 NR2;
                             format checked with scored_list.provenance_entry_problems; R10 itself binds scored lists
                             only, this is a record for review)
    plan_summary.json        per trial: op kinds, first turn, fault op, the faulted op (A grasp id and whether it is
                             an E_z release for b_receive faults), ops the tour is expected to run, arm A's aimed
                             receives with their angles and which of them are flown before the planned stop, and the
                             hours expected from round 4's mean seconds per operation
- the document is checked by run.load_trials (scramble, plan binding, meta, seed ranges, fault-op kind, P-181).

Usage (WSL, repo root; after compile_plans.sh and pilot_r2/check_plans.py):
  python -B experiments/E9_scored_g4/fault_smoke_d3/make_trials.py
  (compile_plans.sh calls it; defaults: --plans experiments/D28_g4_planner/results/compiled/smoke_d3,
   --summary-json experiments/D28_g4_planner/results/compile_smoke_d3_k8x568.json,
   --compiler-commit-file experiments/E9_scored_g4/fault_smoke_d3/compiler_commit.txt, outputs in this folder)
Exit 0 written, 1 refused by this script, 2 refused by run.load_trials.
Imports: the standard library, run.py (stdlib at import; rubiknetic.cube_logic for the scramble) and scored_list.py.
No MuJoCo, no compiler, no controller import.
"""
from __future__ import annotations

import argparse
import ast
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
import run as R  # noqa: E402
import scored_list as SL  # noqa: E402


def _round4():
    """pilot_r4/round_list.py: checksums of plans and the judge's own reckoning of the angles (aim_check.py)."""
    spec = importlib.util.spec_from_file_location("d3_round_list_of_round4", HERE.parent / "pilot_r4" / "round_list.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


AIMS = _round4()

SEQ_TOUR = REPO / "experiments" / "D28_g4_planner" / "seq_tour.py"
PLANS_DEFAULT = REPO / "experiments" / "D28_g4_planner" / "results" / "compiled" / "smoke_d3"
SUMMARY_DEFAULT = REPO / "experiments" / "D28_g4_planner" / "results" / "compile_smoke_d3_k8x568.json"
COMMIT_FILE_DEFAULT = HERE / "compiler_commit.txt"
FAULT_BY_SEED = {28135: "TF1", 28137: "TF2", 28139: "TF3", 28141: "TF4", 28143: "TF5"}   # P-188 D-3 a
HOLD = "c1"                                                                               # P-188 D-3 a
EXP = "D3F"                                                                               # runbook step 9 (2)
ALLOWED_TAG = "k8-x568-sg10"         # the round-2 pilot's tag (pilot_r2 README; check_plans.py default)
CONFIG = {"min_free_mem_gb": 2.0,    # P-193 (scored value, six-move tours)
          "min_free_disk_gb": 5.0,   # P-189
          "void_policy": "fail",     # P-183 D5
          "failure_reason_map": {"harness_exception": "OTHER", "void_start": "OTHER"},   # P-187 #8 a
          "workers": 1}              # one tour at a time (runbook step 9 (3))
SKIP_REASONS = ("not_plannable", "compile_failure", "no_eligible_fault_op")   # draft §3.3 vocabulary (scored_list R7)
WALL_S = {"b_receive": 194, "a_receive": 334, "turn": 338, "carry": 115}      # round 4: mean seconds of computing per
WALL_START_S = 160                                                            # operation, and before and after them


class Stop(Exception):
    """A refusal of this script (exit 1)."""


def seeds_ok(src: Path = SEQ_TOUR) -> tuple:
    """seq_tour.SEEDS_OK, read from the source (a literal tuple), without importing the controller."""
    for node in ast.parse(src.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "SEEDS_OK" for t in node.targets):
            return tuple(tuple(r) for r in ast.literal_eval(node.value))
    raise Stop(f"SEEDS_OK not found in {src}")


def seq_tour_faults(src: Path = SEQ_TOUR) -> dict:
    """seq_tour.FAULTS (fault id -> op kind), read from the source."""
    for node in ast.parse(src.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "FAULTS" for t in node.targets):
            return dict(ast.literal_eval(node.value))
    raise Stop(f"FAULTS not found in {src}")


def ranges(seeds: list[int]) -> list[list[int]]:
    rs: list[list[int]] = []
    for s in sorted(seeds):
        if rs and s == rs[-1][1] + 1:
            rs[-1][1] = s
        else:
            rs.append([s, s])
    return rs


def parse_replace(text: str | None) -> dict:
    """'28139=1:no_eligible_fault_op' -> {28139: (1, 'no_eligible_fault_op')}: draws r' < r of that seed were skipped
    for that reason (draft §3.3 (3)). D-3 has no decided replacement rule: use only after the user decides."""
    out = {}
    for part in (text or "").split(","):
        part = part.strip()
        if not part:
            continue
        try:
            s, rest = part.split("=", 1)
            r, reason = rest.split(":", 1)
            s, r = int(s), int(r)
        except ValueError:
            raise Stop(f"bad --replace entry {part!r} (SEED=R:REASON)") from None
        if reason not in SKIP_REASONS or r < 1:
            raise Stop(f"bad --replace entry {part!r} (r >= 1, reason in {SKIP_REASONS})")
        out[s] = (r, reason)
    return out


def draw_of(seed: int, r: int = 0) -> int:
    return seed + R.DRAW_OFFSET + R.DRAW_STEP * r


def plan_rel(plans: Path, repo: Path, draw: int) -> str:
    return f"{plans.resolve().relative_to(repo.resolve()).as_posix()}/seq_{draw}.json"


def summarize(plan: dict, fault: str, fault_op: int) -> dict:
    """What the tour is expected to run (for the time estimate and the README's expectations; not a criterion)."""
    ops = plan["ops"]
    kinds = [o.get("op") for o in ops]
    n_run = len(ops) if fault == "TF1" else fault_op + 1          # TF2-TF5 stop at the faulted op (SAFE_STOP)
    part = kinds[:n_run]
    n_ho = sum(k in ("b_receive", "a_receive") for k in part)
    receives = [i for i, k in enumerate(kinds) if k in ("b_receive", "a_receive")]
    aimed = AIMS.aims.expected(plan)
    n_carry = sum(k == "carry" for k in part)
    n_turn = sum(k == "turn" for k in part)
    a_gid = ops[fault_op].get("A_gid")
    # E_z release (pilot_r2/check_plans.py's static rule): a b_receive whose A grasp is n+z (A from above)
    e_z = (isinstance(a_gid, str) and ":n+z:" in a_gid) if kinds[fault_op] == "b_receive" else None
    return {"n_ops": len(ops), "op_kinds": kinds, "first_turn": kinds.index("turn"), "fault_op": fault_op,
            "fault_op_kind": kinds[fault_op], "fault_op_A_gid": a_gid, "fault_op_is_e_z_release": e_z,
            "ops_expected_to_run": n_run, "handoffs_expected": n_ho, "carries_expected": n_carry,
            "turns_expected": n_turn,
            "aimed_receives_deg": aimed, "aimed_receives_flown": [k for k in aimed if receives[int(k) - 1] < n_run],
            "wall_model_h": round((WALL_START_S + sum(WALL_S[k] for k in part)) / 3600, 2),
            "plan_handoffs_total": sum(k in ("b_receive", "a_receive") for k in kinds),
            "plan_turns_total": kinds.count("turn")}


def build(plans: Path, repo: Path = REPO, replace: dict | None = None, compile_summary: dict | None = None,
          compiler_commit: str | None = None) -> tuple[dict, dict, dict]:
    """(trials document, provenance sidecar, plan summary). Raises Stop on any problem this script checks."""
    replace = replace or {}
    if set(replace) - set(FAULT_BY_SEED):
        raise Stop(f"--replace names seeds outside D-3: {sorted(set(replace) - set(FAULT_BY_SEED))}")
    trials, skipped, prov, summ, metas = [], [], {}, {}, []
    for s in sorted(FAULT_BY_SEED):
        fault = FAULT_BY_SEED[s]
        r, reason = replace.get(s, (0, None))
        skipped += [{"seed": s, "r": k, "reason": reason, "draw_seed": draw_of(s, k)} for k in range(r)]
        d = draw_of(s, r)
        rel = plan_rel(plans, repo, d)
        full = repo / rel
        if not full.is_file():
            raise Stop(f"plan missing: {rel} (run compile_plans.sh first)")
        plan = json.loads(full.read_bytes())
        if plan.get("fail") is not None or not plan.get("ops"):
            raise Stop(f"{rel}: the plan failed or is empty ({plan.get('fail')}); D-3 has no replacement rule: back "
                       f"to the user (runbook step 9 (1))")
        kinds, why = SL.plan_kinds(repo, rel)
        if kinds is None:
            raise Stop(why)
        fo = SL.first_eligible_fault_op(kinds, fault)
        if fo is None:
            raise Stop(f"{rel}: no {SL.FAULT_OP_KIND[fault]} op after the first turn (P-183 D7): a "
                       f"no_eligible_fault_op draw; D-3 has no replacement rule: back to the user")
        meta = plan.get("meta") or {}
        metas.append((meta.get("allowed"), meta.get("note"), plan.get("carry_stand_gate_mm")))
        tid = f"s{s}"
        trials.append({"exp": EXP, "tid": tid, "seed": s, "hold": HOLD, "sequence": R.scramble_string(d),
                       "plan": rel, "fault": fault, "fault_op": fo, "scored": False, "draw_seed": d, "r": r})
        summ[f"{EXP}/{tid}"] = {"seed": s, "draw_seed": d, "fault": fault, "hold": HOLD, **summarize(plan, fault, fo)}
    if len(set(metas)) != 1:
        raise Stop(f"the plans do not share one (meta.allowed, meta.note, carry_stand_gate_mm): {sorted(set(metas))}")
    allowed, note, gate = metas[0]
    if allowed != ALLOWED_TAG:
        raise Stop(f"meta.allowed {allowed!r} != {ALLOWED_TAG!r} (compile with --allowed-tag {ALLOWED_TAG})")
    if gate != SL.COMPILE_ARGS["carry_stand_gate_mm"]:
        raise Stop(f"carry_stand_gate_mm {gate!r} != {SL.COMPILE_ARGS['carry_stand_gate_mm']} (P-188 G-1 c)")
    cfg = {k: CONFIG[k] for k in ("min_free_mem_gb", "min_free_disk_gb", "void_policy", "failure_reason_map")}
    cfg["seed_ranges"] = ranges(list(FAULT_BY_SEED))
    cfg["workers"] = CONFIG["workers"]
    doc = {"mode": "smoke", "config": cfg, "skipped_draws": skipped, "trials": trials}
    if compile_summary is not None:
        m = compile_summary.get("meta") or {}
        got = {"k": m.get("k"), "exclude_ranks": m.get("exclude_ranks"), "length": m.get("length"),
               "allowed_tag": m.get("allowed_tag"), "note": m.get("note")}
        want = {"k": SL.COMPILE_ARGS["k"], "exclude_ranks": SL.COMPILE_ARGS["exclude_ranks"],
                "length": SL.COMPILE_ARGS["length"], "allowed_tag": allowed, "note": note}
        if got != want:
            raise Stop(f"compile summary meta {got} != the registered args / plan meta {want}")
        draws = sorted(t["draw_seed"] for t in trials)
        if not set(draws) <= set(m.get("seeds") or []):
            raise Stop(f"compile summary seeds {m.get('seeds')} do not include the trial draws {draws}")
    args = dict(SL.COMPILE_ARGS, allowed_tag=allowed, note=note)
    for t in trials:
        key = f"{t['exp']}/{t['tid']}"
        prov[key] = {"compiler_commit": compiler_commit, "allowed_set": SL.ALLOWED_SET_LABEL, "args": dict(args)}
        if compiler_commit is not None:
            p = SL.provenance_entry_problems(prov[key], SL.current_rules()["compile_provenance"], key)
            if p:
                raise Stop("; ".join(p))
    return doc, prov, summ


def guards(seeds_ok_ranges: tuple, faults_src: dict) -> None:
    """The fixed seeds must pass seq_tour's guard, and the fault kinds must agree across the copies the run uses."""
    bad = [s for s in FAULT_BY_SEED if not any(lo <= s <= hi for lo, hi in seeds_ok_ranges)]
    if bad:
        raise Stop(f"seeds outside seq_tour.SEEDS_OK {seeds_ok_ranges}: {bad} (a smoke worker would assert)")
    copies = {"run": R.FAULT_OP_KIND, "scored_list": SL.FAULT_OP_KIND, "seq_tour": faults_src}
    if len({json.dumps(v, sort_keys=True) for v in copies.values()}) != 1:
        raise Stop(f"FAULT_OP_KIND copies differ: {copies}")
    if HOLD not in R.HOLDS:
        raise Stop(f"hold {HOLD} not in run.HOLDS {R.HOLDS}")


def _write(path: Path, obj, force: bool) -> None:
    if path.exists() and not force:
        raise Stop(f"{path} exists (use --force to overwrite an uncommitted draft)")
    path.write_text(json.dumps(obj, indent=1) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plans", type=Path, default=PLANS_DEFAULT, help="compiled plan folder, inside the repository")
    ap.add_argument("--summary-json", type=Path, default=SUMMARY_DEFAULT, help="compile_batch --out of the compile")
    ap.add_argument("--compiler-commit-file", type=Path, default=COMMIT_FILE_DEFAULT)
    ap.add_argument("--out-dir", type=Path, default=HERE, help="where trials.json and the sidecars go")
    ap.add_argument("--replace", default=None, help="SEED=R:REASON (only after a user decision; none is decided)")
    ap.add_argument("--force", action="store_true", help="overwrite existing outputs (uncommitted drafts only)")
    a = ap.parse_args(argv)
    try:
        guards(seeds_ok(), seq_tour_faults())
        plans = a.plans if a.plans.is_absolute() else Path.cwd() / a.plans
        summary = json.loads(a.summary_json.read_text(encoding="utf-8")) if a.summary_json.is_file() else None
        if summary is None:
            raise Stop(f"compile summary {a.summary_json} missing (compile_plans.sh writes it)")
        cc = a.compiler_commit_file.read_text(encoding="utf-8").split()[0] if a.compiler_commit_file.is_file() else None
        if cc is None:
            raise Stop(f"{a.compiler_commit_file} missing (compile_plans.sh writes it)")
        doc, prov, summ = build(plans, REPO, parse_replace(a.replace), summary, cc)
        R.load_trials(doc, plan_root=REPO)                     # raises Refusal on any problem
        out_dir = (a.out_dir if a.out_dir.is_absolute() else Path.cwd() / a.out_dir).resolve()
        if out_dir.is_relative_to((HERE.parent / "pilot_d10").resolve()) or \
                any(out_dir.is_relative_to((HERE.parent / f"pilot_r{n}").resolve()) for n in (2, 3, 4)):
            raise Stop(f"refusing to write into {out_dir}")
        out_dir.mkdir(parents=True, exist_ok=True)
        _write(out_dir / "trials.json", doc, a.force)
        _write(out_dir / "compile_provenance.json", {"note": "P-188 D-3 smoke plans; R10 format (P-192 NR2); "
                                                     "record only, R10 binds scored lists", "entries": prov}, a.force)
        _write(out_dir / "plan_summary.json", {"note": "static plan content; hours from round 4's mean seconds "
                                               "per operation; UNSCORED", "per_trial": summ,
                                               "wall_model_h_total": round(sum(v["wall_model_h"]
                                                                               for v in summ.values()), 2)}, a.force)
    except Stop as e:
        print(f"REFUSED (make_trials): {e}", file=sys.stderr)
        return 1
    except R.Refusal as e:
        print(f"REFUSED (run.load_trials): {e}", file=sys.stderr)
        return 2
    for k, v in summ.items():
        print(k, v["fault"], "fault_op", v["fault_op"], v["fault_op_kind"], "E_z" if v["fault_op_is_e_z_release"]
              else "", "| ops to run", v["ops_expected_to_run"], "of", v["n_ops"], "| wall model", v["wall_model_h"], "h")
    print("wrote", out_dir / "trials.json", "| seed_ranges", doc["config"]["seed_ranges"], "| compiler", cc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
