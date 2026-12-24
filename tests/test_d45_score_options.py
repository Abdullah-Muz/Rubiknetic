"""Tests of experiments/D45_drop_injection/score_options.py (UNSCORED offline scorer): made-up signals and made-up trial
folders, plus the six drops recorded before D45, where the scorer must give the table of RELEASE_CHECK_RISK_2026-12-24.md
section 3. Pure Python; MuJoCo is never imported; no D45 result is read (none existed when this was written)."""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
D45 = REPO / "experiments" / "D45_drop_injection"
PATH = D45 / "score_options.py"
_spec = importlib.util.spec_from_file_location("d45_score_options", PATH)
so = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(so)
inj = so.inj
O = so.OPTIONS
DT = 0.005


def sig(load, n=400, sep_at=100, ap_b=55.2, rate=2.0):
    """times, load(t from the separation), A aperture passing 57.0 mm at sample sep_at and opening at `rate` mm/s, B aperture"""
    t = 10.0 + DT * np.arange(n)
    x = t - t[sep_at]
    return t, np.array([load(v) for v in x], float), 57.0 + 1e-6 + rate * x, np.full(n, float(ap_b)), np.zeros(n)


# ---- the check -----------------------------------------------------------------------------------------------------------
def test_present_rule_equals_injects_copy_of_seq_tour():
    rng = np.random.default_rng(0)
    seen = set()
    for _ in range(300):
        a, b, c = rng.uniform(-0.6, 0.9), rng.uniform(-6, 8), rng.uniform(56.0, 57.4)
        t, f, ap, apb, pz = sig(lambda x: a + b * max(x, 0), n=int(rng.integers(105, 400)))
        f, ap, pz = f + rng.normal(0, 0.1, len(f)), ap - 57.0 + c, np.full(len(f), float(rng.integers(0, 2)))
        d, e = so.decide(t, f, ap, apb, pz, O["a"]), inj.a7d_offline(t, f, ap, pz)["C2c"]
        assert (d["decision"], d["t_decision"], d["failsafe"]) == ((None, None, False) if e is None else (e["decision"], e["t_decision"], e["failsafe"]))
        seen.add((d["decision"], len(d["windows"])))
    assert {("ok", 1), ("drop", 1), ("ok", 2), (None, 0)} <= seen


def test_options_on_a_flat_empty_load():
    s = sig(lambda x: 0.0, ap_b=86.8)
    t0 = s[0][100]
    want = {"a": 0.15, "b2.0": 0.15, "b1.5": 0.15, "b1.0": 0.15, "d": 0.30, "e": 0.15}
    for k, w in want.items():
        d = so.decide(*s, O[k])
        assert d["decision"] == "drop" and d["t_decision"] == pytest.approx(t0 + w)
    d = so.decide(*s, O["c1"])                                                       # 58.5 mm is reached 0.75 s later
    assert d["decision"] == "drop" and d["t_decision"] == pytest.approx(t0 + 0.90, abs=0.006)


def test_option_e_looks_again_only_inside_the_band_and_ends_at_the_horizon():
    t0 = 10.5
    inside = so.decide(*sig(lambda x: 0.0, ap_b=55.2), O["e"])
    assert inside["decision"] == "drop" and inside["failsafe"] and inside["t_decision"] == pytest.approx(t0 + 0.6)
    assert so.decide(*sig(lambda x: 0.0, ap_b=56.19), O["e"])["t_decision"] == pytest.approx(t0 + 0.15)
    late = so.decide(*sig(lambda x: 0.0 if x < 0.3 else 0.8, ap_b=55.2), O["e"])
    assert late["decision"] == "ok" and len(late["windows"]) == 3


def test_slope_limits_separate_a_slow_rise():
    s = sig(lambda x: -0.10 + 1.2 * x)                                              # first window mean about -0.01 N, slope 1.2
    assert [so.decide(*s, O[k])["decision"] for k in ("a", "b2.0", "b1.5")] == ["drop"] * 3
    assert so.decide(*s, O["b1.0"])["decision"] == "ok"


