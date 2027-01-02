"""The tours of the blind test are fixed by their numbers (blind_slide_test.py, repaired on 2026-12-31). Records, manifest and plans are made up,
but for one excerpt of a round 3 record (one of the tours that made the table). Nothing of round 4 is opened. No MuJoCo."""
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
BLOCK = B.BLOCK


def plan_bytes(carries):
    return json.dumps({"meta": {"moves": "R"}, "ops": [{"op": "turn", "move": "R"}] + [{"op": "carry"}] * carries, "steps": []}).encode()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def trial(n, plan, exp=BLOCK, hold="c1", fault=None):
    return {"exp": exp, "tid": f"s{n}", "seed": n, "hold": hold, "fault": fault, "plan": f"plans/seq_{n}.json", "plan_sha256": sha(plan)}


class Run:
    """A made-up scored run: 20 clean tours, two with a planned fault. ``carries``: how many carries each tour has; all lie at their usual place."""

    def __init__(self, tmp, monkeypatch, carries=5):
        self.dir, self.n, self.beside, self.opened, self.gone, self.ledger = tmp / BLOCK, carries, {}, [], {}, {}
        self.dir.mkdir()
        self.plan = plan_bytes(carries)
        self.man = {"commit": "abc", "mode": "scored", "trials": [trial(n, self.plan) for n in reversed(B.SEEDS)] + [trial(n, self.plan, "G4-2", fault="TF1") for n in (33500, 33501)]}
        for x in self.man["trials"]:
            if x["exp"] == BLOCK:
                self.write(x["tid"])
        monkeypatch.setattr(B, "carries_of", self.carries_of)

    def write(self, tid, in_ledger=True, **change):
        rec = {"trial_id": tid, "hold": "c1", "fault": None, "void": False, "manifest_commit": "abc", "plan_sha256": sha(self.plan), "plan_meta": {"moves": "R"}, "ops": ["turn:R"] + ["carry"] * self.n,
               "safe_stop": None, "phase_end_core_pose": {"H0": {}}}
        self.put(tid, json.dumps({k: v for k, v in {**rec, **change}.items() if v != "GONE"}).encode(), in_ledger)

    def put(self, tid, raw, in_ledger=True):
        (self.dir / f"{tid}.json").write_bytes(raw)
        if in_ledger:
            self.ledger[tid] = sha(raw)

    def carries_of(self, rec, plan):
        assert plan == json.loads(self.plan)
        tid = rec["trial_id"]
        self.opened.append(tid)
        off = self.beside.get(tid, 0.0)
        n = self.n - self.gone.get(tid, 0)
        return [{"kind": KINDS[i % 5], "mm": T.rows[KINDS[i % 5]][0] + [off, 0, 0], "deg": T.rows[KINDS[i % 5]][1], "tour": tid, "phase": f"C2_carry#{i}", "lost": False} for i in range(n)]

    def look(self, read=None):
        return B.look(self.dir, self.man, TABLE, T, read or (lambda path: self.plan), self.ledger)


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
        run.put("s33009", json.dumps({"harness_exception": "Traceback ...", "fail_reasons": ["x"], "trial_id": "s33009", "manifest_commit": "abc", "plan_sha256": sha(run.plan)}).encode())
    elif what == "no record":
        f.unlink()
    elif what == "broken file":
        run.put("s33009", b'{"trial_id": "s33')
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
    """Stopped at operation 3: the carries at 1 and 2 must be there, the others need not."""
    run.write("s33002", safe_stop={"op": 3, "state": "KNOWN", "reason": "x"})
    run.gone["s33002"] = 3
    out = run.look()
    assert out["result"] == "PASS" and out["found_and_planned"]["s33002"] == [2, 5] and out["carries"] == 47
    run.gone["s33002"] = 4
    assert run.look()["result"] == "INCOMPLETE" and "1 carries found, 2 expected" in run.look()["not_usable"]["s33002"][0]


