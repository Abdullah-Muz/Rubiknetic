"""Tests of tools/after_pilot_queue.sh in test mode (AFTER_PILOT_QUEUE_TEST=1): fake jobs (a shell script, no MuJoCo),
fake ps, fake free, fake /proc, a synthetic pilot folder and replay checkout in tmp_path. Nothing outside tmp_path is
written; no real job runs. Run (WSL, repo root):

  python -B -m pytest -p no:cacheprovider -o addopts="" -q tools/test_after_pilot_queue.py
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import fcntl  # noqa: E402
import os  # noqa: E402
import signal  # noqa: E402
import subprocess  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

QUEUE = Path(__file__).resolve().parent / "after_pilot_queue.sh"
JOBS = ["replay_Q2", "replay_Q1", "replay_Q2c", "replay_Q1c", "gif_record", "gif_frames"]
COMMIT = "2276c247782d8b2cc96298f9b75b7ba79af4352c"
MODEL = "third_party_cad/robot/generated/xarm7_g2_1305+.xml"
TABLE = "experiments/D8_alignment/results/tables/tilt_4x2_1.19T_s1_r8_h1.5_q16x48.npz"
FREE_OK = ("               total        used        free      shared  buff/cache   available\n"
           "Mem:              14           4           4           0           5           9\n"
           "Swap:              4           0           4\n")


@pytest.fixture
def q(tmp_path):
    t = tmp_path
    (t / "pilot_r2" / "logs").mkdir(parents=True)
    (t / "pilot_r2" / "logs" / "PILOT_DONE").write_text("")
    (t / "pilot_r2" / "run").mkdir()
    code = t / "code"
    (code / "experiments" / "D41_rca_replay").mkdir(parents=True)
    (code / "experiments" / "D41_rca_replay" / "replay.py").write_text("# stand-in\n")
    (code / ".git").mkdir()
    (code / ".git" / "HEAD").write_text(COMMIT + "\n")
    gif = t / "gif"
    (gif / "experiments" / "D50_tour_gif").mkdir(parents=True)
    (gif / "experiments" / "D50_tour_gif" / "make_tour_gif.py").write_text("# stand-in\n")
    (code / "src" / "rubiknetic").mkdir(parents=True)
    for root in (code, gif):                       # the git-ignored robot model, reachable in each checkout (fake)
        (root / MODEL).parent.mkdir(parents=True)
        (root / MODEL).write_text("<mujoco/>\n")
        (root / TABLE).parent.mkdir(parents=True)  # and the git-ignored magnet table (fake)
        (root / TABLE).write_bytes(b"npz")
    (t / "proc" / "123").mkdir(parents=True)
    (t / "proc" / "123" / "maps").write_text("7f00 r-xp /usr/lib/x86_64-linux-gnu/libc.so.6\n")
    (t / "ps.txt").write_text("PID PPID COMMAND\n1 0 /sbin/init\n200 1 -bash\n")
    (t / "free.txt").write_text(FREE_OK)
    runner = t / "fakejob"
    runner.write_text(
        '#!/bin/bash\necho "$1" >> "$FAKE_CALLS"\necho "fake output of $1"\n'
        '[ "$1" = "$FAKE_PS_AFTER" ] && echo "999 1 python -B experiments/E9_scored_g4/run.py smoke" >> "$FAKE_PS"\n'
        '[ "$1" = "$FAKE_WRITE" ] && touch "$FAKE_PR2/run/stray_file"\n'
        'if [ "$1" = "$FAKE_SLEEP" ]; then echo $$ > "$FAKE_PIDFILE"; sleep 30; fi\n'
        '[ "$1" = "$FAKE_FAIL" ] && exit 4\nexit 0\n')
    runner.chmod(0o755)
    env = dict(os.environ, AFTER_PILOT_QUEUE_TEST="1", AQ_LOGDIR=str(t / "out" / "queue"),
               AQ_PILOT_DONE=str(t / "pilot_r2" / "logs" / "PILOT_DONE"), AQ_PR2DIR=str(t / "pilot_r2"),
               AQ_CODE=str(code), AQ_GIF=str(gif), AQ_GIF_OUT=str(t / "gifout"), AQ_REPLAY_OUT=str(t / "out"),
               AQ_JOB_RUNNER=str(runner), AQ_PS=f"cat {t / 'ps.txt'}", AQ_FREE=f"cat {t / 'free.txt'}",
               AQ_PROC=str(t / "proc"), AQ_STAMP_SLEEP="0", AQ_POLL_S="1",
               FAKE_CALLS=str(t / "calls.txt"), FAKE_PS=str(t / "ps.txt"), FAKE_PR2=str(t / "pilot_r2"),
               FAKE_PIDFILE=str(t / "fake.pid"), FAKE_FAIL="", FAKE_WRITE="", FAKE_SLEEP="", FAKE_PS_AFTER="")
    return {"t": t, "env": env, "log": t / "out" / "queue", "code": code, "gif": gif}


def run(q, *args, **extra):
    return subprocess.run(["bash", str(QUEUE), *args], env=dict(q["env"], **extra), capture_output=True, text=True,
                          timeout=120)


def calls(q):
    p = q["t"] / "calls.txt"
    return p.read_text().split() if p.exists() else []


def qlog(q):
    return (q["log"] / "queue.log").read_text()


def assert_refused(r, text, q, expect_calls=()):
    assert r.returncode == 2, (r.returncode, r.stdout, r.stderr)
    assert text in r.stderr, r.stderr
    assert calls(q) == list(expect_calls)


# ---- full run, log contents, resume ---------------------------------------------------------------------------------
def test_full_run_in_order_with_log(q):
    r = run(q)
    assert r.returncode == 0, r.stderr
    assert calls(q) == JOBS
    L = qlog(q)
    for j in JOBS:
        assert (q["log"] / f"{j}.ok").read_text().startswith(f"job={j} exit=0 start=")
        assert f"START {j} cmd: {q['t'] / 'fakejob'} {j}" in L
        end = [ln for ln in L.splitlines() if f"END {j} exit=0" in ln]
        assert len(end) == 1 and "start=" in end[0] and "end=" in end[0] and "wall_s=" in end[0]
        assert end[0].split("peak_rss_kb=")[1].split()[0].isdigit()
        assert (q["log"] / f"{j}.log").read_text() == f"fake output of {j}\n"
        assert "Maximum resident set size" in (q["log"] / f"{j}.time").read_text()
    assert "QUEUE done" in L
    assert not any(p.name == "stray_file" for p in q["t"].joinpath("pilot_r2").rglob("*"))


def test_rerun_after_success_skips_everything(q):
    assert run(q).returncode == 0
    (q["t"] / "calls.txt").unlink()
    r = run(q)
    assert r.returncode == 0 and calls(q) == [] and qlog(q).count("SKIP") == 6


def test_stops_on_first_failure_and_resumes(q):
    r = run(q, FAKE_FAIL="replay_Q2c")
    assert r.returncode == 1
    assert calls(q) == ["replay_Q2", "replay_Q1", "replay_Q2c"]
    assert "exit=4" in (q["log"] / "replay_Q2c.failed").read_text()
    assert not (q["log"] / "replay_Q2c.ok").exists() and not (q["log"] / "replay_Q1c.ok").exists()
    assert "QUEUE stopped at the first failure: replay_Q2c" in qlog(q)
    # a recorded failure is not retried silently
    (q["t"] / "calls.txt").unlink()
    assert_refused(run(q), "replay_Q2c failed before", q)
    # --retry-failed: done jobs skipped, the failed one and the rest run; the old log kept
    r = run(q, "--retry-failed")
    assert r.returncode == 0, r.stderr
    assert calls(q) == ["replay_Q2c", "replay_Q1c", "gif_record", "gif_frames"]
    assert list(q["log"].glob("replay_Q2c.log.prev-*")) and list(q["log"].glob("replay_Q2c.failed.prev-*"))
    assert all((q["log"] / f"{j}.ok").exists() for j in JOBS)


def test_write_under_pilot_r2_is_a_failure(q):
    r = run(q, FAKE_WRITE="replay_Q1")
    assert r.returncode == 1
    assert calls(q) == ["replay_Q2", "replay_Q1"]
    assert "stray_file" in (q["log"] / "replay_Q1.failed").read_text()


# ---- refusals before the first job -----------------------------------------------------------------------------------
def test_refused_without_pilot_done(q):
    (q["t"] / "pilot_r2" / "logs" / "PILOT_DONE").unlink()
    assert_refused(run(q), "PILOT_DONE absent", q)
    assert "REFUSED" in qlog(q)


@pytest.mark.parametrize("line", ["77 1 /home/fwdev/.venvs/rubiknetic/bin/python -B experiments/E9_scored_g4/run.py smoke",
                                  "78 1 bash experiments/E9_scored_g4/pilot_r2/run_pilot.sh",
                                  "79 1 python -B experiments/D28_g4_planner/seq_tour.py 28146"])
def test_refused_while_pr2_process_alive(q, line):
    (q["t"] / "ps.txt").write_text(f"PID PPID COMMAND\n1 0 /sbin/init\n{line}\n")
    assert_refused(run(q), "PR2 run.py / run_pilot.sh / seq_tour process is alive", q)


@pytest.mark.parametrize("line", ["80 1 python -B -u /x/experiments/D51_pr2_rca/replay_pr2.py --preset Q2",
                                  "81 1 python -B experiments/D41_rca_replay/replay.py --preset R1",
                                  "82 1 python -B experiments/D50_tour_gif/make_tour_gif.py record",
                                  "83 1 python -c import mujoco"])
def test_refused_while_other_mujoco_job_named(q, line):
    (q["t"] / "ps.txt").write_text(f"PID PPID COMMAND\n1 0 /sbin/init\n{line}\n")
    assert_refused(run(q), "another MuJoCo job of this project is running", q)


def test_refused_while_libmujoco_mapped(q):
    (q["t"] / "proc" / "4242").mkdir()
    (q["t"] / "proc" / "4242" / "maps").write_text("7f00 r-xp /home/fwdev/.venvs/x/mujoco/libmujoco.so.3.2.7\n")
    assert_refused(run(q), "libmujoco loaded: 4242", q)


def test_similar_names_not_matched(q):
    (q["t"] / "ps.txt").write_text("PID PPID COMMAND\n1 0 /sbin/init\n90 1 python rerun.py\n91 1 vim run.pyx\n")
    assert run(q).returncode == 0


@pytest.mark.parametrize("avail,text", [("4", "only 4 GB available"), ("x", "cannot read 'available'")])
def test_refused_low_or_unreadable_memory(q, avail, text):
    (q["t"] / "free.txt").write_text(FREE_OK.replace("           9\n", f"           {avail}\n"))
    assert_refused(run(q), text, q)


def test_five_gb_is_enough(q):
    (q["t"] / "free.txt").write_text(FREE_OK.replace("           9\n", "           5\n"))
    assert run(q).returncode == 0


def test_refused_replay_checkout_missing(q):
    (q["code"] / "experiments" / "D41_rca_replay" / "replay.py").unlink()
    assert_refused(run(q), "replay checkout", q)


def test_refused_replay_checkout_wrong_commit(q):
    (q["code"] / ".git" / "HEAD").write_text("e3fa63b0000000000000000000000000000000000\n")
    assert_refused(run(q), f"expected detached {COMMIT}", q)


def test_refused_replay_checkout_not_detached(q):
    (q["code"] / ".git" / "HEAD").write_text("ref: refs/heads/main\n")
    assert_refused(run(q), "HEAD is 'ref: refs/heads/main'", q)


def test_worktree_gitdir_file_accepted(q):
    gd = q["t"] / "maingit" / "worktrees" / "code"
    gd.mkdir(parents=True)
    (gd / "HEAD").write_text(COMMIT + "\n")
    (q["code"] / ".git" / "HEAD").unlink()
    (q["code"] / ".git").rmdir()
    (q["code"] / ".git").write_text(f"gitdir: {gd}\n")
    assert run(q).returncode == 0


def test_windows_gitdir_is_mapped_to_mnt(q):
    (q["code"] / ".git" / "HEAD").unlink()
    (q["code"] / ".git").rmdir()
    (q["code"] / ".git").write_text("gitdir: Z:/nonexistent/.git/worktrees/code\r\n")
    assert_refused(run(q), "unreadable /mnt/z/nonexistent/.git/worktrees/code/HEAD", q)


def test_output_under_pilot_r2_refused(q):
    for var in ("AQ_LOGDIR", "AQ_REPLAY_OUT", "AQ_GIF_OUT"):
        r = run(q, **{var: str(q["t"] / "pilot_r2" / "run" / "x")})
        assert r.returncode == 2 and "is under" in r.stderr and calls(q) == []
    assert not (q["t"] / "pilot_r2" / "run" / "x").exists()


def test_refused_when_another_queue_holds_lock(q):
    q["log"].mkdir(parents=True)
    with open(q["log"] / ".lock", "w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert_refused(run(q), "holds", q)


def test_test_mode_guards(q):
    r = run(q, AQ_PROC="")
    assert r.returncode == 2 and "AQ_PROC is required" in r.stderr
    r = run(q, AQ_LOGDIR="/mnt/c/dev/Rubiknetic_wt_pr2_rca/experiments/D51_pr2_rca/out/queue")
    assert r.returncode == 2 and "test mode with AQ_LOGDIR" in r.stderr
    assert calls(q) == []


# ---- refusals between jobs (checks run before every job) -------------------------------------------------------------
def test_process_appearing_mid_queue_stops_before_next_job_then_resume(q):
    r = run(q, FAKE_PS_AFTER="replay_Q1")
    assert r.returncode == 2 and "process is alive" in r.stderr
    assert calls(q) == ["replay_Q2", "replay_Q1"]
    assert (q["log"] / "replay_Q1.ok").exists() and not (q["log"] / "replay_Q2c.failed").exists()
    (q["t"] / "ps.txt").write_text("PID PPID COMMAND\n1 0 /sbin/init\n")
    (q["t"] / "calls.txt").unlink()
    r = run(q)
    assert r.returncode == 0 and calls(q) == JOBS[2:]


def test_gif_inputs_checked_at_their_turn(q):
    (q["gif"] / "experiments" / "D50_tour_gif" / "make_tour_gif.py").unlink()
    r = run(q)
    assert r.returncode == 2 and "make_tour_gif.py missing" in r.stderr
    assert calls(q) == JOBS[:4]


def test_gif_frames_needs_recorded_gif_record(q):
    r = run(q, FAKE_FAIL="gif_record")
    assert r.returncode == 1 and calls(q) == JOBS[:5] and not (q["log"] / "gif_frames.log").exists()


# ---- waiting, interruption, list, dry run ---------------------------------------------------------------------------
def test_wait_min_waits_for_pilot_done(q):
    done = q["t"] / "pilot_r2" / "logs" / "PILOT_DONE"
    done.unlink()
    threading.Timer(2.5, lambda: done.write_text("")).start()
    r = run(q, "--wait-min", "1")
    assert r.returncode == 0, r.stderr
    assert "WAIT replay_Q2: PILOT_DONE absent" in qlog(q) and calls(q) == JOBS


def test_bad_wait_min_refused(q):
    assert run(q, "--wait-min", "x").returncode == 2


def test_sigterm_stops_job_tree_and_records_no_success(q):
    p = subprocess.Popen(["bash", str(QUEUE)], env=dict(q["env"], FAKE_SLEEP="replay_Q1"),
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    pidfile = q["t"] / "fake.pid"
    for _ in range(200):
        if pidfile.exists() and pidfile.read_text().strip():
            break
        time.sleep(0.05)
    fake_pid = int(pidfile.read_text())
    p.send_signal(signal.SIGTERM)
    p.wait(timeout=20)
    assert p.returncode == 3
    assert (q["log"] / "replay_Q2.ok").exists() and not (q["log"] / "replay_Q1.ok").exists()
    assert not (q["log"] / "replay_Q1.failed").exists()
    assert "INTERRUPTED replay_Q1" in qlog(q)
    time.sleep(0.3)
    with pytest.raises(ProcessLookupError):
        os.kill(fake_pid, 0)
    (q["t"] / "calls.txt").unlink()
    r = run(q)
    assert r.returncode == 0 and calls(q) == JOBS[1:]


def test_list_and_dry_run_run_nothing(q):
    r = run(q, "--list")
    assert r.returncode == 0 and calls(q) == [] and all(j in r.stdout for j in JOBS) and "pending" in r.stdout
    r = run(q, "--dry-run")
    assert r.returncode == 0 and calls(q) == [] and "machine ready" in r.stdout
    (q["t"] / "pilot_r2" / "logs" / "PILOT_DONE").unlink()
    r = run(q, "--dry-run")
    assert "NOT READY: PILOT_DONE absent" in r.stdout and calls(q) == []


def test_real_mode_list_prints_real_commands():
    """--list in real mode only prints (no check, no job); it shows the fixed paths and the order."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("AQ_", "AFTER_PILOT"))}
    r = subprocess.run(["bash", str(QUEUE), "--list"], env=env, capture_output=True, text=True, timeout=30)
    assert r.returncode == 0
    lines = r.stdout.splitlines()
    assert [ln.split()[0] for ln in lines] == JOBS
    assert "--code /mnt/c/dev/Rubiknetic_wt_pr2_code --preset Q2 " in lines[0]
    assert "make_tour_gif.py record --out" in lines[4] and "MUJOCO_GL=egl" in lines[5]
    assert "pilot_r2" not in r.stdout


