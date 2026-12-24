"""Worker and runner of a camera solve as REAL PROCESSES (review of the camera route, question 3, cases (a) to (e); case (f) from the review of the repairs). SKIPPED BY DEFAULT and never run so far
(2026-12-24): it needs up to three Python processes at a time (this one, the runner, its worker) and sends real signals to processes it started itself.

  RUBIKNETIC_REAL_PROCESSES=1 python -B -m pytest -p no:cacheprovider -o addopts="" experiments/D49_g6_offline/test_d49_camera_processes.py

Run it on the Linux disk (pytest's tmp_path under /tmp), with nothing else running. MuJoCo is blocked in every process, also in the worker (this module is the first
thing a worker imports). Reader, planner and tour are the stand-ins of ``g6_camera_standin.py``. Only the set-up is tested by default, inside one process."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402
import os  # noqa: E402
import signal  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

import g6_camera_run as CR  # noqa: E402
import g6_camera_standin as SI  # noqa: E402
import g6_camera_start as CS  # noqa: E402
import g6_combined as GC  # noqa: E402
import g6_exec as X  # noqa: E402
import g6_fake_executor as F  # noqa: E402
import g6_integrity as GI  # noqa: E402
import test_d49_interruptions as T  # noqa: E402

HERE = Path(__file__).resolve().parent
real = pytest.mark.skipif(os.environ.get("RUBIKNETIC_REAL_PROCESSES") != "1", reason="needs several Python processes; RUBIKNETIC_REAL_PROCESSES=1 switches it on")
FIRST, SECOND = "g6f_28145", "g6f_28146"                                         # two replayed tours that pass
OUTSIDE_LIMIT_S = 170


# ---- the runner's side (its own process in the real cases) -----------------------------------------------------------------------------------
def setting(folder: Path) -> tuple[dict, dict, dict]:
    """The same two-solve camera list at every start: (list, solve -> recorded tour, solution -> plan)."""
    from test_d49_camera_run import KIND, camera_doc
    CS.PLANNING_COUNTS.setdefault(KIND, CS.PLANNING_COUNTS["random_moves"])
    paper, src = F.d10_fixture_trials(folder / "fix", {t: int(t[1:]) for t in F.D10_TIDS[:2]}, 500000, interruption_rule="v3.1")
    return camera_doc(paper), src, {t["solution"]: json.loads((folder / "fix" / t["plan"]).read_text()) for t in paper["trials"]}


def orders(folder: Path) -> dict:
    f = Path(folder) / "orders.json"
    return json.loads(f.read_text()) if f.is_file() else {}


def job(j: dict, executor):
    """What the worker does: the runner's own job, with the orders of the case. Defined here so that a worker imports this module, and with it the block of MuJoCo."""
    o = orders(Path(j["camera"]["out"]).parent)
    CR.ANSWER_S, CR.POLL_S = o.get("answer_s", 60.0), 0.05
    if o.get("worker_dies_with_open_question") and j["start_k"] == 1:
        write = CR.write_new

        def dying(path, raw):
            write(path, raw)
            if path.name == "ask_1.json":
                os.kill(os.getpid(), signal.SIGKILL)
        CR.write_new = dying
    key, rec, arrays = X.run_job(j, executor)
    if o.get("runner_dies_while_the_result_returns") and j["start_k"] == 1:
        folder = Path(j["camera"]["out"]).parent
        (folder / "returning").write_text("1")
        until(lambda: (folder / "died").exists())                                # now nobody reads the result, and it is far larger than a pipe holds
        arrays = {**arrays, "signals": os.urandom(4_000_000)}
    return key, rec, arrays


def start(folder: Path, in_process: bool = False) -> int:
    folder = Path(folder)
    doc, src, book = setting(folder)
    doc, info = X.load_g6_trials(doc, base=folder / "fix")
    t = [0.0]
    return X.execute(folder / "run", doc, info, "c+smoke", T.ENV, "c", executor=SI.StandInCameraExecutor(src, SI.StandInSide(book)), code=T.CODE, log=print,
                     in_process=in_process, check_git=False, mem_available=lambda: 10.0, sleep=lambda s: t.__setitem__(0, t[0] + s), clock=lambda: t[0], job=job,
                     attempt_registry=folder / "reg.jsonl")


def verdict(folder: Path) -> dict:
    folder = Path(folder)
    doc, _, _ = setting(folder)
    v = GC.combined_verdict(folder / "run", doc, folder / "fix", code=T.CODE, git=lambda *a: "", attempt_registry=folder / "reg.jsonl")
    return {"status": v["combined_status"], "passed": T.passed(v), "problems": v["primary"]["integrity_problems"] + v["comparison"]["disagreements"],
            "attempts": [[x["tid"], x["cause"], x["decision"]] for x in v["interruptions"]["attempts"]]}


