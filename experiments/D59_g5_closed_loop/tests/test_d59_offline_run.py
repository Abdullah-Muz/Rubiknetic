"""W-11: guarded process, controls and verdict on a full made-up list of 60 states (no MuJoCo; made-up readings)."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

import camera_planner as CP
import offline_list as OL
import offline_run as OR
import offline_verdict as OV
import fake_frames as FF
import reading_log as RL
from frame_store import FrameStore
from frozen_reader import Picture
from rubiknetic.g5_scoring import attempts as A
from d59_made_up import full_list, known, reading, readings_for

WORKER_SRC = OR.WORKER.read_text(encoding="utf-8")


def make(folder: Path, lst=None, labels=None, readings=None, worker=OR.WORKER, n_unknown=10) -> Path:
    lst = lst or full_list()
    OR.prepare(folder, lst, labels or OL.labels(lst), readings if readings is not None else readings_for(lst, n_unknown))
    OR.declare(folder, registry_of(folder))
    OR.run(folder, worker, registry_of(folder))
    return folder


def registry_of(folder: Path) -> Path:
    return folder.with_name(folder.name + "_attempts.jsonl")


@pytest.fixture(scope="session")
def good(tmp_path_factory):
    return make(tmp_path_factory.mktemp("w11") / "good")


def in_process(planner, change=lambda k, res: res):
    """Stands in for ``start_worker`` in tests of the verdict alone (a real process costs about 10 s). Same files, no guard."""
    def start(readings, out, worker=None):
        out.mkdir(parents=True)
        raw = OR.read_folder(readings)
        for k, (n, b) in enumerate(raw.items()):
            (out / n).write_bytes(RL.canonical(change(k, planner.run(b))))
        (out / "WORKER.json").write_bytes(RL.canonical({"refused": [], "mujoco_blocked": True, "readings": len(raw)}))
        return 0
    return start


@pytest.fixture(scope="session")
def planner():
    return CP.PlanFromReading()


@pytest.fixture
def fast(monkeypatch, planner):
    monkeypatch.setattr(OR, "start_worker", in_process(planner))


def test_attempts_are_declared_and_not_repeated(fast, tmp_path):
    lst = full_list(4)
    reg = tmp_path / "reg.jsonl"
    for n in ("a", "b"):
        OR.prepare(tmp_path / n, lst, OL.labels(lst), readings_for(lst, 0))
    with pytest.raises(PermissionError):
        OR.run(tmp_path / "a", registry=reg)
    for n in ("a", "b"):
        OR.declare(tmp_path / n, reg)
        OR.run(tmp_path / n, registry=reg)
    with pytest.raises(ValueError):
        OR.declare(tmp_path / "a", reg)
    v = OV.judge(tmp_path / "b")
    assert v["status"] == "INVALID" and any("repeat attempt 2 of 2" in p for p in v["problems"]) and len(v["attempts"]["attempts"]) == 2
    lines = reg.read_bytes().splitlines(keepends=True)                    # hiding the first attempt breaks the chain
    reg.write_bytes(lines[1])
    assert OV.judge(tmp_path / "b")["status"] == "INVALID"


def failed(v) -> set:
    return {k for k, s in v["lines"].items() if s not in ("PASS", "NOT_DONE")}                # NOT_DONE: no frames were given


def reseal(run: Path) -> None:
    """Rewrites RUN.json after a change (what a careful cheat, or a consistent mistake, would do)."""
    info = json.loads((run / "RUN.json").read_bytes())
    info["scoring"] = {n: RL.sha256(b) for n, b in OR.read_folder(run / "scoring").items()}
    info["readings"] = {n: RL.sha256(b) for n, b in OR.read_folder(run / "readings").items()}
    info["passes"] = {p: {n: RL.sha256(b) for n, b in OR.read_folder(run / "passes" / p).items()} for p in OR.PASSES}
    (run / "RUN.json").write_bytes(RL.canonical(info))


def test_good_made_up_run_passes_every_line_but_is_not_a_result(good):
    v = OV.judge(good)
    assert v["status"] == "LINES_PASS_NOT_A_RESULT" and failed(v) == set(), v
    assert v["counts"]["known"] == 50 and v["counts"]["exchanged"] == 50 and v["evidence"].startswith("none")
    w = json.loads((good / "passes/main/WORKER.json").read_bytes())
    assert w["refused"] == [] and w["mujoco_blocked"] and w["readings"] == 60
    assert not [f for f in w["repo_files_opened"] if "D59" in f and Path(f).name not in
                ("camera_planner.py", "planner_adapter.py", "reading_log.py", "plan_worker.py")]


def test_offline_readings_are_made_again_from_the_frames(fast, tmp_path):
    """Made-up frames of 60 states. The wrong one is found although its reading, plan and hashes fit together."""
    lst = full_list()
    rd, reader, frames = [], FF.FakeReader(), []
    for wrong in (False, True):
        p = tmp_path / f"{wrong}.frames"
        store = FrameStore(p)
        rd = []
        for k, (i, s) in enumerate(sorted(OL.labels(lst)["labels"].items())):
            store.new_check(10.0 * (k + 1), {})
            pics = {}
            for c, im in FF.pictures((i,), "KNOWN", "all_facelets_read_legal", s, s).items():
                im, sha = store.frame(1, c, "metering", 10.0 * (k + 1), im)
                pics[c] = Picture(im, sha)
            rd.append(RL.make(i, reader.read(pics, {}).view if not (wrong and k == 7) else known(s, "invented")))
        store.close()
        frames.append(p.read_bytes())
    d = tmp_path / "r"
    OR.prepare(d, lst, OL.labels(lst), rd, frames[1])
    OR.declare(d, registry_of(d))
    OR.run(d, registry=registry_of(d))
    assert OV.judge(d)["lines"]["reread"] == "NOT_DONE"
    v = OV.judge(d, reader=reader)
    assert failed(v) == {"reread"} and v["counts"]["not_reread"] == ["r008"] and v["status"] == "FAIL"


def test_an_image_used_twice_fails(fast, tmp_path):
    lst = full_list()
    rd = readings_for(lst)
    rd[20]["view1"]["cameras"] = rd[50]["view1"]["cameras"]
    v = OV.judge(make(tmp_path / "twice", lst, None, rd))
    assert failed(v) == {"images"} and v["counts"]["images"][0].startswith("r051")


@pytest.mark.parametrize("n_unknown,ok", [(23, True), (24, False)])
def test_37_known_passes_36_fails(fast, tmp_path, n_unknown, ok):
    v = OV.judge(make(tmp_path / "r", n_unknown=n_unknown))
    assert v["counts"]["known"] == 60 - n_unknown
    assert (failed(v) == set()) is ok and (failed(v) == {"known"}) is not ok
    assert (v["status"] == "FAIL") is not ok


def test_wrong_label_planted_changes_no_plan_and_fails(good, tmp_path):
    """Label file only: INVALID. List and label file changed together: the reading is then 'wrong' and the verdict FAILS.
    In both cases every planning result is byte-identical to the good run."""
    lst = full_list()
    lab = OL.labels(lst)
    rd = readings_for(lst)
    other = OL.facelets_after(OL.moves_of({"id": "x", "seed": None, "moves": "F2 R' F2"}))
    bad_lab = {**lab, "labels": {**lab["labels"], "r020": other}}
    a = make(tmp_path / "a", lst, bad_lab, rd)
    assert OV.judge(a)["status"] == "INVALID"
    lst2 = json.loads(json.dumps(lst))
    lst2["states"][19]["moves"] = "F2 R' F2"
    b = make(tmp_path / "b", lst2, OL.labels(lst2), rd)
    v = OV.judge(b)
    assert v["status"] == "FAIL" and {"no_wrong", "solves"} <= failed(v) and v["counts"]["known_not_solved"] == ["r020"]
    for r in (a, b):
        assert OR.read_folder(r / "passes/main") == OR.read_folder(good / "passes/main")


def test_wrong_reading_planted_changes_that_plan_and_fails(good, tmp_path):
    lst = full_list()
    rd = readings_for(lst)
    wrong = OL.facelets_after(OL.moves_of({"id": "x", "seed": None, "moves": "F2 R' F2"}))
    rd[29] = reading("r030", wrong, "v1")
    r = make(tmp_path / "r", lst, None, rd)
    v = OV.judge(r)
    assert v["status"] == "FAIL" and v["counts"]["wrong_known_readings"] == ["r030/view1"]
    assert v["counts"]["known_not_solved"] == ["r030"]
    a, b = (OR.read_folder(x / "passes/main") for x in (good, r))
    assert [n for n in a if a[n] != b[n]] == ["r030.json"]
    assert json.loads(b["r030.json"])["read_state"] == wrong


def test_wrong_view2_or_fused_reading_fails_even_if_not_used(fast, tmp_path):
    lst = full_list()
    rd = readings_for(lst)
    lab = OL.labels(lst)["labels"]
    rd[40] = RL.make("r041", known(lab["r041"]), known(lab["r001"]), known(lab["r041"], "f", "fused"))
    v = OV.judge(make(tmp_path / "r", lst, None, rd))
    assert failed(v) == {"no_wrong"} and v["counts"]["wrong_known_readings"] == ["r041/view2"]


@pytest.fixture(scope="session")
def shared(planner, tmp_path_factory):
    """A complete run made without worker processes, used by all tests of altered files."""
    with pytest.MonkeyPatch.context() as m:
        m.setattr(OR, "start_worker", in_process(planner))
        return make(tmp_path_factory.mktemp("w11c") / "run")


@pytest.fixture
def change(shared):
    """change(relative path, new bytes or None): alters the shared run and puts it back after the test (copies are slow)."""
    old = {}

    def fn(rel, data):
        p = shared / rel
        old.setdefault(p, p.read_bytes() if p.exists() else None)
        if data is None:
            p.unlink()
        else:
            p.write_bytes(data)
    yield fn
    for p, b in old.items():
        if b is None:
            p.unlink(missing_ok=True)
        else:
            p.write_bytes(b)


def test_the_shared_run_is_valid(shared, fast):
    assert OV.judge(shared)["status"] == "LINES_PASS_NOT_A_RESULT"


@pytest.mark.parametrize("what", ["missing_reading", "missing_result", "altered_result", "altered_reading", "extra_reading",
                                  "foreign_file", "no_run_file", "altered_label", "missing_pass", "attempt_id"])
def test_missing_or_altered_files_are_invalid(shared, change, what):
    get = lambda rel: (shared / rel).read_bytes()  # noqa: E731
    p = "passes/main/r030.json"
    if what == "missing_reading":
        change("readings/r030.json", None)
    elif what == "missing_result":
        change(p, None)
    elif what == "altered_result":
        change(p, get(p).replace(b"PLAN", b"PLAM"))
    elif what == "altered_reading":
        change("readings/r030.json", get("readings/r031.json"))
    elif what == "extra_reading":
        change("readings/r061.json", get("readings/r030.json"))
    elif what == "foreign_file":
        change("note.txt", b"x")
    elif what == "no_run_file":
        change("RUN.json", None)
    elif what == "altered_label":
        change("scoring/labels.json", get("scoring/labels.json").replace(b"U", b"R", 1))
    elif what == "attempt_id":
        change("RUN.json", get("RUN.json").replace(b'"attempt_id":"', b'"attempt_id":"0'))
    else:
        for f in sorted((shared / "passes/repeat").iterdir()):
            change(f"passes/repeat/{f.name}", None)
    assert OV.judge(shared, recompute=False)["status"] == "INVALID"


def _reseal(shared, change):
    before = (shared / "RUN.json").read_bytes()
    reseal(shared)
    after = (shared / "RUN.json").read_bytes()
    (shared / "RUN.json").write_bytes(before)
    change("RUN.json", after)


def test_a_missing_state_hidden_by_a_new_run_file_is_incomplete(shared, change):
    change("readings/r030.json", None)
    for p in OR.PASSES:
        change(f"passes/{p}/r030.json", None)
    _reseal(shared, change)
    assert OV.judge(shared, recompute=False)["status"] == "INCOMPLETE"


def test_a_hand_made_plan_hidden_by_a_new_run_file_fails(shared, change, fast):
    for p in ("main", "repeat", "damaged_labels"):
        d = json.loads((shared / f"passes/{p}/r030.json").read_bytes())
        d["plan"]["cost"] = [0, 0]
        change(f"passes/{p}/r030.json", RL.canonical(d))
    _reseal(shared, change)
    v = OV.judge(shared)
    assert v["status"] == "FAIL" and failed(v) == {"recomputed", "exchanged"}


def test_a_short_or_doubled_list_does_not_pass(fast, tmp_path):
    lst = full_list(16)
    assert OV.judge(make(tmp_path / "s", lst, None, readings_for(lst, 0)))["status"] == "INCOMPLETE"
    lst = full_list()
    lst["states"][5]["moves"] = lst["states"][4]["moves"]
    assert OV.judge(make(tmp_path / "d", lst))["status"] == "INVALID"


def test_malformed_readings_are_void_and_one_is_too_many(fast, tmp_path):
    lst = full_list()
    OR.prepare(tmp_path / "r", lst, OL.labels(lst), readings_for(lst))
    (tmp_path / "r/readings/r050.json").write_bytes(b"{}")
    OR.declare(tmp_path / "r", registry_of(tmp_path / "r"))
    OR.run(tmp_path / "r", registry=registry_of(tmp_path / "r"))
    v = OV.judge(tmp_path / "r")
    assert v["counts"]["void"] == ["r050"] and failed(v) == {"void"}


def _worker(tmp_path, old, new) -> Path:
    """A changed copy of the worker, run from the real folder's modules."""
    assert old in WORKER_SRC
    src = WORKER_SRC.replace("HERE = os.path.dirname(os.path.realpath(__file__))", f"HERE = {str(OR.HERE)!r}").replace(old, new)
    p = tmp_path / "plan_worker.py"
    p.write_text(src, encoding="utf-8")
    return p