# ---- another run (F1) ---------------------------------------------------------------------------------------------------------------------------------------
def test_only_the_named_run_is_taken_and_no_record_of_another_is_opened(run):
    good = json.loads(json.dumps(run.man))
    names = lambda e, f: [{**x, **f} if x["exp"] == e else x for x in good["trials"]]  # noqa: E731
    for change, says in (({"mode": "smoke"}, "'smoke'"), ({"trials": good["trials"][5:]}, "does not hold the tours"), ({"trials": [trial(n, run.plan) for n in range(28173, 28193)]}, "does not hold the tours"),
                         ({"trials": names(BLOCK, {"hold": "straddle"})}, "hold straddle"), ({"trials": names(BLOCK, {"fault": "TF4"})}, "fault TF4")):
        run.man = {**good, **change}
        out = run.look()
        assert out["result"] == "NOT A BLIND TEST" and any(says in w for w in out["why"]) and run.opened == [], change
    run.man = good
    elsewhere = run.dir.rename(run.dir.parent / "PR4")
    out = B.look(elsewhere, good, TABLE, T, lambda path: run.plan, run.ledger)
    assert out["result"] == "NOT A BLIND TEST" and "folder is PR4" in out["why"][0] and run.opened == []


# ---- what was seen is not lost (F2) ----------------------------------------------------------------------------------------------------------------------------
def test_refused_comes_before_the_first_carry_is_read(run):
    run.beside["s33003"] = 0.6
    run.write("s33006", plan_sha256="0" * 64)
    out = run.look()
    assert out["result"] == "REFUSED" and "s33006" in out["why"][0] and run.opened == [] and out["seen_before"] is None


def test_a_refused_second_ten_says_what_was_seen_in_the_first(tmp_path, monkeypatch):
    few = Run(tmp_path, monkeypatch, carries=3)
    few.write("s33015", plan_sha256="0" * 64)
    out = few.look()
    assert out["result"] == "REFUSED" and out["seen_before"]["carries"] == 30 and out["seen_before"]["named"] == FIRST == few.opened


@pytest.mark.parametrize("how", ["no poses", "poses that cannot be read"])
def test_a_lost_cube_counts_even_if_its_poses_cannot_be_read(run, monkeypatch, how):
    lost = {"safe_stop": {"op": 4, "state": "UNKNOWN", "reason": "carry loss suspected"}}
    run.write("s33005", **lost, **({"phase_end_core_pose": "GONE"} if how == "no poses" else {}))
    if how != "no poses":
        def broken(rec, plan):
            if rec["trial_id"] == "s33005":
                raise KeyError("A")
            return run.carries_of(rec, plan)
        monkeypatch.setattr(B, "carries_of", broken)
    out = run.look()
    assert out["result"] == "FAIL" and out["cube_lost_in"] == [("s33005", "operation 4")] and "s33005" in out["not_usable"]


# ---- a missing carry (F3), no number (F4) ------------------------------------------------------------------------------------------------------------------------
def test_a_carry_that_is_missing_in_a_finished_tour_is_noticed(run):
    run.gone["s33008"] = 1
    out = run.look()
    assert out["carries"] == 49 and out["result"] == "INCOMPLETE" and out["not_usable"] == {"s33008": ["4 carries found, 5 expected"]} and out["found_and_planned"]["s33008"] == [4, 5]


@pytest.mark.parametrize("field", ["mm", "deg"])
def test_no_number_in_a_carry_of_an_unknown_kind_never_passes(run, monkeypatch, field):
    """L3: one unknown kind in 50 carries may pass, but not without a number."""
    def odd(rec, plan, x=0.0):
        rows = run.carries_of(rec, plan)
        if rec["trial_id"] == "s33000":
            rows[0] = {**rows[0], "kind": None, field: np.array([x, 0, 0])}
        return rows
    monkeypatch.setattr(B, "carries_of", odd)
    assert run.look()["result"] == "PASS"
    monkeypatch.setattr(B, "carries_of", lambda rec, plan: odd(rec, plan, np.nan))
    out = run.look()
    assert out["result"] == "FAIL" and out["beside_the_line"][0][:2] == ("s33000", "C2_carry#0")


def test_carries_after_an_aimed_receive_are_reported_apart(run):
    """T2: receives of both arms are counted from 1, as in aim.py; an angle of zero is none."""
    ops = ["carry", "b_receive", "a_receive", "turn:R2", "carry", "carry", "b_receive", "a_receive", "carry", "b_receive", "a_receive", "carry"]
    assert B.aimed({"ops": ops, "aim": {"angles_deg": {"2": [0.5, 0, 0], "4": [0, 0, 0]}}}) == [False, True, True, False, False] and B.aimed({"ops": ops}) == [False] * 5
    run.beside["s33002"] = 0.3
    out = run.look()
    assert out["result"] == "PASS" and out["apart"]["others"] == {"carries": 50, "most_mm_deg": [0.3, 0.0]} and out["apart"]["after_an_aimed_receive"] == {"carries": 0, "most_mm_deg": []}


