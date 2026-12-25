"""Second reader's own tests of aiming step 2 (863fabda, checksum a490d07b115e0cfb; DEVELOPMENT; UNSCORED; 2026-12-25). Made-up data only: no sealed file, no simulation, no MuJoCo; no twist value is printed.

  AIM_CODE=<checkout at 863fabda> ROOT=<checkout with the records> PYTHONPATH=$AIM_CODE/src python -B -m pytest -p no:cacheprovider -o addopts= -q test_review_aim_step2.py
"""
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import ast  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import subprocess  # noqa: E402
import types  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

D62 = Path(os.environ["AIM_CODE"]) / "experiments/D62_g4_repairs"
ROOT = Path(os.environ["ROOT"])
sys.path[:0] = [str(D62)]
import aim_launch as L  # noqa: E402
import aim_read as Q  # noqa: E402
import aim_replay as A  # noqa: E402
import press_files as F  # noqa: E402

ONE = json.loads((D62 / "aim_table.json").read_bytes())
TWO = json.loads((D62 / "aim_table_step2.json").read_bytes())
PLAN = json.loads((D62 / "aim_plan.json").read_bytes())
PAGE = [("s28164", "t2"), ("s28164", "t6"), ("s28163", "t4"), ("s28163", "t8"), ("s28167", "t2"), ("s28166", "t4"), ("s28171", "t2"), ("s28171", "t10"), ("s28171", "t14"), ("s28169", "t2"), ("s28169", "t6"), ("s28169", "t16"), ("s28169", "t18")]
X3, ROOM = np.eye(3), {"+x": 0, "+y": 1, "-y": 1}


def ops_of(tour):
    return json.loads((ROOT / f"experiments/D28_g4_planner/results/compiled/pilot_r3/seq_{500000 + int(tour[1:])}.json").read_bytes())["ops"]


# ---- 1. the same test as the page ---------------------------------------------------------------------------------------------------------------------------------
def own_angle(tour, tag):
    """Worked out anew, in room axes throughout: the cube's crookedness is followed as a vector of the room, and turned into the hand's axes only at the end."""
    N = ONE["fixed_numbers"]
    keep, W, room, k, last, seen = np.diag(N["kept_through_a_pair"]), np.array(N["start_direction_of_the_hand"]), np.zeros(3), 0, None, []
    name = lambda W: "".join(("+" if W[:, c].sum() > 0 else "-") + "xyz"[int(np.argmax(abs(W[:, c])))] for c in (2, 1))  # noqa: E731
    flat = lambda W, v: v - W[:, 2] * (W[:, 2] @ v)  # noqa: E731
    frm = None
    for o in ops_of(tour):
        g = o["A_gid"].split(":", 1)[1]
        if o["op"] == "b_receive":
            k, frm = k + 1, g
        elif o["op"] == "a_receive":
            k, W, last = k + 1, np.rint(np.array(o["plan"]["chosen"]["R_grasp"])), k + 1
            room = keep @ room + np.array(N["added_by_a_pair"].get(f"{frm} > {g}", np.zeros(3)))
        elif o["op"] == "carry":
            T = np.rint(np.array(o["plan"]["Qc"]))
            room, W, old = T @ room, T @ W, name(W)
            room, last = room + W @ np.array(N["added_by_a_carry"].get(f"{old} > {name(W)}", np.zeros(3))), None
        else:
            t = f"t{k}"
            while t in seen:
                t += "+"
            seen.append(t)
            f = N["half_turn" if o["move"][1:] == "2" else "quarter_turn"]
            push = flat(W, np.array(f["push"][o["side"]]))
            if t == tag:
                more = -push / f["slope"] - flat(W, room)                 # slope x (room + more) + push = 0
                more *= min(1, 1 / np.linalg.norm(more))
                return last, -(W.T @ more), o                             # the hand turns the other way than the cube should lie in it
            room = room + f["slope"] * flat(W, room) + push


