"""Tests of the D45 development wrapper experiments/D45_drop_injection/inject.py (UNSCORED tooling, not run).

Pure Python: MuJoCo is never imported and no model is built (an import blocker is installed for this module, and the
wrapper's own import is checked in a subprocess with mujoco made unimportable). Covered: seed guards, option selection
per injection class, NotImplemented classes, plan checks (synthetic plans and the tracked D10 / d22 plans), stage
gating and CLI validation, the DESIGN §3 labels on synthetic signal arrays, the offline V0 / C2c recomputation and
its equality with seq_tour's source, detector outcomes, the bitwise prefix comparison, the read-only hook logic with
fake objects, and that no frozen path (experiments/E9_scored_g4/run.py FROZEN_PATHS) is touched.
"""
from __future__ import annotations

import ast
import importlib.abc
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
D45 = REPO / "experiments" / "D45_drop_injection"
INJ_PATH = D45 / "inject.py"
SEQ_TOUR = REPO / "experiments" / "D28_g4_planner" / "seq_tour.py"
HANDOFF = REPO / "experiments" / "D26_handoff_pilot" / "handoff.py"
SIGNALS = REPO / "experiments" / "D26_handoff_pilot" / "signals.py"
NEW_FILES = ["experiments/D45_drop_injection/inject.py", "tests/test_d45_inject.py",
             "experiments/D45_drop_injection/README.md", "experiments/D45_drop_injection/run_stage0.sh",
             "experiments/D45_drop_injection/STAGE0_READINESS.md"]
_MUJOCO_BEFORE = "mujoco" in sys.modules


class _BlockMujoco(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        if name == "mujoco" or name.startswith("mujoco."):
            raise ImportError("MuJoCo must not be imported by the D45 inject tests")
        return None


_BLOCKER = _BlockMujoco()
sys.meta_path.insert(0, _BLOCKER)
_spec = importlib.util.spec_from_file_location("d45_inject", INJ_PATH)
inj = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(inj)


@pytest.fixture(scope="module", autouse=True)
def _keep_blocker():
    yield
    if _BLOCKER in sys.meta_path:
        sys.meta_path.remove(_BLOCKER)


def _ast_consts(path: Path) -> dict:
    out = {}
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name):
                    try:
                        out[tgt.id] = ast.literal_eval(node.value)
                    except Exception:  # noqa: BLE001  (not a literal)
                        pass
                elif isinstance(tgt, ast.Tuple) and isinstance(node.value, ast.Tuple):
                    for n_, v in zip(tgt.elts, node.value.elts):
                        if not isinstance(n_, ast.Name):
                            continue
                        try:
                            out[n_.id] = ast.literal_eval(v)
                        except Exception:  # noqa: BLE001
                            pass
    return out


def _func_source(path: Path, name: str) -> str:
    src = path.read_text(encoding="utf-8")
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return ast.get_source_segment(src, node)
    raise KeyError(name)


