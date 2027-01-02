"""D82 tests: the words, the copies' names and waits, the door to the reader. No MuJoCo, no simulation."""
import copy
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import read2 as R  # noqa: E402
import square2 as S  # noqa: E402
import launch2  # noqa: E402

STILL = {"counts": True, "fails": [], "slip_mm": 0.0, "crooked": {"when the move begins": [0, 0, 0]}, "cube_place_mm": [0, 0, 0]}


def runs(drift=0.4, twist=0.8, **side):
    """Turn -> three copies; side: another drift of the half turns at one side."""
    return {t: [{**STILL, "drift": side.get({"+y": "plus", "-y": "minus"}[c["side"]], drift) if c["half"] else drift, "twist": twist} for _ in range(3)] for t, c in R.TURNS.items()}


def w(waited, squared, flown=None):
    return R.word(flown or {t: dict(STILL) for t in R.TURNS}, waited, squared)["word"]


def test_the_plan_holds_every_turn_of_the_rule():
    assert len(R.HALF) == 12 and len(R.QUARTER) == 5 and len(R.GROUPS["half turns at +y"]) == 8 and len(R.GROUPS["half turns at -y"]) == 4
    used = {"s28173", "s28178"}                                                       # D78's two tours
    assert not used & set(S.PLAN["jobs"]) and all(sum(c["half"] for c in x["tags"].values()) >= 2 for x in S.PLAN["jobs"].values())
    assert S.COPIES == ["waited_0", "waited_1", "waited_2", "squared_0", "squared_1", "squared_2"]


def test_the_words():
    a = runs()
    assert w(a, runs()) == "NOT SHOWN" and w(a, runs(0.2)) == "SQUARING HELPS" and w(a, runs(plus=0.1, minus=0.9)) == "SQUARING HELPS AT +Y"
    assert w(a, runs(0.4 * np.sqrt(2 / 3))) == "SQUARING HELPS" and w(a, runs(0.4 * np.sqrt(0.68))) == "NOT SHOWN"       # a third smaller, exactly and not quite
    assert w(a, runs(0.2, 1.0)) == "SQUARING DOES HARM" and w(a, runs(0.2, 0.9)) == "SQUARING HELPS"                      # twist: 1.56 and 1.27 times


def test_harm_and_what_does_not_count():
    a, q = runs(), runs(0.2)
    t, u = R.HALF[0], R.QUARTER[0]
    for change in (lambda x: x[t][0].update(broke="stopped"), lambda x: [c.update(fails=["f"]) for c in x[t][:2]], lambda x: x[t][1].update(cube_place_mm=[0, 0, 0.2]), lambda x: [c.update(drift=1.3) for c in x[t]],
                   lambda x: [c.update(drift=0.6) for v in R.QUARTER for c in x[v]]):
        b = copy.deepcopy(q)
        change(b)
        assert w(a, b) == "SQUARING DOES HARM"
    b = copy.deepcopy(q)
    b[t][0]["fails"] = ["f"]                                                          # one copy of three: chance
    assert w(a, b) == "SQUARING HELPS"
    for change in (lambda x: x[u].pop(), lambda x: x[u][2].update(counts=False)):
        b = copy.deepcopy(q)
        change(b)
        assert w(a, b) == w(b, q) == "NOT DECIDED"
    b = copy.deepcopy(a)
    b[t][0]["broke"] = "stopped"
    assert w(b, q) == "NOT DECIDED" and w(a, q, {**{x: dict(STILL) for x in R.TURNS}, t: {"counts": False}}) == "NOT DECIDED"


def test_chance_is_the_exact_share_of_swapped_signs():
    assert R.chance([1, 1, 1]) == 1 / 8 and R.chance([0, 0]) == 1.0 and R.chance([1, -1]) == 0.75 and R.chance([2, -1]) == 0.5


class Arm:
    def __init__(self):
        self.steps = []

    def secs(self, s):
        return round(s * 1000)

    def step(self, n=1):
        self.steps.append(n)


def test_a_copy_waits_longer_and_keeps_its_own_name(monkeypatch, tmp_path):
    seen = []
    monkeypatch.setattr(S.Repeats.__mro__[1], "fly", lambda self, original, arm, mv, tag, base, before: (seen.append(base), original(arm, mv), self.save(tag, base, {}, [], [])))
    monkeypatch.setattr(S.Repeats.__mro__[1], "save", lambda self, tag, base, rec, rows, trace: seen.append((S.Q.name_of(tag, base), rec["label"], rec["extra_wait_s"])))
    d, arm = S.Repeats({}, {}, None, None, tmp_path, {}), Arm()
    for c in (*S.COPIES, "flown"):
        d.fly(lambda a, m: seen.append("move"), arm, None, "t8", c, {})
    assert arm.steps == [200, 400, 200, 400]
    assert seen[:3] == ["waited", "move", ("SEALED_t8__waited_0", "waited_0", 0.0)] and seen[-4:] == [("SEALED_t8__squared_2", "squared_2", 0.4), "flown", "move", ("SEALED_t8__flown", "flown", 0.0)]
    assert S.Q.name_of("t8", "waited") == "SEALED_t8__waited"                          # put back


def test_the_reader_is_found_and_the_checksum_covers_everything(tmp_path):
    (tmp_path / "ENDED").write_text("now\n")
    L = launch2.Launch(out=tmp_path, script=HERE / "square2.py")
    assert L.read("x") == 0                                                            # nothing flown: no sealed file is asked for
    rep = json.loads((tmp_path / "REPORT.json").read_bytes())
    assert rep["word"] == "NOT DECIDED" and "No sealed file was opened" in rep["why"][0]
    assert len(launch2.programs()) == 16 and launch2.approved() is None
    assert all((HERE / f).is_file() for f in launch2.NEW) and all((S.D78 / f).is_file() for f in launch2.OLD)
