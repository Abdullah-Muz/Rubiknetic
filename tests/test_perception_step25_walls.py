"""D47 step 25: calculated edges that know the side walls of the stickers, and the ray caster that draws them. Synthetic only; no picture of a test, no MuJoCo."""
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parents[1] / "experiments/D47_g5_perception"
sys.path.insert(0, str(HERE))
import step25_edges as E  # noqa: E402
import step25_repair as R  # noqa: E402
import step25_walls as W  # noqa: E402
from rubiknetic.perception import edge_pose as EP  # noqa: E402
from rubiknetic.perception.camera import free_camera  # noqa: E402

D, T = W.SC.DESIGN, np.array([0.5, 0.0, 0.3])
CFG = W.AC.config("d3").edges
CAM = free_camera("x", T, 0.6, 50.0, -35.0, 640, 480, 45.0)
TURN = EP.exp_so3([0.2, -0.3, 0.4])
TRUTH = "".join(f for f, _ in W.E_SLOTS)


def test_without_walls_nothing_changes():
    a, b = EP.edge_points(CAM, D, TURN, T, CFG), R.edges(CAM, D, TURN, T, CFG, 0.0)
    assert all((a[k] == b[k]).all() for k in a)


def test_only_edges_with_a_wall_in_view_move_and_only_outwards():
    a, b = EP.edge_points(CAM, D, TURN, T, CFG), R.edges(CAM, D, TURN, T, CFG, 1.0)
    out = ((b["uv"] - a["uv"]) * a["n"]).sum(1)
    w = E.geometry(CAM, a, TURN, T)[:, 0]
    assert (out[w < 0] == 0).all() and (w > 0).any() and (w < 0).any()
    assert np.abs(out[w > 0] - w[w > 0]).max() < 1e-3                      # the whole wall: the shift that geometry() names
    assert np.linalg.norm(b["X"] - a["X"], axis=1).max() == pytest.approx(D.sticker_t)


def test_the_exchange_ends_with_its_block_also_after_an_error():
    old = EP.edge_points
    with pytest.raises(ZeroDivisionError), R.walls():
        assert EP.edge_points is not old
        1 / 0
    assert EP.edge_points is old


def test_a_drawn_wall_moves_only_the_edges_on_its_side_and_the_calculated_ones_follow():
    """The same picture drawn twice, flat stickers and stickers with walls, no sensor noise, finder of step 17. Compared edge by edge, so that the finder's own scatter in one picture falls out."""
    e, k = EP.edge_points(CAM, D, TURN, T, CFG), R.edges(CAM, D, TURN, T, CFG)
    w = E.geometry(CAM, e, TURN, T)[:, 0]
    flat, box = (W.cast(CAM, TURN, T, TRUTH, b).astype(np.float32) / 255 for b in (False, True))
    (a, p), (b, q), (c, r) = EP.measure(flat, e, 1.5, CFG), EP.measure(box, e, 1.5, CFG), EP.measure(box, k, 1.5, CFG)
    ok = p & q & r
    seen, hidden = ok & (w > 0.05), ok & (w < -0.05)
    assert seen.sum() > 15 and hidden.sum() > 15
    q3 = (e["X"] - T) @ TURN - D.facelet_frames()[0][e["facelet"]]        # which wall: outward normal from the light of the scene
    j = np.abs(q3).argmax(1)
    wall = np.eye(3)[j] * np.sign(q3[np.arange(len(j)), j])[:, None]
    calculated = w * W.light(wall @ TURN.T, CAM.forward) / W.light(D.facelet_frames()[1][e["facelet"]] @ TURN.T, CAM.forward)
    moved, want = np.median((b - a)[seen]), np.median(calculated[seen])
    assert want > 0.03 and 0.6 * want < moved < 1.4 * want and abs(np.median((b - a)[hidden])) < 0.25 * want
    assert np.corrcoef((b - a)[seen], calculated[seen])[0, 1] > 0.5
    assert np.median((c - b)[seen]) < -0.03                               # against edges that know the wall the measured ones lie less far out


def test_light_of_the_scene():
    f = np.array([0.0, 0.0, -1.0])                                       # looking straight down on an upper face
    up, side = W.light(np.array([0, 0, 1.0]), f), W.light(np.array([1.0, 0, 0]), f)
    assert up == pytest.approx(0.35 + 0.45 + 2 * 0.55 / np.sqrt(1 + 0.45 ** 2)) and side == pytest.approx(0.35)


def test_the_finished_programs_are_untouched():
    import step24_gate as G
    assert G.G23.d5_changed() == [] and G.changed_since(G.R5_COMMIT, G.R5_FILES) == []
