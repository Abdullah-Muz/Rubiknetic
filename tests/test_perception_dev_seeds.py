"""D47: the list of used development seeds against the result files, the render plan and draft v3 of the plan. No MuJoCo, no picture."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1] / "experiments" / "D47_g5_perception"
sys.path.insert(0, str(HERE))
import dev_seeds as DS  # noqa: E402


def test_every_seed_of_a_pose_list_is_named_as_used():
    seen = {int(s) for f in HERE.glob("results_step2*_poses.json") for s in re.findall(r'"seed": (347\d\d)\b', f.read_text(encoding="utf-8"))}
    assert seen == {34728, 34729, 34730, 34731, 34732, 34736, 34737, 34738, 34739} and seen <= set(DS.USED)


def test_it_agrees_with_the_render_plan_and_with_the_trial():
    text = (HERE / "step18_render_plan.py").read_text(encoding="utf-8")
    assert "SEEDS = tuple(range(34722, 34740))" in text and DS.BLOCK == tuple(range(34722, 34740))
    assert "R1_SEEDS = (34722, 34726)" in text and "TRIAL_SEED = 34727" in text and {34722, 34726, 34727} <= set(DS.USED)
    assert "(34736, 34737, 34738)" in (HERE / "step24_plan.py").read_text(encoding="utf-8")


def test_the_plan_names_the_same_free_seeds():
    assert DS.FREE == (34723, 34724, 34725, 34733, 34734, 34735)
    v3 = (HERE / "PHASE_5_G5_PREREGISTRATION_DRAFT_v3.md").read_text(encoding="utf-8")
    assert "34733-34735 were named as spare lists of R5 and not needed: free" in v3 and "34723-34725 were planned for an old run and never used: free" in v3


def test_a_used_seed_is_refused():
    assert DS.fresh(34733, 34734, 34735) == (34733, 34734, 34735)
    for bad, says in (((34732,), "was used: R5"), ((54000,), "outside"), ((55000,), "outside"), ((34733, 34733), "twice")):
        with pytest.raises(ValueError, match=says):
            DS.fresh(*bad)
    json.dumps(DS.USED)
