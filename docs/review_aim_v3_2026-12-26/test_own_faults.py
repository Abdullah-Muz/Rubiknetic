"""Second reader's own tests of aiming step 3 (73c70220, programs 9e115d59e93ac4ce; DEVELOPMENT; UNSCORED; 2026-12-26). Made-up twists on played-back tours of round 3; no simulation, no MuJoCo, no value printed.

  AIM_CODE=<checkout at 73c70220> PYTHONPATH=$AIM_CODE/src python -B -m pytest -p no:cacheprovider -o addopts= -q test_own_faults.py
The author's stand-ins (``Play``, ``fly``, ``made``, ``launcher``) are used; the questions are mine. Tests named KNOWN_ describe something that the programs do NOT notice."""
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import itertools  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import shutil  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

D62 = Path(os.environ["AIM_CODE"]) / "experiments/D62_g4_repairs"
sys.path[:0] = [str(D62)]
import test_d62_aim3 as T  # noqa: E402
import test_d62_aim3_launch as TL  # noqa: E402
from test_d62_aim3 import C  # noqa: E402,F401
from test_d62_aim3_launch import out, x  # noqa: E402,F401

L, R, T3, V, W = TL.L, T.R, T.T3, T.R.V, T.W
ONE = 528169                                                         # four counted half turns


@pytest.fixture
def one(tmp_path, monkeypatch):
    T.made(tmp_path / "fix", monkeypatch)

    def go(**kw):
        folder = tmp_path / f"o{len(list(tmp_path.iterdir()))}"
        assert T.fly(folder, ONE, monkeypatch, **kw) == 0
        return folder, R.Tour(folder, ONE)
    return go


# ---- 1. numbers -------------------------------------------------------------------------------------------------------------------------------------------------------
def test_admitting_the_ten_opens_nothing_else():
    st = T.NS(SEEDS_OK=((29875, 29899), (28100, 28199)))
    W.admit(st, T3.plan())
    ok = lambda s: any(lo <= s <= hi for lo, hi in st.SEEDS_OK)  # noqa: E731
    closed = [*range(33000, 34000), *range(29000, 29875), *range(28200, 28210), *range(40000, 43100, 50), *range(50752, 50792), *range(52000, 53000, 10), 34722, 34726, 887100, 887200, 752000]
    assert not any(map(ok, closed)) and all(map(ok, T3.plan()["tours"]))


# ---- 3. flight, copies, saving -------------------------------------------------------------------------------------------------------------------------------------------
def test_a_is_the_copy_and_b_the_main_line_for_every_pair(one):
    size = iter([0.31, 0.52, 0.73, 0.94, 1.11, 1.22, 1.33, 1.44])
    a, b = {}, {}
    f = lambda d: lambda x: d.setdefault(round(x, 9), next(size))  # noqa: E731     each recorded twist gets its own made-up size
    _, t = one(a=f(a), b=f(b))
    good, left = R.pairs(t)
    assert not left and len(good) == 4 and len({p["a"] for p in good}) == 4
    assert sorted(p["a"] for p in good) == pytest.approx(sorted(a.values())) and sorted(p["b"] for p in good) == pytest.approx(sorted(b.values()))
    assert all(p["b"] == pytest.approx(b[k]) for p in good for k in b if abs(k - p["a"]) < 1e-6)             # partners stay partners


def test_two_copies_exchanged_are_noticed(one):
    folder, t = one()
    d, (p, q) = folder / f"d{ONE}", [r["tag"] for r in t.rows][:2]
    for e in ("json", "npz"):
        x, y = d / f"SEALED_{p}__without.{e}", d / f"SEALED_{q}__without.{e}"
        x.rename(d / "z"), y.rename(x), (d / "z").rename(y)
    assert R.lacks(folder, ONE)


def test_the_place_of_a_fault_in_one_of_several_carries(one, C):  # noqa: F811
    """'Unless the copy shows the same at the same place': the number of a carry is not looked at. Needs a fault in the copy as well."""
    _, t = one()
    names = [p for p in t.rec["phases"] if R.base(p) == "C2_carry"]
    if len(names) < 2:
        pytest.skip("only one carry here")
    t.rec["phases"][names[0]]["unsupported_steps"] = 3
    a = R.happened(C, t.rec, [names[0]], {}, [], set())
    t.rec["phases"][names[1]]["unsupported_steps"] = 3
    b = R.happened(C, t.rec, [names[1]], {}, [], set())
    assert a == b                                                                                            # KNOWN: the two places are one for the program


# ---- 4. held -----------------------------------------------------------------------------------------------------------------------------------------------------------------
def held(reason="A7d: drop suspected", spoil=None, **rec):
    t = np.arange(0, 10, 0.005)
    tr = np.zeros((len(t), 19))
    tr[:, 0], tr[:, 3:7] = t, 5.0
    names = ["H0", "Z_5", "P1_5", "H1_5", "H2_5", "H3_5", "H4_5", "SAFE_STOP"]
    if spoil:
        spoil(tr, t)
    r = {"unsupported_steps_total": 0, "first_unsupported_t": None, "phases": {n: {} for n in names}, "phase_end_core_pose": {n: {"t": float(i + 1)} for i, n in enumerate(names)}, "safe_stop": {"k": 5, "reason": reason}, **rec}
    return R.held(r, tr)


def at(t0, col):
    return lambda tr, t: tr.__setitem__((int(np.argmin(abs(t - t0))), col), 0.0)


