"""D49 C13: throughput-probe analysis on synthetic logs, and the launcher in its fake-tour mode (a sleeping Python
stub instead of seq_tour.py: no simulation, no MuJoCo). The real probe has never run."""
from __future__ import annotations

import json
import os
import subprocess
import sys

import pytest

import c13_analyze as A
import d49_readonly as RO

HERE = RO.REPO / "experiments" / "D49_g6_offline"
SIM = 500.0
CLK = 100


def _write_probe(d, rtfs: dict, skip=(), bad=None, t_start=1_000_000.0, sample_s=60.0, rss0=520.0, slope=0.03):
    """Synthetic probe folder: each level c runs c identical tours of SIM simulated s at RTF rtfs[c], started
    together; samples every sample_s with VmRSS = rss0 + slope * elapsed (MiB) and CPU share 1 / (1 + 0.1 (c - 1))."""
    bad = bad or {}
    lines = [f"HOST t=x ts={t_start} run=r clk_tck={CLK} nproc=16 memtotal_mb=15155 commit=abc seed=28145 hold=c1"]
    t = t_start
    for c in sorted(set(rtfs) | set(skip)):
        if c in skip:
            lines.append(f"LEVEL_SKIP t=x c={c} reason=memavail_mb_9000_below_11264")
            continue
        lines.append(f"LEVEL_START t=x ts={t} c={c} memavail_mb=9000 load1=2.0")
        wall = SIM / rtfs[c]
        share = 1 / (1 + 0.1 * (c - 1))
        for i in range(1, c + 1):
            lines.append(f"TOUR_START t=x ts={t} c={c} worker={i} tag=c{c}w{i}")
        k = 0
        while k * sample_s < wall:
            el = k * sample_s
            for i in range(1, c + 1):
                rss = (rss0 + slope * el) * 1024
                lines.append(f"SAMPLE t=x ts={t + el} c={c} elapsed_s={el} pid={100 + i} worker=c{c}w{i} "
                             f"rss_kb={rss:.0f} hwm_kb={rss:.0f} cpu_ticks={share * el * CLK:.0f} load1={c + 1.0} "
                             f"memavail_mb={9000 - 800 * c}")
            k += 1
        for i in range(1, c + 1):
            tag = f"c{c}w{i}"
            p = d / f"c{c}" / f"w{i}"
            p.mkdir(parents=True, exist_ok=True)
            jp = p / f"tour_28145_{tag}.json"
            rec = {"sim_time_s": SIM, "wall_s": wall, "seed": 28145}
            rc = 0
            if bad.get(tag) == "rc":
                rc = 1
            elif bad.get(tag) == "harness":
                rec["harness_error"] = "boom"
            if bad.get(tag) != "missing":
                jp.write_text(json.dumps(rec), encoding="utf-8")
            lines.append(f"TOUR_END t=x ts={t + wall} c={c} worker={i} tag={tag} rc={rc} json={jp}")
        lines.append(f"LEVEL_END t=x ts={t + wall} c={c} memavail_mb=9000")
        t += wall + 30
    lines.append(f"DONE t=x ts={t}")
    (d / "probe.log").write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_analysis_reproduces_synthetic_curve(tmp_path):
    _write_probe(tmp_path, {1: 0.08, 2: 0.065, 4: 0.05}, skip=(8,))
    res = A.analyse(A.parse_log((tmp_path / "probe.log").read_text()))
    L = res["levels"]
    assert L[8] == {"skipped": "memavail_mb_9000_below_11264"}
    assert L[1]["rtf"]["mean"] == pytest.approx(0.08) and L[1]["speedup_vs_c1"] == pytest.approx(1.0)
    assert L[2]["aggregate_rtf"] == pytest.approx(0.13) and L[2]["speedup_vs_c1"] == pytest.approx(1.625)
    assert L[4]["speedup_vs_c1"] == pytest.approx(2.5) and L[4]["per_tour_slowdown"] == pytest.approx(1.6)
    assert L[4]["d48"] == {"pessimistic": 1.4, "middle": 2.4, "optimistic": 3.5}
    assert res["nearest_d48_scenario"]["scenario"] == "middle"
    assert res["d1_rule"].startswith("parallel runs worthwhile")
    t = L[2]["tours"]["c2w1"]
    assert t["rss_slope_mib_per_wall_s"] == pytest.approx(0.03, rel=1e-3)
    assert t["rss_slope_mib_per_sim_s"] == pytest.approx(0.03 / 0.065, rel=1e-3)
    assert t["peak_hwm_mib"] == pytest.approx(520 + 0.03 * 60 * (SIM / 0.065 // 60), abs=0.5)
    pm = t["per_minute_rtf_inferred"]
    assert pm["n"] > 100 and pm["median"] == pytest.approx(0.065, rel=0.02)   # constant share -> the tour's RTF
    assert L[4]["min_memavail_gb"] == pytest.approx((9000 - 3200) / 1024)
    # machine-days for full solves: 30 x 1930 s at RTF 0.08 = 8.38 d at c = 1; / 1.625 at c = 2
    md = res["machine_days_full_solves_inferred"]
    assert md[1][30] == pytest.approx(30 * 1930 / 0.08 / 86400, abs=0.01)
    assert md[2][100] == pytest.approx(100 * 1930 / 0.08 / 1.625 / 86400, abs=0.01)
    text = A.markdown(res)
    assert "| 4 | 4 / 4 |" in text and "skipped" in text and "middle" in text


def test_pessimistic_curve_triggers_d1_rule(tmp_path):
    _write_probe(tmp_path, {1: 0.084, 2: 0.051})                 # the D28 3c pair: 2 x 0.051 / 0.084 = 1.21
    res = A.analyse(A.parse_log((tmp_path / "probe.log").read_text()))
    assert res["levels"][2]["speedup_vs_c1"] == pytest.approx(1.214, abs=0.01)
    assert res["d1_rule"].startswith("stay at c = 1")
    assert res["nearest_d48_scenario"]["scenario"] == "pessimistic"


def test_failed_and_missing_tours_are_excluded(tmp_path):
    _write_probe(tmp_path, {1: 0.08, 4: 0.05}, bad={"c4w2": "rc", "c4w3": "harness", "c4w4": "missing"})
    res = A.analyse(A.parse_log((tmp_path / "probe.log").read_text()))
    L4 = res["levels"][4]
    assert (L4["tours_ok"], L4["tours_started"], L4["complete"]) == (1, 4, False)
    why = {e["tag"]: e["why"] for e in res["excluded"]}
    assert why["c4w2"].startswith("exit status 1") and "harness_error" in why["c4w3"]
    assert "unreadable" in why["c4w4"]
    assert res["d1_rule"] == "c = 2 not measured: D-1 rule not applicable"


def test_parser_notes_bad_lines():
    p = A.parse_log("HOST clk_tck=100\nFOO x=1\nSAMPLE c=1 worker=w\n\n")
    assert any("unknown kind FOO" in n for n in p["notes"]) and any("unparsable" in n for n in p["notes"])


def test_cli(tmp_path, capsys):
    _write_probe(tmp_path, {1: 0.08, 2: 0.07})
    assert A.main([str(tmp_path), "--json", str(tmp_path / "a.json"), "--md", str(tmp_path / "a.md")]) == 0
    assert json.loads((tmp_path / "a.json").read_text())["levels"]["2"]["tours_ok"] == 2
    assert "| 2 | 2 / 2 |" in capsys.readouterr().out


# ------------------------------------------------------------------------------------- launcher, fake tours only
FAKE_TOUR = r'''
import json, sys, time
out, tag, seed = sys.argv[1], sys.argv[2], sys.argv[3]
t = time.perf_counter()
x = 0
while time.perf_counter() - t < 1.0:        # about 1 s of CPU so the sampler sees ticks
    x += 1
print("fake tour", tag, flush=True)
json.dump({"sim_time_s": 0.08, "wall_s": time.perf_counter() - t, "seed": int(seed)},
          open(f"{out}/tour_{seed}_{tag}.json", "w"))
'''


def _launch(args, env_extra, cwd):
    env = {**os.environ, **env_extra}
    return subprocess.run(["bash", str(HERE / "c13_probe.sh"), *args], capture_output=True, text=True, env=env,
                          cwd=cwd, timeout=120)


def _git(root, *args):
    return subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True,
                          capture_output=True, text=True).stdout


def _fake_repo(tmp_path):
    """A clean temporary checkout with a file under each executor path the probe checks (src, D28, D26)."""
    root = tmp_path / "repo"
    for rel in ("src/rubiknetic/x.py", "experiments/D28_g4_planner/seq_tour.py", "experiments/D26_handoff_pilot/a.py",
                "README.md"):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text("x = 1\n")
    _git(root, "init", "-q", "-b", "work")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "fake checkout")
    return root


