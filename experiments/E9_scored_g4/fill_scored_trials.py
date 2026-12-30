"""Fills the scored G4 trial list (scored_trials.json format) from the registered seed list and the compiled plans
(readiness gap G3; PROPOSAL tool, UNSCORED; no MuJoCo, no compile, no simulation).

It copies, it does not choose. Every seed, block, hold, fault, re-run key and config value comes from the registered
rules (`scored_list.skeleton()`, rules R1-R10); every sequence, plan, fault op and skip reason comes from the compile
output (compile_batch summary JSON + per-draw plan files). Nothing is drawn here.

Inputs
  --seed-list FILE   the registered seed list: the JSON `scored_list.py --skeleton` prints. Its fixed fields (exp,
                     tid, seed, hold, fault, scored, r = 0, draw_seed, selfcheck_rerun, the provenance label and
                     registered args) must equal `scored_list.skeleton()` exactly, so no seed can enter that the rules
                     do not give; its None fields are what this tool fills.
  --plans DIR        compile_batch --keep folder (inside the repository: run.py hashes plans by repository path)
  --summary-json F   compile_batch --out summary; repeat for a replacement-draw compile (same args, tag and note)
  --compiler-commit  the 40-hex commit the plans were compiled at (R10)
  --min-free-mem-gb  the P-200 (2) value (pr2_mem_threshold.py); must equal scored_list.SKELETON_CONFIG when that
                     carries a value (a different value is a scored_list.py change with a DECISION_LOG row)
  the gap result     read from its registered place, scored_list.GAP_RESULT_FILE: what experiments/D64_scored_plan_checks/
                     gap_check.py measured over EVERY compiled plan (list: plan_table.py write --before-list c1). Not an
                     option, and neither is the checksum of the measuring programs (scored_list.GAP_PROGRAMS, whose
                     DECISION_LOG row must name it)
  --decision-row P-NNN  only if a plan in use has a gap below 5 mm: the DECISION_LOG row with what the user decided when
                     shown these gaps, to go on with all plans or to stop the freeze (rule 3 of D64 RULE_PROPOSAL.md, P-278;
                     form: scored_list.user_decision)
  --out FILE         a NEW file; never the registered path experiments/E9_scored_g4/scored_trials.json (a frozen
                     path written in the freeze commit after the user approves the list), never an existing file

Rules applied (FACT, sources): draw seed = seed + 500000 + 1000 r (candidate §3.3 (1), (3)); hold copied from the
skeleton, c1 for every seed (P-211 (a), amending P-187 #12 a's even c1 / odd straddle; scored_list R4); fault op = the first operation
of the fault's kind after the first turn (P-183 D7; scored_list.first_eligible_fault_op, R6); a draw is skipped, in
order r = 0, 1, ..., when the planner gave no plan (`not_plannable`: compile_batch fail kind "graph"), the compile
failed (`compile_failure`: any other fail kind except "harness"), or a fault trial's plan has no eligible op
(`no_eligible_fault_op`), or the plan has a path that touches at the trial's hold in the gap result (`path_touches`,
P-278), each listed with its compile provenance and evidence (§3.3 (3), (6); R7, R10). A plan that is not in the gap
result, is not the measured file, or has an unmeasured path is refused, never skipped: the freeze waits. A gap below 5 mm
without contact exchanges nothing: the fill names plan, step and gap of every such path and stops (exit 4) until the user
has been asked and the row with his answer is given. If he has stopped the freeze, the fill ends (exit 5), also without
the option, as soon as such a row names this gap result. If the counted skips already
break D6's 5 %, the fill refuses before it asks for further plans. At the end gap_check's own check of the finished list
(`covers`) and rule R11 must both find nothing. A compile
harness exception is not a registered reason: refused (recompile the draw). A draw that is needed but not in any
summary stops the fill (exit 3) and names the replacement draws to compile; nothing is written.

Validation (pure; no simulation): run.load_trials(doc) (fields, scramble = random_scramble(6, draw_seed), plan
binding, meta, seed ranges, fault-op kind, P-181) and scored_list.undecided() + list_problems() (R1-R10 incl. D6's
5 % stop rule). `run.py scored --dry-run` itself does not simulate (FACT, run.py `_main`: the dry-run branch prints
counts and returns before execute(), any worker or git/memory check) but cannot be used before the freeze: it refuses
while FROZEN = False and reads only the registered path. The two calls above are the checks its dry-run makes.

Test mode (`build(..., rules=fake_block_rules())` in Python; `--test-block` on the command line): the fake block
990000-990999 (draws 1490000+), outside every registered range; refused outside test mode, and test mode refuses
real seeds and writing inside the repository.

Usage (WSL, repo root, PYTHONPATH=src):
  python -B experiments/E9_scored_g4/fill_scored_trials.py --seed-list SKELETON.json --plans DIR \
      --summary-json SUMMARY.json [--summary-json REPLACEMENTS.json] --compiler-commit SHA \
      --min-free-mem-gb X --out NEW.json
Exit codes: 0 written, 1 refused by this tool, 2 refused by run.load_trials / scored_list, 3 replacement draws needed,
4 gaps below 5 mm: ask the user about all plans, 5 the user has stopped the freeze.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "D64_scored_plan_checks"))
import gap_check as GC  # noqa: E402  (numpy, no MuJoCo at import)
import run as R  # noqa: E402  (standard library at import; rubiknetic.cube_logic for the scramble check)
import scored_list as SL  # noqa: E402  (standard library only)

TEST_SEED_BLOCK = (990000, 990999)          # fake block for tests; outside every registered range
MAX_R = 20                                  # replacement draws per seed this tool will look for
PROTECTED_DIRS = ("pilot_d10", "pilot_r2", "pilot_r3", "pilot_r4", "fault_smoke_d3")   # rounds 3 (P-212) and 4 (P-288)


class Stop(Exception):
    """Refusal of this tool (exit 1)."""


class NeedCompile(Exception):
    """Draws that the fill needs and no summary contains (exit 3)."""

    def __init__(self, draws: list[int], why: list[str]):
        super().__init__(f"{len(draws)} draw(s) not compiled")
        self.draws, self.why = draws, why


class NeedDecision(Exception):
    """Gaps below 5 mm in plans in use and no row with the user's decision (exit 4)."""

    def __init__(self, near: list[dict], sha: str):
        super().__init__(f"{len(near)} gap(s) below {SL.GAP_NEAR_MM:g} mm without contact")
        self.near, self.sha = near, sha


