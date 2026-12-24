"""Tests of experiments/D45_drop_injection/score_options.py (UNSCORED offline scorer): made-up signals and made-up trial
folders, plus the six drops recorded before D45, where the scorer must give the table of RELEASE_CHECK_RISK_2026-12-24.md
section 3. Pure Python; MuJoCo is never imported; no D45 result is read (none existed when this was written)."""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import itertools
import json
import math
import re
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
    assert all(r["loss"] and not r["B_held_evidence"] and not r["B_was_closed"] for r in recorded.values())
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


def write_run(root: Path, *a, shift_mm=0.0, summary=None, **kw) -> Path:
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
    au[tr[:, 0] > 23.0, cs["core_p_B"][0]] = shift_mm * 1e-3                        # the cube moves in B's grip
    np.savez(d / f"trace_{tag}.npz", tr=tr, phases=names)
    np.savez(d / f"signals_{tag}.npz", **s)
    np.savez(d / "audit.npz", rows=au, phase_names=names)
    (d / f"tour_{tag}.json").write_text(json.dumps(rec), encoding="utf-8")
    lab = inj.score_trial(spec, au, list(names), s, rec)["label"]
    (d / "summary.json").write_text(json.dumps({"spec": spec, "score": {"label": lab}, "stop_and_report": [], **(summary or {})}), encoding="utf-8")
    return d


def one(tmp_path, *a, **kw):
    return so.score(so.load_run(write_run(tmp_path, *a, **kw)))


def approved(rows, **kw):
    return so.reading(rows, **kw)["approved_labels"]


def test_held_trial(tmp_path):
    r = one(tmp_path, "held", tid="C0-8-1", cls="C0")
    assert (r["label"], r["label_D45"], r["loss"], r["B_held_evidence"], r["broke"], r["counts_as_D45"]) == ("held", "held", False, True, [], "HELD, PASSED")
    assert all(e["decision"] == "ok" for e in r["options"].values()) and r["stops"] == []


def test_clear_drop_is_stopped_in_time_and_patient_forms_are_later(tmp_path):
    r = one(tmp_path, "clear")
    assert r["loss"] and r["present_D45"] == "in time" and r["first_stop"][0] == "check" and r["came_to_rest"] is False
    x = {k: e["after_last_contact_s"] for k, e in r["options"].items()}
    assert x["a"] == pytest.approx(0.15) and x["d"] == pytest.approx(0.30) and x["c1"] == pytest.approx(0.90, abs=0.006)


def test_resting_cube_is_passed_by_the_check_and_found_by_the_watch(tmp_path):
    r = one(tmp_path, "rest")
    assert r["label_D45"] == "partial_load" and r["came_to_rest"] and all(e["decision"] == "ok" for e in r["options"].values())
    assert r["first_stop"][0] == "watch" and r["present_D45"] == "in time"
    q = one(tmp_path, "rest_forever", tid="A08")
    assert q["present_D45"] == "not stopped" and q["first_stop"] is None


def test_brushing_drop_needs_the_height_rule():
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


@pytest.mark.parametrize("gap,want", [(9, True), (18, True), (19, False), (40, False)])
def test_trembling_contact_counts_as_one_contact_below_a_tenth_of_a_second(gap, want):
    t = DT * np.arange(400)
    tips = np.zeros((400, 4))
    for i in range(8):
        a = i * (10 + gap)                                                          # touches of 0.045 s, breaks of (gap + 1) samples
        tips[a:a + 10, 2] = 0.5
    assert so.came_to_rest(t, tips, 0.0) is want


def test_patient_forms_pass_whatever_the_present_rule_passes():
    """T2 and T3 say that (b), (d) and (e) do not help where the present rule says "ok": same answer at the same time."""
    rng = np.random.default_rng(5)
    n = 0
    for _ in range(400):
        a, b = rng.uniform(-0.6, 0.6), rng.uniform(-2, 8)
        t, f, ap, apb, pz = sig(lambda x: a + b * max(x, 0))
        f = f + rng.normal(0, 0.1, len(f))
        p = so.decide(t, f, ap, apb, pz, O["a"])
        if p["decision"] == "ok":
            n += len(p["windows"]) > 1
            assert all(so.decide(t, f, ap, apb, pz, O[k])["t_decision"] == p["t_decision"] and so.decide(t, f, ap, apb, pz, O[k])["decision"] == "ok" for k in ("b2.0", "b1.5", "b1.0", "d", "e"))
    assert n > 30