@pytest.mark.parametrize("error", [KeyError, RuntimeError, np.linalg.LinAlgError])
def test_any_error_in_one_tour_keeps_the_fail_of_another(run, monkeypatch, error):
    """L2: what was seen in the other tours is not lost."""
    def broken(rec, plan):
        if rec["trial_id"] == "s33008":
            raise error("x")
        return run.carries_of(rec, plan)
    monkeypatch.setattr(B, "carries_of", broken)
    run.beside["s33002"] = 0.6
    out = run.look()
    assert out["result"] == "FAIL" and "s33008" in out["not_usable"] and {x[0] for x in out["beside_the_line"]} == {"s33002"}


@pytest.mark.parametrize("field", ["mm", "deg"])
def test_a_value_that_is_no_number_never_passes(run, monkeypatch, field):
    def odd(rec, plan):
        rows = run.carries_of(rec, plan)
        if rec["trial_id"] == "s33000":
            rows[0][field] = np.array([np.nan, 0, 0])
        return rows
    monkeypatch.setattr(B, "carries_of", odd)
    out = run.look()
    assert out["result"] == "FAIL" and out["beside_the_line"][0][:2] == ("s33000", "C2_carry#0")


def test_an_error_while_reading_the_carries_is_no_way_out(run, monkeypatch):
    def broken(rec, plan):
        if rec["trial_id"] == "s33001":
            raise KeyError("A")
        return run.carries_of(rec, plan)
    monkeypatch.setattr(B, "carries_of", broken)
    out = run.look()
    assert out["result"] == "INCOMPLETE" and "KeyError" in out["not_usable"]["s33001"][0]


def test_a_run_whose_tours_made_the_table(run):
    out = B.look(run.dir, run.man, {**TABLE, "records_sha256": {**TABLE["records_sha256"], "s33012": "0" * 64}}, T, lambda path: run.plan, run.ledger)
    assert out["result"] == "NOT A BLIND TEST" and "s33012" in out["why"][0] and run.opened == []


# ---- gap 3: the plan's checksum ---------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("where, says", [("record", "plan_sha256 of the record"), ("manifest", "not that of the manifest"), ("file", "not that of the manifest"), ("ops", "ops of the record"), ("plan_meta", "plan_meta of the record"),
                                         ("ledger", "ledger"), ("not in the ledger", "ledger")])
def test_what_does_not_belong_together_is_refused(run, where, says):
    if where == "record":
        run.write("s33006", plan_sha256="0" * 64)
    if where == "manifest":
        next(x for x in run.man["trials"] if x["tid"] == "s33006")["plan_sha256"] = "0" * 64
    if where in ("ops", "plan_meta"):                                                # F5: what the tour itself wrote down from the plan it had loaded
        run.write("s33006", **{"ops": {"ops": ["turn:R'"] + ["carry"] * 5}, "plan_meta": {"plan_meta": {"moves": "R'"}}}[where])
    if where == "ledger":                                                            # F6
        run.write("s33006", in_ledger=False, wall_s=1.0)
    if where == "not in the ledger":
        del run.ledger["s33006"]
    out = run.look(lambda path: run.plan + b" " if where == "file" and "33006" in path else run.plan)
    assert out["result"] == "REFUSED" and says in out["why"][0] and "s33006" in out["why"][0] and run.opened == []