@pytest.mark.parametrize("row", TWO["rows"] + [r for r in ONE["rows"] if r["step"] == "step1"], ids=lambda r: f"{r['tour']} {r['tag']}")
def test_every_angle_worked_out_anew(row):
    k, hand, o = own_angle(row["tour"], row["tag"])
    assert k == row["receive"] and o["move"] == row["move"] and row["move"].endswith("2") and o["side"] == row["side"]
    assert np.allclose(hand, row["hand_deg"], atol=6e-5) and abs(row["hand_deg"][2]) < 1e-9 and np.linalg.norm(row["hand_deg"]) <= 1.0001


def test_the_nine_half_turns_and_the_13():
    assert [(r["tour"], r["tag"]) for r in TWO["rows"]] == PAGE[4:]
    jobs = [n for s in ("step1", "step2") for n in PLAN["steps"][s]]
    assert [(PLAN["jobs"][n]["tour"], t) for n in jobs for t in PLAN["jobs"][n]["tags"]] == PAGE
    assert all(PLAN["jobs"][n]["cells"] == ["aimed"] for n in jobs)
    for n in jobs + ["trial"]:
        j = A.job_of(n)
        want = ONE if not n.startswith("step2_") else TWO
        assert j["table"].name == ("aim_table_step2.json" if n.startswith("step2_") else "aim_table.json") and all(r in want["rows"] for r in j["rows"]) and [r["tag"] for r in j["rows"]] == j["tags"]


def test_the_table_of_step_1_is_the_old_one():
    old = subprocess.run(["git", "-C", str(D62), "show", "961eccde:./aim_table.json"], capture_output=True)
    if old.returncode:
        pytest.skip("git cannot be asked here")
    assert old.stdout == (D62 / "aim_table.json").read_bytes()


def test_sign_a_hand_turned_by_h_finds_the_cube_turned_by_minus_h():
    R, cube = np.array([[0, 0, 1.0], [1, 0, 0], [0, 1, 0]]), np.eye(3)
    h = [0.3, -0.5, 0.0]
    _, R1 = A.aim_hand.turned(np.zeros(3), R, np.zeros(3), h)
    v = Q.rotation(R1.T @ cube, R.T @ cube)
    assert np.allclose(v, [-0.3, 0.5, 0], atol=3e-3)


@pytest.mark.parametrize("job", PLAN["steps"]["step2"])
def test_the_simulated_seconds_of_the_plan(job):
    """Replay up to the last branch point and every branch to its end, from the times in the records."""
    j = PLAN["jobs"][job]
    pe = json.loads((ROOT / f"experiments/E9_scored_g4/pilot_r3/run/results/PR3/{j['tour']}.json").read_bytes())["phase_end_core_pose"]
    t = lambda p: pe[p]["t"]  # noqa: E731
    rows = A.job_of(job)["rows"]
    ends = [(t(f"T1_{r['receive']}"), max(v["t"] for p, v in pe.items() if p.startswith(f"H6_{r['receive'] + 1}")) if f"H6_{r['receive'] + 1}" in pe else max(v["t"] for v in pe.values())) for r in rows]
    s = ends[-1][0] + sum(b - a for a, b in ends)
    assert abs(s - j["sim_s"]) < 0.03 * s + 2


# ---- 3. the reader ------------------------------------------------------------------------------------------------------------------------------------------------
def source(path, name):
    return ast.dump(next(n for n in ast.parse(path.read_text(encoding="utf-8")).body if isinstance(n, ast.FunctionDef) and n.name == name))


def test_the_slope_is_the_function_of_the_page():
    assert source(D62 / "aim_read.py", "slope") == source(D62 / "aim_numbers_v2.py", "slope")
    old = subprocess.run(["git", "-C", str(D62), "show", "e64d63f1:./aim_numbers_v2.py"], capture_output=True)
    if old.returncode == 0:                                               # and it stood so when the page was fixed, before any run
        n = next(n for n in ast.parse(old.stdout.decode()).body if isinstance(n, ast.FunctionDef) and n.name == "slope")
        assert ast.dump(n) == source(D62 / "aim_read.py", "slope")


def made(f, seed=1, start=0.5):
    rng, P, X = np.random.default_rng(seed), {}, {}
    for k in PAGE:
        w, dc = rng.normal(0, 0.7, 2), rng.normal(0, start, 2)
        v = f(w, dc)
        P[k], X[k] = (float(np.linalg.norm(w)), float(np.linalg.norm(v))), (dc, v - w)
    return P, X