def test_end_of_phase_and_missing_separation():
    t, f, ap, apb, pz = sig(lambda x: -1.0, n=150)
    d = so.decide(t, f, ap, apb, pz, O["a"])
    assert d["decision"] == "drop" and d["failsafe"] and len(d["windows"]) == 1
    assert so.decide(t, f, np.full(150, 56.0), apb, pz, O["a"])["decision"] is None
    assert so.decide([], [], [], [], [0.0], O["a"])["decision"] is None


def test_the_options_are_the_fixed_list():
    assert {k: {x: y for x, y in v.items() if x != "name"} for k, v in O.items()} == {
        "a": {}, "b2.0": {"S": 2.0}, "b1.5": {"S": 1.5}, "b1.0": {"S": 1.0}, "c1": {"sep": 58.5}, "d": {"flats": 2}, "e": {"apb": True}}


# ---- watch, last contact, noise -------------------------------------------------------------------------------------------
def test_watch():
    t = 5 + DT * np.arange(400)
    assert so.watch(t, np.full(400, 0.5), t[0]) is None
    f = np.where(t < t[200], 0.5, 0.0)
    w = so.watch(t, f, t[0])
    assert t[200] < w < t[200] + 0.15
    assert so.watch(t, np.zeros(400), t[50]) == pytest.approx(t[50] + 0.15)


def test_last_contact_equals_the_criterion_function():
    src = (REPO / "experiments/E9_scored_g4/criteria.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    fn = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "tf5_last_contact_t"]
    ns = {"TRACE_T_COL": 0, "TRACE_TIP_FORCE_COLS": (3, 4, 5, 6), "TF5_CONTACT_N": 0.05, "TF5_CONTACT_GONE_S": 0.1, "TIME_EPS_S": 1e-9}
    for n in tree.body:                                                             # the copies above equal criteria.py
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) in ns:
            assert ast.literal_eval(n.value) == ns[n.targets[0].id]
    exec(compile(ast.Module(body=fn, type_ignores=[]), "criteria", "exec"), {**ns, "__builtins__": __builtins__}, ns)
    rng = np.random.default_rng(1)
    for _ in range(40):
        tr = np.zeros((300, 7))
        tr[:, 0] = DT * np.arange(300)
        tr[:, 3:] = (rng.random((300, 4)) < rng.uniform(0, 0.05)) * 0.3
        for t0 in (0.0, 0.4, 1.45):
            assert so.last_contact(tr[:, 0], tr[:, 3:7], t0) == ns["tf5_last_contact_t"](tr, t0)


@pytest.mark.parametrize("key", list(O))
def test_exact_chances_agree_with_drawn_noise(key):
    rng = np.random.default_rng(2)
    s = sig(lambda x: 0.05 + 2.4 * x - 3.0 * max(x, 0) ** 2, ap_b=55.2 if key != "d" else 86.8)
    q = so.redraw(*s, O[key])
    assert q["ok"] + sum(p for _, p in q["stop"]) == pytest.approx(1.0, abs=1e-9)
    n = 1500
    ok = sum(so.decide(s[0], s[1] + rng.normal(0, 0.1, len(s[0])) - rng.normal(0, 0.1 / math.sqrt(60)), *s[2:], O[key])["decision"] == "ok" for _ in range(n))
    assert abs(ok / n - q["ok"]) < 4 * math.sqrt(max(q["ok"] * (1 - q["ok"]), 1e-3) / n)