# ---- --config extra jobs (D51 option tests; added 2026-12-19) -------------------------------------------------------
REAL_CONF = Path(__file__).resolve().parent / "after_pilot_option_tests.conf"


def conf(q, text):
    p = q["t"] / "extra.conf"
    p.write_text(text)
    return str(p)


def extra(q, names_enabled):
    """A config of fake-runner entries: enabled ones per names_enabled {name: 0|1}."""
    lines = ["# test config", ""] + [f"{e} {n} {q['t'] / 'fakejob'} {n}" for n, e in names_enabled.items()]
    return conf(q, "\n".join(lines) + "\n")


def test_config_disabled_entries_change_nothing(q):
    c = extra(q, {"x_one": 0, "x_two": 0})
    r = run(q, "--config", c)
    assert r.returncode == 0 and calls(q) == JOBS
    assert "x_one" not in qlog(q)
    r = run(q, "--config", c, "--list")
    assert "config entries disabled (not run): x_one x_two" in r.stdout


def test_config_enabled_entries_run_after_builtins_in_file_order(q):
    c = extra(q, {"x_b": 1, "x_off": 0, "x_a": 1})
    r = run(q, "--config", c)
    assert r.returncode == 0, r.stderr
    assert calls(q) == JOBS + ["x_b", "x_a"]
    assert (q["log"] / "x_a.ok").exists() and not (q["log"] / "x_off.ok").exists()
    assert f"START x_b cmd: {q['t'] / 'fakejob'} x_b" in qlog(q)