def main(what: str, folder: str) -> int:
    folder = Path(folder)
    X.RESUME_ENABLED, CR.POLL_S = True, 0.05                                     # for this test process only; the module keeps False
    o = orders(folder)
    write = CR.write_new

    def answer(path, raw):
        if path.name == "logged_1.json" and FIRST in path.parent.name and path.parent.name.endswith("attempt1"):
            if o.get("runner_dies_before_its_answer") and not (folder / "died").exists():
                (folder / "died").write_text("1")
                os.kill(os.getpid(), signal.SIGKILL)                             # the line is in the registry, the answer is not written
            time.sleep(o.get("answer_after_s", 0.0))
        write(path, raw)
    CR.write_new = answer
    serve = CR.serve

    def look(d, append):                                                         # called in the runner's waiting loop
        if o.get("runner_dies_while_the_result_returns") and (folder / "returning").exists() and not (folder / "died").exists():
            (folder / "died").write_text("1")
            os.kill(os.getpid(), signal.SIGKILL)
        serve(d, append)
    CR.serve = look
    try:
        if what == "start":
            start(folder)
        elif what == "evidence":
            X.write_evidence(folder / "run", setting(folder)[0], folder / "reg.jsonl")
        else:
            (folder / "verdict.json").write_text(json.dumps(verdict(folder)))
    except X.Interrupted as e:
        print(f"INTERRUPTED: {e}")
        return X.EXIT_INTERRUPTED
    except X.Refusal as e:
        print(f"REFUSED: {e}")
        return X.EXIT_REFUSED
    return X.EXIT_OK


# ---- the test's side --------------------------------------------------------------------------------------------------------------------------
def workers(folder: Path) -> list[int]:
    """Processes that carry the marker of this run in their environment: its workers, also when their runner is gone."""
    mark, out = f"{X.G6_RUNNER_ENV}={(folder / 'run').resolve()}".encode(), []
    for p in Path("/proc").iterdir():
        if p.name.isdigit() and int(p.name) != os.getpid():
            try:
                if mark in (p / "environ").read_bytes().split(b"\0") and b"State:\tZ" not in (p / "status").read_bytes():
                    out.append(int(p.name))
            except OSError:
                pass
    return out


def until(what, limit_s: float = 60.0) -> None:
    end = time.monotonic() + limit_s
    while not what():
        assert time.monotonic() < end, "waited too long"
        time.sleep(0.05)


