"""Draft v3.1: status, every number of its tables recomputed, its citations, and no G4 frozen path changed on this branch
for it. Text and arithmetic; MuJoCo blocked. Helpers from the v3 test (same time model)."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import ast  # noqa: E402
import math  # noqa: E402
import re  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import g6_camera_start as CS  # noqa: E402
import g6_go_rule as GO  # noqa: E402
import g6_interruptions as IN  # noqa: E402
import test_d49_prereg_draft_v3 as T  # noqa: E402

DOC = (HERE / "PHASE_6_G6_PREREGISTRATION_DRAFT_v3_1.md").read_text(encoding="utf-8")
hours, success, nums, QUIET, SLOW, BUSY = T.hours, T.success, T.nums, T.QUIET, T.SLOW, T.BUSY


def row(start):
    hit = [x for x in DOC.splitlines() if x.startswith("| " + start)]
    assert len(hit) == 1, (start, hit)
    return [c.strip().replace("**", "") for c in hit[0].strip("|").split("|")]


def test_status_and_marks():
    assert "DRAFT v3.1 — NOT IN FORCE. UNSCORED. Requires G4 sign-off" in DOC.splitlines()[2]
    table = dict(re.findall(r"^\| \*\*(V3-\d+)\*\* \|[^|]*\| (taken|open|recommended)", DOC, flags=re.M))
    assert list(table) == [f"V3-{i}" for i in range(1, 21)]
    for state, ident in re.findall(r"\[(OPEN|TAKEN|RECOMMENDED) (V3-\d+)", DOC):
        assert table[ident] == state.lower(), ident
    assert {k for k, v in table.items() if v == "recommended"} == {"V3-1", "V3-14", "V3-17"}      # the user answers these (rows page, questions 4 and 6)
    assert "recorded in the\ndecision log after PR3" in DOC.replace("**to be recorded", "to be recorded")


def test_machine_time():
    for start, x in (("S1 part 2: 3 short", (5, 0)), ("P: 3 short", (3, 0)), ("L: 1 long", (0, 1)),
                     ("**Preparation together**", (8, 1)), ("Stage S: 10 + 1", (11, 0)), ("Stage R: 30 + 1", (0, 31)),
                     ("**Registered runs together**", (11, 31)), ("**Everything**", (19, 32)), ("Saved if the first", (0, 20))):
        for cell, v in zip(row(start)[1:], (QUIET, SLOW)):
            h = hours(*x, v)
            assert nums(cell) == [round(h)] + ([round(h / 24, 1)] if "day" in cell else []), (start, cell, h)
    assert nums(row("One short solve")[1]) == [round(hours(1, 0, QUIET), 1), round(hours(0, 1, QUIET), 1)]
    assert "11.2 days at quiet speed, 21.2 days at 1.9 times slower" in DOC and "1.4 machine-days at quiet speed, 2.6 days" in DOC


def test_compile_time_and_caps():
    c = {k: [T.mean(T.OPS[k]) * s / 3600 for s in (24.2, 32.2)] for k in T.OPS}
    for start, s, r in (("S1 part 1: 10 short + 2 long", 10, 2), ("Preparation: 6 short", 6, 1), ("Stage S: 10 |", 10, 0),
                        ("Stage R: 30 |", 0, 30), ("**Together**", 26, 33)):
        assert nums(row(start)[1]) == [round(s * c["S"][i] + r * c["R"][i], 1) for i in (0, 1)], start
    assert [round(10 * c["S"][i] + 30 * c["R"][i]) for i in (0, 1)] == [23, 31]
    assert math.ceil(hours(10, 0, SLOW) + 10 * c["S"][1] * 1.9) == 71 and math.ceil(hours(0, 30, SLOW) + 30 * c["R"][1] * 1.9) == 418
    assert round(hours(5, 1, SLOW)) == 43 <= 60 and hours(3, 0, SLOW) <= 20
    assert max(6 * c["S"][1] + c["R"][1], 10 * c["S"][1] + 2 * c["R"][1]) <= 9 and 10 * c["S"][1] + 30 * c["R"][1] <= 40
    assert 9 * hours(1, 0, SLOW) + hours(1, 0, BUSY) <= 71 and 29 * hours(0, 1, SLOW) + hours(0, 1, BUSY) <= 418


def test_go_rule_tables():
    cells = row("Operations begun")[1:]
    assert [int(c.split()[0]) for c in cells] == [100, 150, 200, 300, 350, 399]
    assert [int(c) for c in row("Failures allowed")[1:]] == [GO.allowed_failures(int(c.split()[0])) for c in cells]
    plan = [50] * 6 + [99]
    stop = [100 * (1 - GO.pass_probability(plan, 0.01, e)) for e in (0, 0.25, 0.5, 1)]
    poor = [100 * GO.pass_probability(plan, 0.04, e) for e in (0, 0.25, 0.5, 1)]
    mid = [GO.pass_probability(plan, 0.02, e) for e in (0, 1)]
    r = row("**Go rule: 6 short + 1 long**")
    assert nums(r[1]) == [round(min(stop)), round(max(stop))] == [5, 9] and nums(r[2]) == [round(min(poor)), round(max(poor))] == [1, 4]
    assert 0.35 <= min(mid) and max(mid) <= 0.55
    assert nums(r[3]) == [round(hours(6, 1, v)) for v in (QUIET, SLOW)]
    for m, d in ((3, 0), (5, 1), (6, 1)):
        w = row({3: "v3: 1 pass in 3", 5: "1 pass in 5", 6: "1 pass in 6"}[m])
        s = {p: (1 - p) ** 99.35 for p in (0.01, 0.04)}
        assert nums(w[1]) == [round(100 * (1 - s[0.01]) ** m, d)] and nums(w[2]) == [round(100 * (1 - (1 - s[0.04]) ** m), d)]
        assert nums(w[3]) == [round(hours(0, m, v)) for v in (QUIET, SLOW)]
    total = [1 - (1 - max(stop) / 100) * (1 - (1 - read * success(0.01, "R")) ** 10) for read in (1.0, 0.8)]
    assert [round(100 * x) for x in total] == [9, 11]


def test_reliability_rows():
    for start, n in (("today (0 of 141)", 141), ("after a PR3 pass", 282), ("**when G6 may start", 846)):
        p = 1 - 0.05 ** (1 / n)
        assert [nums(c)[0] for c in row(start)[1:]] == [round(100 * p, 2)] + [round(100 * success(p, k), 1) for k in "SR"]


def test_the_text_and_the_code_state_the_same_rules():
    assert (IN.START_FREE_GB, IN.START_STABLE_S, IN.PAUSE_BELOW_GB, IN.STOP_BELOW_GB, IN.SAMPLE_S, IN.MAX_ATTEMPTS) == (
        6.0, 600, 2.0, 1.0, 30, 2)
    assert "at least 6 GB available, stable for 10 minutes" in DOC and "every 30 s, every 5 s below 3 GB" in DOC and "Below 2 GB" in DOC
    assert (IN.FAST_BELOW_GB, IN.FAST_S, IN.WINDOW_S, IN.OWN_LEAK_FACTOR, IN.PAUSE_MAX_S) == (3.0, 5, 60.0, 1.5, 6 * 3600)
    assert (GO.PLANNED_SOLVES, GO.MIN_OPS) == (7, 200) and "at least 200 operations" in DOC and "all seven solves" in DOC.replace("\n", " ")
    assert round(100 * (GO.pass_probability([50] * 6 + [99], 0.01, 1.0) - GO.pass_probability([50] * 6 + [99], 0.01, 1.0, min_ops=300))) > 35
    for reason in ("start_not_read", "start_reading_illegal"):
        assert reason in CS.FAILED_REASONS and reason in DOC
    import g6_go
    assert (g6_go.SHORT_TURNS, g6_go.LONG_TURNS) == ((8, 10), (16, 30)) and "(8 to 10, 16 to 30)" in DOC and "Every further set needs the user's row" in DOC
    flat = " ".join(DOC.split())                                        # the fixed words of the user's row, and the switches: the same in both
    assert g6_go.USER_YES.format("preparation set 2") in flat and "APPROVED (USER DECISION yyyy-mm-dd)" in flat
    assert all(f"`{s}`" in flat for names in g6_go.SWITCHES.values() for s in names) and sum(map(len, g6_go.SWITCHES.values())) == 5
    assert all(w in flat for w in ("set 1 is complete but has no result", "without a repair", "not running list", "G-32", "G-9", "`seed_audit.py`", "item 7", "item 9"))
    assert "up to about 8 % over two sets" in DOC and "up to about 8 %" in GO.TWO_SETS_NOTE
    built = DOC.split("1. **Finish all planned code.**", 1)[1].split("2. **Machine checks", 1)[0].count(": **built**")
    assert built == sum(g6_go.PLANNED.values())                          # the draft and the list name the same number of built items
    line = (HERE / "g6_exec.py").read_text(encoding="utf-8")
    assert "the runner refuses an uncompiled trial" in line             # a camera list cannot be started today


def test_no_g4_frozen_path_belongs_to_this_work():
    files = ["src/rubiknetic/g6/pose_log.py", "src/rubiknetic/g6/seq_tour_adapter.py", "experiments/D53_g6_s1_tools/real_start.py"] + [
        f"experiments/D49_g6_offline/{f}" for f in ("g6_exec.py", "g6_rescore.py", "g6_combined.py", "g6_integrity.py", "g6_runner.py",
                                                    "g6_pose_rescore.py", "g6_camera_start.py", "g6_go_rule.py", "g6_interruptions.py")]
    assert all((HERE.parents[1] / f).is_file() for f in files)
    src = (HERE.parents[1] / "experiments/E9_scored_g4/run.py").read_text(encoding="utf-8")
    frozen = next(ast.literal_eval(n.value) for n in ast.parse(src).body
                  if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "FROZEN_PATHS")
    assert [f for f in files for z in frozen if f == z or f.startswith(z + "/")] == []


def test_the_citations_of_the_earlier_drafts_still_hold():
    """The changes of v3.1 moved no line that draft v2 section 13 cites (those anchors are tested elsewhere)."""
    for f, n, token in (("g6_exec.py", 105, "RUN_STOP_REASONS"), ("g6_exec.py", 790, "G4_RESERVED_SEEDS"), ("g6_runner.py", 51, "DECLARED_HOLD"),
                        ("g6_runner.py", 63, "MEM_FLOOR_GB"), ("g6_rescore.py", 89, "OUT_OF_SCOPE"), ("g6_rescore.py", 1118, "def compare"),
                        ("g6_integrity.py", 104, "CODE_FILES"), ("g6_integrity.py", 867, "check_reproduced"), ("g6_rerun.py", 110, "rerun_required")):
        assert token in (HERE / f).read_text(encoding="utf-8").splitlines()[n - 1], (f, n)
