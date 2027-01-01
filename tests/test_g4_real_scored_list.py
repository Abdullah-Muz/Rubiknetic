"""The REAL registered list of the scored G4 tours and the REAL gap result of its plans (P-307, P-310); every other test of them uses made-up ones. No simulation, no MuJoCo, standard library only.

Why: the first gap result named three planner files by the checksum they had with Windows line ends in one folder. All tests passed, and yet the scored start was refused in every fresh clone (patches/r4/FREEZE_LAST_LOOK_2026-12-31.md, finding 1).
Compared is with what GIT holds, not only with the files that lie here: so a wrong checksum is found in the very folder in which it was made."""
import hashlib
import importlib
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
SL = importlib.import_module("experiments.E9_scored_g4.scored_list")
GAPS = REPO / SL.GAP_RESULT_FILE
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731


def held_by_git(path: str) -> bytes:
    r = subprocess.run(["git", "-c", "safe.directory=*", "--no-optional-locks", "-C", str(REPO), "cat-file", "blob", f"HEAD:{path}"], capture_output=True)
    assert r.returncode == 0, f"git gives no answer about {path} (a worktree made by Windows git cannot be read from Linux: use a clone): {r.stderr.decode(errors='replace')[:200]}"
    return r.stdout


def other_than_git(result: Path) -> list:
    files = json.loads(result.read_bytes())["body"]["inputs"]["planner_files"]
    assert len(files) > 40, "the result names too few planner files"
    return sorted(f for f, h in files.items() if sha(held_by_git(f)) != h)


def test_the_gap_result_names_every_planner_file_as_git_holds_it():
    assert other_than_git(GAPS) == []


def test_the_first_result_with_windows_line_ends_is_found():
    """The proof that the test above sees the fault: the first result, kept for this, fails in exactly the three files of P-310."""
    assert other_than_git(GAPS.with_name("scored_g4_gaps_1.json")) == ["experiments/D26_handoff_pilot/tour_plan.py", "experiments/D26_handoff_pilot/transit.py", "experiments/E7_scored_m7/run.py"]


def test_the_second_measurement_changed_no_gap():
    a, b = (json.loads(p.read_bytes())["body"] for p in (GAPS, GAPS.with_name("scored_g4_gaps_1.json")))
    assert all(a[k] == b[k] for k in ("plans", "summary", "settings", "table_sha256")) and len(a["plans"]) == 30


def test_the_real_list_keeps_every_rule():
    f = SL.SCORED_TRIALS_FILE
    doc = json.loads(f.read_bytes())
    assert sha(held_by_git(Path(f).relative_to(REPO).as_posix())) == sha(f.read_bytes()), "the list here is not the one that git holds"
    assert doc["gap_check"]["result_sha256"] == sha(GAPS.read_bytes()) == sha(held_by_git(SL.GAP_RESULT_FILE))
    assert SL.undecided() == [] and SL.list_problems(doc, REPO, SL.current_rules()) == []
