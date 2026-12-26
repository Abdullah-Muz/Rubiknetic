"""D65: the patch draft for way 4, run on recorded signals. The changed lines are taken out of the patched controller text itself (not written again), with a stand-in for the simulation. DRAFT, not approved. Offline."""
import ast
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace as NS

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import numpy as np  # noqa: E402
import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
import read_ten_tours as T  # noqa: E402

ROOT = Path(os.environ.get("RUBIKNETIC_ROOT", "/mnt/c/dev/Rubiknetic"))
E9, PATCH, CONTROLLER = ROOT / "experiments/E9_scored_g4", HERE / "draft_way4/way4_seq_tour.patch", REPO / "experiments/D28_g4_planner/seq_tour.py"
AIMED = "73c70220:experiments/D62_g4_repairs/seq_tour_aim.py"
PARTS = ("on_sample", "a7d_arm", "a7d_finish", "watch_arm")


def patched(text: str, tmp: Path) -> str:
    f = tmp / "seq_tour.py"
    f.write_text(text, encoding="utf-8", newline="\n")
    c = subprocess.run(["patch", "--batch", "--fuzz=0", str(f), str(PATCH)], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert c.returncode == 0, c.stdout + c.stderr
    return f.read_text(encoding="utf-8")


def added(new: str, old: str) -> list | None:
    """The lines of ``new`` that are not in ``old``, if whole lines were added and nothing else happened."""
    a, i, out = old.splitlines(), 0, []
    for line in new.splitlines():
        if i < len(a) and line == a[i]:
            i += 1
        else:
            out.append(line)
    return out if i == len(a) else None


@pytest.fixture(scope="module")
def old():
    return CONTROLLER.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def new(old, tmp_path_factory):
    return patched(old, tmp_path_factory.mktemp("p"))


@pytest.fixture(scope="module")
def aimed():
    c = subprocess.run(["git", "--no-optional-locks", f"--git-dir={ROOT / '.git'}", "show", AIMED], capture_output=True, stdin=subprocess.DEVNULL)
    if c.returncode != 0:
        pytest.skip("the aiming lines are not here")
    return c.stdout.decode().replace("\r\n", "\n")


# ---- the text ---------------------------------------------------------------------------------------------------------------------------------------------------
def test_only_whole_lines_are_added_and_the_switch_is_off(old, new):
    x = added(new, old)
    assert len(x) == 8 and x[0].startswith("A7D_FINGERS = False ") and sum("if A7D_FINGERS:" in q for q in x) == 2
    assert CONTROLLER.read_text(encoding="utf-8") == old and "A7D_FINGERS" not in old


def test_it_fits_with_the_nine_aiming_lines_in_either_order(old, new, aimed, tmp_path):
    nine = added(aimed, old)
    both = patched(aimed, tmp_path)
    assert len(nine) == 9 and len(added(both, old)) == 17 and sorted(added(both, old)) == sorted(nine + added(new, old)) and added(both, new) == nine
    compile(both, "both", "exec")


def test_the_controller_stays_blind(new, tmp_path):
    """The project's own static test of the controller, on the patched text."""
    spec = importlib.util.spec_from_file_location("d28_static", REPO / "tests/test_d28_seq_tour_static.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.SRC, n = tmp_path / "seq_tour.py", 0
    m.SRC.write_text(new, encoding="utf-8")
    for name in [x for x in dir(m) if x.startswith("test_") and x != "test_p185_runner_interface_in_subprocess" and not getattr(m, x).__code__.co_argcount]:
        try:
            getattr(m, name)()
            n += 1
        except (FileNotFoundError, ModuleNotFoundError):
            assert "subprocess" in getattr(m, name).__code__.co_names, name
    assert n >= 5


# ---- the rule, on recorded signals ----------------------------------------------------------------------------------------------------------------------------------
def rule(text: str, on: bool):
    """The controller's own functions for this check, cut out of its text."""
    tree = ast.parse(text)
    run = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "run")
    inner = [n for n in run.body if isinstance(n, ast.FunctionDef) and n.name in PARTS]
    assert [n.name for n in inner] == ["on_sample", "a7d_arm", "a7d_finish", "watch_arm"]
    const = [n for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(x, ast.Name) and x.id.startswith(("A7D_", "R2_")) for t in n.targets for x in ast.walk(t))]
    decide = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "a7d_window_decision"]
    g = {"np": np, "carry_loss_update": None}
    exec(compile(ast.Module(const + decide + inner, []), "seq_tour (cut)", "exec"), g)
    if "A7D_FINGERS" in g:
        g["A7D_FINGERS"] = on
    sig = ast.parse((REPO / "experiments/D26_handoff_pilot/signals.py").read_text(encoding="utf-8"))
    values = {t.id: ast.literal_eval(n.value) for n in sig.body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name) and t.id in ("THRESHOLDS", "ACTIVE")}
    g["SG"] = NS(**values)
    return g


