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


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="the launcher needs bash and /proc (WSL)")
def test_launcher_fake_mode_end_to_end(tmp_path):
    fake = tmp_path / "fake_tour.py"
    fake.write_text(FAKE_TOUR, encoding="utf-8")
    env = {"PROBE_TOUR_CMD": f"{sys.executable} {fake}", "PROBE_IGNORE_JOBS": "1", "PROBE_SAMPLE_S": "0.25",
           "PROBE_LEVELS": "1 2 8", "PROBE_C8_MIN_MB": str(10 ** 9), "PROBE_PEAK_MB": "1", "PROBE_FLOOR_MB": "1"}
    out = tmp_path / "probe"
    r = _launch(["--confirm-probe", str(out)], env, tmp_path)
    assert r.returncode == 0, r.stderr
    log = (out / "probe.log").read_text()
    assert "fake=1" in log and "LEVEL_SKIP" in log and log.rstrip().splitlines()[-1].startswith("DONE")
    assert (out / "c2" / "w2" / "tour.log").read_text().strip() == "fake tour c2w2"   # through run_logged
    res = A.analyse(A.parse_log(log))
    assert res["levels"][1]["tours_ok"] == 1 and res["levels"][2]["tours_ok"] == 2
    assert "skipped" in res["levels"][8]
    assert sum(t["n_samples"] for t in res["levels"][2]["tours"].values()) >= 2      # the sampler found the tours
    assert all(t["peak_hwm_mib"] for t in res["levels"][2]["tours"].values())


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