class Runs:
    def __init__(self, folder: Path, **o):
        assert not str(folder.resolve()).startswith("/mnt/"), "use the Linux disk"
        self.folder, self.started = folder, []
        (folder / "orders.json").write_text(json.dumps(o))
        self.d = CR.attempt_folder(folder / "run", ("G6fake", FIRST), 1)

    def begin(self, what: str) -> subprocess.Popen:
        env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(HERE.parents[1] / "src"), str(HERE), str(HERE.parent / "D53_g6_s1_tools")]), "OMP_NUM_THREADS": "1"}
        p = subprocess.Popen([sys.executable, "-B", "-c", "import sys, test_d49_camera_processes as P; sys.exit(P.main(*sys.argv[1:]))", what, str(self.folder)], env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.started.append(p)
        return p

    def run(self, what: str) -> tuple[int, str]:
        text, _ = (p := self.begin(what)).communicate(timeout=OUTSIDE_LIMIT_S)
        return p.returncode, text

    def verdict(self) -> dict:
        rc, text = self.run("verdict")
        assert rc == 0, text
        return json.loads((self.folder / "verdict.json").read_text())

    def readings(self) -> list:
        return [(x["tid"], x["attempt"]) for x in GI.read_registry(self.folder / "reg.jsonl") if x.get("kind") == CR.READING]


@pytest.fixture
def runs(tmp_path):
    made = []

    def make(**o):
        made.append(Runs(tmp_path, **o))
        return made[-1]
    yield make
    left = workers(tmp_path)                                                     # case (e): after EVERY case nothing of ours is left over
    for pid in left:
        os.kill(pid, signal.SIGKILL)
    for r in made:
        for p in r.started:
            if p.poll() is None:
                p.kill()
                p.wait()
                left.append(p.pid)
    assert left == [], f"left over and ended by the test: {left}"


@real
def test_a_a_normal_run(runs):
    r = runs()
    rc, text = r.run("start")
    assert rc == 0, text
    assert r.verdict() == {"status": "REPORTED", "passed": [FIRST, SECOND], "problems": [], "attempts": []}
    assert r.readings() == [(FIRST, 1), (SECOND, 1)]


@real
def test_b_the_runner_is_ended_between_the_registry_line_and_its_answer(runs):
    """The worker waits in vain and gives up; the arms have not moved. The solve has failed (nobody can prove the cause), the other one runs."""
    r = runs(runner_dies_before_its_answer=True, answer_s=5.0)
    rc, text = r.run("start")
    assert rc == -signal.SIGKILL, text
    assert r.readings() == [(FIRST, 1)] and not (r.d / "logged_1.json").exists() and not (r.d / "plan_result.json").exists()
    until(lambda: not workers(r.folder))                                         # it ends by itself after answer_s
    assert not (r.d / "START.json").exists()
    assert r.run("start")[0] == X.EXIT_REFUSED                                   # first the evidence
    rc, text = r.run("evidence")
    assert rc == 0, text
    rc, text = r.run("start")
    assert rc == 0, text
    v = r.verdict()
    assert v["status"] == "REPORTED" and v["passed"] == [SECOND] and v["attempts"] == [[FIRST, "unproven", "failed"]], v
    assert r.readings() == [(FIRST, 1), (SECOND, 1)]


@real
def test_c_the_worker_ends_while_its_question_is_open(runs):
    r = runs(worker_dies_with_open_question=True)
    rc, text = r.run("start")
    assert rc == X.EXIT_INTERRUPTED, text
    assert not (r.d / "plan_result.json").exists() and len(r.readings()) <= 1    # answered or not: never twice, and nothing was planned
    rc, text = r.run("start")
    assert rc == 0, text
    v = r.verdict()
    assert v["status"] == "REPORTED" and v["passed"] == [SECOND] and v["attempts"] == [[FIRST, "unproven", "failed"]], v


@real
def test_d_a_worker_that_is_halted_longer_than_its_patience_goes_on(runs):
    """As a memory pause does it. The runner answers during the halt; the worker, awake again, finds the answer although its time is over."""
    r = runs(answer_s=4.0, answer_after_s=2.0)
    p = r.begin("start")
    until(lambda: (r.d / "ask_1.json").exists() or p.poll() is not None)
    (pid,) = [q for q in workers(r.folder) if b"spawn_main" in Path(f"/proc/{q}/cmdline").read_bytes()]      # without the helper process of multiprocessing
    os.kill(pid, signal.SIGSTOP)
    try:
        assert not (r.d / "logged_1.json").exists(), "the answer came before the halt: the case was not set up"
        until(lambda: (r.d / "logged_1.json").exists())
        time.sleep(5.0)
    finally:
        os.kill(pid, signal.SIGCONT)
    text, _ = p.communicate(timeout=OUTSIDE_LIMIT_S)
    assert p.returncode == 0, text
    assert r.verdict()["passed"] == [FIRST, SECOND]


@real
def test_f_the_runner_dies_while_a_worker_returns_a_large_result(runs):
    """The tour is over, its result does not fit into the pipe, and nobody reads it. `INFERENCE`: the worker hangs then. It must not be lost from sight: the evidence
    command names it and refuses until it is ended. The solve has failed; no half result is ever taken for a record."""
    r = runs(runner_dies_while_the_result_returns=True)
    rc, text = r.run("start")
    assert rc == -signal.SIGKILL, text
    assert (r.d / "START.json").exists() and not (r.folder / "run" / "G6fake" / f"{FIRST}.json").exists()
    time.sleep(3.0)
    left = workers(r.folder)
    if left:                                                                     # it hangs: the way out that the program itself names
        rc, text = r.run("evidence")
        assert rc == X.EXIT_REFUSED and "kill -KILL" in text and any(str(p) in text for p in left), text
        for pid in left:
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        until(lambda: not workers(r.folder))
    rc, text = r.run("evidence")
    assert rc == 0, text
    rc, text = r.run("start")
    assert rc == 0, text
    v = r.verdict()
    assert v["status"] == "REPORTED" and v["passed"] == [SECOND] and v["attempts"] == [[FIRST, "unproven", "failed"]], v


# ---- by default: the set-up alone, in one process ------------------------------------------------------------------------------------------------
def test_the_set_up_of_these_cases_works_in_one_process(tmp_path, monkeypatch):
    monkeypatch.setattr(CR, "ANSWER_S", 60.0)                                    # restored afterwards, like the next one
    monkeypatch.setattr(CR, "POLL_S", 0.05)
    monkeypatch.setattr(CS, "PLANNING_COUNTS", dict(CS.PLANNING_COUNTS))
    monkeypatch.setattr(CR, "write_new", CR.write_new)
    monkeypatch.setattr(CR, "serve", CR.serve)
    monkeypatch.setattr(X, "RESUME_ENABLED", True)
    assert start(tmp_path, in_process=True) == 2
    assert verdict(tmp_path) == {"status": "REPORTED", "passed": [FIRST, SECOND], "problems": [], "attempts": []}
    assert main("verdict", str(tmp_path)) == 0 and json.loads((tmp_path / "verdict.json").read_text())["status"] == "REPORTED"
    monkeypatch.undo()
    assert X.RESUME_ENABLED is False