def _stub_bin(tmp_path, git_exe_body=None, wslpath_body='echo "$2"'):
    """A folder of stub `git.exe` / `wslpath` scripts to put first on PATH (no real WSL interop in these tests)."""
    b = tmp_path / "stubbin"
    b.mkdir(exist_ok=True)
    for name, body in (("git.exe", git_exe_body), ("wslpath", wslpath_body)):
        if body is not None:
            (b / name).write_text("#!/bin/bash\n" + body + "\n")
            (b / name).chmod(0o755)
    return b


def _no_interop_path(extra=None):
    """PATH without the Windows folders (/mnt/...), so the real git.exe of WSL interop cannot be found."""
    keep = [x for x in os.get_exec_path() if x and not x.startswith("/mnt/")]   # PATH, without a named env read
    return ":".join(([str(extra)] if extra else []) + keep)


def _fake_env(tmp_path, **kw):
    fake = tmp_path / "fake_tour.py"
    fake.write_text(FAKE_TOUR, encoding="utf-8")
    env = {"PROBE_TOUR_CMD": f"{sys.executable} {fake}", "PROBE_IGNORE_JOBS": "1", "PROBE_SAMPLE_S": "0.25",
           "PROBE_LEVELS": "1", "PROBE_PEAK_MB": "1", "PROBE_FLOOR_MB": "1"}
    env.update(kw)
    return env