class Stopped(Exception):
    """The user has decided to stop the freeze for this gap result (exit 5)."""


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _rt(x):
    return json.loads(json.dumps(x, default=float))


def fake_block_rules(base: int = TEST_SEED_BLOCK[0]) -> dict:
    """The registered rules shifted onto the fake test block (same blocks, sizes, parity, order and args)."""
    r = SL.current_rules()
    d = base - r["seed_range"][0]
    r["seed_range"] = (r["seed_range"][0] + d, r["seed_range"][1] + d)
    r["seed_sub_blocks"] = {b: [lo + d, hi + d] for b, (lo, hi) in r["seed_sub_blocks"].items()}
    r["rerun_seeds"] = [s + d for s in r["rerun_seeds"]]
    return r


def _is_test_seed(s) -> bool:
    return isinstance(s, int) and TEST_SEED_BLOCK[0] <= s <= TEST_SEED_BLOCK[1]


FIXED = ("exp", "tid", "seed", "hold", "fault", "scored", "draw_seed", "r")


def check_seed_list(given: dict, rules: dict, test: bool) -> dict:
    """The skeleton the rules give, after checking the given seed-list file against it field by field."""
    want = SL.skeleton(rules)
    seeds = [t.get("seed") for t in (given.get("trials") or []) if isinstance(t, dict)]
    if not test and any(_is_test_seed(s) for s in seeds):
        raise Stop(f"the seed list holds test-block seeds {TEST_SEED_BLOCK} outside test mode")
    if test and not all(_is_test_seed(s) for s in seeds):
        raise Stop(f"test mode accepts only seeds in the fake block {TEST_SEED_BLOCK}")
    if given.get("mode") != "scored":
        raise Stop("the seed list is not a scored skeleton (mode != 'scored')")
    gt, wt = given.get("trials"), want["trials"]
    if not isinstance(gt, list) or len(gt) != len(wt):
        raise Stop(f"the seed list has {len(gt) if isinstance(gt, list) else gt!r} trials; the rules give {len(wt)}")
    for i, (g, w) in enumerate(zip(gt, wt)):
        diff = {k: (g.get(k), w[k]) for k in FIXED if not isinstance(g, dict) or g.get(k) != w[k]}
        if diff:
            raise Stop(f"seed list trial {i}: fixed fields differ from scored_list.skeleton() (given, rules): {diff}")
        extra = set(g) - set(R.TRIAL_FIELDS)
        if extra:
            raise Stop(f"seed list trial {i}: fields {sorted(extra)} are not run.TRIAL_FIELDS")
        for k in SL.SKELETON_FILL:
            if g.get(k) is not None:
                raise Stop(f"seed list trial {i}: {k} is already filled ({g.get(k)!r}); start from the skeleton")
    if given.get("selfcheck_rerun") != want["selfcheck_rerun"]:
        raise Stop(f"selfcheck_rerun {given.get('selfcheck_rerun')!r} != the rules' {want['selfcheck_rerun']!r}")
    if given.get("skipped_draws") != []:
        raise Stop("the seed list must have skipped_draws [] (this tool lists the skips from the compile output)")
    gp, wp = given.get("compile_provenance"), want.get("compile_provenance")
    if gp != wp:
        raise Stop("compile_provenance of the seed list differs from scored_list.skeleton() (fill nothing by hand)")
    gc, wc = given.get("config"), want["config"]
    if not isinstance(gc, dict) or {k: v for k, v in gc.items() if k != "min_free_mem_gb"} != \
            {k: v for k, v in wc.items() if k != "min_free_mem_gb"}:
        raise Stop(f"config of the seed list differs from scored_list.SKELETON_CONFIG: {gc!r} vs {wc!r}")
    return want


