"""D53 T-3: pinned spec list ("pins file") for the S1 Part-2 compile launcher ``s1p2_compile.sh`` (UNSCORED; DRAFT).

``s1_compile.sh`` (D49) pins the 10 S0 spec hashes in its own text (its R7), so it cannot compile Part 2's three new
specs (seeds 52000-52002, draws 752000-752002). Those specs do not exist yet and must not be built before the G-7 row
exists (their scrambles stay unseen, ``S1_PILOT_PLAN.md`` §3 step 2.1). Since 2026-12-24 the same launcher also covers the other preparation seeds of draft
v3.1 §4.1 (52003 long, 52100-52102), the machine-check seed 52010, and the registered plans of route "paper". So the variant pins them indirectly: a pins
file lists each spec with its SHA-256, and the approval row must quote the pins file's SHA-256 (launcher R2).

  make   --specs a.json,b.json --out PINS.json   write a pins file (paths relative to its folder); prints its SHA-256
  specs  --seeds 52000,52001,52002 --seed-decision P-NNN --out DIR     plans the seeds offline with the solver settings of the draft (v2 §3.3); needs
                                                  the user's row for exactly these seeds, because it shows their scrambles; compiles nothing
  check  --pins PINS.json [--choices P-NNN]                         validate; prints the comma-separated absolute spec paths (exit 0),
                                                  or the problems on stderr (exit 2)

Checks (``check``): schema; 1-30 specs; each file present with its pinned SHA-256; a D49 plan spec
(``g6.status = PLANNED_NOT_COMPILED``, ``meta.moves = g6.solution``); seeds unique; the seed is one of the draft's (``rules``) and its draw
rule fits it (ten moves, or a random state for 52003), draw = seed + 700000 + 1000 r with 0 <= r <= 5. Registered seeds need ``--choices``, the user's row
for the registered lists, with route "paper": under route "camera" no registered solve is planned beforehand (draft v3.1 §3.2). ``--test-any-block`` (honoured by the
launcher only together with its fake compile command) keeps the consistency checks but skips the block / rule values.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import d53_common as C

SCHEMA = "d53-s1p2-pins-v1"
MAX_SPECS = 30                                          # stage R has 30 (draft v3.1 §4.1)
LONG_SEED = 52003                                       # draft v3.1 §4.1, step L


def rule_for(kind: str) -> dict:
    return {"kind": kind, "offset": C.DRAW_OFFSET, "length": C.L_S if kind == C.STAGE_KIND else None, "step": C.DRAW_STEP}


def rules(choices: dict | None = None) -> dict:
    """{seed: draw rule} of every plan this launcher may compile."""
    import s1_trial_list as TL
    out = {s: rule_for("uniform_state" if s == LONG_SEED else C.STAGE_KIND) for s in (*TL.PREP_SEEDS, *TL.MACHINE_CHECK_SEEDS)}
    if choices and choices["route"] == "paper":
        out.update({s: rule_for(C.STAGE_KIND) for s in choices["seeds_S"]} | {s: rule_for("uniform_state") for s in choices["seeds_R"]})
    return out


def make_pins(specs: list[Path], out: Path) -> dict:
    out = Path(out)
    base = out.resolve().parent
    rows = []
    for s in specs:
        p = Path(s).resolve()
        try:
            rel = p.relative_to(base).as_posix()
        except ValueError:
            rel = str(p)
        rows.append({"path": rel, "sha256": C.sha256_file(p)})
    return {"schema": SCHEMA, "label": "S1 Part-2 compile pins (D53 T-3; the approval row quotes this file's SHA-256)",
            "dev_sub_block": list(C.DEV_SUB_BLOCK), "specs": rows}


def check_pins(pins_path: Path, any_block: bool = False, choices: dict | None = None) -> tuple[list[str], list[str]]:
    """(problems, absolute spec paths)."""
    pins_path = Path(pins_path)
    try:
        doc = json.loads(pins_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return [f"pins file unreadable: {e}"], []
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA:
        return [f"pins file schema is not {SCHEMA}"], []
    rows = doc.get("specs")
    if not (isinstance(rows, list) and 1 <= len(rows) <= MAX_SPECS):
        return [f"pins file must list 1-{MAX_SPECS} specs"], []
    probs, paths, seeds = [], [], []
    for i, r in enumerate(rows):
        if not (isinstance(r, dict) and isinstance(r.get("path"), str) and isinstance(r.get("sha256"), str)):
            probs.append(f"spec {i}: not {{path, sha256}}")
            continue
        p = Path(r["path"])
        p = p if p.is_absolute() else (pins_path.resolve().parent / p)
        if not p.is_file():
            probs.append(f"spec {r['path']} not found")
            continue
        got = C.sha256_file(p)
        if got != r["sha256"]:
            probs.append(f"spec {r['path']} has SHA-256 {got}, pinned {r['sha256']}")
            continue
        try:
            spec = json.loads(p.read_text(encoding="utf-8"))
            g = spec["g6"]
            seed, rr, rule, draw = g["trial_seed"], g.get("r", 0), g["draw_rule"], g["draw_seed"]
        except (ValueError, KeyError, TypeError) as e:
            probs.append(f"spec {r['path']}: not a D49 plan spec ({type(e).__name__}: {e})")
            continue
        tag = f"spec {r['path']} (seed {seed})"
        if g.get("status") != "PLANNED_NOT_COMPILED":
            probs.append(f"{tag}: g6.status {g.get('status')!r} != 'PLANNED_NOT_COMPILED'")
        if (spec.get("meta") or {}).get("moves") != g.get("solution") or not g.get("solution"):
            probs.append(f"{tag}: meta.moves != g6.solution")
        if not (_int(rr) and 0 <= rr <= C.RMAX):
            probs.append(f"{tag}: r {rr!r} outside 0..{C.RMAX} (an int, not a bool; D53-L6)")
        if not (_int(seed) and _int(draw)):
            probs.append(f"{tag}: trial_seed / draw_seed are not ints ({seed!r}, {draw!r})")
        try:
            want = seed + rule["offset"] + rule.get("step", C.DRAW_STEP) * rr
            if not all(_int(x) for x in (seed, rr, rule["offset"], rule.get("step", C.DRAW_STEP))):
                want = None
        except (TypeError, KeyError, AttributeError):
            want = None
        if draw != want or not _int(draw):
            probs.append(f"{tag}: draw_seed {draw} != seed + offset + step * r ({want})")
        if not any_block:
            exp = rules(choices).get(seed if _int(seed) else None)
            got_rule = {k: rule.get(k, C.DRAW_STEP if k == "step" else None) for k in ("kind", "offset", "length", "step")}
            if exp is None:
                probs.append(f"{tag}: not a seed that the draft names for a compile (v3.1 §4.1, §10; registered seeds need --choices with route paper)")
            elif got_rule != exp:
                probs.append(f"{tag}: draw rule {got_rule} is not the draft's {exp}")
        seeds.append(seed)
        paths.append(str(p.resolve()))
    if len(set(seeds)) != len(seeds):
        probs.append(f"duplicate trial seeds {sorted(seeds)}")
    return probs, paths


def make_specs(seeds: list[int], pid, out: Path, texts=None) -> list[Path]:
    """Plan specs of approved preparation or machine-check seeds: static planner only, nothing is compiled. Raises ValueError with the reasons."""
    import g6_pipeline as PIPE
    import s1_trial_list as TL
    from rubiknetic.g6.stage_solve import policy_for_stage
    check = all(s in TL.MACHINE_CHECK_SEEDS for s in seeds)
    probs = TL.registry_problems(seeds, TL.MACHINE_CHECK_SEEDS if check else TL.PREP_SEEDS) or TL.seed_decision_problems(
        seeds, pid, texts, TL.MACHINE_WORDS if check else TL.SEED_WORDS)
    if probs or not seeds:
        raise ValueError("; ".join(probs) or "no seeds")
    paths, planner = [], PIPE.Planner()
    for s in seeds:
        rule = PIPE.DrawRule(**rules()[s])
        p = Path(out) / f"spec_{rule.draw_seed(s)}.json"
        if p.exists():
            raise ValueError(f"{p} exists (never overwritten)")
        spec = PIPE.build_plan_spec(s, rule, planner=planner, stage_policy=policy_for_stage(rule.kind, rule.length))
        bad = PIPE.verify_plan_spec(spec, planner=planner)
        if bad:
            raise ValueError(f"seed {s}: {bad}")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(spec, indent=1), encoding="utf-8")
        paths.append(p)
    return paths


def _int(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="D53 T-3 S1 Part-2 pins file (UNSCORED; DRAFT)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make")
    m.add_argument("--specs", required=True)
    m.add_argument("--out", type=Path, required=True)
    q = sub.add_parser("specs")
    q.add_argument("--seeds", required=True)
    q.add_argument("--seed-decision", required=True)
    q.add_argument("--out", type=Path, required=True)
    c = sub.add_parser("check")
    c.add_argument("--choices", help="P-NNN: the user's row for the registered lists (registered plans of route paper only)")
    c.add_argument("--repo", type=Path, default=C.REPO)
    c.add_argument("--pins", type=Path, required=True)
    c.add_argument("--test-any-block", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "specs":
        try:
            print("\n".join(str(p) for p in make_specs([int(s) for s in a.seeds.split(",")], a.seed_decision, a.out)))
        except ValueError as e:
            print(f"refused: {e}", file=sys.stderr)
            return 2
        return 0
    if a.cmd == "make":
        if a.out.exists():
            print(f"refused: {a.out} exists", file=sys.stderr)
            return 2
        doc = make_pins([Path(x) for x in a.specs.split(",") if x.strip()], a.out)
        a.out.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
        probs, _ = check_pins(a.out)
        print(f"wrote {a.out}; SHA-256 {C.sha256_file(a.out)} (quote it in the approval row)")
        for p in probs:
            print(f"PROBLEM {p}", file=sys.stderr)
        return 0 if not probs else 2
    choices = None
    if a.choices:
        import g6_registered_list as RL
        choices, probs = RL.read_choices(C.decision_log_texts(a.repo), a.choices)
        if probs:
            print("\n".join(probs), file=sys.stderr)
            return 2
    probs, paths = check_pins(a.pins, a.test_any_block, choices)
    if probs:
        print("\n".join(probs), file=sys.stderr)
        return 2
    print(",".join(paths))
    return 0


if __name__ == "__main__":
    sys.exit(main())
