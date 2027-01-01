"""Freeze-commit check (FREEZE_COMMIT_EDITS.md section 2.6; PROPOSAL tool, read-only, stdlib only, no MuJoCo).

Run on the staged freeze state, BEFORE the freeze commit (work tree = index). It lists every problem below and exits 1
if there is any; exit 0 is required for the commit. Revised 2026-12-22 after the review of the freeze fixes
(docs/REVIEW_FREEZE_FIXES_2026-12-22.md on g4-post-pr3-plan, finding 6 and question 4): the earlier version exited 0
on several wrong states.

  1. every path of run.py's FROZEN_PATHS (read with ast, no import) and experiments/E9_scored_g4/seed_search_ack.json
     exists (a frozen folder: its text files are read);
  2. run.py's FROZEN is True;
  3. no "⟦" is left in those files, whatever follows it (FILL, PILOT, REHEARSAL, OPEN, RESULT, PR3 OUTCOME, V, ...),
     and no bracket-less "FILL: DECISION_LOG". There is no exception: the candidate's one RESULT marker (N-R3-7) is
     replaced at application by the run's result or by its "had not run at the freeze" text (candidate note);
  4. experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md is not its pre-freeze text (blob 020af592..., unchanged by series
     S; since round 4 blob 2ead4d4f...) and names rounds 3 and 4 ("PR3", "28163", "PR4", "28173"): the candidate was
     copied over it (section 2.8);
  5. every "P-<n>" in run.py, verdict.py and seed_search_ack.json (where L1-L6 are filled) is a row of
     docs/DECISION_LOG.md (a line starting "| P-<n> |");
  6. the report of plan_provenance.py (--provenance, required): it is in order (exit 0: every scored plan and every skipped
     draw compiled again to the same file, all gaps measured again to the same values, in the same scene with the same shapes),
     it is complete (not --only), and it was made for exactly the scored list that lies here.

Usage: python -B experiments/E9_scored_g4/patches/freeze_commit/fill_check.py --provenance REPORT.json [--repo DIR]
Exit codes: 0 nothing found, 1 problems listed, 2 unusable input (run.py, FROZEN_PATHS or the decision log unreadable).
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import sys
from pathlib import Path

MARKERS = ("⟦", "FILL: DECISION_LOG")
EXTRA = ("experiments/E9_scored_g4/seed_search_ack.json",)
RUNNER = "experiments/E9_scored_g4/run.py"
DRAFT = "experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md"
DRAFT_PRE_FREEZE_BLOBS = ("020af5923ca0e3813fdafd12050af1fa27a262c9",   # main 49cac47 = after series S (S leaves it)
                          "2ead4d4f9b0b6797c29d7b1df22a940833508b7d")   # main c1bdcc58; a test compares it with the tree
DRAFT_MUST_NAME = ("PR3", "28163", "PR4", "28173")                       # the pilot of record is PR4 (P-288); PR3 stays recorded
ROW_FILES = ("experiments/E9_scored_g4/run.py", "experiments/E9_scored_g4/verdict.py",
             "experiments/E9_scored_g4/seed_search_ack.json")
DECISION_LOG = "docs/DECISION_LOG.md"
SCORED_TRIALS = "experiments/E9_scored_g4/scored_trials.json"
TEXT_SUFFIXES = {".py", ".md", ".json", ".txt", ".sh", ".toml", ".yaml", ".yml", ".cfg", ".ini"}


def runner_values(repo: Path) -> tuple[list[str], object]:
    tree = ast.parse((repo / RUNNER).read_text(encoding="utf-8"))
    paths, frozen = None, None
    for node in tree.body:
        if isinstance(node, ast.Assign):
            names = {getattr(t, "id", None) for t in node.targets}
            if "FROZEN_PATHS" in names:
                paths = [ast.literal_eval(e) for e in node.value.elts]
            if "FROZEN" in names:
                frozen = ast.literal_eval(node.value)
    if paths is None:
        raise ValueError("FROZEN_PATHS not found")
    return paths, frozen


def _files(repo: Path, rel: str) -> list[Path]:
    p = repo / rel
    if p.is_dir():
        return sorted(f for f in p.rglob("*") if f.is_file() and f.suffix in TEXT_SUFFIXES and "__pycache__" not in f.parts)
    return [p]


def _blob(text: str) -> str:
    data = text.replace("\r\n", "\n").encode("utf-8")
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def problems(repo: Path) -> list[str]:
    paths, frozen = runner_values(repo)
    log = (repo / DECISION_LOG).read_text(encoding="utf-8")
    rows = set(re.findall(r"^\| (P-\d+) \|", log, flags=re.M))
    out = []
    if frozen is not True:
        out.append(f"{RUNNER}: FROZEN is {frozen!r}, not True")
    for rel in paths + list(EXTRA):
        if not (repo / rel).exists():
            out.append(f"{rel}: missing")
            continue
        for f in _files(repo, rel):
            text = f.read_text(encoding="utf-8", errors="replace")
            name = f.relative_to(repo).as_posix()
            for i, line in enumerate(text.split("\n"), 1):
                if any(m in line for m in MARKERS):
                    out.append(f"{name}:{i}: marker: {line.strip()[:140]}")
            if name in ROW_FILES:
                for i, line in enumerate(text.split("\n"), 1):
                    for row in re.findall(r"\bP-\d+\b", line):
                        if row not in rows:
                            out.append(f"{name}:{i}: {row} is not a row of {DECISION_LOG}: {line.strip()[:120]}")
    draft = repo / DRAFT
    if draft.is_file():
        text = draft.read_text(encoding="utf-8", errors="replace")
        if _blob(text) in DRAFT_PRE_FREEZE_BLOBS:
            out.append(f"{DRAFT}: still the pre-freeze text (the candidate was not copied over it, section 2.8)")
        for word in DRAFT_MUST_NAME:
            if word not in text:
                out.append(f"{DRAFT}: does not name {word!r} (round 3 is not in it)")
    return out


def provenance_problems(repo: Path, report: Path) -> list[str]:
    try:
        rep = json.loads(report.read_text(encoding="utf-8"))
        ok, only, sha, gaps = rep["ok"], rep["only"], rep["list"]["sha256"], rep["gaps"]["problems"]
        n, n_match = len(rep["results"]), rep["n_match"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        return [f"provenance report {report.name}: not a report of plan_provenance.py with its gap check ({type(e).__name__})"]
    out = []
    if ok is not True or gaps != [] or n != n_match or not n:
        out.append(f"provenance report {report.name}: not in order (ok {ok!r}, {n_match} of {n} match, gap problems {len(gaps) if isinstance(gaps, list) else gaps!r})")
    if only:
        out.append(f"provenance report {report.name}: covers only {only}")
    p = repo / SCORED_TRIALS
    if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != sha:
        out.append(f"provenance report {report.name}: was made for another scored list than {SCORED_TRIALS}")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[4])
    ap.add_argument("--provenance", type=Path, required=True, help="what plan_provenance.py --out wrote for the scored list")
    a = ap.parse_args(argv)
    try:
        found = problems(a.repo) + provenance_problems(a.repo, a.provenance)
    except (OSError, ValueError, SyntaxError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    for x in found:
        print(x)
    print(f"{len(found)} problem line(s) in the frozen paths, the ack file, the draft and the provenance report", file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