def own_word(P, X):
    T = sorted({k[0] for k in P}, key=[k[0] for k in PAGE].index)
    g = lambda K: 1 - sum(P[k][1] ** 2 for k in K) / sum(P[k][0] ** 2 for k in K)  # noqa: E731
    M = np.array([[sum(X[k][0] @ X[k][1] for k in X if k[0] == t), sum(X[k][0] @ X[k][0] for k in X if k[0] == t)] for t in T])
    s = M[np.random.default_rng(3).integers(0, len(T), (300, len(T)))].sum(1)
    top = np.percentile(s[:, 0] / s[:, 1], 97.5)
    big = {("s28169", "t18"), ("s28169", "t2"), ("s28164", "t6")}
    if g(P) >= 0.25 and all(g([k for k in P if k[0] != t]) > 0 for t in T) and top < -0.4 and g([k for k in P if k not in big]) > 0:
        return "LESS TWIST IN SEEN TOURS"
    return "DOES NOT HELP" if g(P) <= 0.10 else "NOT DECIDED"


def test_the_word_against_an_own_version_in_600_made_up_results():
    got = []
    for i in range(600):
        rng = np.random.default_rng(1000 + i)
        b, shrink, s = rng.uniform(0, 1.6), rng.uniform(0, 0.5), rng.uniform(0, 0.4)
        P, X = made(lambda w, dc: (1 - shrink) * w - b * dc - 0.5 * w * (b > 0.8) + rng.normal(0, s, 2), i, rng.uniform(0.1, 0.8))
        got.append(Q.word2(P, X)["word"])
        assert got[-1] == own_word(P, X), i
    assert {"LESS TWIST IN SEEN TOURS", "DOES NOT HELP", "NOT DECIDED"} == set(got) and min(map(got.count, set(got))) >= 20


@pytest.mark.filterwarnings("ignore")
@pytest.mark.parametrize("k", PAGE)
@pytest.mark.parametrize("what", ["aimed twist", "record twist", "start", "change"])
def test_a_value_that_is_no_number_never_gives_the_good_word(k, what):
    P, X = made(lambda w, dc: 0.3 * w - 1.2 * 0 * dc)
    X = {q: (dc, -1.2 * dc) for q, (dc, _) in X.items()}
    assert Q.word2(P, X)["word"].startswith("LESS")
    n = float("nan")
    if what.endswith("twist"):
        P[k] = (P[k][0], n) if what[0] == "a" else (n, P[k][1])
    else:
        X[k] = (np.array([n, 0.1]), X[k][1]) if what == "start" else (X[k][0], np.array([n, 0.1]))
    assert not Q.word2(P, X)["word"].startswith("LESS")


@pytest.mark.filterwarnings("ignore")
def test_no_change_of_the_start_at_all_gives_no_good_word():
    P, X = made(lambda w, dc: 0.3 * w)
    assert not Q.word2(P, {k: (0 * dc, dw) for k, (dc, dw) in X.items()})["word"].startswith("LESS")


def test_the_limits_are_met_or_not_as_the_page_says():
    base = {k: (1.0, 1.0) for k in PAGE}
    X = {k: (np.array([.5, 0]), np.array([-.5, 0])) for k in PAGE}
    at = lambda g: Q.word2({k: (1.0, float(np.sqrt(1 - g))) for k in base}, X)["word"]  # noqa: E731
    assert at(0.2501).startswith("LESS") and at(0.2499) == "NOT DECIDED" and at(0.1001) == "NOT DECIDED" and at(0.0999) == "DOES NOT HELP" and at(-0.3) == "DOES NOT HELP"


def test_the_paper_forecast_exists_for_all_13():
    paper = json.loads((D62 / "results/aim_numbers_2026-12-24.json").read_bytes())["paper_twist_deg_record_and_aimed"]
    assert all(len(paper[f"{t} {g}"]) == 2 for t, g in PAGE)


