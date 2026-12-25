"""The whole path at the command line, once, on replayed records: preparation, go, freeze, stage S, its re-run, its verdict, stage R, its re-run, the last
verdict. Only the programs' own ``main`` functions are called, as a person would. Made up here: the executor, the git repository with its server, the
G4 pin and approval gate (``real_start.prepare``), the stage of a solve (by its seed) and the small numbers. MuJoCo blocked; no process is crashed."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

import d53_common  # noqa: E402,F401  (puts D49 on the path)
import g6_camera_run as CR  # noqa: E402
import g6_camera_standin as SI  # noqa: E402
import g6_camera_start as CS  # noqa: E402
import g6_combined as GC  # noqa: E402
import g6_exec as X  # noqa: E402
import g6_fake_executor as F  # noqa: E402
import g6_go as GO  # noqa: E402
import g6_go_rule as RULE  # noqa: E402
import g6_integrity as GI  # noqa: E402
import g6_pose_rescore as PR  # noqa: E402
import g6_rerun as RR  # noqa: E402
import g6_rescore as RS  # noqa: E402
import g6_runner as RN  # noqa: E402
import g6_verdict as V  # noqa: E402
import g6_registered_list as RL  # noqa: E402
import real_start as RSTART  # noqa: E402
import test_d49_interruptions as T  # noqa: E402
from test_d49_go import CODE  # noqa: E402
from test_d49_planned_code import six  # noqa: E402,F401


PREP, S_LIST, R_LIST = (28149, 28150), (28145, 28146), (28147, 28148)          # S and R contiguous, as the builder asks; two passes in S, none in R
NAMES = {"S": "G6S", "R": "G6R"}
ROWS = ("| P-900 | **G4 signed off; freeze commit aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.** G4 SIGNED OFF: PASS in simulation (c1 one-layer receives only, narrowed after PR2), with the limitations of the G4 report | **APPROVED (USER DECISION 2027-01-01)** |\n"
        "| P-960 | **G6 registered lists: route paper; block B1; stage S 2 solves from seed 28145, names G6S_SEED; stage R 2 solves from seed 28147, names "
        "G6R_SEED; in the order of the seeds; caps 71 h and 418 h; marks 19 h and 37 h; memory 6 GB; disk 5 GB** | **APPROVED (USER DECISION 2027-01-01)** |\n")


class Path_:
    """One operator with a repository, a server and the command line."""

    def __init__(self, case, d, doc, tmp):
        self.case, self.d, self.doc, self.tmp, self.reg = case, d, doc, tmp, case.reg
        self.mem = 10.0
        subprocess.run(["git", "init", "-q", "--bare", str(tmp / "server.git")], check=True)
        for a in (("init", "-q", "-b", "work"), ("remote", "add", "origin", str(tmp / "server.git")), ("commit", "-qm", "0", "--allow-empty")):
            self.git(*a)

    def git(self, *a):
        return subprocess.run(["git", "-C", str(self.tmp), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True,
                              text=True).stdout.rstrip("\n")

    def push(self):
        for f in (self.reg, GI.heads_path(self.reg)):
            if f.exists():
                self.git("add", str(f))
        self.git("commit", "-qm", "registry", "--allow-empty"), self.git("push", "-q", "origin", "work")

    def list(self, name, seeds, mode, **kw):
        cfg = kw.pop("config", {})
        doc = json.loads(json.dumps(self.doc))
        doc.update(mode=mode, **kw)
        doc["config"].update(pose_log=True, **cfg)
        doc["trials"] = [{**t, "hold": "c1", "scored": mode == "scored"} for t in doc["trials"] if t["seed"] in seeds]
        f = self.tmp / f"{name}.json"
        f.write_text(json.dumps(doc), encoding="utf-8")
        return f

    def build(self, stage, *more):
        """The registered list as the real builder makes it (route paper: the only one that can be started today)."""
        f, seeds = self.tmp / f"{stage}.json", S_LIST if stage == "S" else R_LIST
        assert RL.main(["--stage", stage, "--choices", "P-960", "--out", str(f), "--base", str(self.d), "--specs", ",".join(str(self.d / f"spec_{s}.json") for s in seeds),
                        "--summary", str(self.d / "compile_summary.json"), "--plans", str(self.d / "plans"), "--gaps", str(self.d / "gaps.json"), *more]) == 0
        return f

    def announce(self, f):
        assert GO.main(["--announce", str(f)]) == 0
        self.push()

    def start(self, mode, f, out, *more):
        rc = X.main([mode, "--trials", str(f), "--out", str(self.tmp / out), "--base", str(self.d), "--approval", "P-950", "--attempt-registry", str(self.reg), *more])
        if rc != X.EXIT_REFUSED:
            self.push()
        return rc

    def rerun(self, f, out, rr, *more, cmd="run"):
        rc = RR.main([cmd, "--out", str(self.tmp / out), "--rerun-out", str(self.tmp / rr), "--trials", str(f), "--base", str(self.d), "--approval", "P-950",
                      "--attempt-registry", str(self.reg), *more])
        if rc != X.EXIT_REFUSED:
            self.push()
        return rc

    def verdict(self, f, out, rr, *more):
        rc = GC.main(["--out", str(self.tmp / out), "--trials", str(f), "--base", str(self.d), "--rerun-out", str(self.tmp / rr), "--attempt-registry", str(self.reg),
                      *more])
        self.push()
        return rc


@pytest.fixture
def op(six, tmp_path, monkeypatch):
    d, doc, src = six
    src = {**src, **{f"{n}_{t['seed']}": src[t["tid"]] for t in doc["trials"] for n in NAMES.values()}}
    (d / "plans").mkdir(exist_ok=True)                        # the plans under the names that the compiler gives them
    for t in doc["trials"]:
        (d / "plans" / f"seq_{t['draw_seed']}.json").write_bytes((d / t["plan"]).read_bytes())
    c = T.Case(tmp_path, d, json.loads(json.dumps(doc)), src, monkeypatch)
    p = Path_(c, d, c.doc, tmp_path)
    stage = {**dict.fromkeys(PREP + S_LIST, X.STAGE_S), **dict.fromkeys(R_LIST, X.STAGE_R)}
    for m in (V, RS, RR):
        monkeypatch.setattr(m, "stage_of", lambda t: stage[t["seed"]])
    for m, n, v in ((GO, "NEED", {"short": 2}), (GO, "SHORT_TURNS", (1, 10)), (GO, "PLANNED", {}), (RULE, "PLANNED_SOLVES", 2), (RULE, "MIN_OPS", 1),
                    (RULE, "allowed_failures", lambda n: 99), (X, "STAGE_R_SOLVES", 2), (RL.C, "decision_log_texts", lambda *a, **k: [("log", ROWS)]),
                    (RL, "gap_record", lambda g, trials: {"file": g.name, "sha256": "0" * 64, "words": {t["tid"]: "OK" for t in trials}}),
                    (RL, "gap_problems", lambda *a: ([], [])),      # the plans of this walk are of D10, older than the stand gate and never measured; the question itself: test_d53_registration_gaps.py
                    (RL, "rule_of", lambda stage: {"kind": "inverse_of_g4_draw", "offset": 500000, "length": 6, "step": 1000}),
                    (RL.SA, "own_block_tags", lambda s: {RL.BLOCK_TAG}),
                    (RL.TL, "build", lambda *a, _b=RL.TL.build, **k: _b(*a, fixture=True, **k)), (PR, "run_failures", lambda out, doc: {}),
                    (GO, "registry_of_record", lambda: p.reg), (GO, "repo_git", lambda: p.git), (RSTART, "_git_default", lambda repo: p.git),
                    (X, "code_hashes", lambda *a: dict(T.CODE)), (GI, "code_hashes", lambda *a: dict(T.CODE)), (GI.I, "_git", lambda *a: ""),
                    (X, "REAL_EXECUTION_ENABLED", True)):
        monkeypatch.setattr(m, n, v)
    for n in ("exact_code", "code_now"):
        v = CODE[n] = CODE.get(n) or getattr(GO, n)()
        monkeypatch.setattr(GO, n, lambda v=v: dict(v) if isinstance(v, dict) else v)
    monkeypatch.setattr(RSTART, "prepare", lambda out, doc, approval, **k: {"commit": "c" if doc["mode"] == "scored" else "c+smoke", "head": "c", "env": T.ENV,
                                                                            "arts": None, "executor": F.FakeExecutor(src)})
    real, check = X.execute, RN.validate_trials

    def execute(*a, **k):
        for q in ("n_workers", "stop_point"):
            k.pop(q, None)
        return real(*a, **{**k, "in_process": True, "check_git": False, "mem_available": lambda: p.mem, "find_workers": lambda o: [], "job": c.job,
                           "sleep": lambda s: c.t.__setitem__(0, c.t[0] + s), "clock": lambda: c.t[0]})
    monkeypatch.setattr(X, "execute", execute)
    limits = V.C.thresholds_in_force                       # the replayed records are older than a setting that registered records must name
    monkeypatch.setattr(V.C, "thresholds_in_force", lambda rec: limits({**rec, "scored": False}))
    # the replayed draws are development draws of the fixture kind: a registered list with them is refused, rightly; not the subject here
    monkeypatch.setattr(RN, "validate_trials", lambda doc, **k: check({**doc, "mode": "smoke", "trials": [{**t, "scored": False} for t in doc["trials"]]}, **k))
    return p


def freeze(monkeypatch, *lists):
    monkeypatch.setattr(X, "G6_FROZEN", True)
    monkeypatch.setattr(GI, "REGISTERED_LIST_SHA256", tuple(GI.registered_list_sha256(json.loads(f.read_text())) for f in lists))
    monkeypatch.setattr(RR, "NO_RECORD_RERUN_RULE", "next_in_stage_ranking")


def to_stage_s(op, monkeypatch):
    """Preparation, go, freeze, stage S, its re-run and its written verdict."""
    for i, s in enumerate(PREP):
        f = op.list(f"prep{i}", (s,), "smoke")
        op.announce(f)
        assert op.start("smoke", f, f"prep{i}_run") == 0
    assert GO.main(["--trials", str(op.tmp / "prep0.json"), str(op.tmp / "prep1.json"), "--base", str(op.d)]) == 0
    op.push()
    s = op.build("S")
    r = op.build("R", "--stage-s-list", str(s))
    assert op.start("scored", s, "S_run") == X.EXIT_REFUSED                    # before the freeze
    freeze(monkeypatch, s, r)
    op.announce(s)
    assert op.start("scored", s, "S_run") == 0
    assert op.rerun(s, "S_run", "S_again") == 0
    assert op.verdict(s, "S_run", "S_again", "--write", str(op.tmp / "S_verdict.json")) == 0
    return s, r


def test_the_whole_path_can_be_walked_at_the_command_line(op, monkeypatch, capsys):
    s, r = to_stage_s(op, monkeypatch)
    file = ("--stage-s-verdict", str(op.tmp / "S_verdict.json"))
    op.announce(r)
    capsys.readouterr()
    assert op.start("scored", r, "R_run") == X.EXIT_REFUSED and "no stage-S combined verdict given" in capsys.readouterr().err
    assert op.start("scored", r, "R_run", *file) == 0
    assert op.rerun(r, "R_run", "R_again") == X.EXIT_REFUSED                     # the re-run needs it too
    assert op.rerun(r, "R_run", "R_again", *file) == 0
    capsys.readouterr()
    assert op.verdict(r, "R_run", "R_again", "--write", str(op.tmp / "R_verdict.json")) == 0
    v = json.loads((op.tmp / "R_verdict.json").read_text())["verdict"]
    (b,) = v["primary"]["aggregate"]["per_stage"].values()
    assert (v["combined_status"], v["rerun_status"], v["final"], v["unresolved"]) == ("REPORTED", "REPRODUCED", True, [])
    assert (b["k_success"], b["n_started"], b["first_attempt"]["k1"]) == (0, 2, 0)
    adm = json.loads((op.tmp / "R_run" / X.R4.MANIFEST).read_text())["g29_admission"]
    assert adm["stage_s_file"]["name"] == "S_verdict.json" and len(adm["stage_s_file"]["sha256"]) == 64      # recorded in the run


def test_stage_r_opens_only_with_the_checked_verdict_of_stage_s(op, monkeypatch, capsys):
    s, r = to_stage_s(op, monkeypatch)
    op.announce(r)
    good = json.loads((op.tmp / "S_verdict.json").read_text())
    n = iter(range(99))

    def file(change, logged=True):
        """A file with other content; ``logged``: as if the program had written it."""
        d = json.loads(json.dumps(good))
        change(d)
        f = op.tmp / f"v{next(n)}.json"
        f.write_text(json.dumps(d, indent=1))
        if logged:
            GI._append_registry(op.reg, {"seq": len(GI.read_registry(op.reg)) + 1, "kind": X.COMBINED_KIND, "list_sha256": d["registered_list_sha256"],
                                         "file": f.name, "file_sha256": GO._sha(f.read_bytes())})
            op.push()
        return f

    def refused(f, *want, lst=r, out="R_run"):
        capsys.readouterr()
        rc, err = op.start("scored", lst, out, "--stage-s-verdict", str(f)), capsys.readouterr().err
        assert rc == X.EXIT_REFUSED and not (op.tmp / "R_run").exists(), err
        assert all(w in err for w in want), (want, err)
    agg = lambda d: d["verdict"]["primary"]["aggregate"]  # noqa: E731
    refused(op.tmp / "none.json", "cannot be used")
    refused(s, "not a combined verdict written by")
    refused(op.tmp / "S_verdict.json", "only for a registered list of stage R", lst=s, out="S_other")
    refused(file(lambda d: agg(d)["per_stage"][X.STAGE_S].update(k_success=1), logged=False), "edited")              # edited, though harmlessly
    refused(file(lambda d: agg(d).update(per_stage={X.STAGE_R: agg(d)["per_stage"][X.STAGE_S]})), "must contain only stage S")
    refused(file(lambda d: agg(d)["per_stage"][X.STAGE_S].update(k_success=0)), "0 pass(es)")
    refused(file(lambda d: d["verdict"].update(final=False, unresolved=["R10"], rerun_status=None)), "not final", "not REPRODUCED")
    refused(file(lambda d: d["verdict"].update(combined_status="INVALID")), "INVALID, not REPORTED")
    refused(file(lambda d: d["run"]["g6_code_sha256"].update({next(iter(T.CODE)): "1" * 64})), "other code", "g6_exec.py")
    refused(file(lambda d: d["run"]["config"].update(retry_max_tour=9)), "other settings", "retry_max_tour")
    refused(op.tmp / "S_verdict.json", "replaced by a later one")               # the good file is not the last one any more
    prep = op.tmp / "prep0.json"                                                # a true verdict, but of another list
    GC.main(["--out", str(op.tmp / "prep0_run"), "--trials", str(prep), "--base", str(op.d), "--attempt-registry", str(op.reg), "--write", str(op.tmp / "P.json")])
    op.push()
    refused(op.tmp / "P.json", "not the stage-S list")
    assert op.verdict(s, "S_run", "S_again", "--write", str(op.tmp / "S2.json")) == 0
    assert GC.main(["--out", str(op.tmp / "S_run"), "--trials", str(s), "--base", str(op.d), "--attempt-registry", str(op.reg), "--write", str(op.tmp / "S2.json")]) == 2
    ok = ("--stage-s-verdict", str(op.tmp / "S2.json"))
    assert op.start("scored", r, "R_run", "--stop-after", "1", *ok) == X.EXIT_INTERRUPTED                            # and an honest one
    assert op.verdict(s, "S_run", "S_again", "--write", str(op.tmp / "S3.json")) == 0
    capsys.readouterr()
    assert op.start("scored", r, "R_run", "--stage-s-verdict", str(op.tmp / "S3.json")) == X.EXIT_REFUSED
    assert "first start of this run used another file" in capsys.readouterr().err
    assert op.start("scored", r, "R_run", *ok) == 0                             # a resume keeps its file, although a newer one exists


def test_the_second_rerun_of_stage_r_has_a_command_and_a_refused_start_does_not_use_it_up(op, monkeypatch, capsys):
    """Review C1. The first re-run is spoilt by a stray file, one of the listed causes."""
    s, r = to_stage_s(op, monkeypatch)
    op.announce(r)
    file = ("--stage-s-verdict", str(op.tmp / "S_verdict.json"))
    assert op.start("scored", r, "R_run", *file) == 0 and op.rerun(r, "R_run", "R_again", *file) == 0
    (op.tmp / "R_again" / "notes.txt").write_text("stray")
    second = lambda *more: op.rerun(r, "R_run", "R_third", "--first-rerun-out", str(op.tmp / "R_again"), "--cause", "stray_or_partial_file", *more, cmd="reattempt")  # noqa: E731,E501
    tries = lambda: [x for x in GI.read_registry(op.reg) if x.get("kind") == GI.REATTEMPT_KIND]  # noqa: E731
    capsys.readouterr()
    assert second() == X.EXIT_REFUSED and "no stage-S combined verdict" in capsys.readouterr().err and tries() == []
    op.mem = 1.0
    op.push()
    assert second(*file) == X.EXIT_REFUSED and "memory" in capsys.readouterr().err and tries() == []
    assert not (op.tmp / "R_third").exists()
    op.mem = 10.0
    op.push()
    assert second(*file) == 0 and len(tries()) == 1                             # nothing was used up; one solve, not thirty
    assert op.verdict(r, "R_run", "R_third", "--write", str(op.tmp / "R_verdict.json")) == 0
    v = json.loads((op.tmp / "R_verdict.json").read_text())["verdict"]
    assert v["final"] and v["rerun_status"] == "REPRODUCED" and v["rerun_reattempt"]["allowed"]
    assert op.rerun(r, "R_run", "R_fourth", "--first-rerun-out", str(op.tmp / "R_third"), "--cause", "stray_or_partial_file", *file, cmd="reattempt") == X.EXIT_REFUSED
    assert len(tries()) == 1                                                    # one, and only one


def test_only_a_rerun_is_exempt_from_the_thirty_solves(op, monkeypatch, capsys):
    s, r = to_stage_s(op, monkeypatch)
    monkeypatch.setattr(X, "STAGE_R_SOLVES", 30)
    op.announce(r)
    capsys.readouterr()
    assert op.start("scored", r, "R_run", "--stage-s-verdict", str(op.tmp / "S_verdict.json")) == X.EXIT_REFUSED
    assert "stage R needs 30 solves" in capsys.readouterr().err


def test_an_unpinned_or_half_done_freeze_is_refused_and_honest_starts_are_not(op, monkeypatch, capsys):
    """Review L1. Re-runs of a pinned list need no pin of their own."""
    s, r = to_stage_s(op, monkeypatch)                                           # preparation, stage S and its re-run start
    op.announce(r)
    ok = ("--stage-s-verdict", str(op.tmp / "S_verdict.json"))
    capsys.readouterr()
    monkeypatch.setattr(X, "RESUME_ENABLED", False)
    assert op.start("scored", r, "R_run", *ok) == X.EXIT_REFUSED and "RESUME_ENABLED = False" in capsys.readouterr().err
    monkeypatch.setattr(X, "RESUME_ENABLED", True)
    both = GI.REGISTERED_LIST_SHA256
    monkeypatch.setattr(GI, "REGISTERED_LIST_SHA256", both[:1])
    assert op.start("scored", r, "R_run", *ok) == X.EXIT_REFUSED and "not a pinned registered list" in capsys.readouterr().err
    assert not (op.tmp / "R_run").exists() and not [x for x in GI.read_registry(op.reg) if x.get("folder", "").endswith("R_run")]      # not used up
    monkeypatch.setattr(GI, "REGISTERED_LIST_SHA256", both)
    assert op.start("scored", r, "R_run", *ok) == 0


def test_machine_checks_and_preparation_lists_start_without_a_pin_or_the_resume_switch(op, monkeypatch):
    monkeypatch.setattr(X, "RESUME_ENABLED", False)
    check, prep = op.list("check", (28150,), "smoke"), op.list("prep", (28147,), "smoke")
    assert GO.main(["--announce", str(check), "--machine-check"]) == 0
    op.push()
    assert op.start("smoke", check, "check_run") == 0
    op.announce(prep)
    assert op.start("smoke", prep, "prep_run") == 0 and op.rerun(prep, "prep_run", "prep_again") == 0


def test_an_interrupted_second_rerun_names_the_command_that_continues_it(op, monkeypatch, capsys):
    """Review L2."""
    s, _r = to_stage_s(op, monkeypatch)
    (op.tmp / "S_again" / "notes.txt").write_text("stray")
    tid = json.loads((op.tmp / "S_again" / X.R4.MANIFEST).read_text())["trials"][0]["tid"]
    op.case.boom = {tid: [op.case.outside()]}
    capsys.readouterr()
    assert op.rerun(s, "S_run", "S_third", "--first-rerun-out", str(op.tmp / "S_again"), "--cause", "stray_or_partial_file", cmd="reattempt") == X.EXIT_INTERRUPTED
    said = capsys.readouterr().out
    assert "Continue it with 'g6_rerun.py run'" in said and "same command" not in said
    op.case.signal = None
    op.case.machine()
    op.push()
    assert op.rerun(s, "S_run", "S_third") == 0


def test_one_camera_solve_is_walked_with_stand_ins_for_g5(op, monkeypatch, capsys):
    """Announce, start, repeat, verdict, with the programs' own commands, for a list without a plan. STAND-INS: reader, planner, compiler and the pausing tour
    (g6_camera_standin.py), handed in where the operator's approval gate is made up as well; the real gate refuses them (last lines)."""
    monkeypatch.setitem(CS.PLANNING_COUNTS, "inverse_of_g4_draw", CS.PLANNING_COUNTS["random_moves"])
    book = {t["solution"]: json.loads((op.d / t["plan"]).read_text()) for t in op.doc["trials"]}
    side = SI.StandInSide(book)
    f = op.list("camera", S_LIST, "smoke", start_source="camera", compile_summaries=[])
    doc = json.loads(f.read_text())
    doc["trials"] = [{**t, **dict.fromkeys(CS.AFTER_READING)} for t in doc["trials"]]
    f.write_text(json.dumps(doc), encoding="utf-8")
    op.announce(f)
    assert op.start("smoke", f, "cam_run") == X.EXIT_REFUSED and "cannot read a cube" in capsys.readouterr().err       # with the executor of today
    assert not (op.tmp / "cam_run").exists()
    monkeypatch.setattr(RSTART, "prepare", lambda out, d, approval, **k: {"commit": "c+smoke", "head": "c", "env": T.ENV, "arts": None,
                                                                          "executor": SI.StandInCameraExecutor({}, side)})
    assert op.start("smoke", f, "cam_run") == 0
    assert op.rerun(f, "cam_run", "cam_again") == 0
    assert op.verdict(f, "cam_run", "cam_again", "--write", str(op.tmp / "cam.json")) == 0
    v = json.loads((op.tmp / "cam.json").read_text())["verdict"]
    assert (v["combined_status"], v["rerun_status"], v["final"]) == ("REPORTED", "REPRODUCED", False)
    assert [u for u in v["unresolved"] if "stand-in of G5" in u] and "2 right, 0 wrong" in v["primary"]["camera_starts"]["statement"]
    assert sorted(t for t, x in v["primary"]["trials"].items() if x["pass"]) == sorted(t["tid"] for t in doc["trials"])
    assert len(list(CR.folder(op.tmp / "cam_run").iterdir())) == 2 and len(list(CR.folder(op.tmp / "cam_again").iterdir())) == 1
    ex = SI.StandInCameraExecutor({}, side)
    assert any("stand-in" in p for p in RSTART.camera_gate(doc, ex, []))         # the gate that is made up above would have refused it


