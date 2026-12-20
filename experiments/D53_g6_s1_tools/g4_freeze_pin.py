"""D53 T-2 (G-33 a): record / check the pin of the G4 freeze for G6 starts (UNSCORED; DRAFT PROPOSAL; read-only git).

The logic is ``rubiknetic.g6.g4_freeze`` (pinned in the G6 manifest's code hashes after patch 0002). This is its
command line. Nothing here has run against a real G4 freeze: G4 is not signed off (2026-12-19).

  record  after G4 sign-off only: write the pin of the freeze commit named in the sign-off row (refuses an existing
          file). The pin file is then committed with the user's approval; ``real_start`` and ``s1p2_compile.sh`` read it.
  check   exit 0 if the G4 frozen paths at HEAD are the pinned freeze (P1-P7 of g4_freeze), else exit 2 with the
          problems (fails closed when git cannot read the tree).

Usage (WSL, worktree root, PYTHONPATH=src):
  python -B experiments/D53_g6_s1_tools/g4_freeze_pin.py record --commit <sha> --decision P-NNN
  python -B experiments/D53_g6_s1_tools/g4_freeze_pin.py check [--repo DIR] [--pin FILE]
WSL git cannot read a Windows-created worktree; the tool then uses git.exe through WSL interop (as s1_compile.sh R5).
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import d53_common as C

from rubiknetic.g6 import g4_freeze as G4F

PIN_FILE = C.HERE / "G4_FREEZE_PIN.json"
WINDOWS_GIT = "git.exe"


def auto_git(repo: Path):
    """git for ``repo``: WSL / native git if it can read the tree, else git.exe with the Windows path (WSL interop)."""
    g = G4F.git_runner(repo)
    rc, _ = g("rev-parse", "--verify", "HEAD", ok=None)
    if rc == 0:
        return g, "git"
    if shutil.which(WINDOWS_GIT) and shutil.which("wslpath"):
        w = subprocess.run(["wslpath", "-w", str(repo)], capture_output=True, text=True).stdout.strip()
        if w:
            g2 = G4F.git_runner(w, WINDOWS_GIT)
            rc, _ = g2("rev-parse", "--verify", "HEAD", ok=None)
            if rc == 0:
                return g2, WINDOWS_GIT
    raise G4F.GitError(f"neither git nor git.exe can read {repo}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="D53 T-2: G4 freeze pin for G6 starts (G-33 a; DRAFT)")
    ap.add_argument("--repo", type=Path, default=C.REPO)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("record")
    r.add_argument("--commit", required=True)
    r.add_argument("--decision", required=True, help="the G4 sign-off row P-NNN that quotes the freeze commit")
    r.add_argument("--out", type=Path, default=PIN_FILE)
    c = sub.add_parser("check")
    c.add_argument("--pin", type=Path, default=None, help="default: <repo>/experiments/D53_g6_s1_tools/"
                                                         "G4_FREEZE_PIN.json")
    c.add_argument("--no-decision-log", action="store_true", help="skip P7 (tests only)")
    a = ap.parse_args(argv)
    repo = a.repo.resolve()
    try:
        git, which = auto_git(repo)
    except G4F.GitError as e:
        print(f"REFUSED: {e}; refusing rather than assuming the frozen paths are unchanged", file=sys.stderr)
        return 2
    texts = C.decision_log_texts(repo, "git" if which == "git" else WINDOWS_GIT)
    log_text = "\n".join(t for _, t in texts)
    if a.cmd == "record":
        if a.out.exists():
            print(f"REFUSED: {a.out} exists (a pin is never overwritten)", file=sys.stderr)
            return 2
        try:
            pin = G4F.make_pin(git, a.commit, a.decision)
        except (G4F.GitError, ValueError, SyntaxError) as e:
            print(f"REFUSED: {e}", file=sys.stderr)
            return 2
        probs = G4F.pin_problems(git, pin, log_text)
        if probs:
            print("REFUSED: the pin does not check:\n  " + "\n  ".join(probs), file=sys.stderr)
            return 2
        a.out.write_text(json.dumps(pin, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print(f"wrote {a.out}: commit {pin['commit']} decision {pin['decision']} ({len(pin['frozen_paths'])} paths)")
        return 0
    pin_path = a.pin or (repo / "experiments" / "D53_g6_s1_tools" / "G4_FREEZE_PIN.json")
    if not pin_path.is_file():
        print(f"REFUSED: no G4 freeze pin at {pin_path} (G-33 a; written after G4 sign-off)", file=sys.stderr)
        return 2
    try:
        pin = G4F.load_pin(pin_path)
    except (OSError, ValueError) as e:
        print(f"REFUSED: pin unreadable: {e}", file=sys.stderr)
        return 2
    probs = G4F.pin_problems(git, pin, None if a.no_decision_log else log_text)
    if probs:
        print("REFUSED: G4 freeze pin check failed:\n  " + "\n  ".join(probs), file=sys.stderr)
        return 2
    print(f"G4 freeze pin OK: HEAD's G4 frozen paths equal commit {pin['commit'][:12]} ({pin['decision']}; "
          f"{len(pin['frozen_paths'])} paths; git: {which})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