# ---- readings ------------------------------------------------------------------------------------------------------------------
def rows(tmp_path, kinds):
    return [one(tmp_path, k, tid=f"X{i:02d}", hold=h, cls=c) for i, (k, h, c) in enumerate(kinds)]


def test_reading_adequate_needs_five_one_layer_drops(tmp_path):
    q = approved(rows(tmp_path, [("clear", "c1", "AD")] * 4 + [("clear", "straddle", "AD")]))
    assert q["present_rule_AD"]["reading"].startswith("SAYS NOTHING") and q["two_layer_beside"] == {"X04": "IN TIME"}
    r = rows(tmp_path / "b", [("clear", "c1", "AD")] * 4 + [("rest", "c1", "AD")])
    q = approved(r)
    assert q["present_rule_AD"]["reading"] == "ADEQUATE FOR THE DROPS SEEN" and q["present_rule_AD"]["caught_at_least_95"] == pytest.approx(0.549, abs=1e-3)
    assert q["needs_the_watch"] == {"reading": "NO SIGN", "passed_by_the_check": ["X04"], "drops": 5}
    q = approved(r, ended=False)                                                       # L4: a series broken off after a good row
    assert q["present_rule_AD"]["reading"] == "SAYS NOTHING (series not ended)" and q["needs_the_watch"]["reading"] == "SAYS NOTHING (series not ended)"


@pytest.mark.parametrize("kind,want", [("rest_forever", "UNSAFE"), ("ok_clear", "UNSAFE"), ("late", "TOO SLOW")])
def test_one_bad_trial_decides_for_its_kind(tmp_path, kind, want):
    r = rows(tmp_path, [("clear", "c1", "AD")] * 5 + [(kind, "c1", "C0" if kind == "ok_clear" else "AD")])
    q = approved(r, ended=False)                                                       # a bad reading does not wait for the end
    k = "C0" if kind == "ok_clear" else "AD"
    assert q[f"present_rule_{k}"]["reading"] == want and "X05" in sum(q[f"present_rule_{k}"]["trials"].values(), [])


def test_reading_needs_the_watch(tmp_path):
    r = rows(tmp_path, [("rest", "c1", "AD")] * 2 + [("clear", "c1", "AD")] * 3)
    assert approved(r)["needs_the_watch"]["reading"] == "NEEDS THE WATCH"
    assert approved(r[:2])["needs_the_watch"]["reading"] == "SAYS NOTHING (fewer than 4 drops)"


def test_reading_B_can_block_but_never_choose(tmp_path):
    q = approved(rows(tmp_path, [("clear", "c1", "AD")] * 5))
    assert {k: v["reading"] for k, v in q["choice_B_AD"].items()} == {"b": "SAYS NOTHING", "c1": "BLOCKED", "d": "BLOCKED", "e": "SAYS NOTHING"}
    assert {x[1] for x in so.TABLES["T4"]["rows"]} == {"BLOCKED", "SAYS NOTHING"} and so.FORMS["b"] == ("b2.0", "b1.5", "b1.0")
    q = approved(rows(tmp_path / "b", [("closed", "c1", "C0")]))
    assert q["choice_B_C0"]["e"]["reading"] == "BLOCKED"                                # B in its band: (e) waits to 0.6 s


def test_prefix_of_another_run_silences_the_series(tmp_path):
    q = so.reading(rows(tmp_path, [("rest_forever", "c1", "AD")]), first_run_identical=False)
    assert q["counts"] == "nothing" and "approved_labels" not in q


# ---- page and scorer: every combination, one reading, the same on both sides ------------------------------------------------------
PAGE = D45 / "STAGE0_READINGS_BEFORE_RUN.md"