def index_summaries(summaries: list[dict]) -> tuple[dict, dict]:
    """{draw_seed: record} over every summary and the shared compile args {k, exclude_ranks, length, allowed_tag,
    note}. Refuses args that differ from the registered ones or between summaries, and a draw listed twice with
    different outcomes."""
    if not summaries:
        raise Stop("no compile summary given (--summary-json)")
    by: dict = {}
    args_seen = set()
    for i, s in enumerate(summaries):
        m = s.get("meta") if isinstance(s, dict) else None
        if not isinstance(m, dict) or not isinstance(m.get("seeds"), list):
            raise Stop(f"summary {i}: no meta.seeds (compile_batch --seeds writes them)")
        got = {"k": m.get("k"), "exclude_ranks": m.get("exclude_ranks"), "length": m.get("length")}
        want = {k: SL.COMPILE_ARGS[k] for k in ("k", "exclude_ranks", "length")}
        if got != want:
            raise Stop(f"summary {i}: compile args {got} != the registered {want} (scored_list.COMPILE_ARGS)")
        if not (isinstance(m.get("allowed_tag"), str) and m["allowed_tag"] and isinstance(m.get("note"), str)
                and m["note"]):
            raise Stop(f"summary {i}: allowed_tag and note must be non-empty strings (compile with --allowed-tag and "
                       "--note: R10 records both)")
        args_seen.add((m["allowed_tag"], m["note"]))
        for rec in s.get("records") or []:
            j = rec.get("j")
            if not isinstance(j, int) or not 0 <= j < len(m["seeds"]):
                raise Stop(f"summary {i}: record without a valid j: {str(rec)[:120]}")
            d = m["seeds"][j]
            if d in by and _rt(by[d].get("fail")) != _rt(rec.get("fail")):
                raise Stop(f"draw {d} appears in two summaries with different outcomes")
            by[d] = rec
    if len(args_seen) != 1:
        raise Stop(f"the summaries do not share one (allowed_tag, note): {sorted(args_seen)}")
    tag, note = args_seen.pop()
    return by, dict(SL.COMPILE_ARGS, allowed_tag=tag, note=note)


def plan_rel(plans: Path, repo: Path, draw: int) -> str:
    try:
        base = plans.resolve().relative_to(repo.resolve()).as_posix()
    except ValueError:
        raise Stop(f"plan folder {plans} is not inside the repository {repo} (run.py hashes plans by repository "
                   "path)") from None
    return f"{base}/seq_{draw}.json"


