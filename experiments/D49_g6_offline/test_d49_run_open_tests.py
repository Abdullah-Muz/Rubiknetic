"""run_open_tests.sh itself, in a made-up tree with three small test files. No planner, no MuJoCo. (REVIEW_WHOLE_PATH_2027-01-01.md in D69.)"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
pytestmark = pytest.mark.skipif(not sys.platform.startswith("linux"), reason="the script needs bash and free (WSL)")
NEVER_STOPS = "#!/bin/bash\necho '       total used free shared cache available'\necho 'Mem: 9 9 9 9 9 9000'\n"


@pytest.fixture
def tree(tmp_path):
    """(the script's tree, call): ``call(commit, *words)`` runs it as on that commit ("" = git gives no answer, "x-" = changed files)."""
    root, home, tools = tmp_path / "repo", tmp_path / "home", tmp_path / "bin"
    d49, d53 = root / "experiments/D49_g6_offline", root / "experiments/D53_g6_s1_tools"
    for d in (d49 / "probes", d49 / "review_tests", d53 / "probes", home, tools):
        d.mkdir(parents=True)
    text = (HERE / "run_open_tests.sh").read_text(encoding="utf-8")
    first = text[text.index('FIRST="'):text.index('"', text.index('FIRST="') + 7) + 1]
    (d49 / "run_open_tests.sh").write_text(text.replace(first, 'FIRST="one"'), encoding="utf-8")
    (d49 / "g6_guard.py").write_text("def call(*a, **k):\n    return None\n")
    good = "def test_x():\n    pass\n"
    for f in (d53 / "test_d53_whole_path.py", d49 / "test_d49_one.py", d49 / "probes/test_p.py", d53 / "probes/test_q.py", d49 / "review_tests/test_r.py"):
        f.write_text(good)
    (tools / "free").write_text(NEVER_STOPS)
    (tools / "wslpath").write_text('#!/bin/bash\necho "$2"\n')
    (tools / "git.exe").write_text('#!/bin/bash\ncase " $* " in *" rev-parse "*) [ -z "$MADE_UP" ] && exit 1; echo "${MADE_UP%-}";; *" status "*) [ "${MADE_UP%-}" = "$MADE_UP" ] || echo " M x";; *" ls-files "*) [ -z "$MADE_UP" ] || cat "$KNOWN";; esac\n')
    for f in tools.iterdir():
        f.chmod(0o755)
    known = tmp_path / "known"
    known.write_text("".join(f"{f.relative_to(root).as_posix()}\n" for f in root.rglob("test_*.py")))

    def call(commit="abc", *words):
        r = subprocess.run(["bash", str(d49 / "run_open_tests.sh"), *words], capture_output=True, text=True, timeout=300,
                           env={**os.environ, "HOME": str(home), "PATH": f"{tools}:{os.environ['PATH']}", "G6_PYTHON": sys.executable, "MADE_UP": commit, "KNOWN": str(known)})
        return r.returncode, r.stdout + r.stderr
    return d49, call


def test_all_good_ends_with_0_and_a_second_call_repeats_nothing(tree):
    _, call = tree
    code, text = call()
    assert code == 0 and text.count(" exit 0 |") == 5 and "NOT ALL" not in text and "MISSING" not in text, text
    code, text = call()
    assert code == 0 and " exit " not in text


def test_a_failed_file_ends_with_1_and_is_named(tree):
    d49, call = tree
    (d49 / "test_d49_one.py").write_text("def test_x():\n    assert False\n")
    code, text = call()
    assert code == 1 and "test_d49_one exit 1 |" in text and "1 files have not ended with 0 (not run, or failed): test_d49_one" in text


def test_a_file_that_git_knows_and_that_is_gone_is_named(tree):
    d49, call = tree
    (d49 / "review_tests/test_r.py").unlink()                                                # found by ls alone: nobody missed it before
    code, text = call()
    assert code == 1 and "MISSING" in text and "review_tests/test_r.py" in text


@pytest.mark.parametrize("body", ["import pytest\npytestmark = pytest.mark.skipif(True, reason='x')\ndef test_x():\n    pass\n", "import pytest\npytest.skip('x', allow_module_level=True)\n"])
def test_a_file_that_was_skipped_as_a_whole_is_not_good(tree, body):
    d49, call = tree
    (d49 / "test_d49_one.py").write_text(body)
    for _ in range(2):                                                                        # and it is asked again
        code, text = call()
        assert code == 1 and ("test_d49_one exit 0, BUT NO TEST RAN | 1 skipped" in text or "test_d49_one exit 5 |" in text) and "failed): test_d49_one" in text, text


@pytest.mark.parametrize("commit", ["abc-", ""])
def test_with_changed_files_an_older_good_end_is_not_taken_over(tree, commit):
    d49, call = tree
    assert call(commit)[0] == 0
    (d49 / "test_d49_one.py").write_text("def test_x():\n    assert False\n")
    code, text = call(commit)
    assert code == 1 and "test_d49_one exit 1 |" in text


def test_words_leave_files_out_and_that_is_said(tree):
    _, call = tree
    code, text = call("abc", "one")
    assert code == 0 and "NOT ALL OF IT: on this commit 4 files" in text


def test_a_file_that_only_asks_the_blocked_planner_is_named_and_does_not_spoil_the_end(tree):
    d49, call = tree
    (d49 / "test_d49_compiler_guard_data.py").write_text("import pytest\ndef test_x():\n    pytest.skip('BLOCKED: made up')\n")
    code, text = call()
    assert code == 0 and "test_d49_compiler_guard_data exit 0, BUT NO TEST RAN | 1 skipped" in text and "as expected: the planner is blocked" in text and "failed): test_d49_compiler_guard_data" in text, text
