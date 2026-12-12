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
    rec = {"seed": 1, "hold": "c1", "ops": ["b_receive", "a_receive"], "fault": {"id": "TF2", "op": 1}}
    assert [s["holder"] for s in HP.analyse(rec, tr, names)["segments"]] == ["A"]     # stops at the fault op
    rec["fault"] = {"id": "TF1", "op": 0, "op_kind": "b_receive"}       # TF1: only the faulted handoff's segment goes
    assert [(s["holder"], s["ends_at_handoff"]) for s in HP.analyse(rec, tr, names)["segments"]] == \
        [("B", 2), ("A", None)]


def test_tf1_counts_every_handoff_except_the_faulted_one():
    """Draft §5.5 S6 (TF1: one retry at the faulted handoff, then the rest of the tour passes §5.2-§5.4) and
    criteria.py's §5.3 on the whole TF1 record: every handoff except the faulted one counts (contradiction 5 of the
    freeze-readiness proposal)."""
    tr, names = ab_ba_trace(dB=(0.0, 0.0, 3.0), dA=(0.0, 0.2, 0.0), retry=True)    # faulted handoff 1 would fail
    ops = ["turn:U", "b_receive", "a_receive", "turn:R"]
    rec = {"seed": 1, "hold": "c1", "ops": ops, "fault": {"id": "TF1", "op": 1, "op_kind": "b_receive"}}
    r = HP.analyse(rec, tr, names)
    assert [h["k"] for h in r["handoffs"]] == [2] and r["n_handoffs_excluded_fault"] == 1
    assert r["fault_handoff_excluded"] == 1 and "TF1" in r["clean_rule"]
    assert r["handoffs"][0]["translation_mm"] == pytest.approx(0.2)
    assert HP.handoff_selection(rec) == (None, 1, r["clean_rule"])
    rec["fault"] = {"id": "TF1", "op": 2, "op_kind": "a_receive"}           # the faulted handoff is k = 2
    assert [h["k"] for h in HP.analyse(rec, tr, names)["handoffs"]] == [1]
    rec["fault"] = {"id": "TF1", "op": 3, "op_kind": "turn"}                # not a handoff op: before-op rule
    assert HP.handoff_selection(rec)[:2] == (2, None)
    for fid in ("TF2", "TF5"):                                              # stopping faults: before the fault op
        rec["fault"] = {"id": fid, "op": 2, "op_kind": "b_receive"}
        assert HP.handoff_selection(rec)[:2] == (1, None)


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


def test_runner_file_naming(tmp_path):
    """E9_scored_g4/run.py writes <tid>.json and <tid>.trace.npz (contradiction 6 of the freeze-readiness proposal);
    the CLI naming tour_<tag>.json / trace_<tag>.npz still works; the runner's file wins when both exist."""
    tr, names = ab_ba_trace(dB=(0.0, 0.0, 0.25))
    rec = {"seed": 1, "hold": "c1", "ops": ["b_receive", "a_receive"], "fault": None}
    (tmp_path / "s1.json").write_text(json.dumps(rec), encoding="utf-8")
    np.savez_compressed(tmp_path / "s1.trace.npz", tr=tr, phases=np.array(names))
    np.savez_compressed(tmp_path / "s1.signals.npz", t=np.zeros(3))
    (tmp_path / "MANIFEST.json").write_text("{}", encoding="utf-8")            # no trace: not a record
    assert HP.trace_path(tmp_path / "s1.json") == tmp_path / "s1.trace.npz"
    assert HP.trace_path(tmp_path / "tour_7_c1.json") == tmp_path / "trace_7_c1.npz"
    assert HP.collect([str(tmp_path)]) == [tmp_path / "s1.json"]
    r = HP.analyse_file(tmp_path / "s1.json")
    assert r["trace"].endswith("s1.trace.npz") and r["format"] == "seq_tour"
    assert r["handoffs"][0]["translation_mm"] == pytest.approx(0.25)
    # both namings present for one record: the runner's trace is used
    (tmp_path / "tour_s2.json").write_text(json.dumps(rec), encoding="utf-8")
    np.savez_compressed(tmp_path / "tour_s2.trace.npz", tr=tr, phases=np.array(names))
    np.savez_compressed(tmp_path / "trace_s2.npz", tr=tr[:, :20], phases=np.array(names))
    assert HP.trace_path(tmp_path / "tour_s2.json") == tmp_path / "tour_s2.trace.npz"
    assert not HP.analyse_file(tmp_path / "tour_s2.json")["errors"]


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


