"""Tests for experiments/E9_scored_g4/handoff_pose.py (G4 per-handoff pose change, P-183 D8; offline, no MuJoCo).

Synthetic rigid transforms with known pose change, the inclusive 1.0 mm / 2.0 deg boundary, missing data giving
NOT_CHECKABLE (never PASS), the clean-part rule for fault records, and import independence from the executor (§7.5).
"""
from __future__ import annotations

import ast
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
E9 = REPO / "experiments" / "E9_scored_g4"
MOD_PATH = E9 / "handoff_pose.py"


def _load(name: str, path: Path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


HP = _load("g4_handoff_pose", MOD_PATH)


# ---------------------------------------------------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------------------------------------------------
def rot(axis, deg) -> np.ndarray:
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    t = math.radians(deg)
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K


def in_frame(pg, Rg, pc, Rc):
    """Core pose in a gripper frame from world poses (what the requested record field holds)."""
    return Rg.T @ (pc - pg), Rg.T @ Rc


def make_trace(seq):
    """seq: (phase, n rows, core-in-A mm, core-in-B mm) -> (tr, names), 28 columns, 5 ms rows."""
    names, rows, t = [], [], 0.0
    for ph, n, pA, pB in seq:
        if ph not in names:
            names.append(ph)
        for _ in range(n):
            r = np.zeros(HP.TRACE_NCOLS)
            r[HP.COL_T], r[HP.COL_PHASE] = t, names.index(ph)
            r[7:10], r[10:13] = pA, pB
            rows.append(r)
            t += 0.005
    return np.array(rows), names


Z3 = np.zeros(3)


def ab_ba_trace(dB=(0, 0, 0), dA=(0, 0, 0), retry=False):
    """Handoff 1: A->B (B receives, H phases), handoff 2: B->A (R phases). dB moves the core in B's frame between the
    end of H2_1 and the end of H6_1; dA moves it in A's frame between R2_2 and R6_2."""
    pB0, pA0 = np.array([0.0, 0.0, 226.0]), np.array([0.0, 0.0, 173.0])
    pB1, pA1 = pB0 + np.asarray(dB, float), pA0 + np.asarray(dA, float)
    seq = [("H0", 3, pA0, Z3), ("H1_1", 3, pA0, Z3), ("H2_1", 3, pA0, pB0)]
    if retry:
        seq += [("BACK_1", 2, pA0, Z3), ("H1_1#2", 2, pA0, Z3), ("H2_1#2", 3, pA0, pB0 + 5.0)]   # 5 mm shift on retry
        pB0, pB1 = pB0 + 5.0, pB1 + 5.0
    seq += [("H3_1", 3, pA0, pB0), ("H4_1", 3, pA0, pB0), ("H5_1", 3, Z3, pB0), ("H6_1", 3, Z3, pB1),
            ("T1_2", 3, Z3, pB1), ("R1_2", 3, Z3, pB1), ("R2_2", 3, pA0, pB1), ("R3_2", 3, pA0, pB1),
            ("R4_2", 3, pA0, pB1), ("R5_2", 3, pA0, Z3), ("R6_2", 3, pA1, Z3), ("HOLD_end", 3, pA1, Z3)]
    return make_trace(seq)


def pose_field(entries):
    """entries: phase -> (arm, p_mm, R)."""
    out = {}
    for ph, (arm, p, R) in entries.items():
        out.setdefault(ph, {"t": 0.0})[arm] = {"p_mm": list(map(float, p)), "R": np.asarray(R).tolist()}
    return out


# ---------------------------------------------------------------------------------------------------------------------
# limits (own copies) and definition source
# ---------------------------------------------------------------------------------------------------------------------
def test_limit_copies():
    assert HP.LIMIT_TRANSLATION_MM == 1.0 and HP.LIMIT_ROTATION_DEG == 2.0
    hd = (REPO / "experiments" / "PHASE_4_G4_HANDOFF_DESIGN.md").read_text(encoding="utf-8")
    assert "cube pose change relative to the receiver ≤ 1 mm and ≤ 2° per handoff" in hd
    assert "pose change relative to the receiver from both-closed to the end" in hd
    draft = (REPO / "experiments" / "PHASE_4_G4_PREREGISTRATION_DRAFT.md").read_text(encoding="utf-8")
    assert "cube pose change relative to the receiver <= 1 mm / 2° per handoff" in draft
    # G2 per-move rotation limit in the executor source (parsed, not imported)
    src = (REPO / "experiments" / "D18_two_arm_m7" / "two_arm.py").read_text(encoding="utf-8")
    vals = [ast.literal_eval(n.value) for n in ast.parse(src).body if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == "CORE_ROT_MOVE_DEG" for t in n.targets)]
    assert vals == [HP.LIMIT_ROTATION_DEG]