# ---- from the command line -----------------------------------------------------------------------------------------------------------------------------------
def test_the_command_line(run, tmp_path, monkeypatch, capsys):
    repo = tmp_path / "repo"
    git = lambda *a: subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True).stdout.decode().strip()  # noqa: E731
    (repo / "plans").mkdir(parents=True)
    git("init", "-q")
    for x in run.man["trials"]:
        (repo / x["plan"]).write_bytes(run.plan)
    git("add", ".")
    git("commit", "-qm", "plans")
    run.man["commit"] = git("rev-parse", "HEAD")
    again = lambda n, **k: run.write(f"s{n}", **{"manifest_commit": run.man["commit"], **k})  # noqa: E731
    for n in B.SEEDS:
        again(n)
    monkeypatch.setattr(B, "settings_of_run", lambda man, repo: {})
    monkeypatch.setattr(sys, "argv", ["x", "--records", str(run.dir), "--repo", str(repo)])
    monkeypatch.setattr(B, "DECIDES", (X.TABLE, sha(X.TABLE.read_bytes().replace(b"\r\n", b"\n"))))

    def say():
        (tmp_path / "MANIFEST.json").write_text(json.dumps(run.man))
        (tmp_path / "LEDGER.txt").write_text("".join(json.dumps({"exp": e, "tid": t, "sha256": s}) + "\n" for t, s in run.ledger.items() for e in (BLOCK,)) + json.dumps({"exp": "G4-2", "tid": "s33500", "sha256": "0"}) + "\n")
        code = B.main()
        out = json.loads(capsys.readouterr().out)
        return code, out["result"], out
    code, word, out = say()
    assert (code, word) == (0, "PASS") and out["named"] == FIRST and out["run_commit"] == run.man["commit"] and out["manifest_sha256"] == sha((tmp_path / "MANIFEST.json").read_bytes()) and out["table_sha256"] == B.DECIDES[1]
    assert out["old_table_decides_nothing"]["result"] == "PASS" and out["old_table_decides_nothing"]["table_sha256"] == B.BESIDE[1]
    plain = run.man["commit"]                                                        # found by the trial on round 4: a commit with a suffix, as run.py writes it for a practice round
    run.man["commit"] = plain + "+smoke"
    for n in B.SEEDS:
        again(n)
    assert say()[:2] == (0, "PASS")
    run.man["commit"] = plain
    for n in B.SEEDS:
        again(n)
    monkeypatch.setattr(B, "BESIDE", (tmp_path / "no table", "0"))                   # the old table never changes the result
    code, word, out = say()
    assert (code, word) == (0, "PASS") and out["old_table_decides_nothing"]["result"] == "ERROR"
    decides = B.DECIDES
    monkeypatch.setattr(B, "DECIDES", (decides[0], None))                            # not made yet, or not the frozen one
    run.opened.clear()
    code, word, out = say()
    assert (code, word) == (2, "NOT A BLIND TEST") and "old_table_decides_nothing" not in out and run.opened == []          # T1: the old table opens nothing either
    monkeypatch.setattr(B, "DECIDES", decides)
    run.beside["s33001"] = 0.6
    assert say()[:2] == (3, "FAIL")
    run.beside.clear()
    again(33007, hold="GONE")
    assert say()[:2] == (2, "INCOMPLETE")
    again(33007, plan_sha256="0" * 64)
    assert say()[:2] == (2, "REFUSED")
    again(33007)
    run.man["mode"] = "smoke"
    assert say()[:2] == (2, "NOT A BLIND TEST")
    run.man["mode"] = "scored"
    monkeypatch.setattr(B, "judge", lambda *a: 1 / 0)                               # F7: an error of the tool is no FAIL
    code, word, out = say()
    assert (code, word) == (2, "ERROR") and "ZeroDivisionError" in out["why"][0]
    monkeypatch.undo()
    monkeypatch.setattr(sys, "argv", ["x", "--records", str(tmp_path / "nowhere" / BLOCK), "--repo", str(repo)])
    assert B.main() == 2 and json.loads(capsys.readouterr().out)["result"] == "ERROR"


def round_3():
    raw = (HERE / "fixtures/pr3_plan_528163.json").read_bytes()
    return json.loads((HERE / "fixtures/pr3_record_excerpt_s28163.json").read_bytes()), raw, json.loads(raw)


def test_a_real_record_of_round_3_through_the_real_reader():
    """s28163, one of the tours that made the table: its plan is the recorded one, every carry of the plan is found, each of a known kind and at its usual place."""
    rec, raw, plan = round_3()
    assert sha(raw) == rec["plan_sha256"] and plan["meta"] == rec["plan_meta"] and rec["ops"] == [o["op"] + (":" + o["move"] if o["op"] == "turn" else "") for o in plan["ops"]]
    got = B.carries_of(rec, plan)
    assert len(got) == rec["ops"].count("carry") == 6 and B.missing_carries(rec, len(got)) is None
    out = B.judge(got, 1, T)
    assert out["unknown_share"] == 0 and out["beside_the_line"] == [] and out["cube_lost_in"] == [] and 0 < out["most_mm"] < 0.5
    name = next(p for p in rec["phase_end_core_pose"] if p.startswith("C2_carry"))
    del rec["phase_end_core_pose"][name]                                             # F3 on real data: the reader itself says nothing
    short = B.carries_of(rec, plan)
    assert len(short) < 6 and B.missing_carries(rec, len(short)) == f"{len(short)} carries found, 6 expected"


