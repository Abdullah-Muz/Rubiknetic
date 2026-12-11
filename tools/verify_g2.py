#!/usr/bin/env python3
"""Read-only re-check of the G2 verdict from the committed records. Writes nothing.

`experiments/E8_scored_g2/analyze.py` as documented writes `VERDICT.md`, `verdict.json` and a new
`verdict_runs/VERDICT_<time>.{md,json}` pair. This tool calls the same frozen functions (`analyze.verdict`,
`analyze.report`) without `main()`, and compares the result with the committed `verdict.json` (as JSON) and
`VERDICT.md` (as text).

`verdict()` is always called with `check_code=False`; the frozen-code check that `check_code=True` would run
(`analyze.code_problems`: `git diff --name-only <manifest commit> HEAD` and `git status --porcelain` over the manifest's
frozen paths) is re-done here read-only, with `git --no-optional-locks`. Because the documented G2 verdict adds any
such difference to its problems (and so becomes INVALID), a difference found here makes the exit code 1.
`--skip-git-check` turns this off and the output says so.

`--no-artifacts` skips the SHA-256 check of the 35 git-ignored inputs (robot model, meshes, near-field table) as
`check_artifacts=False`; use it on a clone without those files and state that the artifact check was not done.
Without the flag, missing git-ignored inputs give exit 2.

Read-only guarantees: as tools/verify_g1.py (no bytecode, write-refusing audit hook on the repository, before/after
listing of experiments/E8_scored_g2).

Exit codes: 0 verdict and report identical to the committed ones (and frozen paths unchanged unless skipped); 1 any
difference, a frozen-path difference, or a write attempt; 2 an input is missing (records, manifest, committed
verdict files, git-ignored artifacts, or git when the check is not skipped).

Usage (WSL, repository root; about 12 s and 125 MB on the record host):
    ~/.venvs/rubiknetic/bin/python -B tools/verify_g2.py [--repo PATH] [--skip-git-check] [--no-artifacts] [--full]
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True        # before any repository import

import argparse  # noqa: E402
import json  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_g1 import (DEFAULT_REPO, EXIT_DIFF, EXIT_MISSING, EXIT_SAME, WriteBlocked, _load,  # noqa: E402
                       frozen_path_check, install_write_guard, missing_inputs, peak_rss_mb, print_frozen, show_diff,
                       snapshot, snapshot_changes)

G2_DIR = Path("experiments") / "E8_scored_g2"
G2_INPUTS = ("analyze.py", "run.py", "trials.py", "VERDICT.md", "verdict.json", "results/MANIFEST.json")


def parse_args(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Read-only re-check of the G2 verdict; writes nothing.")
    ap.add_argument("--repo", type=Path, default=DEFAULT_REPO, help="repository root (default: this tool's parent)")
    ap.add_argument("--skip-git-check", action="store_true",
                    help="do not run the read-only frozen-path git check (the output says it was skipped)")
    ap.add_argument("--no-artifacts", action="store_true",
                    help="skip the SHA-256 check of the git-ignored inputs (check_artifacts=False)")
    ap.add_argument("--full", action="store_true", help="print the whole regenerated report")
    ap.add_argument("--max-diff", type=int, default=60, help="diff lines shown when the report differs")
    return ap.parse_args(argv)


def code_problems_readonly(fz: dict) -> list[str]:
    """The messages analyze.code_problems() would add, from the read-only check."""
    if fz["error"]:
        return [f"cannot verify the frozen code: {fz['error']}"]
    probs = []
    if fz["committed"]:
        probs.append(f"frozen paths differ between the manifest commit and HEAD: {chr(10).join(fz['committed'])}")
    if fz["uncommitted"]:
        probs.append(f"frozen paths have uncommitted changes: {chr(10).join(fz['uncommitted'])}")
    return probs


def main(argv=None) -> int:
    a = parse_args(argv)
    t0 = time.time()
    repo = a.repo.resolve()
    e8 = repo / G2_DIR
    miss = missing_inputs(e8, G2_INPUTS)
    if miss:
        print("G2 re-check: INPUTS MISSING (exit 2):", *miss, sep="\n  ")
        return EXIT_MISSING
    manifest = json.loads((e8 / "results" / "MANIFEST.json").read_text())
    committed_json = json.loads((e8 / "verdict.json").read_text())
    committed_md = (e8 / "VERDICT.md").read_text(encoding="utf-8")

    before = snapshot(e8)
    install_write_guard(repo)
    if str(repo / "src") not in sys.path:
        sys.path.insert(0, str(repo / "src"))
    try:
        A = _load("verify_g2_e8_analyze", e8 / "analyze.py")
        if not a.no_artifacts:
            try:
                A.R.artifacts()
            except OSError as e:
                print(f"G2 re-check: git-ignored inputs missing ({e}); rebuild them (docs/REPRODUCE.md section 1.4) "
                      "or rerun with --no-artifacts and report that the artifact check was not done (exit 2)")
                return EXIT_MISSING
        res = A.verdict(A.R.OUT, "scored", check_artifacts=not a.no_artifacts, check_code=False)
        text = A.report(res)
    except WriteBlocked as e:
        print(f"G2 re-check: FAILED, the analysis tried to write: {e}")
        return EXIT_DIFF
    after = snapshot(e8)
    changes = snapshot_changes(before, after)

    import rubiknetic
    pkg = Path(rubiknetic.__file__).resolve()
    print(f"repository: {repo}")
    print(f"rubiknetic imported from: {pkg.parent}" + ("" if pkg.is_relative_to(repo) else "  (WARNING: not this repo)"))
    print(f"G2 verdict (check_code=False, check_artifacts={not a.no_artifacts}): {res['status']}")
    if res.get("problems"):
        print("problems:", *res["problems"][:20], sep="\n  ")
    else:
        print(f"scored {res.get('n_scored')}, reported only {res.get('n_reported_only')}; turn trials "
              f"{res.get('turn_trials')}, failures {res.get('turn_failures')}")
    if a.no_artifacts:
        print("artifact SHA-256 check: SKIPPED (--no-artifacts)")
    if a.full:
        print("---- regenerated report ----")
        print(text)
        print("---- end of report ----")

    mine = json.loads(json.dumps(res, default=list))
    same_json = mine == committed_json
    same_md = committed_md == text + "\n"
    print(f"result equal to committed {G2_DIR.as_posix()}/verdict.json: {same_json}")
    if not same_json:
        for k in sorted(set(mine) | set(committed_json)):
            if mine.get(k) != committed_json.get(k):
                print(f"  differs: {k}: {str(mine.get(k))[:200]} | committed: {str(committed_json.get(k))[:200]}")
    print(f"report text equal to committed {G2_DIR.as_posix()}/VERDICT.md: {same_md}")
    if not same_md:
        show_diff(committed_md, text + "\n", "VERDICT.md (committed)", "regenerated", a.max_diff)

    code_probs: list[str] = []
    git_missing = False
    if a.skip_git_check:
        print("frozen-path check: SKIPPED (--skip-git-check); the documented verdict also runs it")
    else:
        fz = frozen_path_check(repo, manifest)
        print_frozen(fz)
        code_probs = code_problems_readonly(fz)
        git_missing = fz["error"] is not None
        print("  documented verdict with its code check would be: "
              + ("unchanged" if not code_probs else "INVALID (the problems above are added)"))

    print(f"no-write check of {G2_DIR.as_posix()}: " + ("OK, nothing changed" if not changes else
                                                       f"FAILED, {len(changes)} change(s)"))
    for c in changes[:20]:
        print("  " + c)
    rss = peak_rss_mb()
    print(f"wall {time.time() - t0:.1f} s" + (f"; peak RSS {rss:.0f} MB" if rss is not None else ""))
    if not (same_json and same_md) or changes:
        code = EXIT_DIFF
    elif git_missing:
        code = EXIT_MISSING
    elif code_probs:
        code = EXIT_DIFF
    else:
        code = EXIT_SAME
    print(f"exit {code}")
    return code


if __name__ == "__main__":
    sys.exit(main())
