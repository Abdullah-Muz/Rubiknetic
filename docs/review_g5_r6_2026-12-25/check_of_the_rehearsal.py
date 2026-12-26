"""Reviewer: can a check of the R6 rehearsal be true without the thing having happened? (g5-perception-kickoff c01e557a, 2026-12-26; DEVELOPMENT; UNSCORED; no MuJoCo, no picture.)
A made-up end state is laid out in a scratch folder, built from R5's committed answers, so that all 13 checks are true. Then one thing at a time is spoiled, and the checks that notice it are listed.
  python -B check_of_the_rehearsal.py TREE SCRATCH"""
import copy
import json
import sys
from pathlib import Path

sys.modules["mujoco"] = None
TREE, HOME = Path(sys.argv[1]), Path(sys.argv[2]) / "g5_r6_rehearsal"
D47 = TREE / "experiments/D47_g5_perception"
sys.path[:0] = [str(D47), str(TREE / "src")]
import hashlib  # noqa: E402
import shutil  # noqa: E402

import step24_gate as G  # noqa: E402
import step24_plan as PL  # noqa: E402
import step24_rehearsal as RH  # noqa: E402

read = lambda f: json.loads(Path(f).read_text(encoding="utf-8"))  # noqa: E731
r5, r5m, a, b = read(D47 / "results_step23_r5_score.json"), read(D47 / "results_step23_r5_moved.json"), read(D47 / "out/step18_s1_R5_p0+1_nominal.json"), read(D47 / "out/step23_moved_nominal.json")


def verdict(x, accepted):
    j = x["cams"] or x["diagnostics"]["rejected_cams"]
    return {"status": x["d5"]["status"], "reasons": x["d5"]["reasons"], "values": x["d5"]["values"], "cams": j if accepted else None, "cams_judged": j, "d3": {"status": x["status"], "reasons": x["reasons"]},
            "diagnostics": x["diagnostics"], "pictures_shown_again": {"same_bit_for_bit": 32, "of": 32}}


other = copy.deepcopy(verdict(a, True))
other["cams_judged"][0]["pos"][0] += 0.01
GOOD = {"v": [verdict(a, True), verdict(b, False), other],
        "s": [{"outcome": "PASS", "good": True, "values": r5["values"]}, {"outcome": "FAIL", "good": False, "values": {"cube_120_mm": r5m["cube_120_mm_against_the_moved_cameras"]}, "cameras_moved_during_the_rig_mm": r5m["moved_mm_per_camera"]},
              {"outcome": "FAIL", "good": True, "values": {}, "camera_moves_deg_deg_rel": [[0.1, 0, 0]] + [[0, 0, 0]] * 3, "cameras_moved_during_the_rig_mm": [0, 0, 0, 0]}],
        "total": {"outcome": "NOT THIS WAY", "outcomes": ["PASS", "FAIL", "FAIL"], "poses_shown_again_were_other_pictures": {"1": "x"}},
        "j": [{"event": "start"}, {"event": "stopped", "rig": 0, "step": "verdict", "why": "signal SIGKILL"}, {"event": "start"}, *({"event": "done", "rig": n, "step": s, "files": {}} for n in range(3) for s in RH.RN.STEPS), {"event": "end"}]}


def checks(state) -> dict:
    shutil.rmtree(HOME, ignore_errors=True)
    t = RH.trial(HOME)
    for n in range(3):
        t.rig(n).mkdir(parents=True)
        (t.rig(n) / PL.VERDICT).write_text(json.dumps(state["v"][n]))
        (t.rig(n) / PL.SCORE).write_text(json.dumps(state["s"][n]))
    t.summary.write_text(json.dumps(state["total"]))
    last, out = "0" * 64, b""
    for x in state["j"]:
        line = json.dumps({**x, "before": last}).encode()
        last, out = hashlib.sha256(line).hexdigest(), out + line + b"\n"
    (t.folder / "journal.jsonl").write_bytes(out)
    return RH.check(HOME)


def spoiled(f):
    s = copy.deepcopy(GOOD)
    f(s)
    try:
        return [k for k, v in checks(s).items() if not v] or ["NOTHING NOTICED"]
    except Exception as e:  # noqa: BLE001
        return [f"the check itself ends: {type(e).__name__}"]


first = checks(GOOD)
assert all(first.values()) and len(first) == 13, first
for what, f in {
    "rig 0: one number of the fit differs in the last digit": lambda s: s["v"][0]["diagnostics"].update(rms_px_unrounded=s["v"][0]["diagnostics"]["rms_px_unrounded"] * (1 + 1e-15)),
    "rig 0: one measured value differs": lambda s: s["s"][0]["values"].update(cube_mm=9.0), "rig 1 was accepted": lambda s: s["v"][1].update(status="CALIBRATED"), "rig 1: another calibration": lambda s: s["v"][1]["cams_judged"][3]["pos"].__setitem__(0, 9.0),
    "the first start was not cut": lambda s: s["j"].pop(1), "only one start": lambda s: s["j"].pop(2), "a step failed once": lambda s: s["j"].insert(4, {"event": "failed", "rig": 0, "step": "score", "why": "x"}),
    "a verdict was noted twice": lambda s: s["j"].insert(8, {"event": "done", "rig": 0, "step": "verdict", "files": {}}), "a step is missing": lambda s: s["j"].pop(6), "no end": lambda s: s["j"].pop(),
    "rig 2: cameras not moved": lambda s: s["s"][2].update(camera_moves_deg_deg_rel=[[0, 0, 0]] * 4), "rig 2: other pictures again": lambda s: s["v"][2]["pictures_shown_again"].update(same_bit_for_bit=31),
    "rig 2: NO FIT at all, no camera judged": lambda s: (s["v"][2].update(cams=None, cams_judged=None, status="NOT_CALIBRATED", diagnostics={}), s["s"][2].update(outcome="FAIL", values={})),
    "rig 2: accepted and bad": lambda s: (s["s"][2].update(outcome="FAIL, SERIOUS"), s["total"].update(outcome="SERIOUS", outcomes=["PASS", "FAIL", "FAIL, SERIOUS"]))}.items():
    print(f"{what:58s} -> {spoiled(f)}")
shutil.rmtree(HOME)
print("protocol, as the gate computes it:", G.CS.blob((D47 / G.RULES["R6"]["protocol"]).read_bytes())[:12])
