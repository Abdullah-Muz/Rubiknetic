"""D47 step 20 (DEVELOPMENT, UNSCORED): the second rule of the trial check against spoiled copies of the four trial pictures (P-235; list of the second reader). Copies
are spoiled BEFORE the sensor noise. Needs the stored trial (out/, two files not in git); skipped elsewhere. No MuJoCo, no render."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.ndimage import gaussian_filter, shift

D47 = Path(__file__).resolve().parents[1] / "experiments" / "D47_g5_perception"
sys.path.insert(0, str(D47))
import step20_score_r1 as SC  # noqa: E402
import step20_trial_check as TC  # noqa: E402

from rubiknetic.perception import edge_pose as EP  # noqa: E402
from rubiknetic.perception.camera import Camera  # noqa: E402
from rubiknetic.perception.facelets import SLOTS  # noqa: E402

FILES = ("images.npz", "inputs.json", "labels.json", "robot_labels.npz")
STORED = [D47 / "out" / f"step18_T_p0_{x}" for x in FILES]
trial = pytest.mark.skipif(not all(p.exists() for p in STORED), reason="the stored trial pictures and robot shapes are not in git")


class Trial:
    """The four pictures (float), the labels and the robot shapes, to be spoiled and written as a new trial."""

    def __init__(self):
        self.im = np.load(STORED[0])["rgb"].astype(float)
        self.lab = json.loads(STORED[2].read_text())
        self.shapes = {k: v for k, v in np.load(STORED[3]).items()}
        self.state = self.lab["states"][0]

    def write(self, out: Path) -> Path:
        shutil.copy(STORED[1], out)
        np.savez_compressed(out / "step18_T_p0_images.npz", rgb=np.rint(np.clip(self.im, 0, 255)).astype(np.uint8))
        (out / "step18_T_p0_labels.json").write_text(json.dumps(self.lab))
        np.savez_compressed(out / "step18_T_p0_robot_labels.npz", **self.shapes)
        return out

    def pictures(self, f):
        self.im = np.stack([f(x) for x in self.im])

    def cameras(self, f, only=None):
        for i, c in enumerate(self.lab["cameras"]):
            if only is None or i in only:
                self.lab["cameras"][i] = f(Camera.from_dict(c)).to_dict()

    def stickers(self, letters: str, value: float = 5.0):
        """Paints the stickers of these colours black, where the picture shows them (saturated pixels inside the sticker)."""
        Rc, tc = (np.array(self.state["cube_pose"][k]) for k in ("R", "t"))
        cen, nor, a1, a2 = EP.place(SC.DESIGN, Rc, tc)
        for im, cd in zip(self.im, self.lab["cameras"]):
            c = Camera.from_dict(cd)
            y, x = np.mgrid[0:c.height, 0:c.width]
            ray = c.forward + ((x + 0.5 - c.cx) / c.f)[..., None] * c.right - ((y + 0.5 - c.cy) / c.f)[..., None] * c.up
            colourful = im.max(2) - im.min(2) > 0.3 * im.max(2)
            for i, letter in enumerate(self.state["truth_facelets"]):
                if letter in letters and nor[i] @ (c.pos - cen[i]) > 0:
                    s = nor[i] @ (cen[i] - c.pos) / (ray @ nor[i])
                    q = c.pos + s[..., None] * ray - cen[i]
                    im[(np.abs(q @ a1[i]) < 0.0072) & (np.abs(q @ a2[i]) < 0.0072) & (s > 0) & colourful] = value


def moved(**kw):
    """Camera changed by x (mm to its right), roll (deg), or focal length (factor)."""
    def f(c):
        c = EP.move_camera(c, np.r_[0, 0, np.radians(kw.get("roll", 0.0)), 1e-3 * kw.get("x", 0.0), 0, 0, np.log(kw.get("f", 1.0))])
        return c
    return f


def quarter_turn(t):
    R = np.array(t.state["cube_pose"]["R"]) @ np.array([[0.0, -1, 0], [1, 0, 0], [0, 0, 1]])
    t.state["cube_pose"]["R"] = R.tolist()


def ignore_grip_offset(t):
    n = json.loads(STORED[1].read_text())["states"][0]["commanded_cube_pose"]
    t.state["cube_pose"] = {"R": n["R"], "t": n["t"]}


def swap_letters(t, a, b):
    t.state["truth_facelets"] = t.state["truth_facelets"].translate(str.maketrans(a + b, b + a))


def noise_only(t, i=1):
    t.im[i] = np.random.default_rng(7).uniform(0, 255, t.im[i].shape)


def shapes_move(t, d):
    t.shapes["pos"] = t.shapes["pos"] + d


def shapes_none(t):
    t.shapes.update(pos=t.shapes["pos"][:, :0], mat=t.shapes["mat"][:, :0], vert_start=np.zeros(1, int), face_start=np.zeros(1, int))


def change(**kw):
    return lambda t: t.pictures(kw["f"])


STOP = {
    "black": change(f=lambda x: 0 * x), "stickers missing": lambda t: t.stickers("URFDLB"), "all grey": change(f=lambda x: np.repeat(x.mean(2, keepdims=True), 3, 2)),
    "red and orange missing": lambda t: t.stickers("RL"), "mirrored": change(f=lambda x: x[:, ::-1]), "upside down": change(f=lambda x: x[::-1]),
    "cameras 0 and 2 exchanged": lambda t: setattr(t, "im", t.im[[2, 1, 0, 3]]),
    "robot shapes missing": shapes_none, "robot shapes far away": lambda t: shapes_move(t, [0, 0, 10.0]), "robot shapes 10 mm off": lambda t: shapes_move(t, [0, 0, 0.01]),
    "grip offset ignored": ignore_grip_offset, "focal length +1 %": lambda t: t.cameras(moved(f=1.01)), "focal length +3 %": lambda t: t.cameras(moved(f=1.03)),
    "blur 1 px": change(f=lambda x: gaussian_filter(x, (1, 1, 0))), "blur 2 px": change(f=lambda x: gaussian_filter(x, (2, 2, 0))),
    "picture shifted 0.3 px": change(f=lambda x: shift(x, (0, 0.3, 0), mode="nearest")), "picture shifted 0.5 px": change(f=lambda x: shift(x, (0, 0.5, 0), mode="nearest")), "picture shifted 1 px": change(f=lambda x: shift(x, (1.0, 0, 0), mode="nearest")),
    "camera 1 mm off": lambda t: t.cameras(moved(x=1.0)), "camera 3 mm off": lambda t: t.cameras(moved(x=3.0)),
    "camera 0.5 mm off": lambda t: t.cameras(moved(x=0.5)), "camera rolled 1 degree": lambda t: t.cameras(moved(roll=1.0)),
    "label cube turned by 90 degrees": quarter_turn, "left and right colours of the labels exchanged": lambda t: swap_letters(t, "L", "R"),
    "red and blue exchanged in the picture": change(f=lambda x: x[..., ::-1]), "one camera shows only noise": noise_only,
}
# These pass BY DESIGN. Within the limits: a shift of 0.2 px (the second reader's own version let 0.3 px pass; here 0.3 px is above the limit of 0.25 and stops), a
# blur of 0.5 px, other light. **A real gap: one camera alone that is 1 mm or 1 degree off,** because three good cameras are enough for the edge tests.
PASS = {
    "one camera alone 1 mm off": lambda t: t.cameras(moved(x=1.0), [0]), "one camera alone rolled 1 degree": lambda t: t.cameras(moved(roll=1.0), [3]),
    "unchanged": lambda t: None, "picture shifted 0.2 px": change(f=lambda x: shift(x, (0, 0.2, 0), mode="nearest")), "blur 0.5 px": change(f=lambda x: gaussian_filter(x, (0.5, 0.5, 0))),
    "light 0.7": change(f=lambda x: 0.7 * x), "light 1.3": change(f=lambda x: 1.3 * x),
}


@trial
@pytest.mark.parametrize("name", [*STOP, *PASS])
def test_spoiled_copies_stop_and_harmless_ones_pass(name, tmp_path):
    t = Trial()
    {**STOP, **PASS}[name](t)
    r = TC.check(t.write(tmp_path))
    assert r["ok"] is (name in PASS), json.dumps(r["tests"]) + json.dumps(r["cameras"])


@trial
def test_the_countable_edges_do_not_depend_on_the_pictures(tmp_path):
    a, b = Trial(), Trial()
    noise_only(b)
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    x, y = (TC.check(t.write(tmp_path / n))["cameras"] for t, n in ((a, "a"), (b, "b")))
    assert [(r["expected"], r["countable"], r["stickers"]) for r in x] == [(r["expected"], r["countable"], r["stickers"]) for r in y]
    assert [r["countable"] for r in x] == [12, 14, 24, 11] and sum(r["stickers"] for r in x) == 38                # the reader's own geometry had 39 free stickers
    assert max(abs(np.max(r["common_px"]) - v) for r, v in zip(x, (0.07, 0.06, 0.03, 0.21))) < 0.02               # the reader's own numbers


def test_common_shift_scale_and_turn_are_told_apart():
    rng = np.random.default_rng(3)
    r = rng.uniform(-40, 40, (60, 2))
    a = rng.uniform(0, 2 * np.pi, 60)
    n = np.c_[np.cos(a), np.sin(a)]
    for move, want in (((0.3, -0.4, 0, 0), (0.5, 0, 0)), ((0, 0, 0.01, 0), (0, 0.4, 0)), ((0, 0, 0, 0.01), (0, 0, 0.4))):
        q = np.array(move[:2]) + move[2] * r + move[3] * np.c_[-r[:, 1], r[:, 0]]
        assert np.allclose(TC.common((q * n).sum(1), n, r), want, atol=1e-9)


def test_colours():
    for k, c in TC.S.COLOURS.items():
        for light in (0.15, 0.4, 0.9):
            assert TC.colour(light * np.array(c)) == k
    assert TC.colour(np.full(3, 0.01)) == "-" and TC.colour(np.array([0.4, 0.4, 0.38])) == "U"
    assert "".join(f for f, _ in SLOTS).count("U") == 9


def test_the_rule_is_applied_once_and_only_to_the_stored_trial(tmp_path, monkeypatch):
    monkeypatch.setattr(TC, "HERE", tmp_path)
    (tmp_path / "out").mkdir()
    with pytest.raises(SystemExit, match="no new trial render"):
        TC.main()
    (tmp_path / "out/step18_T_p0_inputs.json").write_text("{}")
    (tmp_path / "step18_T_p0_manifest.json").write_text(json.dumps({"images_sha256": "a"}))
    monkeypatch.setattr(TC, "check", lambda out: {"ok": False, "pictures_sha256": "b"})
    with pytest.raises(SystemExit, match="not the four pictures"):
        TC.main()
    monkeypatch.setattr(TC, "check", lambda out: {"ok": False, "pictures_sha256": "a"})
    assert TC.main() == 1 and not (tmp_path / "out/step20_trial_ok.json").exists()
    with pytest.raises(SystemExit, match="applied once"):                # a failed second rule is final
        TC.main()
