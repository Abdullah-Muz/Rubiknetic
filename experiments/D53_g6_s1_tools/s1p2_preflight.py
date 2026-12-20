"""D53 T-3: pinned spec list ("pins file") for the S1 Part-2 compile launcher ``s1p2_compile.sh`` (UNSCORED; DRAFT).

``s1_compile.sh`` (D49) pins the 10 S0 spec hashes in its own text (its R7), so it cannot compile Part 2's three new
specs (seeds 52000-52002, draws 752000-752002). Those specs do not exist yet and must not be built before the G-7 row
exists (their scrambles stay unseen, ``S1_PILOT_PLAN.md`` §3 step 2.1). So the variant pins them indirectly: a pins
file lists each spec with its SHA-256, and the approval row must quote the pins file's SHA-256 (launcher R2).

  make   --specs a.json,b.json --out PINS.json   write a pins file (paths relative to its folder); prints its SHA-256
  check  --pins PINS.json                         validate; prints the comma-separated absolute spec paths (exit 0),
                                                  or the problems on stderr (exit 2)

Checks (``check``): schema; 1-10 specs; each file present with its pinned SHA-256; a D49 plan spec
(``g6.status = PLANNED_NOT_COMPILED``, ``meta.moves = g6.solution``); seeds unique; the draw rule is stage S of the
proposed block (``random_moves``, offset 700000, step 1000, L_s = 10), draw = seed + 700000 + 1000 r with 0 <= r <= 5,
and the trial seed inside the development sub-block 52000-52099 (G-7 (iii)). ``--test-any-block`` (honoured by the
launcher only together with its fake compile command) keeps the consistency checks but skips the block / rule values.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import d53_common as C

SCHEMA = "d53-s1p2-pins-v1"
MAX_SPECS = 10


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


def check_pins(pins_path: Path, any_block: bool = False) -> tuple[list[str], list[str]]:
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
            if not C.in_dev_block(seed):
                probs.append(f"{tag}: trial seed outside the development sub-block {C.DEV_SUB_BLOCK} (G-7 (iii))")
            exp = {"kind": C.STAGE_KIND, "offset": C.DRAW_OFFSET, "length": C.L_S, "step": C.DRAW_STEP}
            got_rule = {k: rule.get(k, C.DRAW_STEP if k == "step" else None) for k in exp}
            if got_rule != exp:
                probs.append(f"{tag}: draw rule {got_rule} != stage S of the proposed block {exp}")
        seeds.append(seed)
        paths.append(str(p.resolve()))
    if len(set(seeds)) != len(seeds):
        probs.append(f"duplicate trial seeds {sorted(seeds)}")
    return probs, paths


def _int(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="D53 T-3 S1 Part-2 pins file (UNSCORED; DRAFT)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make")
    m.add_argument("--specs", required=True)
    m.add_argument("--out", type=Path, required=True)
    c = sub.add_parser("check")
    c.add_argument("--pins", type=Path, required=True)
    c.add_argument("--test-any-block", action="store_true")
    a = ap.parse_args(argv)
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
    probs, paths = check_pins(a.pins, a.test_any_block)
    if probs:
        print("\n".join(probs), file=sys.stderr)
        return 2
    print(",".join(paths))
    return 0


if __name__ == "__main__":
    sys.exit(main())
