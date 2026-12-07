"""Tests for the D26 handoff pilot code (experiments/D26_handoff_pilot; UNSCORED; P-168). Fast: no simulation.

- signals.evaluate on synthetic robot-signal logs: no rule fires on a clean log under "dev1"; each rule fires on its
  own fault pattern (A2 band, I1 witness, A3 end, A5 rate, A7, A7e one-sided); the window and close/dwell settings
  that separate "hd" from "dev1" behave as documented; the 0.1 N F/T noise alone stays far below A5's limit on the
  dev1 window.
- the aperture <-> driver-angle calibration round-trips; export / samples_from_export round-trips.
- controller blindness (static): the controller code paths (every phase function, the A2 retry path, arm A's moves
  and IK, the releases, the fault set-up, and the monitor's online checks and sampling) never name a cube-state
  source (core, cubies, the oracle readout, the audit's contact forces or core-relative poses).
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
D26 = REPO / "experiments" / "D26_handoff_pilot"
sys.path.insert(0, str(D26))
import signals as SG  # noqa: E402

CAL = {"calib_width_m": 0.057, "theta_at_calib_width_rad": 0.3383, "d_opening_d_theta_m_per_rad": -0.10285}
TARE = np.array([0.0, 0.0, 7.37])


def _phase(t0, n, f=(0.0, 0.0, 7.37), apA=55.6, apB=60.0, track=0.5, tau_z=0.0, rng=None):
    out = []
    for i in range(n):
        ff = np.array(f, float) + (rng.normal(0, SG.FT_NOISE_N, 3) if rng is not None else 0.0)
        out.append({"t": t0 + i / SG.FT_RATE, "f": ff, "tau": np.array([0.0, 0.0, tau_z]),
                    "apA": apA if np.isscalar(apA) else apA[i], "apB": apB if np.isscalar(apB) else apB[i],
                    "track_mm": track if np.isscalar(track) else track[i]})
    return out


def clean_log(rng=None):
    """A clean A->B handoff in the shape of the dev trials (values from dev runs 29878-29882)."""
    S = {}
    S["H1"] = _phase(7.4, 400, track=np.r_[np.linspace(0, 7.4, 200), np.linspace(2.2, 1.0, 200)], rng=rng)
    S["H2"] = (_phase(9.4, 300, rng=rng)
               + _phase(10.9, 82, f=(-2.5, 1.2, 9.1), apB=55.18, rng=rng))
    S["H3"] = _phase(11.31, 100, f=(-0.9, 1.4, 9.1), apB=55.18, rng=rng)
    ap = np.r_[np.full(300, 55.7), np.linspace(55.7, 58.0, 200), np.full(286, 62.0)]
    fz = 7.37 + np.r_[np.linspace(0.3, 0.88, 300), np.full(486, 0.88)]
    S["H4"] = [dict(s, f=np.array([0.0, 0.0, z])) for s, z in zip(_phase(11.81, 786, apA=ap, apB=55.2), fz)]
    if rng is not None:
        for s in S["H4"]:
            s["f"] = s["f"] + rng.normal(0, SG.FT_NOISE_N, 3)
    S["H5"] = _phase(15.74, 260, f=(0.0, 0.0, 8.25), apA=62.0, apB=55.2, rng=rng)
    return S


def rules(ev):
    return sorted({f["rule"] for f in ev["fires"]})


def test_clean_log_fires_nothing_under_dev1_and_dev2():
    for name in ("dev1", "dev2"):
        ev = SG.evaluate(clean_log(np.random.default_rng(1)), TARE, SG.THRESHOLDS[name])
        assert rules(ev) == [], (name, ev["fires"])


def test_hd_thresholds_fire_on_the_clean_patterns():
    # the false alarms found in slice 2: aperture band at the unloaded 57 mm and tracking during the approach
    ev = SG.evaluate(clean_log(), TARE, SG.THRESHOLDS["hd"])
    assert {"A2", "I1", "A1-track"} <= set(rules(ev))


def test_a2_and_i1_fire_on_a_receiver_miss():
    S = clean_log()
    for s in S["H2"]:
        s["apB"] = 70.0
    assert {"A2", "I1"} <= set(rules(SG.evaluate(S, TARE, SG.THRESHOLDS["dev1"])))


def test_i1_needs_the_contact_witness():
    S = clean_log()
    for s in S["H2"]:
        s["f"] = np.array([0.0, 0.0, 7.37])
    assert "I1" in rules(SG.evaluate(S, TARE, SG.THRESHOLDS["dev1"]))


def test_a3_peak_close_transient_judged_only_under_hd():
    S = clean_log()
    S["H2"][-50]["f"] = np.array([-8.5, 1.0, 9.0])          # closing transient
    assert "A3-peak" not in rules(SG.evaluate(S, TARE, SG.THRESHOLDS["dev1"]))
    assert "A3-peak" in rules(SG.evaluate(S, TARE, SG.THRESHOLDS["hd"]))


def test_a3_end_fires_on_residual_internal_force():
    S = clean_log()
    for s in S["H3"]:
        s["f"] = np.array([-3.5, 1.4, 9.1])
    assert "A3-end" in rules(SG.evaluate(S, TARE, SG.THRESHOLDS["dev1"]))


def test_a5_noise_alone_far_below_limit_on_dev1_window():
    S = clean_log(np.random.default_rng(7))
    st = SG.evaluate(S, TARE, SG.THRESHOLDS["dev1"])["stats"]["A5"]
    assert st["window_samples"] == 20 and st["max_dFdt_Nps"] < 5.0


def test_a5_fires_on_a_force_step():
    S = clean_log()
    for s in S["H4"][400:]:
        s["f"] = s["f"] + np.array([0.0, 4.0, 0.0])
    assert "A5-rate" in rules(SG.evaluate(S, TARE, SG.THRESHOLDS["dev1"]))


def test_a5_tau_judged_on_samples_under_dev1_and_on_0p1s_means_under_dev2():
    # P-171: a single 5 ms spike over the limit fires under dev1 only; a sustained 0.1 s excess fires under both
    S = clean_log()
    S["H4"][401]["tau"] = np.array([0.0, 0.0, 0.15])
    assert "A5-tau" in rules(SG.evaluate(S, TARE, SG.THRESHOLDS["dev1"]))
    ev = SG.evaluate(S, TARE, SG.THRESHOLDS["dev2"])
    assert "A5-tau" not in rules(ev)
    assert ev["stats"]["A5"]["tau_window_samples"] == 20
    assert ev["stats"]["A5"]["max_tau_z_raw_Nm"] == pytest.approx(0.15)
    for s in S["H4"][400:420]:
        s["tau"] = np.array([0.0, 0.0, -0.12])
    assert "A5-tau" in rules(SG.evaluate(S, TARE, SG.THRESHOLDS["dev2"]))
    assert "A5-tau" in rules(SG.evaluate(S, TARE, SG.THRESHOLDS["dev3"]))   # dev3 keeps dev2's A5-tau rule
    assert SG.ACTIVE == "dev3"                                              # P-176/P-177: dev3 from D26 step 3


def test_a7e_fires_on_missing_load_and_not_on_extra_load():
    S = clean_log()
    for s in S["H4"]:
        s["f"] = np.array([0.0, 0.0, 7.37])                  # B never takes the weight (F5)
    ev = SG.evaluate(S, TARE, SG.THRESHOLDS["dev1"])
    assert "A7e" in rules(ev)
    t_fire = [f["t"] for f in ev["fires"] if f["rule"] == "A7e"][0]
    assert t_fire == pytest.approx(ev["stats"]["A7e"]["t_sep"])
    S = clean_log()
    for s in S["H4"]:
        s["f"] = s["f"] + np.array([0.0, 0.0, 1.0])          # internal force adds load: not a drop
    assert "A7e" not in rules(SG.evaluate(S, TARE, SG.THRESHOLDS["dev1"]))


def test_a7_load_step():
    S = clean_log()
    for s in S["H5"]:
        s["f"] = np.array([0.0, 0.0, 7.37])
    assert "A7" in rules(SG.evaluate(S, TARE, SG.THRESHOLDS["dev1"]))


def test_aperture_angle_round_trip():
    mon = SG.Monitor.__new__(SG.Monitor)
    mon.cal = CAL
    mon.d = SimpleNamespace(qpos=np.zeros(1))
    for w in (0.050, 0.057, 0.070):
        mon.d.qpos[0] = mon.angle_for_aperture(w)
        assert mon.aperture_mm(0) == pytest.approx(w * 1e3)
    assert mon.angle_for_aperture(0.057) == pytest.approx(0.3383)


def test_export_round_trip(tmp_path):
    mon = SG.Monitor.__new__(SG.Monitor)
    mon.samples, mon.tare = clean_log(np.random.default_rng(3)), TARE
    np.savez(tmp_path / "s.npz", **mon.export())
    S, tare = SG.samples_from_export(np.load(tmp_path / "s.npz"))
    assert np.allclose(tare, TARE)
    a = SG.evaluate(mon.samples, TARE, SG.THRESHOLDS["dev1"])
    b = SG.evaluate(S, tare, SG.THRESHOLDS["dev1"])
    assert a["fires"] == b["fires"] and a["stats"]["A5"] == b["stats"]["A5"]


# ---- controller blindness (static) ---------------------------------------------------------------------------------
FORBIDDEN = {"core", "cubie", "cub", "ro", "observe", "poses", "tip_forces", "rel", "lattice_residual_deg", "dpose",
             "mark", "magnet_stats"}


def _names(node) -> set[str]:
    out = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name):
            out.add(n.id)
        elif isinstance(n, ast.Attribute):
            out.add(n.attr)
    return out


def _funcs(tree) -> dict[str, ast.AST]:
    return {n.name: n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}


def test_controller_paths_never_name_cube_state():
    tree = ast.parse((D26 / "handoff.py").read_text(encoding="utf-8"))
    F = _funcs(tree)
    ctrl = ["h0", "h1", "h2", "h3", "h4", "h5", "h6", "hold", "r1", "r2", "r3", "r4", "r5", "r6", "back",
            "roll_layer", "tau_now", "null_tau", "install_whole_cube_rotation", "extended_draw",
            "t1", "next_target", "a_ik_world", "r1_next", "hold2", "a_fk", "load_plan",
            "move_A", "release", "release_A", "a_ik_local", "a_retreat_targets"]
    for name in ctrl:
        assert name in F, name
        bad = _names(F[name]) & FORBIDDEN
        assert not bad, (name, bad)
    # the fault set-up block inside run(): from "finfo = {}" to rec["fault_info"]
    src = (D26 / "handoff.py").read_text(encoding="utf-8")
    block = src[src.index("    finfo = {}"):src.index('    rec["fault_info"] = finfo')]
    bad = _names(ast.parse("if True:\n" + block)) & FORBIDDEN
    assert not bad, bad


def test_monitor_reads_robot_signals_only():
    tree = ast.parse((D26 / "signals.py").read_text(encoding="utf-8"))
    F = _funcs(tree)
    for name in ("sample", "tick", "take_tare", "a2_now", "i1_now", "aperture_mm", "angle_for_aperture"):
        bad = _names(F[name]) & FORBIDDEN
        assert not bad, (name, bad)
    # sample() reads: F/T sensordata, B's F/T site frame, the two gripper driver angles, B's commanded and measured
    # gripper position
    attrs = {n.attr for n in ast.walk(F["sample"]) if isinstance(n, ast.Attribute)}
    assert {"sensordata", "site_xmat", "ft_site", "qgA", "qgB", "p_d", "bodyB"} <= attrs
    assert not attrs & {"xquat", "qvel", "contact", "geom_xpos"}


def test_tour_controller_paths_never_name_cube_state():
    tree = ast.parse((D26 / "tour.py").read_text(encoding="utf-8"))
    F = _funcs(tree)
    for name in ("b_receive", "a_receive", "carry", "cube_from_A", "cube_from_B", "null_tau", "tau_now", "roll_B", "set_B_pads",
                 "nominal_A", "recentre", "fuse", "turn", "turn_y", "b_follow", "b_fk", "b_line"):
        assert name in F, name
        bad = _names(F[name]) & FORBIDDEN
        assert not bad, (name, bad)