def outcome(draw: int, rec: dict, rel: str, repo: Path, fault, args: dict) -> tuple[str, dict, dict | None]:
    """('ok' | reason, evidence or {}, plan or None) for one compiled draw, with the consistency checks."""
    fail = rec.get("fail")
    full = repo / rel
    if isinstance(fail, dict) and fail.get("kind") == "harness":
        raise Stop(f"draw {draw}: compile harness exception ({str(fail.get('why'))[:120]}): not a registered skip "
                   "reason (§3.3 (6)); recompile the draw")
    if isinstance(fail, dict) and fail.get("kind") == "graph":
        if rec.get("moves") != R.scramble_string(draw):
            raise Stop(f"draw {draw}: summary moves {rec.get('moves')!r} != random_scramble(6, {draw})")
        if full.exists():
            raise Stop(f"draw {draw}: summary says not plannable but {rel} exists")
        return "not_plannable", {"result": "not_plannable"}, None
    if not full.is_file():
        raise Stop(f"draw {draw}: plan file {rel} missing (compile_batch --keep)")
    data = full.read_bytes()
    plan = json.loads(data)
    meta = plan.get("meta") or {}
    want_moves = R.scramble_string(draw)
    probs = []
    if meta.get("seed") != draw:
        probs.append(f"meta.seed {meta.get('seed')!r}")
    if meta.get("moves") != want_moves or rec.get("moves") != want_moves:
        probs.append(f"moves {meta.get('moves')!r} / summary {rec.get('moves')!r} != random_scramble(6, {draw}) "
                     f"{want_moves!r}")
    if meta.get("allowed") != args["allowed_tag"] or meta.get("note") != args["note"]:
        probs.append(f"meta allowed/note {meta.get('allowed')!r}/{meta.get('note')!r} != the summary's")
    if plan.get("carry_stand_gate_mm") != args["carry_stand_gate_mm"]:
        probs.append(f"carry_stand_gate_mm {plan.get('carry_stand_gate_mm')!r} != {args['carry_stand_gate_mm']}")
    if _rt(plan.get("fail")) != _rt(fail):
        probs.append(f"plan fail {plan.get('fail')!r} != summary fail {fail!r}")
    if probs:
        raise Stop(f"draw {draw} ({rel}): " + "; ".join(probs))
    if fail is not None:
        return "compile_failure", {"result": "compile_failure", "fail": _rt(plan["fail"]), "plan_sha256": _sha(data)}, \
            None
    kinds, why = SL.plan_kinds(repo, rel)
    if kinds is None:
        raise Stop(f"draw {draw}: {why}")
    if fault is not None and SL.first_eligible_fault_op(kinds, fault) is None:
        return "no_eligible_fault_op", {"result": "no_eligible_fault_op", "fault": fault, "op_kinds": kinds,
                                        "plan_sha256": _sha(data)}, None
    return "ok", {}, plan


def load_gaps(repo: Path, rules: dict) -> tuple[dict, str]:
    """(body, SHA-256) of the registered gap result, made by the registered programs, which are also the ones here."""
    reg = rules["gap_check"]
    body, sha, why = SL.read_gap_result(repo, reg)
    if why:
        raise Stop(why)
    here = _sha(GC.canonical(GC.programs()))
    if here != reg["programs_sha256"]:
        raise Stop(f"the measuring programs in this checkout have checksum {here}, registered is {reg['programs_sha256']}")
    probs = SL.log_row_problems(repo, SL.GAP_PROGRAMS["row"], (reg["programs_sha256"],))
    if probs:
        raise Stop("the measuring programs' checksum: " + "; ".join(probs))
    return body, sha