def release(g: dict, s: dict, ph: str, k: int, fz=None) -> dict:
    """One release fed sample by sample, as the tour does."""
    g["ctl"] = {"a7d": None, "a7d_log": [], "a7d_watch": None, "chain_watch": False, "carry": None, "r2": None, "r2_n": 0, "r2_frozen": None, "r2_ap_max": None}
    g["h"], g["arm"], g["d"] = NS(phase=ph, mon=NS(tare=s["tare"])), NS(acc={}, gA=0, qB=[0] * 7), NS(actuator_force=[0.0], ctrl=[0.0], qpos=[0.0] * 7, time=0.0)
    g["a7d_arm"](k)
    for i in range(len(s[f"{ph}|t"])):
        f = s[f"{ph}|f"][i] if fz is None else np.array([0.0, 0.0, fz[i] + s["tare"][2]])
        g["on_sample"]({"t": float(s[f"{ph}|t"][i]), "f": f, "apA": float(s[f"{ph}|apA"][i]), "apB": float(s[f"{ph}|apB"][i]), "padA_z": float(s[f"{ph}|padA_z"][i])})
    return g["a7d_finish"]()


def tours():
    for name, folder in (("PR2", "pilot_r2"), ("PR3", "pilot_r3")):
        for f in sorted((E9 / folder / "run/results" / name).glob("s*.json")):
            rec = json.loads(f.read_bytes())
            if rec["hold"] == "c1":
                with np.load(f.with_name(f.stem + ".signals.npz")) as z:
                    yield f.stem, rec, {k: z[k] for k in z.files if k == "tare" or k.startswith(("H0|t", "H4_"))}


@pytest.fixture(scope="module")
def records():
    R = list(tours())
    if len(R) != 15:
        pytest.skip("the records are not here")
    return R


def same(a, b):
    """Equal in everything that the signals hold; arm A's motor force is not among them."""
    cut = lambda a: {**{k: v for k, v in a.items() if k not in ("windows", "present_rule")}, "windows": [{k: v for k, v in w.items() if k not in ("A_act_force", "A_ctrl")} for w in a["windows"]]}  # noqa: E731
    return cut(a) == cut(b)


def test_switched_off_it_is_the_robots_own_log_to_the_last_digit(new, records):
    g, n = rule(new, False), 0
    for tid, rec, s in records:
        for a in rec["A7d_log"]:
            mine = release(g, s, f"H4_{a['k']}", a["k"])
            assert same(mine, a) and "present_rule" not in mine and "fingers_waited" not in mine, (tid, a["k"])
            n += 1
    assert n == 122


def test_switched_on_nothing_changes_in_rounds_2_and_3(new, records):
    """The present rule never said stop there, so the new part never acts."""
    g = rule(new, True)
    for tid, rec, s in records:
        for a in rec["A7d_log"]:
            mine = release(g, s, f"H4_{a['k']}", a["k"])
            assert same(mine, a) and mine["present_rule"] == {"result": "ok", "t": a["t_decision"]} and "fingers_waited" not in mine, (tid, a["k"])


def test_where_the_present_rule_would_stop_it_waits_and_says_ok(new, records):
    """s28166, handoff 13, with new sensor noise: the present rule stops in about one of six, way 4 never."""
    tid, rec, s = next(r for r in records if r[0] == "s28166")
    with np.load(E9 / "pilot_r3/run/results/PR3/s28166.trace.npz") as z:
        r = next(x for x in T.releases_of(rec, z["tr"], s, tid) if x["k"] == 13)
    off, on, rng, stops = rule(new, False), rule(new, True), np.random.default_rng(65), 0
    for _ in range(600):
        fz = r["load"] - rng.normal(0, 0.1 / 60 ** 0.5) + rng.normal(0, 0.1, len(r["load"]))
        a, b = release(off, s, "H4_13", 13, fz), release(on, s, "H4_13", 13, fz)
        assert b["result"] == "ok" and b["present_rule"]["result"] == a["result"] and b["present_rule"]["t"] == a["t_decision"]
        assert (b.get("fingers_waited", 0) > 0) == (a["result"] == "drop") and b["t_decision"] - b["t_sep"] <= 0.62
        assert T.decision({**r, "noisy": fz}, fingers=True) == ("ok", len(b["windows"]))                                                      # the calculation of the plan and the patch agree
        stops += a["result"] == "drop"
    assert stops / 600 == pytest.approx(0.165, abs=0.045)


