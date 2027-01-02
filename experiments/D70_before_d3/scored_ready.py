"""Before the scored G4 run: is everything as the start sheet asks (SCORED_START_SHEET.md, section 1)? It only reads: no start, no file written, nothing fetched into the folder. Standard library only.

  python -B experiments/D70_before_d3/scored_ready.py --row P-NNN        in /mnt/c/dev/Rubiknetic, in WSL; --row: the row with the user's yes to the scored run. Exit 0: everything that a program can see is in order; 1: not

The frozen launcher (run_scored.sh) has no such look: it checks and then starts at once, and it asks for no row, no step 13 and no D-3. What it checks is asked here again, so that nothing surprises at the start.
Not seen by this program: whether the user was really asked, whether the windows stay open, Windows updates, what the user knows."""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.metadata
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
E9 = "experiments/E9_scored_g4"
FREEZE = "caa08d32bbc847d142f4116644d160e6597dde91"
SLIDE_TOOL = ("g5-slide-blind-test", "0ca55ca96fd18851ab9e017e6b2d245729be68c6")                        # P-309
READING = "experiments/D36_pilot_report/results/d3_fault_smoke_reading.json"
EVIDENCE = "/mnt/c/dev/g4_scored_evidence"
ALLOWS = re.compile(r"^\| P-[0-9]+ \| \*\*[^*]*\bscored (?:G4 )?(?:run|test)\b[^*]*\bmay (?:be started|start)\b", re.I)      # as report_numbers.py (D71, 4ea7eb1f)


def constant(source: str, name: str):
    return next(ast.literal_eval(n.value) for n in ast.parse(source).body if isinstance(n, ast.Assign) and any(getattr(t, "id", None) == name for t in n.targets))


