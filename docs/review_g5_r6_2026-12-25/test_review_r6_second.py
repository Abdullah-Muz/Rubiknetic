"""Reviewer's tests of the repaired R6 programs, g5-perception-kickoff at c698285b (2026-12-25), before the rehearsal. DEVELOPMENT; UNSCORED. Run with G5_TREE, from the project's folder.
Stand-in programs in scratch folders; no MuJoCo, no picture, no verdict that counts. ``OPEN``: passes while the gap exists."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import itertools  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import signal  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

TREE = Path(os.environ["G5_TREE"])
D47 = TREE / "experiments/D47_g5_perception"
for f in (TREE / "tests", D47, TREE / "src"):
    sys.path.insert(0, str(f))

import step18_render_plan as P  # noqa: E402
import step24_gate as G  # noqa: E402
import step24_plan as PL  # noqa: E402
import step24_run as RN  # noqa: E402
import test_perception_step24_rigs as T  # noqa: E402

GOOD, SC = ("PASS",) * 3, T.SC
rows = lambda b, e: RN.Journal(b.trial.folder / "journal.jsonl").of(e)  # noqa: E731


# ---- 3. can an early end give a better name than the table? ------------------------------------------------------------------------------------------------------------
RANK = {"ALL ACCEPTED AND GOOD": 0, "MIXED": 1, "NOT FINISHED": 2, "NOT THIS WAY": 3, "SERIOUS": 4}


def test_an_early_end_never_looks_like_a_pass(tmp_path):
    """Every mix of outcomes, ended after every step by a second failure there, closed by the program or by hand. The name is the one that the table gives for what exists; a pass needs three scores."""
    i = 0
    for o in itertools.product(("PASS", "FAIL", "SERIOUS"), repeat=3):
        for n, s in ((0, "pictures-0"), (1, "verdict"), (1, "score"), (2, "pictures-2"), (2, "score")):
            i += 1
            d = tmp_path / str(i)
            d.mkdir()
            b = T.Bench(d, o, plan={(n, s): ["bad", "bad"]})
            early = "SERIOUS" in o[:n]
            if early:
                assert b.run()["outcome"] == "SERIOUS"
                continue
            b.stops(RN.FAILED)
            if i % 2:
                r = RN.Runner(b.trial, "").close(SC.summary)
            else:
                b.stops(RN.FAILED, code="bbbbbbb")
                r = json.loads(b.trial.summary.read_text())
            seen = [*o[:n], *([] if s != "score" else ["FAIL" if o[n] == "FAIL" else "NONE"])]
            fails = seen.count("FAIL")
            want = "NOT THIS WAY" if fails >= 2 else "MIXED" if len(seen) == 3 and fails == 1 and seen.count("PASS") == 2 else "NOT FINISHED"
            assert r["outcome"] == want and r["outcome"] != "ALL ACCEPTED AND GOOD" and r["ended_early"], (o, n, s, r["outcome"])
            assert rows(b, "end")[-1]["outcome"] == want


def test_closing_cannot_be_undone_and_a_plain_start_after_it_does_nothing(tmp_path):
    b = T.Bench(tmp_path, plan={(1, "verdict"): ["die"]})
    b.stops(RN.LATER)
    r = RN.Runner(b.trial, "").close(SC.summary, because="no time")
    before = b.ran()
    for code in ("aaaaaaa", "bbbbbbb"):
        b.stops(RN.REFUSED, code=code, match="finished")
    assert b.ran() == before and r["outcome"] == "NOT FINISHED" and "given up: no time" in r["ended_early"]


def test_OPEN_an_accepted_setup_stays_unscored_when_a_limit_ends_the_trial(tmp_path):
    """The verdict is there, pictures and labels too, the scoring has not failed: only the starts are used up. The trial ends as NOT FINISHED, and nothing asks for the score, although it could show an accepted bad setup."""
    b = T.Bench(tmp_path, ("PASS", "PASS", "SERIOUS"), plan={(2, "score"): ["die"] * 2}, max_starts=2)
    b.stops(RN.LATER)
    b.stops(RN.LATER)
    b.stops(RN.LIMIT)
    r = json.loads(b.trial.summary.read_text())
    assert r["outcome"] == "NOT FINISHED" and r["outcomes"][2] == "NO READING" and "not known whether" in r["verdict_but_no_score"]["2"]


# ---- 4. "not now" -----------------------------------------------------------------------------------------------------------------------------------------------------------
def test_OPEN_six_times_not_now_end_the_one_trial_for_good(tmp_path):
    """Nothing has failed and nothing was drawn. Before the repair the program stopped here and a person decided; now the trial is closed."""
    b = T.Bench(tmp_path, plan={(0, "pictures-0"): ["later"] * 6})
    for _ in range(6):
        b.stops(RN.LATER)
    b.stops(RN.LIMIT, match="6 starts")
    assert rows(b, "end") and json.loads(b.trial.summary.read_text())["outcome"] == "NOT FINISHED" and not rows(b, "failed") and not rows(b, "stopped")


def test_a_commit_uses_up_a_start_as_well(tmp_path):
    b = T.Bench(tmp_path)
    n = iter(["a", "b"])
    b.stops(RN.LATER, match="commit", commit=lambda: next(n))
    assert len(rows(b, "start")) == 1 and b.ran() == []


# ---- 2. who ends a step? -----------------------------------------------------------------------------------------------------------------------------------------------------
STUBBORN = "import signal, time\nsignal.signal(signal.SIGTERM, signal.SIG_IGN)\nprint('up', flush=True)\ntime.sleep(60)\n"


def test_the_time_limits_own_kill_is_a_failure_and_not_from_outside(tmp_path, monkeypatch):
    """The step does not listen to SIGTERM and is ended by the watcher's own SIGKILL."""
    b = T.Bench(tmp_path)
    b.command = lambda *_: [sys.executable, "-c", STUBBORN]
    monkeypatch.setattr(RN.Runner, "end", staticmethod(lambda p: (p.send_signal(signal.SIGTERM), time.sleep(0.2), p.kill(), p.wait())))
    b.stops(RN.FAILED, match="longer than 1 s", seconds={**RN.SECONDS, "pictures-0": 1})
    assert not rows(b, "stopped")