def page_tables() -> dict:
    """The tables read back from the page's text alone: {T1: ([condition names], [(conditions, reading)])}."""
    text = PAGE.read_text(encoding="utf-8").split("tables of score_options.py: start -->\n")[1].split("\n<!-- tables")[0]
    out = {}
    for name, part in zip(*[iter(re.split(r"\*\*(T\d)\. ", text)[1:])] * 2):
        lines = [x for x in part.split("\n") if x.startswith("|")]
        cells = [[c.strip() for c in x.strip("|").split("|")] for x in lines]
        n = next(i for i, c in enumerate(cells[0]) if c in ("reading", "counts as"))
        out[name] = (cells[0][:n], [(c[:n], c[n].strip("*")) for c in cells[2:]])
    return out


def page_says(table: str, *state) -> str:
    hit = [r for c, r in page_tables()[table][1] if all(x == "any" or s in x.split(" or ") for x, s in zip(c, state))]
    assert len(hit) == 1, (table, state, hit)
    return hit[0]


def test_the_page_shows_exactly_the_scorers_tables():
    text = PAGE.read_text(encoding="utf-8")
    assert "tables of score_options.py: start -->\n" + so.tables_markdown() + "\n<!-- tables of score_options.py: end -->" in text


def test_every_combination_has_exactly_one_reading_on_the_page_and_the_scorer_gives_it():
    n = 0
    for name, t in so.TABLES.items():
        for state in itertools.product(*t["of"].values()):
            assert so.pick(name, *state)[1] == page_says(name, *state)
            n += 1
    assert n == 2 * 4 * 3 * 3 + 2 ** 6 + 2 ** 4 + 2 + 2 ** 2


def test_every_trial_state_is_put_where_the_page_says():
    label = {"drop": ("dropped", "partial_load"), "held": ("held",), "moved": ("slip_in_B",), "unclear": ("unclassified", "no_release", None)}
    for broke, cube, stop, time in itertools.product(("yes", "no"), label, ("known", "other", "none"), ("in time", "late", "unknown")):
        if stop != "known" and time != "unknown":
            continue                                                                    # no stop, no time
        for lab in label[cube]:
            r = so.finish({"broke": ["x"] if broke == "yes" else [], "label": lab, "label_D45": lab, "first_stop": ("check", 5.0) if stop == "known" else None,
                           "stop_other": "jam_stop" if stop == "other" else None, "t_last_contact": {"in time": 4.8, "late": 4.7, "unknown": None}[time]})
            assert r["counts_as"] == r["counts_as_D45"] == page_says("T1", broke, cube, stop, time)


def stub(i, cat, kind="AD", check="drop", ev=False, late_form=False):
    e = {"decision": check, "after_last_contact_s": 0.1}
    return {"id": f"S{i}", "class": kind, "hold": "c1", "broke": [], "counts_as": cat, "counts_as_D45": cat, "label_D45": "dropped", "first_stop": ("check", 1.0), "B_held_evidence": ev, "moved_mm": 1.5, "moved_deg": 0.0,
            "options": {k: ({"decision": "drop", "after_last_contact_s": 0.3} if late_form and k == "d" else e) for k in O}}


@pytest.mark.parametrize("kind", ["AD", "C0"])
def test_readings_of_every_combination_of_trials_match_the_page(kind):
    yn = lambda x: "yes" if x else "no"
    for miss, late, unk, five, hidden, end in itertools.product((True, False), repeat=6):
        cats = ["NOT STOPPED"] * miss + ["LATE"] * late + ["TIME UNKNOWN"] * unk
        cats += ["IN TIME"] * ((5 if five else 4) - len(cats))
        r = [stub(i, c, kind) for i, c in enumerate(cats)]
        for what in ("NOT STOPPED", "LATE") if hidden else ():
            r.append({**stub(20, what, kind), "id": what, "label_D45": "unclassified", "counts_as_D45": "NO RELEASE OR UNCLEAR"})
        q = so.reading(r, ended=end)
        got = q["approved_labels"][f"present_rule_{kind}"]["reading"]
        assert got == page_says("T2", *map(yn, (miss, late, unk, five, hidden, end)))
        assert [x["id"] for x in q["missed_or_late_drops"] if not x["in_the_counted_column"]] == (["NOT STOPPED", "LATE"] if hidden else [])
    for n, past, missed, end in itertools.product((3, 4, 5), range(6), (True, False), (True, False)):
        if past <= n:
            r = [stub(i, "IN TIME", check="ok" if i < past else "drop") for i in range(n)]
            r += [stub(30 + i, "NOT STOPPED", check="ok") for i in range(3 * missed)]     # never counted among the n
            assert approved(r, ended=end)["needs_the_watch"]["reading"] == page_says("T3", yn(n >= 4), yn(past / n >= 1 / 3), yn(missed), yn(end))
    for bad in (True, False):
        assert approved([stub(0, "IN TIME", kind, late_form=bad)])[f"choice_B_{kind}"]["d"]["reading"] == page_says("T4", yn(bad))
    for drop, moved in itertools.product((True, False), repeat=2):
        r = [stub(0, "HELD, STOPPED", kind, ev=True)] + [stub(1, "IN TIME", kind, ev=True)] * drop + [stub(2, "MOVED IN B", kind, ev=True)] * moved
        assert approved(r)["choice_C"]["reading"] == page_says("T5", yn(drop), yn(moved))