def touch(draw: int, rel: str, repo: Path, hold: str, body: dict, sha: str) -> dict | None:
    """The evidence if the draw's plan has a touching path at this hold, None if it is free of contact; otherwise Stop."""
    p = body["plans"].get(rel)
    if p is None:
        raise Stop(f"draw {draw}: {rel} is not in the gap result; list and measure every compiled plan again (the whole "
                   "folder); a draw is not replaced for this")
    plan_sha = _sha((repo / rel).read_bytes())
    if p.get("plan_sha256") != plan_sha:
        raise Stop(f"draw {draw}: {rel} is not the file that was measured")
    a, b = SL.gap_state(body, rel, hold), GC.state_at(p, hold, body["settings"]["jump_named_from_rad"])
    if (a == "touches") != (b == GC.TOUCH) or (a == "free") != (b == "free of contact") or (a == "out of reach") != (b == GC.OUT):
        raise Stop(f"draw {draw}: scored_list says {a!r}, gap_check says {b!r}")
    if a == "not measured":
        raise Stop(f"draw {draw}: a path of {rel} was not measured at hold {hold}: the freeze waits, a draw is not replaced "
                   "for this")
    reason = next((r for r, state in SL.GAP_REASONS.items() if state == a), None)              # touches, or out of reach (Y2)
    return {"result": reason, "plan_sha256": plan_sha, "gap_result_sha256": sha} if reason else None