def test_trace_column_layout_pinned_to_writer_source():
    """The trace columns read here are the ones handoff.py writes (source text, nothing imported)."""
    src = (REPO / "experiments" / "D26_handoff_pilot" / "handoff.py").read_text(encoding="utf-8")
    assert "pA, _ = self.rel(self.arm.baseA)" in src and "pB, _ = self.rel(self.arm.bodyB)" in src
    assert "self.trace.append([float(d.time), PHASES.index(ph), sup, *f, *(pA * 1e3), *(pB * 1e3)," in src
    assert "return R.T @ (d.xpos[self.arm.core] - p), R.T @ d.xmat[self.arm.core].reshape(3, 3)" in src
    assert HP.COLS_CORE_IN == {"A": slice(7, 10), "B": slice(10, 13)} and HP.COL_PHASE == 1 and HP.COL_T == 0


# ---------------------------------------------------------------------------------------------------------------------
# geometry
# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("deg", [0.0, 1e-4, 0.01, 0.5, 1.999, 2.0, 37.0, 90.0, 179.0])
@pytest.mark.parametrize("axis", [(1, 0, 0), (0, 1, 0), (0.3, -0.5, 0.8)])
def test_rotation_angle_known(axis, deg):
    R0 = rot((0.2, 0.9, -0.1), 33.0)
    R1 = rot(axis, deg) @ R0
    assert HP.rotation_angle_deg(R0, R1) == pytest.approx(deg, abs=1e-9)
    assert HP.rotation_angle_deg(R1, R0) == pytest.approx(deg, abs=1e-9)


def test_known_rigid_transform_relative_to_receiver():
    """World poses: the receiver gripper moves (a carry); the core moves with it plus a known slip in its frame."""
    rng = np.random.default_rng(0)
    pg0, Rg0 = np.array([0.7, 0.0, 0.3]) * 1e3, rot((0, 0, 1), 10)
    pc0, Rc0 = pg0 + Rg0 @ np.array([0.0, 0.0, 226.0]), Rg0 @ rot((1, 1, 0), 5)
    # gripper rigid motion (large) applied to both bodies
    M, m = rot((0.4, -0.2, 0.9), 70), np.array([120.0, -40.0, 15.0])
    pg1, Rg1 = M @ pg0 + m, M @ Rg0
    # slip of the core in the gripper frame: known translation and rotation
    slip_t, slip_R = np.array([0.6, -0.8, 0.0]), rot(rng.normal(size=3), 1.5)      # |slip_t| = 1.0 mm
    p_in0, R_in0 = in_frame(pg0, Rg0, pc0, Rc0)
    pc1, Rc1 = pg1 + Rg1 @ (p_in0 + slip_t), Rg1 @ (slip_R @ R_in0)
    p_in1, R_in1 = in_frame(pg1, Rg1, pc1, Rc1)
    pc = HP.pose_change(p_in0, R_in0, p_in1, R_in1)
    assert pc["translation_mm"] == pytest.approx(1.0, abs=1e-9)
    assert pc["rotation_deg"] == pytest.approx(1.5, abs=1e-9)
    # without slip, the large common motion gives zero change
    pcn = HP.pose_change(*in_frame(pg0, Rg0, pc0, Rc0), *in_frame(pg1, Rg1, M @ pc0 + m, M @ Rc0))
    assert pcn["translation_mm"] == pytest.approx(0.0, abs=1e-9) and pcn["rotation_deg"] == pytest.approx(0, abs=1e-7)


def test_bad_rotation_rejected():
    with pytest.raises(ValueError):
        HP.rotation_angle_deg(np.eye(3), np.eye(3) * 1.01)
    with pytest.raises(ValueError):
        HP.rotation_angle_deg(np.eye(3), np.diag([1.0, 1.0, -1.0]))
    with pytest.raises(ValueError):
        HP.rotation_angle_deg(np.eye(3), np.full((3, 3), np.nan))


