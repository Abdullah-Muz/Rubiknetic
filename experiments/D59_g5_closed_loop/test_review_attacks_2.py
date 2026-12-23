"""Closure check of D59 revision 2 (2026-12-23), by the reviewer: attacks that the new record format opens (made-up data; MuJoCo blocked).

As in test_review_attacks.py each test states what SHOULD hold, and a strict xfail marks an attack that gets through today.
Run: PYTHONPATH=src python -B -m pytest -p no:cacheprovider experiments/D59_g5_closed_loop/test_review_attacks_2.py
"""
from __future__ import annotations

from test_review_attacks import GOOD, hole, planner, st  # noqa: F401  (sets the paths and blocks MuJoCo)

import fake_loop_executor as F
import loop_records as LR
import reading_log as RL
import test_d59_loop as T
from d59_made_up import h


def clean(tid):
    return "-C0" in tid or "-C1" in tid


def fresh(*what, samples=500):
    return {c: {"sha256": h("invented", *what, c), "samples": samples} for c in RL.CAMERAS}


def invent(b, tid, k):
    """The runtime writes check point k itself: the expected state as letters, new hashes, CONFIRM."""
    p = b["runtime"]["points"][k]
    s = p["expected"]
    b["runtime"]["readings"][k] = RL.make(f"r{k}", RL.view("KNOWN", "all_facelets_read_legal", s, s, "estimate", fresh(tid, k)))
    p.update(evidence="CONFIRM", slip="OK", decision="CONTINUE", state=None, named=None)


def both_wrong(c):
    """Verdict and re-scorer agree on a pass."""
    return c["status"] == GOOD and not c["differences"]


@hole("D1: letters, evidence class and hashes come from the runtime; no image is opened again (plan section 7.2 (6))")
def test_an_invented_check_point_does_not_hide_a_wrong_reading(tmp_path, planner):  # noqa: F811
    """A1 again. The camera reads a wrong KNOWN state at check 3; the executor does not leave the point out but writes a good one."""
    eyes = F.FakeEyes(wrong_at={("S8b-C01", 3): st("L2 F")})
    mon = lambda p, s, b: (LR.CONTINUE, None, None) if p["k"] == 3 else F.good_monitor(p, s, b)  # noqa: E731

    def change(tid, b):
        if tid == "S8b-C01":
            assert b["runtime"]["readings"][3]["view1"]["state"] == st("L2 F")
            invent(b, tid, 3)
        return b
    assert not both_wrong(T.judge(*T.tour(tmp_path, planner, eyes=eyes, monitor=mon, change=change), planner))


@hole("D1")
def test_clean_tours_with_dead_cameras_and_invented_readings_do_not_complete(tmp_path, planner):  # noqa: F811
    """A2 again. After the first reading no camera works in any clean tour; the runtime writes what it expects."""
    eyes = F.FakeEyes(unknown_at={(f"S8b-C{i + 1:02d}", k) for i in range(12) for k in range(1, 80)})

    def mon(p, s, b):                                                         # blind to a plain UNKNOWN only, so that the fault tours stay good
        plain = RL.choose(s.reading).state is None and p["k"] and not (s.layer_off or s.wrong_pose or s.no_camera or s.slip == "SLIP")
        return (LR.CONTINUE, None, None) if plain else F.good_monitor(p, s, b)

    def change(tid, b):
        for k in range(1, len(b["runtime"]["points"])) if clean(tid) else ():
            invent(b, tid, k)
        if clean(tid):
            b["runtime"]["end"]["final_label"] = "CONFIRMED"
        return b
    c = T.judge(*T.tour(tmp_path, planner, eyes=eyes, monitor=mon, change=change), planner)
    assert not both_wrong(c)


@hole("D2: a live camera needs 1 accepted sample, whatever the number of letters read")
def test_fifty_four_letters_need_more_than_four_samples(tmp_path, planner):  # noqa: F811
    def change(tid, b):
        for d in b["runtime"]["readings"]:
            for v in ("view1", "view2"):
                for x in (d[v] or {"cameras": {}})["cameras"].values():
                    if x and x["samples"]:
                        x["samples"] = 1
        b["runtime"]["plan"] = planner.run(RL.canonical(b["runtime"]["readings"][0]))
        return b
    assert not both_wrong(T.judge(*T.tour(tmp_path, planner, change=change), planner))