# ---- the recorded drops -----------------------------------------------------------------------------------------------------
# RELEASE_CHECK_RISK_2026-12-24.md section 3 (options.py): miss chance and late chance, order 29887 29873 29874 28134 28143 28144
MISS = {"a": (5.6e-7, 5.6e-7, 5.4e-7, 3.8e-7, 1.0, 3.1e-7), "b1.0": (5.6e-7, 5.6e-7, 5.5e-7, 3.9e-7, 1.0, 3.2e-7), "b1.5": (5.6e-7, 5.6e-7, 5.4e-7, 3.8e-7, 1.0, 3.1e-7),
        "b2.0": (5.6e-7, 5.6e-7, 5.4e-7, 3.8e-7, 1.0, 3.1e-7), "c1": (4.0e-7, 4.1e-7, 4.1e-7, 3.8e-7, 1.0, 4.3e-7), "d": (1.3e-6, 1.3e-6, 1.4e-6, 1.0e-6, 1.0, 9.1e-7),
        "e": (5.6e-7, 5.6e-7, 5.4e-7, 3.8e-7, 1.0, 3.1e-7)}
LATE = {"a": (0, 0, 0, 0), "b1.0": (0, .011, .011, 0), "b1.5": (0, 0, 0, 0), "b2.0": (0, 0, 0, 0), "c1": (1, 1, 1, 1), "d": (0, 1, 1, 0), "e": (0, 0, 0, 0)}
# time of the first possible stop after the last contact; the report counted from the last sample WITH contact, 5 ms earlier
FIRST = {"a": (.025, .100, .080, -.045), "c1": (.760, .845, .830, .705)}


@pytest.fixture(scope="module")
def recorded():
    return {t: so.score(so.load_recorded(t, REPO / "experiments")) for t in so.RECORDED}


def test_recorded_drops_reproduce_the_table(recorded):
    ids = list(so.RECORDED)
    assert ids == ["29887", "29873", "29874", "28134", "28143", "28144"]
    for k in O:
        for t, m in zip(ids, MISS[k]):
            e = recorded[t]["options"][k]
            assert e["chance_ok"] == pytest.approx(m, rel=0.09, abs=1e-12)
            assert (e["decision"] == "ok") == (t == "28143")
        for t, p in zip(("29887", "29873", "29874", "28144"), LATE[k]):
            assert recorded[t]["options"][k]["chance_late"] == pytest.approx(p, abs=0.0006)
        for t, x in zip(("29887", "29873", "29874", "28144"), FIRST.get(k, ())):
            assert recorded[t]["options"][k]["first_decision_after_last_contact_s"] == pytest.approx(x - 0.005, abs=1e-6)


def test_recorded_drops_labels_watch_and_known_latencies(recorded):
    assert all(r["loss"] and not r["B_held_throughout"] and not r["B_was_closed"] for r in recorded.values())
    assert [r["label_D45"] for r in recorded.values()] == ["unclassified", "dropped", "unclassified", "dropped", "partial_load", "unclassified"]
    log = json.loads((REPO / "experiments" / so.RECORDED["28143"]).read_text(encoding="utf-8"))["A7d_log"]
    w = [a for a in log if a.get("mode") == "watch"][-1]
    assert recorded["28143"]["options"]["a"]["watch_t"] == pytest.approx(w["t_decision"], abs=1e-9)
    assert [recorded[t]["first_stop"][0] for t in ("28134", "28143", "28144")] == ["check", "watch", "check"]
    x = {t: recorded[t]["first_stop"][1] - recorded[t]["t_last_contact"] for t in ("28134", "28143", "28144")}
    assert x == pytest.approx({"28134": -1.745, "28143": 0.04, "28144": -0.05}, abs=1e-6)          # P-185 (2) as recorded