def build(seed_list: dict, plans: Path, summaries: list[dict], compiler_commit: str, min_free_mem_gb,
          repo: Path = REPO, rules: dict | None = None, decision_row: str | None = None) -> tuple[dict, dict]:
    """(scored list document, fill report). Raises Stop, NeedCompile or R.Refusal."""
    test = rules is not None
    rules = SL.current_rules() if rules is None else rules
    und = SL.undecided(rules)
    if und:
        raise Stop("undecided rule parameters: " + "; ".join(und))
    if not (isinstance(compiler_commit, str) and len(compiler_commit) == 40
            and all(c in "0123456789abcdef" for c in compiler_commit)):
        raise Stop(f"compiler commit {compiler_commit!r} is not a full 40-hex commit (R10)")
    gaps, gap_sha = load_gaps(repo, rules)
    skel = check_seed_list(seed_list, rules, test)
    by, args = index_summaries(summaries)
    cfg = copy.deepcopy(skel["config"])
    reg_mem = cfg.get("min_free_mem_gb")
    if not isinstance(min_free_mem_gb, (int, float)) or isinstance(min_free_mem_gb, bool) or min_free_mem_gb < 2.0:
        raise Stop(f"min_free_mem_gb {min_free_mem_gb!r}: the P-200 (2) value is max(2.0, 1.5 P) (>= 2.0)")
    if (min_free_mem_gb * 2) != int(min_free_mem_gb * 2):
        raise Stop(f"min_free_mem_gb {min_free_mem_gb}: P-200 (2) rounds up to a multiple of 0.5 GB")
    if reg_mem is not None and reg_mem != min_free_mem_gb:
        raise Stop(f"min_free_mem_gb {min_free_mem_gb} != scored_list.SKELETON_CONFIG {reg_mem}: change "
                   "scored_list.py with the DECISION_LOG row first (P-200 (2))")
    cfg["min_free_mem_gb"] = float(min_free_mem_gb)
    cfg["seed_ranges"] = [list(rules["seed_range"])]
    prov_entry = {"compiler_commit": compiler_commit, "allowed_set": rules["compile_provenance"]["allowed_set"],
                  "args": dict(args)}
    trials, skipped, need, why = [], [], [], []
    per_trial = {}
    for t in skel["trials"]:
        s, fault = t["seed"], t["fault"]
        filled = None
        for r in range(MAX_R + 1):
            d = s + R.DRAW_OFFSET + R.DRAW_STEP * r
            rec = by.get(d)
            if rec is None:
                need.append(d)
                why.append(f"{t['exp']}/{t['tid']}: draw {d} (r={r}) not in any summary")
                break
            rel = plan_rel(plans, repo, d)
            res, ev, plan = outcome(d, rec, rel, repo, fault, args)
            if res == "ok" and (hit := touch(d, rel, repo, t["hold"], gaps, gap_sha)) is not None:
                res, ev = hit["result"], hit
            if res != "ok":
                skipped.append({"seed": s, "r": r, "reason": res, "draw_seed": d, "compile": copy.deepcopy(prov_entry),
                                "evidence": ev})
                continue
            kinds = [o.get("op") for o in plan["ops"]]
            fo = SL.first_eligible_fault_op(kinds, fault) if fault is not None else None
            filled = dict(t, sequence=R.scramble_string(d), plan=rel, fault_op=fo, draw_seed=d, r=r)
            per_trial[f"{t['exp']}/{t['tid']}"] = {"seed": s, "r": r, "draw_seed": d, "plan": rel,
                                                   "plan_sha256": _sha((repo / rel).read_bytes()),
                                                   "n_ops": len(kinds), "fault": fault, "fault_op": fo}
            break
        else:
            raise Stop(f"{t['exp']}/{t['tid']}: no usable draw within r <= {MAX_R}; back to the user (§3.3 (4))")
        if filled is not None:
            trials.append({k: filled[k] for k in R.TRIAL_FIELDS})
    n, least = SL.d6_counts(skipped, rules)["d6_total"], len(skel["trials"]) + len(skipped)
    if n / least > rules["stop_fraction"]:                  # further draws can only raise it: stop before compiling
        raise R.Refusal(f"R8: already {n} of at least {least} draws counted toward D6 (> {rules['stop_fraction']:.0%}): "
                        "stop and back to the user; no further plan is compiled for this list (§3.3 (4), P-278)")
    if need:
        raise NeedCompile(sorted(need), why)
    near = SL.gaps_below(gaps, trials)
    if near:
        rows = SL.decisions_for(repo, gap_sha)
        if rows["stop"] and not rows["go on"] and decision_row in (None, *rows["stop"]):
            raise Stopped(", ".join(rows["stop"]))
        if decision_row is None:
            raise NeedDecision(near, gap_sha)
        what, probs = SL.user_decision(repo, decision_row, gap_sha, near)
        if probs:
            raise Stop("--decision-row: " + "; ".join(probs))
        if what != "go on":
            raise Stopped(decision_row)
    elif decision_row is not None:
        raise Stop(f"--decision-row {decision_row}: no plan in use has a gap below {SL.GAP_NEAR_MM:g} mm; nothing was to be decided")
    doc = {"mode": "scored", "config": cfg, "skipped_draws": skipped, "trials": trials,
           "selfcheck_rerun": list(skel["selfcheck_rerun"]),
           "compile_provenance": {f"{t['exp']}/{t['tid']}": copy.deepcopy(prov_entry) for t in trials},
           "gap_check": {"result_sha256": gap_sha, "programs_sha256": rules["gap_check"]["programs_sha256"],
                         "below_5_mm": near, "go_on_row": decision_row}}
    R.load_trials(copy.deepcopy(doc), plan_root=repo)             # raises R.Refusal
    probs = SL.list_problems(doc, repo, rules)
    if probs:
        raise R.Refusal("scored_list rules:\n  " + "\n  ".join(probs))
    probs = GC.covers(gaps, doc, repo, rules["gap_check"]["programs_sha256"])
    if probs:
        raise Stop("the gap result does not cover the finished list:\n  " + "\n  ".join(probs))
    counts = SL.d6_counts(skipped, rules)
    n_draws = len(trials) + len(skipped)
    report = {"test_mode": test, "n_trials": len(trials), "n_skipped": len(skipped), "n_draws": n_draws,
              "d6": counts, "d6_fraction": round(counts["d6_total"] / n_draws, 4) if counts else None,
              "stop_fraction": rules["stop_fraction"], "compile_args": args, "compiler_commit": compiler_commit,
              "gap_check": copy.deepcopy(doc["gap_check"]),
              **{x: [s["draw_seed"] for s in skipped if s["reason"] == x] for x in SL.GAP_REASONS},
              "per_trial": per_trial}
    return doc, report