def test_config_enable_and_only_config(q):
    c = extra(q, {"x_b": 0, "x_off": 0, "x_a": 0})
    r = run(q, "--config", c, "--only-config", "--enable", "x_a,x_b")
    assert r.returncode == 0, r.stderr
    assert calls(q) == ["x_b", "x_a"]                 # file order, not --enable order
    r = run(q, "--config", c, "--only-config", "--enable", "x_a,x_b")
    assert r.returncode == 0 and qlog(q).count("SKIP") == 2   # resumable as the built-in jobs


def test_config_jobs_get_the_same_gates_and_failure_stop(q):
    c = extra(q, {"x_a": 1, "x_b": 1})
    (q["t"] / "free.txt").write_text(FREE_OK.replace("           9\n", "           3\n"))
    r = run(q, "--config", c, "--only-config")
    assert_refused(r, "only 3 GB available", q)
    (q["t"] / "free.txt").write_text(FREE_OK)
    r = run(q, "--config", c, "--only-config", FAKE_FAIL="x_a")
    assert r.returncode == 1 and calls(q) == ["x_a"] and (q["log"] / "x_a.failed").exists()
    r = run(q, "--config", c, "--only-config", FAKE_WRITE="")
    assert_refused(r, "x_a failed before", q, ["x_a"])