# ---- made-up trial folders ---------------------------------------------------------------------------------------------------
def fake(kind: str, tid="A07", cls="AD", hold="c1", k=1, watch_phase=True):
    """Arrays of one made-up trial. held; clear (B open, falls at the separation); late (A keeps touching nothing, load
    stays 0.5 N for 0.5 s after the last contact); rest (on B's finger, slides off 2 s later); closed (B closed, lost)."""
    rel, close = (f"H4_{k}", f"H2_{k}") if cls == "AD" else ("H4", "H2")
    t = 20 + DT * np.arange(1400)
    names = ["t0", "H0", f"H1_{k}", rel, close]
    ph = np.where(t < 20.5, 1, np.where(t < 21.0, 2, np.where(t < 24.9, 3, 4)))
    ts = 22.0                                                                        # separation; A leaves the cube here
    z, tips, load, apb = np.full(len(t), 300.0), np.zeros((len(t), 4)), np.full(len(t), 0.0), np.full(len(t), 86.8)
    A = t < ts
    tips[A, :2] = 20.0
    if kind == "held":
        tips[:, 2:], load[~A], apb[:] = 20.0, 0.88, 55.2
    elif kind in ("clear", "ok_clear"):
        z[~A] = np.maximum(300 - 4905 * (t[~A] - ts) ** 2, 30)
        load[~A] = 0.5 if kind == "ok_clear" else 0.0
    elif kind == "late":
        z[~A] = np.maximum(300 - 4905 * (t[~A] - ts) ** 2, 30)
        load[(~A) & (t < ts + 0.18)] = -1.0
    elif kind in ("rest", "rest_forever"):
        off = ts + (2.0 if kind == "rest" else 99)
        z[~A] = 280.0
        r = (~A) & (t < off)
        tips[r, 2], load[r] = 0.6, 0.6
        z[t >= off] = np.maximum(280 - 4905 * (t[t >= off] - off) ** 2, 30)
    elif kind == "closed":
        lose = ts + 0.05
        tips[t < lose, 2:], apb[:] = 20.0, 55.2
        z[t >= lose] = np.maximum(300 - 4905 * (t[t >= lose] - lose) ** 2, 30)
    tr = np.zeros((len(t), 28))
    tr[:, 0], tr[:, 1], tr[:, 3:7], tr[:, 13], tr[:, 16] = t, ph, tips, z, 7.0 + load
    s = {"tare": np.array([0.0, 0.0, 7.0])}
    for i, n in enumerate(names):
        m = ph == i
        if i and m.any() and (n != close or watch_phase):
            f = np.zeros((int(m.sum()), 3))
            f[:, 2] = 7.0 + load[m]
            s.update({f"{n}|t": t[m], f"{n}|f": f, f"{n}|apA": np.where(t[m] < ts - 1e-9, 56.0, 57.0 + 1e-6 + 2.0 * (t[m] - ts)), f"{n}|apB": apb[m], f"{n}|padA_z": np.zeros(int(m.sum()))})
    rec = {"phases": {n: {} for n in names[1:]}, "fault": {"id": "TF5", "op": 2} if cls == "AD" else "F2", "first_unsupported_t": None if kind == "held" else ts, "safe_stop": None, "online_decisions": []}
    spec = {"id": tid, "class": cls, "hold": hold, "k": k, "phases": {"release": rel, "h3": "H3", "window_start": f"H1_{k}", "handoff_end": None}}
    return spec, rec, tr, np.array(names), s


def write_run(root: Path, *a, **kw) -> Path:
    spec, rec, tr, names, s = fake(*a, **kw)
    d = root / spec["id"]
    d.mkdir(parents=True)
    tag = f"28100_{spec['id']}"
    cs = inj.col_slices()
    au = np.zeros((len(tr), max(b for _, b in cs.values())))
    au[:, cs["t"][0]] = tr[:, 0]
    au[:, cs["phase_idx"][0]] = tr[:, 1]
    au[:, slice(*cs["tip_fn"])] = tr[:, 3:7]
    au[:, cs["core_world"][0] + 2] = tr[:, 13] * 1e-3
    au[:, slice(*cs["core_R_B"])] = np.eye(3).ravel()
    np.savez(d / f"trace_{tag}.npz", tr=tr, phases=names)
    np.savez(d / f"signals_{tag}.npz", **s)
    np.savez(d / "audit.npz", rows=au, phase_names=names)
    (d / f"tour_{tag}.json").write_text(json.dumps(rec), encoding="utf-8")
    lab = inj.score_trial(spec, au, list(names), s, rec)["label"]
    (d / "summary.json").write_text(json.dumps({"spec": spec, "score": {"label": lab}, "stop_and_report": []}), encoding="utf-8")
    return d