# ---------------------------------------------------------------------------------------------------------------------
# judgement: inclusive boundary, missing data never passes
# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("t,r,status", [
    (1.0, 2.0, "PASS"), (0.0, 0.0, "PASS"), (0.999, 1.999, "PASS"),
    (1.0 + 1e-9, 0.0, "FAIL"), (0.0, 2.0 + 1e-9, "FAIL"), (math.nextafter(1.0, 2.0), 2.0, "FAIL"),
    (1.0, math.nextafter(2.0, 3.0), "FAIL"),
    (None, 0.5, "NOT_CHECKABLE"), (0.5, None, "NOT_CHECKABLE"), (None, None, "NOT_CHECKABLE"),
    (float("nan"), 0.5, "NOT_CHECKABLE"), (0.5, float("inf"), "NOT_CHECKABLE"), (-0.1, 0.5, "NOT_CHECKABLE"),
    (True, 0.5, "NOT_CHECKABLE"), ("0.5", 0.5, "NOT_CHECKABLE"),
    (1.5, None, "FAIL"), (None, 2.5, "FAIL"),            # a component over its limit fails even if the other is missing
])
def test_judge(t, r, status):
    assert HP.judge(t, r)["status"] == status


# ---------------------------------------------------------------------------------------------------------------------
# records (synthetic, seq_tour-like)
# ---------------------------------------------------------------------------------------------------------------------
def test_trace_only_gives_translation_but_not_checkable():
    tr, names = ab_ba_trace(dB=(0.3, 0.0, 0.4), dA=(0.0, 0.06, 0.08))
    r = HP.analyse({"seed": 1, "hold": "c1"}, tr, names)
    h1, h2 = r["handoffs"]
    assert (h1["k"], h1["receiver"], h1["close_phase"], h1["settle_phase"]) == (1, "B", "H2_1", "H6_1")
    assert (h2["k"], h2["receiver"], h2["close_phase"], h2["settle_phase"]) == (2, "A", "R2_2", "R6_2")
    assert h1["translation_mm"] == pytest.approx(0.5) and h2["translation_mm"] == pytest.approx(0.1)
    assert h1["rotation_deg"] is None and h1["status"] == "NOT_CHECKABLE" and h2["status"] == "NOT_CHECKABLE"
    assert r["record_status"] == "NOT_CHECKABLE"


def test_trace_translation_over_limit_fails_without_rotation():
    tr, names = ab_ba_trace(dB=(0.0, 0.0, 1.2))
    r = HP.analyse({"seed": 1, "hold": "c1"}, tr, names)
    assert r["handoffs"][0]["status"] == "FAIL" and r["record_status"] == "FAIL"


def test_exact_boundary_through_the_record():
    tr, names = ab_ba_trace(dB=(0.0, 0.0, 1.0))                # exactly 1.0 mm in B's frame
    Ra = np.eye(3)
    f = pose_field({"H2_1": ("B", [0, 0, 0.0], Ra), "H6_1": ("B", [0, 0, 1.0], Ra),
                    "R2_2": ("A", [0, 0, 173.0], Ra), "R6_2": ("A", [0, 0, 173.0], Ra)})
    r = HP.analyse({"seed": 1, "hold": "c1", HP.POSE_FIELD: f}, tr, names)
    assert r["handoffs"][0]["translation_mm"] == 1.0 and r["handoffs"][0]["status"] == "PASS"
    assert r["record_status"] == "PASS"
    f["H6_1"]["B"]["p_mm"] = [0, 0, math.nextafter(1.0, 2.0)]
    r = HP.analyse({"seed": 1, "hold": "c1", HP.POSE_FIELD: f}, tr, names)
    assert r["handoffs"][0]["status"] == "FAIL"


@pytest.mark.parametrize("deg,status", [(0.0, "PASS"), (1.9, "PASS"), (1.999999, "PASS"), (2.000001, "FAIL"),
                                        (2.1, "FAIL")])
