"""D47 step 21: list of R1b, its gate and the stop rule. No MuJoCo, no picture."""
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1] / "experiments/D47_g5_perception"
sys.path.insert(0, str(HERE))
import step18_render_plan as P  # noqa: E402
import step18_s1_from_renders as S1  # noqa: E402
import step20_score_r1 as SC  # noqa: E402
import step21_gate as G  # noqa: E402


def test_list_of_r1b():
    p = P.plan("R1b")
    assert P.check({"R1b": p}) == {"R1b": 640} and len(p) == 160
    assert len({(x["seed"], x["draw"]) for x in p}) == 160
    assert {x["seed"] for x in p} <= {34728, 34729, 34730, 34731}
    assert [x["pose"] for x in p] == list(range(40)) * 4


def test_one_fit_of_all_parts_at_the_nominal_sensor(tmp_path):
    S1.allowed(tmp_path, "R1b", [0, 1, 2, 3], "nominal")
    for parts, level in (([0], "nominal"), ([0, 1], "nominal"), ([0, 1, 2, 3], "none")):
        with pytest.raises(SystemExit):
            S1.allowed(tmp_path, "R1b", parts, level)
    S1.note(tmp_path, verdict="NOT_CALIBRATED", run="R1b", parts=[0, 1, 2, 3], level="nominal")
    with pytest.raises(SystemExit):
        S1.allowed(tmp_path, "R1b", [0, 1, 2, 3], "nominal")
    with pytest.raises(SystemExit):
        SC.final_parts(tmp_path, "R1b")


@pytest.mark.parametrize("rows, stop", [
    ([], False), ([("camera", 160, "CALIBRATED", False, 1.4)], False), ([("camera", 160, "CALIBRATED", False, 1.6)], True), ([("slip", 160, "CALIBRATED", False, 1.1)] * 2, True),
    ([("arm", 160, "CALIBRATED", False, 5.0)] * 3, False), ([("camera", 80, "CALIBRATED", False, 5.0)] * 3, False), ([("camera", 160, "NOT_CALIBRATED", False, 9.0)] * 3, False)])
def test_stop_rule(rows, stop):
    assert bool(G.blind([dict(zip(("kind", "n", "status", "good", "over_line"), r), note="x") for r in rows])) is stop


def test_the_gate_is_closed_by_the_stop_rule():
    rows = json.loads((HERE / "results_step21_blind.json").read_text())["rows"]
    assert "STOP RULE MET" in G.blind(rows)
    code, why = G.gate("render-0", ["P-232"], log="| P-232 | R1 with run_r1.sh | APPROVED (USER DECISION 2026-12-24) |")
    assert code == 4 and any("STOP RULE" in w for w in why) and any("run_r1b.sh" in w for w in why)