@pytest.mark.parametrize("t0, col, good", [(3.5, 3, False), (3.5, 4, False), (3.5, 5, True), (6.5, 5, False), (6.5, 6, False), (6.5, 3, True), (9.9, 6, False), (1.5, 3, True)])
def test_one_written_instant_without_a_pad_decides(t0, col, good):
    assert held(spoil=at(t0, col)) is good


def test_held_needs_the_whole_record():
    assert held() and not held(unsupported_steps_total=1) and not held(first_unsupported_t=3.0) and not held(unsupported_steps_total=None)
    assert held("A2/I1 failed") and not held("A2/I1 failed (A empty)", at(5.0, 3))
    assert held("carry loss suspected") and held("carry/transit start discontinuity")
    assert R.own_stop("carry/transit start discontinuity") and R.own_stop("carry loss suspected") and R.own_stop("jam_stop") is None and R.own_stop("jam_stop+R2") is None


# ---- 4. words --------------------------------------------------------------------------------------------------------------------------------------------------------------
def own_word(S):
    A = np.concatenate(S)
    if len(A) < 18:
        return "NOT DECIDED: too few pairs"
    G, d = 1 - A[:, 1].sum() / A[:, 0].sum(), np.array([s[:, 0].sum() - s[:, 1].sum() for s in S])
    if G >= 0.25 and np.mean([np.dot(q, d) >= d.sum() - 1e-12 for q in itertools.product((1, -1), repeat=len(d))]) <= 0.05:
        return "LESS TWIST IN NEW TOURS"
    if G <= 0.10:
        return "NOT DECIDED: too few large turns" if np.mean(A[:, 0] > 1) < 0.25 and A[:, 1].mean() <= 0.6 else "DOES NOT HELP"
    return "NOT DECIDED"


def test_the_word_against_an_own_version():
    seen = []
    for i in range(400):
        g = np.random.default_rng(i)
        n = [int(v) for v in g.integers(1 if i % 7 == 0 else 2, 4, 10)]
        big, less = g.uniform(0.3, 1.3), g.uniform(0.3, 1.6)
        S = [np.c_[(big * g.rayleigh(0.8, k)) ** 2, (less * big * g.rayleigh(0.8, k)) ** 2] for k in n]
        seen.append(V.word(S))
        assert seen[-1] == own_word(S), i
        P = np.concatenate(S[:5])
        assert (V.look(S[:5]) == "end") == (P[:, 1].sum() >= P[:, 0].sum() and not (np.mean(P[:, 0] > 1) < 0.25 and P[:, 1].mean() <= 0.6))
    assert len(set(seen)) == 5


def test_a_missing_number_gives_no_good_word():
    for w in (0, 1):
        S = [np.array([[1.5, 0.3], [1.2, 0.3]]) for _ in range(10)]
        assert V.word(S).startswith("LESS")
        S[3][1, w] = np.nan
        assert not V.word(S).startswith("LESS")


# ---- 4. launcher --------------------------------------------------------------------------------------------------------------------------------------------------------------
def test_the_check_after_three_uses_the_flights_real_seconds(x, out):  # noqa: F811
    for n, h in zip(TL.TEN[:3], (2.0, 3.0, 4.0)):
        (out / f"d{n}").mkdir()
        (out / f"d{n}/flight.json").write_text(json.dumps({"sim_s": 500.0, "copies_sim_s": {"t2": 40.0, "t4": 60.0}}))
        x.hours.add(job=f"d{n}", seconds=9999.0, code=4)                                                   # a lost start counts among the hours used, not in the speed
        x.hours.add(job=f"d{n}", seconds=3600 * h, code=0)
    T_ = json.loads(T3.FIXED.read_bytes())["tours"]
    used = 9 + 3 * 9999 / 3600
    assert x.hours.used() == pytest.approx(used, abs=0.01)
    more = 9 / 1800 * 7 * 600
    assert (x.time_check(T_) == 0) == (used + more <= 48)


def test_a_stop_in_tour_two_leaves_the_rest_unflown_and_unread(x, out):  # noqa: F811
    TL.script(out, {f"check:{TL.TEN[1]}": [3, "complete: yes\nended early: no\nSTOP: YES: a turn above 2.0 degrees"]})
    assert x.go("tours") == 6 and [c for c in TL.calls(out) if c.startswith("tour")] == [f"tour:{n}" for n in TL.TEN[:2]] and not {"look", "report"} & set(TL.calls(out))
    assert launcher_says_no(out)


def launcher_says_no(out_):
    return "STOP has ended" in TL.launcher(out_).before("tours")


def test_KNOWN_a_program_changed_while_the_tours_run_is_not_noticed(x, out, monkeypatch):  # noqa: F811
    """The checksum is asked for once, at the start of the command. 28 hours later the files of that moment are used."""
    asked = []
    monkeypatch.setattr(L, "checksum", lambda *a: asked.append(1) or f"{len(asked):016d}")
    assert x.go("tours") == 0 and len(asked) == 0


def test_KNOWN_the_fixed_file_is_compared_with_the_commit_only_at_the_start(x, out, monkeypatch):  # noqa: F811
    asked = []
    monkeypatch.setattr(L, "committed", lambda *a, **k: asked.append(1))
    assert x.go("tours") == 0 and asked == []


def test_a_fixed_file_changed_between_two_tours_is_noticed_by_the_check(one, monkeypatch):
    folder, _ = one()
    f = json.loads(T3.FIXED.read_bytes())
    f["what"] += " "
    T3.FIXED.write_bytes(T3.as_bytes(f))
    assert "number, plan or angles" in R.lacks(folder, ONE)
