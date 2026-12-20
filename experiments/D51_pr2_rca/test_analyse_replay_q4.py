"""Tests of the Q4 checks in analyse_replay.py (s28157 t8, pad-normal axis) and of the Q4 preset in replay_pr2.py,
without MuJoCo or any replay: synthetic audit folders in tmp_path (the D41 audit format: summary.json columns and
phase names, audit.npz rows). Nothing is simulated and no record is read. Run (WSL):

  python -B -m pytest -p no:cacheprovider -o addopts="" -q experiments/D51_pr2_rca/test_analyse_replay_q4.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analyse_replay as AR  # noqa: E402
import replay_pr2 as RP  # noqa: E402


def expm(w_deg):
    w = np.radians(np.asarray(w_deg, float))
    th = np.linalg.norm(w)
    if th < 1e-15:
        return np.eye(3)
    k = w / th
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K


def write_audit(folder: Path, y_path, j7_moving, phases=("TA_t8", "TURN_t8"), dz_total=-0.19, layer_dyaw=-0.05):
    """Rows over TA_t8 (1 row) and TURN_t8: the core's residual in A's frame follows y_path (deg) about A's y; B's J7
    command changes on the rows flagged in j7_moving (a roll ramp)."""
    n = len(y_path)
    cols, width = {}, 0
    for name, w in (("t", 1), ("phase", 1), ("baseA_R", 9), ("core_R", 9), ("layer_yawA_deg", 3), ("ctrlB", 7)):
        cols[name] = [width, width + w]
        width += w
    rows = np.zeros((n, width))
    RA = expm([10.0, -20.0, 30.0])                          # A's gripper base, arbitrary
    q7 = 0.0
    for i, y in enumerate(y_path):
        rows[i, 0] = 250.0 + i * 0.0005
        rows[i, 1] = 0 if i == 0 else 1
        z = -0.015 + dz_total * i / max(n - 1, 1)
        Rc = RA @ expm([0.3, y, z])                          # core residual in A's axes (small, about A's y mostly)
        rows[i, cols["baseA_R"][0]:cols["baseA_R"][1]] = RA.ravel()
        rows[i, cols["core_R"][0]:cols["core_R"][1]] = Rc.ravel()
        rows[i, cols["layer_yawA_deg"][0]:cols["layer_yawA_deg"][1]] = [layer_dyaw * i / max(n - 1, 1), 0.0, 0.0]
        if j7_moving[i]:
            q7 += 1e-3
        rows[i, cols["ctrlB"][0] + 6] = q7
    folder.mkdir(parents=True)
    (folder / "summary.json").write_text(json.dumps({"columns": cols, "phase_names": list(phases),
                                                     "trial": {"tid": "s28157"}}))
    np.savez_compressed(folder / "audit.npz", rows=rows, contacts=np.zeros((0, 13)))
    return folder


def run_q4(folder):
    S, Z, rows, c = AR.load(folder)
    return AR.turn_checks_padnormal("Q4", S, Z, c, AR.EXPECT["Q4"])


def test_q4_preset_and_expectation():
    assert RP.PRESETS["Q4"] == {"tid": "s28157", "window_phase": "TA_t8", "stop_phase_end": "TURN_t8"}
    assert {k: RP.PRESETS[k] for k in ("Q1", "Q1c", "Q2", "Q2c")} == {
        "Q2": {"tid": "s28153", "window_phase": "H1_7", "stop_phase_end": "H2_7#2"},
        "Q2c": {"tid": "s28155", "window_phase": "H1_7", "stop_phase_end": "H2_7"},
        "Q1": {"tid": "s28151", "window_phase": "TA_t18", "stop_phase_end": "TURN_t18"},
        "Q1c": {"tid": "s28156", "window_phase": "TA_t14", "stop_phase_end": "TURN_t14"}}   # unchanged
    assert "Q3" not in RP.PRESETS                          # Q3 is replay_pr2_t2.py's (s28153 t2)
    assert AR.EXPECT["Q4"] == {"tid": "s28157", "turn": "t8", "axis": "y"}
    assert "axis" not in AR.EXPECT["Q1"]                    # Q1 keeps the face-axis checks


@pytest.mark.parametrize("frac,verdict", [(0.5, "drag (>= 50 % in roll)"), (0.49, "grasp/release induced"),
                                          (1.0, "drag (>= 50 % in roll)"), (0.0, "grasp/release induced")])
def test_p4a_verdict_prestated(frac, verdict):
    assert AR.p4a_verdict(frac) == verdict


def test_q4_drag_when_rotation_happens_in_the_roll(tmp_path):
    # 200 rows: pre-roll 0-49 (y constant), roll 50-149 (y from +1.014 to -1.231), post 150-199 (constant)
    y = np.concatenate([np.full(50, 1.014), np.linspace(1.014, -1.231, 100), np.full(50, -1.231)])
    mv = np.zeros(200, bool)
    mv[50:150] = True
    out = run_q4(write_audit(tmp_path / "Q4", y, mv))
    assert out["P4a"] == "drag (>= 50 % in roll)"
    assert out["P4a_roll_fraction"] > 0.95
    assert np.isclose(out["d_xyz_deg"][1], -2.245, atol=0.02)
    assert np.isclose(out["core_resA_start_deg"][1], 1.014, atol=0.01)
    assert out["P4b"].startswith("reported only")
    assert np.isclose(out["P4b_reported_core_dz"], -0.19, atol=0.01)
    assert np.isclose(out["P4b_reported_layer_minus1_dyaw_z"], -0.05, atol=1e-9)


def test_q4_grasp_induced_when_rotation_happens_before_the_roll(tmp_path):
    y = np.concatenate([np.linspace(1.014, -1.0, 50), np.linspace(-1.0, -1.231, 100), np.full(50, -1.231)])
    mv = np.zeros(200, bool)
    mv[50:150] = True
    out = run_q4(write_audit(tmp_path / "Q4", y, mv))
    assert out["P4a"] == "grasp/release induced"
    assert out["dy_pre_roll"] < -1.9 and abs(out["dy_roll"]) < 0.3


def test_q4_no_roll_ramp_is_undecidable(tmp_path):
    y = np.linspace(1.014, -1.231, 100)
    out = run_q4(write_audit(tmp_path / "Q4", y, np.zeros(100, bool)))
    assert out["P4a"].startswith("UNDECIDABLE")


def test_q4_missing_phase_reported(tmp_path):
    y = np.linspace(1.014, -1.231, 20)
    out = run_q4(write_audit(tmp_path / "Q4", y, np.zeros(20, bool), phases=("TP_t8", "TA_t8")))
    assert out == {"error": "phases not in window"}