def test_a_limit_on_processor_time(tmp_path):
    """Hard limit: the kernel sends SIGKILL, which counts as "from outside". Soft limit: SIGXCPU, a failure. Nobody sets such a limit here (see the next test)."""
    burn = "import resource\nresource.setrlimit(resource.RLIMIT_CPU, (1, {hard}))\nwhile True: pass\n"
    for hard, code in ((1, RN.LATER), (5, RN.FAILED)):
        d = tmp_path / str(hard)
        d.mkdir()
        b = T.Bench(d)
        b.command = lambda *_, h=hard: [sys.executable, "-c", burn.format(hard=h)]
        b.stops(code)


def test_no_program_of_the_chain_sets_such_a_limit_or_kills():
    import re
    chain = [*D47.glob("step24_*.py"), *(D47 / f"{x}.py" for x in ("render_step18", "step18_render_plan", "step18_rig_fit", "step19_accept", "step20_pictures", "step20_score_r1", "step22_d5", "step23_score", "render_probe", "robot_fk", "sensor_noise"))]
    found = {f.name for f in chain if re.search(r"setrlimit|os\.kill\(|SIGKILL|\.kill\(\)", f.read_text(encoding="utf-8"))}
    assert found == {"step24_run.py", "step24_rehearsal.py"}
    assert "ulimit" not in (D47 / "run_rigs.sh").read_text()


def test_the_counter_of_the_kernel_is_there():
    v = dict(x.split() for x in Path("/proc/vmstat").read_text().splitlines())
    assert "oom_kill" in v and RN.memory()["oom_kills"] == int(v["oom_kill"])


# ---- new code: the sign of life --------------------------------------------------------------------------------------------------------------------------------------------------
def test_OPEN_a_beat_that_cannot_be_written_ends_the_watcher_and_leaves_the_step_alone(tmp_path, monkeypatch):
    """On a Windows disk another program (virus scan, search index) can hold a file for a moment, and exchanging it is then refused. One missed beat is harmless, but it ends the watcher, and the step runs on without one."""
    b, real, n, kept = T.Bench(tmp_path), os.replace, iter(range(99)), []
    b.command = lambda *_: [sys.executable, "-c", "import time; time.sleep(20)"]
    pop = subprocess.Popen
    monkeypatch.setattr(RN.subprocess, "Popen", lambda *a, **k: kept.append(pop(*a, **k)) or kept[-1])

    def refuse(a, c):
        if next(n) == 2:
            raise PermissionError(13, "Permission denied")
        return real(a, c)
    monkeypatch.setattr(RN.os, "replace", refuse)
    with pytest.raises(PermissionError):
        b.run()
    alone = kept[0].poll() is None
    kept[0].kill(), kept[0].wait()
    assert alone and RN.Journal(b.trial.folder / "journal.jsonl").rows[-1]["event"] == "begin"