CALL = "res = planner.run(raw)\n"


def test_dummy_planners_fail(tmp_path, planner, monkeypatch):
    monkeypatch.setattr(OR, "start_worker", in_process(planner, lambda k, r: {**r, "action": "SAFE_STOP", "reason": "x", "plan": None}))
    v = OV.judge(make(tmp_path / "stop"))
    assert v["status"] == "FAIL" and {"solves", "exchanged"} <= failed(v)
    keep = planner.run(RL.canonical(reading("r1", OL.facelets_after(OL.parse("R U F")), "v1")))
    monkeypatch.setattr(OR, "start_worker", in_process(planner, lambda k, r: {**r, "plan": keep["plan"], "action": "PLAN"}))
    v = OV.judge(make(tmp_path / "keep"))
    assert v["status"] == "FAIL" and {"solves", "exchanged", "unknown"} <= failed(v)


PLANT = {
    "label_file": "open(os.path.join(guard.readings, '..', 'scoring', 'labels.json')).read()",
    "list_folder": "os.listdir(os.path.dirname(guard.readings))",
    "subprocess": "__import__('os').system('true')",
    "late_import": "import offline_list",
    "low_level_open": "os.open(os.path.join(guard.readings, '..', 'scoring', 'labels.json'), os.O_RDONLY)",
    "write_elsewhere": "open(os.path.join(guard.readings, 'x'), 'w')",
    "through_a_link": "open(os.path.join(guard.readings, 'link'))",
}


