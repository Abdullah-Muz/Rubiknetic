"""Reviewer's own tests of the R6 programs, g5-perception-kickoff at 65008682 (2026-12-25), before the rehearsal. DEVELOPMENT; UNSCORED. Run with G5_TREE pointing at that worktree.
Small stand-in programs in scratch folders; no MuJoCo, no picture of a trial, no verdict that counts. The movement of the trial's cameras is never calculated here. ``OPEN``: passes while the gap exists."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402
import os  # noqa: E402
import signal  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

TREE = Path(os.environ["G5_TREE"])
D47 = TREE / "experiments/D47_g5_perception"
for f in (TREE / "tests", D47, TREE / "src"):
    sys.path.insert(0, str(f))

import step18_render_plan as P  # noqa: E402
import step24_plan as PL  # noqa: E402
import step24_run as RN  # noqa: E402
import test_perception_step24_rigs as T  # noqa: E402

from rubiknetic.perception.camera import free_camera, free_camera_params  # noqa: E402

T.CHILD = T.CHILD.replace('if what == "bad": sys.exit(1)', 'if what == "bad": sys.exit(1)\nif what == "crash": os.kill(os.getpid(), signal.SIGSEGV)\nif what == "abort": os.kill(os.getpid(), signal.SIGABRT)')


# ---- the watcher --------------------------------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("left", ["", "{\"seco"])
def test_OPEN_a_sign_of_life_cut_off_by_a_power_failure_blocks_the_trial(tmp_path, left):
    """alive.json is written over in place every ten seconds. If the machine dies in that moment, the next start ends with an error that is none of its own stops, and so does every later one."""
    b = T.Bench(tmp_path, plan={(0, "verdict"): ["die"]})
    b.stops(RN.LATER)
    j = b.trial.folder / "journal.jsonl"
    lines = j.read_bytes().splitlines(keepends=True)
    j.write_bytes(b"".join(lines[:max(i for i, x in enumerate(lines) if b'"begin"' in x) + 1]))       # as after a power failure in the verdict
    (b.trial.folder / "alive.json").write_text(left)
    for _ in range(2):
        with pytest.raises(json.JSONDecodeError):
            b.run()


@pytest.mark.parametrize("what", ["crash", "abort"])
def test_OPEN_a_crash_of_the_program_counts_as_stopped_from_outside(tmp_path, what):
    """A segmentation fault or abort() is the program's own error (protocol: "a step that fails by itself"), but it is noted as "stopped" and started again until the six starts are used up."""
    b = T.Bench(tmp_path, plan={(0, "pictures-0"): [what] * 6})
    for _ in range(6):
        b.stops(RN.LATER)
    b.stops(RN.LIMIT, match="6 starts")
    assert not RN.Journal(b.trial.folder / "journal.jsonl").of("failed")


def test_OPEN_a_trial_that_ends_by_a_limit_or_a_second_failure_has_no_outcome(tmp_path):
    """Two refusals are "NOT THIS WAY, whatever the third" and an accepted bad rig is SERIOUS, but the summary is only written after the last step. Nothing says who calculates it then."""
    b = T.Bench(tmp_path, ("FAIL", "FAIL", "PASS"), plan={(2, "pictures-0"): ["bad", "bad"]})
    b.stops(RN.FAILED)
    b.stops(RN.FAILED, code="bbbbbbb")
    b.stops(RN.REFUSED, code="ccccccc", match="no second one")
    assert not b.trial.summary.exists() and all((b.trial.rig(n) / PL.SCORE).exists() for n in (0, 1))


def test_OPEN_pictures_that_are_not_valid_cannot_be_drawn_again_by_a_repair(tmp_path):
    """The verdict program says NO VALID PICTURES (exit 1). The part stands as done with its checksums; the repaired program gets the same files."""
    b = T.Bench(tmp_path, plan={(0, "verdict"): ["bad", "bad"]})
    b.stops(RN.FAILED)
    b.stops(RN.FAILED, code="bbbbbbb")
    assert b.ran().count("0 pictures-0") == 1
    (b.trial.rig(0) / RN.outputs("pictures-0")[0]).unlink()
    b.stops(RN.REFUSED, code="bbbbbbb", match="not the file that was saved")


def test_OPEN_the_hours_run_out_inside_a_step_and_it_is_called_a_failure(tmp_path):
    b = T.Bench(tmp_path, plan={(0, "pictures-0"): ["slow"]}, max_hours=1.0 / 3600)
    b.stops(RN.FAILED, match="longer than 1 s")