# P-185 (1) post-merge regression record (seq_tour at the merged code, 29899 c1 to handoff 5; written by the P-185
# verification chain, logs/p185_chain.sh). It carries phase_end_core_pose, so rotation is computable. Read only.
P185_REC = REPO / "experiments" / "D28_g4_planner" / "seq_dev" / "p185" / "regress" / "tour_29899_c1.json"
# values from this record (FACT, computed 2026-12-10 by both implementations; pinned to 1e-6)
P185_EXPECTED = {                     # k: (receiver, close phase, settle phase, translation mm, rotation deg)
    1: ("B", "H2_1", "H6_1", 0.026834863, 0.608429210), 2: ("A", "R2_2", "R6_2", 0.034258891, 0.073933410),
    3: ("B", "H2_3", "H6_3", 0.018760096, 0.535399017), 4: ("A", "R2_4", "R6_4", 0.037468155, 0.062328148),
    5: ("B", "H2_5", "H6_5", 0.037804392, 0.090585123)}


def _p185():
    if not (P185_REC.exists() and HP.trace_path(P185_REC).exists()):
        pytest.skip("P-185 regression record or its trace absent")
    return P185_REC


def test_p185_record_rotation_is_computable():
    r = HP.analyse_file(_p185())
    assert r["pose_field_present"] and not r["errors"] and r["record_status"] == "PASS"
    assert [h["k"] for h in r["handoffs"]] == [1, 2, 3, 4, 5]
    for h in r["handoffs"]:
        recv, c, s, t, d = P185_EXPECTED[h["k"]]
        assert (h["receiver"], h["close_phase"], h["settle_phase"], h["status"]) == (recv, c, s, "PASS")
        assert h["rotation_source"].startswith(HP.POSE_FIELD) and h["translation_source"].startswith(HP.POSE_FIELD)
        assert h["translation_mm"] == pytest.approx(t, abs=1e-6) and h["rotation_deg"] == pytest.approx(d, abs=1e-6)
        # the trace's last-sample translation (<= 5 ms before the phase end) is close to the phase-end value
        assert abs(h["translation_mm_trace"] - h["translation_mm"]) < 0.01


def test_p185_record_under_runner_naming(tmp_path):
    """The same record and trace copied under the runner's names <tid>.json / <tid>.trace.npz give the same result."""
    src = _p185()
    (tmp_path / "s29899.json").write_bytes(src.read_bytes())
    (tmp_path / "s29899.trace.npz").write_bytes(HP.trace_path(src).read_bytes())
    a, b = HP.analyse_file(src), HP.analyse_file(tmp_path / "s29899.json")
    assert b["trace"].endswith("s29899.trace.npz")
    assert [(h["k"], h["translation_mm"], h["rotation_deg"]) for h in a["handoffs"]] == \
        [(h["k"], h["translation_mm"], h["rotation_deg"]) for h in b["handoffs"]]


def _criteria():
    return _load("g4_criteria", E9 / "criteria.py")


def test_p185_record_criteria_agrees():
    """criteria.py's own D8 computation (from phase_end_core_pose alone, chordal rotation formula, no import of this
    module) agrees with handoff_pose.py (trace phase runs + the field, atan2 formula) on the real record."""
    C = _criteria()
    rec = json.loads(_p185().read_text(encoding="utf-8"))
    a = HP.analyse_file(P185_REC)
    c = C.handoff_pose_changes(rec)
    assert [(h["k"], h["receiver"], h["close_phase"], h["settle_phase"], h["status"]) for h in c["handoffs"]] == \
        [(h["k"], h["receiver"], h["close_phase"], h["settle_phase"], h["status"]) for h in a["handoffs"]]
    for hc, ha in zip(c["handoffs"], a["handoffs"]):
        assert hc["translation_mm"] == pytest.approx(ha["translation_mm"], abs=1e-9)
        assert hc["rotation_deg"] == pytest.approx(ha["rotation_deg"], abs=1e-9)
    assert C.handoff_pose_failures(rec) == []