@pytest.mark.parametrize("what", sorted(PLANT))
def test_guard_refuses_a_planted_access(tmp_path, what):
    lst = full_list(4)
    run = tmp_path / "r"
    OR.prepare(run, lst, OL.labels(lst), readings_for(lst, 0))
    w = _worker(tmp_path, CALL, f"{PLANT[what]}\n            {CALL}")
    rd = run / "readings"
    if what == "through_a_link":                                       # the hook sees the real path behind the link
        (tmp_path / "plain").mkdir()
        for f in rd.iterdir():
            shutil.copy(f, tmp_path / "plain")
        rd = tmp_path / "plain"
        (rd / "zlink").symlink_to(run / "scoring/labels.json")
        w.write_text(w.read_text().replace("'link'", "'zlink'"))
    assert OR.start_worker(rd, tmp_path / "out", w) == 5
    assert not list((tmp_path / "out").glob("*.json"))


def test_guard_refuses_the_label_file_while_loading(tmp_path):
    lst = full_list(4)
    OR.prepare(tmp_path / "r", lst, OL.labels(lst), readings_for(lst, 0))
    w = _worker(tmp_path, "    import camera_planner as CP\n",
                "    open(os.path.join(guard.readings, '..', 'scoring', 'labels.json'))\n    import camera_planner as CP\n")
    assert OR.start_worker(tmp_path / "r/readings", tmp_path / "out", w) != 0
    assert not list((tmp_path / "out").iterdir())


