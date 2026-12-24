"""D53 T-4: build a G6 trial list for development seeds from compiled plans (UNSCORED; DRAFT PROPOSAL; no MuJoCo).

``s0_dryrun.py`` (D49) builds lists only for its "S0 offline" registry rows and only with uncompiled or SYNTHETIC
plans. S1 Part 2 (``S1_PILOT_PLAN.md`` step 2.3) needs a list from REAL compiled plans: this builder.

Inputs: the plan specs (``g6_pipeline.py spec``), the compile summary and the plan folder ``g6_compile.py`` wrote
(``--keep DIR`` -> ``DIR/seq_<draw>.json``), and the root ``--base`` that every path in the list is relative to (the
runner is then called with the same ``--base``). For every spec, in the given order, it requires (else refuses, exit 2):
  * the compiled plan ``seq_<draw>.json`` exists, did not fail, has meta.moves = the spec's solution, and its ``g6``
    provenance names the same draw / solution and the spec's SHA-256 (``g6.spec_sha256``, as ``g6_compile`` writes
    it; missing = refusal, review D53-L4);
  * the compile summary has exactly one record for the draw, without failure, and the draw passed the G6 gate (not in
    ``g6_gates_failed``); the summary lists its specs (``meta.specs``; missing = refusal, D53-L4) and the spec's
    SHA-256 is among them. ``build(fixture=True)`` (tests only; no command-line switch) relaxes the two provenance
    checks to warnings for the D49 fixture plans, and the registration records ``fixture``;
  * (``seed_check="dev_block"``, the CLI default) the trial seeds are preparation seeds of draft v3.1 §4.1 (``PREP_SEEDS``) that
    ``seed_audit.REGISTRY`` holds for G6, AND a committed decision-log row, named with ``--seed-decision P-NNN``, approves exactly
    these seeds (``seed_decision_problems``). A row of the seed table alone, whatever its status, approves nothing (D53-L5).
It writes the trial entries (``g6_runner.TRIAL_FIELDS``: hold = g6_runner.DECLARED_HOLD, R7; ``scored`` False), ``skipped_draws``
[] (a failed draw is refused, not replaced: the r + 1 rule G-8 is not applied by this builder), the compile summary as
``compile_summaries`` [{path, sha256}] and the numbers of draft v3.1 §6.2 and §6.3 (``config_for``: ``compute_cap_h`` 60 for S1 part 2 with L, 20 for P,
``per_solve_wall_cap_h`` 19 for short and 37 for long solves, ``min_free_mem_gb`` 6.0; before 2026-12-24 it was 25, 8 and 4.0), ``workers`` 1, ``seed_guard`` "runner_seeds", ``retry_max_tour``
3); then runs the runner's own full check ``g6_exec.load_g6_trials`` on it (hashes, draw rule, scramble, plan spec
re-verified, "scramble o plan = identity" in both cube models, budget, memory gate) and records the registered-list
SHA-256 (``g6_integrity.registered_list_sha256``) in a registration file beside the list.

Usage (WSL, worktree root, PYTHONPATH=src):
  python -B experiments/D53_g6_s1_tools/s1_trial_list.py --base OUT_P2 --specs specs/spec_752000.json,... \
      --summary compile_summary.json --plans plans --out trials.json --seed-decision P-NNN
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import d53_common as C
import g6_exec as GX  # noqa: E402
import g6_integrity as GI  # noqa: E402
import g6_runner as RN  # noqa: E402
import seed_audit as SA  # noqa: E402

LABEL = "UNSCORED G6 preparation list (D53 T-4; S1 Part 2; not a registered G6 run)"
S1P2_CONFIG = {"min_free_mem_gb": 6.0, "min_free_disk_gb": 5.0, "void_policy": "fail",
               "failure_reason_map": {"harness_exception": "OTHER", "void_start": "OTHER"}, "workers": 1,
               "compute_cap_h": 60.0, "per_solve_wall_cap_h": 19.0,
               "pose_log": True, "interruption_rule": "v3.1",   # draft v3.1: a real start needs both
               "seed_guard": "runner_seeds",
               "retry_max_tour": GX.RETRY_MAX_TOUR_IN_FORCE}
REGISTRY_MARK, PILOT_BLOCK = "G6 development sub-block", "G6-pilot-52100"
PREP_SEEDS = (52000, 52001, 52002, 52003, 52100, 52101, 52102)      # draft v3.1 §4.1: S1 part 2, L, P
MACHINE_CHECK_SEEDS = (52010,)                          # draft v3.1 §10 step 2: one short solve, run several times; never evidence
SEED_WORDS = "preparation seeds {}"                     # what the decision-log row must say, e.g. "preparation seeds 52000, 52001, 52002"
MACHINE_WORDS = "machine-check seeds {}"
SEED_CHECKS = ("dev_block", "none")


class BuildError(Exception):
    """The list cannot be built (problems listed)."""


def _rel(p: Path, base: Path) -> str:
    try:
        return Path(p).resolve().relative_to(Path(base).resolve()).as_posix()
    except ValueError as e:
        raise BuildError([f"{p} is not under --base {base}"]) from e


CAPS_H = {(52000, 52001, 52002, 52003): 60.0, (52100, 52101, 52102): 20.0}       # draft v3.1 §6.2: S1 part 2 with L; P
MACHINE_CAP_H = 25.0                                    # the draft names none for the machine checks (G6_OPEN_CHOICES_LISTS_2026-12-24.md)
MARKS_H = {"random_moves": 19.0, "uniform_state": 37.0}                      # draft v3.1 §6.2: three times the slow time; only a mark


def config_for(seeds: list[int], kinds: set, machine_check: bool = False) -> tuple[dict, list[str]]:
    """(cap and mark of a list, problems). One list has one cap and one mark, so P and S1 part 2, or short and long solves, cannot share a list."""
    out, probs = {}, []
    if machine_check:
        out["compute_cap_h"] = MACHINE_CAP_H
    else:
        caps = {next((c for group, c in CAPS_H.items() if s in group), None) for s in seeds}
        if len(caps) > 1:
            probs.append(f"seeds {seeds} belong to different steps of the draft, with different caps: one list for each step")
        elif caps != {None}:
            out["compute_cap_h"] = caps.pop()
    marks = {MARKS_H[k] for k in kinds if k in MARKS_H}
    if len(marks) > 1:
        probs.append("short and long solves have different marks: the long solve needs a list of its own")
    elif marks:
        out["per_solve_wall_cap_h"] = marks.pop()
    return out, probs


def registry_problems(seeds: list[int], allowed: tuple = PREP_SEEDS) -> list[str]:
    """Are these preparation seeds that the seed table holds for G6 under a decision number? An empty answer means "held", never "approved": the
    approval is the decision-log row (``seed_decision_problems``), so the pinned table needs no edit (review F2)."""
    probs = []
    for s in seeds:
        if s not in allowed:
            where = "is not a preparation seed" if C.in_dev_block(s) else "outside the development sub-block and no preparation seed"
            probs.append(f"seed {s} {where} of draft v3.1 §4.1 {allowed}")
            continue
        rows = [e for e in SA.REGISTRY if e.space == "seed" and e.lo <= s <= e.hi and (REGISTRY_MARK in e.use or e.block == PILOT_BLOCK)]
        if not rows:
            probs.append(f"seed {s}: no seed_audit.REGISTRY row holds it for G6")
        elif not any(re.search(r"\bP-\d+", e.source) for e in rows):
            probs.append(f"seed {s}: its registry row ({rows[0].status!r}) names no decision P-NNN in its source (D53-L5)")
    return probs


def seed_decision_problems(seeds: list[int], pid: str | None, texts=None, words: str = SEED_WORDS) -> list[str]:
    """The committed decision-log row ``pid`` approves exactly these seeds. ``texts``: the committed log (tests); None reads it through git."""
    want = words.format(", ".join(str(s) for s in sorted(seeds)))
    if not pid:
        return [f"no --seed-decision P-NNN given: a committed row of docs/DECISION_LOG.md must approve '{want}' for G6; 'reserved' in the seed table "
                "is no approval"]
    probs, row, _src = C.approval_problems(C.decision_log_texts() if texts is None else texts, pid, must_mention=("G6",), must_quote=(want,))
    other = sorted({int(n) for n in re.findall(r"\b\d{5}\b", row)} - set(seeds))
    return probs + ([f"decision-log row {pid} also names {other}: it must name exactly the seeds of this list ('{want}')"] if other else [])


def build(specs: list[Path], summary: Path, plans_dir: Path, base: Path, *, exp: str = "S1P2",
          tid_prefix: str = "s1p2", config_over: dict | None = None, seed_check: str = "dev_block", seed_decision: str | None = None, log_texts=None, machine_check: bool = False,
          fixture: bool = False) -> tuple[dict, dict]:
    """(trials document, report). Raises BuildError(problems). ``fixture`` (TESTS ONLY, no command-line switch): the
    D49 fixture plans / summary lack g6_compile's provenance (plan ``g6.spec_sha256``, summary ``meta.specs``);
    without it their absence is a refusal (review D53-L4)."""
    if seed_check not in SEED_CHECKS:
        raise ValueError(seed_check)
    base = Path(base).resolve()
    probs, warns, trials, hashes = [], [], [], {}
    try:
        summ = json.loads(Path(summary).read_text(encoding="utf-8"))
        s_seeds = list(summ["meta"]["seeds"])
        s_recs = {r["j"]: r for r in summ["records"]}
        gates_failed = {str(x) for x in summ.get("g6_gates_failed") or []}
        s_specs = {x.get("sha256") for x in (summ["meta"].get("specs") or []) if isinstance(x, dict)}
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise BuildError([f"compile summary unreadable or not a g6_compile summary: {e}"]) from e
    for sp in specs:
        sp = Path(sp)
        try:
            spec = json.loads(sp.read_text(encoding="utf-8"))
            g = spec["g6"]
            seed, r, draw, sol = g["trial_seed"], g.get("r", 0), g["draw_seed"], g["solution"]
        except (OSError, ValueError, KeyError, TypeError) as e:
            probs.append(f"{sp}: not a D49 plan spec ({type(e).__name__}: {e})")
            continue
        spec_sha = C.sha256_file(sp)
        tag = f"seed {seed} (draw {draw})"
        pp = Path(plans_dir) / f"seq_{draw}.json"
        if not pp.is_file():
            probs.append(f"{tag}: compiled plan {pp.name} missing in {plans_dir}")
            continue
        plan = json.loads(pp.read_text(encoding="utf-8"))
        if plan.get("fail") is not None:
            probs.append(f"{tag}: compiled plan failed ({plan.get('fail')}); not replaced here (G-8 r + 1 rule)")
        if (plan.get("meta") or {}).get("moves") != sol:
            probs.append(f"{tag}: compiled plan meta.moves != the spec's solution")
        pg = plan.get("g6") or {}
        if pg.get("draw_seed") != draw or pg.get("solution") != sol:
            probs.append(f"{tag}: compiled plan g6 provenance names another draw / solution")
        if "spec_sha256" in pg:
            if pg["spec_sha256"] != spec_sha:
                probs.append(f"{tag}: compiled plan was compiled from another spec (spec_sha256 differs)")
        elif fixture:
            warns.append(f"{tag}: compiled plan has no spec_sha256 provenance (not a g6_compile plan file; fixture)")
        else:
            probs.append(f"{tag}: compiled plan has no g6.spec_sha256 provenance (not written by g6_compile; D53-L4)")
        js = [j for j, d in enumerate(s_seeds) if d == draw]
        if len(js) != 1:
            probs.append(f"{tag}: {len(js)} records for the draw in the compile summary (exactly 1 needed)")
        else:
            rec = s_recs.get(js[0]) or {}
            if rec.get("fail") is not None:
                probs.append(f"{tag}: the compile summary records a failure {rec.get('fail')}")
            if str(draw) in gates_failed:
                probs.append(f"{tag}: the draw failed the G6 gate (compile summary g6_gates_failed)")
        if s_specs and spec_sha not in s_specs:
            probs.append(f"{tag}: the spec's SHA-256 is not among the compile summary's specs")
        elif not s_specs and not fixture:
            probs.append(f"{tag}: the compile summary has no meta.specs (not written by g6_compile; D53-L4)")
        try:
            t = {"exp": exp, "tid": f"{tid_prefix}_{seed}", "seed": seed,
                 "hold": RN.DECLARED_HOLD, "scored": False, "draw_rule": g["draw_rule"],
                 "draw_seed": draw, "r": r, "scramble": {"cubie": g["scramble"]["cubie"],
                                                         "moves": g["scramble"].get("moves")},
                 "solution": sol, "plan_spec": _rel(sp, base), "plan_spec_sha256": spec_sha,
                 "plan": _rel(pp, base), "plan_sha256": C.sha256_file(pp)}
        except BuildError as e:
            probs += e.args[0]
            continue
        except (KeyError, TypeError) as e:
            probs.append(f"{tag}: spec fields missing ({e})")
            continue
        trials.append(t)
        hashes[t["tid"]] = {"plan_spec_sha256": spec_sha, "plan_sha256": t["plan_sha256"]}
    seeds = [t["seed"] for t in trials]
    if seed_check == "dev_block":
        probs += registry_problems(seeds, MACHINE_CHECK_SEEDS if machine_check else PREP_SEEDS) or seed_decision_problems(
            seeds, seed_decision, log_texts, MACHINE_WORDS if machine_check else SEED_WORDS)
    if len(set(seeds)) != len(seeds):
        probs.append(f"duplicate trial seeds {seeds}")
    if not trials and not probs:
        probs.append("no specs given")
    limits, more = config_for(seeds, {t["draw_rule"].get("kind") for t in trials}, machine_check)
    if probs + more:
        raise BuildError(probs + more)
    cfg = {**S1P2_CONFIG, **limits, "seed_ranges": [[min(seeds), max(seeds)]], **(config_over or {})}
    summ_rel = _rel(Path(summary), base)
    doc = {"mode": "smoke", "label": LABEL, "config": cfg, "skipped_draws": [],
           "compile_summaries": [{"path": summ_rel, "sha256": C.sha256_file(summary)}], "planner_data_sha256": summ["meta"].get("planner_data_sha256"), "trials": trials}
    try:
        _doc, info = GX.load_g6_trials(doc, base=base)
    except GX.Refusal as e:
        raise BuildError([f"the runner's own check refuses the list: {e}"]) from e
    except (ValueError, KeyError, TypeError) as e:     # validate_trials can raise on a malformed spec (FACT, tested)
        raise BuildError([f"the runner's own check refuses the list (it raised {type(e).__name__}: {e})"]) from e
    rep = {"label": LABEL, "registered_list_sha256": GI.registered_list_sha256(doc), "n_trials": len(trials),
           "trials": hashes, "compile_summary": doc["compile_summaries"][0], "seed_check": seed_check, "seed_decision": seed_decision, "machine_check": machine_check, "pose_log": cfg["pose_log"],
           "fixture": bool(fixture),
           "warnings": warns + list(info["warnings"]), "totals": info.get("totals"),
           "runner_check": "g6_exec.load_g6_trials passed (UNSCORED; no execution)"}
    return doc, rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="D53 T-4 G6 dev-seed trial list from compiled plans (UNSCORED)")
    ap.add_argument("--base", type=Path, required=True, help="root of every path in the list (runner --base)")
    ap.add_argument("--specs", required=True, help="comma-separated plan specs (under --base)")
    ap.add_argument("--summary", type=Path, required=True)
    ap.add_argument("--plans", type=Path, required=True, help="the g6_compile --keep folder")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--exp", default="S1P2")
    ap.add_argument("--seed-decision", help="P-NNN: the committed decision-log row that approves exactly these preparation seeds")
    ap.add_argument("--machine-check", action="store_true", help="the seeds are MACHINE_CHECK_SEEDS; announce the list with --machine-check too. Give "
                    "each list of the same solve its own --exp")
    ap.add_argument("--no-pose-log", action="store_true", help="the one run that shows the pose log changes nothing (draft v3.1 §4.3)")
    a = ap.parse_args(argv)
    reg = a.out.with_name(a.out.stem + "_registration.json")
    for p in (a.out, reg):
        if p.exists():
            print(f"refused: {p} exists (never overwritten)", file=sys.stderr)
            return 2
    try:
        doc, rep = build([Path(x) for x in a.specs.split(",") if x.strip()], a.summary, a.plans, a.base, exp=a.exp,
                         seed_decision=a.seed_decision, machine_check=a.machine_check,
                         config_over={"pose_log": False} if a.no_pose_log else None)
    except BuildError as e:
        print("refused:\n  " + "\n  ".join(e.args[0]), file=sys.stderr)
        return 2
    with open(a.out, "x", encoding="utf-8") as fh:
        fh.write(json.dumps(doc, indent=1) + "\n")
    rep["trials_file_sha256"] = C.sha256_file(a.out)
    with open(reg, "x", encoding="utf-8") as fh:
        fh.write(json.dumps(rep, indent=1, default=str) + "\n")
    print(json.dumps({k: rep[k] for k in ("registered_list_sha256", "trials_file_sha256", "n_trials", "warnings")},
                     indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