@pytest.mark.parametrize("seed", range(8))
def test_criteria_agrees_on_synthetic_records(seed):
    """Random poses, a retried close, and both receivers: the two independent implementations agree."""
    C = _criteria()
    rng = np.random.default_rng(seed)
    tr, names = ab_ba_trace(retry=bool(seed % 2))
    t, f = 0.0, {}
    for ph in ("H2_1", "H2_1#2", "H6_1", "R2_2", "R6_2"):
        t += 1.0
        f[ph] = {"t": t}
        for arm in ("A", "B"):
            R = rot(rng.normal(size=3), rng.uniform(0, 40))
            f[ph][arm] = {"p_mm": list(rng.normal(size=3) * 0.7 + [0, 0, 200]), "R": R.tolist()}
    if not seed % 2:
        del f["H2_1#2"]
    rec = {"seed": 1, "hold": "c1", "ops": ["b_receive", "a_receive"], "ops_completed": 2, "fault": None,
           HP.POSE_FIELD: f}
    a, c = HP.analyse(rec, tr, names), C.handoff_pose_changes(rec)
    assert [h["close_phase"] for h in c["handoffs"]] == [h["close_phase"] for h in a["handoffs"]]
    for hc, ha in zip(c["handoffs"], a["handoffs"]):
        assert hc["status"] == ha["status"]
        assert hc["translation_mm"] == pytest.approx(ha["translation_mm"], abs=1e-9)
        assert hc["rotation_deg"] == pytest.approx(ha["rotation_deg"], abs=1e-9)


def test_criteria_and_handoff_pose_select_the_same_handoffs():
    """Clean records: both select every handoff. TF1 (P-187 N-R3-1 b): criteria.py (the judged path) also selects the
    faulted handoff, judged on its retry; handoff_pose.py (the D8 reference script, not changed with N-R3-1 b) still
    skips it, so the selections differ by exactly that handoff (a known, documented difference: handoff_pose.py's
    TF1 rule follows N-R3-1 a until it is updated)."""
    C = _criteria()
    ops = ["turn:U", "b_receive", "a_receive", "turn:R", "b_receive", "a_receive", "turn:F"]
    for fault, skipped in ((None, None), ({"id": "TF1", "op": 1, "op_kind": "b_receive"}, 1),
                           ({"id": "TF1", "op": 4, "op_kind": "b_receive"}, 3)):
        rec = {"ops": ops, "ops_completed": len(ops), "fault": fault}
        assert [k for k, _ in C.handoffs_judged_for_pose(rec)[0]] == [1, 2, 3, 4]
        n, skip, _ = HP.handoff_selection(rec)
        assert skip == skipped
        assert [k for k in range(1, 5) if (n is None or k <= n) and k != skip] == [k for k in [1, 2, 3, 4]
                                                                                    if k != skipped]


def test_criteria_judges_tf1_faulted_handoff_on_the_retry_and_agrees_with_handoff_pose_values():
    """N-R3-1 b: criteria.py's pose change of TF1's faulted handoff uses the last close attempt (H2_1#2); its value
    equals handoff_pose.py's computation for the same handoff in a clean record with the same retry (the reference
    script computes it, it only leaves it out of its TF1 selection)."""
    C = _criteria()
    tr, names = ab_ba_trace(dB=(0.0, 0.0, 0.4), retry=True)
    f = {}
    for i, ph in enumerate(("H2_1", "H2_1#2", "H6_1", "R2_2", "R6_2")):
        f[ph] = {"t": float(i + 1), "A": {"p_mm": [0.0, 0.0, 170.0], "R": np.eye(3).tolist()},
                 "B": {"p_mm": [0.0, 0.0, 200.0], "R": np.eye(3).tolist()}}
    f["H2_1"]["B"]["p_mm"] = [5.0, 0.0, 200.0]                   # the failed first attempt: 5 mm away
    f["H6_1"]["B"]["p_mm"] = [0.0, 0.0, 200.4]                   # 0.4 mm after the successful retry
    ops = ["turn:U", "b_receive", "a_receive", "turn:R"]
    tf1 = {"seed": 1, "hold": "c1", "ops": ops, "ops_completed": 4, HP.POSE_FIELD: f,
           "fault": {"id": "TF1", "op": 1, "op_kind": "b_receive"}}
    c = {h["k"]: h for h in C.handoff_pose_changes(tf1)["handoffs"]}
    assert c[1]["close_phase"] == "H2_1#2" and c[1]["status"] == "PASS"
    assert c[1]["translation_mm"] == pytest.approx(0.4, abs=1e-9)
    a = {h["k"]: h for h in HP.analyse(dict(tf1, fault=None), tr, names)["handoffs"]}
    assert a[1]["close_phase"] == "H2_1#2"
    assert c[1]["translation_mm"] == pytest.approx(a[1]["translation_mm"], abs=1e-9)
    assert 1 not in {h["k"] for h in HP.analyse(tf1, tr, names)["handoffs"]}   # the reference still skips it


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