@pytest.mark.parametrize("gone", [n for s in ("step1", "step2") for n in PLAN["steps"][s]])
def test_no_report_while_a_job_is_missing(tmp_path, gone):
    for n in [n for s in ("trial", "step1", "step2") for n in PLAN["steps"][s]]:
        if n != gone:
            (tmp_path / f"{n}.ok").write_text("x")
    with pytest.raises(RuntimeError, match="not all half turns"):
        Q.step2(None, ROOT, tmp_path)


def test_a_mark_without_its_files_gives_no_report(tmp_path, capsys, monkeypatch):
    for n in [n for s in ("trial", "step1", "step2") for n in PLAN["steps"][s]]:
        (tmp_path / f"{n}.ok").write_text("x")
    monkeypatch.setattr(sys, "argv", ["aim_read.py", "step2", "--code", str(ROOT), "--out", str(tmp_path)])
    assert Q.main() == 7 and "word" not in capsys.readouterr().out


# ---- 5. the branch that flies to the end of its tour ------------------------------------------------------------------------------------------------------------------
def end_of_tour(tmp, stop=None, spoil=None):
    """``finish_at_the_end`` with what ``scored_tour`` really returns: the dictionaries of the tour itself, handoffs with NUMBERS as names, HOLD_end last. All places and values made up."""
    row = A.job_of("step2_s28169")["rows"][-1]
    k, tag = row["receive"], row["tag"]
    names = ["H0", f"T1_{k}", *(f"{p}_{k}" for p in ("R1", "R2", "R3", "R4", "R5", "R6")), *(() if stop else (f"{p}_{tag}" for p in ("Z", "TP", "TA", "TURN", "TR"))), "SAFE_STOP" if stop else "HOLD_end"]
    phases = {n: {"unsupported_steps": 0, "sim_s": 1.0} for n in names}
    poses = {n: {s: (np.array([0, 0, 0.17]), np.eye(3)) for s in ("A", "B")} | {"res": 0.1} for n in names}
    t = {n: float(i) for i, n in enumerate(names)}
    turns = {} if stop else {tag: {"face": "R2", "move": {"core_rot_deg": 0.0, "nontarget_drift_deg": 0.1, "core_slip_mm": 0.1, "turn_error_deg": 0.1}}}
    sim = types.SimpleNamespace(violations=[], numerical_failures=[])
    trace = np.zeros((40, F.TRACE_COLS))
    trace[:, 0] = np.linspace(0, len(names), 40)
    new = list(trace + 20.0)
    h = types.SimpleNamespace(trace=list(trace), d=types.SimpleNamespace(time=0.0), mon=types.SimpleNamespace(online=[]), arm=types.SimpleNamespace(sim=sim))
    codes = []
    d = A.Director([row], ["aimed"], lambda *a: {"same": True}, tmp / "job", {"job": "step2_s28169", "tour": "s28169"}, fork=lambda: 0, leave=codes.append)
    A.die_with, keep = lambda p: None, A.die_with
    try:
        first = {n: phases[n] for n in names[:2]}
        d.audit(h, first, poses, t, {}, {}, {})
        d.before_receive(k)                                               # the branch begins after T1
    finally:
        A.die_with = keep
    h.d.time, h.trace = float(len(names)), h.trace + new                  # what the branch itself flies
    rec = {"safe_stop": {"reason": stop} if stop else None, "phases": phases, "turn_logs": turns, "handoff_logs": {k: {"A7d": []}}, "carry_logs": {},
           "phase_end_core_pose": {n: {"t": t[n], **{s: {"p_mm": [0.0, 0.0, 170.0], "R": np.eye(3).tolist()} for s in ("A", "B")}} for n in names}}
    if spoil:
        spoil(rec)
    A.finish_at_the_end(d, rec, {})
    return codes, tmp / "job" / f"SEALED_{tag}__aimed.json", names, k


def test_the_end_of_the_tour_is_saved_whole(tmp_path):
    codes, f, names, k = end_of_tour(tmp_path)
    r = json.loads(f.read_bytes())
    assert codes == [A.DONE] and list(r["phases"]) == names[1:] and r["ended"] == "with the tour" and r["stop"] is None and list(r["handoffs"]) == [str(k)] and set(r["poses"]) == set(names[1:])
    assert r["poses"]["HOLD_end"]["A"]["p_mm"] == [0.0, 0.0, 170.0] and A.lacks(f.parent, f.stem) == []