# ---- no MuJoCo ------------------------------------------------------------------------------------------------------
def test_import_loads_no_mujoco_and_no_executor():
    code = ("import sys; sys.modules['mujoco'] = None; sys.path.insert(0, sys.argv[1]); import inject; "
            "bad = [m for m in ('mujoco', 'seq_tour', 'handoff', 'two_arm', 'signals') if sys.modules.get(m)]; "
            "assert not bad, bad; print('ok')")
    r = subprocess.run([sys.executable, "-B", "-c", code, str(D45)], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "ok"


def test_dry_run_imports_no_executor():
    # in a process of its own: in a run of the whole suite other tests have loaded the executors before
    code = ("import sys; sys.modules['mujoco'] = None; sys.path.insert(0, sys.argv[1]); import inject; "
            "rc = inject.main(['--trial', 'A05', '--dry-run']); "
            "bad = [m for m in ('mujoco', 'seq_tour', 'handoff', 'two_arm') if sys.modules.get(m)]; "
            "assert rc == 0 and not bad, (rc, bad)")
    r = subprocess.run([sys.executable, "-B", "-c", code, str(D45)], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    assert "DRY RUN" in r.stdout


# ---- seeds ----------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("seed", [28100, 28125, 28150, 29875, 29899])
def test_seq_seeds_allowed(seed):
    assert inj.seed_refusal("seq_tour", seed) is None


@pytest.mark.parametrize("seed", [28151, 28160, 28199, 33000, 33001, 40000, 28099, 28200, 29874, 29900, 29810])
def test_seq_seeds_refused(seed):
    assert inj.seed_refusal("seq_tour", seed) is not None


@pytest.mark.parametrize("seed", [28151, 28175, 28199])
def test_round2_seeds_named_as_reserved(seed):
    for ex in ("seq_tour", "handoff"):
        assert "round-2 pilot" in inj.seed_refusal(ex, seed)


def test_scored_block_named():
    assert "scored" in inj.seed_refusal("seq_tour", 33010)
    assert "scored" in inj.seed_refusal("handoff", 99999)


@pytest.mark.parametrize("seed,ok", [(29810, True), (29849, True), (29850, False), (29899, False), (28100, False),
                                     (29809, False)])
def test_d26_seeds(seed, ok):
    assert (inj.seed_refusal("handoff", seed) is None) is ok


@pytest.mark.parametrize("seed", [True, "28100", 28100.0, None])
def test_non_integer_seed_refused(seed):
    assert inj.seed_refusal("seq_tour", seed) is not None


def test_unknown_executor_refused():
    assert "unknown executor" in inj.seed_refusal("tour.py", 28100)


def test_every_proposed_trial_has_an_allowed_seed_and_a_spec():
    trials = inj.load_trials()
    assert len(trials) == 130
    for tid, e in trials.items():
        s = inj.spec_from_trial(e)
        assert inj.seed_refusal(s["executor"], s["seed"]) is None, tid
        assert not (28151 <= s["seed"] <= 28199) and s["seed"] < 33000


def test_design_seed_blocks_per_class():
    t = inj.load_trials()
    by = lambda pre: sorted(e["args"]["seed"] for k, e in t.items() if k.startswith(pre))
    assert by("B1-") == list(range(29810, 29820))
    assert by("C0-") == list(range(29820, 29830))
    assert by("F-") == list(range(29830, 29850))


def test_stage0_is_ad10_and_c0_10():
    t = inj.load_trials()
    s0 = sorted(k for k, e in t.items() if e["stage"] == 0)
    assert s0 == sorted([f"A{i:02d}" for i in range(3, 13)] + [f"C0-{s}-{r}" for s in (8, 10, 11, 12, 13)
                                                               for r in (1, 2)])


# ---- option selection -----------------------------------------------------------------------------------------------
def test_ad_spec_selects_tf5_only():
    s = inj.spec_from_trial(inj.load_trials()["A03"])
    assert (s["class"], s["executor"], s["fault"], s["fault_op"], s["stop_after"], s["k"]) == \
        ("AD", "seq_tour", "TF5", 9, 5, 5)
    assert s["module_constants"] == {} and s["hook"] is None
    assert s["phases"]["window_start"] == "H1_5" and s["phases"]["release"] == "H4_5"
    assert s["phases"]["handoff_end"] == "H6_5" and s["phases"]["p1"] == "P1_5"


def test_c0_spec_sets_f2_short_and_no_return():
    s = inj.spec_from_trial(inj.load_trials()["C0-12-1"])
    assert (s["executor"], s["fault"], s["hold"]) == ("handoff", "F2", "c1")
    assert s["module_constants"] == {"RETURN": False, "F2_SHORT_M": 0.012}
    assert s["phases"]["release"] == "H4" and s["phases"]["handoff_end"] is None


@pytest.mark.parametrize("tid,fault", [("F-01", "F5"), ("B1-01", "F3")])
def test_d26_classes(tid, fault):
    s = inj.spec_from_trial(inj.load_trials()[tid])
    assert (s["executor"], s["fault"], s["module_constants"], s["hook"]) == ("handoff", fault, {"RETURN": False}, None)


def test_b2_spec_is_one_grip_write_at_p1():
    s = inj.spec_from_trial(inj.load_trials()["B2-01"])
    assert s["fault"] is None and s["fault_op"] is None and s["stop_after"] == 1
    assert s["hook"]["kind"] == "set_grip" and s["hook"]["grip_B_N"] == 10.0 and s["hook"]["at_phase"] == "P1_1"
    assert "PROPOSAL" in s["hook"]["status"]


def test_clean_e_spec_has_no_fault():
    s = inj.spec_from_trial(inj.load_trials()["E01"])
    assert s["fault"] is None and s["hook"] is None and s["executor"] == "seq_tour"


def test_trial_entry_class_mismatch_refused():
    e = dict(inj.load_trials()["A03"])
    e["args"] = {**e["args"], "fault": "TF1"}
    with pytest.raises(inj.Refusal):
        inj.spec_from_trial(e)


@pytest.mark.parametrize("cls", ["APRIME", "C_EZ"])
def test_controller_path_classes_not_implemented(cls):
    with pytest.raises(NotImplementedError) as ei:
        inj.make_spec(cls, 28100, "c1", plan="x.json", op=2, k=1)
    msg = str(ei.value)
    assert "PROPOSAL" in msg and "§9 item 5" in msg and "b_receive" in msg


@pytest.mark.parametrize("cls", ["APRIME", "C_EZ"])
def test_cli_not_implemented(cls, capsys):
    assert inj.main(["--class", cls, "--seed", "28100", "--plan", "x.json", "--k", "1", "--dry-run"]) == 2
    assert "NOT IMPLEMENTED" in capsys.readouterr().out


def test_class_table_matches_design():
    impl = {c for c, v in inj.CLASSES.items() if not v["status"].startswith("NOT")}
    assert impl == {"AD", "E", "F", "B1", "C0", "B2"}
    assert set(inj.NOT_IMPLEMENTED) >= {"APRIME", "C_EZ"}


# ---- plan checks ----------------------------------------------------------------------------------------------------
def _ez(**kw):
    return {"op": "b_receive", "pad_axis": "z", "A_gid": "COAX-p97:n+z:y-y", **kw}


def _plan(ops):
    return {"fail": None, "ops": ops}


def _spec(cls="AD", op=3, k=2, fault="TF5"):
    return {"k": k, "op": op, "stop_after": k, "fault": fault, "class": cls}


def test_plan_ok():
    ops = [{"op": "b_receive", "pad_axis": "y", "A_gid": "COAX-p97:n-x:y+y"}, {"op": "a_receive"},
           {"op": "turn"}, _ez()]
    assert inj.plan_problems(_plan(ops), _spec(op=3, k=3)) == []


def test_plan_turn_guard():
    ops = [{"op": "carry"}, _ez(), {"op": "turn"}]
    p = inj.plan_problems(_plan(ops), _spec(op=1, k=1))
    assert any("P-181" in x for x in p)
    assert inj.plan_problems(_plan(ops), _spec(op=1, k=1, fault=None)) == []


def test_plan_not_ez():
    ops = [{"op": "turn"}, {"op": "b_receive", "pad_axis": "y", "A_gid": "COAX-p97:n+y:y+z"}]
    assert any("not an E_z" in x for x in inj.plan_problems(_plan(ops), _spec(op=1, k=1)))


def test_plan_wrong_k_op_and_stop():
    ops = [{"op": "turn"}, _ez(), {"op": "a_receive"}, {"op": "turn"}, _ez()]
    assert any("is not handoff" in x for x in inj.plan_problems(_plan(ops), _spec(op=1, k=3)))
    assert any("plan has 3" in x for x in inj.plan_problems(_plan(ops), _spec(op=4, k=4)))
    s = _spec(op=4, k=3)
    s["stop_after"] = 4
    assert any("stop_after" in x for x in inj.plan_problems(_plan(ops), s))


def test_plan_failed():
    assert inj.plan_problems({"fail": "x", "ops": []}, _spec())


def test_is_ez_receive_requires_both():
    assert inj.is_ez_receive(_ez())
    assert not inj.is_ez_receive(_ez(pad_axis="y"))
    assert not inj.is_ez_receive(_ez(A_gid="COAX-p97:n-x:y+y"))


@pytest.mark.parametrize("tid", ["A03", "A04", "A05", "A06"])
def test_tracked_stage0_plans_validate(tid):
    s = inj.spec_from_trial(inj.load_trials()[tid])
    probs, info = inj.validate(s, inj.D28, set())
    assert probs == [], probs
    assert len(info["plan_sha256"]) == 64


def test_missing_batch_plan_refused(tmp_path, capsys):
    assert inj.main(["--trial", "A07", "--dry-run", "--plan-root", str(tmp_path)]) == 2
    assert "plan not found" in capsys.readouterr().out


def test_b2_with_synthetic_plan(tmp_path, capsys):
    p = tmp_path / "results" / "compiled" / "batch" / "seq_178012.json"
    p.parent.mkdir(parents=True)
    p.write_text(json.dumps(_plan([{"op": "carry", "plan": {"chosen": {}}}, _ez()])))
    assert inj.main(["--trial", "B2-01", "--dry-run", "--plan-root", str(tmp_path)]) == 2      # stage 2 not allowed
    assert inj.main(["--trial", "B2-01", "--dry-run", "--plan-root", str(tmp_path), "--allow-stage", "2"]) == 0
    assert "set_grip" in capsys.readouterr().out


# ---- CLI ------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("argv", [[], ["--trial", "A03", "--class", "AD"], ["--trial", "A03", "--seed", "28100"],
                                  ["--class", "AD"], ["--list", "--trial", "A03"], ["--class", "XX", "--seed", "1"],
                                  ["--trial", "A03", "--hold", "deep"]])