def _assert_git_refused(r, out, needle):
    assert r.returncode == 2, (r.returncode, r.stdout, r.stderr)
    assert "c13_probe REFUSED" in r.stderr and needle in r.stderr, r.stderr
    assert not out.exists()                                       # nothing written, no tour started


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="the launcher needs bash and /proc (WSL)")
def test_launcher_fake_mode_end_to_end(tmp_path):
    root = _fake_repo(tmp_path)
    env = _fake_env(tmp_path, PROBE_LEVELS="1 2 8", PROBE_C8_MIN_MB=str(10 ** 9))
    out = tmp_path / "probe"
    r = _launch(["--confirm-probe", str(out)], env, root)
    assert r.returncode == 0, r.stderr
    log = (out / "probe.log").read_text()
    assert "fake=1" in log and "LEVEL_SKIP" in log and log.rstrip().splitlines()[-1].startswith("DONE")
    head = _git(root, "rev-parse", "HEAD").strip()
    assert f"commit={head} git=git " in log.splitlines()[0]
    assert (out / "c2" / "w2" / "tour.log").read_text().strip() == "fake tour c2w2"   # through run_logged
    res = A.analyse(A.parse_log(log))
    assert res["levels"][1]["tours_ok"] == 1 and res["levels"][2]["tours_ok"] == 2
    assert "skipped" in res["levels"][8]
    assert sum(t["n_samples"] for t in res["levels"][2]["tours"].values()) >= 2      # the sampler found the tours
    assert all(t["peak_hwm_mib"] for t in res["levels"][2]["tours"].values())


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="the launcher needs bash and /proc (WSL)")
def test_launcher_refuses_dirty_executor_paths(tmp_path):
    root = _fake_repo(tmp_path)
    env = _fake_env(tmp_path)
    out = tmp_path / "probe"
    (root / "src" / "rubiknetic" / "x.py").write_text("x = 2\n")                       # tracked change
    _assert_git_refused(_launch(["--confirm-probe", str(out)], env, root), out, "uncommitted changes")
    _git(root, "checkout", "--", "src")
    (root / "experiments" / "D26_handoff_pilot" / "new.py").write_text("y = 1\n")    # untracked counts
    _assert_git_refused(_launch(["--confirm-probe", str(out)], env, root), out, "new.py")
    (root / "experiments" / "D26_handoff_pilot" / "new.py").unlink()
    (root / "README.md").write_text("changed outside the executor's paths\n")         # not checked (by design)
    assert _launch(["--confirm-probe", str(out)], env, root).returncode == 0


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="the launcher needs bash and /proc (WSL)")
def test_launcher_refuses_when_git_cannot_read_the_tree(tmp_path):
    """The bug this guards against: `git status ... 2> /dev/null` in a tree WSL git cannot read printed nothing, so the
    dirty-tree check passed silently. Now: WSL git fails, git.exe fails or is absent -> refusal with git's error."""
    root = _fake_repo(tmp_path)
    (root / ".git").rename(tmp_path / "moved.git")
    (root / ".git").write_text("gitdir: C:/Dev/Nowhere/.git/worktrees/repo\n")   # what a Windows worktree link holds
    (root / "src" / "rubiknetic" / "x.py").write_text("x = 2\n")                   # dirty, but git cannot see it
    out = tmp_path / "probe"
    env = _fake_env(tmp_path)
    stub = _stub_bin(tmp_path, git_exe_body='echo "fatal: stub git.exe cannot read $3" >&2; exit 128')
    r = _launch(["--confirm-probe", str(out)], {**env, "PATH": _no_interop_path(stub)}, root)
    _assert_git_refused(r, out, "cannot read the git state")
    assert "not a git repository" in r.stderr and "stub git.exe cannot read" in r.stderr   # errors shown, not hidden
    r = _launch(["--confirm-probe", str(out)], {**env, "PATH": _no_interop_path()}, root)  # no git.exe at all
    _assert_git_refused(r, out, "git.exe or wslpath not available")
    stub2 = tmp_path / "stub2"
    stub2.mkdir()
    (stub2 / "git.exe").write_text("#!/bin/bash\nexit 0\n")
    (stub2 / "git.exe").chmod(0o755)
    (stub2 / "wslpath").write_text("#!/bin/bash\nexit 1\n")                     # wslpath fails
    (stub2 / "wslpath").chmod(0o755)
    r = _launch(["--confirm-probe", str(out)], {**env, "PATH": _no_interop_path(stub2)}, root)
    _assert_git_refused(r, out, "wslpath gave no Windows path")


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="the launcher needs bash and /proc (WSL)")
def test_launcher_falls_back_to_git_exe(tmp_path):
    """WSL git cannot follow the .git link; a git.exe stand-in that can read the repository is used instead, and its
    status is still checked (a dirty executor path refuses through git.exe too)."""
    root = _fake_repo(tmp_path)
    real = tmp_path / "moved.git"
    (root / ".git").rename(real)
    (root / ".git").write_text("gitdir: C:/Dev/Nowhere/.git/worktrees/repo\n")
    body = (f'[ "$1" = --no-optional-locks ] && shift; [ "$1" = -C ] && shift 2\n'
            f'exec git --git-dir="{real}" --work-tree="{root}" -C "{root}" "$@"')
    stub = _stub_bin(tmp_path, git_exe_body=body)
    out = tmp_path / "probe"
    env = _fake_env(tmp_path)
    env["PATH"] = _no_interop_path(stub)
    r = _launch(["--confirm-probe", str(out)], env, root)
    assert r.returncode == 0, r.stderr
    head = subprocess.run(["git", "--git-dir", str(real), "rev-parse", "HEAD"], capture_output=True, text=True,
                          check=True).stdout.strip()
    assert f"commit={head} git=git.exe " in (out / "probe.log").read_text().splitlines()[0]
    out2 = tmp_path / "probe2"
    (root / "experiments" / "D28_g4_planner" / "seq_tour.py").write_text("x = 3\n")
    _assert_git_refused(_launch(["--confirm-probe", str(out2)], env, root), out2, "uncommitted changes")


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="the launcher needs bash and /proc (WSL)")
def test_launcher_refusals(tmp_path):
    env = {"PROBE_TOUR_CMD": "true", "PROBE_IGNORE_JOBS": "1"}
    r = _launch([str(tmp_path / "o")], env, tmp_path)
    assert r.returncode == 2 and "--confirm-probe" in r.stderr and not (tmp_path / "o").exists()
    (tmp_path / "full").mkdir()
    (tmp_path / "full" / "x").write_text("x")
    r = _launch(["--confirm-probe", str(tmp_path / "full")], env, tmp_path)
    assert r.returncode == 2 and "not empty" in r.stderr
    r = _launch(["--confirm-probe"], env, tmp_path)
    assert r.returncode == 2 and "usage" in r.stderr


def test_run_logged_copy_matches_branch():
    """Read-only `git show` of the original: through this worktree, else through the shared object store of the main
    clone (a worktree's .git file holds a Windows path that WSL git cannot follow)."""
    body = (HERE / "run_logged.sh").read_text(encoding="utf-8").split("\n", 4)[4]
    orig = None
    for loc in (["-C", str(RO.REPO)], ["--git-dir", str(RO.REPO.parent / "Rubiknetic" / ".git")]):
        try:
            orig = subprocess.run(["git", "--no-optional-locks", "-c", "safe.directory=*", *loc, "show",
                                   "a9b09ef:tools/run_logged.sh"], capture_output=True, text=True, check=True).stdout
            break
        except (OSError, subprocess.CalledProcessError):
            continue
    if orig is None:
        pytest.skip("branch g4-launcher-fix commit a9b09ef not reachable from here")
    assert body == orig
