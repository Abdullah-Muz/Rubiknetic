"""Reviewer's attacks on Y8 (run_scored.sh). In the trial state: see REVIEW_R4.md, section 'Reading of Y7 to Y10'."""
import sys
from pathlib import Path
ROOT = Path.cwd(); sys.path[:0] = [str(ROOT), str(ROOT / "experiments/E9_scored_g4")]
import pytest
import test_run_scored as T
from test_run_scored import _repo, _env, _launch, _say, _w, LOGS, BUG, CUT, OUT, _starts
CASES = [
 ("segfault, exit 139, word outside", "start 1: commit abc\nstart1 exit 139\n", [OUT], 1),
 ("INTERRUPTED by our own ImportError, word outside", CUT % "ImportError: a bug", [OUT], 1),
 ("numpy's MemoryError in the runner, word outside", BUG % "numpy._core._exceptions._ArrayMemoryError: Unable to allocate 2 GiB", [OUT], 1),
 ("BlockingIOError (no process could be made), word outside", BUG % "BlockingIOError: [Errno 11] Resource temporarily unavailable", [OUT], 1),
 ("tours could not begin: disk full by others, word outside", CUT % "OSError: model load failed 3 times: ['OSError: [Errno 28] No space left on device']", [OUT], 1),
 ("inside with a blank before it, outside on the next line", CUT % "BrokenProcessPool: x", [" start 1: inside | segfault", OUT], 1),
 ("Inside written with a capital", CUT % "BrokenProcessPool: x", ["start 1: Inside | segfault", OUT], 1),
 ("ValueError with a line 'OSError: disk' in its text", BUG % "ValueError: file said:\nOSError: disk", [OUT], 1),
 ("own error, no exit line (window closed)", "start 1: commit abc\nTraceback (most recent call last):\nValueError: a bug\n", [OUT], 1),
 ("one not shown for start 1, now start 2 not shown", CUT % "x", ["start 1: not shown | a", "start 2: not shown | b"], 2),
 ("start 1 not shown, start 2 outside", CUT % "x", ["start 1: not shown | a", "start 2: outside | b"], 2)]
@pytest.mark.parametrize("name, log, said, starts", CASES, ids=range(len(CASES)))
def test_x(tmp_path, name, log, said, starts):
    repo, fc = _repo(tmp_path); _w(repo, "experiments/E9_scored_g4/results/MANIFEST.json", "{}"); _w(repo, "experiments/E9_scored_g4/results/STARTS.txt", "{}\n" * starts)
    _w(repo, f"{LOGS}/start1.log", log); _say(repo, *said); r = _launch(repo, _env(tmp_path, repo, fc), "--resume")
    print(f"\n@@ {name}: " + ("RESUMED" if r.returncode == 0 else "refused: " + r.stderr.strip().splitlines()[-1][-170:]), end="")
def test_crash_before_line(tmp_path):
    repo, fc = _repo(tmp_path); _w(repo, "experiments/E9_scored_g4/results/MANIFEST.json", "{}"); _w(repo, "experiments/E9_scored_g4/results/STARTS.txt", "{}\n")
    _w(repo, f"{LOGS}/start1.log", CUT % "BrokenProcessPool: x"); _w(repo, f"{LOGS}/start2.log", "Fatal Python error: Segmentation fault\nstart2 exit 139\n"); _say(repo, OUT); r = _launch(repo, _env(tmp_path, repo, fc), "--resume")
    print("\n@@ a resume that itself crashed (exit 139) before its line in STARTS.txt, nothing stated: " + ("RESUMED" if r.returncode == 0 else "refused: " + r.stderr.strip()[-150:]), end="")