def test_rotation_from_pose_field(deg, status):
    tr, names = ab_ba_trace()
    R0 = rot((0.1, 0.2, 0.9), 12)
    f = pose_field({"H2_1": ("B", [0, 0, 226.0], R0), "H6_1": ("B", [0, 0, 226.0], rot((1, -1, 0.5), deg) @ R0),
                    "R2_2": ("A", [0, 0, 173.0], np.eye(3)), "R6_2": ("A", [0, 0, 173.0], np.eye(3))})
    r = HP.analyse({"seed": 1, "hold": "c1", HP.POSE_FIELD: f}, tr, names)
    h = r["handoffs"][0]
    assert h["rotation_deg"] == pytest.approx(deg, abs=1e-9) and h["status"] == status
    assert h["rotation_source"].startswith(HP.POSE_FIELD)
    assert r["handoffs"][1]["status"] == "PASS"


def test_pose_field_partial_or_malformed_is_not_checkable():
    tr, names = ab_ba_trace()
    f = pose_field({"H2_1": ("B", [0, 0, 226.0], np.eye(3)), "H6_1": ("B", [0, 0, 226.0], np.eye(3) * 1.1),
                    "R2_2": ("A", [0, 0, 173.0], np.eye(3))})          # R6_2 missing; H6_1 not a rotation
    r = HP.analyse({"seed": 1, "hold": "c1", HP.POSE_FIELD: f}, tr, names)
    assert [h["status"] for h in r["handoffs"]] == ["NOT_CHECKABLE", "NOT_CHECKABLE"]
    assert r["record_status"] == "NOT_CHECKABLE"


def test_missing_trace_never_passes():
    r = HP.analyse({"seed": 1, "hold": "c1"}, None, None)
    assert r["record_status"] == "NOT_CHECKABLE" and r["handoffs"] == []


def test_incomplete_handoff_not_checkable():
    tr, names = make_trace([("H0", 3, Z3, Z3), ("H1_1", 3, Z3, Z3), ("H2_1", 3, Z3, Z3), ("H3_1", 3, Z3, Z3)])
    r = HP.analyse({"seed": 1, "hold": "c1"}, tr, names)
    assert r["handoffs"][0]["status"] == "NOT_CHECKABLE" and r["record_status"] == "NOT_CHECKABLE"


def test_bad_trace_shape_not_checkable():
    tr, names = ab_ba_trace()
    r = HP.analyse({"seed": 1, "hold": "c1"}, tr[:, :20], names)
    assert r["record_status"] == "NOT_CHECKABLE" and r["errors"]


def test_retry_uses_last_close_attempt():
    tr, names = ab_ba_trace(dB=(0.0, 0.2, 0.0), retry=True)
    h = HP.analyse({"seed": 1, "hold": "c1"}, tr, names)["handoffs"][0]
    assert h["close_phase"] == "H2_1#2" and h["n_close_attempts"] == 2
    assert h["translation_mm"] == pytest.approx(0.2)               # not the 5 mm retry offset


def test_fault_record_counts_only_handoffs_before_the_fault_op():
    tr, names = ab_ba_trace(dA=(0.0, 0.0, 3.0))                     # handoff 2 would fail
    ops = ["turn:U", "b_receive", "a_receive", "turn:R"]
    rec = {"seed": 1, "hold": "c1", "ops": ops, "fault": {"id": "TF2", "op": 2, "op_kind": "b_receive"}}
    r = HP.analyse(rec, tr, names)
    assert [h["k"] for h in r["handoffs"]] == [1] and r["n_handoffs_excluded_fault"] == 1
    assert r["record_status"] == "NOT_CHECKABLE"
    rec["fault"] = None
    assert HP.analyse(rec, tr, names)["record_status"] == "FAIL"
    rec["fault"] = "F1"                                             # D26 single-handoff fault: no clean handoff
    assert HP.analyse(rec, tr, names)["handoffs"] == []


def test_ops_mismatch_is_an_error():
    tr, names = ab_ba_trace()
    r = HP.analyse({"seed": 1, "hold": "c1", "ops": ["a_receive", "b_receive"]}, tr, names)
    assert r["errors"] and r["record_status"] == "NOT_CHECKABLE"


def test_segments():
    tr, names = ab_ba_trace(dB=(0.0, 0.0, 0.4), dA=(0.0, 0.3, 0.0))
    segs = HP.analyse({"seed": 1, "hold": "c1"}, tr, names)["segments"]
    assert [(s["holder"], s["ends_at_handoff"]) for s in segs] == [("A", 1), ("B", 2), ("A", None)]
    assert segs[1]["translation_mm"] == pytest.approx(0.4) and segs[2]["translation_mm"] == pytest.approx(0.3)
    assert all(s["rotation_deg"] is None for s in segs)
    rec = {"seed": 1, "hold": "c1", "ops": ["b_receive", "a_receive"], "fault": {"id": "TF1", "op": 1}}
    assert [s["holder"] for s in HP.analyse(rec, tr, names)["segments"]] == ["A"]