def test_a_refused_access_makes_the_run_invalid(tmp_path):
    w = _worker(tmp_path, CALL, f"{PLANT['label_file']}\n            {CALL}")
    v = OV.judge(make(tmp_path / "r", worker=w), worker=w)
    assert v["status"] == "INVALID" and any("may not" in p for p in v["problems"])


def test_list_rules():
    with pytest.raises(PermissionError):
        OL.build(OL.REGISTERED, seeds=[1])
    for bad in ([34721], [34740], [34722, 34722], []):
        with pytest.raises(ValueError):
            OL.build(OL.DEVELOPMENT, seeds=bad)
    lst = OL.build(OL.DEVELOPMENT, seeds=list(OL.DEVELOPMENT_SEEDS))
    assert len(lst["states"]) == 18 and all(len(OL.moves_of(s)) == 3 for s in lst["states"])
    m = OL.written_sequences(60)
    assert len({OL.facelets_after(OL.moves_of({"id": "", "seed": None, "moves": x})) for x in m}) == 60
    assert OL.G5_FROZEN is False


def test_development_seed_states_are_all_solved_within_the_cap(fast, tmp_path):
    """DEVELOPMENT seeds, made-up perfect readings: the solver and planner handle all 18; still not a pass (18 < 60)."""
    lst = OL.build(OL.DEVELOPMENT, seeds=list(OL.DEVELOPMENT_SEEDS))
    r = make(tmp_path / "r", lst, None, readings_for(lst, 0))
    res = [json.loads(b) for n, b in OR.read_folder(r / "passes/main").items() if n != "WORKER.json"]
    assert len(res) == 18 and all(x["action"] == "PLAN" and len(x["plan"]["turns"]) == 3 for x in res)
    assert OV.judge(r)["status"] == "INCOMPLETE"