def test_a_real_record_of_round_3_with_one_carry_shifted():
    """The cube 0.6 mm further in the hand from the first carry on, for as long as this grasp lasts: beside the line."""
    rec, _, plan = round_3()
    import carry_slide_study as C
    first = next(g for g in C.looks(rec, plan) if any(x["carried"] for x in g))
    i = next(n for n, x in enumerate(first) if x["carried"])
    for x in first[i:]:
        rec["phase_end_core_pose"][x["phase"]]["A"]["p_mm"][0] += 0.6
    out = B.judge(B.carries_of(rec, plan), 1, T)
    assert out["result"] == "FAIL" and len(out["beside_the_line"]) == 1 and out["beside_the_line"][0][1] == first[i]["phase"]


def test_the_real_reader_finds_its_fields_in_a_made_up_record():
    """``carries_of`` itself: a stored PLAN of an old round, the cube always at the same place in the hand. Every carry of the plan is found, with a known way of the hand and no slide."""
    import carry_slide_study as C
    f = next((HERE.parent / "D28_g4_planner/results/compiled/pilot_r2").glob("seq_*.json"))
    plan = json.loads(f.read_bytes())
    s = C.build_schedule({"ops": plan["ops"], "steps": plan["steps"], "fail": None}, C.S.SOLVED)
    at = {"p_mm": [0.0, 0.0, 171.5], "R": np.eye(3).tolist()}
    got = B.carries_of({"trial_id": "s1", "phase_end_core_pose": {p.name: {"t": 0.0, "A": at, "B": at} for p in s.phases}}, plan)
    assert len(got) == sum(o["op"] == "carry" for o in plan["ops"]) > 0 and all(np.linalg.norm(r["mm"]) < 1e-9 and r["lost"] is False for r in got)


def test_robot_and_programs_come_from_the_runs_manifest_and_commit(tmp_path):
    """``settings_of_run`` itself, which the command-line test leaves out: today's program texts of this branch in a repository of their own, the robot as a manifest names it."""
    git = lambda *a: subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True).stdout.decode().strip()  # noqa: E731
    for f in (*X.PROGRAMS.values(), *(p.relative_to(X.REPO).as_posix() for p in (X.REPO / X.CUBE).glob("*.py"))):
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / f).write_bytes((X.REPO / f).read_bytes().replace(b"\r\n", b"\n"))
    git("init", "-q")
    git("add", ".")
    git("commit", "-qm", "as round 3")
    robot = {f"{X.ROBOT}.xml": TABLE["robot_model_sha256"], f"{X.ROBOT}_gripper_calibration.json": TABLE["gripper_calibration_sha256"]}
    man = {"commit": git("rev-parse", "HEAD"), "artifacts": {**robot, "experiments/other.json": "0"}, "environment": {"mujoco": TABLE["mujoco_version"]}}
    table = {**TABLE, "tour_git_blobs": json.loads((X.TABLE.parent / "slide_table_renewed.json").read_text())["tour_git_blobs"]}      # the branch has the robot that aims since the joining; only the renewed table names its program
    say = lambda **k: X.problems(table, B.settings_of_run({**man, **k}, tmp_path))  # noqa: E731
    assert say() == []
    assert len(say(artifacts={**robot, f"{X.ROBOT}.xml": "0" * 64})) == 1 and len(say(environment={"mujoco": "3.0"})) == 1
    assert say(artifacts={f"/elsewhere/{Path(k).name}": v for k, v in robot.items()})            # full paths (a linked folder): refused, not guessed
    tour = tmp_path / X.PROGRAMS["tour_git_blobs"]
    tour.write_text(tour.read_text(encoding="utf-8") + "\n# changed\n", encoding="utf-8")
    assert say() == []                                                                          # a working file does not count
    git("commit", "-qam", "another tour program")
    assert say() == [] and len(say(commit=git("rev-parse", "HEAD"))) == 1
