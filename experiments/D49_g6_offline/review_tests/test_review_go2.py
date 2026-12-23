"""Closure check of g6_go.py (ec37f1e4): new attack tests, not part of the suite. MuJoCo blocked, FAKE executor, no process is crashed.
A strict expected failure states the behaviour asked for. See REVIEW_V31_CODE.md, last section."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import g6_go as GO  # noqa: E402
import test_d49_go as TG  # noqa: E402
from test_d49_go import prep  # noqa: E402,F401
from test_d49_interruptions import case, fixture_list  # noqa: E402,F401


def open_(what):
    return pytest.mark.xfail(strict=True, reason=f"REVIEW_V31_CODE go closure, finding {what}")


@open_("Y1")
def test_Y1_a_bad_set_that_was_never_committed_can_be_deleted(tmp_path):
    """The gate of every real preparation start is history_problems(committed=False)."""
    def git(*a):
        return subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True,
                              text=True).stdout.rstrip("\n")
    git("init", "-q", "-b", "work")
    git("commit", "-qm", "start", "--allow-empty")
    reg = tmp_path / "reg.jsonl"
    reg.write_text("bad run 1\nbad run 2\n")
    second_start = GO.history_problems(reg, git, False)         # run 1 was never committed: the next start should say so
    reg.unlink()
    fresh_start = GO.history_problems(reg, git, False)
    assert second_start or fresh_start


@open_("Y2")
def test_Y2_a_repair_inside_a_set_without_new_set_has_a_way_out(prep, monkeypatch):
    """Run 1 on the old code, then a repair, then run 2; the operator forgot --new-set. Run 1 is INVALID for good (test V1)."""
    a, b, _ = TG.good(prep)
    one, _two = prep.run_list(a), prep.run_list(b)
    real = GO._manifest
    monkeypatch.setattr(GO, "_manifest", lambda run: {**real(run), "commit": "old" if run["folder"].endswith(one.name) else "newhead"})
    assert GO.new_set(prep.reg, "the verdict misread a retry", "now", TG.REPAIR)["set"] == 2


@open_("Y3")
def test_Y3_a_comment_is_not_a_repair(prep):
    class Comment(TG.FakeGit):
        def __call__(self, *a):
            out = super().__call__(*a)
            return out + "# a note\n" if a[0] == "show" and a[1].startswith("newhead:") else out
    a, _b, _ = TG.good(prep)
    prep.run_list(a)
    with pytest.raises(GO.Refused):
        GO.new_set(prep.reg, "a repair of the verdict", "now", Comment())


@open_("Y4")
def test_Y4_the_controller_or_its_freeze_is_compared_at_the_start(prep):
    a, b, _ = TG.good(prep)
    prep.run_list(a), prep.run_list(b)
    s = prep.go()["system"]
    assert any("seq_tour.py" in f for f in s["code_compared"]) or any("freeze" in k for k in s)
