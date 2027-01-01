"""D47 step 23: list, rules and gate of R5. No MuJoCo, no picture; needs no result of R5."""
import json
import shutil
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


def test_the_moved_camera_gets_the_first_poses_only(poses):
    a, m = P.plan("R5"), P.plan("R5M")
    assert P.check({"R5M": m}) == {"R5M": 32} and [{k: v for k, v in x.items() if k not in ("id", "part")} for x in m] == [{k: v for k, v in x.items() if k not in ("id", "part")} for x in a[:8]]
    assert P.MOVED == (3, 1.2)


def arm():
    try:
        return PO.A.Arm()
    except StopIteration:
        pytest.skip("robot model file not present (third_party_cad is not in git)")


def test_a_real_draw_gives_joint_angles_that_reach_it():
    a, qA = arm(), np.array(PO.A.stored()["A"]["q"])
    k, q = next(PO.reached(a, PO.SEEDS[0], qA, [qA, qA + 0.3, qA - 0.3], PO.A.b_away_points(a)))
    assert q.shape == (7,) and json.dumps(np.round(q, 7).tolist())
    (R0, p0), _ = a.fk(qA)
    C0 = p0 + PO.A.HOLD_M * R0[:, 2]
    dc, dR = P.arm_target(PO.SEEDS[0], "R5", k, 0)
    (R, p), _ = a.fk(q)
    assert np.linalg.norm(p + PO.A.HOLD_M * R[:, 2] - (C0 + dc)) < 2e-5 and np.abs(R - dR @ R0).max() < 1e-4


def test_trial_with_other_pictures_takes_the_second_rule_to_its_end(tmp_path, monkeypatch):
    arm()
    import step20_rehearsal as RH
    home = tmp_path / "x"
    out = RH.render_trial(home, False, monkeypatch.setitem, monkeypatch.setattr)
    for f in [*out.glob("step18_T_p0_*"), home / "step18_T_p0_manifest.json"]:                           # the same files as those of run T5
        g = f.with_name(f.name.replace("_T_", "_T5_"))
        if f.suffix == ".json":
            g.write_text(json.dumps({**json.loads(f.read_text()), "run": "T5"}))
        else:
            shutil.copy(f, g)
    assert T.trial(home)["by"].startswith("bit for bit")
    m = home / "step18_T_p0_manifest.json"
    m.write_text(json.dumps({**json.loads(m.read_text()), "images_sha256": "other"}))
    r = T.trial(home)
    assert r["ok"] is True and r["same_pictures"] is False and r["second_rule"]["rule"] == 2 and json.dumps(r, allow_nan=False)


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
    V.note(tmp_path, run="R5", start=True)
    V.allowed(tmp_path)                                                   # a stopped start is no verdict
    with pytest.raises(SystemExit, match="after the verdict"):
        V.allowed(tmp_path, "R5M")
    V.note(tmp_path, run="R5", verdict="NOT_CALIBRATED")
    with pytest.raises(SystemExit):
        V.allowed(tmp_path)
    (tmp_path / V.NAMES["R5"]).write_text("{}")
    V.allowed(tmp_path, "R5M")                                            # the second verdict is its own


@pytest.mark.parametrize("status, before, after, want", [
    ("NOT_CALIBRATED", 0.3, 1.1, "NOTICED"), ("NOT_CALIBRATED", 0.3, 99.0, "NOTICED"), ("CALIBRATED", 0.3, 0.5, "NOT NOTICED, SERIOUS"), ("NOT_CALIBRATED", 0.3, 0.5, "NOT NOTICED, SERIOUS"),
    ("NOT_CALIBRATED", 0.6, 1.1, "NO READING"), ("NOT_CALIBRATED", None, 1.1, "NO READING")])
def test_noticed_or_not(status, before, after, want):
    assert S.noticed(status, [9.0, 9.0, 9.0, before], [9.0, 9.0, 9.0, after], 0.55)[0] == want
    assert S.noticed(status, None, [0, 0, 0, after], 0.55)[0] == "NO READING"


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


@pytest.mark.parametrize("step", G.STEPS)
def test_every_step_needs_the_readers_word(step, monkeypatch):
    monkeypatch.setattr(G, "order", lambda s: [])
    code, why = G.gate(step, ["P-250"], log=ROW)
    assert code == 4 and any("second reader" in w for w in why)
    assert any("one camera moved on purpose" in w for w in why) is (step in G.MOVED)


def test_the_readers_word_opens_the_gate_only_for_this_protocol_and_unchanged_code(monkeypatch):
    real, name = G.CS._git, G.CS.blob((G.HERE / G.PROTOCOL).read_bytes())[:12]
    said, changed = {}, {"x": ""}

    def git(*a):
        return said["x"] if a[0] == "show" else changed["x"] if a[0] == "diff" else real(*a)
    monkeypatch.setattr(G.CS, "_git", git)
    said["x"] = f"# Review\n- agree: protocol {name}, code abcdef12\n"
    assert G.reader_agrees("1234567") == ""
    changed["x"] = "experiments/D47_g5_perception/out/step23_run_log.txt\nexperiments/D47_g5_perception/results_step23_r5_score.json\n"
    assert G.reader_agrees("1234567") == ""                               # results of the run itself
    for x in ("experiments/D47_g5_perception/step23_score.py", "experiments/D47_g5_perception/run_r5.sh", "src/rubiknetic/perception/edge_pose.py", "experiments/D47_g5_perception/results_step23_poses.json"):
        changed["x"] = x + "\n"
        assert x in G.reader_agrees("1234567")
    changed["x"] = ""
    for bad in (f"I do not agree: protocol {name}, code abcdef12", "agree: protocol 000000000000, code abcdef12", f"agree: protocol {name}", ""):
        said["x"] = bad
        assert "second reader" in G.reader_agrees("1234567")
    assert "second reader" in G.reader_agrees("")


def test_the_checker_is_the_counted_one():
    assert G.d5_changed() == []


def test_estimation_side_names_no_scoring():
    text = (HERE / "step23_verdict.py").read_text(encoding="utf-8")
    assert not any(w in text for w in ("step20_score", "step23_score", "_labels.json", "step18_render_plan")) and "install_guard()" in text
