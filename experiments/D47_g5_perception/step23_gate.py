"""D47 step 23, R5 (DEVELOPMENT; UNSCORED): may this step start now? Used by run_r5.sh. STEP23_R5_PROTOCOL.md section 5. Starts nothing, renders nothing, opens no label (only asks whether files are committed).

  python step23_gate.py STEP --approval P-NNN [P-NNN] --reader-agreed COMMIT     exit 0: go; 3: not now, ask again later; 4: not allowed
      P-NNN: the user's own rows (R5 may run; the 1 mm line is dropped; one camera moved on purpose). Every step also needs the commit of the second reader's word.
  python step23_gate.py status"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import step18_render_plan as P  # noqa: E402
import step20_code_state as CS  # noqa: E402
import step20_gate as G  # noqa: E402

RENDERS = ("trial-render", "render-0", "render-1", "render-2", "moved-render")
MOVED = ("moved-render", "moved-verdict", "moved-score")
STEPS = ("trial-render", "trial", "render-0", "render-1", "render-2", "verdict", "score", *MOVED)
VERDICT, LEDGER, SCORE = "out/step18_s1_R5_p0+1_nominal.json", "out/step23_ledger.jsonl", "results_step23_r5_score.json"
MOVED_VERDICT, MOVED_SCORE = "out/step23_moved_nominal.json", "results_step23_r5_moved.json"
PROTOCOL, READER_FILE = "STEP23_R5_PROTOCOL.md", "docs/REVIEW_R5_PREPARATION.md"
BEFORE = (PROTOCOL, "results_step23_poses.json", "results_step23_rehearsal.json", "results_step20_r1_score_nominal.json")
D5_COMMIT = "585c3edc"
D5_FILES = tuple(f"{G.REL}/{x}.py" for x in ("step17_estimate", "step22_d5", "step18_rig_fit", "step19_native", "step19_accept", "step19_rigs", "sensor_noise")) + tuple(
    f"src/rubiknetic/perception/{x}.py" for x in ("edge_pose", "camera", "cube_model", "facelets"))
YES, YES_MOVED, BESIDE = ("run_r5.sh", "1 mm line is dropped"), "one camera moved on purpose", "beside the user's other project"


def user_rows(log: str, numbers: list[str]) -> str:
    """Text of the named rows that are the user's OWN decision. The standing approval (P-214) does not count."""
    out = []
    for line in log.splitlines():
        c = [x.strip() for x in line.strip().strip("|").split(" | ")]
        if len(c) >= 3 and c[0] in numbers and re.fullmatch(r"P-\d+", c[0]) and re.match(r"\**APPROVED \(USER DECISION 20\d\d-\d\d-\d\d\)", c[-1]):
            out.append(" ".join(c[1:-1]))
    return "\n".join(out)


def reader_agrees(commit: str) -> str:
    """Empty: the reader's file at this commit agrees with exactly this protocol and names the commit he has read, and since then no code and no list has changed. Otherwise the reason."""
    name = CS.blob((HERE / PROTOCOL).read_bytes())[:12]
    want = f"needs the second reader's line in {READER_FILE}: \"agree: protocol {name}, code COMMIT-HE-READ\"; then --reader-agreed COMMIT-OF-HIS-FILE"
    if not re.fullmatch(r"[0-9a-f]{7,40}", commit):
        return want
    try:
        lines = CS._git("show", f"{commit}:{READER_FILE}").splitlines()
        read = [m[1] for x in lines if (m := re.match(rf"\W*agree: protocol {name}, code ([0-9a-f]{{7,40}})\b", x))]
        if not read:
            return want
        changed = CS._git("diff", "--name-only", read[-1], "HEAD", "--", G.REL, "src/rubiknetic").split()
    except CS.subprocess.CalledProcessError:
        return want
    late = [x for x in changed if x.endswith((".py", ".sh")) or x.rsplit("/", 1)[-1] in BEFORE]
    return f"changed after the second reader has read it: {late}" if late else ""


def d5_changed() -> list[str]:
    """Files of finder, fit and checker that are not those of the counted test."""
    tree = {x.split("\t", 1)[1]: x.split()[2] for x in CS._git("ls-tree", D5_COMMIT, "--", *D5_FILES).splitlines()}
    return [f for f in D5_FILES if tree.get(f) != CS.blob((CS.REPO / f).read_bytes())]


def uncommitted() -> list[str]:
    """Every program of this experiment and of the package that is not the one of the last commit (also those that no gate loads, such as the scoring)."""
    out = []
    for x in CS._git("ls-tree", "-r", "HEAD", "--", G.REL, "src/rubiknetic").splitlines():
        meta, name = x.split("\t", 1)
        if name.endswith((".py", ".sh")) and not ((CS.REPO / name).exists() and CS.blob((CS.REPO / name).read_bytes()) == meta.split()[2]):
            out.append(name)
    return out