@pytest.mark.parametrize("text,msg", [
    ("1 x_a\n", "is not '<0|1> <name> <command>'"),
    ("2 x_a cmd\n", "is not '<0|1> <name> <command>'"),
    ("1 X-A cmd\n", "is not '<0|1> <name> <command>'"),
    ("1 x_a cmd\n0 x_a cmd\n", "appears twice"),
    ("1 replay_Q2 cmd\n", "clashes with a built-in job"),
])
def test_config_malformed_refused_before_anything(q, text, msg):
    r = run(q, "--config", conf(q, text))
    assert_refused(r, msg, q)
    assert not (q["log"] / "queue.log").exists()


def test_config_option_misuse_refused(q):
    c = extra(q, {"x_a": 0})
    assert_refused(run(q, "--enable", "x_a"), "need --config", q)
    assert_refused(run(q, "--only-config"), "need --config", q)
    assert_refused(run(q, "--config", c, "--enable", "x_zz"), "no such entry", q)
    assert_refused(run(q, "--config", c, "--only-config"), "no enabled entry", q)
    assert_refused(run(q, "--config", str(q["t"] / "nope.conf")), "not found", q)
    assert_refused(run(q, "--config", "/mnt/c/dev/x.conf"), "test mode with --config", q)


def test_real_option_tests_conf_all_disabled_and_parsed():
    """The committed config: every entry disabled; --list in real mode parses it and shows the six jobs only."""
    lines = [ln for ln in REAL_CONF.read_text().splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    assert lines and all(ln.split()[0] == "0" for ln in lines)
    names = [ln.split()[1] for ln in lines]
    assert names == ["a2_s28153_ab", "a2_s28148_off", "a2_s28148_ab", "a2_s28153_off_regress", "a2_check",
                     "replay_Q3", "q3_analyse", "x6_t18_perturb", "x6_analyse", "x4_t18_squared", "x4_analyse",
                     "x7_q2_squared", "c5_s28154_squared", "c5_analyse", "replay_Q4", "q4_analyse",
                     "c5b_s28157_squared", "c5b_analyse"]
    env = {k: v for k, v in os.environ.items() if not k.startswith(("AQ_", "AFTER_PILOT"))}
    r = subprocess.run(["bash", str(QUEUE), "--config", str(REAL_CONF), "--list"], env=env, capture_output=True,
                       text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    assert [ln.split()[0] for ln in r.stdout.splitlines()[:6]] == JOBS
    assert "config entries disabled (not run): " + " ".join(names) in r.stdout
    r = subprocess.run(["bash", str(QUEUE), "--config", str(REAL_CONF), "--only-config", "--enable", "a2_check",
                        "--list"], env=env, capture_output=True, text=True, timeout=30)
    assert r.returncode == 0 and r.stdout.splitlines()[0].split()[0] == "a2_check"
    assert "option_test.sh a2_check" in r.stdout and "pilot_r2" not in r.stdout


def test_config_job_named_like_a_builtin_kind_skips_builtin_input_checks(q):
    """A config entry called replay_* is not a D51 replay: the replay checkout's input check does not apply to it."""
    (q["code"] / "experiments" / "D41_rca_replay" / "replay.py").unlink()
    c = extra(q, {"replay_Q3": 1})
    r = run(q, "--config", c, "--only-config")
    assert r.returncode == 0, r.stderr
    assert calls(q) == ["replay_Q3"]


# ---- 2026-12-20: (a) Windows-git checkout, (b) git-ignored robot model, review order --------------------------------
def test_refused_when_robot_model_missing_in_replay_checkout(q):
    """(b): third_party_cad is git-ignored, so a fresh checkout has no robot model; the replays are refused."""
    (q["code"] / MODEL).unlink()
    assert_refused(run(q), "robot model not reachable", q)
    r = run(q, "--dry-run")
    assert "INPUTS NOT READY" in r.stdout and "third_party_cad" in r.stdout and calls(q) == []


def test_robot_model_through_a_link_to_the_main_tree_accepted(q):
    """The runbook's link (checkout/third_party_cad -> the main tree's copy) satisfies the check."""
    import shutil
    main_cad = q["t"] / "maintree" / "third_party_cad"
    main_cad.parent.mkdir()
    shutil.move(str(q["code"] / "third_party_cad"), str(main_cad))
    (q["code"] / "third_party_cad").symlink_to(main_cad)
    assert run(q).returncode == 0 and calls(q) == JOBS


def test_gif_refused_when_robot_model_missing_at_its_turn(q):
    (q["gif"] / MODEL).unlink()
    r = run(q)
    assert r.returncode == 2 and "robot model not reachable" in r.stderr and calls(q) == JOBS[:4]


def test_refused_incomplete_checkout_without_src(q):
    (q["code"] / "src" / "rubiknetic").rmdir()
    assert_refused(run(q), "create it with WINDOWS git", q)


def _windows_gitdir(q, gitdir_line, head=COMMIT):
    (q["code"] / ".git" / "HEAD").unlink()
    (q["code"] / ".git").rmdir()
    (q["code"] / ".git").write_text(gitdir_line)
    drives = q["t"] / "drives"
    gd = drives / "c" / "dev" / "Rubiknetic" / ".git" / "worktrees" / "Rubiknetic_wt_pr2_code"
    gd.mkdir(parents=True)
    (gd / "HEAD").write_text(head + "\n")
    return str(drives)


def test_windows_git_checkout_accepted(q):
    """(a): a worktree made by Windows git has a drive-letter gitdir; the queue maps it (here onto AQ_DRIVE_ROOT in
    place of /mnt) and reads HEAD without calling git."""
    root = _windows_gitdir(q, "gitdir: C:/dev/Rubiknetic/.git/worktrees/Rubiknetic_wt_pr2_code\r\n")
    r = run(q, AQ_DRIVE_ROOT=root)
    assert r.returncode == 0, r.stderr
    assert calls(q) == JOBS


def test_wsl_git_checkout_refused(q):
    """(a): a worktree made by WSL git names a /mnt/... gitdir; WSL git cannot read the main repository's objects, so
    such a checkout is refused with the Windows-git instruction."""
    root = _windows_gitdir(q, "")
    (q["code"] / ".git").write_text(f"gitdir: {root}/c/dev/Rubiknetic/.git/worktrees/Rubiknetic_wt_pr2_code\n")
    assert_refused(run(q, AQ_DRIVE_ROOT=root), "made by WSL git", q)
    r = run(q, "--dry-run", AQ_DRIVE_ROOT=root)
    assert "re-create it with WINDOWS git" in r.stdout


def test_drive_root_guard_in_test_mode(q):
    r = run(q, AQ_DRIVE_ROOT="/mnt/c")
    assert r.returncode == 2 and "AQ_DRIVE_ROOT" in r.stderr and calls(q) == []


def test_review_order_without_config(q):
    r = run(q, "--review-order")
    assert r.returncode == 0, r.stderr
    assert calls(q) == ["replay_Q1", "replay_Q2", "replay_Q2c", "replay_Q1c", "gif_record", "gif_frames"]


def test_review_order_places_enabled_x_entries_after_q2(q):
    c = extra(q, {"a2_check": 1, "x7_q2_squared": 1, "x4_t18_squared": 1, "x6_analyse": 0, "x6_t18_perturb": 1})
    r = run(q, "--review-order", "--config", c, "--list")
    assert [ln.split()[0] for ln in r.stdout.splitlines()[:10]] == [
        "replay_Q1", "replay_Q2", "x6_t18_perturb", "x4_t18_squared", "x7_q2_squared", "replay_Q2c", "replay_Q1c",
        "gif_record", "gif_frames", "a2_check"]
    r = run(q, "--review-order", "--config", c, "--only-config")
    assert r.returncode == 0, r.stderr
    assert calls(q) == ["x6_t18_perturb", "x4_t18_squared", "x7_q2_squared", "a2_check"]


def test_default_order_unchanged_with_x_entries(q):
    c = extra(q, {"x4_t18_squared": 1, "x6_t18_perturb": 1})
    r = run(q, "--config", c)
    assert r.returncode == 0 and calls(q) == JOBS + ["x4_t18_squared", "x6_t18_perturb"]


def test_x_replay_entries_get_the_checkout_checks(q):
    """X6/X4 replay from the same checkout: missing model or a WSL-made checkout refuses them like replay_*."""
    c = extra(q, {"x6_t18_perturb": 1, "x6_analyse": 1})
    (q["code"] / MODEL).unlink()
    assert_refused(run(q, "--config", c, "--only-config"), "robot model not reachable", q)
    for name in ("x4_t18_squared", "c5_s28154_squared", "replay_Q4", "c5b_s28157_squared"):
        assert_refused(run(q, "--config", extra(q, {name: 1}), "--only-config"), "robot model not reachable", q)
    c2 = extra(q, {"x6_analyse": 1, "q4_analyse": 1, "c5b_analyse": 1})
    r = run(q, "--config", c2, "--only-config")              # the analysis entries need no checkout
    assert r.returncode == 0 and calls(q) == ["x6_analyse", "q4_analyse", "c5b_analyse"]


def test_real_conf_review_order_list():
    env = {k: v for k, v in os.environ.items() if not k.startswith(("AQ_", "AFTER_PILOT"))}
    r = subprocess.run(["bash", str(QUEUE), "--review-order", "--config", str(REAL_CONF), "--enable",
                        "x6_t18_perturb,x6_analyse,x4_t18_squared,x4_analyse,c5_s28154_squared,c5_analyse",
                        "--list"], env=env,
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    names = [ln.split()[0] for ln in r.stdout.splitlines() if not ln.startswith("config entries")]
    assert names == ["replay_Q1", "replay_Q2", "x6_t18_perturb", "x6_analyse", "x4_t18_squared", "x4_analyse",
                     "c5_s28154_squared", "c5_analyse", "replay_Q2c", "replay_Q1c", "gif_record", "gif_frames"]
    assert "x_t18_variants.py run --variant c5" in r.stdout
    assert "x_t18_variants.py run --variant x6 --code /mnt/c/dev/Rubiknetic_wt_pr2_code" in r.stdout
    assert "pilot_r2" not in r.stdout


# ---- 2026-12-20 after PR2: Q4 (replay of s28157 t8) and C5b (its squared-core variant) -----------------------------
def test_q4_c5b_entries_disabled_and_real_commands():
    """The four new entries are disabled; enabled on the command line they list the real commands (nothing runs)."""
    lines = {ln.split()[1]: ln for ln in REAL_CONF.read_text().splitlines()
             if ln.strip() and not ln.lstrip().startswith("#")}
    for n in ("replay_Q4", "q4_analyse", "c5b_s28157_squared", "c5b_analyse"):
        assert lines[n].split()[0] == "0"
    assert "replay_pr2.py --code /mnt/c/dev/Rubiknetic_wt_pr2_code --preset Q4 --out " in lines["replay_Q4"]
    assert "cd /mnt/c/dev/Rubiknetic_wt_pr2_code && " in lines["replay_Q4"]
    assert lines["q4_analyse"].endswith("analyse_replay.py Q4")
    assert "x_t18_variants.py run --variant c5b --code /mnt/c/dev/Rubiknetic_wt_pr2_code" in lines["c5b_s28157_squared"]
    assert lines["c5b_analyse"].endswith("x_t18_variants.py analyse --variant c5b")
    assert all("pilot_r2" not in ln for ln in lines.values())
    env = {k: v for k, v in os.environ.items() if not k.startswith(("AQ_", "AFTER_PILOT"))}
    r = subprocess.run(["bash", str(QUEUE), "--review-order", "--config", str(REAL_CONF), "--only-config", "--enable",
                        "c5b_analyse,replay_Q4,x4_t18_squared,c5b_s28157_squared,q4_analyse,x7_q2_squared", "--list"],
                       env=env, capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    names = [ln.split()[0] for ln in r.stdout.splitlines() if not ln.startswith("config entries")]
    assert names == ["x4_t18_squared", "replay_Q4", "q4_analyse", "c5b_s28157_squared", "c5b_analyse",
                     "x7_q2_squared"]


def test_review_order_places_q4_c5b_after_c5_before_x7(q):
    c = extra(q, {"x7_q2_squared": 1, "c5b_analyse": 1, "replay_Q4": 1, "c5_s28154_squared": 1,
                  "c5b_s28157_squared": 1, "q4_analyse": 1, "a2_check": 1})
    r = run(q, "--review-order", "--config", c)
    assert r.returncode == 0, r.stderr
    assert calls(q) == ["replay_Q1", "replay_Q2", "c5_s28154_squared", "replay_Q4", "q4_analyse",
                        "c5b_s28157_squared", "c5b_analyse", "x7_q2_squared", "replay_Q2c", "replay_Q1c",
                        "gif_record", "gif_frames", "a2_check"]


def test_default_order_puts_q4_c5b_after_builtins_in_file_order(q):
    c = extra(q, {"c5b_s28157_squared": 1, "replay_Q4": 1})
    r = run(q, "--config", c)
    assert r.returncode == 0 and calls(q) == JOBS + ["c5b_s28157_squared", "replay_Q4"]


def test_q4_wrong_checkout_commit_refused(q):
    (q["code"] / ".git" / "HEAD").write_text("0" * 40 + "\n")
    assert_refused(run(q, "--config", extra(q, {"replay_Q4": 1}), "--only-config"), "expected detached", q)


def test_refused_when_magnet_table_missing_in_replay_checkout(q):
    """(c), found 2026-12-20: the D8 magnet table is a PR2 manifest artifact and git-ignored; a fresh checkout lacks it,
    so every replay (built-in or a checkout config entry) is refused until it is copied in (runbook step 5)."""
    (q["code"] / TABLE).unlink()
    assert_refused(run(q), "magnet table not reachable", q)
    for name in ("replay_Q4", "x4_t18_squared", "c5b_s28157_squared"):
        assert_refused(run(q, "--config", extra(q, {name: 1}), "--only-config"), "magnet table not reachable", q)
    r = run(q, "--dry-run")
    assert "INPUTS NOT READY" in r.stdout and "D8_alignment/results/tables" in r.stdout and calls(q) == []


def test_gif_refused_when_magnet_table_missing_at_its_turn(q):
    (q["gif"] / TABLE).unlink()
    r = run(q)
    assert r.returncode == 2 and "magnet table not reachable" in r.stderr and calls(q) == JOBS[:4]


def test_help_prints_the_whole_header():
    r = subprocess.run(["bash", str(QUEUE), "--help"], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0
    assert r.stdout.rstrip().endswith("# /mnt/c/dev is accepted.") and "set -e" not in r.stdout
