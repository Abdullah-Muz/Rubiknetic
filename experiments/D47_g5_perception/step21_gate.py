"""D47 step 21 (DEVELOPMENT; UNSCORED): may this step of R1b start now? Used by run_r1b.sh; the checks are those of step20_gate.py with R1b's own order, own yes and own
second reader. Starts nothing, renders nothing, opens no label.

  python step21_gate.py STEP --approval P-NNN [--reader-agreed COMMIT]     exit 0: go; 3: not now, ask again later; 4: not allowed
      P-NNN: the user's own yes for R1b. The render steps also need the commit in which the second reader agrees; no code may have changed since.
  python step21_gate.py status"""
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

RENDERS = ("render-0", "render-1", "render-2", "render-3")
STEPS = (*RENDERS, "fit", "score")
S1_FILE, LEDGER, SCORE = "out/step18_s1_R1b_p0+1+2+3_nominal.json", "out/step18_s1_ledger.jsonl", "results_step21_r1b_score_nominal.json"
PROTOCOL, READER_FILE = "STEP21_R1B_PROTOCOL.md", "docs/REVIEW_R1B_PREPARATION.md"
BEFORE = (PROTOCOL, "results_step21_poses.json", "results_step21_blind.json", "results_step21_rehearsal.json", "results_step20_r1_score_nominal.json")
CODE = (G.REL, "src/rubiknetic")


def approval_row(log: str, number: str) -> bool:
    """The user's OWN decision that names this launcher; the standing approval (P-214) and the rows of R1 are not enough."""
    for line in log.splitlines():
        c = [x.strip() for x in line.strip().strip("|").split(" | ")]
        if len(c) >= 3 and c[0] == number and re.fullmatch(r"P-\d+", number):
            return bool(re.match(r"\**APPROVED \(USER DECISION 20\d\d-\d\d-\d\d\)", c[-1])) and "run_r1b.sh" in " ".join(c[1:-1])
    return False


def reader_agrees(commit: str) -> str:
    """Empty: the second reader's file at this commit agrees with exactly the committed protocol, and no code or list has changed since. Otherwise the reason."""
    name = CS.blob((HERE / PROTOCOL).read_bytes())[:12]
    want = f"the renders start only after the second reader agrees with this protocol ({name}, in {READER_FILE}): --reader-agreed COMMIT"
    if not re.fullmatch(r"[0-9a-f]{7,40}", commit):
        return want
    try:
        text = CS._git("show", f"{commit}:{READER_FILE}")
        changed = CS._git("diff", "--name-only", commit, "HEAD", "--", *CODE).split()
    except CS.subprocess.CalledProcessError:
        return want
    if not any(name in x and re.search(r"\bagree[sd]?\b", x, re.I) and not re.search(r"\b(not|disagree[sd]?)\b", x, re.I) for x in text.splitlines()):
        return want
    late = [x for x in changed if x.endswith((".py", ".sh")) or x.rsplit("/", 1)[-1] in BEFORE]
    return f"changed after the second reader's word: {late}" if late else ""


def blind(rows: list[dict]) -> str:
    """Stop rule of protocol section 3: d3 counts as blind at 160 poses if it accepted two bad rigs of these kinds, or one that is outside a line by more than half of it."""
    bad = [x for x in rows if x["n"] == 160 and x["kind"] in ("slip", "poses", "narrow", "drift", "camera") and x["status"] == "CALIBRATED" and not x["good"]]
    if len(bad) >= 2 or any(x["over_line"] > 1.5 for x in bad):
        return "STOP RULE MET, d3 is blind at 160 poses: " + "; ".join(f"{x['note']}, {x['over_line']} of the line" for x in bad)
    return ""


def order(step: str) -> list[str]:
    """What is missing before ``step``; empty: it is the next one."""
    parts = [G.rendered(f"step18_R1b_p{p}") for p in range(4)]
    n = {**{s: i for i, s in enumerate(RENDERS)}, "fit": 4, "score": 4}[step]
    need = [*BEFORE, *[x for p in parts[:n] for x in p], *([S1_FILE, LEDGER] if step == "score" else [])]
    out = [f"{x} is missing or not committed" for x in need if not G.committed(x)] + G.trial_problems()
    f = HERE / "results_step21_blind.json"
    if f.exists() and (why := blind(json.loads(f.read_text(encoding="utf-8"))["rows"])):
        out.append(why)
    f = HERE / "results_step21_rehearsal.json"
    if f.exists() and json.loads(f.read_text(encoding="utf-8")).get("ok") is not True:
        out.append("the rehearsal did not pass")
    done = {**{s: f"out/step18_R1b_p{i}_inputs.json" for i, s in enumerate(RENDERS)}, "fit": S1_FILE, "score": SCORE}[step]
    if (HERE / done).exists():
        out.append(f"this step is done ({done} exists)")
    return out


def gate(step: str, numbers: list[str], reader: str = "", log: str | None = None) -> tuple[int, list[str]]:
    log = P.main_decision_log(P.MAIN_REPO) if log is None else log
    never = [] if any(approval_row(log, n) for n in numbers) else [f"none of {numbers} on main is the user's own decision for run_r1b.sh"]
    if not P.pr3_closing_row(log):
        never.append("PR3 is not closed in the decision log on main")
    if step in RENDERS and (why := reader_agrees(reader)):
        never.append(why)
    never += order(step)
    code = CS.code_state()
    if not code["clean"]:
        never.append(f"uncommitted code: {code['differs']}")
    if not G.committed("run_r1b.sh"):
        never.append("run_r1b.sh is changed or not committed")
    if step in RENDERS:
        if not G.committed(G.ROBOT_LIST.name):
            never.append(f"{G.ROBOT_LIST.name} is missing or not committed")
        elif json.loads(G.ROBOT_LIST.read_text())["files"] != G.robot_files(G.robot_root()):
            never.append("the robot model or a mesh is not the recorded one")
    if never:
        return 4, never
    later = ["a run of this project is active: " + x for x in P.live_runners()]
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
            print(f"{s:9s}", order(s) or "NEXT, or possible now")
        return 0
    code, why = gate(a.step, a.approval, a.reader_agreed)
    print(f"other project ({G.OTHER_PROJECT}): {G.other_project()} processes, not ours, ignored and not touched")
    print({0: "GO", 3: "NOT NOW", 4: "NOT ALLOWED"}[code], *why, sep="\n  ")
    return code


if __name__ == "__main__":
    sys.exit(main())
