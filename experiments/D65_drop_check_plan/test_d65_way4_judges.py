"""D65: the patch drafts for the two judges and the round report, on round records of D10, PR2 and PR3 and on a round 3 tour whose release notes the patched rule has made anew. DRAFT, not approved. Offline."""
import copy
import json
import subprocess
import sys
import types

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import numpy as np  # noqa: E402
import pytest  # noqa: E402
import test_d65_way4_patch as P  # noqa: E402

FILES = {"criteria": "experiments/E9_scored_g4/criteria.py", "verify_g4": "tools/verify_g4.py", "round2": "experiments/D36_pilot_report/round2.py"}


def load(name: str, text: str, tag: str):
    """The text as a module in the place of the real file, so that it finds its neighbours."""
    m = types.ModuleType(f"{name}_{tag}")
    m.__file__ = str(P.REPO / FILES[name])
    sys.modules[m.__name__] = m
    for p in ("tools", "experiments/E9_scored_g4", "experiments/D36_pilot_report", "src"):
        if str(P.REPO / p) not in sys.path:
            sys.path.append(str(P.REPO / p))
    exec(compile(text, m.__file__, "exec"), m.__dict__)
    return m


@pytest.fixture(scope="module")
def both(tmp_path_factory):
    out = {}
    for name, rel in FILES.items():
        text = (P.REPO / rel).read_text(encoding="utf-8")
        f = tmp_path_factory.mktemp(name) / "x.py"
        f.write_text(text, encoding="utf-8", newline="\n")
        c = subprocess.run(["patch", "--batch", "--fuzz=0", str(f), str(P.HERE / f"draft_way4/way4_{name}.patch")], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        assert c.returncode == 0, c.stdout + c.stderr
        out[name] = {"today": load(name, text, "today"), "draft": load(name, f.read_text(encoding="utf-8"), "draft")}
    return out


def judged(both, which: str, rec: dict) -> dict:
    """{judge: list of failures}"""
    moves = rec["moves"]
    return {"criteria": both["criteria"][which].evaluate_record(rec, draw_seed=rec["draw_seed"], expected_moves=moves)["failures"], "verify_g4": both["verify_g4"][which].judge_record(rec)["failures"]}


def rounds():
    for name, folder in (("D10", "pilot_d10"), ("PR2", "pilot_r2"), ("PR3", "pilot_r3")):
        yield from sorted((P.E9 / folder / "run/results" / name).glob("s?????.json"))


def test_every_finished_tour_gets_the_same_judgement_as_today(both):
    n = 0
    for f in rounds():
        rec = json.loads(f.read_bytes())
        assert judged(both, "draft", rec) == judged(both, "today", rec), f.stem
        n += 1
    assert n == 26


@pytest.fixture(scope="module")
def third(tmp_path_factory):
    """What proof run 3 would write down: s28166 with the release notes of the patched rule; at handoff 13 noise under which the present rule stops. The motion is the recorded one."""
    f = P.E9 / "pilot_r3/run/results/PR3/s28166.json"
    if not f.is_file():
        pytest.skip("the records are not here")
    rec = json.loads(f.read_bytes())
    g = P.rule(P.patched(P.CONTROLLER.read_text(encoding="utf-8"), tmp_path_factory.mktemp("c")), True)
    with np.load(f.with_name("s28166.signals.npz")) as z:
        s = {k: z[k] for k in z.files if k == "tare" or k.startswith(("H0|t", "H4_"))}
    with np.load(f.with_name("s28166.trace.npz")) as z:
        load_ = next(r for r in P.T.releases_of(rec, z["tr"], s, "x") if r["k"] == 13)["load"]
    rng, log = np.random.default_rng(66), []
    for a in rec["A7d_log"]:
        b = P.release(g, s, f"H4_{a['k']}", a["k"])
        while a["k"] == 13 and b["present_rule"]["result"] != "drop":
            b = P.release(g, s, "H4_13", 13, load_ + rng.normal(0, 0.1, len(load_)))
        log.append(json.loads(json.dumps(b)))
        rec["handoff_logs"][str(a["k"])]["A7d"] = [log[-1]]
    rec.update(A7d_log=log, experiment="next round")
    rec["online_rules"]["A7d_fingers"] = True
    return rec


def at13(rec):
    return next(a for a in rec["A7d_log"] if a["k"] == 13)


def changed(rec, change):
    """A copy with one thing altered, in both places where a release is written down."""
    new = copy.deepcopy(rec)
    a = at13(new)
    change(new, a)
    new["handoff_logs"]["13"]["A7d"] = [copy.deepcopy(a)]
    return new


def test_the_changed_judges_accept_a_prevented_false_alarm_and_todays_refuse_it(both, third):
    a = at13(third)
    assert a["result"] == "ok" and a["fingers_waited"] >= 1 and a["present_rule"]["result"] == "drop"
    assert judged(both, "draft", third) == {"criteria": [], "verify_g4": []}
    assert all(judged(both, "today", third).values())


def test_todays_judges_do_not_notice_the_switch(both, third):
    """Why the change is needed: switched on, but no wait in this tour (no handoff 13 trouble)."""
    quiet = json.loads((P.E9 / "pilot_r3/run/results/PR3/s28164.json").read_bytes())
    quiet["online_rules"].update(A7d_fingers=True, anything_else=1)
    assert judged(both, "today", quiet) == {"criteria": [], "verify_g4": []}
    assert all(judged(both, "draft", quiet).values())


ALTERED = {
    "switch missing": lambda r, a: r["online_rules"].pop("A7d_fingers"),
    "switch off": lambda r, a: r["online_rules"].update(A7d_fingers=False),
    "switch 1": lambda r, a: r["online_rules"].update(A7d_fingers=1),
    "switch as text": lambda r, a: r["online_rules"].update(A7d_fingers="True"),
    "switch none": lambda r, a: r["online_rules"].update(A7d_fingers=None),
    "unknown entry": lambda r, a: r["online_rules"].update(A7d_patience=2),
    "old round's name": lambda r, a: r.update(experiment="PR3"),
    "width outside the band": lambda r, a: a["windows"][0].update(apB_mm=60.0, apB_in_band=False),
    "width changed, note kept": lambda r, a: a["windows"][0].update(apB_mm=60.0),
    "band note turned round": lambda r, a: a["windows"][0].update(apB_in_band=False),
    "width missing": lambda r, a: a["windows"][0].pop("apB_mm"),
    "one wait more": lambda r, a: a.update(fingers_waited=a["fingers_waited"] + 1),
    "waits missing": lambda r, a: a.pop("fingers_waited"),
    "waits as a truth value": lambda r, a: a.update(fingers_waited=True),
    "present rule missing": lambda r, a: a.pop("present_rule"),
    "present rule made ok": lambda r, a: a["present_rule"].update(result="ok"),
    "present rule at another time": lambda r, a: a["present_rule"].update(t=a["present_rule"]["t"] + 0.15),
    "load of the first look": lambda r, a: a["windows"][0].update(mean_N=0.5),
    "first look called ok": lambda r, a: a["windows"][0].update(decision="ok"),
    "first look called drop": lambda r, a: a["windows"][0].update(decision="drop"),
    "result": lambda r, a: a.update(result="drop"),
    "last look cut off": lambda r, a: a["windows"].pop(),
}


@pytest.mark.parametrize("name", list(ALTERED))
def test_altered_copies_are_refused_by_both_judges(both, third, name):
    f = judged(both, "draft", changed(third, ALTERED[name]))
    assert f["criteria"] and f["verify_g4"], (name, f)


def test_a_drop_with_open_fingers_passes_the_changed_consistency_check(both, tmp_path):
    """The early release (28134, 28144): the notes of the patched rule are consistent for both judges; the waits are none."""
    g, n = P.rule(P.patched(P.CONTROLLER.read_text(encoding="utf-8"), tmp_path), True), 0
    for folder, tag in P.DROPS[3:]:
        with np.load(P.ROOT / "experiments" / folder / f"signals_{tag}.npz") as z:
            s = {k: z[k] for k in z.files if k == "tare" or k.startswith("H4")}
        ph = sorted({k.split("|")[0] for k in s if k != "tare"}, key=lambda p: int(p.split("_")[1]))[-1]
        a = json.loads(json.dumps(P.release(g, s, ph, 1)))
        F = both["verify_g4"]["draft"].Fails()
        both["verify_g4"]["draft"]._check_c2c(a, "x", F, True)
        assert both["criteria"]["draft"]._a7d_c2c_failures(a, "x", True) == [] and "fingers_waited" not in a and not vars(F).get("items", None) and str(vars(F)) == str(vars(both["verify_g4"]["draft"].Fails())), tag
        n += 1
    assert n == 3


def test_the_report_counts_what_the_fingers_did(both, third):
    s = both["round2"]["draft"].a7d_summary(third, [])
    assert s["n_fingers_waited"] == 1 and s["n_false_alarms_prevented"] == 1 and s["n_releases"] == len(third["A7d_log"])
    old = json.loads((P.E9 / "pilot_r3/run/results/PR3/s28164.json").read_bytes())
    a, b = both["round2"]["draft"].a7d_summary(old, []), both["round2"]["today"].a7d_summary(old, [])
    assert a["n_fingers_waited"] == a["n_false_alarms_prevented"] == 0
    for r in a["releases"]:
        assert (r.pop("fingers_waited"), r.pop("false_alarm_prevented")) == (0, False)
    assert {k: v for k, v in a.items() if k in b} == b                                         # nothing else in the report changes


def test_the_files_themselves_are_untouched():
    c = subprocess.run(["grep", "-l", "A7d_fingers", *[str(P.REPO / r) for r in (*FILES.values(), "experiments/D28_g4_planner/seq_tour.py")]], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert c.stdout == ""