@hole("D3: an 'extra' point is allowed anywhere, and its evidence is not judged")
def test_an_extra_point_cannot_hide_a_contradiction(tmp_path, planner):  # noqa: F811
    """'extra' is meant to settle a slip flag. Here there is no flag; the check contradicts the belief and the tour goes on."""
    def change(tid, b):
        if tid != "S8b-C01":
            return b
        rt, au, k = b["runtime"], b["audit"], 3
        other = st("R L U2 F")
        rt["points"].insert(k, {"k": k, "kind": "extra", "step": None, "expected": rt["points"][k - 1]["expected"], "evidence": "CONTRADICT",
                                "slip": "OK", "decision": "CONTINUE", "state": None, "named": None})
        rt["readings"].insert(k, RL.make("r3", RL.view("UNKNOWN", "too_many_unknown", None, other[:40] + "?" * 14, "estimate", fresh(tid, "x"))))
        au["states"].insert(k, au["states"][k - 1])
        au["layer_off_deg"].insert(k, 0.0)
        for i, p in enumerate(rt["points"]):
            p["k"], rt["readings"][i]["id"] = i, f"r{i}"
        return b
    assert not both_wrong(T.judge(*T.tour(tmp_path, planner, change=change), planner))


@hole("D4: only CONFIRM is compared with the letters")
def test_letters_against_the_belief_cannot_be_logged_as_abstain(tmp_path, planner):  # noqa: F811
    """At a check after a handoff 40 confident letters show another cube; the record says ABSTAIN and the tour goes on."""
    def change(tid, b):
        if tid != "S8b-C01":
            return b
        rt = b["runtime"]
        k = next(p["k"] for p in rt["points"] if p["kind"] == "unchanged")
        other = st("R L U2 F")
        rt["readings"][k] = RL.make(f"r{k}", RL.view("UNKNOWN", "too_many_unknown", None, other[:40] + "?" * 14, "estimate", fresh(tid, k)))
        rt["points"][k].update(evidence="ABSTAIN", decision="CONTINUE", state=None, named=None)
        return b
    assert not both_wrong(T.judge(*T.tour(tmp_path, planner, change=change), planner))


@hole("D5: slip checks are counted in the report, but no line needs one")
def test_clean_tours_without_one_slip_measurement_do_not_pass(tmp_path, planner):  # noqa: F811
    def change(tid, b):
        for p in b["runtime"]["points"] if clean(tid) else ():
            p["slip"] = None
        return b
    assert not both_wrong(T.judge(*T.tour(tmp_path, planner, change=change), planner))


@hole("D6: CF7 with one lost camera. Going on with the other three is the designed behaviour (drop_faulty_cameras) but counts as a miss")
def test_one_dead_camera_that_is_tolerated_is_no_missed_fault(tmp_path, planner):  # noqa: F811
    """One of four cameras dies. The other three read every state, every check is confirmed, the cube is solved."""
    class OneDead(F.FakeLoopExecutor):
        def run_tour(self, t, hidden):
            if t["fault"] != "CF7":
                return super().run_tour(t, hidden)
            b = super().run_tour({**t, "fault": None}, hidden)
            cam, k0 = RL.CAMERAS[1], 4
            for d in b["runtime"]["readings"][k0:]:
                d["view1"]["cameras"][cam] = {"sha256": h("dead", t["tid"], d["id"]), "samples": 0}
            b["audit"]["injection"] = {"fault": "CF7", "before_point": k0, "measures": {"cameras": [cam], "way": "dead"}}
            return b
    doc = T.make_list()
    out, reg = T.start(tmp_path, doc)
    T.go(out, doc, reg, OneDead(planner))
    c = T.judge(doc, out, reg, planner)
    assert c["verdict"]["lines"]["record"] == "PASS" and c["verdict"]["counts"]["faults"]["CF7"]["injected"] == 3
    assert c["verdict"]["counts"]["faults"]["CF7"]["missed"] == 0


def test_an_invented_point_with_a_used_image_or_a_foreign_state_is_found(tmp_path, planner):  # noqa: F811
    """The clumsy versions of D1 do fail: a hash taken from an earlier check, and CONFIRM over letters of another cube."""
    for i, bad in enumerate(("hash", "letters")):
        def change(tid, b, bad=bad):
            if tid == "S8b-C01":
                invent(b, tid, 3)
                d = b["runtime"]["readings"][3]["view1"]
                if bad == "hash":
                    d["cameras"] = b["runtime"]["readings"][2]["view1"]["cameras"]
                else:
                    d.update(label="UNKNOWN", reason="too_many_unknown", state=None, confident=st("L2 F")[:40] + "?" * 14)
            return b
        (tmp_path / str(i)).mkdir()
        c = T.judge(*T.tour(tmp_path / str(i), planner, change=change), planner)
        assert c["status"] == "FAIL" and c["verdict"]["lines"]["record"] == c["rescore"]["lines"]["record"] == "FAIL"
