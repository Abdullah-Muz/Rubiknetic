"""D47 step 20 (DEVELOPMENT; UNSCORED): may this step of R1 start now? Used by run_r1.sh. Reads the decision log on main, the process list, free memory, the
files of earlier steps and the checksums of the robot model. Starts nothing, renders nothing, opens no label (only asks whether files are committed).

  python step20_gate.py STEP --approval P-xxx [--looked]     exit 0: go; 3: not now, ask again later; 4: not allowed in this state
  python step20_gate.py status                               what is done so far
  python step20_gate.py robot-files                          writes the checksums of the robot model (once, before the trial)"""
from __future__ import annotations

import argparse
import hashlib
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

OUT, REL = HERE / "out", "experiments/D47_g5_perception"
ROBOT_LIST = HERE / "results_step20_robot_files.json"
STEPS = ("trial", "walk", "set-a", "fit-a", "set-b", "fit-ab", "score")
RENDERS = ("trial", "set-a", "set-b")
MIN_MB = 5000
OTHER_PROJECT = "polypanda"


def approval_row(log: str, number: str) -> bool:
    """The user's OWN decision that names this launcher. The standing approval (P-214) is not enough (protocol section 10.6)."""
    for line in log.splitlines():
        c = [x.strip() for x in line.strip().strip("|").split(" | ")]
        if len(c) >= 3 and c[0] == number and re.fullmatch(r"P-\d+", number):
            return bool(re.match(r"\**APPROVED \(USER DECISION 20\d\d-\d\d-\d\d\)", c[-1])) and "run_r1.sh" in " ".join(c[1:-1])
    return False


# ------------------------------------------------------------------------------------------- files
def robot_files(root: Path) -> dict:
    """{path below third_party_cad/robot: sha256} of the model file, its gripper calibration and every mesh it names."""
    x = root / "generated/xarm7_g2_1305+.xml"
    names = sorted({f"generated/{x.name}", "generated/xarm7_g2_1305+_gripper_calibration.json", *re.findall(r'file="([^"]+)"', x.read_text(encoding="utf-8"))})
    return {n: hashlib.sha256((root / n).read_bytes()).hexdigest() for n in names}


def robot_root() -> Path:
    for r in (CS.REPO, Path("/mnt/c/dev/Rubiknetic")):
        if (r / "third_party_cad/robot/generated").exists():
            return r / "third_party_cad/robot"
    raise SystemExit("robot model not found")


def committed(name: str) -> bool:
    """Is this file of the experiment folder there and the same as in the last commit?"""
    f = HERE / name
    if not f.exists():
        return False
    line = CS._git("ls-tree", "HEAD", "--", f"{REL}/{name}").split()
    return len(line) > 2 and line[2] == CS.blob(f.read_bytes())


def rendered(stem: str) -> list[str]:
    return [f"out/{stem}_{x}" for x in ("inputs.json", "labels.json", "render_log.txt")] + [f"{stem}_manifest.json"]


def verdict(parts: str) -> str | None:
    f = OUT / f"step18_s1_R1_p{parts}_nominal.json"
    return json.loads(f.read_text(encoding="utf-8"))["status"] if f.exists() else None


# ------------------------------------------------------------------------------------------- order
def order(step: str, looked: bool) -> list[str]:
    """What is missing before ``step``; empty: it is the next one."""
    a, ab = verdict("0"), verdict("0+1")
    led = "out/step18_s1_ledger.jsonl"
    need = {"trial": [], "walk": [*rendered("step18_T_p0"), "out/step20_trial_ok.json"], "set-a": ["out/step20_trial_ok.json", "out/step20_walk_ok.json"],
            "fit-a": rendered("step18_R1_p0"), "set-b": ["out/step18_s1_R1_p0_nominal.json", led], "fit-ab": [*rendered("step18_R1_p1"), "out/step18_s1_R1_p0_nominal.json", led],
            "score": ["out/step18_s1_R1_p0_nominal.json", led] + ([] if a == "CALIBRATED" else ["out/step18_s1_R1_p0+1_nominal.json"])}[step]
    out = [f"{n} is missing or not committed" for n in need if not committed(n)]
    done = {"trial": "out/step20_trial_ok.json", "walk": "out/step20_walk_ok.json", "set-a": "out/step18_R1_p0_inputs.json", "fit-a": "out/step18_s1_R1_p0_nominal.json",
            "set-b": "out/step18_R1_p1_inputs.json", "fit-ab": "out/step18_s1_R1_p0+1_nominal.json", "score": "results_step20_r1_score_nominal.json"}[step]
    if (HERE / done).exists():
        out.append(f"this step is done ({done} exists)")
    if step == "set-a" and not looked:
        out.append("look at the four trial pictures first, then add --looked")
    if step in ("set-b", "fit-ab") and a != "NOT_CALIBRATED":
        out.append("set B is used only after d3 refused set A")
    if step == "score" and a != "CALIBRATED" and ab is None:
        out.append("no final verdict yet")
    return out


def gate(step: str, number: str, looked: bool, log: str | None = None) -> tuple[int, list[str]]:
    log = P.main_decision_log(P.MAIN_REPO) if log is None else log
    never = [] if approval_row(log, number) else [f"{number} on main is not the user's own decision for run_r1.sh"]
    if not P.pr3_closing_row(log):
        never.append("PR3 is not closed in the decision log on main")
    never += order(step, looked)
    code = CS.code_state()
    if not code["clean"]:
        never.append(f"uncommitted code: {code['differs']}")
    if not committed("run_r1.sh"):
        never.append("run_r1.sh is changed or not committed")
    if step in RENDERS:
        if not committed(ROBOT_LIST.name):
            never.append(f"{ROBOT_LIST.name} is missing or not committed")
        elif json.loads(ROBOT_LIST.read_text())["files"] != robot_files(robot_root()):
            never.append("the robot model or a mesh is not the recorded one")
    if never:
        return 4, never
    later = ["a run of this project is active: " + x for x in P.live_runners()]
    need = max(MIN_MB, 1024 * P.MEM_MIN_GB) if step in RENDERS else MIN_MB               # the render guard of the protocol asks for 6 GB
    free = 1024 * P.available_gb()
    if free < need:
        later.append(f"{free:.0f} MB available, {need:.0f} MB needed")
    return (3, later) if later else (0, [])


def other_project(proc: Path = Path("/proc")) -> int:
    n = 0
    for d in proc.iterdir():
        try:
            n += d.name.isdigit() and OTHER_PROJECT in (d / "cmdline").read_bytes().decode(errors="replace").lower()
        except OSError:
            pass
    return n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=(*STEPS, "status", "robot-files"))
    ap.add_argument("--approval", default="")
    ap.add_argument("--looked", action="store_true")
    a = ap.parse_args()
    if a.step == "robot-files":
        if ROBOT_LIST.exists():
            print("written already")
            return 4
        ROBOT_LIST.write_text(json.dumps({"what": "robot model of the R1 renders, below third_party_cad/robot (not in git)", "files": robot_files(robot_root())}, indent=1) + "\n",
                              encoding="utf-8", newline="\n")
        return 0
    if a.step == "status":
        for s in STEPS:
            print(f"{s:7s}", order(s, True) or "NEXT, or possible now")
        return 0
    code, why = gate(a.step, a.approval, a.looked)
    print(f"other project ({OTHER_PROJECT}): {other_project()} processes, not ours, ignored and not touched")
    print({0: "GO", 3: "NOT NOW", 4: "NOT ALLOWED"}[code], *why, sep="\n  ")
    return code


if __name__ == "__main__":
    sys.exit(main())
