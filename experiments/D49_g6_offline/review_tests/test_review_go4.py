"""Check of the go-rule repairs (27cc059a): the reviewer's own cases, not part of the suite. MuJoCo blocked, no process is crashed. A strict
expected failure states the behaviour asked for; FACT tests record what the program does. See REVIEW_V31_CODE.md, last section."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import g6_go as GO  # noqa: E402
import g6_integrity as GI  # noqa: E402
import test_d49_go as TG  # noqa: E402
from test_d49_go import prep  # noqa: E402,F401
from test_d49_interruptions import case, fixture_list  # noqa: E402,F401
from test_review_go3 import Repo  # noqa: E402


def open_(what):
    return pytest.mark.xfail(strict=True, reason=f"REVIEW_V31_CODE repairs, finding {what}")


def one(prep, i, **trial):
    d = json.loads(json.dumps(prep.full))
    d["trials"] = [{**d["trials"][i], **trial}]
    d["config"]["pose_log"] = True
    return d


@open_("R1")
def test_R1_a_corrected_list_cannot_change_the_solution_of_an_announced_solve(prep):
    """Announced, run badly, registry taken back, withdrawn, announced again: same seeds, another solution and plan. That is another solve."""
    first = one(prep, 0)
    GO.announce(prep.reg, first, "now")
    GO.withdraw(prep.reg, first, "the list named a wrong cap", "now")
    with pytest.raises(GO.Refused):
        GO.announce(prep.reg, one(prep, 0, solution="R U F R U F", plan_sha256="1" * 64, plan_spec_sha256="2" * 64), "now")


@open_("R2")
def test_R2_the_scramble_of_a_machine_check_is_never_used_again(prep):
    """The seed is blocked, the scramble is not: another seed with another offset gives the same draw."""
    t = prep.full["trials"][0]
    GO.announce(prep.reg, one(prep, 0), "now", machine_check=True)
    rule = {**t["draw_rule"], "offset": t["draw_rule"]["offset"] - 1}
    with pytest.raises(GO.Refused):
        GO.announce(prep.reg, one(prep, 0, seed=t["seed"] + 1, draw_rule=rule), "now")


def test_FACT_machine_checks_have_no_limit_but_cannot_follow_or_become_a_preparation_list(prep):
    GO.announce(prep.reg, one(prep, 0), "now", machine_check=True)
    GO.announce(prep.reg, one(prep, 1), "now", machine_check=True)
    with pytest.raises(GO.Refused, match="never used again"):       # not relabelled afterwards
        GO.withdraw(prep.reg, one(prep, 0), "it is a preparation solve", "now")
        GO.announce(prep.reg, one(prep, 0), "now")
    GO.announce(prep.reg, one(prep, 2), "now")
    GO.withdraw(prep.reg, one(prep, 2), "the flag was forgotten", "now")
    with pytest.raises(GO.Refused, match="only before the first"):   # nor the other way round, not even after a withdrawal
        GO.announce(prep.reg, one(prep, 2), "now", machine_check=True)


def test_FACT_only_whole_assignments_of_the_five_switches_are_left_out():
    for f, names in GO.SWITCHES.items():
        text = (GO.HERE / f).read_text(encoding="utf-8")
        for n in names:
            assert GO.comparable(f, text) == GO.comparable(f, text + f"\n{n} = 'anything'\n")
        assert GO.comparable(f, text) != GO.comparable(f, text + "\nOTHER = 1\n")
    assert not any("RESUME_ENABLED" in (GI.REPO / f).read_text(encoding="utf-8") for f in GO.solve_files() if "/D49_" not in f and "/D53_" not in f)


def test_FACT_a_torn_line_never_covers_an_entry_that_was_committed_whole(tmp_path):
    reg = tmp_path / "reg.jsonl"
    g = Repo(tmp_path, [reg])
    one_, two, three = '{"n": 1}\n', '{"n": 2}\n', '{"n": 3}\n'
    reg.write_text(one_ + two), g.push()
    reg.write_text(one_ + '{"n": \n'), g.push()                   # the whole entry 2 is torn in a later commit ...
    for text in (one_, one_ + three, one_ + '{"n": 22}\n'):       # ... and then left out or altered
        reg.write_text(text), g.push()
        assert any("removed or changed" in p for p in GO.history_problems(reg, g)), text
    reg.write_text(one_ + two + three), g.push()
    seen: list = []
    assert any("removed or changed" in p for p in GO.history_problems(reg, g, damaged=seen))   # the altered version itself stays a fault
    assert any('{"n": ' in x for x in seen)
