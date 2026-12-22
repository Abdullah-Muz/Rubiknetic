"""D47 step 18 (DEVELOPMENT, UNSCORED): rules of the slip monitor on synthetic poses. No image, no MuJoCo."""
from __future__ import annotations

import ast
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from rubiknetic.perception.edge_pose import exp_so3
from rubiknetic.perception.slip import OK, SLIP, UNKNOWN, CheckPoint, SlipConfig, SlipMonitor

ROOT = Path(__file__).resolve().parents[1]
G0 = (np.array([[0.0, 0, 1], [0, 1, 0], [-1, 0, 0]]), np.array([0.33, 0, 0.3]))
Q0 = (np.array([[0.0, -1, 0], [1, 0, 0], [0, 0, 1]]), np.array([0, 0, 0.1715]))


def cp(images, mm=0.0, deg=0.0, grasp=0, g=G0, pose=True):
    """Check point with the cube moved by mm along gripper y and turned by deg about gripper x."""
    R, t = exp_so3([np.radians(deg), 0, 0]) @ Q0[0], Q0[1] + [0, mm * 1e-3, 0]
    return CheckPoint(grasp, g, (g[0] @ R, g[0] @ t + g[1]) if pose else None, images)


def test_first_check_is_a_reference_then_ok():
    m = SlipMonitor()
    a = m.update(cp("a"))
    assert a.verdict == UNKNOWN and "reference" in a.why and a.handoff_allowed
    assert m.update(cp("b", 1.4, 2.9)).verdict == OK


def test_a_moving_gripper_is_no_slip():
    m = SlipMonitor()
    m.update(cp("a"))
    g = (exp_so3([0.3, -0.2, 0.4]) @ G0[0], G0[1] + [0.05, -0.04, 0.03])
    d = m.update(cp("b", g=g))
    assert d.verdict == OK and d.moved_mm < 1e-9 and d.turned_deg < 1e-5


@pytest.mark.parametrize("mm,deg", [(1.6, 0), (0, 3.1), (4, 8)])
def test_two_flags_confirm_a_slip(mm, deg):
    m = SlipMonitor()
    m.update(cp("a"))
    d = m.update(cp("b", mm, deg))
    assert d.verdict == UNKNOWN and d.flagged and d.pending and not d.handoff_allowed and not d.safe_stop
    d = m.update(cp("c", mm, deg))
    assert d.verdict == SLIP and d.safe_stop and not d.handoff_allowed
    assert m.update(cp("d", grasp=1)).verdict == SLIP                    # stop only: nothing takes it back


@pytest.mark.parametrize("ask", [True, False])
def test_a_handoff_never_clears_a_pending_warning(ask):
    m = SlipMonitor(SlipConfig(clear_on_second_ok=True))
    m.update(cp("a"))
    m.update(cp("b", 2.0))
    if ask:
        d = m.request_handoff()
        assert d.safe_stop and d.pending and not d.handoff_allowed
    for k, im in enumerate("cdef"):
        d = m.update(cp(im, grasp=1 + k // 2))                           # the new grasps look perfect
        assert d.verdict == UNKNOWN and d.safe_stop and d.pending and not d.handoff_allowed


def test_a_missing_pose_is_unknown_and_clears_nothing():
    m = SlipMonitor()
    assert m.update(cp("a", pose=False)).verdict == UNKNOWN
    m.update(cp("b"))
    assert m.update(cp("c", pose=False)).verdict == UNKNOWN
    m.update(cp("d", 2.0))
    d = m.update(cp("e", pose=False))
    assert d.verdict == UNKNOWN and d.pending and not d.handoff_allowed
    assert m.update(cp("f", 2.0)).verdict == SLIP


@pytest.mark.parametrize("bad", [np.full((3, 3), np.nan), np.diag([1.0, 1, -1]), 2 * np.eye(3)])
def test_an_invalid_rotation_is_no_pose(bad):
    m = SlipMonitor()
    m.update(cp("a"))
    c = cp("b")
    assert m.update(replace(c, cube=(bad, c.cube[1]))).why == "no valid pose"


def test_same_images_are_no_second_observation():
    m = SlipMonitor()
    m.update(cp("a"))
    m.update(cp("b", 2.0))
    d = m.update(cp("b", 2.0))
    assert d.verdict == UNKNOWN and d.pending
    assert m.update(cp("c", 2.0)).verdict == SLIP


def test_second_check_below_the_limit():
    """The plan's text keeps the warning; clearing is an option and needs other images."""
    for clear, want in ((False, UNKNOWN), (True, OK)):
        m = SlipMonitor(SlipConfig(clear_on_second_ok=clear))
        m.update(cp("a"))
        m.update(cp("b", 2.0))
        assert m.update(cp("b", 0.0)).pending
        d = m.update(cp("c", 0.0))
        assert d.verdict == want and d.pending != clear and d.handoff_allowed == clear


def test_new_grasp_without_warning_starts_a_new_reference():
    m = SlipMonitor()
    m.update(cp("a"))
    assert m.update(cp("b", 1.0)).verdict == OK
    assert "reference" in m.update(cp("c", 3.0, grasp=1)).why
    assert m.update(cp("d", 3.5, grasp=1)).verdict == OK


def test_small_slips_add_up():
    m = SlipMonitor()
    m.update(cp("a"))
    assert [m.update(cp(f"i{k}", 0.6 * k)).flagged for k in (1, 2, 3)] == [False, False, True]


def test_module_reads_no_simulator_value():
    src = (ROOT / "src/rubiknetic/perception/slip.py").read_text(encoding="utf-8")
    mods = {a.name for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Import) for a in n.names}
    mods |= {n.module for n in ast.walk(ast.parse(src)) if isinstance(n, ast.ImportFrom)}
    assert mods == {"numpy", "dataclasses", "__future__"} and "open(" not in src
