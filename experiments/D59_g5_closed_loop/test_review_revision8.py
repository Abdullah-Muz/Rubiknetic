"""Review of D59 revision 8 (2026-12-24; DEVELOPMENT; UNSCORED): the table of the usual slide. Strict expected failures are open findings U1 to U3 of REVIEW_REVISION_4_2026-12-24.md."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import expected_slide as X  # noqa: E402
import slip_interface as SI  # noqa: E402

hole = lambda why: pytest.mark.xfail(strict=True, raises=AssertionError, reason=why)  # noqa: E731
HOLD = np.array([0, 0, 0.1])


def gripper(approach: str, pad: str):
    v = lambda s: np.eye(3)["xyz".index(s[1])] * (1 if s[0] == "+" else -1)  # noqa: E731
    z, y = v(approach), v(pad)
    R = np.column_stack([np.cross(y, z), y, z])
    return R, np.array([0.5, 0, 0.3]) - R @ HOLD


def seen(g, slide_mm, turn=np.eye(3)):
    """The cube in the room when it sits ``slide_mm`` beside its first place in the gripper."""
    return g[0] @ turn, g[1] + g[0] @ (HOLD + np.asarray(slide_mm) * 1e-3)


WAY = [gripper("+y", "+z"), gripper("+x", "+y"), gripper("-z", "-y")]


@hole("U1: the table does not say for which model, grip force and carry time it was made, so nothing can refuse an old one")
def test_U1_the_table_names_what_it_was_made_for():
    keys = {k.lower() for k in json.loads(X.TABLE.read_text())}
    assert any("model" in k for k in keys) and any("grip" in k for k in keys) and any("time" in k or k.endswith("_s") for k in keys), keys


def two_carries(middle):
    det = SI.Step18Detector()
    det.new_grasp(0, "A")
    table = X.Table.load()
    now = table.moved_reference((np.eye(3), HOLD), WAY)                                       # exactly the usual slides of both carries
    pt = lambda g, c, n: SI.SlipPoint(0, "A", g, c, (f"i{n}",))  # noqa: E731
    det.step(pt(WAY[0], seen(WAY[0], [0, 0, 0]), 0))
    det.step(pt(middle, None, 1))
    return det.step(pt(WAY[2], seen(WAY[2], 1e3 * (now[1] - HOLD), now[0]), 2))


def test_U2_two_usual_carries_are_no_slip():
    assert two_carries(WAY[1]) == SI.OK


@hole("U2: a look without a gripper pose is left out of the way; two carries then pass for a third kind, 3 mm beside. Should be UNKNOWN")
def test_U2_a_gap_in_the_way_is_not_measured():
    assert two_carries(None) == SI.UNKNOWN


@hole("U3: a table may call any slide usual, also 6 mm; no upper line")
def test_U3_a_harmful_slide_does_not_become_usual():
    t = X.Table({"+y+z>+x+y": {"carries": 9, "tours": 9, "slide_mm": [0, 0, 6.0], "turn_deg": [0, 0, 0]}})
    assert t.moved_reference((np.eye(3), HOLD), WAY[:2]) is None