def _guard_out(out: Path, test: bool) -> Path:
    out = out.resolve()
    if out == R.SCORED_TRIALS_FILE.resolve():
        raise Stop(f"refusing to write the registered frozen path {R.SCORED_TRIALS_FILE.relative_to(REPO)}: write a "
                   "new file; it becomes the registered list in the freeze commit after the user approves it")
    if out.exists():
        raise Stop(f"{out} exists: never overwritten")
    for d in PROTECTED_DIRS:
        if out.is_relative_to((HERE / d).resolve()):
            raise Stop(f"refusing to write into {HERE / d}")
    if test and out.is_relative_to(REPO.resolve()):
        raise Stop("test mode never writes inside the repository")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--seed-list", type=Path, required=True)
    ap.add_argument("--plans", type=Path, required=True)
    ap.add_argument("--summary-json", type=Path, action="append", required=True)
    ap.add_argument("--compiler-commit", required=True)
    ap.add_argument("--min-free-mem-gb", type=float, required=True)
    ap.add_argument("--decision-row", default=None, metavar="P-NNN",
                    help="what the user decided when shown the gaps below 5 mm (asked first, then written)")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--report", type=Path, default=None, help="also write the fill report (JSON)")
    ap.add_argument("--test-block", action="store_true", help=f"fake block {TEST_SEED_BLOCK} (tests only)")
    ap.add_argument("--repo", type=Path, default=None, help="plan root (test mode only; default the repository)")
    a = ap.parse_args(argv)
    try:
        if a.repo is not None and not a.test_block:
            raise Stop("--repo is for test mode only (run.py reads plans relative to the repository)")
        repo = (a.repo or REPO).resolve()
        out = _guard_out(a.out, a.test_block)
        rep_out = _guard_out(a.report, a.test_block) if a.report else None
        seed_list = json.loads(a.seed_list.read_text(encoding="utf-8"))
        summaries = [json.loads(p.read_text(encoding="utf-8")) for p in a.summary_json]
        plans = a.plans if a.plans.is_absolute() else Path.cwd() / a.plans
        doc, report = build(seed_list, plans, summaries, a.compiler_commit.strip(), a.min_free_mem_gb, repo,
                            fake_block_rules() if a.test_block else None, a.decision_row)
    except Stop as e:
        print(f"REFUSED (fill_scored_trials): {e}", file=sys.stderr)
        return 1
    except NeedCompile as e:
        print("NEED COMPILE: " + "; ".join(e.why), file=sys.stderr)
        print("compile these draws with the same args, tag and note, then rerun with both summaries: --seeds "
              + ",".join(map(str, e.draws)), file=sys.stderr)
        return 3
    except NeedDecision as e:
        print("ASK THE USER FIRST: show the user these lines and ask. The standing approval (P-214) does not cover this. Write "
              "no row before the user has answered; quote question and answer word for word.", file=sys.stderr)
        print(f"{e}. Nothing was written, and no plan is exchanged. The gaps, without the turns of the cube:", file=sys.stderr)
        for g in e.near:
            print(f"  {g['mm']:g} mm  {g['gap']}  {g['plan']}  step {g['step']}  {g['path']}", file=sys.stderr)
        print("The user can choose one of two: go on with all plans, or stop the freeze; then this list is not used and the user "
              "decides what comes next (P-278). After the answer, a DECISION_LOG row of this form, whichever it is:\n"
              f'  | P-NNN | ... Question, <date>: "<word for word>" Answer: "<word for word>" Gap result {e.sha}. '
              f"{SL.gap_sentence(e.near)} <DECISION> | **APPROVED (USER DECISION <date>)** |\n"
              f"with <DECISION> either \"{list(SL.DECISIONS)[0]}\" or \"{list(SL.DECISIONS)[1]}\"; then --decision-row P-NNN",
              file=sys.stderr)
        return 4
    except Stopped as e:
        print(f"STOPPED: the user has decided to stop the freeze for this gap result (row {e}). Nothing was written. This list is "
              "not used; what follows is a new decision of the user, and neither the rule nor the 5 % limit changes for it (P-278)",
              file=sys.stderr)
        return 5
    except R.Refusal as e:
        print(f"REFUSED (run.load_trials / scored_list): {e}", file=sys.stderr)
        return 2
    except (OSError, ValueError) as e:
        print(f"REFUSED (input): {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    out.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    if rep_out is not None:
        rep_out.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(f"{'TEST MODE: ' if a.test_block else ''}wrote {out}: {report['n_trials']} trials, {report['n_skipped']} "
          f"skipped draws, D6 {report['d6_fraction']} (stop above {report['stop_fraction']}); compiler "
          f"{report['compiler_commit']}; next: scored_list.py check, plan_provenance.py at the freeze")
    return 0


if __name__ == "__main__":
    sys.exit(main())
