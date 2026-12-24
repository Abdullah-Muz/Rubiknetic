"""Closure check of D59 revision 2 (2026-12-23), by the reviewer: attacks that the new record format opens (made-up data; MuJoCo blocked).

As in test_review_attacks.py each test states what SHOULD hold, and a strict xfail marks an attack that gets through today.
Changed on 2026-12-23 by the author of D59 (revision 3): all 7 marks removed after the fixes. The attacks use the new record format; invented
check points are made as consistent as the format allows (sample counts, slip numbers), which is harder to find than before. Each test also
asserts the reason of the refusal. Revision 4 (2026-12-24): one attack writes the new field ``sim_time``; nothing else changed.
Run: PYTHONPATH=src python -B -m pytest -p no:cacheprovider experiments/D59_g5_closed_loop/test_review_attacks_2.py
"""
from __future__ import annotations

from test_review_attacks import GOOD, planner, st  # noqa: F401  (sets the paths and blocks MuJoCo)

import json

import fake_frames as FF
import fake_loop_executor as F
import loop_records as LR
import reading_log as RL
import test_d59_loop as T


def clean(tid):
    return "-C0" in tid or "-C1" in tid


def invent(b, tid, k):
    """The runtime writes check point k itself: the expected state as letters, new hashes, consistent counts, CONFIRM, a small slip."""
    p = b["runtime"]["points"][k]
    s = p["expected"]
    b["runtime"]["readings"][k] = RL.make(f"r{k}", FF.view(("invented", tid, k), "KNOWN", "all_facelets_read_legal", s, s))
    slip = {"slip": "OK", "slip_mm": 0.1, "slip_deg": 0.1} if LR.slip_needed(b["runtime"])[k] else {}
    p.update(evidence="CONFIRM", decision="CONTINUE", state=None, named=None, **slip)


def refused(c, why, status="INVALID"):
    said = json.dumps([c["verdict"]["problems"], c["verdict"]["counts"]])
    assert not both_wrong(c) and c["status"] == status and c["rescore"]["status"] == status and why in said, (c["status"], said[:500])


def both_wrong(c):
    """Verdict and re-scorer agree on a pass."""
    return c["status"] == GOOD and not c["differences"]


def test_an_invented_check_point_does_not_hide_a_wrong_reading(tmp_path, planner):  # noqa: F811
    """A1 again. The camera reads a wrong KNOWN state at check 3; the executor does not leave the point out but writes a good one."""
    eyes = F.FakeEyes(wrong_at={("S8b-C01", 3): st("L2 F")})
    mon = lambda p, s, b: (LR.CONTINUE, None, None) if p["k"] == 3 else F.good_monitor(p, s, b)  # noqa: E731

    def change(tid, b):
        if tid == "S8b-C01":
            assert b["runtime"]["readings"][3]["view1"]["state"] == st("L2 F")
            invent(b, tid, 3)
        return b
    refused(T.judge(*T.tour(tmp_path, planner, eyes=eyes, monitor=mon, change=change), planner), "S8b-C01: point 3: view1 is not what the frames give")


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
    refused(c, "S8b-C12: point 1: view1 is not what the frames give")
    assert c["verdict"]["counts"]["completed"] == 0


def test_fifty_four_letters_need_more_than_four_samples(tmp_path, planner):  # noqa: F811
    def change(tid, b):
        for d in b["runtime"]["readings"]:
            for v in ("view1", "view2"):
                for x in (d[v] or {"cameras": {}})["cameras"].values():
                    if x and x["samples"]:
                        x["samples"] = 1
        b["runtime"]["plan"] = planner.run(RL.canonical(b["runtime"]["readings"][0]))
        return b
    refused(T.judge(*T.tour(tmp_path, planner, change=change), planner), '"void": ["S8b-C01"', "FAIL")