def test_the_page_and_the_code_use_the_same_numbers():
    page = PAGE.read_text(encoding="utf-8")
    for r in ("R1", "R2", "R3", "R4", "R5", "R6", "R7"):
        assert f"**{r}**" in page, r
    assert (so.LIMIT_S, so.MIN_LOSSES, so.MIN_WATCH, so.SETTLE_S) == (0.2, 5, 4, 1.0)
    for x in ("later than **0.2 s**", "| **5** drops", "| **4** drops that something stopped, and **a third**", "**\"adequate\" is then not given for that kind**", "What a \"no\" costs", "just as well into **\"unsafe\"**", "**1 s after its end**", "no value of S is chosen on these trials", "the approved rules alone count"):
        assert x in page, x
    assert "cannot measure" in page.split("\n")[2] and "most likely result is \"says nothing\"" in page


# ---- command line, read-only, separation from the gate code ---------------------------------------------------------------------
def tree_hash(d: Path):
    return {str(p.relative_to(d)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(d.rglob("*")) if p.is_file()}


def first_run(runs, same=True):
    (runs / "A05_prefix").mkdir(parents=True)
    (runs / "A05_prefix" / "summary.json").write_text(json.dumps({"prefix_bitwise": {"identical": same}}), encoding="utf-8")


def test_command_line_reads_only_and_refuses(tmp_path, capsys):
    runs = tmp_path / "runs"
    first_run(runs)
    write_run(runs, "clear", tid="A07")
    (runs / "A08").mkdir()                                                             # an unfinished trial is a trial that broke off
    before = tree_hash(runs)
    out = tmp_path / "o.json"
    assert so.main(["--runs", str(runs), "--json", str(out)]) == 0
    text = capsys.readouterr().out
    assert "cannot measure how often a clean tour is stopped by mistake" in text and "| approved labels (these count) | with the height rule" in text
    d = json.loads(out.read_text())
    assert {r["id"]: r["counts_as_D45"] for r in d["trials"]} == {"A07": "IN TIME", "A08": "BROKE OFF"} and d["reading"]["series_ended"] is False
    assert len(d["trials_without_folder"]) == 18 and tree_hash(runs) == before
    assert so.main(["--runs", str(runs), "--json", str(out)]) == 2
    assert so.main(["--runs", str(runs), "--json", str(runs / "x.json")]) == 2 and tree_hash(runs) == before
    assert so.main(["--runs", str(tmp_path / "nothing")]) == 2


def test_command_line_first_comparison_run_differs(tmp_path, capsys):
    first_run(tmp_path / "runs", same=False)
    write_run(tmp_path / "runs", "rest_forever", tid="A07")
    assert so.main(["--runs", str(tmp_path / "runs")]) == 0
    assert "SAYS NOTHING: the first comparison run differs" in capsys.readouterr().out


def test_when_a_series_has_ended():
    f = lambda ids, last=None: [{"id": i, "flags": last if i == ids[-1] else []} for i in ids]
    assert so.series_ended(f(so.STAGE0)) and not so.series_ended(f(so.STAGE0[:7])) and so.series_ended(f(so.STAGE0[:7], ["C2c false positive"]))
    sh = (D45 / "run_stage0.sh").read_text(encoding="utf-8")
    assert f'TRIALS="{" ".join(so.STAGE0)}"' in sh


@pytest.mark.parametrize("summary", [{"every_sim_step_hooked": False}, {"prefix_bitwise": {"identical": False}}, {"score": {"label": {"label": "held"}}}])
def test_a_record_that_cannot_be_trusted_breaks_off(tmp_path, summary):
    r = one(tmp_path, "rest_forever", summary=summary)
    assert r["counts_as_D45"] == "BROKE OFF" and len(r["broke"]) == 1


def test_no_mujoco_no_gate_code_no_frozen_path():
    code = f"import sys; sys.modules['mujoco'] = None; import runpy; runpy.run_path({str(PATH)!r}, run_name='x'); print(sorted(m for m in sys.modules if m in ('seq_tour', 'criteria', 'handoff', 'verdict')))"
    p = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, timeout=100)
    assert p.returncode == 0 and p.stdout.strip() == "[]", p.stderr
    frozen = inj.frozen_paths()
    for f in ("score_options.py", "STAGE0_READINGS_BEFORE_RUN.md"):
        assert not inj.under_frozen(f"experiments/D45_drop_injection/{f}", frozen)
    assert not inj.under_frozen("tests/test_d45_score_options.py", frozen)