def trial_problems() -> list[str]:
    out = [f"{n} is missing or not committed" for n in ("out/step23_trial.json", "out/step23_trial_ok.json") if not G.committed(n)]
    if not out and json.loads((HERE / "out/step23_trial_ok.json").read_text(encoding="utf-8")).get("ok") is not True:
        out.append("the trial of R5 did not pass")
    return out


def order(step: str) -> list[str]:
    """What is missing before ``step``; empty: it is the next one."""
    trial = G.rendered("step18_T5_p0")
    parts = [G.rendered(f"step18_R5_p{p}") for p in range(3)]
    n = {"trial-render": 0, "trial": 0, "render-0": 0, "render-1": 1, "render-2": 2}.get(step, 3)
    need = [*BEFORE, *([] if step == "trial-render" else trial), *[x for p in parts[:n] for x in p], *([VERDICT, LEDGER] if step in ("score", *MOVED) else []), *([SCORE] if step in MOVED else []),
            *(G.rendered("step18_R5M_p0") if step in MOVED[1:] else []), *([MOVED_VERDICT] if step == "moved-score" else [])]
    out = [f"{x} is missing or not committed" for x in need if not G.committed(x)] + G.trial_problems()
    if step not in ("trial-render", "trial"):
        out += trial_problems()
    f = HERE / "results_step23_rehearsal.json"
    if f.exists() and json.loads(f.read_text(encoding="utf-8")).get("ok") is not True:
        out.append("the rehearsal did not pass")
    done = {"trial-render": "out/step18_T5_p0_inputs.json", "trial": "out/step23_trial.json", "render-0": "out/step18_R5_p0_inputs.json", "render-1": "out/step18_R5_p1_inputs.json",
            "render-2": "out/step18_R5_p2_inputs.json", "verdict": VERDICT, "score": SCORE, "moved-render": "out/step18_R5M_p0_inputs.json", "moved-verdict": MOVED_VERDICT, "moved-score": MOVED_SCORE}[step]
    if (HERE / done).exists():
        out.append(f"this step is done ({done} exists)")
    return out


def gate(step: str, numbers: list[str], reader: str = "", log: str | None = None) -> tuple[int, list[str]]:
    log = P.main_decision_log(P.MAIN_REPO) if log is None else log
    text = user_rows(log, numbers)
    never = [f"no row of the user's own decision among {numbers} says \"{w}\"" for w in (*YES, *((YES_MOVED,) if step in MOVED else ())) if w not in text]
    if not P.pr3_closing_row(log):
        never.append("PR3 is not closed in the decision log on main")
    if why := reader_agrees(reader):                                     # before every step, not only the renders
        never.append(why)
    never += order(step)
    if x := d5_changed():
        never.append(f"not the d5 of {D5_COMMIT}: {x}")
    if x := uncommitted():
        never.append(f"uncommitted code: {x}")
    if not (G.committed("run_r5.sh") and G.committed("step23_gate.py")):
        never.append("run_r5.sh or step23_gate.py is not committed")
    if step in RENDERS:
        if not G.committed(G.ROBOT_LIST.name):
            never.append(f"{G.ROBOT_LIST.name} is missing or not committed")
        elif json.loads(G.ROBOT_LIST.read_text())["files"] != G.robot_files(G.robot_root()):
            never.append("the robot model or a mesh is not the recorded one")
    if never:
        return 4, never
    later = ["a run of this project is active: " + x for x in P.live_runners()]
    if G.other_project() and BESIDE not in text:
        later.append(f"the user's other project is running, and his rows do not say \"{BESIDE}\"")
    need = max(G.MIN_MB, 1024 * P.MEM_MIN_GB) if step in RENDERS else G.MIN_MB
    free = 1024 * P.available_gb()
    if free < need:
        later.append(f"{free:.0f} MB available, {need:.0f} MB needed")
    return (3, later) if later else (0, [])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=(*STEPS, "status"))
    ap.add_argument("--approval", nargs="+", default=[])
    ap.add_argument("--reader-agreed", default="", metavar="COMMIT")
    a = ap.parse_args()
    if a.step == "status":
        for s in STEPS:
            print(f"{s:13s}", order(s) or "NEXT, or possible now")
        print("d5 as counted:", not d5_changed())
        return 0
    code, why = gate(a.step, a.approval, a.reader_agreed)
    print(f"other project ({G.OTHER_PROJECT}): {G.other_project()} processes, not ours, not touched")
    print({0: "GO", 3: "NOT NOW", 4: "NOT ALLOWED"}[code], *why, sep="\n  ")
    return code


if __name__ == "__main__":
    sys.exit(main())
