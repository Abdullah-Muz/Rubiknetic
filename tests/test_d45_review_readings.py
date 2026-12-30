"""Independent review of the D45 stage-0 readings (6815ee04): the reviewer's cases on made-up trials. No MuJoCo, no D45 result (none exists).
The reviewer's strict expected failures (H1, H2, M1 to M5) are normal tests since revision 2 of the page; the author of the page changed only how they reach the readings (they are now given per kind of
drop and per label rule) and added conditions, never removed one. See experiments/D45_drop_injection/REVIEW_STAGE0_READINGS_2026-12-24.md."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest

_spec = importlib.util.spec_from_file_location("d45_author_tests", Path(__file__).with_name("test_d45_score_options.py"))
T = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T)
so = T.so


def approved(rows):
    return so.reading(rows)["approved_labels"]


def trial(root, kind="clear", tid="A07", cls="AD", hold="c1", change=None, **rec_more):
    """The author's made-up trial, with changes to the arrays (t, tips, z, load by reference) and to the record before it is written."""
    make = T.fake

    def changed(*a, **kw):
        spec, rec, tr, names, s = make(*a, **kw)
        if change is not None:
            tips, z = tr[:, 3:7], tr[:, 13]
            change(tr[:, 0], tips, z, s)
        rec.update(rec_more)
        return spec, rec, tr, names, s
    T.fake = changed
    try:
        return so.score(so.load_run(T.write_run(Path(root) / tid, kind, tid=tid, cls=cls, hold=hold)))
    finally:
        T.fake = make


def good(root, n=5, hold="c1"):
    return [trial(root, "clear", tid=f"G{i}", hold=hold) for i in range(n)]


SEP = 22.0                                                              # when A lets go in the author's made-up trials