def test_cli_usage_errors(argv):
    with pytest.raises(SystemExit) as ei:
        inj.main(argv + ["--dry-run"])
    assert ei.value.code == 2


@pytest.mark.parametrize("argv,needle", [
    (["--class", "AD", "--seed", "28100", "--plan", "results/compiled/d22_tour.json", "--k", "5"], "needs --op"),
    (["--class", "C0", "--seed", "29820"], "--short-mm"),
    (["--class", "C0", "--seed", "29820", "--short-mm", "14"], "outside"),
    (["--class", "C0", "--seed", "29820", "--short-mm", "0"], "outside"),
    (["--class", "F", "--seed", "29830", "--plan", "x.json"], "do not apply"),
    (["--class", "F", "--seed", "29830", "--short-mm", "8"], "C0 only"),
    (["--class", "C0", "--seed", "28160", "--short-mm", "10"], "round-2"),
    (["--class", "C0", "--seed", "29899", "--short-mm", "10"], "not a D45 development seed"),
    (["--trial", "Z99"], "not in"),
    (["--prefix-check", "A07"], "no bitwise reference"),
    (["--trial", "F-01"], "stage 1"),
])
def test_cli_refusals(argv, needle, capsys):
    assert inj.main(argv + ["--dry-run"]) == 2
    assert needle in capsys.readouterr().out


