"""Freeze-commit check (FREEZE_COMMIT_EDITS.md section 2.6; PROPOSAL tool, read-only, stdlib only, no MuJoCo).

Lists every fill marker left in the files run.py's FROZEN_PATHS names (read with ast, no import) and in
experiments/E9_scored_g4/seed_search_ack.json, as they are in the work tree of the repository given (default: this
checkout). Markers: "⟦FILL", "⟦PILOT", "⟦REHEARSAL" and the bracket-less "FILL: DECISION_LOG" of the ack file.
"⟦OPEN: N-R3-7 result⟧" is allowed (P-187 N-R3-7 a) and is not listed.

Usage: python -B experiments/E9_scored_g4/patches/freeze_commit/fill_check.py [--repo DIR]
Exit codes: 0 no marker left, 1 markers listed, 2 unusable input (run.py or FROZEN_PATHS unreadable).
"""
from __future__ import annotations

import argparse
import ast
import sys
from pathlib import Path

MARKERS = ("⟦FILL", "⟦PILOT", "⟦REHEARSAL", "FILL: DECISION_LOG")
EXTRA = ("experiments/E9_scored_g4/seed_search_ack.json",)
RUNNER = "experiments/E9_scored_g4/run.py"


def frozen_paths(repo: Path) -> list[str]:
    tree = ast.parse((repo / RUNNER).read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "FROZEN_PATHS" for t in node.targets):
            return [ast.literal_eval(e) for e in node.value.elts]
    raise ValueError("FROZEN_PATHS not found")


def markers(repo: Path) -> list[str]:
    out = []
    for rel in frozen_paths(repo) + list(EXTRA):
        p = repo / rel
        if not p.is_file():
            continue
        for i, line in enumerate(p.read_text(encoding="utf-8", errors="replace").split("\n"), 1):
            if any(m in line for m in MARKERS):
                out.append(f"{rel}:{i}: {line.strip()[:140]}")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[4])
    a = ap.parse_args(argv)
    try:
        found = markers(a.repo)
    except (OSError, ValueError, SyntaxError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    for x in found:
        print(x)
    print(f"{len(found)} marker line(s) left in the frozen paths and the ack file", file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