def one(tmp_path, *a, **kw):
    return so.score(so.load_run(write_run(tmp_path, *a, **kw)))


def test_held_trial(tmp_path):
    r = one(tmp_path, "held", tid="C0-8-1", cls="C0")
    assert (r["label"], r["loss"], r["B_held_throughout"], r["label_agrees"]) == ("held", False, True, True)
    assert all(e["decision"] == "ok" for e in r["options"].values()) and r["stops"] == []


def test_clear_drop_is_stopped_in_time_and_patient_forms_are_later(tmp_path):
    r = one(tmp_path, "clear")
    assert r["loss"] and r["present"] == "in time" and r["first_stop"][0] == "check"
    x = {k: e["after_last_contact_s"] for k, e in r["options"].items()}
    assert x["a"] == pytest.approx(0.15) and x["d"] == pytest.approx(0.30) and x["c1"] == pytest.approx(0.90, abs=0.006)


def test_resting_cube_is_passed_by_the_check_and_found_by_the_watch(tmp_path):
    r = one(tmp_path, "rest")
    assert r["label"] == "partial_load" and all(e["decision"] == "ok" for e in r["options"].values())
    assert r["first_stop"][0] == "watch" and r["present"] == "in time"
    q = one(tmp_path, "rest_forever", tid="A08")
    assert q["present"] == "not stopped" and q["first_stop"] is None


def test_brushing_drop_needs_the_height_rule(recorded):
    t = DT * np.arange(400)
    tr = np.zeros((400, 14))
    tr[:, 0] = t
    tr[:, 13] = np.maximum(300 - np.where(t > 0.5, 4905 * (t - 0.5) ** 2, 0), 270)   # lands 30 mm lower, as on the stand
    tr[t <= 0.5, 3:5] = 20.0
    tr[np.argmin(abs(t - 0.58)), 3] = 0.8                                            # a last brush, 31 mm fallen
    args = (t, tr[:, 3:7], tr[:, 13] * 1e-3, np.zeros((400, 3)), np.repeat(np.eye(3)[None], 400, 0), 0.0)
    assert inj.label_release(*args)["label"] == "unclassified"
    assert so.height_rule(tr, 0.0)["label"] == "dropped"
    tr[:, 13], tr[:, 5:7] = 300.0, 20.0
    assert so.height_rule(tr, 0.0) is None


# ---- readings ------------------------------------------------------------------------------------------------------------------
def rows(tmp_path, kinds):
    return [one(tmp_path, k, tid=f"X{i:02d}", hold=h, cls=c) for i, (k, h, c) in enumerate(kinds)]


def test_reading_adequate_needs_five_one_layer_drops(tmp_path):
    r = rows(tmp_path, [("clear", "c1", "AD")] * 4 + [("clear", "straddle", "AD")])
    assert so.reading(r)["present_rule"].startswith("SAYS NOTHING")
    r = rows(tmp_path / "b", [("clear", "c1", "AD")] * 4 + [("rest", "c1", "AD")])
    q = so.reading(r)
    assert q["present_rule"] == "ADEQUATE FOR THE DROPS SEEN" and q["detection_lower_bound_c1"] == pytest.approx(0.549, abs=1e-3)
    assert q["drops_past_the_first_look_AD"] == ["X04"] and not q["separate_rule_needed"]


@pytest.mark.parametrize("kind,want", [("rest_forever", "UNSAFE"), ("ok_clear", "UNSAFE"), ("late", "TOO SLOW")])
def test_one_bad_trial_decides(tmp_path, kind, want):
    q = so.reading(rows(tmp_path, [("clear", "c1", "AD")] * 5 + [(kind, "c1", "AD")]))
    assert q["present_rule"] == want and (q["unsafe_trials"] or q["late_trials"]) == ["X05"]


def test_reading_separate_rule_from_four_past_the_check(tmp_path):
    assert so.reading(rows(tmp_path, [("rest", "c1", "AD")] * 4))["separate_rule_needed"]
    assert not so.reading(rows(tmp_path / "b", [("rest", "c1", "AD")] * 3))["separate_rule_needed"]


