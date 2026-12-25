"""D47 step 23: list, rules and gate of R5. No MuJoCo, no picture; needs no result of R5."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parents[1] / "experiments/D47_g5_perception"
sys.path.insert(0, str(HERE))
import step18_render_plan as P  # noqa: E402
import step20_score_r1 as SC  # noqa: E402
import step23_gate as G  # noqa: E402
import step23_poses as PO  # noqa: E402
import step23_score as S  # noqa: E402
import step23_trial as T  # noqa: E402
import step23_verdict as V  # noqa: E402


@pytest.fixture
def poses(tmp_path, monkeypatch):
    f = tmp_path / "p.json"
    f.write_text(json.dumps({"seed": 34732, "again": 8, "poses": [{"k": k, "q": [0.1 * k] * 7} for k in range(80)]}))
    monkeypatch.setattr(P, "R5_POSES", f)


def test_list_of_r5(poses):
    p = P.plan("R5")
    assert P.check({"R5": p}) == {"R5": 352} and P.check({"T5": P.plan("T5")}) == {"T5": 4}
    assert [len([x for x in p if x["part"] == k]) for k in range(3)] == [40, 40, 8]
    a, b = p[:8], p[80:]
    assert all(x["draw"] == y["draw"] and x["q"] == y["q"] and x["pose"] == y["pose"] and x["seed"] == y["seed"] for x, y in zip(a, b)) and len({x["draw"] for x in p}) == 80
    assert P.plan("T5")[0]["seed"] == P.TRIAL_SEED and {k: v for k, v in P.plan("T5")[0].items() if k != "id"} == {k: v for k, v in P.plan("T")[0].items() if k != "id"}


def test_seeds_are_new_and_the_stream_is_its_own():
    assert set(PO.SEEDS) <= set(P.SEEDS) and not set(PO.SEEDS) & {*P.R1_SEEDS, P.TRIAL_SEED, 34723, 34724, 34725, 34728, 34729, 34730, 34731}
    assert np.linalg.norm(P.arm_target(34732, "R5", 0, 0)[0] - P.arm_target(34732, "R1", 0, 0)[0]) > 1e-3


def test_rule_for_the_list():
    a = np.full((80, 4), 0.4)
    assert PO.takes(a)
    a[:41, 3] = 0.17
    assert not PO.takes(a)


def test_every_case_has_an_outcome():
    assert set(S.OUTCOMES) == {(a, b) for a in ("CALIBRATED", "NOT_CALIBRATED") for b in (True, False, None)}
    assert [k for k, v in S.OUTCOMES.items() if v[0] == "PASS"] == [("CALIBRATED", True)] and S.OUTCOMES[("CALIBRATED", False)][0] == "FAIL, SERIOUS"


def test_what_is_good():
    v = dict.fromkeys(S.LINES, 0.1)
    assert S.judge(v)[1] is True
    assert S.judge({**v, "position_mm": 5.0, "focal_pct": 3.0})[1] is True                                # the plan's camera lines decide nothing
    assert S.judge({**v, "cube_120_mm": 0.351})[1] is False
    assert S.judge({**v, "silhouette_p99_px": None})[1] is None and S.judge({**v, "silhouette_p99_px": None, "cube_120_mm": 0.4})[1] is False and S.judge({**v, "cube_120_mm": float("nan")})[1] is None


def test_one_verdict_and_closed_labels(tmp_path):
    V.allowed(tmp_path)
    with pytest.raises(SystemExit):
        SC.final_parts(tmp_path, "R5")
    with pytest.raises(SystemExit):
        S.score(tmp_path)
    V.note(tmp_path, start=True)
    V.allowed(tmp_path)                                                   # a stopped start is no verdict
    V.note(tmp_path, verdict="NOT_CALIBRATED")
    with pytest.raises(SystemExit):
        V.allowed(tmp_path)


def test_trial_needs_the_same_four_pictures():
    a = {"renders": 4, "images_sha256": "x"}
    assert T.compare(a, dict(a)) and not T.compare(a, {**a, "images_sha256": "y"}) and not T.compare({**a, "renders": 3}, {**a, "renders": 3})


ROW = "| P-250 | **R5 may run with run_r5.sh; for this checker the 1 mm line is dropped** beside the user's other project | APPROVED (USER DECISION 2026-12-25) |"


@pytest.mark.parametrize("row, ok", [(ROW, True), (ROW.replace("USER DECISION", "USER STANDING APPROVAL, P-214)("), False), (ROW.replace("the 1 mm line is dropped", "the line stays"), False), (ROW.replace("P-250", "P-251"), False), ("", False)])
def test_only_the_users_own_rows_count(row, ok):
    text = G.user_rows(row, ["P-250"])
    assert all(w in text for w in G.YES) is ok


def test_gate_is_closed_without_rows_and_reader():
    code, why = G.gate("render-0", ["P-250"], log="")
    assert code == 4 and any("run_r5.sh" in w for w in why) and any("second reader" in w for w in why)


def test_the_checker_is_the_counted_one():
    assert G.d5_changed() == []


def test_estimation_side_names_no_scoring():
    text = (HERE / "step23_verdict.py").read_text(encoding="utf-8")
    assert not any(w in text for w in ("step20_score", "step23_score", "_labels.json", "step18_render_plan")) and "install_guard()" in text
