"""Tests of the freeze test procedure's grouping and checks (tools/freeze_groups.py, tools/freeze_tests.sh; P-187 #16 a,
P-188 D-5 a and T-split). No test here runs the procedure itself or builds a MuJoCo model."""
from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("freeze_groups", REPO / "tools" / "freeze_groups.py")
FG = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(FG)


def test_six_groups_partition_the_test_files():
    gr = FG.groups()
    assert list(gr) == ["G1", "G2", "G3", "REST", "PLANS", "OFFLINE"]
    assert gr["G1"] == ["tests/test_scored_m7.py"] and gr["G2"] == ["tests/test_scored_g2.py"]
    assert gr["G3"] and all(Path(f).name.startswith("test_g3_") for f in gr["G3"])
    assert {"tests/test_g3_env.py", "tests/test_g3_residual.py", "tests/test_g3_train.py"} <= set(gr["G3"])
    assert not any(Path(f).name.startswith("test_g3_") for f in gr["REST"])
    assert "tests/test_freeze_groups.py" in gr["REST"] and "tests/test_g4_selfcheck.py" in gr["REST"]
    assert FG.partition_problems(gr) == []
    assert sorted(f for fs in gr.values() for f in fs) == sorted(FG.test_files() + list(FG.EXTRA_REST) + list(FG.PLANS_FILES)
                                                               + [f for f in FG.OFFLINE_FILES if not f.startswith("tests/")])
    assert gr["OFFLINE"] == list(FG.OFFLINE_FILES) == ["experiments/D36_pilot_report/test_report.py",          # P-190
                                                       "experiments/D36_pilot_report/test_pr2_report.py",      # P-200 (4)
                                                       "tests/test_d45_inject.py"]
    own = {f for f in sum(gr.values(), []) if re.search(r'^    assert "mujoco" not in sys\.modules', (REPO / f).read_text(encoding="utf-8"), re.M)}
    assert own == set(FG.OFFLINE_FILES)                              # every file that asks its own process is where it can hold (others ask a child process)
    assert FG.EXTRA_REST == ("experiments/D36_pilot_report/test_pr2_progress.py",             # P-200 (4)
                             "experiments/E9_scored_g4/test_fill_rev3_pilot.py")
    assert gr["REST"][-len(FG.EXTRA_REST):] == list(FG.EXTRA_REST)
    assert gr["PLANS"] == ["experiments/D64_scored_plan_checks/test_d64_plan_checks.py",                # P-278
                           "experiments/E9_scored_g4/test_fill_scored_trials.py"]
    assert not set(FG.PLANS_FILES) & set(FG.outside_testpaths())
    assert not set(FG.EXTRA_REST) & set(FG.outside_testpaths()) and FG.outside_testpaths()  # the rest are listed only


def test_partition_problems_are_found(tmp_path):
    (tmp_path / "tests").mkdir()
    for n in ("test_scored_m7.py", "test_scored_g2.py", "test_g3_a.py", "test_x.py"):
        (tmp_path / "tests" / n).write_text("")
    gr = FG.groups(tmp_path)
    assert FG.partition_problems(gr, tmp_path) == []
    bad = {**gr, "REST": []}
    assert set(FG.partition_problems(bad, tmp_path)) == {"group REST has no file", "tests/test_x.py is in no group"}
    dup = {**gr, "G1": gr["G1"] + ["tests/test_x.py"]}
    assert FG.partition_problems(dup, tmp_path) == ["tests/test_x.py in groups G1 and REST"]