# ---- what the report names first ----------------------------------------------------------------------------------------------------
def test_missed_and_late_drops_are_named_first_whatever_their_label():
    r = [stub(0, "IN TIME"), {**stub(1, "LATE", "C0"), "label_D45": "dropped"}, {**stub(2, "NOT STOPPED"), "label_D45": "unclassified", "counts_as_D45": "NO RELEASE OR UNCLEAR"},
         {**stub(3, "NOT STOPPED"), "hold": "straddle", "label_D45": "partial_load"}]
    a, b, c = so.first_lines(r)
    assert a.startswith("NOTHING STOPPED THIS DROP: S2 (AD, one-layer)") and '"unclassified"' in a and '"adequate" and "says nothing" there do not hold for this drop' in a
    assert b == "NOTHING STOPPED THIS DROP: S3 (AD, two-layer)." and c == "THIS DROP WAS STOPPED TOO LATE: S1 (C0, one-layer)."
    assert so.first_lines(r[:1]) == ["No drop was left unstopped or stopped too late, under either set of labels."]


def test_the_report_begins_with_the_missed_drop(tmp_path, capsys):
    first_run(tmp_path / "runs")
    write_run(tmp_path / "runs", "clear", tid="A07")
    write_run(tmp_path / "runs", "rest_forever", tid="A09")
    assert so.main(["--runs", str(tmp_path / "runs")]) == 0
    text = capsys.readouterr().out
    assert text.index("NOTHING STOPPED THIS DROP: A09") < text.index("| trial |") and text.index("NOTHING STOPPED") < 100


# ---- which column counts -------------------------------------------------------------------------------------------------------------
HEAD, HEAD2 = "a" * 40, "b" * 40
OK = "APPROVED (USER DECISION 2027-01-02)"


def log(row="P-219", text=None, status=OK, more=""):
    """A made-up decision log; the date and the row are invented for the test."""
    text = so.AGREED + " Fixed before the run." if text is None else text
    return f"# log\n\n| ID | Decision | Status |\n|---|---|---|\n| P-218 | other | APPROVED 2026-12-22 |\n| {row} | {text} | {status} |\n{more}"


def test_the_agreed_row_and_the_same_in_bold():
    assert so.agreed_row(log(), "P-219").startswith("| P-219 |") and so.agreed_row(log(status=f"**{OK}**"), "P-219")