DROPS = (("D26_handoff_pilot/dev_runs3", "29887_F5"), ("D26_handoff_pilot/pilot_runs", "29873_F5_F5"), ("D26_handoff_pilot/pilot_runs", "29874_F5_F5"), ("D28_g4_planner/seq_dev/faults", "28134_c1_TF5"),
         ("D28_g4_planner/seq_dev/p184/faults", "28143_c1_TF5"), ("D28_g4_planner/seq_dev/p184/faults", "28144_straddle_TF5"))


@pytest.mark.parametrize("folder, tag", DROPS)
def test_a_recorded_drop_is_noticed_at_the_same_moment(new, folder, tag):
    f = ROOT / "experiments" / folder / f"signals_{tag}.npz"
    if not f.is_file():
        pytest.skip("the record is not here")
    with np.load(f) as z:
        s = {k: z[k] for k in z.files if k == "tare" or k.startswith("H4")}
    ph = sorted({k.split("|")[0] for k in s if k != "tare"}, key=lambda p: int((p.split("_") + ["0"])[1]))[-1]
    if f"{ph}|padA_z" not in s:
        s[f"{ph}|padA_z"] = np.zeros(len(s[f"{ph}|t"]))
    a, b = release(rule(new, False), s, ph, 1), release(rule(new, True), s, ph, 1)
    assert (a["result"], a["t_decision"]) == (b["result"], b["t_decision"]) and "fingers_waited" not in b and a["result"] == ("ok" if "28143" in tag else "drop")


def made(load, apB):
    t = np.arange(400) * 0.005
    s = {"tare": np.zeros(3), "H4_1|t": t, "H4_1|apA": np.where(t < 0.5, 55.0, 60.0), "H4_1|apB": np.array([apB(x) for x in t]), "H4_1|padA_z": np.zeros(400), "H4_1|f": np.zeros((400, 3))}
    return s, np.array([load(x) for x in t])


def test_an_empty_load_is_never_called_ok(new):
    on = rule(new, True)
    s, f = made(lambda t: 0.0, lambda t: 55.2)                                   # the fingers stand at a cube's width, but nothing weighs: it stops at the end
    a = release(on, s, "H4_1", 1, f)
    assert a["result"] == "drop" and a["failsafe"] and a["fingers_waited"] == 4 and a["t_decision"] - a["t_sep"] == pytest.approx(0.6, abs=0.021) and a["present_rule"]["t"] - a["t_sep"] == pytest.approx(0.15, abs=0.006)
    s, f = made(lambda t: 0.0, lambda t: 55.2 if t < 0.7 else 30.0)              # the cube slips out and the fingers close: the next look is today's rule
    a = release(on, s, "H4_1", 1, f)
    assert a["result"] == "drop" and "failsafe" not in a and a["fingers_waited"] == 1 and len(a["windows"]) == 2
    s, f = made(lambda t: 0.0, lambda t: 86.8)                                   # arm B open: today's rule at once
    assert len(release(on, s, "H4_1", 1, f)["windows"]) == 1


def test_todays_judge_refuses_only_a_release_that_waited(new, records):
    """criteria.py holds the rule a second time and refuses a release in which the new part acted. It does NOT notice the switch itself (test_d65_way4_judges.py), so its copy must change too."""
    spec = importlib.util.spec_from_file_location("g4_criteria", REPO / "experiments/E9_scored_g4/criteria.py")
    C = importlib.util.module_from_spec(spec)
    sys.modules["g4_criteria"] = C
    spec.loader.exec_module(C)
    s, f = made(lambda t: 0.0 if t < 0.7 else 0.884, lambda t: 55.2)
    a = release(rule(new, True), s, "H4_1", 1, f)
    assert a["result"] == "ok" and a["fingers_waited"] == 1 and any("decision recheck" in x for x in C._a7d_c2c_failures(a, "x"))
    assert C._a7d_c2c_failures(release(rule(new, True), *[made(lambda t: 0.884, lambda t: 55.2)[0], "H4_1", 1, made(lambda t: 0.884, lambda t: 55.2)[1]]), "x") == []