def test_reading_choice_B_and_C(tmp_path):
    q = so.reading(rows(tmp_path, [("clear", "c1", "AD")] * 5))
    assert {k: v["reading"] for k, v in q["choice_B"].items()} == {"b2.0": "NOT BLOCKED BY D45", "b1.5": "NOT BLOCKED BY D45", "b1.0": "NOT BLOCKED BY D45", "c1": "BLOCKED", "d": "BLOCKED", "e": "NOT BLOCKED BY D45"}
    assert q["choice_C"]["reading"] == "SAYS NOTHING"
    q = so.reading(rows(tmp_path / "b", [("closed", "c1", "C0")]))
    assert q["choice_C"] == {"drops_with_B_closed": ["X00"], "drops_that_pass_the_B_held_test": [], "reading": "TEST HELD ON THESE"}
    assert q["choice_B"]["e"]["reading"] == "BLOCKED"                                   # B in its band: (e) waits to 0.6 s
    assert so.reading(rows(tmp_path / "c", [("held", "c1", "C0")]))["present_rule"].startswith("SAYS NOTHING")


def test_choice_C_test_that_a_drop_passes_is_reported():
    r = {"id": "Y", "loss": True, "label": "dropped", "hold": "c1", "class": "C0", "present": "in time", "t_last_contact": None, "B_was_closed": True, "B_held_throughout": True,
         "options": {k: {"decision": "drop", "after_last_contact_s": 0.1} for k in O}}
    assert so.reading([r])["choice_C"]["reading"] == "TEST FAILS"


# ---- command line, read-only, separation from the gate code ---------------------------------------------------------------------
def tree_hash(d: Path):
    return {str(p.relative_to(d)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(d.rglob("*")) if p.is_file()}


def test_command_line_reads_only_and_refuses(tmp_path, capsys):
    runs = tmp_path / "runs"
    write_run(runs, "clear", tid="A07")
    (runs / "A08").mkdir()                                                             # an unfinished trial is named, not scored
    before = tree_hash(runs)
    out = tmp_path / "o.json"
    assert so.main(["--runs", str(runs), "--json", str(out)]) == 0
    text = capsys.readouterr().out
    assert "cannot measure how often a clean tour is stopped by mistake" in text and "['A08']" in text
    assert json.loads(out.read_text())["skipped_folders"] == ["A08"] and tree_hash(runs) == before
    assert so.main(["--runs", str(runs), "--json", str(out)]) == 2
    assert so.main(["--runs", str(runs), "--json", str(runs / "x.json")]) == 2 and tree_hash(runs) == before
    assert so.main(["--runs", str(tmp_path / "nothing")]) == 2


def test_no_mujoco_no_gate_code_no_frozen_path():
    code = f"import sys; sys.modules['mujoco'] = None; import runpy; runpy.run_path({str(PATH)!r}, run_name='x'); print(sorted(m for m in sys.modules if m in ('seq_tour', 'criteria', 'handoff', 'verdict')))"
    p = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, timeout=100)
    assert p.returncode == 0 and p.stdout.strip() == "[]", p.stderr
    frozen = inj.frozen_paths()
    for f in ("score_options.py", "STAGE0_READINGS_BEFORE_RUN.md"):
        assert not inj.under_frozen(f"experiments/D45_drop_injection/{f}", frozen)
    assert not inj.under_frozen("tests/test_d45_score_options.py", frozen)


def test_the_page_and_the_code_use_the_same_numbers():
    page = (D45 / "STAGE0_READINGS_BEFORE_RUN.md").read_text(encoding="utf-8")
    src = PATH.read_text(encoding="utf-8")
    for r in ("R1", "R2", "R3", "R4", "R5", "R6", "R7"):
        assert f"**{r}**" in page and f"# {r}" in src, r
    assert so.LIMIT_S == 0.2 and so.MIN_LOSSES == 5 and so.MANY_PAST == 4
    assert "cannot measure" in " ".join(page.split("\n")[:8])