@pytest.mark.parametrize("kw, row, why", [
    ({}, "P-220", "0 times"), ({}, "P-21", "0 times"), ({}, "219", "not the name"), ({}, "P-219|", "not the name"), ({}, "P-218", "not marked"),
    ({"more": "| P-219 | again | x |\n"}, "P-219", "2 times"),
    ({"status": "APPROVED (USER STANDING APPROVAL, P-214)"}, "P-219", "not marked"), ({"status": "APPROVED (USER DECISION yyyy-mm-dd)"}, "P-219", "not marked"),
    ({"status": "⟦not answered⟧"}, "P-219", "not marked"), ({"status": "NOT " + OK}, "P-219", "not marked"), ({"status": OK + " pending"}, "P-219", "not marked"),
    ({"status": "APPROVED (USER DECISION 2027-02-30)"}, "P-219", "not a date"), ({"status": "**" + OK}, "P-219", "not marked"),
    ({"text": so.AGREED.replace("5 mm", "4 mm")}, "P-219", "agreed words"), ({"text": so.AGREED.replace("0.1 s", "0.10 s")}, "P-219", "agreed words"),
    ({"text": "Not used: " + so.AGREED}, "P-219", "agreed words"), ({"text": "**D45: the height rule is refused.**"}, "P-219", "agreed words")])
def test_rows_that_do_not_let_the_height_rule_count(kw, row, why):
    with pytest.raises(so.Refused, match=why):
        so.agreed_row(log(**kw), row)


def test_the_real_log_has_no_such_row_yet_or_a_complete_one():
    text = (REPO / so.LOG).read_text(encoding="utf-8")
    for line in text.splitlines():
        if so.AGREED in line:
            assert so.agreed_row(text, line.split("|")[1].strip())


def switched(tmp_path, monkeypatch, now=None, then=None, heads=(HEAD, HEAD)):
    """Two trials: a drop only the height rule sees, missed by everything, and a clean stop; a made-up repository."""
    (tmp_path / "repo" / "docs").mkdir(parents=True)
    (tmp_path / "repo" / so.LOG).write_text(log() if now is None else now, encoding="utf-8")
    monkeypatch.setattr(so, "REPO", tmp_path / "repo")
    monkeypatch.setattr(so, "log_at", lambda c: (then or {}).get(c, log() if now is None else now))
    runs = tmp_path / "runs"
    first_run(runs)
    f = runs / "A05_prefix" / "summary.json"
    f.write_text(json.dumps({"prefix_bitwise": {"identical": True}, "git_head": HEAD}), encoding="utf-8")
    for tid, head in zip(("A07", "A09"), heads):
        write_run(runs, "clear", tid=tid, summary={"git_head": head} if head else {})
    return runs


def brushing(monkeypatch):
    """A09 becomes a drop that nothing stopped and that the approved labels call unclear."""
    old = so.score

    def new(t):
        r = old(t)
        if t["id"] == "A09":
            r.update(label="dropped", label_D45="unclassified", counts_as="NOT STOPPED", counts_as_D45="NO RELEASE OR UNCLEAR", first_stop=None)
        return r
    monkeypatch.setattr(so, "score", new)


def test_by_default_the_approved_labels_count_even_if_the_row_exists(tmp_path, monkeypatch, capsys):
    runs, out = switched(tmp_path, monkeypatch), tmp_path / "o.json"
    brushing(monkeypatch)
    assert so.main(["--runs", str(runs), "--json", str(out)]) == 0
    text, q = capsys.readouterr().out, json.loads(out.read_text())["reading"]
    assert "WHAT COUNTS: the approved labels (P-201 (2))" in text and "| approved labels (these count) | with the height rule (beside them) |" in text
    assert (q["counts"], q["counts_by"]) == ("approved_labels", "P-201") and q["missed_or_late_drops"][0]["in_the_counted_column"] is False


def test_with_the_row_the_height_rule_counts_and_both_are_printed(tmp_path, monkeypatch, capsys):
    runs, out = switched(tmp_path, monkeypatch), tmp_path / "o.json"
    brushing(monkeypatch)
    before = tree_hash(runs)
    assert so.main(["--runs", str(runs), "--height-rule-row", "P-219", "--json", str(out)]) == 0
    text, q = capsys.readouterr().out, json.loads(out.read_text())["reading"]
    assert "WHAT COUNTS: the readings with the height rule, by decision-log row P-219" in text and "| approved labels (beside) | with the height rule (these count) |" in text
    assert text.index('NOTHING STOPPED THIS DROP: A09 (AD, one-layer); the approved labels call it "unclassified"; it counts by the height rule (P-219)') < 100
    assert (q["counts"], q["counts_by"]) == ("with_height_rule", "P-219") and tree_hash(runs) == before
    assert q["with_height_rule"]["present_rule_AD"]["reading"] == "UNSAFE" != q["approved_labels"]["present_rule_AD"]["reading"]
    assert re.search(r"\| present_rule_AD \| SAYS NOTHING[^|]*\| UNSAFE \(DIFFERS\) \|", text)


