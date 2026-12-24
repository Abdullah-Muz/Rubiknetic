"""Closing check of the D45 stage-0 readings, revision 2 (a651eda2..fc218cfd): the reviewer's cases. No MuJoCo, no D45 result (none exists).
The reviewer's three strict expected failures (N1 to N3) are normal tests since revision 3 of the page; its author removed no condition and added some.
The tables T2 and T3 have one more condition each since then, so there are 158 combinations instead of 118. FACT: what page and scorer do today."""
from __future__ import annotations

import importlib.util
import itertools
from pathlib import Path

import pytest

_spec = importlib.util.spec_from_file_location("d45_review_1", Path(__file__).with_name("test_d45_review_readings.py"))
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)
so, trial, good, PAGE = R.so, R.trial, R.good, R.T.D45 / "STAGE0_READINGS_BEFORE_RUN.md"


def page_tables() -> dict:
    """Read from the page alone: {table: (value names of its conditions, [(conditions, bold reading)])}."""
    out, name = {}, None
    for line in PAGE.read_text(encoding="utf-8").splitlines():
        if line.startswith("**T") and line[3] in "12345" and line[4] == ".":
            name = line[2:4]
            out[name] = []
        elif name and line.startswith("|") and not line.startswith("|---"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            bold = [i for i, c in enumerate(cells) if c.startswith("**") and c.endswith("**")]
            if bold:
                out[name].append((cells[:bold[0]], cells[bold[0]].strip("*")))
        elif line.startswith("<!-- tables of score_options.py: end"):
            name = None
    return out


def test_the_page_alone_gives_one_reading_for_each_of_the_158_combinations_and_the_scorer_the_same():
    values = {"T1": [("yes", "no"), ("drop", "held", "moved", "unclear"), ("known", "other", "none"), ("in time", "late", "unknown")], "T2": [("yes", "no")] * 6, "T3": [("yes", "no")] * 4,
              "T4": [("yes", "no")], "T5": [("yes", "no")] * 2}
    page, n = page_tables(), 0
    assert set(page) == set(values)
    for t, vs in values.items():
        for state in itertools.product(*vs):
            hit = [word for cond, word in page[t] if len(cond) == len(state) and all(c == "any" or x in c.split(" or ") for c, x in zip(cond, state))]
            assert len(hit) == 1 and so.pick(t, *state)[1] == hit[0], (t, state, hit)
            n += 1
    assert n == 158


def both(rows, name="present_rule_AD"):
    q = so.reading(rows)
    return q["approved_labels"][name]["reading"], q["with_height_rule"][name]["reading"]


def missed_but_unclear(root, tid, cls):
    r = trial(root, "ok_clear", tid=tid, cls=cls, change=R.brush)
    if (r["label_D45"], r["counts_as"]) != ("unclassified", "NOT STOPPED"):
        raise RuntimeError("the case was not set up")
    return r


def test_FACT_a_missed_drop_can_stand_only_in_the_column_that_does_not_count(tmp_path):
    """Reachable for A/D: four drops stopped in time and one missed drop that the approved labels call unclear."""
    assert both([*good(tmp_path, 4), missed_but_unclear(tmp_path, "A11", "AD")]) == ("SAYS NOTHING (fewer than 5 drops)", "UNSAFE")


# repaired: N1: a missed drop that the approved labels call unclear leaves 'adequate' standing in the column that counts (reachable in C0 only: A/D has just five one-layer trials)
def test_N1_adequate_does_not_stand_beside_a_missed_drop(tmp_path):
    five = [trial(tmp_path, "clear", tid=f"C{i}", cls="C0") for i in range(5)]
    a, h = both([*five, missed_but_unclear(tmp_path, "C0-13-1", "C0")], "present_rule_C0")
    if h != "UNSAFE":
        raise RuntimeError("the case was not set up")
    assert not a.startswith("ADEQUATE")
    assert a == "SAYS NOTHING (a missed or late drop is labelled unclear)"
    text = so.report([*five, missed_but_unclear(tmp_path / "b", "C0-13-1", "C0")])
    assert text.index("NOTHING STOPPED THIS DROP: C0-13-1") < text.index("| trial |")
    late = trial(tmp_path, "late", tid="C0-13-2", cls="C0", change=R.brush)            # stopped too late and labelled unclear: the same
    if (late["label_D45"], late["counts_as"]) != ("unclassified", "LATE"):
        raise RuntimeError("the case was not set up")
    assert both([*five, late], "present_rule_C0") == (a, "TOO SLOW")


# repaired: N2: 'needs the watch' is said although the watch did not stop these drops either
def test_N2_needs_the_watch_is_not_said_where_the_watch_failed_too(tmp_path):
    q = so.reading([trial(tmp_path, "rest_forever", tid=f"W{i}") for i in range(4)])["approved_labels"]
    if q["present_rule_AD"]["reading"] != "UNSAFE":
        raise RuntimeError("the case was not set up")
    assert q["needs_the_watch"]["reading"] != "NEEDS THE WATCH"
    assert q["needs_the_watch"]["drops"] == 0
    q = so.reading([*good(tmp_path, 4), trial(tmp_path, "rest_forever", tid="W9")])["approved_labels"]
    assert (q["present_rule_AD"]["reading"], q["needs_the_watch"]["reading"]) == ("UNSAFE", "SAYS NOTHING (a drop was not stopped at all)")      # nor "no sign"


# repaired: N3: a run in which the audit found a forbidden write to the simulation counts like any other
def test_N3_an_audit_violation_breaks_a_trial_off(tmp_path):
    r = trial(tmp_path, "clear", audit_violations=["qpos written"])
    assert r["counts_as_D45"] == "BROKE OFF"
    assert "qpos written" in r["broke"][0] and "qpos written" in so.report([r]) and so.reading([r])["approved_labels"]["present_rule_AD"]["drops"] == 0


def test_the_command_line_gives_no_adequate_without_the_first_comparison_run(tmp_path, capsys):
    """All 20 trials are there, five one-layer A/D drops stopped in time, but no folder of the first comparison run."""
    for x in so.STAGE0:
        c0 = x.startswith("C0")
        R.T.write_run(tmp_path, "held" if c0 else "clear", tid=x, cls="C0" if c0 else "AD", hold="c1" if c0 or x in ("A03", "A06", "A07", "A09", "A11") else "straddle")
    assert so.main(["--runs", str(tmp_path)]) == 0
    text = capsys.readouterr().out
    assert "identical: NOT FOUND | series ended: True" in text and "| present_rule_AD | SAYS NOTHING (series not ended) |" in text and "ADEQUATE" not in text


@pytest.mark.parametrize("lost_after_s,want", [(0.9, "SAYS NOTHING"), (1.1, "FAILS")])
def test_FACT_choice_C_fails_only_for_a_loss_after_the_record_of_a_stopped_tour_would_end(tmp_path, lost_after_s, want):
    import numpy as np

    def change(t, tips, z, s):
        s["H4|f"][:, 2] = 7.0
        end = float(s["H4|t"][-1]) + lost_after_s
        tips[t >= end, 2:] = 0.0
        z[t >= end] = np.maximum(300 - 4905 * (t[t >= end] - end) ** 2, 30)
    r = trial(tmp_path, "held", tid="C0-11-1", cls="C0", change=change)
    assert r["label_D45"] == "dropped" and so.reading([r])["approved_labels"]["choice_C"]["reading"] == want


@pytest.mark.parametrize("n,past,want", [(3, 3, "SAYS NOTHING (fewer than 4 drops)"), (4, 1, "NO SIGN"), (4, 2, "NEEDS THE WATCH"), (5, 1, "NO SIGN"), (5, 2, "NEEDS THE WATCH")])
def test_FACT_the_new_number_means_two_of_four_or_two_of_five(tmp_path, n, past, want):
    rows = [trial(tmp_path, "rest" if i < past else "clear", tid=f"S{i}") for i in range(n)]
    assert so.reading(rows)["approved_labels"]["needs_the_watch"]["reading"] == want


def test_breaking_off_after_a_good_row_gives_nothing(tmp_path):
    q = so.reading(good(tmp_path), ended=False)["approved_labels"]
    assert q["present_rule_AD"]["reading"] == "SAYS NOTHING (series not ended)" and not so.series_ended(good(tmp_path / "b"))


def test_no_value_of_S_is_singled_out(tmp_path):
    assert set(so.reading(good(tmp_path))["approved_labels"]["choice_B_AD"]) == {"b", "c1", "d", "e"}
