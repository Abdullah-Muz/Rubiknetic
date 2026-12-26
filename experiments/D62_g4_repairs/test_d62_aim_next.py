"""D62, after aiming step 2: the table of half turns, the draft's rule, and what the two pages say. No simulation, MuJoCo is blocked."""
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import json  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import aim_data as D  # noqa: E402
import aim_next_numbers as N  # noqa: E402

ROOT = Path(os.environ.get("RUBIKNETIC_ROOT", "/mnt/c/dev/Rubiknetic"))
need = pytest.mark.skipif(not (ROOT / "experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28163.json").is_file(), reason="the records are not here")
DATA = json.loads((HERE / "results/aim_data_2026-12-26.json").read_bytes())
OUT = json.loads((HERE / "results/aim_next_numbers_2026-12-26.json").read_bytes())
REPORT = json.loads((HERE / "results/REPORT_aim_step2_2026-12-26.json").read_bytes())


@need
def test_the_same_fixed_numbers_as_in_the_table():
    A, B = D.fit([e for e in D.gather(ROOT) if e["set"] != "PR3"]), json.loads((HERE / "aim_table.json").read_bytes())["fixed_numbers"]

    def same(a, b):
        return all(same(a[k], b[k]) for k in a) if isinstance(a, dict) else np.allclose(a, b, atol=1e-8)
    assert all(same(A[k], B[k]) for k in A)


def test_the_table_agrees_with_the_report():
    L = {(r["tour"], r["tag"]): r for r in DATA["rows"] if r["aimed"]}
    assert len(DATA["rows"]) == 37 and len(L) == 13
    for b in REPORT["branches"]:
        r = L[(b["tour"], b["turn"])]
        assert np.linalg.norm(r["w"]) == pytest.approx(b["twist_deg"]["record"], abs=1e-5) and np.linalg.norm(r["aimed"]["w"]) == pytest.approx(b["twist_deg"]["with the angle"], abs=1e-5)
    assert OUT["explain"]["only_a_part_of_the_angle"]["1.0"] == {"all": round(REPORT["G"], 2), "without the three largest": round(REPORT["G_without_the_three_largest_recorded_turns"], 2)}


def test_the_chance_test_counts_right():
    assert N.chance_test(np.ones(5)) == 1 / 32 and N.chance_test(-np.ones(5)) == 1.0 and N.chance_test(np.array([1.0, 1, 1, 1, -5])) == pytest.approx(17 / 32)
    rng = np.random.default_rng(3)                                                  # with nothing to find it finds something in about 5 of 100
    assert np.mean([N.chance_test(rng.normal(0, 1, 10)) <= 0.05 for _ in range(4000)]) == pytest.approx(0.05, abs=0.012)


def test_the_words_of_the_draft():
    a = np.linspace(2, 4, 10)
    assert N.word(np.c_[a, 0.5 * a]) == "LESS TWIST IN NEW TOURS" and N.word(np.c_[a, 0.8 * a]) == "NOT DECIDED" and N.word(np.c_[a, 0.95 * a]) == "DOES NOT HELP" and N.word(np.c_[a, 1.5 * a]) == "DOES NOT HELP"
    b = a.copy()
    b[0], b[1:] = 40, b[1:]
    assert N.word(np.c_[b, np.r_[2, b[1:] * 1.05]]) == "NOT DECIDED"                 # one tour alone cannot carry the word, however large its gain


def test_the_new_tours_are_the_ones_in_the_draft():
    new, text = N.new_tours(), (HERE / "DRAFT_AIM_V3_NEW_TOURS.md").read_text(encoding="utf-8")
    assert new == OUT["new_tours"] and new["half_turns"] == 27 and len(new["tours"]) == 10
    assert all(f"| {k} | {v} |" in text for k, v in new["tours"].items())


def test_what_the_pages_must_say():
    draft, page = ((HERE / f).read_text(encoding="utf-8") for f in ("DRAFT_AIM_V3_NEW_TOURS.md", "AIM_STEP2_EXPLAINED_AND_NEXT.md"))
    for t in (draft, page):
        assert "The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot" in t and "NOT DECIDED" in t and "58 %" not in t
    assert draft.splitlines()[2].startswith("**DRAFT. NOT APPROVED.")