def test_a_lost_journal_does_not_give_a_second_verdict(tmp_path):
    b = T.Bench(tmp_path, plan={(1, "verdict"): ["die"]})
    b.stops(RN.LATER)
    (b.trial.folder / "journal.jsonl").unlink()
    b.run()
    assert b.ran().count("0 verdict") == 1 and b.ran().count("0 score") == 1 and b.ran().count("1 verdict") == 2


def test_a_part_is_never_put_together_from_two_starts(tmp_path):
    """Killed after some of its files: all of them are written again by the next start."""
    b = T.Bench(tmp_path, plan={(0, "pictures-1"): ["die"]})
    b.stops(RN.LATER)
    home = b.trial.rig(0)
    for x in RN.outputs("pictures-1")[:3]:
        (home / x).write_text("from the first start")
    b.run()
    names = [x for x in RN.outputs("pictures-1")]
    assert {(home / x).read_text() for x in names} == {"0 pictures-1"}


def test_serious_is_never_passed_over(tmp_path):
    for o in (("SERIOUS", "PASS", "PASS"), ("FAIL", "FAIL", "SERIOUS"), ("PASS", "PASS", "SERIOUS")):
        d = tmp_path / "".join(x[0] for x in o)
        d.mkdir()
        assert T.Bench(d, o).run()["outcome"] == "SERIOUS"
    d = tmp_path / "x"
    d.mkdir()
    b = T.Bench(d, ("SERIOUS", "PASS", "PASS"), plan={(0, "score"): ["die after"]})            # written, then the process dies
    assert b.run()["outcome"] == "SERIOUS" and not any(x.startswith("1 ") for x in b.ran())


def test_a_child_that_outlives_the_watcher_is_seen_as_a_run(tmp_path):
    """The watcher is killed while a step runs: the step goes on alone. A new start's gate looks for processes of the project; the step is one of them."""
    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(20)", "rubiknetic step24_render.py"])
    try:
        assert any(f"{p.pid}:" in x for x in P.live_runners(me=1))
        assert not any(f"{os.getpid()}:" in x for x in P.live_runners(me=p.pid))                 # and a step does not stop because of its own watcher
    finally:
        p.send_signal(signal.SIGKILL)
        p.wait()


# ---- 5. the render step without a render -----------------------------------------------------------------------------------------------------------------------------------------
def test_a_moved_camera_and_the_view_that_is_drawn_are_the_same():
    """``_render`` turns every label camera into look-at point, distance, azimuth and elevation. For moved cameras (made-up movements of the size of R6, not those of the trial) the picture is taken from the labelled place."""
    import re
    text = (D47 / "render_probe.py").read_text(encoding="utf-8")
    assert "FIXED" in text and "LOOKAT" in text
    g, worst = np.random.default_rng(987), 0.0
    for _ in range(300):
        az, el, dist, look = g.uniform(-180, 180), g.uniform(-70, -15), 0.8 * (1 + g.uniform(-0.015, 0.015)), g.uniform(-0.5, 0.5, 3)
        c = free_camera("cam0", look, dist, az + g.uniform(-1.5, 1.5), el + g.uniform(-1.5, 1.5), 640, 480, 45.0)
        q = free_camera_params(c.pos, c.pos + 0.4 * c.forward)
        b = free_camera("cam0", q["lookat"], q["distance"], q["azimuth"], q["elevation"], 640, 480, 45.0)
        worst = max(worst, *(float(np.abs(getattr(c, k) - getattr(b, k)).max()) for k in ("pos", "right", "up", "forward")))
    assert worst < 1e-12 and re.search(r"free_camera\(P\.CAMS\[i\]", (D47 / "render_step18.py").read_text(encoding="utf-8"))


def test_the_joint_angles_of_every_pose_are_found_by_the_render_code():
    for n in range(3):
        r = json.loads(json.dumps(PL.reach_file(PL.R6, n)))["poses"][f"R2/{PL.R6.seeds[n]}"]
        parts = [PL.items(PL.R6, n, p) for p in range(3)]
        assert all(r[x["draw"]] is not None and r[x["draw"]]["attempt"] == 0 and len(r[x["draw"]]["q"]) == 7 for p in parts for x in p) and [x["draw"] for x in parts[2]] == [x["draw"] for x in parts[0]][:8]
        assert len({x["draw"] for p in parts[:2] for x in p}) == 80 and all(x["seed"] in P.SEEDS for p in parts for x in p)