def test_the_switch_changes_no_reading_only_which_one_counts():
    r = [stub(i, "IN TIME") for i in range(4)] + [{**stub(9, "NOT STOPPED"), "label_D45": "unclassified", "counts_as_D45": "NO RELEASE OR UNCLEAR"}]
    a, b = so.reading(r), so.reading(r, row="P-219")
    assert all(a[k] == b[k] for k in ("approved_labels", "with_height_rule", "readings_that_differ")) and a["counts"] != b["counts"]


@pytest.mark.parametrize("kw, why", [
    ({"now": log(status="⟦not answered⟧")}, "not marked"), ({"then": {HEAD: log(row="P-300")}}, "when A05_prefix ran, the row did not stand"),
    ({"then": {HEAD2: "# log\n"}, "heads": (HEAD, HEAD2)}, "when A09 ran, the row did not stand"),
    ({"then": {HEAD: log(text=so.AGREED + " Other words.")}}, "was changed after"), ({"heads": (HEAD, None)}, "A09 does not say at which commit"),
    ({"heads": (HEAD, "main")}, "is not a commit")])
def test_a_row_that_came_too_late_or_was_changed_is_refused_without_a_reading(tmp_path, monkeypatch, capsys, kw, why):
    runs = switched(tmp_path, monkeypatch, **kw)
    assert so.main(["--runs", str(runs), "--height-rule-row", "P-219"]) == 2
    got = capsys.readouterr()
    assert got.out == "" and why in got.err and "the approved labels count" in got.err


def test_a_trial_without_a_summary_is_not_asked_and_a_missing_log_refuses(tmp_path, monkeypatch, capsys):
    runs = switched(tmp_path, monkeypatch)
    (runs / "A11").mkdir()
    assert so.main(["--runs", str(runs), "--height-rule-row", "P-219"]) == 0
    (tmp_path / "repo" / so.LOG).unlink()
    assert so.main(["--runs", str(runs), "--height-rule-row", "P-219"]) == 2 and "cannot be read" in capsys.readouterr().err
    assert so.main(["--recorded", "--height-rule-row", "P-219"]) == 2 and so.main(["--tables", "--height-rule-row", "P-219"]) == 2


def test_the_log_at_a_commit_is_read_with_git(tmp_path, monkeypatch):
    """A small repository of its own under tmp_path."""
    g = lambda *a: subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *a], capture_output=True, text=True, check=True).stdout.strip()
    g("init", "-q")
    (tmp_path / "docs").mkdir()
    heads = []
    for text in ("# log\n", log()):
        (tmp_path / so.LOG).write_text(text, encoding="utf-8")
        g("add", "docs/DECISION_LOG.md")
        g("commit", "-q", "-m", "x")
        heads.append(g("rev-parse", "HEAD"))
    monkeypatch.setattr(so, "REPO", tmp_path)
    assert so.log_at(heads[1]) == log() and so.log_at(heads[0]) == "# log\n"
    with pytest.raises(so.Refused, match="cannot be read"):
        so.log_at("c" * 40)
    for i, ok in ((0, False), (1, True)):
        d = tmp_path / f"r{i}" / "A07"
        d.mkdir(parents=True)
        (d / "summary.json").write_text(json.dumps({"git_head": heads[i]}), encoding="utf-8")
        if ok:
            assert so.height_rule_counts("P-219", [d]) == "P-219"
        else:
            with pytest.raises(so.Refused, match="when A07 ran, the row did not stand"):
                so.height_rule_counts("P-219", [d])


def test_the_page_describes_the_switch_with_the_agreed_words():
    page = PAGE.read_text(encoding="utf-8")
    for x in (so.AGREED, "`--height-rule-row P-NNN`", "`APPROVED (USER DECISION yyyy-mm-dd)`", "the standing approval P-214 is not enough", "at the commit at which each trial ran", "Both columns are printed in every case"):
        assert x in page, x