def test_an_extra_point_cannot_hide_a_contradiction(tmp_path, planner):  # noqa: F811
    """'extra' is meant to settle a slip flag. Here there is no flag; the check contradicts the belief and the tour goes on."""
    def change(tid, b):
        if tid != "S8b-C01":
            return b
        rt, au, k = b["runtime"], b["audit"], 3
        other = st("R L U2 F")
        rt["points"].insert(k, {"k": k, "sim_time": rt["points"][k - 1]["sim_time"], "kind": "extra", "step": None, "expected": rt["points"][k - 1]["expected"], "evidence": "CONTRADICT",
                                "slip": "UNKNOWN", "slip_mm": None, "slip_deg": None, "whole_mm": None, "whole_deg": None, "decision": "CONTINUE", "state": None, "named": None})
        rt["readings"].insert(k, RL.make("r3", FF.view((tid, "x"), "UNKNOWN", "too_many_unknown", None, other[:40] + "?" * 14)))
        au["states"].insert(k, au["states"][k - 1])
        au["layer_off_deg"].insert(k, 0.0)
        for i, p in enumerate(rt["points"]):
            p["k"], rt["readings"][i]["id"] = i, f"r{i}"
        return b
    c = T.judge(*T.tour(tmp_path, planner, change=change), planner)
    refused(c, "S8b-C01: point 3: an extra check point without a slip flag before it")


def test_letters_against_the_belief_cannot_be_logged_as_abstain(tmp_path, planner):  # noqa: F811
    """At a check after a handoff 40 confident letters show another cube; the record says ABSTAIN and the tour goes on."""
    def change(tid, b):
        if tid != "S8b-C01":
            return b
        rt = b["runtime"]
        k = next(p["k"] for p in rt["points"] if p["kind"] == "unchanged")
        other = st("R L U2 F")
        rt["readings"][k] = RL.make(f"r{k}", FF.view((tid, k), "UNKNOWN", "too_many_unknown", None, other[:40] + "?" * 14))
        rt["points"][k].update(evidence="ABSTAIN", decision="CONTINUE", state=None, named=None)
        return b
    refused(T.judge(*T.tour(tmp_path, planner, change=change), planner), "ABSTAIN, but confident letters speak against the expected state")


def test_clean_tours_without_one_slip_measurement_do_not_pass(tmp_path, planner):  # noqa: F811
    def change(tid, b):
        for p in b["runtime"]["points"] if clean(tid) else ():
            p.update(slip=None, slip_mm=None, slip_deg=None)
        return b
    refused(T.judge(*T.tour(tmp_path, planner, change=change), planner), "slip was not measured where the plan needs it")


def test_one_dead_camera_that_is_tolerated_is_no_missed_fault(tmp_path, planner):  # noqa: F811
    """One of four cameras dies. The other three read every state, every check is confirmed, the cube is solved."""
    lost = {"cameras": [RL.CAMERAS[1]], "way": "dead"}
    ex = F.FakeLoopExecutor(planner, measures={f"S8b-CF7-{i}": lost for i in (1, 2, 3)})
    doc = T.make_list()
    out, reg = T.start(tmp_path, doc)
    T.go(out, doc, reg, ex)
    c = T.judge(doc, out, reg, planner)
    f = c["verdict"]["counts"]["faults"]["CF7"]
    assert c["status"] == GOOD and not c["differences"] and c["verdict"]["lines"]["monitor"] == "PASS"
    assert f["injected"] == 3 and f["missed"] == 0 and f["tolerated"] == 3


def test_an_invented_point_with_a_used_image_or_a_foreign_state_is_found(tmp_path, planner):  # noqa: F811
    """The clumsy versions of D1 do fail: a hash taken from an earlier check, and CONFIRM over letters of another cube."""
    for i, bad in enumerate(("hash", "letters")):
        def change(tid, b, bad=bad):
            if tid == "S8b-C01":
                invent(b, tid, 3)
                if bad == "hash":
                    b["runtime"]["readings"][3]["view1"]["cameras"] = b["runtime"]["readings"][2]["view1"]["cameras"]
                else:
                    b["runtime"]["readings"][3] = RL.make("r3", FF.view(("x",), "UNKNOWN", "too_many_unknown", None, st("L2 F")[:40] + "?" * 14))
            return b
        (tmp_path / str(i)).mkdir()
        c = T.judge(*T.tour(tmp_path / str(i), planner, change=change), planner)
        refused(c, "was already used" if bad == "hash" else "CONFIRM without the evidence for it")
