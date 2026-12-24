"""D62: the numbers of the second design draft. MuJoCo is blocked. The last test needs the records (D61_PR3_ROOT)."""
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import os  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p_first_numbers as P  # noqa: E402

ROOT = Path(os.environ.get("D61_PR3_ROOT", "/mnt/c/dev/Rubiknetic"))


@pytest.mark.parametrize("case, word", [((0.3, 0.05, 0.5, 1.4), "go on"), ((0.3, -0.05, 0.6, 1.4), "not decided"), ((0.2, 0.05, 0.4, 1.4), "not decided"), ((0.1, -0.1, 0.2, 1.4), "give up"),
                                        ((-0.05, -0.4, 0.3, 1.4), "give up"), ((0.6, 0.4, 0.8, 2.01), "stop")])
def test_every_result_has_one_verdict(case, word):
    assert P.verdict(*case) == word


def test_the_paired_estimate_is_exact_without_scatter():
    rng = np.random.default_rng(0)
    est, lo, hi = P.go_on([[(1.0, np.sqrt(0.6)), (1.5, 1.5 * np.sqrt(0.6))], [(0.4, 0.4 * np.sqrt(0.6))]], rng)
    assert abs(est - 0.4) < 1e-12 and abs(lo - 0.4) < 1e-9 and abs(hi - 0.4) < 1e-9


def test_pressing_cannot_turn_the_cube_about_its_own_direction():
    """B comes from world +x and grips across A's pads. The direction it presses in is at right angles to A's pad normal and to B's approach; about that axis nothing is straightened."""
    for side, approach in (("+x", [-1, 0, 0]), ("+y", [0, -1, 0]), ("-y", [0, 1, 0])):
        z = np.array(approach)                                        # A holds from the side opposite to the turn
        for y in ([0, 0, 1], [0, 1, 0], [1, 0, 0]):
            y = np.array(y)
            press = np.cross(y, [1, 0, 0])
            if y @ z or not press.any():                              # not a normal of A's pads here, or B could not grip across them
                continue
            free = {0: np.cross(y, z), 2: z}
            not_reached = [k for k, v in free.items() if abs(v @ press) == 1]
            assert not_reached == ([0] if side == "+x" else [2])
            assert (P.ACROSS in P.REACHED[side]) == (0 not in not_reached) and P.NORMAL in P.REACHED[side]


@pytest.mark.skipif(not (ROOT / "experiments/E9_scored_g4/pilot_r3/run/results/PR3").is_dir(), reason="the records are not here")
def test_reach_from_the_records():
    rows = P.C.turns(ROOT)
    r = P.reach(rows, [x for x in rows if x["hold"] == "c1"])
    assert (r["half"]["today"], r["half"]["what P reaches"], r["half"]["all axes"]) == (0.943, 0.778, 0.709)
    assert r["half, side +y"]["what P reaches"] == r["half, side +y"]["all axes"]          # there the missing axis does not matter


def test_the_page_quotes_the_stored_numbers():
    import json
    r = json.loads((Path(__file__).resolve().parent / "results/p_first_numbers_2026-12-24.json").read_bytes())
    page = (Path(__file__).resolve().parent / "DESIGN_DRAFT.md").read_text(encoding="utf-8")
    have = r["half_turns_with_a_record_without_P"]
    n = {s: sum(sum(v.values()) for k, v in have.items() if k.startswith(s)) for s in ("PR3", "PR2")}
    assert f"10 one-layer tours ({n['PR3']} half turns), PR2 has 5 ({n['PR2']} half turns)" in page and sum(n.values()) == r["half_turns_PR2_PR3"]
    span = lambda x: f"{min(x)} to {max(x)} %"  # noqa: E731
    for share in ("0.0", "0.2", "0.3", "0.5"):
        cells = []
        for tours in (10, 15):
            c = [r["rule_percent"][f"{tours} tours, own part {own}, P removes {share}"] for own in ("0.0", "0.5", "0.8")]
            cells += [span([x["go on"] for x in c]), span([x["give up"] + x["stop"] for x in c])]
        assert f"| {share if share != '0.0' else '0'} | {' | '.join(cells)} |" in page, (share, cells)
