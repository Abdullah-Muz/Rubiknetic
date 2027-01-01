"""The list "post_pilot_commits" of the pre-registration (section 0, decided as F1): every commit since round 2's launch (2276c24) that touches a frozen path, by git and not by hand. Read-only.

  python -B frozen_commits.py --repo STATE [--to COMMIT] [--from 2276c24]
STATE: the freeze commit, or the trial state of apply_r4.sh; the frozen paths are read from its run.py. For every commit it says which row it carries out and whether it can raise the chance to pass. That judgement is made by a person (KNOWN
below); a commit without one is named and the exit code is 1, so the list cannot go stale unnoticed. Exit: 0 every commit is judged, 1 not, 2 git or run.py unreadable.
"""
from __future__ import annotations

import argparse
import ast
import subprocess
import sys
from pathlib import Path

RUN = "experiments/E9_scored_g4/run.py"
D64 = ("P-239, P-278", "no", "checks of the plans, before any scored plan exists")
KNOWN = {   # commit: (row, can it raise the chance to pass, why). INFERENCE of the author of this list; a second reader should go through it
    "c5edce06": ("P-192, discrepancies D-4, D-6, D-7", "no", "a stop can be stated, which makes a NOT PASSED final; comments"),
    "11eb92d8": ("P-199", "no", "comments in criteria.py; the candidate text"),
    "1c72db67": ("P-211, P-212 (3)", "YES", "one-layer grips only, chosen after round 2 had failed with the other grip"),
    "27e612e1": D64, "c2bb7cd9": D64, "29da60e6": D64, "162dc169": D64, "f6f64606": D64, "e5d68dc2": D64, "87774f15": D64, "f984f1c4": D64,
    "3446904e": ("P-277, P-281, P-288", "YES", "aiming and the more patient drop check: made to pass more often"),
    "1f773d88": ("P-277", "no", "both judges stricter"),
    "4a097dc2": ("P-295, P-296", "YES", "a planned-fault tour passes that would have failed; decided after such a trial was seen"),
    "9b85bcfd": ("P-277, P-278", "no", "gap check at the turned targets"), "4c1a068f": ("P-277, P-278", "no", "cube and arm B where the robot puts them"), "d1004d94": ("P-278", "no", "infinite values refused"),
    # step 3 of FREEZE_PROCEDURE_R4.md, on main before the first scored plan
    "f7d91315": ("P-278, P-299, P-300, rule 1", "YES", "A1R4 to A4 and Y2: a drawn tour that touches, or has a target out of reach, is replaced by the next draw; flown as it is, it would very likely fail or could not pass"),
    "099d17db": ("P-306, P-307", "no", "the scored list and the gaps of its plans, as the rules give them: 30 first draws, none replaced"),
    "b0f283ff": ("P-310", "no", "that gap result set aside (it named three files with Windows line ends) and its list taken back"),
    "7a1307bc": ("P-310", "no", "all gaps measured again: every value equal; the list made again, only the checksum of the gap result differs"),
    # the second judge, frozen since P-300 (rule 4). A pass needs both judges, so it can only take one away
    "24a4f3b0": ("P-300", "no", "the second judge itself, written apart from the first"), "bb87c1f4": ("P-300", "no", "second judge, after its first review"),
    "2a50f194": ("P-297, P-300, P-303 (1)", "YES", "second judge: a failed turn of TF3 or TF4 that came out as asked but outside the limits is accepted now, as by the first judge; before, the tour failed. Its other changes are stricter: a program error and a void start fail the tour, a missed detection fails S1"),
    "cc6dd7b2": ("P-297, P-300", "no", "second judge, after its reader"),
}
FREEZE = (  # what the freeze commit itself brings: patches of APPLY_ORDER_R4.md
    ("FC4A, RW4A", "P-300, rule 6", "YES", "after 120 hours the run goes on; stopped there, it would be NOT PASSED"),
    ("RW7", "P-300, rule 6", "both ways", "an interruption from outside is always resumed; a crash of our own, or a second one without a shown cause, ends the run"),
    ("01R, 02", "P-202 (2)", "no", "a stopped run without a failure becomes NOT PASSED instead of INCOMPLETE; further checks"),
    ("04R4, 05R4, 06R4, 09R4, S1R4", "P-202, P-204, P-206", "no", "names of causes only"),
    ("03R, 07, 08, SC1_01, SC1_02, FC1, B1 to B5, C1R4", "P-202, P-212, P-217, P-278", "no", "tools, tests, one more check of the grip"),
    ("E1R4", "P-303 (5)", "no", "can only refuse a start"),
    ("Y3a, Y3b, Y3d, Y6", "P-300, rules 2, 3, 4 and 6", "no", "Y3a: NOT PASSED in place of INVALID; Y3b and Y6 can only fail a tour or the run; Y3d freezes the second judge"),
    ("Y7", "P-300, rule 6", "no", "a crash of our own or a second unexplained stop is NOT PASSED by the program, too; a lost tour without a repeat is no PASS"),
    ("Y9", "P-300, rule 6; P-303 (5)", "YES", "after a power cut in the middle of a line the run can be resumed; until then it would have ended there"),
    ("Y10", "P-300, rule 6", "no", "words of the line at 120 hours"),
    ("Y11", "P-300, rule 6; P-303 (5)", "YES", "after a power cut while a re-run is logged the re-runs can go on; before, the run would have read INVALID. Pinned threads and the refusal of python -O can only refuse"),
)
SKIP = ("trial: ", "STAND-IN: ")                                                 # commits of the trial itself


def commits(repo: Path, a: str, b: str) -> list[tuple[str, str, str]]:
    paths = next(ast.literal_eval(n.value) for n in ast.parse((repo / RUN).read_text(encoding="utf-8")).body if isinstance(n, ast.Assign) and any(getattr(t, "id", None) == "FROZEN_PATHS" for t in n.targets))
    out = subprocess.run(["git", "--no-optional-locks", "-C", str(repo), "log", "--no-merges", "--reverse", "--format=%h%x09%cs%x09%s", "--abbrev=8", f"{a}..{b}", "--", *paths], capture_output=True, text=True, encoding="utf-8", check=True).stdout
    return [tuple(x.split("\t", 2)) for x in out.splitlines() if not x.split("\t", 2)[2].startswith(SKIP)]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--from", dest="a", default="2276c24")
    ap.add_argument("--to", dest="b", default="HEAD")
    x = ap.parse_args(argv)
    try:
        found = commits(x.repo, x.a, x.b)
    except (OSError, StopIteration, SyntaxError, subprocess.CalledProcessError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    print("| Commit | Day | What | Row | Can it raise the chance to pass? |\n|---|---|---|---|---|")
    for h, day, what in found:
        row, can, why = KNOWN.get(h, ("**NOT JUDGED**", "**NOT JUDGED**", ""))
        print(f"| `{h}` | {day} | {what[:90].replace('|', '/')} | {row} | {can}{': ' + why if why else ''} |")
    for what, row, can, why in FREEZE:
        print(f"| the freeze commit | | {what} | {row} | {can}: {why} |")
    new = [h for h, *_ in found if h not in KNOWN]
    print(f"\n{len(found)} commits, {len(new)} not judged" + (": " + ", ".join(new) if new else ""), file=sys.stderr)
    return 1 if new else 0


if __name__ == "__main__":
    sys.exit(main())
