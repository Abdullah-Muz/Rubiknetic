"""D47 step 20 (DEVELOPMENT; UNSCORED): may this step of R1 start now? Used by run_r1.sh. Reads the decision log on main, the process list, free memory, the
files of earlier steps and the checksums of the robot model. Starts nothing, renders nothing, opens no label (only asks whether files are committed).

  python step20_gate.py STEP --approval P-232 P-235 [--looked --reader-agreed COMMIT]     exit 0: go; 3: not now, ask again later; 4: not allowed
      P-232: the user's yes for R1; P-235: his yes for the second rule of the trial check. set-a also needs the commit in which the second reader agrees.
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
RENDERS = ("set-a", "set-b")                                             # the trial is not rendered again (P-235)
MIN_MB = 5000
OTHER_PROJECT = "polypanda"
CHECK, READER_FILE = "step20_trial_check.py", "docs/REVIEW_R1_PREPARATION_2026-12-24.md"


def approval_row(log: str, number: str) -> bool:
    """The user's OWN decision that names this launcher. The standing approval (P-214) is not enough (protocol section 10.6)."""
    for line in log.splitlines():
        c = [x.strip() for x in line.strip().strip("|").split(" | ")]
        if len(c) >= 3 and c[0] == number and re.fullmatch(r"P-\d+", number):
            return bool(re.match(r"\**APPROVED \(USER DECISION 20\d\d-\d\d-\d\d\)", c[-1])) and "run_r1.sh" in " ".join(c[1:-1])
    return False


def second_rule_row(log: str, number: str) -> bool:
    """The user's own decision that the trial check is corrected after it stopped the run (P-235)."""
    for line in log.splitlines():
        c = [x.strip() for x in line.strip().strip("|").split(" | ")]
        if len(c) >= 3 and c[0] == number and re.fullmatch(r"P-\d+", number):
            return bool(re.match(r"\**APPROVED \(USER DECISION 20\d\d-\d\d-\d\d\)", c[-1])) and bool(re.match(r"\*\*R1: the trial check is corrected", c[1]))
    return False


def reader_agrees(commit: str) -> bool:
    """Does the second reader's file, at this commit, agree with exactly the committed trial check (its git name, first 12 signs)?"""
    if not re.fullmatch(r"[0-9a-f]{7,40}", commit):
        return False
    try:
        text = CS._git("show", f"{commit}:{READER_FILE}")
    except CS.subprocess.CalledProcessError:
        return False
    name = CS.blob((HERE / CHECK).read_bytes())[:12]
    return any(name in x and re.search(r"\bagree[sd]?\b", x, re.I) and not re.search(r"\b(not|disagree[sd]?)\b", x, re.I) for x in text.splitlines())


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


def trial_problems() -> list[str]:
    """Why the trial does not count as passed; empty: it does. The trial stopped once (2026-12-24), so only the second rule, made by the committed check on the same
    four pictures, opens the way (protocol section 11.1)."""
    names = ("out/step20_trial_rule2.json", "out/step20_trial_ok.json")
    if (HERE / names[0]).exists() and json.loads((HERE / names[0]).read_text(encoding="utf-8")).get("ok") is not True:
        return ["the trial failed by the second rule: STOP, there is no third rule"]
    out = [f"{n} is missing or not committed" for n in names if not committed(n)]
    if out:
        return out
    a, b = ((HERE / n).read_bytes() for n in names)
    r = json.loads(b)
    if a != b or r.get("rule") != 2 or r.get("ok") is not True or not all(r["tests"].values()) or len(r["tests"]) != 4:
        out.append("out/step20_trial_ok.json is not a pass of the second rule")
    if not committed(CHECK) or r.get("check_blob") != CS.blob((HERE / CHECK).read_bytes()):
        out.append("the trial was not judged by the committed trial check")
    if r.get("pictures_sha256") != json.loads((HERE / "step18_T_p0_manifest.json").read_text(encoding="utf-8"))["images_sha256"]:
        out.append("the trial result does not belong to the four stored pictures")
    return out


# ------------------------------------------------------------------------------------------- order
def order(step: str, looked: bool) -> list[str]:
    """What is missing before ``step``; empty: it is the next one."""
    a, ab = verdict("0"), verdict("0+1")
    led = "out/step18_s1_ledger.jsonl"
    need = {"trial": rendered("step18_T_p0"), "walk": rendered("step18_T_p0"), "set-a": ["out/step20_walk_ok.json"],
            "fit-a": rendered("step18_R1_p0"), "set-b": ["out/step18_s1_R1_p0_nominal.json", led], "fit-ab": [*rendered("step18_R1_p1"), "out/step18_s1_R1_p0_nominal.json", led],
            "score": ["out/step18_s1_R1_p0_nominal.json", led] + ([] if a == "CALIBRATED" else ["out/step18_s1_R1_p0+1_nominal.json"])}[step]
    out = [f"{n} is missing or not committed" for n in need if not committed(n)]
    if step != "trial":
        out += trial_problems()
    done = {"trial": "out/step20_trial_rule2.json", "walk": "out/step20_walk_ok.json", "set-a": "out/step18_R1_p0_inputs.json", "fit-a": "out/step18_s1_R1_p0_nominal.json",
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


def gate(step: str, numbers: list[str], looked: bool, log: str | None = None, reader: str = "") -> tuple[int, list[str]]:
    log = P.main_decision_log(P.MAIN_REPO) if log is None else log
    never = [] if any(approval_row(log, n) for n in numbers) else [f"none of {numbers} on main is the user's own decision for run_r1.sh"]
    if not any(second_rule_row(log, n) for n in numbers):
        never.append(f"none of {numbers} on main is the user's own decision that the trial check is corrected")
    if step == "set-a" and not reader_agrees(reader):
        never.append(f"set A starts only after the second reader agrees with this trial check ({CS.blob((HERE / CHECK).read_bytes())[:12]}): --reader-agreed COMMIT")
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
    ap.add_argument("--approval", nargs="+", default=[])
    ap.add_argument("--reader-agreed", default="", metavar="COMMIT")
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
    code, why = gate(a.step, a.approval, a.looked, reader=a.reader_agreed)
    print(f"other project ({OTHER_PROJECT}): {other_project()} processes, not ours, ignored and not touched")
    print({0: "GO", 3: "NOT NOW", 4: "NOT ALLOWED"}[code], *why, sep="\n  ")
    return code


if __name__ == "__main__":
    sys.exit(main())