def test_a_safe_stop_on_the_way_is_saved_as_one(tmp_path):
    codes, f, names, k = end_of_tour(tmp_path, stop="drop suspected")
    r = json.loads(f.read_bytes())
    assert codes == [A.DONE] and r["stop"] == "drop suspected" and r["ended"] == "by a safe stop"


@pytest.mark.parametrize("spoil", [lambda r: r["phases"].pop("TURN_t18"), lambda r: r["turn_logs"].clear(), lambda r: r["phase_end_core_pose"].pop("TA_t18"), lambda r: r["turn_logs"]["t18"]["move"].update(core_rot_deg=float("nan"))])
def test_an_end_that_lacks_something_is_not_called_complete(tmp_path, spoil, capsys):
    assert end_of_tour(tmp_path, spoil=spoil)[0] == [A.NOT_SAVED] and "NOT SAVED: trace" not in capsys.readouterr().out


def test_t18_is_really_the_last_thing_of_its_tour():
    ops = ops_of("s28169")
    k = [i for i, o in enumerate(ops) if o["op"] in ("a_receive", "b_receive")]
    assert ops[-1]["op"] == "turn" and k[-1] == len(ops) - 2 and len(k) == TWO["rows"][-1]["receive"]
    for tour, tag in PAGE[:-1]:                                           # every other branch ends with a handoff
        assert any(o["op"] == "b_receive" for o in ops_of(tour)[[i for i, o in enumerate(ops_of(tour)) if o["op"] == "turn"][0]:]), (tour, tag)


# ---- 4. the launcher: hours -------------------------------------------------------------------------------------------------------------------------------------------
STUB = "import sys, time, pathlib\nargs = sys.argv[1:]\nif 'run' in args: time.sleep(6)\nprint('complete: yes\\nhard stop: no')\n"


@pytest.fixture
def x(tmp_path, monkeypatch):
    (tmp_path / "stub.py").write_text(STUB)
    monkeypatch.setattr(L.L, "others", lambda: [])
    monkeypatch.setattr(L.L, "available_mb", lambda: 9000)
    monkeypatch.setattr(L, "left_behind", lambda: [])
    monkeypatch.setattr(L, "PULSE", 0.5)
    a = L.Launch(tmp_path, tmp_path, sys.executable, json.loads(json.dumps(PLAN)))
    a.python = lambda script, *args: [sys.executable, "-B", str(tmp_path / "stub.py"), *args]
    return a


def test_a_laptop_that_sleeps_uses_up_the_hours(x, monkeypatch, capsys):
    """KNOWN LIMIT, not a wrong reading: hours are wall-clock time. A sleep of the laptop during a job counts, and a long one ends the job and the step."""
    import time
    real, t0 = time.time, time.time()
    monkeypatch.setattr(L.time, "time", lambda: real() + (10 * 3600 if real() - t0 > 2 else 0))
    assert x.go("step2") == 2 and "hours are used up" in capsys.readouterr().out and x.hours.used() > 10 and not list(x.out.glob("*.ok"))


def test_killed_between_the_end_of_a_job_and_its_mark(x):
    """A finished job without its mark is flown again; its old files are put aside, not mixed."""
    (x.out / "step2_s28167").mkdir()
    (x.out / "step2_s28167/SEALED_t2__aimed.json").write_text("old")
    x.aside("step2_s28167")
    assert not (x.out / "step2_s28167").exists() and len(list(x.out.glob("step2_s28167__interrupted_*"))) == 1


def test_all_four_jobs_fit_even_when_slow():
    used = 0.0
    for n in PLAN["steps"]["step2"]:
        s = PLAN["jobs"][n]["sim_s"]
        assert used + s * 22 / 3600 <= 10.0
        used += s * 22 / 3600
    left = 10 - PLAN["jobs"]["step2_s28169"]["sim_s"] * 22 / 3600 - sum(PLAN["jobs"][n]["sim_s"] for n in PLAN["steps"]["step2"][:3]) * 14 / 3600
    assert 2.0 < left < 3.0                                               # hours that may be lost before the last job, at step 1's speed