def test_the_render_step_as_a_program_maps_its_endings(tmp_path):
    """The lines under ``__main__`` run in no test and not in the rehearsal. Here with everything behind them replaced."""
    code = ("import runpy, sys\nsys.path.insert(0, {d!r})\nimport step18_render_plan as P\nimport step24_plan as PL, render_step18 as RS\nfrom pathlib import Path\nimport dataclasses\n"
            "PL.TRIALS['R6'] = dataclasses.replace(PL.R6, folder=Path({t!r}))\nP.refusals = lambda: {why!r}\n"
            "def r(*a):\n    assert a[0] == 'R2' and a[1] == 1 and len(a[2]) == 40 and str(RS.HERE) == {t!r} + '/rig2'\n    raise SystemExit({end!r})\nRS._render = r\n"
            "import step20_code_state as CS\nCS.code_state = lambda: {{'commit': 'x', 'clean': True, 'differs': []}}\nsys.argv = ['x', 'R6', '2', '1']\nrunpy.run_path({d!r} + '/step24_render.py', run_name='__main__')\n")

    def ends(why, end):
        t = tmp_path / f"o{len(list(tmp_path.iterdir()))}"
        return subprocess.run([sys.executable, "-B", "-c", code.format(d=str(D47), t=str(t), why=why, end=end)], cwd=TREE, env={**os.environ, "PYTHONPATH": str(TREE / "src")}, capture_output=True, text=True).returncode
    assert ends(["less than 6.0 GB available"], "") == 3
    assert ends([], "STOPPED before R6/2/1/3 after 12 renders, nothing saved: a runner of this project is alive: 7: python x") == 3
    assert ends([], "STOPPED before R6/2/1/3 after 12 renders, nothing saved: less than 6.0 GB available") == 3
    assert ends([], "picture 3 differs from the one of an earlier start of this part") == 1


# ---- 3, 7. what the estimation side can open ---------------------------------------------------------------------------------------------------------------------------------------
def test_the_verdict_program_cannot_open_labels_and_its_inputs_name_no_camera_place(tmp_path):
    code = "import sys\nsys.path.insert(0, %r)\nimport step24_verdict as V, step24_plan, step24_pictures\nimport step17_estimate as S\nS.install_guard()\nfor n in ('step18_R2_p0_labels.json', 'step18_R2_p0_robot_labels.npz', 'step18_R2_p0_manifest.json', 'step18_render_plan.py'):\n" \
           "    try:\n        open(%r + '/' + n)\n        print('OPEN', n)\n    except PermissionError:\n        pass\nprint('step18_render_plan' in sys.modules, 'step24_score' in sys.modules)\n" % (str(D47), str(tmp_path))
    r = subprocess.run([sys.executable, "-B", "-c", code], cwd=TREE, env={**os.environ, "PYTHONPATH": str(TREE / "src")}, capture_output=True, text=True)
    assert r.stdout.strip() == "False False", r.stdout + r.stderr[-300:]
    d = json.loads((D47 / "out/step18_R5_p0_inputs.json").read_text())       # the same writer
    assert set(d) == {"status", "run", "part", "note", "nominal_cube_in_gripper", "states"} and set(d["states"][0]) == {"id", "rows", "exposure", "commanded_cube_pose", "robot_joint_state", "gripper_pose", "pose"}


def test_only_the_render_code_asks_for_the_movement():
    found = [f.name for f in D47.glob("step24_*.py") if "rig_move" in f.read_text(encoding="utf-8").replace("rig_move_deg_deg_rel", "").replace("(step18_render_plan.rig_move)", "")]
    assert found == []


# ---- 1. outcomes ---------------------------------------------------------------------------------------------------------------------------------------------------------------------
def test_every_mix_of_three_has_one_name():
    import itertools
    for o in itertools.product(("PASS", "FAIL", "SERIOUS", "NONE", None), repeat=3):
        n = T.SC.summary(PL.R6, [None if x is None else T.OUT[x] for x in o], {})["outcome"]
        f = o.count("FAIL")
        want = "SERIOUS" if "SERIOUS" in o else "NOT THIS WAY" if f >= 2 else "ALL ACCEPTED AND GOOD" if o.count("PASS") == 3 else "MIXED" if f == 1 and o.count("PASS") == 2 else "NOT FINISHED"
        assert n == want, o


def test_chances_named_in_the_protocol():
    p = 0.9
    assert [round(100 * x) for x in (p ** 3, 3 * p ** 2 * (1 - p), 1 - p ** 3 - 3 * p ** 2 * (1 - p))] == [73, 24, 3] and round(100 * (1 - 0.05 ** (1 / 3))) == 63
