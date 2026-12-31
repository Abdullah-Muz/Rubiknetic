"""The tours of the blind test are fixed by their numbers (blind_slide_test.py, repaired on 2026-12-31). Records, manifest and plans are made up; no stored record is opened. No MuJoCo."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
import pytest  # noqa: E402

import blind_slide_test as B  # noqa: E402
import expected_slide as X  # noqa: E402

T = X.Table.load()
TABLE = json.loads(X.TABLE.read_text())
KINDS = sorted(T.rows)
PLAN = b'{"ops": [], "steps": []}'
SHA = hashlib.sha256(PLAN).hexdigest()
BLOCK = "G4-1"


def trial(n, exp=BLOCK, hold="c1", fault=None):
    return {"exp": exp, "tid": f"s{n}", "seed": n, "hold": hold, "fault": fault, "plan": f"plans/seq_{n}.json", "plan_sha256": SHA}


class Run:
    """A made-up run: 20 clean tours, two with a planned fault. ``carries``: how many carries each tour has; all lie at their usual place."""

    def __init__(self, tmp, monkeypatch, carries=5):
        self.dir, self.n, self.beside, self.opened = tmp / BLOCK, carries, {}, []
        self.dir.mkdir()
        self.man = {"commit": "abc", "trials": [trial(n) for n in reversed(range(33000, 33020))] + [trial(33500, "G4-2", fault="TF1"), trial(33501, "G4-2", fault="TF1")]}
        for x in self.man["trials"]:
            if x["exp"] == BLOCK:
                self.write(x["tid"])
        monkeypatch.setattr(B, "carries_of", self.carries_of)

    def write(self, tid, **change):
        rec = {"trial_id": tid, "hold": "c1", "fault": None, "void": False, "manifest_commit": "abc", "plan_sha256": SHA, "ops": ["carry"] * self.n, "safe_stop": None, "phase_end_core_pose": {"H0": {}}}
        rec = {k: v for k, v in {**rec, **change}.items() if v != "GONE"}
        (self.dir / f"{tid}.json").write_text(json.dumps(rec))

    def carries_of(self, rec, plan):
        assert plan == json.loads(PLAN)
        self.opened.append(rec["trial_id"])
        off = self.beside.get(rec["trial_id"], 0.0)
        return [{"kind": KINDS[i % 5], "mm": T.rows[KINDS[i % 5]][0] + [off, 0, 0], "deg": T.rows[KINDS[i % 5]][1], "tour": rec["trial_id"], "phase": f"C2_carry#{i}", "lost": False} for i in range(self.n)]

    def look(self, read=lambda path: PLAN):
        return B.look(self.dir, self.man, TABLE, T, read)


@pytest.fixture
def run(tmp_path, monkeypatch):
    return Run(tmp_path, monkeypatch)


FIRST, NEXT = [f"s{n}" for n in range(33000, 33010)], [f"s{n}" for n in range(33010, 33020)]


def test_the_first_ten_by_number_and_no_others(run):
    out = run.look()
    assert out["result"] == "PASS" and out["named"] == FIRST == run.opened and out["not_usable"] == {} and out["tours"] == 10 and out["carries"] == 50


def test_the_next_ten_only_for_too_few_carries(tmp_path, monkeypatch):
    few = Run(tmp_path, monkeypatch, carries=3)
    out = few.look()
    assert out["result"] == "PASS" and out["named"] == FIRST + NEXT and out["tours"] == 20 and out["carries"] == 60


# ---- gap 1: a void start --------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("change, says", [({"void": True, "phase_end_core_pose": "GONE"}, "void start"), ({"void_start": True, "phase_end_core_pose": "GONE"}, "void start"),
                                          ({"phase_end_core_pose": "GONE"}, "phase_end_core_pose"), ({"phase_end_core_pose": {}}, "phase_end_core_pose")])
def test_a_void_start_is_named_and_makes_the_test_incomplete(run, change, says):
    run.write("s33004", **change)
    out = run.look()
    assert out["result"] == "INCOMPLETE" and list(out["not_usable"]) == ["s33004"] and says in out["not_usable"]["s33004"][0] and out["tours"] == 9


# ---- gap 2: no tour is left out silently, none takes the place of another --------------------------------------------------------------------------------
@pytest.mark.parametrize("what", ["crash", "no hold", "no record", "broken file", "another commit", "another tour's record"])
def test_a_named_tour_that_cannot_be_used_is_named_and_not_replaced(run, what):
    f = run.dir / "s33009.json"
    if what == "crash":                                                              # as run.py exception_record plus metadata: no hold, no poses, no plan path
        f.write_text(json.dumps({"harness_exception": "Traceback ...", "fail_reasons": ["x"], "trial_id": "s33009", "manifest_commit": "abc", "plan_sha256": SHA}))
    elif what == "no record":
        f.unlink()
    elif what == "broken file":
        f.write_text('{"trial_id": "s33')
    else:
        run.write("s33009", **{"no hold": {"hold": "GONE"}, "another commit": {"manifest_commit": "def"}, "another tour's record": {"trial_id": "s33008"}}[what])
    out = run.look()
    assert out["result"] == "INCOMPLETE" and list(out["not_usable"]) == ["s33009"] and out["named"] == FIRST and not set(NEXT) & set(run.opened), out
    assert {"crash": "harness_exception", "no hold": "no field hold", "no record": "no record", "broken file": "cannot be read", "another commit": "another commit", "another tour's record": "trial_id s33008"}[what] in " ".join(out["not_usable"]["s33009"])


def test_an_incomplete_ten_with_few_carries_does_not_open_the_next(tmp_path, monkeypatch):
    few = Run(tmp_path, monkeypatch, carries=3)
    few.write("s33000", hold="GONE")
    out = few.look()
    assert out["result"] == "INCOMPLETE" and out["named"] == FIRST and "s33010" not in few.opened


def test_what_is_seen_to_fail_stays_a_fail(run):
    run.write("s33000", hold="GONE")
    run.beside["s33003"] = 0.6
    out = run.look()
    assert out["result"] == "FAIL" and out["beside_the_line"][0][0] == "s33003" and list(out["not_usable"]) == ["s33000"]
    run.beside.clear()
    run.write("s33005", safe_stop={"op": 4, "state": "UNKNOWN", "reason": "carry loss suspected"})
    assert run.look()["result"] == "FAIL" and run.look()["cube_lost_in"] == [("s33005", "operation 4")]


def test_a_tour_that_stopped_counts_up_to_its_stop(run):
    run.write("s33002", safe_stop={"op": 0, "state": "KNOWN", "reason": "x"})
    assert run.look()["result"] == "PASS"


def test_an_error_while_reading_the_carries_is_no_way_out(run, monkeypatch):
    def broken(rec, plan):
        if rec["trial_id"] == "s33001":
            raise KeyError("A")
        return run.carries_of(rec, plan)
    monkeypatch.setattr(B, "carries_of", broken)
    out = run.look()
    assert out["result"] == "INCOMPLETE" and "KeyError" in out["not_usable"]["s33001"][0]


def test_a_run_with_too_few_tours_and_one_whose_tours_made_the_table(run):
    run.man["trials"] = run.man["trials"][-10:]                                       # eight clean tours are left
    out = run.look()
    assert out["result"] == "INCOMPLETE" and "names only 8" in out["not_usable"]["the run"][0]
    run.man["trials"] = [trial(n) for n in range(28163, 28173)]
    assert run.look()["result"] == "NOT A BLIND TEST"


# ---- gap 3: the plan's checksum ---------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("where", ["record", "manifest", "file"])
def test_another_plan_is_refused(run, where):
    if where == "record":
        run.write("s33006", plan_sha256="0" * 64)
    if where == "manifest":
        next(x for x in run.man["trials"] if x["tid"] == "s33006")["plan_sha256"] = "0" * 64
    with pytest.raises(B.Refused, match="record and the manifest" if where == "file" else f"not that of the {where}"):
        run.look(lambda path: PLAN + b" " if where == "file" and "33006" in path else PLAN)


# ---- from the command line -----------------------------------------------------------------------------------------------------------------------------------
def test_the_command_line(run, tmp_path, monkeypatch, capsys):
    repo = tmp_path / "repo"
    git = lambda *a: subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True).stdout.decode().strip()  # noqa: E731
    (repo / "plans").mkdir(parents=True)
    git("init", "-q")
    for x in run.man["trials"]:
        (repo / x["plan"]).write_bytes(PLAN)
    git("add", ".")
    git("commit", "-qm", "plans")
    run.man["commit"] = git("rev-parse", "HEAD")
    for n in range(33000, 33020):
        run.write(f"s{n}", manifest_commit=run.man["commit"])
    monkeypatch.setattr(B, "settings_of_run", lambda man, repo: {})
    monkeypatch.setattr(sys, "argv", ["x", "--records", str(run.dir), "--repo", str(repo)])

    def say():
        (tmp_path / "MANIFEST.json").write_text(json.dumps(run.man))
        return B.main(), json.loads(capsys.readouterr().out)
    code, out = say()
    assert code == 0 and out["result"] == "PASS" and out["named"] == FIRST
    run.write("s33007", manifest_commit=run.man["commit"], hold="GONE")
    code, out = say()
    assert code == 2 and out["result"] == "INCOMPLETE" and "s33007" in out["not_usable"]
    run.write("s33007", manifest_commit=run.man["commit"], plan_sha256="0" * 64)
    code, out = say()
    assert code == 2 and out["result"] == "REFUSED" and "s33007" in out["why"][0]
    run.write("s33007", manifest_commit=run.man["commit"])
    next(x for x in run.man["trials"] if x["tid"] == "s33007")["plan"] = "plans/not_there.json"
    code, out = say()
    assert code == 2 and out["result"] == "REFUSED" and "not in git" in out["why"][0]


def test_the_real_reader_finds_its_fields_in_a_made_up_record():
    """``carries_of`` itself: a stored PLAN of an old round, the cube always at the same place in the hand. Every carry of the plan is found, with a known way of the hand and no slide."""
    import carry_slide_study as C
    f = next((HERE.parent / "D28_g4_planner/results/compiled/pilot_r2").glob("seq_*.json"))
    plan = json.loads(f.read_bytes())
    s = C.build_schedule({"ops": plan["ops"], "steps": plan["steps"], "fail": None}, C.S.SOLVED)
    at = {"p_mm": [0.0, 0.0, 171.5], "R": np.eye(3).tolist()}
    got = B.carries_of({"trial_id": "s1", "phase_end_core_pose": {p.name: {"t": 0.0, "A": at, "B": at} for p in s.phases}}, plan)
    assert 0 < len(got) <= sum(o["op"] == "carry" for o in plan["ops"]) and all(np.linalg.norm(r["mm"]) < 1e-9 and r["lost"] is False for r in got)
