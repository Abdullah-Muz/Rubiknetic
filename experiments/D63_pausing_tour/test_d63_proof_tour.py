"""proof_tour.py from its command line to its files, on the toy: refusals, start test, the tour, and what is left when it ends early. No MuJoCo; nothing real is started."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import hashlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import signal  # noqa: E402
import subprocess  # noqa: E402
import types  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pause as P  # noqa: E402
import pausing_source as S  # noqa: E402
import proof_tour as PT  # noqa: E402
import toy_world as W  # noqa: E402
from test_d63_pausing import reference  # noqa: E402

CARD = (HERE / "RUN_CARD_PROOF_TOUR.md").read_text(encoding="utf-8")
KINDS = "tbactybat"


def filled(**k) -> str:
    """The row of the run card as it would stand in the log after a yes."""
    (row,) = re.findall(r"^`(\| P-NNN \| \*\*The proof tour.*\|)`$", CARD, re.M)
    for a, b in {"P-NNN": "P-901", "<yyyy-mm-dd>": "2027-01-02", "<user's words>": "yes, let it run", "<commit>": "0123abcd", **k}.items():
        row = row.replace(a, b)
    return row


# ---- the row ------------------------------------------------------------------------------------------------------------------------------------------
def ask(monkeypatch, tmp_path, *rows, number="P-901", trial="s28176"):
    f = tmp_path / "LOG.md"
    f.write_text("| ID | Decision | Status |\n| P-900 | something else | open |\n" + "\n".join(rows) + "\n", encoding="utf-8")
    monkeypatch.setattr(PT, "DECISIONS", f)
    return PT.approved(number, trial)


def test_the_filled_row_of_the_card_is_accepted_and_the_open_one_is_not(monkeypatch, tmp_path):
    assert ask(monkeypatch, tmp_path, filled()) == []
    assert any("unfilled" in p for p in ask(monkeypatch, tmp_path, filled(**{"<user's words>": "<user's words>"})))
    left = ask(monkeypatch, tmp_path, filled(**{"<yyyy-mm-dd>": "<yyyy-mm-dd>"}))
    assert any("status" in p for p in left) and any("unfilled" in p for p in left)
    assert "exactly one row" in ask(monkeypatch, tmp_path, filled(**{"P-NNN": "P-NNN"}))[0]


@pytest.mark.parametrize("change, says", [
    (lambda r: r.replace("**APPROVED", "**NOT APPROVED"), "status"), (lambda r: r.replace("APPROVED (USER DECISION 2027-01-02)", "APPROVED (USER STANDING APPROVAL, P-214)"), "status"),
    (lambda r: r.replace("(USER DECISION 2027-01-02)", "(USER DECISION 2027-1-2)"), "status"), (lambda r: r.replace("2027-01-02)**", "٢٠٢٧-01-02)**"), "status"),
    (lambda r: r.replace("yes, let it run", "not approved yet"), "not approved"), (lambda r: r + " later withdrawn", "status"), (lambda r: r.replace("s28176", "s28164"), "s28176"),
    (lambda r: r.replace("proof tour of the pausing version", "straight-cube test"), "does not name"), (lambda r: r.replace(PT.version(), "0" * 12), "version"),
    (lambda r: r + "\n" + r, "exactly one row"), (lambda r: "", "exactly one row"), (lambda r: " " + r, "exactly one row"), (lambda r: r.replace("P-901", "P-9011"), "exactly one row")])
def test_wrong_rows_are_refused(monkeypatch, tmp_path, change, says):
    assert any(says in p for p in ask(monkeypatch, tmp_path, change(filled())))


def test_a_missing_number_or_log_is_refused(monkeypatch, tmp_path):
    for n in (None, "", "901", "P-901 ", "P-9.1"):
        assert "is missing" in ask(monkeypatch, tmp_path, filled(), number=n)[0]
    monkeypatch.setattr(PT, "DECISIONS", tmp_path / "nowhere.md")
    assert "FileNotFoundError" in PT.approved("P-901", "s28176")[0]
    assert "Rubiknetic/docs/DECISION_LOG.md" in (HERE / "proof_tour.py").read_text(encoding="utf-8")


# ---- the machine --------------------------------------------------------------------------------------------------------------------------------------
def process(root, pid, words, cwd="/home/x", loaded=False, parent=1):
    d = root / str(pid)
    d.mkdir(parents=True)
    (d / "cmdline").write_bytes(b"\0".join(w.encode() for w in words) + b"\0")
    (d / "status").write_text(f"Name:\tx\nPPid:\t{parent}\n")
    (d / "maps").write_text("7f00 r-xp /x/libmujoco.so.4.0.1\n" if loaded else "7f00 r-xp /x/libc.so\n")
    os.symlink(cwd, d / "cwd")


def test_our_runs_are_refused_and_the_other_project_is_named_and_ignored(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(PT, "PROC", tmp_path)
    (tmp_path / "meminfo").write_text("MemTotal: 15000000 kB\nMemAvailable:    9000000 kB\n")
    process(tmp_path, 10, ["python", "scripts/train.py"], "/home/x/projects/polypanda", loaded=True)
    process(tmp_path, 11, ["python", "-m", "pytest", "test_x.py"], "/mnt/c/dev/Rubiknetic_wt_x")                      # our tests without MuJoCo do not count
    process(tmp_path, 12, ["grep", "straight_cube_tests.py"], "/mnt/c/dev/Rubiknetic")
    process(tmp_path, 13, ["python", "notes.py"], "/home/x")
    assert PT.machine_problems() == [] and "other project, ignored: 10 /home/x/projects/polypanda" in capsys.readouterr().out
    process(tmp_path, os.getpid(), ["python", "/mnt/c/dev/Rubiknetic/experiments/D63_pausing_tour/proof_tour.py", "--go"], loaded=True, parent=20)     # this one and its parents
    process(tmp_path, 20, ["bash", "/mnt/c/dev/Rubiknetic/run_pilot.sh"])
    assert PT.machine_problems() == []
    for i, (words, loaded) in enumerate([(["bash", "/mnt/c/dev/Rubiknetic_wt_d62/run_straight_cube_tests.sh", "--straight"], False), (["python", "/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/run.py"], False),
                                         (["python", "/mnt/c/dev/Rubiknetic_wt_y/anything.py"], True)], 30):
        process(tmp_path, i, words, loaded=loaded)
        assert len(PT.machine_problems()) == i - 29 and all("another run of this project" in p for p in PT.machine_problems())


def test_too_little_memory_is_refused(monkeypatch, tmp_path):
    monkeypatch.setattr(PT, "PROC", tmp_path)
    for mb, ok in ((4999, False), (5000, True)):
        (tmp_path / "meminfo").write_text(f"MemAvailable: {mb * 1024} kB\n")
        assert (PT.machine_problems() == []) is ok


def test_the_lock_keeps_a_second_start_away_until_the_first_has_ended(monkeypatch, tmp_path):
    monkeypatch.setattr(PT, "LOCK", tmp_path / "lock")
    first = PT.lock()
    assert first is not None and PT.lock() is None
    first.close()
    code = f"import sys; sys.modules['mujoco'] = None; sys.path.insert(0, {str(HERE)!r}); import proof_tour as PT; from pathlib import Path; PT.LOCK = Path({str(tmp_path / 'lock')!r}); f = PT.lock(); print('held', flush=True); sys.stdin.read()"
    p = subprocess.Popen([sys.executable, "-B", "-c", code], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    assert p.stdout.readline() == "held\n" and PT.lock() is None
    p.kill(), p.wait()                                                         # also after a hard end nothing is left over
    assert PT.lock() is not None


# ---- the files outside git ------------------------------------------------------------------------------------------------------------------------------
def test_files_and_libraries_are_compared_with_the_round(monkeypatch, tmp_path):
    repo, rec = tmp_path / "repo", tmp_path / "results" / "PR3" / "s.json"
    rec.parent.mkdir(parents=True)
    files = {"third_party_cad/robot/generated/model.xml": b"model", "experiments/D8_alignment/results/tables/t.npz": b"table"}
    for f, b in files.items():
        (repo / f).parent.mkdir(parents=True, exist_ok=True)
        (repo / f).write_bytes(b)
    monkeypatch.setattr(S, "REPO", repo)
    assert "manifest" in PT.files_problems(rec)[0]
    env = PT.environment()
    m = {"artifacts": {**{f: hashlib.sha256(b).hexdigest() for f, b in files.items()}, "experiments/D28/plan.json": "0" * 64}, "environment": env, "environment_compared": list(env)}
    write = lambda: (tmp_path / "results/MANIFEST.json").write_text(json.dumps(m))  # noqa: E731
    write()
    assert PT.files_problems(rec) == []
    (repo / "third_party_cad/robot/generated/model.xml").write_bytes(b"other")
    (repo / "experiments/D8_alignment/results/tables/t.npz").unlink()
    m["environment"] = {**env, "mujoco": "3.0"}
    write()
    p = " ".join(PT.files_problems(rec))
    assert "1 of 2 files of the model and the magnets are missing: experiments/D8_alignment/results/tables/t.npz" in p and "are not those of that round: third_party_cad" in p and "mujoco is" in p and "it was '3.0'" in p
    m["artifacts"] = {}
    write()
    assert any("does not name the robot model" in x for x in PT.files_problems(rec))


def test_the_card_names_the_files_and_the_words_agreed():
    for f in ("xarm7_g2_1305+.xml", "_gripper_calibration.json", "tilt_4x2_1.19T_s1_r8_h1.5_q16x48.npz"):
        assert re.search(rf"^\|.*{re.escape(f)}` \| `[0-9a-f]{{64}}` \|$", CARD, re.M), f
    want = "135 to 170, up to 85 more for replaced tours; on a slow machine up to about 290 in all"
    assert want in CARD and f"version `{PT.version()}`" in CARD
    assert len(re.findall(r"^\| [1-6] \| ", CARD, re.M)) == 6                    # the six possible instant stops
    manifest = S.REPO / "experiments/E9_scored_g4/pilot_r4/run/results/MANIFEST.json"      # round 4's, in this checkout
    if manifest.is_file():                                                      # read only
        raw = manifest.read_bytes()
        assert hashlib.sha256(raw).hexdigest() in CARD
        a = json.loads(raw)["artifacts"]
        assert len([f for f in a if f.startswith(PT.OUTSIDE_GIT)]) == 41 and all(a[f] == s for f, s in re.findall(r"`((?:third_party_cad|experiments/D8)[^`]*)` \| `([0-9a-f]{64})`", CARD))


# ---- from the command line to the files, on the toy ---------------------------------------------------------------------------------------------------------
class Toy:
    def __init__(self, tmp, monkeypatch):
        self.tmp, self.mp = tmp, monkeypatch
        old, arrays = reference(tmp, KINDS)[:2]
        for n, a in arrays.items():
            np.savez(tmp / f"{n}.npz", **a)
        self.sha = lambda f: hashlib.sha256((tmp / f).read_bytes()).hexdigest()
        (tmp / "seq.json").write_text(json.dumps(W.plan(KINDS)))
        self.rec = {**json.loads(json.dumps(old, default=float)), "trial_id": "s28176", "wall_s": 1.0, "plan_sha256": self.sha("seq.json"),
                    "array_files": {n: {"file": f"{n}.npz", "sha256": self.sha(f"{n}.npz")} for n in arrays}}
        (tmp / "rec.json").write_text(json.dumps(self.rec))
        (tmp / "LOG.md").write_text(filled() + "\n", encoding="utf-8")
        for k, v in {"DECISIONS": tmp / "LOG.md", "LOCK": tmp / "lock", "files_problems": lambda r: [], "machine_problems": lambda: [],
                     "state_of": lambda arm, h: {**P.physics_state(arm.d, W.DATA), **P.controller_state(arm, h)}}.items():
            monkeypatch.setattr(PT, k, v)
        monkeypatch.setattr(S, "ENABLED", True)

    def __call__(self, *more, before=lambda ho: None):
        ho, _ = W.modules()                                                     # what "import handoff" and "import mujoco" would give
        before(ho)
        fake = types.ModuleType("mujoco")
        fake.get_mjcb_passive = lambda: W.CALLBACK[0] if W.CALLBACK else None
        self.mp.setitem(sys.modules, "handoff", ho), self.mp.setitem(sys.modules, "mujoco", fake)
        self.mp.setattr(sys, "argv", ["proof_tour.py", "--record", str(self.tmp / "rec.json"), "--plan", str(self.tmp / "seq.json"), *map(str, more)])
        old = signal.getsignal(signal.SIGTERM)
        try:
            return PT.main()
        finally:
            signal.signal(signal.SIGTERM, old)

    def start_test(self, name="start", **k):
        return self("--approval", "P-901", "--out", self.tmp / name, "--start-test", **k)

    def go(self, name="new", after="start", **k):
        return self("--approval", "P-901", "--out", self.tmp / name, "--after", self.tmp / after, "--go", **k)

    def read(self, f):
        return json.loads((self.tmp / f).read_text())


@pytest.fixture
def toy(tmp_path, monkeypatch):
    return Toy(tmp_path, monkeypatch)


def spoil(what, at):
    """Something goes wrong at the ``at``-th question of a pause."""
    def before(ho):
        n, real = [0], PT.ProofPause._work

        def work(self, ticket):
            n[0] += 1
            if n[0] == at:
                what(self)
            return real(self, ticket)
        PT.ProofPause._work = work
    return before


@pytest.fixture(autouse=True)
def _put_back():
    real = PT.ProofPause._work
    yield
    if "_work" in PT.ProofPause.__dict__:
        del PT.ProofPause._work
    assert PT.ProofPause._work is real


def test_the_start_test_and_then_the_tour(toy, capsys):
    assert toy.start_test() == 0 and "START TEST PASSED" in capsys.readouterr().out
    t = toy.read("start/start_test.json")
    assert t["passed"] and t["pauses"] == [P.PLAN, P.NO_PLAN] and t["rows_compared"] > 0 and t["safe_stop"]["state"] == "KNOWN" and not (toy.tmp / "start/broken.json").exists()
    assert toy.go() == 0 and "IDENTICAL" in capsys.readouterr().out
    c = toy.read("new/comparison.json")
    lines = (toy.tmp / "new/progress.jsonl").read_text().splitlines()
    assert c["identical"] and c["finished"] and len(lines) == len(KINDS) + 1 and json.loads(lines[-1])["outcome"] == P.PICTURES_ONLY


def test_the_start_test_notices_a_machine_that_no_longer_repeats_the_old_tour(toy, capsys):
    with np.load(toy.tmp / "trace.npz") as z:
        a = {k: z[k].copy() for k in z.files}
    a["tr"][3, 5] = np.nextafter(a["tr"][3, 5], 9)                              # one last bit
    np.savez(toy.tmp / "trace.npz", **a)
    toy.rec["array_files"]["trace"]["sha256"] = toy.sha("trace.npz")
    (toy.tmp / "rec.json").write_text(json.dumps(toy.rec))
    assert toy.start_test() == 1 and "NOT PASSED" in capsys.readouterr().out and any("trace" in d for d in toy.read("start/start_test.json")["differences"])
    assert toy.go() == 2 and "did not pass" in capsys.readouterr().out and not (toy.tmp / "new").exists()


def test_the_tour_wants_a_start_test_of_the_same_program_and_tour(toy, capsys):
    assert toy.go() == 2 and "--after: the folder" in capsys.readouterr().out
    assert toy.start_test() == 0
    t = toy.read("start/start_test.json")
    for k, v in (("passed", "yes"), ("version", "0" * 12), ("pause_py", "0" * 64), ("record_sha256", "0" * 64)):
        (toy.tmp / "start/start_test.json").write_text(json.dumps({**t, k: v}))
        assert toy.go() == 2, k
    assert toy("--approval", "P-901", "--out", toy.tmp / "new", "--go") == 2 and not (toy.tmp / "new").exists()


@pytest.mark.parametrize("name, what", [("magnets", lambda p: setattr(p.h.arm.ms, "p_ref", np.zeros(6))), ("callback", lambda p: W.CALLBACK.__setitem__(slice(None), [object()])),
                                        ("a step", lambda p: p.h.arm.step(1))])
def test_a_tour_disturbed_in_a_pause_keeps_what_had_happened(toy, capsys, name, what):
    assert toy.start_test() == 0
    assert toy.go(before=spoil(what, 4)) == 3
    out, d = capsys.readouterr(), toy.tmp / "new"
    b, r = toy.read("new/broken.json"), toy.read("new/record_so_far.json")
    assert b["disturbed_during_a_pause"] and "NotStill" in b["error"] and b["pauses_finished"] == 3 and b["no_result"] and "ENDED EARLY" in out.out and "NotStill" in out.err
    assert r["seed"] == 28163 and [e["outcome"] for e in r["pauses"]] == [P.PLAN] * 3 + [P.NOT_STILL] and r["pauses"][-1]["detail"] and len((d / "progress.jsonl").read_text().splitlines()) == 3
    with np.load(d / "trace_so_far.npz") as z, np.load(toy.tmp / "trace.npz") as old:
        n = z["tr"].shape[0]
        whole = n if name != "a step" else n - 1                                 # the disturbance itself may have written a row
        assert n > 10 and z["tr"][:whole].tobytes() == old["tr"][:whole].tobytes()
    with np.load(d / "signals_so_far.npz") as z:
        assert any(k.startswith("H0|") for k in z.files)
    assert not (d / "comparison.json").exists()


@pytest.mark.parametrize("error", [KeyboardInterrupt("Ctrl-C"), RuntimeError("in the simulation"), MemoryError()])
def test_any_early_end_leaves_the_record(toy, error):
    """In the middle of an operation, not in a pause."""
    def before(ho):
        n, real = [0], ho.FR.FreshArm.step

        def step(self, k=1):
            n[0] += 1
            if n[0] == 1500:
                raise error
            return real(self, k)
        ho.FR.FreshArm.step = step
    assert toy.start_test() == 0
    assert toy.go(before=before) == 3
    b = toy.read("new/broken.json")
    assert type(error).__name__ in b["error"] and not b["disturbed_during_a_pause"] and b["pauses_finished"] >= 1 and toy.read("new/record_so_far.json")["pauses"] and (toy.tmp / "new/trace_so_far.npz").exists()


def test_a_normal_kill_leaves_the_record_too(toy):
    assert toy.start_test() == 0
    assert toy.go(before=spoil(lambda p: os.kill(os.getpid(), signal.SIGTERM), 3)) == 3
    assert "ended from outside" in toy.read("new/broken.json")["error"] and len(toy.read("new/record_so_far.json")["pauses"]) == 3


def test_an_error_before_the_first_pause_is_written_as_well(toy):
    def before(ho):
        ho.FR.FreshArm.__init__ = lambda self, *a, **k: (_ for _ in ()).throw(FileNotFoundError("xarm7_g2_1305+.xml"))
    assert toy.start_test(before=before) == 3
    b = toy.read("start/broken.json")
    assert "xarm7_g2_1305+.xml" in b["error"] and b["record_kept"] is False and b["pauses_finished"] == 0
    assert toy.go() == 2                                                         # no start test that passed


def test_one_part_that_cannot_be_written_does_not_take_the_others_with_it(tmp_path, capsys):
    e = P.NotStill("made up")
    e.record = {"pauses": [{"op": 1}], "odd": {1, 2}, "_trace": np.zeros(3)}
    h = types.SimpleNamespace(trace=None, mon=types.SimpleNamespace(export=lambda: 1 / 0))
    PT.write_broken(tmp_path, e, types.SimpleNamespace(rec=None, h=h, rows=[1]))
    r = json.loads((tmp_path / "record_so_far.json").read_text())
    assert r["pauses"] == [{"op": 1}] and "_trace" not in r and (tmp_path / "broken.json").exists() and "signals_so_far.npz could not be written" in capsys.readouterr().err


def test_refusals_leave_no_folder(toy, monkeypatch, capsys):
    monkeypatch.setattr(PT, "machine_problems", lambda: ["another run of this project is active: 1 x"])
    assert toy.start_test() == 2 and "another run" in capsys.readouterr().out
    monkeypatch.setattr(PT, "machine_problems", lambda: [])
    (toy.tmp / "LOG.md").write_text("")
    assert toy.start_test() == 2 and "exactly one row" in capsys.readouterr().out
    held = PT.lock()
    assert toy.start_test() == 2 and "running already" in capsys.readouterr().out
    held.close()
    monkeypatch.setattr(S, "ENABLED", False)
    assert toy.start_test() == 2 and "switched off" in capsys.readouterr().out and not (toy.tmp / "start").exists()


def test_it_is_still_switched_off_and_the_first_look_starts_nothing():
    text = (HERE / "pausing_source.py").read_text(encoding="utf-8")
    assert re.search(r"^ENABLED = False\b", text, re.M) and S.ENABLED is False