# ---- closing while a step is alive ------------------------------------------------------------------------------------------------------------------------------------------------
def test_OPEN_closing_does_not_see_a_step_that_outlived_its_watcher(tmp_path):
    """``--close`` looks for "step24_" in what ``live_runners`` returns, and that is cut after 120 letters. With the interpreter and the folder of this project the word begins just behind the cut."""
    real = RN.commands(PL.R6, 0, "pictures-0")
    line = " ".join(real)
    assert real[0].endswith("/python") and str(D47) in line
    assert line.index("step24_") + len("step24_") > 120, "the word fits: no gap on this machine"
    # a harmless program with the same length of path, so that the list shows what it would show for the real one
    want = len(real[2])
    d = tmp_path / "rubiknetic"
    d.mkdir()
    pad = want - len(str(d)) - 2 - len("step24_render.py")
    if pad < 1:
        pytest.skip("the scratch folder is too long")
    f = d / ("x" * pad) / "step24_render.py"
    f.parent.mkdir()
    f.write_text("import time\ntime.sleep(20)\n")
    p = subprocess.Popen([real[0], "-B", str(f), "R6", "0", "0"])
    try:
        time.sleep(0.3)
        mine = [x for x in P.live_runners() if x.startswith(f"{p.pid}:")]
        assert len(mine) == 1 and not [x for x in mine if "step24_" in x]        # seen as a run by the gate, but not by --close
    finally:
        p.kill(), p.wait()


# ---- 1 (B3). the author's formal reason -------------------------------------------------------------------------------------------------------------------------------------------
def test_invalid_pictures_end_by_the_real_verdict_program(tmp_path):
    """My OPEN test of the first look used exit 1. The real program: pictures that name a problem end with 6, and that closes the trial."""
    code = ("import sys\nsys.path.insert(0, {d!r})\nimport step24_verdict as V, step24_pictures as PN, step17_estimate as S, step20_code_state as CS\nS.install_guard = lambda: None\nCS.code_state = lambda: {{'clean': True, 'commit': 'x', 'differs': []}}\n"
            "import numpy as np\nPN.load = lambda *a, **k: {{'images': [0] * 8, 'grippers': [(np.eye(3), np.zeros(3))] * 8, 'R_gt0': np.eye(3), 't_gt0': np.zeros(3), 'size': (1, 1), 'sha256': 'x', 'problems': ['black picture'], 'raw': []}}\n"
            "from pathlib import Path\nV.as_step(lambda: V.verdict(Path({t!r}), [{{}}, {{}}, {{}}], Path({t!r}) / 'v.json'))\n").format(d=str(D47), t=str(tmp_path))
    r = subprocess.run([sys.executable, "-B", "-c", code], cwd=TREE, env={**os.environ, "PYTHONPATH": str(TREE / "src")}, capture_output=True, text=True)
    assert r.returncode == RN.INVALID == 6 and "NO VALID PICTURES" in r.stdout and not (tmp_path / "v.json").exists(), r.stderr[-400:]


# ---- 5. the user's row ----------------------------------------------------------------------------------------------------------------------------------------------------------------
def test_the_row_of_the_user_opens_the_gate_for_r6_only_and_not_beside_his_project():
    log = P.main_decision_log(P.MAIN_REPO)
    text = G.G23.user_rows(log, ["P-254"])
    assert all(w in text for w in G.RULES["R6"]["yes"]) and G.G23.BESIDE not in text and "not beside other projects of the user" in text
    why = G.gate(PL.R6, ["P-254"], "", log=log)[1]
    assert not any("user's own decision" in w for w in why) and any("second reader" in w for w in why) and any("results_step24_rehearsal.json" in w for w in why)
    assert G.gate(PL.R6, ["P-214"], "", log=log)[0] == 4


def test_OPEN_the_gate_knows_only_one_of_the_users_projects():
    assert G.G.OTHER_PROJECT == "polypanda"