def test_g1_and_g2_files_are_the_frozen_gate_tests():
    """G2's test file is a G2 frozen path; G1's is the frozen M7 runner's own test file (CI runs it alone)."""
    assert '"tests/test_scored_g2.py"' in (REPO / "experiments/E8_scored_g2/run.py").read_text(encoding="utf-8")
    ci = (REPO / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "pytest -rs tests/test_scored_m7.py" in ci and "pytest -rs tests/test_scored_g2.py" in ci


def test_every_env_read_in_tests_is_known_and_every_gate_is_used():
    found = FG.scan_env()
    assert FG.unknown_env(found) == {}, FG.unknown_env(found)
    assert set(FG.GATE_ENV) <= set(found), set(FG.GATE_ENV) - set(found)        # no stale gate
    assert all(v == "1" for v in FG.GATE_ENV.values())
    assert {"G2_REQUIRE_SCENE", "G3_SLOW", "RUBIKNETIC_SLOW", "RUBIKNETIC_VERIFY_G2", "G4_SELFCHECK_REAL_SIM"} == set(
        FG.GATE_ENV)


def test_the_names_of_g6_are_known_in_g6s_own_files_only():
    """"P", "N" and "PATH" are too general for the whole repository: a gate of another test file with such a name must still be met."""
    assert not set(FG.G6_ENV) & (set(FG.GATE_ENV) | set(FG.NON_GATE_ENV))
    own = "experiments/D49_g6_offline/test_d49_exec.py"
    for name in FG.G6_ENV:
        assert FG.unknown_env({name: [f"{own}:1"]}) == {}
        assert FG.unknown_env({name: [f"{own}:1", "tests/test_g4_verdict.py:7"]}) == {name: ["tests/test_g4_verdict.py:7"]}
        assert FG.unknown_env({name: [f"{own}:1"]}, run={own}) == {name: [f"{own}:1"]}               # such a file in a group: its switches are gates there
        assert FG.unknown_env({name: ["experiments/D49_g6_offline_2/test_x.py:1"]})
    assert not [f for f in sum(FG.groups().values(), []) if f.startswith(FG.G6_FOLDERS)]


def test_env_scan_pattern():
    p = "os."                                   # split, so the repository scan does not read these lines as env reads
    lines = (p + 'environ.get("A_1")', p + "environ['B']", p + 'getenv("C", "x")', p + 'environ [ "D" ]',
             'environ.get("NO")')
    hits = [m.group(1) for line in lines for m in FG.ENV_READ.finditer(line)]
    assert hits == ["A_1", "B", "C", "D"]


def test_script_sets_exactly_the_gates():
    sh = (REPO / "tools" / "freeze_tests.sh").read_text(encoding="utf-8")
    exported = next(x for x in sh.splitlines() if x.startswith("export G2_REQUIRE_SCENE"))
    assert sorted(exported.split()[1:]) == sorted(f"{k}={v}" for k, v in FG.GATE_ENV.items())
    assert 'GROUP_NAMES="G1 G2 G3 REST PLANS OFFLINE"' in sh and " ".join(FG.GROUPS) == "G1 G2 G3 REST PLANS OFFLINE"
    assert "--no-optional-locks" in sh and "-p no:cacheprovider" in sh


def test_script_parses():
    subprocess.run(["bash", "-n", str(REPO / "tools" / "freeze_tests.sh")], check=True)


def _junit(path: Path, tests: int, failures=0, errors=0, skipped=0) -> Path:
    cases = "".join(f'<testcase classname="t" name="c{i}">{"<skipped/>" if i < skipped else ""}</testcase>'
                    for i in range(tests))
    path.write_text(f'<?xml version="1.0"?><testsuites><testsuite name="pytest" tests="{tests}" failures="{failures}" '
                    f'errors="{errors}" skipped="{skipped}">{cases}</testsuite></testsuites>')
    return path


def test_summary_fails_on_any_skip_failure_error_or_empty_group(tmp_path, capsys):
    ok = _junit(tmp_path / "junit_G1.xml", 3)
    assert FG.junit_counts(ok) == {"tests": 3, "failures": 0, "errors": 0, "skipped": 0, "passed": 3, "skipped_ids": []}
    assert FG.main(["summarize", str(ok)]) == 0
    assert "PASS" in capsys.readouterr().out
    for kw in ({"skipped": 1}, {"failures": 1}, {"errors": 1}):
        bad = _junit(tmp_path / f"junit_{next(iter(kw))}.xml", 3, **kw)
        assert not FG.clean(FG.junit_counts(bad))
        assert FG.main(["summarize", str(ok), str(bad)]) == 1
    assert "skipped: t::c0" in capsys.readouterr().out
    assert FG.main(["summarize", str(_junit(tmp_path / "junit_empty.xml", 0))]) == 1


def test_collection_guard_blocks_model_building():
    """In a separate process (the guard patches mujoco for the whole process): every model-building entry point raises
    and is recorded; no model is built."""
    if importlib.util.find_spec("mujoco") is None:
        pytest.fail("mujoco is a core dependency")
    code = ("import importlib.util, json, sys\n"
            f"s = importlib.util.spec_from_file_location('fg', {str(REPO / 'tools' / 'freeze_groups.py')!r})\n"
            "fg = importlib.util.module_from_spec(s); s.loader.exec_module(fg)\n"
            "att = fg.block_model_building()\n"
            "import mujoco\n"
            "res = []\n"
            "for f in (lambda: mujoco.MjModel.from_xml_string('<mujoco/>'), lambda: mujoco.MjModel.from_xml_path('x'),\n"
            "          lambda: mujoco.MjSpec().compile()):\n"
            "    try:\n"
            "        f(); res.append('built')\n"
            "    except RuntimeError as e:\n"
            "        res.append('blocked' if 'blocked' in str(e) else 'other')\n"
            "print(json.dumps({'res': res, 'att': att}))\n")
    out = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, check=True).stdout
    r = json.loads(out.strip().splitlines()[-1])
    assert r["res"] == ["blocked"] * 3
    assert r["att"] == ["MjModel.from_xml_string", "MjModel.from_xml_path", "MjSpec.compile"]
