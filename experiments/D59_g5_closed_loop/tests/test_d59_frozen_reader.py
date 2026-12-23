"""Revision 3: the real reader on SAVED step-2 images of D47 as stand-ins (no render, no MuJoCo). Set D59_STAND_IN_IMAGES to the folder with
images.npz (git-ignored); without it these tests are skipped. They show that reading again gives the same result, not that the reader is good."""
from __future__ import annotations

import json
import os
import re
from dataclasses import fields
from pathlib import Path

import pytest

import frozen_reader as FR
import loop_rescore as RS
import reading_log as RL
import reread as RD
from frame_store import CAMERAS, FrameStore, deliver, image_sha256
from rubiknetic.perception.estimator import EstimatorConfig
from rubiknetic.perception.hypothesis import predict_after

HERE = Path(FR.__file__).resolve().parent
D47 = HERE.parent / "D47_g5_perception"
needs_images = pytest.mark.skipif("D59_STAND_IN_IMAGES" not in os.environ, reason="saved step-2 images not given")


def test_settings_are_those_of_the_plan():
    text = (D47 / "PHASE_5_G5_PREREGISTRATION_DRAFT_v2_1.md").read_text(encoding="utf-8")
    sec = text.split("\n## 8. Settings", 1)[1].split("\n## 9.", 1)[0]
    table = {k: json.loads(v) for k, v in re.findall(r"^\| (\w+) \| (.+?) \|$", sec, flags=re.M) if k != "Field"}
    s = json.loads(FR.SETTINGS.read_text())
    assert s["CFG15B"] == table and len(table) == 60
    assert s["CFG14"] == {k: v for k, v in table.items() if not k.startswith("align_floor_")}
    assert set(table) <= {f.name for f in fields(EstimatorConfig)} and CAMERAS == RL.CAMERAS


@pytest.fixture(scope="module")
def scene():
    import measure_reread as MR
    return MR.stand_ins([0])[0], MR


@pytest.fixture(scope="module")
def reader():
    return FR.FrozenReader(D47 / "calibration.json")


@pytest.fixture(scope="module")
def tour(scene, reader, tmp_path_factory):
    """One check point: frames saved by the simulation side, then read by the runtime side."""
    s, MR = scene
    p = tmp_path_factory.mktemp("real") / "x.frames"
    store = FrameStore(p)
    store.new_check(1.0, s["scene"])
    pics = {}
    for n, (c, im) in enumerate(s["images"].items()):
        seen, sha = store.frame(1, c, "exposed", 1.0, im, pixel_format="BayerRG8", sensor=MR.noise(0, n))
        pics[c] = FR.Picture(seen, sha, 1.0, "BayerRG8")
    info = store.close()
    read = reader.read(pics, s["scene"])
    point = {"k": 0, "kind": "start", "step": None, "expected": None, "evidence": "ABSTAIN", "slip": None, "slip_mm": None, "slip_deg": None,
             "decision": "SAFE_STOP", "state": "UNKNOWN", "named": None}
    rec = {"runtime": {"readings": [RL.make("r0", read.view)], "points": [point], "plan": None, "commanded": []}, "frames": info, "audit": {}}
    return rec, p, read


@needs_images
def test_both_scorers_make_the_same_reading_again(tour, reader):
    rec, p, read = tour
    assert sum(c != "?" for c in read.view["confident"]) >= 30 and len(RL.live(read.view)) == 4                 # it is a real reading
    assert RD.reread(rec, p, reader)["problems"] == []
    assert RS.frames_agree(rec, p, reader)[0] is True


@needs_images
def test_one_changed_letter_or_count_is_found_by_both(tour, reader):
    rec, p, read = tour
    v = read.view
    i = next(k for k, c in enumerate(v["confident"]) if c != "?")
    letters = v["confident"][:i] + ("U" if v["confident"][i] != "U" else "R") + v["confident"][i + 1:]
    for bad in ({"confident": letters}, {"reason": "ambiguous" if v["reason"] != "ambiguous" else "too_many_unknown"}):
        r = json.loads(json.dumps(rec))
        r["runtime"]["readings"][0]["view1"].update(bad)
        assert RD.reread(r, p, reader)["problems"] == ["point 0: view1 is not what the frames give"]
        assert RS.frames_agree(r, p, reader)[0] is False


def clean_read(MR, reader, i):
    s = MR.stand_ins([i])[0]
    return reader.read({c: FR.Picture(im, image_sha256(im)) for c, im in s["images"].items()}, s["scene"])


def truth(i):
    return json.loads((D47 / "out/labels.json").read_text())["states"][i]["truth_facelets"]


@needs_images
def test_real_known_readings_pass_the_evidence_rules(scene, reader):
    """Four saved scenes without noise are KNOWN and right, and the rules of the log accept them. Scene 1 has 10 facelets without a letter: the
    earlier limit of 8 gaps was too strict, because the plan gives saturated orange / yellow facelets a cap of their own."""
    for i in range(4):
        d = RL.make("r1", clean_read(scene[1], reader, i).view)
        assert d["view1"]["label"] == "KNOWN" and RL.choose(d).state == truth(i), (i, RL.choose(d).reason)


@needs_images
def test_evidence_from_real_pictures(tour, scene, reader):
    """Evidence from D54's ``assess`` on a saved scene without noise. The truth is the test label. With noise and without the robot mask (which
    needs MuJoCo) this scene has one wrong confident letter: the class is SUSPECT, never CONFIRM or ABSTAIN."""
    read, t = clean_read(scene[1], reader, 0), truth(0)
    assert reader.evidence("unchanged", t, None, None, read, None) == "CONFIRM"
    assert reader.evidence("unchanged", predict_after(t, "R"), None, None, read, None) == "CONTRADICT"
    before = predict_after(t, "U'")
    assert reader.evidence("post_turn", t, before, "U", read, None) in ("CONFIRM", "ABSTAIN")               # ABSTAIN: turned layer not measurable
    assert reader.evidence("unchanged", t, None, None, tour[2], None) == "SUSPECT"


def test_letters_against_the_belief_are_never_logged_as_abstain():
    assert FR.with_letters("ABSTAIN", "U?R", "URR") == "ABSTAIN" and FR.with_letters("ABSTAIN", "U?D", "URR") == "SUSPECT"
    assert FR.with_letters("CONTRADICT", "D??", "URR") == "CONTRADICT" and FR.with_letters("ABSTAIN", "D??", None) == "ABSTAIN"


@needs_images
def test_slip_between_two_noise_draws_of_one_scene_is_small(tour, scene, reader):
    """The true change is zero. The pose reader is not frozen; this shows only that the path works."""
    s, MR = scene
    ims = {c: deliver(im, MR.noise(0, n, draw=1)) for n, (c, im) in enumerate(s["images"].items())}
    again = FR.Read({}, None, {c: FR.Picture(im, image_sha256(im), 1.0, "BayerRG8") for c, im in ims.items()}, s["scene"])
    mm, deg = reader.slip(tour[2], again)
    assert mm < 1.0 and deg < 2.0