def test_a_gap_problem_ends_the_command_without_a_list(op, monkeypatch, capsys):
    """Taken over from the review 27331c66 (question 4): the walk above has a stand-in for the question, so this asks the command itself. Code 2, the reason in words, no list."""
    for i, s in enumerate(PREP):
        f = op.list(f"prep{i}", (s,), "smoke")
        op.announce(f)
        assert op.start("smoke", f, f"prep{i}_run") == 0
    assert GO.main(["--trials", str(op.tmp / "prep0.json"), str(op.tmp / "prep1.json"), "--base", str(op.d)]) == 0
    op.push()

    def ask(*gaps):
        capsys.readouterr()
        rc = RL.main(["--stage", "S", "--choices", "P-960", "--out", str(op.tmp / "S1.json"), "--base", str(op.d), "--specs", ",".join(str(op.d / f"spec_{s}.json") for s in S_LIST),
                      "--summary", str(op.d / "compile_summary.json"), "--plans", str(op.d / "plans"), *gaps])
        assert rc == 2 and not (op.tmp / "S1.json").exists()
        return capsys.readouterr().err
    gaps = ("--gaps", str(op.d / "gaps.json"))
    monkeypatch.setattr(RL, "gap_problems", lambda *a: (["t: TOUCHES: made up"], []))
    assert "TOUCHES: made up" in ask(*gaps)
    monkeypatch.setattr(RL, "gap_problems", REAL_QUESTION)
    assert "--gaps" in ask() and "cannot be used" in ask("--gaps", str(op.d / "none.json"))
    (op.d / "gaps.json").write_text("{}")
    assert "cannot be used" in ask(*gaps)


REAL_QUESTION = RL.gap_problems