def git(repo: Path, *a: str) -> str:
    r = subprocess.run(["git", "--no-optional-locks", "-C", str(repo), *a], capture_output=True, text=True, timeout=900, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    if r.returncode:
        raise RuntimeError(f"git {a[0]}: {r.stderr.strip()[:200]}")
    return r.stdout.rstrip("\n")


def rows_of(log: str) -> dict:
    return {m[1]: x for x in log.splitlines() if (m := re.match(r"\| (P-[0-9]+) \|", x))}


def users_yes(rows: dict, number: str, word: str | None) -> str | None:
    """Why this row is no yes to the scored run, or None. ``word``: the last word of D-3's reading; if it is not ALL FIVE PASSED, the row has to name it (P-303 (1))."""
    x = rows.get(number)
    if x is None:
        return f"there is no row {number!r}"
    last = x.rstrip().rstrip("|").rsplit("|", 1)[-1]
    if not ALLOWS.search(x):
        return f"{number} does not begin with bold words that say that the scored run may be started"
    if "APPROVED" not in last or re.search("NOT APPROVED|STANDING", last, re.I):
        return f"{number} is not approved by the user"
    if FREEZE not in x:
        return f"{number} does not name the freeze commit in full"
    if word != "ALL FIVE PASSED" and (not word or word not in x or not re.search("planned-fault|D-3", x)):
        return f"D-3 says {word!r}, and {number} does not name that"
    return None


def d3_word(reading: dict | None) -> tuple[str | None, str]:
    """(the last word, what has to be told with it)."""
    if not isinstance(reading, dict):
        return None, "there is no reading of D-3"
    broke = reading.get("starts_that_broke_off")
    return reading.get("whole"), f"{reading.get('whole')}; starts that broke off: " + ("not in this reading" if broke is None else "; ".join(broke) or "none")


def recorders(commands: list, results: str) -> str | None:
    """Exactly one recorder, and the one for THIS run: the launcher asks only for the program's name."""
    got = [c for c in commands if any(x.endswith("scored_run_recorder.py") for x in c)]
    if len(got) != 1:
        return f"{len(got)} recorders are running, one is needed"
    how = dict(zip(got[0], got[0][1:]))
    if how.get("--results", "").rstrip("/") != results or not how.get("--out", "").startswith(EVIDENCE + "/"):
        return f"the recorder that runs is for another run: {how.get('--results')} -> {how.get('--out')}"
    return None


def commands() -> list:
    out = []
    for d in Path("/proc").iterdir():
        if d.name.isdigit() and int(d.name) != os.getpid():
            try:
                out.append([x for x in (d / "cmdline").read_bytes().decode("utf-8", "replace").split("\0") if x])
            except OSError:
                pass
    return [c for c in out if c]


def others(cmds: list, launcher: str) -> list:
    """Jobs that the launcher would refuse, by its own pattern."""
    rule = re.compile(re.search(r"RS_RE='([^']*seq_tour[^']*)'", launcher)[1])
    return [" ".join(c)[:120] for c in cmds if rule.search(" ".join(c))]


def looks(repo: Path, number: str):
    """(name, what is wrong or None, what was seen), one after the other; a look that breaks off is wrong, never silent."""
    read = lambda p: (repo / p).read_text(encoding="utf-8")  # noqa: E731
    run_py, launcher = read(f"{E9}/run.py"), read(f"{E9}/run_scored.sh")
    frozen, cmds, results = constant(run_py, "FROZEN_PATHS"), commands(), repo / E9 / "results"
    head = git(repo, "rev-parse", "HEAD")
    rows = rows_of(git(repo, "show", "HEAD:docs/DECISION_LOG.md"))
    reading = json.loads(read(READING)) if (repo / READING).is_file() else None
    word, told = d3_word(reading)
    heads = {}

    def github():
        heads.update({x.split("\t")[1].removeprefix("refs/heads/"): x.split("\t")[0] for x in git(repo, "ls-remote", "--heads", "origin").splitlines()})
        return None if heads.get("main") == head else f"GitHub's main is {heads.get('main', 'not there')[:12]}, here is {head[:12]}"

    def shapes():
        m = json.loads(read(f"{E9}/pilot_r4/run/results/MANIFEST.json"))
        want = {k: h for k, h in m["artifacts"].items() if k not in {t["plan"] for t in m["trials"]}}
        bad = [k for k, h in want.items() if not (repo / k).is_file() or hashlib.sha256((repo / k).read_bytes()).hexdigest() != h]
        return f"{len(bad)} of {len(want)} files of the robot are missing or differ: {bad[:3]}" if bad or len(want) != 41 else None

    def versions():
        here = {"python": platform.python_version(), **{m: importlib.metadata.version(m) for m in ("mujoco", "numpy", "scipy")}}
        bad = {k: (here[k], v) for k, v in constant(run_py, "PILOT_ENVIRONMENT").items() if here[k] != v}
        return f"other versions than round 4: {bad}" if bad else None

    def memory():
        free = int(re.search(r"^MemAvailable:\s+(\d+)", Path("/proc/meminfo").read_text(), re.M)[1]) / 1024 ** 2
        disk = shutil.disk_usage(repo).free / 1e9
        return None if free >= 2.0 and disk >= 5.0 else f"{free:.1f} GB of memory free (2.0 needed), {disk:.0f} GB of disk (5 needed)"
    step13 = [n for n, x in rows.items() if "STEP 13: PASS" in x and FREEZE[:8] in x]
    yield "folder", lambda: None if str(repo) == re.search(r"^REAL_REPO=(\S+)", launcher, re.M)[1] and git(repo, "rev-parse", "--abbrev-ref", "HEAD") == "main" else f"{repo}: the launcher flies only in its own folder, on main"
    yield "equal to GitHub", github
    yield "freeze", lambda: git(repo, "merge-base", "--is-ancestor", FREEZE, head) or (f"changed since the freeze: {x.splitlines()[:5]}" if (x := git(repo, "diff", "--name-only", FREEZE, head, "--", *frozen)) else None)
    yield "frozen files clean", lambda: (x := git(repo, "status", "--porcelain", "--", *frozen)) and f"{x.splitlines()[:5]}" or None
    yield "no changed file", lambda: (x := git(repo, "status", "--porcelain", "--untracked-files=no")) and f"{x.splitlines()[:5]}" or None
    yield "step 13", lambda: None if step13 else "no row says STEP 13: PASS for this freeze"
    yield "D-3", lambda: None if word == "ALL FIVE PASSED" or word and users_yes(rows, number, word) is None else told
    yield "the user's yes", lambda: users_yes(rows, number, word)
    yield "G5's slide test (P-309)", lambda: "the row is not in this commit" if "P-309" not in rows else None if heads.get(SLIDE_TOOL[0]) == SLIDE_TOOL[1] else f"branch {SLIDE_TOOL[0]} on GitHub is not {SLIDE_TOOL[1][:8]} any more: a further row must name the new version"
    yield "texts for the result", lambda: None if (repo / "experiments/D71_g4_result_texts/report_numbers.py").is_file() else "the page and report_numbers.py (g4-result-texts-review2) are not on main"
    yield "first start", lambda: None if not results.exists() and not (repo / E9 / "scored_logs").exists() else "results or scored_logs are there already: this is no first start (section 3 of the sheet)"
    yield "evidence branch", lambda: None if "g4-scored-evidence" in heads else "branch g4-scored-evidence is not on GitHub"
    yield "no other job", lambda: (x := others(cmds, launcher)) and f"{x[:3]}" or None
    yield "recorder", lambda: recorders(cmds, str(results))
    yield "recorder's stop file", lambda: f"{EVIDENCE}/STOP is there: a new recorder ends at once" if Path(EVIDENCE, "STOP").exists() else None
    yield "memory and disk", memory
    yield "robot files", shapes
    yield "versions", versions


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--row", required=True)
    ap.add_argument("--repo", type=Path, default=REPO)
    a, bad = ap.parse_args(argv), 0
    for name, look in looks(a.repo.resolve(), a.row):
        try:
            why = look()
        except Exception as e:  # noqa: BLE001  (what cannot be looked at is not in order)
            why = f"could not be looked at: {type(e).__name__}: {e}"
        bad += bool(why)
        print(f"{'NOT ' if why else ''}OK  {name}" + (f": {why}" if why else ""), flush=True)
    print(f"{bad} not in order; do not start" if bad else "all in order; nothing was started")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
