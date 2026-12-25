"""D47 step 24 (DEVELOPMENT; UNSCORED): may the trial with several camera setups start, or go on, now? Used by step24_run.py before every start. STEP24_R6_PROTOCOL.md section 6. Starts nothing, renders nothing, opens no label.
  python step24_gate.py R6 --approval P-NNN [P-MMM] --reader-agreed COMMIT      0: go; 3: not now; 4: not allowed"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import step18_render_plan as P  # noqa: E402
import step20_code_state as CS  # noqa: E402
import step20_gate as G  # noqa: E402
import step23_gate as G23  # noqa: E402
import step24_plan as PL  # noqa: E402

RULES = {"R6": {"yes": ("run_rigs.sh R6", "three moved camera setups"), "protocol": "STEP24_R6_PROTOCOL.md", "reader": "docs/REVIEW_R6_PREPARATION.md",
                "before": ("results_step24_r6_poses.json", "results_step24_rehearsal.json", "results_step23_r5_score.json", "results_step23_r5_moved.json")}}
R5_COMMIT = "36da2c94"                                                   # the code with which R5 was judged
R5_FILES = tuple(f"{G.REL}/{x}.py" for x in ("render_step18", "step18_render_plan", "step20_pictures", "step20_score_r1", "step23_score", "step23_verdict", "robot_fk", "render_probe"))


def reader_agrees(commit: str, protocol: str, file: str, before) -> tuple[str, str]:
    """("", the commit that the second reader has read), or (the reason why not, ""). His file at ``commit`` names this protocol and that commit; since then no program and no list has changed."""
    name = CS.blob((HERE / protocol).read_bytes())[:12]
    want = f"needs the second reader's line in {file}: \"agree: protocol {name}, code COMMIT-HE-READ\"; then --reader-agreed COMMIT-OF-HIS-FILE"
    if not re.fullmatch(r"[0-9a-f]{7,40}", commit):
        return want, ""
    try:
        read = [m[1] for x in CS._git("show", f"{commit}:{file}").splitlines() if (m := re.match(rf"\W*agree: protocol {name}, code ([0-9a-f]{{7,40}})\b", x))]
        if not read:
            return want, ""
        changed = CS._git("diff", "--name-only", read[-1], "HEAD", "--", G.REL, "src/rubiknetic").split()
    except CS.subprocess.CalledProcessError:
        return want, ""
    late = [x for x in changed if x.endswith((".py", ".sh")) or x.rsplit("/", 1)[-1] in (*before, protocol)]
    return (f"changed after the second reader has read it: {late}", "") if late else ("", read[-1])


def _others(proc: Path):
    """(pid, whole command line) of every process that is not this one or one of its parents."""
    mine = P._ancestors(proc, os.getpid())
    for d in proc.iterdir():
        if d.name.isdigit() and int(d.name) not in mine:
            try:
                cmd = (d / "cmdline").read_bytes().decode(errors="replace").replace("\0", " ").strip()
            except OSError:
                continue
            if cmd:
                yield int(d.name), cmd


def steps_alive(proc: Path = Path("/proc")) -> list[str]:
    """Steps or watchers of step 24 that run now, also without their watcher. The whole command line is looked at; ``live_runners`` cuts it."""
    return [f"{pid}: {m[0]}" for pid, cmd in _others(proc) if (m := re.search(r"step24_(run|render|verdict|score|rehearsal)\.py.*", cmd)) and "python" in cmd]


def heavy(seconds: float = 1.0, cpu: float = 0.25, mb: int = 1000, proc: Path = Path("/proc")) -> list[str]:
    """Programs in WSL, not of this project, that use a quarter of a processor or 1 GB now. A hint for the person who starts, never a reason to refuse: programs in Windows are not seen, nor is one that pauses."""
    def ticks(pid: int) -> tuple[int, int] | None:
        try:
            x = (proc / str(pid) / "stat").read_text().rsplit(")", 1)[1].split()
            return int(x[11]) + int(x[12]), int(x[21]) * os.sysconf("SC_PAGE_SIZE") // 2 ** 20
        except (OSError, IndexError, ValueError):
            return None
    first = {pid: (cmd, ticks(pid)) for pid, cmd in _others(proc) if "rubiknetic" not in cmd.lower()}
    time.sleep(seconds)
    out = []
    for pid, (cmd, a) in first.items():
        b = ticks(pid)
        if a and b:
            use = (b[0] - a[0]) / os.sysconf("SC_CLK_TCK") / seconds
            if use >= cpu or b[1] >= mb:
                out.append(f"process {pid}, {100 * use:.0f} % of a processor, {b[1]} MB: {cmd[:60]}")
    return out


def programs_since(commit: str) -> list[str]:
    """Programs that were changed after ``commit``."""
    try:
        return [x for x in CS._git("diff", "--name-only", commit, "HEAD", "--", G.REL, "src/rubiknetic").split() if x.endswith((".py", ".sh"))]
    except CS.subprocess.CalledProcessError:
        return [f"commit {commit or 'missing'} is unknown"]


def changed_since(commit: str, files) -> list[str]:
    tree = {x.split("\t", 1)[1]: x.split()[2] for x in CS._git("ls-tree", commit, "--", *files).splitlines()}
    return [f for f in files if tree.get(f) != CS.blob((CS.REPO / f).read_bytes())]


def gate(trial: PL.Trial, numbers: list[str], reader: str, log: str | None = None) -> tuple[int, list[str], str]:
    """(0 go, 3 not now, 4 not allowed; reasons; the commit that the second reader has read)."""
    r = RULES[trial.name]
    log = P.main_decision_log(P.MAIN_REPO) if log is None else log
    text = G23.user_rows(log, numbers)
    never = [f"no row of the user's own decision among {numbers} says \"{w}\"" for w in r["yes"] if w not in text]
    if not P.pr3_closing_row(log):
        never.append("PR3 is not closed in the decision log on main")
    why, read = reader_agrees(reader, r["protocol"], r["reader"], r["before"])
    never += [why] if why else []
    never += [f"{x} is missing or not committed" for x in (r["protocol"], *r["before"], "run_rigs.sh", "step24_run.py", G.ROBOT_LIST.name) if not G.committed(x)]
    f = HERE / "results_step24_rehearsal.json"
    if f.exists():
        d = json.loads(f.read_text(encoding="utf-8"))
        if d.get("ok") is not True:
            never.append("the rehearsal did not pass")
        elif x := programs_since(d.get("commit", "")):
            never.append(f"the rehearsal was made with other programs: {x}")
    if x := G23.d5_changed():
        never.append(f"not the d5 of {G23.D5_COMMIT}: {x}")
    if x := changed_since(R5_COMMIT, R5_FILES):
        never.append(f"not the programs of R5: {x}")
    if x := G23.uncommitted():
        never.append(f"uncommitted code: {x}")
    if G.ROBOT_LIST.exists() and json.loads(G.ROBOT_LIST.read_text())["files"] != G.robot_files(G.robot_root()):
        never.append("the robot model or a mesh is not the recorded one")
    if never:
        return 4, never, ""
    later = ["a run of this project is active: " + x for x in P.live_runners()]
    if G.other_project() and G23.BESIDE not in text:
        later.append(f"the user's other project is running, and his rows do not say \"{G23.BESIDE}\"")
    if P.available_gb() < P.MEM_MIN_GB:
        later.append(f"{P.available_gb():.1f} GB available, {P.MEM_MIN_GB} needed")
    return (3, later, "") if later else (0, [], read)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("trial", choices=sorted(RULES))
    ap.add_argument("--approval", nargs="+", default=[])
    ap.add_argument("--reader-agreed", default="", metavar="COMMIT")
    a = ap.parse_args()
    code, why, _ = gate(PL.TRIALS[a.trial], a.approval, a.reader_agreed)
    print({0: "GO", 3: "NOT NOW", 4: "NOT ALLOWED"}[code], *why, sep="\n  ")
    return code


if __name__ == "__main__":
    sys.exit(main())
