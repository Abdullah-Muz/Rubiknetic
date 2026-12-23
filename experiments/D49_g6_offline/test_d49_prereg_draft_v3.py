"""Draft v3 of the G6 plan: status, v2 unchanged, every number of its tables recomputed, its code citations, and the
unapplied pose-log patch (touches no G4 frozen path). Text and arithmetic only: standard library, MuJoCo blocked."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import ast  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import re  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
V3 = (HERE / "PHASE_6_G6_PREREGISTRATION_DRAFT_v3.md").read_text(encoding="utf-8")
PATCH = HERE / "POSE_LOG_PATCH" / "0001_piece_pose_log.patch"
V2_SHA256_LF = "361323120a22e92fdc61524c5b7d51ce58983a0726fcaa157194b72acbe9c234"
STAGES = json.loads((HERE / "results/cost_aware_solve_study_2026-12-20.json").read_text(encoding="utf-8"))["stages"]
SIM = {"a_to_b": 15.05, "b_to_a": 25.36, "reorients": 9.04, "length": 28.0}     # g6_runner.SIM_S_PER_OP; 7.4 s per tour
QUIET, SLOW, BUSY = 0.0837, 0.0837 / 1.9, 0.057


def mean(v):
    v = list(v)
    return sum(v) / len(v)


OPS = {k: [r["first"]["ops_incl_t0"] for r in STAGES[s]["records"]] for k, s in (("S", "L10"), ("R", "uniform"))}
SIM_S = {k: mean(7.4 + sum(r["first"][n] * x for n, x in SIM.items()) for r in STAGES[s]["records"])
         for k, s in (("S", "L10"), ("R", "uniform"))}


def hours(s, r, speed):
    return (s * SIM_S["S"] + r * SIM_S["R"]) / speed / 3600


def success(p, k):
    return mean((1 - p) ** m for m in OPS[k])


def at_least(k, n, p):
    return 1 - sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k))


def no_failure(a, b, m):
    """E[(1 - p)^m] for p ~ Beta(a, b)."""
    lb = lambda x, y: math.lgamma(x) + math.lgamma(y) - math.lgamma(x + y)  # noqa: E731
    return math.exp(lb(a, b + m) - lb(a, b))


def row(start):
    hit = [x for x in V3.splitlines() if x.startswith("| " + start)]
    assert len(hit) == 1, (start, hit)
    return [c.strip().replace("**", "") for c in hit[0].strip("|").split("|")]


def nums(cell):
    return [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*\.?\d*", cell)]


def test_status_and_v2_unchanged():                          # v3 itself is superseded by v3.1 and kept as a file
    assert hashlib.sha256(V3.encode("utf-8")).hexdigest() == "f28aea215581eb7f82b1f878c3b9920b3017b033f42841e7a8d634ae7ca94b13"
    assert "DRAFT v3 — NOT IN FORCE. UNSCORED. Requires G4 sign-off" in V3.splitlines()[2]
    v2 = (HERE / "PHASE_6_G6_PREREGISTRATION_DRAFT_v2.md").read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(v2).hexdigest() == V2_SHA256_LF


def test_machine_time_table():
    assert [round(SIM_S[k]) for k in "SR"] == [980, 1942]
    for start, lo, hi in (("S1 part 2: 3 short", (4, 0), None), ("S3b: 1 to 3 long |", (0, 1), (0, 3)),
                                  ("P: 3 to 5 short", (3, 0), (5, 0)), ("Stage S: 10 + 1", (11, 0), None),
                                  ("Stage R: 30 + 1", (0, 31), None), ("Saved if the first", (0, 20), None),
                                  ("**Registered runs together", (11, 31), None),
                                  ("**Preparation together**", (7, 1), (9, 3)),
                                  ("**Everything**", (18, 32), (20, 34))):
        for cell, speed in zip(row(start)[1:], (QUIET, SLOW)):
            h = [hours(*x, speed) for x in (lo, hi) if x]
            want = [float(round(x)) for x in h]
            if "day" in cell:
                want += [round(x / 24, 1) for x in h]
            assert nums(cell) == want, (start, cell, want)
    assert nums(row("One short solve")[1]) == [3.3, 6.4] and nums(row("One short solve")[2]) == [6.2, 12.2]
    assert [round(hours(1, 0, v), 1) for v in (QUIET, SLOW)] == [3.3, 6.2]
    assert [round(hours(0, 1, v), 1) for v in (QUIET, SLOW)] == [6.4, 12.2]
    assert [round(hours(0, 101, v) / 24) for v in (QUIET, SLOW)] == [27, 52]
    assert [round(hours(*x, 0.0610) / 24, 1) for x in ((18, 32), (20, 34))] == [15.1, 16.2]


def test_compile_table():
    c = {k: [mean(OPS[k]) * s / 3600 for s in (24.2, 32.2)] for k in OPS}
    for start, lo, hi in (("S1 part 1: 10 short", (10, 2), (10, 2)), ("Preparation: 6 to 8", (6, 1), (8, 3)),
                          ("Stage S: 10 |", (10, 0), (10, 0)), ("Stage R: 30 |", (0, 30), (0, 30)),
                          ("**Together**", (26, 33), (28, 35))):
        want = [round(n[0] * c["S"][i] + n[1] * c["R"][i], 1) for i, n in enumerate((lo, hi))]
        assert nums(row(start)[1]) == want, (start, want)


def test_caps_let_every_trial_start_at_the_slow_speed():
    assert [round(hours(10, 0, SLOW)), round(hours(0, 30, SLOW))] == [62, 367]
    for n, k in ((10, (1, 0)), (30, (0, 1))):
        cap = n * hours(*k, SLOW)
        assert (n - 1) * hours(*k, SLOW) + hours(*k, BUSY) <= cap        # g6_exec._cap_ok before the last trial
    cap, done = 30 * hours(0, 1, BUSY), 0
    while done < 30 and done * hours(0, 1, SLOW) + hours(0, 1, BUSY) <= cap:
        done += 1
    assert (done, 30 - done) == (23, 7)


def test_stop_table():
    for start, p in (("0.35 %", 1 - 0.05 ** (1 / 846)), ("1.51 %", 4 / 265), ("2.10 %", 0.0210), ("3.82 %", 0.0382),
                     ("5.17 %", 6 / 116)):
        s, short = success(p, "R"), success(p, "S")
        got = row(start)[1:]
        want = [f"{100 * s:.1f} %"] + [f"{100 * x:.0f} %" for x in (at_least(7, 150, p), (1 - s) ** 3, (1 - short) ** 10,
                                                                    (1 - s) ** 10)] + [f"{30 * s:.1f}"]
        assert got == want, (start, got, want)
    assert 7 / 150 > 3 * 4 / 265 > 6 / 150 and round(100 * (1 - success(4 / 265, "R"))) == 78


def test_reliability_table_and_the_chance_to_start():
    for start, n in (("today (0 of 141)", 141), ("after a PR3 pass", 282), ("**when G6 may start", 846)):
        p = 1 - 0.05 ** (1 / n)
        assert [nums(c)[0] for c in row(start)[1:]] == [round(100 * p, 2)] + [round(100 * success(p, k), 1) for k in "SR"]
    pr3 = [no_failure(a, b, 282) for a, b in ((1, 142), (0.5, 141.5))]
    both = [no_failure(a, b, 846) for a, b in ((1, 142), (0.5, 141.5))]
    assert [round(100 * x) for x in pr3] == [33, 58]
    assert [round(100 * x) for x in both] == [14, 38]
    assert [round(100 * (1 - b / a)) for a, b in zip(pr3, both)] == [57, 35]


def test_open_decisions_are_listed_and_marked():
    table = re.findall(r"^\| \*\*(V3-\d+)\*\* \|", V3, flags=re.M)
    assert table == [f"V3-{i}" for i in range(1, 12)]
    marked = set(re.findall(r"\[OPEN (V3-\d+)\]", V3))
    assert marked | {"V3-11"} == set(table)
    for f in ("N1", "N2", "N3", "N4", "N5", "N6", "N7", "N8", "N9", "N10", "N11"):
        assert re.search(rf"^\| {f} \|", V3, flags=re.M), f


def test_code_citations():
    def line(rel, n):
        return (REPO / rel).read_text(encoding="utf-8").splitlines()[n - 1]
    d = "experiments/D49_g6_offline/"
    assert "NO_RECORD_RERUN_RULE = \"rerun_required\"" in line(d + "g6_rerun.py", 110)
    assert "RERUN_MISMATCH_RULE = \"invalid_run\"" in line(d + "g6_rerun.py", 97)
    assert "TOLERANCES" in line(d + "g6_rerun.py", 98)
    assert "the executor receives X" in line("src/rubiknetic/g6/recolour.py", 66)
    assert "pilot_r2/logs/PILOT_DONE" in line(d + "s1_compile.sh", 64)
    assert "TA.STICKERS, TA.ENV" in line("experiments/E8_scored_g2/trials.py", 80) and "= False, False" in line(
        "experiments/E8_scored_g2/trials.py", 80)
    assert "def add_stickers" in line("experiments/D18_two_arm_m7/two_arm.py", 195)
    assert "def recolour" in line("experiments/D27_colour_reader/render.py", 53)


def test_the_pose_patch_touches_no_frozen_path():
    text = PATCH.read_text(encoding="utf-8")
    files = re.findall(r"^diff --git a/(\S+) b/\1$", text, flags=re.M)
    assert len(files) == 6 == text.count("diff --git ")
    src = (REPO / "experiments/E9_scored_g4/run.py").read_text(encoding="utf-8")
    frozen = next(ast.literal_eval(n.value) for n in ast.parse(src).body
                  if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "FROZEN_PATHS")
    assert len(frozen) > 60
    assert [f for f in files for z in frozen if f == z or f.startswith(z + "/")] == []
    readme = (PATCH.parent / "README.md").read_text(encoding="utf-8")
    assert hashlib.sha256(PATCH.read_bytes().replace(b"\r\n", b"\n")).hexdigest() in readme