# ---- readings that nobody could misuse --------------------------------------------------------------------------------------------
def test_FACT_no_drop_can_ever_pass_the_test_of_choice_C():
    """R7 asks for a real drop during which B held the cube throughout. Every drop label needs 0.1 s without B's support inside the same window."""
    rng = np.random.default_rng(45)
    seen = 0
    for _ in range(3000):
        n = 200
        t = 0.005 * np.arange(n)
        tips = np.repeat(rng.choice([0.0, 0.1, 0.3, 5.0], size=(8, 4)), n // 8, axis=0)
        z = 0.3 - 0.001 * np.cumsum(np.repeat(rng.choice([0, 0, 0.4], size=8), n // 8))
        lab = so.inj.label_release(t, tips, z, np.zeros((n, 3)), np.repeat(np.eye(3)[None], n, 0), 0.0)
        tr = np.zeros((n, 14))
        tr[:, 0], tr[:, 3:7], tr[:, 13] = t, tips, z * 1e3
        lost = lab["label"] in so.LOSS or (lab["label"] == "unclassified" and so.height_rule(tr, 0.0) is not None)
        seen += lost
        assert not (lost and (tips[:, 2:] > so.inj.SUPPORT_N).all())
    assert seen > 300


# repaired: H1: 'the wording held on these' is printed although it could not have failed
def test_H1_choice_C_is_not_called_tested_by_a_case_that_cannot_fail(tmp_path):
    q = so.reading([trial(tmp_path, "closed", tid="C0-11-1", cls="C0")])
    for side in ("approved_labels", "with_height_rule"):
        assert q[side]["choice_C"]["reading"] != "TEST HELD ON THESE"
        assert q[side]["choice_C"]["reading"] == "SAYS NOTHING"


def lost_later(t, tips, z, s):
    """B holds the cube with both fingers, the wrist feels nothing, so the check stops; 1.3 s after the end of the release the cube is lost."""
    s["H4|f"][:, 2] = 7.0
    gone = t >= 26.2
    tips[gone, 2:] = 0.0
    z[gone] = np.maximum(300 - 4905 * (t[gone] - 26.2) ** 2, 30)


def test_H1_choice_C_can_now_fail_on_a_trial_that_can_be_produced(tmp_path):
    r = trial(tmp_path, "held", tid="C0-11-1", cls="C0", change=lost_later)
    assert r["label_D45"] == "dropped" and r["first_stop"][0] == "check" and r["B_held_evidence"]
    q = approved([r])["choice_C"]
    assert (q["reading"], q["excused_drops"]) == ("FAILS", ["C0-11-1"])


def test_H1_a_stop_at_a_cube_that_moved_in_B_speaks_against_choice_C(tmp_path):
    def moved(root, mm):
        make = T.write_run
        T.write_run = lambda *a, **kw: make(*a, shift_mm=mm, **kw)
        try:
            return trial(root, "held", tid="C0-10-1", cls="C0", change=lambda t, tips, z, s: s["H4|f"].__setitem__((slice(None), 2), 7.0))
        finally:
            T.write_run = make
    r = moved(tmp_path, 1.4)
    q = approved([r])["choice_C"]
    assert r["counts_as_D45"] == "MOVED IN B" and q["reading"] == "TOO GENEROUS" and q["excused_moved"][0][1] == pytest.approx(1.4)
    q = approved([moved(tmp_path / "b", 0.0)])["choice_C"]
    assert q["reading"] == "SAYS NOTHING" and q["excused_held"] == ["C0-10-1"]


def brush(t, tips, z, s):
    """The cube touches A's pads once more, 0.08 s after it began to fall, and then lies 30 mm lower."""
    z[:] = np.maximum(z, 270.0)
    tips[np.argmin(abs(t - (SEP + 0.08))), 0] = 0.8


# repaired: H2: only the added height rule makes this 'adequate'; the reading under the approved labels alone is not printed
def test_H2_the_reading_under_the_approved_labels_is_given_as_well(tmp_path):
    rows = [trial(tmp_path, "clear", tid=f"B{i}", change=brush) for i in range(5)]
    assert {r["label_D45"] for r in rows} == {"unclassified"}
    q = so.reading(rows)
    if not q["with_height_rule"]["present_rule_AD"]["reading"].startswith("ADEQUATE"):
        raise RuntimeError("the case was not set up")
    assert any("approved" in k or "D45" in k for k in q)
    assert q["counts"] == "approved_labels" and q["approved_labels"]["present_rule_AD"]["reading"].startswith("SAYS NOTHING")
    assert "present_rule_AD" in q["readings_that_differ"] and "(DIFFERS)" in so.report_reading(q)


def caught(t, tips, z, s):
    """The cube lies on B's lower finger, then B closes on it, 20 mm too low."""
    tips[t >= SEP + 2.5, 2:] = 20.0


def test_FACT_a_cube_that_falls_and_is_then_gripped_by_B_counts_as_a_drop_that_nothing_stopped(tmp_path):
    r = trial(tmp_path, "rest_forever", change=caught)
    assert (r["label"], r["sub_label"], r["present"]) == ("partial_load", "rests then held by B", "not stopped")
    assert approved([r])["present_rule_AD"]["reading"] == "UNSAFE"


# repaired: M1: the page does not name this outcome, so it could be read either way afterwards
def test_M1_the_page_says_what_a_cube_caught_by_B_means():
    page = (T.D45 / "STAGE0_READINGS_BEFORE_RUN.md").read_text(encoding="utf-8").lower()
    assert any(w in page for w in ("then held by b", "caught by b", "b then grips", "b closes on it"))


# repaired: M2: one overall word; a B-closed loss that DESIGN expects hides five A/D drops that were all stopped in time
def test_M2_kinds_of_drop_are_read_apart(tmp_path):
    rows = [*good(tmp_path), trial(tmp_path, "ok_clear", tid="C0-11-1", cls="C0")]
    q = approved(rows)
    assert any("AD" in k or "class" in k or "kind" in k for k in q if k.startswith("present"))
    assert "present_rule" not in q and (q["present_rule_AD"]["reading"], q["present_rule_C0"]["reading"]) == ("ADEQUATE FOR THE DROPS SEEN", "UNSAFE")


# repaired: M3: section 1 says that section 4 counts one-layer trials; the scorer says TOO SLOW because of a two-layer one
def test_M3_a_late_stop_with_two_layers_does_not_judge_the_one_layer_claim(tmp_path):
    for kind in ("late", "rest_forever", "rest"):                      # R1, R2 and R5 alike
        q = approved([*good(tmp_path / kind), *(trial(tmp_path / kind, kind, tid=f"A{i:02d}", hold="straddle") for i in (4, 5, 8, 10, 12))])
        assert q["present_rule_AD"]["reading"] != "TOO SLOW"
        assert q["present_rule_AD"]["reading"] == "ADEQUATE FOR THE DROPS SEEN" and q["needs_the_watch"]["reading"] == "NO SIGN" and len(q["two_layer_beside"]) == 5


def rests_unfelt(t, tips, z, s):
    s["H4_1|f"][:, 2] = 7.0                                              # the wrist feels nothing, so the check stops the robot


def test_FACT_a_stop_while_the_cube_still_lies_on_the_finger_says_nothing_here_and_failed_in_G4_before_P295(tmp_path):
    """No last contact exists: this page reads R4; criteria.tf5_latency gave NOT_CHECKABLE, and fault_criteria turned that into a failed tour.
    Since P-295 (after the run) the gate passes this case; the page keeps its words, section 9 names the change."""
    r = trial(tmp_path, "rest_forever", change=rests_unfelt)
    assert r["first_stop"][0] == "check" and r["present"] == "time not decidable"
    assert approved([*good(tmp_path), r])["present_rule_AD"]["reading"].startswith("SAYS NOTHING")
    page = (T.D45 / "STAGE0_READINGS_BEFORE_RUN.md").read_text(encoding="utf-8")
    assert "a scored fault tour would fail on it" in page                   # L3
    src = (T.REPO / "experiments/E9_scored_g4/criteria.py").read_text(encoding="utf-8")
    assert 'elif lat["status"] != "PASS":\n            out.append(_f("5.5 TF5-latency", "NOT_CHECKABLE: "' in src


# repaired: M4: a trial that broke off by itself, or was stopped for another reason, counts as 'nothing stopped the drop'
@pytest.mark.parametrize("more", [{"harness_error": "disk full"}, {"numerical_failures": ["warning"]}, {"safe_stop": {"reason": "carry loss suspected", "t": 24.0}}])
def test_M4_a_broken_off_trial_is_not_called_unsafe_without_a_word(tmp_path, more):
    r = trial(tmp_path, "rest_forever", **more)
    assert r["present"] != "not stopped" and r["present_D45"] in ("broke off", "other stop")
    q = approved([r])["present_rule_AD"]
    assert q["reading"].startswith("SAYS NOTHING") and "A07" in sum(q["trials"].values(), [])      # named, never unsafe


def chatter(t, tips, z, s):
    """The cube lies on B's lower finger as in the author's 'rest', but its contact breaks every 0.05 s."""
    on = (t >= SEP) & (t < SEP + 2.0)
    tips[on, 2] = np.where(((t[on] - SEP) / 0.05).astype(int) % 2 == 0, 0.6, 0.0)


# repaired: M5: resting or clear is decided by 0.1 s of unbroken finger contact, and with it 'adequate' or 'unsafe', although the watch stops both alike
def test_M5_a_trembling_contact_does_not_turn_adequate_into_unsafe(tmp_path):
    a, b = trial(tmp_path, "rest", tid="A07"), trial(tmp_path, "rest", tid="A09", change=chatter)
    if (a["present"], b["present"], b["first_stop"][0]) != ("in time", "in time", "watch"):
        raise RuntimeError("the case was not set up")
    four = good(tmp_path, 4)
    assert approved([*four, a])["present_rule_AD"]["reading"] == approved([*four, b])["present_rule_AD"]["reading"] == "ADEQUATE FOR THE DROPS SEEN"
    assert approved([*four, a])["needs_the_watch"]["reading"] == approved([*four, b])["needs_the_watch"]["reading"]
    assert a["came_to_rest"] and b["came_to_rest"]


def test_L2_three_of_three_drops_past_the_check_are_too_few(tmp_path):
    """Before revision 2 the scorer said False here, as if there were no sign."""
    assert approved([trial(tmp_path, "rest", tid=f"R{i}") for i in range(3)])["needs_the_watch"]["reading"] == "SAYS NOTHING (fewer than 4 drops)"


def test_FACT_only_five_one_layer_trials_open_from_above():
    d = json.loads((T.D45 / "trials_proposed.json").read_text(encoding="utf-8"))
    text = json.dumps(d)
    ad = [x for x in ("A03", "A06", "A07", "A09", "A11") if x in text]
    assert len(ad) == so.MIN_LOSSES                                       # 'adequate' needs all five to be drops, or drops in C0


# ---- the height rule ----------------------------------------------------------------------------------------------------------------
def test_the_added_rule_never_calls_a_cube_held_and_never_overrules(tmp_path):
    r = trial(tmp_path, "held", tid="C0-8-1", cls="C0", change=lambda t, tips, z, s: z.__setitem__(t > SEP, 290.0))
    assert r["label"] == r["label_D45"] == "held"                         # 10 mm lower but gripped by B all the time: the approved label stands


@pytest.mark.parametrize("sink,want", [(4.9, None), (5.1, "dropped")])
def test_FACT_the_limit_of_five_millimetres(sink, want):
    t = 0.005 * np.arange(200)
    tr = np.zeros((200, 14))
    tr[:, 0], tr[:, 13] = t, np.where(t > 0.3, 300 - sink, 300.0)
    got = so.height_rule(tr, 0.0)
    assert (got and got["label"]) == want