def test_cli_stage_allow(capsys):
    assert inj.main(["--trial", "F-01", "--dry-run", "--allow-stage", "1"]) == 0
    assert inj.main(["--trial", "C0-8-1", "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "'F2_SHORT_M': 0.008" in out and "'RETURN': False" in out


def test_cli_adhoc_c0_stage0(capsys):
    assert inj.main(["--class", "C0", "--seed", "29825", "--short-mm", "11.5", "--id", "c0x", "--dry-run"]) == 0
    assert "0.0115" in capsys.readouterr().out


def test_cli_prefix_check_dry(capsys):
    assert inj.main(["--prefix-check", "A05", "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "P1_5" in out and "fault None" in out


def test_cli_list(capsys):
    assert inj.main(["--list", "--stage", "0"]) == 0
    lines = [x for x in capsys.readouterr().out.splitlines() if x.strip()]
    assert len(lines) == 20


# ---- ground-truth labels (synthetic signals, 200 Hz) ----------------------------------------------------------------
DT = 0.005


def _signals(T=3.0, t_alc=1.0):
    t = np.round(np.arange(0.0, T + 1e-9, DT), 6)
    n = len(t)
    tips = np.zeros((n, 4))
    tips[t <= t_alc, 0:2] = 2.0
    z = np.full(n, 0.30)
    pB = np.zeros((n, 3))
    RB = np.tile(np.eye(3), (n, 1, 1))
    return t, tips, z, pB, RB


def _fall(t, z, t0, z_floor=None):
    m = t > t0
    z = z.copy()
    z[m] = z[m] - 0.5 * 9.81 * (t[m] - t0) ** 2
    if z_floor is not None:
        z = np.maximum(z, z_floor)
    return z


def test_label_clear_drop():
    t, tips, z, pB, RB = _signals()
    z = _fall(t, z, 1.0)
    r = inj.label_release(t, tips, z, pB, RB, t_start=0.5)
    assert r["label"] == "dropped" and r["sub_label"] == "clear fall"
    assert r["t_Alc"] == pytest.approx(1.0) and r["t_loss"] == pytest.approx(1.005)
    assert r["first_unsupported_t"] == pytest.approx(1.005)   # A supports until its last contact; B never does
    assert r["unsupported_samples_after_Alc"] == int((t > 1.0).sum())


def test_label_support_counts_a():
    t, tips, z, pB, RB = _signals()
    tips[:, 2:] = 3.0
    r = inj.label_release(t, tips, z, pB, RB, t_start=0.5)
    assert r["support_count_min"] == 1 and r["first_unsupported_t"] is None and r["label"] == "held"


def _partial(t, tips, z, t_land=1.065):
    z = _fall(t, z, 1.0, z_floor=0.28)          # ~20 mm fall onto B's lower fingertip
    tips[t >= t_land, 2] = 0.9                  # one B tip carries the cube
    return tips, z


def test_label_partial_rests():
    t, tips, z, pB, RB = _signals()
    tips, z = _partial(t, tips, z)
    r = inj.label_release(t, tips, z, pB, RB, t_start=0.5)
    assert r["label"] == "partial_load" and r["sub_label"] == "rests"
    assert r["t_rest"] == pytest.approx(1.065) and r["t_loss"] == r["t_rest"]


def test_label_partial_then_falls():
    t, tips, z, pB, RB = _signals()
    tips, z = _partial(t, tips, z)
    tips[t >= 2.0, 2] = 0.0
    z = np.where(t > 2.0, 0.28 - 0.5 * 9.81 * (t - 2.0) ** 2, z)
    r = inj.label_release(t, tips, z, pB, RB, t_start=0.5)
    assert (r["label"], r["sub_label"]) == ("partial_load", "rests then falls")
    assert r["t_fall"] == pytest.approx(2.0)


def test_label_partial_then_held_by_b():
    t, tips, z, pB, RB = _signals()
    tips, z = _partial(t, tips, z)
    tips[t >= 2.0, 2:] = 3.0
    r = inj.label_release(t, tips, z, pB, RB, t_start=0.5)
    assert (r["label"], r["sub_label"]) == ("partial_load", "rests then held by B")


def test_label_held_and_slip():
    t, tips, z, pB, RB = _signals()
    tips[:, 2:] = 4.0
    assert inj.label_release(t, tips, z, pB, RB, t_start=0.5)["label"] == "held"
    pB2 = pB.copy()
    pB2[t > 1.5, 0] = 0.002                                     # 2 mm in B's frame
    r = inj.label_release(t, tips, z, pB2, RB, t_start=0.5)
    assert r["label"] == "slip_in_B" and r["B_shift_mm_max"] == pytest.approx(2.0)
    a = np.radians(3.0)
    R3 = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    RB2 = RB.copy()
    RB2[t > 1.5] = R3
    r = inj.label_release(t, tips, z, pB, RB2, t_start=0.5)
    assert r["label"] == "slip_in_B" and r["B_rot_deg_max"] == pytest.approx(3.0, abs=1e-6)


def test_label_slip_reference_is_h3_end():
    t, tips, z, pB, RB = _signals()
    tips[:, 2:] = 4.0
    pB2 = pB.copy()
    pB2[t >= 0.45] = [0.0015, 0, 0]                             # the core shifted 1.5 mm in B during the release
    r = inj.label_release(t, tips, z, pB2, RB, t_start=0.5, t_ref=0.4)    # vs the end of H3 (t = 0.4)
    assert r["t_ref"] == pytest.approx(0.4) and r["label"] == "slip_in_B"
    assert r["B_shift_mm_max"] == pytest.approx(1.5)
    r = inj.label_release(t, tips, z, pB2, RB, t_start=0.5, t_ref=None)   # vs the first sample after t_Alc
    assert r["label"] == "held" and r["B_shift_mm_max"] == pytest.approx(0.0)


def test_label_b_closed_loss():
    t, tips, z, pB, RB = _signals()
    tips[:, 2:] = 4.0
    tips[t >= 1.5, 2:] = 0.0
    z = _fall(t, z, 1.5)
    r = inj.label_release(t, tips, z, pB, RB, t_start=0.5)
    assert (r["label"], r["sub_label"]) == ("dropped", "B-closed loss")
    assert r["t_loss"] == pytest.approx(1.5)


def test_label_short_gap_unclassified():
    t, tips, z, pB, RB = _signals()
    tips[:, 2:] = 4.0
    tips[(t >= 1.5) & (t < 1.55), 2:] = 0.0                     # 0.05 s gap: neither interval reaches 0.1 s
    r = inj.label_release(t, tips, z, pB, RB, t_start=0.5)
    assert r["label"] == "unclassified" and "interrupted" in r["reason"]


def test_label_no_fall_not_dropped():
    t, tips, z, pB, RB = _signals()                              # B never touches, but the core does not fall
    r = inj.label_release(t, tips, z, pB, RB, t_start=0.5)
    assert r["label"] == "unclassified"


def test_label_window_end_and_empty():
    t, tips, z, pB, RB = _signals()
    z = _fall(t, z, 1.0)
    r = inj.label_release(t, tips, z, pB, RB, t_start=0.5, t_end=1.0)
    assert r["label"] == "unclassified" and "ends at A's last contact" in r["reason"]
    assert inj.label_release(t, tips, z, pB, RB, t_start=9.0)["reason"] == "no samples in the window"
    with pytest.raises(ValueError):
        inj.label_release(t[:-1], tips, z, pB, RB, t_start=0.5)


def test_runs_threshold_is_closed_interval():
    t = np.round(np.arange(0, 1, DT), 6)
    m = np.zeros(len(t), bool)
    m[10:31] = True                                              # 21 samples: span 0.100 s
    assert inj.runs(m, t, 0.1) == [(10, 30)]
    m[30] = False                                                # span 0.095 s
    assert inj.runs(m, t, 0.1) == []


# ---- detector outcome -----------------------------------------------------------------------------------------------
def test_detector_outcomes():
    drop = {"label": "dropped", "t_Alc": 1.0, "first_unsupported_t": 0.9, "t_loss": 1.005}
    held = {"label": "held", "t_Alc": 1.0, "first_unsupported_t": None, "t_loss": None}
    r = inj.detector_outcome(drop, True, 1.15)
    assert r["outcome"] == "TP" and r["latency_s"] == pytest.approx(0.15) and r["within_HD_0p2s"]
    assert r["latency_vs_first_unsupported_s"] == pytest.approx(0.25)
    assert r["latency_vs_t_loss_s"] == pytest.approx(0.145)
    assert inj.detector_outcome(drop, True, 1.3)["within_HD_0p2s"] is False
    assert inj.detector_outcome(drop, True, 0.9)["latency_s"] == pytest.approx(-0.1)   # negative latency, still TP
    assert inj.detector_outcome(drop, False, None)["outcome"] == "FN"
    assert inj.detector_outcome({"label": "partial_load", "t_Alc": 1.0}, False, None)["outcome"] == "FN"
    assert inj.detector_outcome(held, True, 1.15)["outcome"] == "FP"
    assert inj.detector_outcome(held, False, None)["outcome"] == "TN"
    for lab in ("slip_in_B", "unclassified", "no_release"):
        assert inj.detector_outcome({"label": lab}, True, 1.0)["outcome"] == "not scored"


# ---- offline A7d (V0, C2c) ------------------------------------------------------------------------------------------
def _release(fz_fn, n=200, i_sep=10, padA_z=0.1, ap_after=58.0):
    t = np.round(10.0 + np.arange(n) * DT, 6)
    apA = np.where(np.arange(n) >= i_sep, ap_after, 55.5)
    fz = np.array([fz_fn(x - t[i_sep]) for x in t])
    return t, fz, apA, np.full(n, padA_z)


def test_a7d_ok_and_window_size():
    t, fz, ap, pz = _release(lambda s: 0.6)
    r = inj.a7d_offline(t, fz, ap, pz)
    assert r["t_sep"] == pytest.approx(t[10]) and r["sep_mm"] == 57.0
    assert r["V0"]["decision"] == "ok" and r["C2c"]["decision"] == "ok"
    assert r["windows"][0]["n"] == 30 and r["C2c"]["t_decision"] == pytest.approx(t[40])


def test_a7d_flat_zero_is_drop_for_both():
    t, fz, ap, pz = _release(lambda s: 0.0)
    r = inj.a7d_offline(t, fz, ap, pz)
    assert r["V0"]["decision"] == "drop" and r["C2c"]["decision"] == "drop" and not r["C2c"]["failsafe"]


def test_a7d_rising_window_rechecks_then_ok():
    t, fz, ap, pz = _release(lambda s: -0.7 + 10.0 * s)        # mean 0.025 N < 0.11 N, slope 10 N/s > 2.5
    r = inj.a7d_offline(t, fz, ap, pz)
    assert r["V0"]["decision"] == "drop"
    assert r["windows"][0]["decision"] == "recheck" and r["C2c"]["decision"] == "ok"
    assert r["C2c"]["t_decision"] == pytest.approx(t[70])         # second window: 29 samples after the closing one
    assert r["windows"][1]["n"] == 29


def test_a7d_reversed_failsafe():
    t, fz, ap, pz = _release(lambda s: -0.5)
    r = inj.a7d_offline(t, fz, ap, pz)
    assert r["C2c"]["decision"] == "drop" and r["C2c"]["failsafe"]
    assert r["C2c"]["t_decision"] - r["t_sep"] >= 0.6 - 1e-9


def test_a7d_unresolved_at_phase_end_is_failsafe_drop():
    t, fz, ap, pz = _release(lambda s: -0.5, n=100)
    r = inj.a7d_offline(t, fz, ap, pz)
    assert r["C2c"]["decision"] == "drop" and r["C2c"]["failsafe"]
    assert r["C2c"]["t_decision"] == r["windows"][-1]["t1"]


def test_a7d_vertical_pads_use_58p5():
    t, fz, ap, pz = _release(lambda s: 0.6, padA_z=0.95, ap_after=58.0)
    r = inj.a7d_offline(t, fz, ap, pz)
    assert r["sep_mm"] == 58.5 and r["t_sep"] is None and r["V0"] is None and r["C2c"] is None


def test_a7d_window_not_closed():
    t, fz, ap, pz = _release(lambda s: 0.6, n=30)
    r = inj.a7d_offline(t, fz, ap, pz)
    assert r["t_sep"] is not None and r["V0"] is None and r["C2c"] is None


def test_window_decision_equals_seq_tour_source():
    c = _ast_consts(SEQ_TOUR)
    ns = {"np": np, "A7D_MIN_N": c["A7D_MIN_N"], "A7D_SLOPE_N_S": c["A7D_SLOPE_N_S"]}
    exec(_func_source(SEQ_TOUR, "a7d_window_decision"), ns)
    rng = np.random.default_rng(45)
    for _ in range(300):
        n = int(rng.integers(1, 40))
        ts = np.sort(rng.uniform(0, 0.15, n))
        fz = rng.normal(rng.uniform(-0.4, 0.4), rng.uniform(0.01, 0.5), n) + rng.uniform(-20, 20) * ts
        assert inj.a7d_window_decision(list(ts), list(fz)) == ns["a7d_window_decision"](list(ts), list(fz))


def test_constants_match_executors():
    c = _ast_consts(SEQ_TOUR)
    assert (c["A7D_WIN_S"], c["A7D_MIN_N"]) == (inj.A7D_WIN_S, inj.A7D_MIN_N)
    assert (c["A7D_SLOPE_N_S"], c["A7D_HORIZON_S"]) == (inj.A7D_SLOPE_N_S, inj.A7D_HORIZON_S)
    assert c["FAULTS"]["TF5"] == "b_receive" and c["SEEDS_OK"] == ((29875, 29899), (28100, 28199))
    sg = _ast_consts(SIGNALS)
    th = sg["THRESHOLDS"][sg["ACTIVE"]]
    assert (th["a7e_sep_ap_mm"], th["a7e_sep_ap_vert_mm"]) == (inj.SEP_AP_MM, inj.SEP_AP_VERT_MM)
    ho = _ast_consts(HANDOFF)
    assert ho["SUPPORT_N"] == inj.SUPPORT_N and ho["F3_GRIP_N"] == inj.B2_GRIP_N
    assert ho["HOLDS"]["c1"] * 1000 == pytest.approx(inj.C0_MAX_SHORT_MM)
    assert "RETURN" in ho and "F2_SHORT_M" in ho and set(inj.HOLDS) == set(ho["HOLDS"])
    assert set(ho["FAULTS"]) >= {"F2", "F3", "F5"}
    assert ho["SEEDS_OK"][0] <= 29810 and ho["SEEDS_OK"][1] >= 29849


def test_executor_entry_signatures():
    def args(path, name):
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            if isinstance(node, ast.FunctionDef) and node.name == name:
                return [a.arg for a in node.args.args]
    assert args(SEQ_TOUR, "run") == ["seed", "hold", "plan_path", "stop_after"]
    assert args(HANDOFF, "run")[:3] == ["seed", "fault", "hold"]
    assert "pad_axis" in _func_source(SEQ_TOUR, "run") and 'fault == "TF5"' in _func_source(SEQ_TOUR, "run")


# ---- bitwise prefix -------------------------------------------------------------------------------------------------
def _rec(n_pre=50, n_post=30):
    phases = ["t0", "H0", "P1_1", "H1_1", "H4_1"]
    tr = np.zeros((n_pre + n_post, 5))
    tr[:, 0] = np.arange(n_pre + n_post) * 0.005
    tr[:n_pre, 1] = 3
    tr[n_pre:, 1] = 4
    tr[:, 2] = np.linspace(0, 1, n_pre + n_post)
    sig = {"H1_1|t": tr[:n_pre, 0].copy(), "H1_1|f": np.ones((n_pre, 3)), "H4_1|t": tr[n_pre:, 0].copy(),
           "H4_1|f": np.ones((n_post, 3)), "tare": np.array([0.1, 0.2, 0.3])}
    return tr, phases, sig


def test_prefix_identical_and_post_cut_ignored():
    tr, ph, sig = _rec()
    ref_tr, ref_ph, ref_sig = _rec()
    ref_tr[60, 2] += 1.0                                          # after the cut
    ref_sig["H4_1|f"] = ref_sig["H4_1|f"] * 2
    r = inj.prefix_bitwise(tr, ph, sig, ref_tr, ref_ph, ref_sig, "H4_1")
    assert r["identical"] and r["trace_rows_compared"] == 50 and r["signal_keys_compared"] == 3


def test_prefix_one_bit_differs():
    tr, ph, sig = _rec()
    ref_tr, ref_ph, ref_sig = _rec()
    ref_tr[7, 2] = np.nextafter(ref_tr[7, 2], 2.0)
    r = inj.prefix_bitwise(tr, ph, sig, ref_tr, ref_ph, ref_sig, "H4_1")
    assert not r["identical"] and r["first_mismatch"]["row"] == 7


def test_prefix_signal_and_tare_differ():
    tr, ph, sig = _rec()
    ref_tr, ref_ph, ref_sig = _rec()
    ref_sig["H1_1|f"] = ref_sig["H1_1|f"].copy()
    ref_sig["H1_1|f"][3, 1] = np.nextafter(1.0, 2.0)
    assert not inj.prefix_bitwise(tr, ph, sig, ref_tr, ref_ph, ref_sig, "H4_1")["identical"]
    ref_tr, ref_ph, ref_sig = _rec()
    ref_sig["tare"] = np.array([0.1, 0.2, 0.30000000000000004])
    r = inj.prefix_bitwise(tr, ph, sig, ref_tr, ref_ph, ref_sig, "H4_1")
    assert not r["identical"] and r["first_mismatch"]["key"] == "tare"


def test_prefix_mode_when_cut_never_reached():
    ref_tr, ref_ph, ref_sig = _rec()
    tr, ph, sig = ref_tr[:40], ref_ph, {"H1_1|t": ref_sig["H1_1|t"][:40], "H1_1|f": ref_sig["H1_1|f"][:40],
                                        "tare": ref_sig["tare"]}
    r = inj.prefix_bitwise(tr, ph + ["P1_2"], sig, ref_tr, ref_ph, ref_sig, "P1_2")
    assert r["identical"] and r["trace_rows_compared"] == 40
    r = inj.prefix_bitwise(ref_tr, ref_ph, ref_sig, tr, ph, sig, "P1_2")      # run longer than the reference
    assert not r["identical"]


def test_prefix_phase_name_mismatch():
    tr, ph, sig = _rec()
    ref_tr, ref_ph, ref_sig = _rec()
    ref_ph = ["t0", "H0", "P1_1", "Z_1", "H4_1"]
    r = inj.prefix_bitwise(tr, ph, sig, ref_tr, ref_ph, ref_sig, "H4_1")
    assert not r["identical"] and r["first_mismatch"]["what"] == "phase names"


def test_prefix_refs_cover_twins():
    t = inj.load_trials()
    for tid in ("A03", "A04", "A05", "A06"):
        ref = inj.prefix_ref(inj.spec_from_trial(t[tid]))
        assert ref is not None and ref[0].is_file() and ref[1].is_file(), tid
    for tid in ("A07", "A12", "C0-8-1"):
        assert inj.prefix_ref(inj.spec_from_trial(t[tid])) is None


# ---- hooks with fake objects (no MuJoCo) ----------------------------------------------------------------------------
class _Obj:
    def __init__(self, **kw):
        self.__dict__.update(kw)


def _fake(phase="t0"):
    mon = _Obj(k=1, every=10, cal={})
    h = _Obj(phase=phase, mon=mon)
    m = _Obj(actuator_forcerange=np.array([[-1.0, 1.0], [-5.0, 5.0]]))
    arm = _Obj(d=_Obj(time=12.5), m=m, gB=1)
    return h, arm


def test_audit_window_and_readonly_skip():
    s = inj.spec_from_trial(inj.load_trials()["A05"])
    a = inj.Audit(s)
    h, arm = _fake()
    a.h = h
    for ph, active in (("Z_5", False), ("P1_5", False), ("H1_5", True), ("H4_5", True), ("H6_5", True),
                       ("TURN_x", False), ("H1_5", False)):
        h.phase = ph
        a.before(arm)
        assert a.active is active, ph
        a.after(arm)                       # mon.k % every != 0: no row, no MuJoCo import
    assert a.rows == [] and a.n_ctrl_steps == 7 and a.closed and a.window_t1 == 12.5


def test_audit_stays_open_through_safe_stop():
    s = inj.spec_from_trial(inj.load_trials()["A05"])
    a = inj.Audit(s)
    h, arm = _fake()
    a.h = h
    for ph in ("H1_5", "H4_5", "BACK_5", "SAFE_STOP"):
        h.phase = ph
        a.before(arm)
        assert a.active
    assert not a.closed


def test_stop_trial_before_step():
    s = inj.spec_from_trial(inj.load_trials()["A05"])
    a = inj.Audit(s, stop_before_phase="P1_5")
    h, arm = _fake("Z_5")
    a.h = h
    a.before(arm)
    h.phase = "P1_5"
    with pytest.raises(inj.StopTrial):
        a.before(arm)
    assert issubclass(inj.StopTrial, BaseException) and not issubclass(inj.StopTrial, Exception)


def test_b2_hook_writes_once_at_p1():
    s = inj.make_spec("B2", 28124, "c1", plan="results/compiled/batch/seq_178012.json", k=1)
    a = inj.Audit(s)
    calls = []

    def set_grip(m, cal, name, F):
        calls.append((name, F))
        m.actuator_forcerange[1] = [-0.8, 0.8]

    a.TA, a.LY = _Obj(TU=_Obj(set_grip=set_grip)), _Obj(calib=lambda: {"c": 1})
    h, arm = _fake("Z_1")
    a.h = h
    a.before(arm)
    assert calls == []
    for _ in range(3):
        h.phase = "P1_1"
        a.before(arm)
    assert calls == [("B_gripper", 10.0)]
    assert a.hook_log["forcerange_before"] == [-5.0, 5.0] and a.hook_log["forcerange_after"] == [-0.8, 0.8]


def test_no_hook_for_other_classes():
    s = inj.spec_from_trial(inj.load_trials()["A05"])
    a = inj.Audit(s)
    a.TA = None                            # would fail if the hook were applied
    h, arm = _fake("P1_5")
    a.h = h
    a.before(arm)
    assert a.hook_log is None


def test_score_trial_no_rows():
    s = inj.spec_from_trial(inj.load_trials()["C0-13-1"])
    r = inj.score_trial(s, np.zeros((0, 10)), [], {}, {})
    assert r["label"]["label"] == "no_release"


def test_stop_and_report_flags():
    s = inj.spec_from_trial(inj.load_trials()["B1-01"])
    score = {"label": {"label": "slip_in_B"}, "detectors": {"C2c_offline": {"outcome": "not scored"}}}
    f = inj.stop_and_report(s, {"audit_violations": ["x"]}, score, {"identical": False}, False)
    assert len(f) == 4
    s2 = inj.spec_from_trial(inj.load_trials()["A05"])
    score = {"label": {"label": "held"}, "detectors": {"C2c_online": {"outcome": "FP"}, "V0_offline":
                                                       {"outcome": "FP"}}, "online_offline_C2c_agree": True}
    assert inj.stop_and_report(s2, {}, score, None, True) == ["C2c false positive (C2c_online)"]


# ---- frozen paths and wrapper rule ----------------------------------------------------------------------------------
def test_new_files_outside_frozen_paths():
    fr = inj.frozen_paths()
    assert "experiments/D28_g4_planner/seq_tour.py" in fr and "experiments/D26_handoff_pilot/handoff.py" in fr
    for f in NEW_FILES:
        assert not inj.under_frozen(f, fr), f
    assert inj.under_frozen("src/rubiknetic/cube_logic/x.py", fr)


def _git(*args):
    env = dict(os.environ)
    return subprocess.run(["git", "--no-optional-locks", "-c", "core.filemode=false", "-c", "safe.directory=*",
                           "-C", str(REPO), *args],
                          capture_output=True, text=True, env=env, timeout=120)


def test_frozen_paths_clean_and_branch_touches_none():
    r = _git("rev-parse", "HEAD")
    if r.returncode != 0:
        pytest.skip("git not available for this tree: " + r.stderr.strip()[:200])
    fr = inj.frozen_paths()
    st = _git("status", "--porcelain", "--", *fr)
    assert st.returncode == 0 and st.stdout.strip() == "", st.stdout
    # The D45 commits themselves (every non-merge commit since aea37cc that touches a D45 file) change no frozen path.
    # A whole-tree diff from aea37cc would also list other merged branches' frozen-path work and the freeze commit
    # itself, so after merging into main it would fail for reasons unrelated to D45.
    cs = _git("log", "--no-merges", "--format=%H", "aea37cc..HEAD", "--",
              "experiments/D45_drop_injection", "tests/test_d45_inject.py")
    if cs.returncode == 0:
        for c in cs.stdout.split():
            d = _git("show", "--name-only", "--format=", c)
            assert d.returncode == 0, d.stderr
            assert [f for f in d.stdout.split() if inj.under_frozen(f, fr)] == [], c


def test_default_output_folder_is_git_ignored():
    r = _git("check-ignore", "-q", "experiments/D45_drop_injection/runs/A03/summary.json")
    if _git("rev-parse", "HEAD").returncode != 0:
        pytest.skip("git not available")
    assert r.returncode == 0


def test_wrapper_sets_only_exposed_options():
    """Static: inject.py assigns on the executor modules only the options their command lines / tests set, plus D41's
    two hooks; module constants go through setattr from spec['module_constants'] (RETURN, F2_SHORT_M)."""
    tree = ast.parse(INJ_PATH.read_text(encoding="utf-8"))
    allowed = {("st", "FAULT"), ("st", "FAULT_OP"), ("st", "SCORED_SEEDS"), ("st", "REZERO"), ("st", "RECENTRE"),
               ("st", "FUSE")}
    seen = set()
    for node in ast.walk(tree):
        tgts = node.targets if isinstance(node, ast.Assign) else []
        for t in tgts:
            for e in (t.elts if isinstance(t, ast.Tuple) else [t]):
                if isinstance(e, ast.Attribute):
                    base = ast.unparse(e.value)
                    if base in ("st", "HO", "TA", "TR", "arm", "arm.d", "arm.m", "d", "m"):
                        seen.add((base, e.attr))
                    if base.startswith("HO.") or base.startswith("TA."):
                        seen.add((base, e.attr))
                if isinstance(e, ast.Subscript):
                    base = ast.unparse(e.value)
                    assert not base.startswith(("d.", "arm.d", "m.", "arm.m")), ast.unparse(e)
    hooks = {("HO.Handoff", "__init__"), ("TA.TwoArm", "ctrl_step")}
    assert seen == allowed | hooks, seen
    consts = {k for c in ("C0", "F", "B1") for k in inj.make_spec(
        c, {"C0": 29820, "F": 29830, "B1": 29810}[c], "c1", short_mm=8.0 if c == "C0" else None)["module_constants"]}
    assert consts == {"RETURN", "F2_SHORT_M"}


def test_writes_go_to_the_output_folder_only():
    tree = ast.parse(INJ_PATH.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and \
                node.func.attr in ("write_text", "write_bytes", "savez_compressed", "savez", "mkdir", "unlink"):
            src = ast.unparse(node)
            assert "out" in src, src
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "open":
            pytest.fail("inject.py must not call open() directly: " + ast.unparse(node))



# ---- stage-0 launcher run_stage0.sh (static checks; it is never run by the tests) -------------------------------------
STAGE0_SH = D45 / "run_stage0.sh"


def _stage0_ids() -> list:
    return [t["id"] for t in json.loads((D45 / "trials_proposed.json").read_text(encoding="utf-8")) if t["stage"] == 0]


def test_stage0_launcher_parses():
    r = subprocess.run(["bash", "-n", str(STAGE0_SH)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr


def test_stage0_launcher_trials_match_the_list_and_readme():
    text = STAGE0_SH.read_text(encoding="utf-8")
    trials = next(x for x in text.splitlines() if x.startswith("TRIALS=")).split('"')[1].split()
    assert trials == _stage0_ids() and len(trials) == 20
    assert 'PREFIX=A05' in text
    spec = inj.spec_from_trial(inj.load_trials()["A05"])
    assert inj.prefix_ref(spec) is not None
    readme = (D45 / "README.md").read_text(encoding="utf-8")
    loops = [x for x in readme.splitlines() if x.startswith("for t in ")]
    assert loops and loops[0].split(";")[0].split()[3:] == trials           # the dry-run loop lists all 20
    for t in trials:
        assert inj.seed_refusal(inj.spec_from_trial(inj.load_trials()[t])["executor"],
                                inj.load_trials()[t]["args"]["seed"]) is None


def test_stage0_launcher_logs_stops_and_refuses():
    text = STAGE0_SH.read_text(encoding="utf-8")
    assert text.count(". tools/run_logged.sh") == 1 and 'run_logged "$L/$id.log" $P -B -u $D/inject.py "$@"' in text
    assert "| tee" not in text.replace('| tee -a "$L/$id.log"', "").replace('| tee -a "$L/HEAD_at_launch.txt"', "") \
        .replace('| tee "$L/STAGE0_DONE"', "")                            # no command output piped into tee
    one = text[text.index("one() {"):text.index("# ---- the clean prefix check")]
    assert 'if [ "$RC" != 0 ]; then' in one and "exit 1" in one and "exit 130" in one
    pre = text[text.index("# ---- pre-flight"):text.index("one() {")]
    assert "--approval) APPROVAL=$2" in text
    for need in ("$APPROVAL", "DECISION_LOG.md", "pilot_r2/logs/PILOT_DONE", "--dry-run", "status --porcelain",
                 "inject\\.py"):
        assert need in pre, need
    assert pre.index("--dry-run") < text.index("one \"${PREFIX}_prefix\"")   # dry-runs before any simulation
    assert "cd /mnt/c/dev/Rubiknetic ||" in text and "OMP_NUM_THREADS=1" in text

def test_no_mujoco_loaded_by_this_module():
    if _MUJOCO_BEFORE:
        pytest.skip("mujoco was loaded before this module (another test in the same process)")
    assert "mujoco" not in sys.modules


# ---- P-290: stage 0 flies without aiming and without the question to B's fingers; the start needs a row of its own --------
def test_stage0_switches_off_what_seq_tour_has_gained():
    src = (REPO / "experiments/D28_g4_planner/seq_tour.py").read_text(encoding="utf-8")
    top = {n.targets[0].id: n.value.value for n in ast.parse(src).body
           if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and isinstance(n.value, ast.Constant)}
    assert inj.ROBOT_SWITCHES == {"AIM": False, "A7D_FINGERS": False}
    assert all(top[n] is True for n in inj.ROBOT_SWITCHES)                      # on in the robot, so they must be set
    run = src[src.index("def run("):]
    assert "if AIM:" in run and "if A7D_FINGERS:" in run                        # read when a tour starts, not at import


def test_run_trial_sets_the_switches_before_the_tour(monkeypatch, tmp_path):
    import types
    seen = {}
    class Stop(BaseException):
        pass
    def run(*a):
        seen.update({n: getattr(st, n) for n in inj.ROBOT_SWITCHES})
        raise Stop
    tr = types.SimpleNamespace(MagnetSystem=types.SimpleNamespace(uninstall=lambda: None))
    st = types.SimpleNamespace(HO=types.SimpleNamespace(LY=None), TA=None, TR=tr, run=run, AIM=True, A7D_FINGERS=True)
    monkeypatch.setattr(inj, "_import", lambda name, folder: st)
    monkeypatch.setattr(inj, "install_hooks", lambda *a: {})
    spec = inj.spec_from_trial(inj.load_trials()["A07"])
    with pytest.raises(Stop):
        inj.run_trial(spec, tmp_path, {"plan_path": "x"})
    assert seen == {"AIM": False, "A7D_FINGERS": False}
    del st.AIM
    with pytest.raises(inj.Refusal, match="no switch AIM"):
        inj.run_trial(spec, tmp_path, {"plan_path": "x"})


@pytest.mark.parametrize("row,ok", [
    ("| P-900 | **D45 stage 0 may be started.** x | APPROVED by the user 2026-12-30 |", True),
    ("| P-900 | the drop test D45 is prepared, no start | APPROVED by the user 2026-12-29 (order and preparation only) |", False),
    ("| P-900 | D45 stage 0 may be started | PROPOSAL |", False),
    ("| P-901 | D45 stage 0 may be started | APPROVED by the user 2026-12-30 |", False)])
def test_launcher_starts_only_on_a_row_that_allows_the_start(row, ok, tmp_path):
    sh = (REPO / "experiments/D45_drop_injection/run_stage0.sh").read_text(encoding="utf-8")
    i = sh.index('grep -E "^\\| $APPROVAL')
    cmd = sh[i:sh.index("\\\n", i)]
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/DECISION_LOG.md").write_text("| P-899 | D45 | x |\n" + row + "\n", encoding="utf-8")
    assert (subprocess.run(["bash", "-c", "APPROVAL=P-900; " + cmd], cwd=tmp_path).returncode == 0) is ok


def test_no_row_so_far_allows_a_start_by_accident():
    log = (REPO / "docs/DECISION_LOG.md").read_text(encoding="utf-8").splitlines()
    for r in ("P-201", "P-290"):
        row = next(x for x in log if x.startswith(f"| {r} |"))
        assert "D45" in row and "D45 stage 0 may be started" not in row