def test_cli_on_synthetic_files(tmp_path):
    tr, names = ab_ba_trace(dB=(0.0, 0.0, 0.25))
    (tmp_path / "tour_1_c1.json").write_text(json.dumps({"seed": 1, "hold": "c1", "ops": ["b_receive", "a_receive"],
                                                          "fault": None}), encoding="utf-8")
    np.savez_compressed(tmp_path / "trace_1_c1.npz", tr=tr, phases=np.array(names))
    out = tmp_path / "o.json"
    res = HP.main([str(tmp_path), "--json", str(out)])
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["records"][0]["handoffs"][0]["translation_mm"] == pytest.approx(0.25)
    assert data["summary"]["d8_judgeable_on_seq_tour_records"] is False
    assert res["summary"]["over_limit"] == []


# ---------------------------------------------------------------------------------------------------------------------
# recorded data (read only; skipped if the committed record is absent)
# ---------------------------------------------------------------------------------------------------------------------
def test_recorded_c3_tour_has_no_rotation_and_is_not_checkable():
    p = REPO / "experiments" / "D28_g4_planner" / "seq_dev" / "c3" / "tour_28128_c1.json"
    if not p.exists():
        pytest.skip("record absent")
    r = HP.analyse_file(p)
    assert len(r["handoffs"]) == 10 and not r["errors"]
    assert all(h["status"] == "NOT_CHECKABLE" and h["rotation_deg"] is None for h in r["handoffs"])
    assert all(0 <= h["translation_mm"] < HP.LIMIT_TRANSLATION_MM for h in r["handoffs"])


# ---------------------------------------------------------------------------------------------------------------------
# independence (§7.5)
# ---------------------------------------------------------------------------------------------------------------------
def test_imports_nothing_from_the_executor():
    imps = HP.module_imports(MOD_PATH)
    assert imps <= {"__future__", "argparse", "ast", "json", "math", "re", "sys", "pathlib", "numpy"}, imps
    assert not imps & set(HP.EXECUTOR_MODULES)


@pytest.mark.parametrize("inject,expect_rc", [("", 0), ("two_arm", 1), ("mujoco", 1)])
def test_executor_and_mujoco_not_loaded_in_subprocess(tmp_path, inject, expect_rc):
    """The module and its CLI run without loading executor modules or MuJoCo; injected modules are the positive
    controls showing the check can fail."""
    tr, names = ab_ba_trace()
    (tmp_path / "tour_1_c1.json").write_text(json.dumps({"seed": 1, "hold": "c1"}), encoding="utf-8")
    np.savez_compressed(tmp_path / "trace_1_c1.npz", tr=tr, phases=np.array(names))
    code = (
        "import sys, types, importlib.util as u\n"
        "s = u.spec_from_file_location('hp', sys.argv[1]); m = u.module_from_spec(s); s.loader.exec_module(m)\n"
        "m.main([sys.argv[2], '--json', sys.argv[3]])\n"
        "if sys.argv[5]: sys.modules[sys.argv[5]] = types.ModuleType(sys.argv[5])\n"
        "exp = sys.argv[4]\n"
        "bad = [x for x in sys.modules if x.split('.')[0] in m.EXECUTOR_MODULES or x.startswith('rubiknetic')]\n"
        "bad += [x for x, v in list(sys.modules.items()) if x != 'hp' and getattr(v, '__file__', None)\n"
        "        and str(v.__file__).replace('\\\\', '/').startswith(exp)]\n"
        "print('BAD', bad); sys.exit(1 if bad else 0)\n")
    r = subprocess.run([sys.executable, "-c", code, str(MOD_PATH), str(tmp_path), str(tmp_path / "o.json"),
                        (REPO / "experiments").as_posix(), inject], capture_output=True, text=True)
    assert r.returncode == expect_rc, r.stdout + r.stderr
    if not inject:
        assert "mujoco" not in r.stdout.split("BAD")[-1]
