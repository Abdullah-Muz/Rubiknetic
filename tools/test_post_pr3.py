"""Tests of tools/post_pr3.sh and tools/post_pr3_lib.py (after-pilot walk for round 3; PROPOSAL, never run for real).

POST_PR3_TEST=1 with PP_REPO = a synthetic git repository under tmp_path holding stand-ins for the tools the walk calls
(report.py writes a given fake report; post_pilot_check.py, g4_criteria_dump.py, verify_g4.py print the real tools'
line formats; fill_rev3_pilot.py, freeze_groups.py), the real tools/post_pr3_lib.py, a PR3 trial list, logs and a
ledger; PP_P = this Python, PP_PS = a ps stand-in. No MuJoCo, no simulation, nothing outside tmp_path is written.

  cd /mnt/c/dev/<worktree> && OMP_NUM_THREADS=1 ~/.venvs/rubiknetic/bin/python -B -m pytest -q -p no:cacheprovider \
      tools/test_post_pr3.py
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "post_pr3.sh"
_spec = importlib.util.spec_from_file_location("post_pr3_lib", HERE / "post_pr3_lib.py")
LIB = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(LIB)
PILOT = "experiments/E9_scored_g4/pilot_r3"
D36 = "experiments/D36_pilot_report"
SEEDS = list(range(28163, 28173))
GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@example.invalid", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}
linux = pytest.mark.skipif(sys.platform != "linux", reason="bash script; WSL/Linux")

LOGGER = """import json, os, sys
with open(os.environ["PP_CALLS"], "a") as fh:
    fh.write(json.dumps([os.path.relpath(__file__), sys.argv[1:]]) + "\\n")
def arg(name):
    a = sys.argv[1:]
    return a[a.index(name) + 1] if name in a else None
"""
STANDINS = {
    f"{D36}/report.py": LOGGER + """name = arg("--name")
open(f"experiments/D36_pilot_report/results/{name}.json", "x").write(open(os.environ["PP_FAKE_REPORT"]).read())
open(f"experiments/D36_pilot_report/results/{name}.md", "x").write("# fake report\\n")
""",
    "tools/post_pilot_check.py": LOGGER + """CONTROLLER_PATHS = ["experiments/D28_g4_planner/seq_tour.py"]
""",
    "tools/freeze_groups.py": LOGGER + 'print(json.dumps({"groups": {}, "unknown_env": {}, "partition_problems": []}))\n',
    "experiments/E9_scored_g4/fill_rev3_pilot.py": LOGGER + """open(arg("--out"), "x").write("filled\\n")
open(arg("--list-json"), "x").write("{}")
""",
    "tools/g4_criteria_dump.py": LOGGER + """rows = json.load(open(os.environ["PP_FAKE_REPORT"]))["a_verdict_criteria"]["per_trial"]
json.dump({r["id"].split("/")[-1]: {"pass": r["pass_"]} for r in rows}, sys.stdout)
""",
    "tools/verify_g4.py": LOGGER + """theirs = json.load(open(arg("--compare")))
mine = {t: v["pass"] for t, v in theirs.items()}
for t, p in json.loads(os.environ.get("PP_FAKE_INDEP", "{}")).items():
    mine[t] = p
print("G4 re-judge: records only, independent code; no simulation")
print(f"mode: smoke; {len(mine)} registered trials")
print("per tour (independent re-judge):")
for t in sorted(mine):
    print(f"  {t} {'c1':8s} clean {'PASS' if mine[t] else 'FAIL'}; handoff pose max 0.1 mm")
dis = [t for t in sorted(mine) if mine[t] != theirs[t]["pass"]]
print(f"comparison with {arg('--compare')} (criteria.py, separate process): {len(mine) - len(dis)} of {len(mine)} tours agree")
for t in dis:
    print(f"  DISAGREE {t}: pass")
print("G4 re-judge: " + ("FAIL (disagreement)" if dis else "OK"))
sys.exit(1 if dis else 0)
""",
    "tools/verify_g1.py": "",
    "tools/run_logged.sh": "",
    f"{D36}/round2.py": "",
    "experiments/E9_scored_g4/verdict.py": "# --run-stopped\n",
    "experiments/E9_scored_g4/scored_list.py": 'SCORED_HOLDS = ("c1",)\n',
    "experiments/D28_g4_planner/seq_tour.py": "# controller stand-in\n",
}


def report(state="COMPLETE", fail=(), verdict=None, kr="PASS", d8="PASS", errors=(), ids=None, peak=800.0):
    ids = ids or [f"PR3/s{s}" for s in SEEDS]
    per = [{"id": i, "pass_": i.split("/s")[-1] not in {str(f) for f in fail}} for i in ids]
    n_pass = sum(x["pass_"] for x in per)
    r = {"status": {"run_state": {"state": state}},
         "a_verdict_criteria": {"per_trial": per, "verdict": {"status": verdict or ("PASS" if not fail else "NOT PASSED")},
                                "d8_judged_summary": {"gate": d8}},
         "h_round2": {"counting": {"all": {"n_tours": len(per), "n_pass": n_pass, "n_fail": len(per) - n_pass,
                                           "n_not_evaluated": 0}},
                      "kill_resume_check": {"overall": kr}},
         "e_carry_slip": {"summary": {"n_rca_required": 0}},
         "c_resources": {"peak_rss_mb_max": peak}}
    for e in errors:
        r[e] = {"error": "boom"}
    return r


def trials(hold="c1", exp="PR3"):
    return {"mode": "smoke", "trials": [{"exp": exp, "tid": f"s{s}", "seed": s, "hold": hold} for s in SEEDS]}


def _git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, text=True,
                          env={**os.environ, **GIT_ENV}).stdout.strip()


@pytest.fixture
def env(tmp_path):
    repo = tmp_path / "repo"
    for rel, text in STANDINS.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text)
    shutil.copy(HERE / "post_pr3_lib.py", repo / "tools" / "post_pr3_lib.py")
    (repo / PILOT).mkdir(parents=True)
    (repo / PILOT / "trials.json").write_text(json.dumps(trials()))
    (repo / D36 / "results").mkdir(parents=True)
    (repo / D36 / "results" / "pr2_pilot_final.json").write_text(json.dumps({"c_resources": {"peak_rss_mb_max": 727.0}}))
    _git(tmp_path, "init", "-q", str(repo))
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base")
    head = _git(repo, "rev-parse", "HEAD")
    logs, res = repo / PILOT / "logs", repo / PILOT / "run" / "results"
    logs.mkdir(parents=True)
    res.mkdir(parents=True)
    (logs / "PILOT_DONE").write_text("DONE\n")
    (logs / "HEAD_at_launch.txt").write_text(f"launch_utc x\nhead {head}\nkill_resume 1\nlabel PR3\n")
    (logs / "start1.log").write_text("start1 exit 3\n")
    (logs / "start2.log").write_text("start2 exit 0\n")
    (res / "LEDGER.txt").write_text("".join(json.dumps({"exp": "PR3", "tid": f"s{s}"}) + "\n" for s in reversed(SEEDS)))
    ps = tmp_path / "ps.sh"
    ps.write_text("#!/bin/bash\necho '  PID  PPID COMMAND'\ncat \"$PP_PS_EXTRA\" 2> /dev/null\n")
    ps.chmod(0o755)
    fake = tmp_path / "report.json"
    fake.write_text(json.dumps(report()))
    e = {k: v for k, v in os.environ.items() if not k.startswith("PP_")}
    e.update(GIT_ENV, POST_PR3_TEST="1", PP_REPO=str(repo), PP_P=sys.executable, PP_PS=str(ps),
             PP_CALLS=str(tmp_path / "calls.jsonl"), PP_FAKE_REPORT=str(fake), PP_PS_EXTRA=str(tmp_path / "ps_extra.txt"))
    return {"repo": repo, "env": e, "tmp": tmp_path, "fake": fake, "head": head}


def run(k, *args, **extra):
    return subprocess.run(["bash", str(SCRIPT), *args], env={**k["env"], **extra}, capture_output=True, text=True,
                          timeout=120, stdin=subprocess.DEVNULL)


def check(k, name="pr3_pilot_final"):
    return json.loads((k["repo"] / D36 / "results" / f"{name}_pr3_check.json").read_text())


# ---- the PASS path --------------------------------------------------------------------------------------------------
@linux
def test_pass_walk_to_the_freeze_stop(env):
    r = run(env)
    assert r.returncode == 10, r.stdout + r.stderr
    assert "independent re-judge: AGREE" in r.stdout and "mechanical PR3 reading: PASS" in r.stdout
    assert "STOP [reading]" in r.stdout and "--from derive --name pr3_pilot_final --outcome PASS" in r.stdout
    c = check(env)
    assert c["mechanical_outcome"] == "PASS" and c["independent_rejudge"] == "AGREE" and c["failing_trials"] == []
    r = run(env, "--from", "derive", "--outcome", "PASS")
    assert r.returncode == 10 and "selfcheck key: PR3/s28163" in r.stdout and "STOP [commit]" in r.stdout, r.stdout
    assert "-> min_free_mem_gb 2.0" in r.stdout
    assert "--from merge2" in r.stdout                                    # PASS skips the scope step
    m = json.loads((env["repo"] / D36 / "results" / "pr3_pilot_final_mem_threshold.json").read_text())
    assert m["peak_rss_mb"] == {"PR3": 800.0, "PR2": 727.0, "used": 800.0} and m["min_free_mem_gb"] == 2.0
    r = run(env, "--from", "merge2", "--outcome", "PASS")
    assert r.returncode == 10 and "g4-postpilot-prep" in r.stdout and "R3_apply_freeze_patches.patch" in r.stdout
    # gap G-2: merge 2 includes g4-freeze-r3 and T1-T3 then E4A/E7A, in APPLY_ORDER_VARIANT_B.md's order
    order = ["merge --no-ff g4-freeze-prep", "merge --no-ff g4-postpilot-prep", "merge --no-ff g4-freeze-r3",
             "R3_apply_freeze_patches.patch", "R3B_apply_freeze_patches_01R.patch",
             "P206_release_09_from_awaiting_review.patch", "E4A_allowed_tag_sg10_runbook_launcherfix.patch",
             "E7A_runbook_step14_launcher_launcherfix.patch"]
    pos = [r.stdout.find(x) for x in order]
    assert all(p >= 0 for p in pos) and pos == sorted(pos), list(zip(order, pos))
    assert "APPLY_ORDER_VARIANT_B.md" in r.stdout
    r = run(env, "--from", "postmerge", "--outcome", "PASS")
    assert r.returncode == 10, r.stdout + r.stderr
    assert f"zero-diff against the PR3 launch commit {env['head']}: empty" in r.stdout and "STOP [d3]" in r.stdout
    assert "B01) in force" in r.stdout
    assert "run_smoke.sh --pilot-of-record PR3" in r.stdout and "item T3" not in r.stdout      # G-1 / G-2
    r = run(env, "--from", "freeze", "--outcome", "PASS")
    assert r.returncode == 10 and "--selfcheck-key PR3/s28163" in r.stdout and "patch 01 regenerated" in r.stdout
    assert "B1-B8" in r.stdout and "P1-P4" not in r.stdout and "01R" in r.stdout                # G-2 citations
    assert "G4_SELFCHECK_RESULTS=experiments/E9_scored_g4/pilot_r3/run/results" in r.stdout
    # P-217: SC1_01 then SC1_02, both after the series S commands, and the memory-config item (3)
    sc = ["apply_freeze_patches.sh --selfcheck-key PR3/s28163",
          "--check experiments/E9_scored_g4/patches/scored_c1/SC1_01_fill_scored_trials_c1.patch",
          "--index experiments/E9_scored_g4/patches/scored_c1/SC1_01_fill_scored_trials_c1.patch",
          "--check experiments/E9_scored_g4/patches/scored_c1/SC1_02_verify_g4_hold_scope.patch",
          "--index experiments/E9_scored_g4/patches/scored_c1/SC1_02_verify_g4_hold_scope.patch",
          "G4_SELFCHECK_RESULTS="]
    pos = [r.stdout.find(x) for x in sc]
    assert all(p >= 0 for p in pos) and pos == sorted(pos), list(zip(sc, pos))
    assert "P-217 (1), (2)" in r.stdout and "P-217 (3)" in r.stdout and "change_from_2_0" in r.stdout
    assert "(end of the walk" in r.stdout


@linux
def test_outputs_are_never_overwritten_and_reruns_reuse_them(env):
    assert run(env).returncode == 10
    before = (env["repo"] / D36 / "results" / "pr3_pilot_final_pr3_check.json").read_bytes()
    env["fake"].write_text(json.dumps(report(fail=[28165])))             # a changed report is not re-read
    r = run(env)
    assert r.returncode == 10 and "reused, not regenerated" in r.stdout and "kept (never overwritten)" in r.stdout
    assert (env["repo"] / D36 / "results" / "pr3_pilot_final_pr3_check.json").read_bytes() == before


# ---- the FAIL path --------------------------------------------------------------------------------------------------
@linux
def test_fail_walk_ends_at_the_scope_stop_and_refuses_the_pass_steps(env):
    env["fake"].write_text(json.dumps(report(fail=[28167, 28170])))
    r = run(env)
    assert r.returncode == 10 and "mechanical PR3 reading: FAIL" in r.stdout, r.stdout + r.stderr
    assert "PR3/s28167" in r.stdout and "PR3/s28170" in r.stdout
    assert check(env)["failing_trials"] == ["PR3/s28167", "PR3/s28170"]
    for step in ("merge2", "postmerge", "d3", "d45", "gif", "freeze"):
        r = run(env, "--from", step, "--outcome", "FAIL")
        assert r.returncode == 2 and "follows a PR3 PASS only" in r.stderr, step
    r = run(env, "--from", "derive", "--outcome", "FAIL")
    assert r.returncode == 10 and "STOP [commit]" in r.stdout and "--from scope" in r.stdout
    r = run(env, "--from", "scope", "--outcome", "FAIL")
    assert r.returncode == 10 and "no fourth round" in r.stdout and "The walk ends here" in r.stdout
    assert run(env, "--from", "derive", "--outcome", "PASS").returncode == 2     # disagrees with the reading


@linux
def test_scope_is_refused_after_a_pass(env):
    assert run(env).returncode == 10
    r = run(env, "--from", "scope", "--outcome", "PASS")
    assert r.returncode == 2 and "follows a PR3 FAIL only" in r.stderr


# ---- INCOMPLETE and UNDECIDABLE -------------------------------------------------------------------------------------
@linux
def test_incomplete_ends_at_derive(env):
    env["fake"].write_text(json.dumps(report(state="INCOMPLETE", ids=[f"PR3/s{s}" for s in SEEDS[:6]])))
    r = run(env)
    assert r.returncode == 10 and "mechanical PR3 reading: INCOMPLETE" in r.stdout, r.stdout + r.stderr
    r = run(env, "--from", "derive", "--outcome", "INCOMPLETE")
    assert r.returncode == 10 and "resume or abandonment" in r.stdout and "The walk ends here" in r.stdout
    assert run(env, "--from", "commit", "--outcome", "INCOMPLETE").returncode == 2


@linux
@pytest.mark.parametrize("fake,tr,why", [
    (report(errors=("h_round2",)), None, "section error"),
    (report(verdict="INVALID"), None, "INVALID"),
    (report(d8="NO_HANDOFF"), None, "NO_HANDOFF"),
    (report(), trials(hold="straddle"), "not the PR3 list"),
    (report(ids=[f"PR2/s{s}" for s in SEEDS]), None, "not a subset"),
])
def test_undecidable_readings_stop_every_later_step(env, fake, tr, why):
    env["fake"].write_text(json.dumps(fake))
    if tr:
        (env["repo"] / PILOT / "trials.json").write_text(json.dumps(tr))
    r = run(env, "--from", "report")
    assert r.returncode == 10, r.stdout + r.stderr
    c = check(env)
    assert c["mechanical_outcome"] == "UNDECIDABLE" and any(why in w for w in c["undecidable_why"]), c
    r = run(env, "--from", "derive", "--outcome", "PASS")
    assert r.returncode == 2 and "UNDECIDABLE" in r.stderr


# ---- rejudge disagreement, postmerge controller change, refusals ----------------------------------------------------
@linux
def test_rejudge_disagreement_stops_before_the_reading(env):
    r = run(env, PP_FAKE_INDEP=json.dumps({"s28165": False}))
    assert r.returncode == 10 and "STOP [rejudge]" in r.stdout and "s28165" in r.stdout
    assert not (env["repo"] / D36 / "results" / "pr3_pilot_final_pr3_check.json").exists()


@linux
def test_postmerge_finds_a_controller_change_since_launch(env):
    assert run(env).returncode == 10
    (env["repo"] / "experiments/D28_g4_planner/seq_tour.py").write_text("# changed after launch\n")
    _git(env["repo"], "commit", "-q", "-am", "controller change")
    r = run(env, "--from", "postmerge", "--outcome", "PASS")
    assert r.returncode == 1 and "voids PR3" in r.stdout and "seq_tour.py" in r.stdout


@linux
def test_postmerge_refuses_without_b01(env):
    assert run(env).returncode == 10
    (env["repo"] / "experiments/E9_scored_g4/scored_list.py").write_text('SCORED_HOLDS = ("c1", "straddle")\n')
    _git(env["repo"], "commit", "-q", "-am", "B01 reverted")
    r = run(env, "--from", "postmerge", "--outcome", "PASS")
    assert r.returncode == 1 and "variant-B scoring change is missing" in r.stdout


@linux
def test_refusals_at_every_invocation(env):
    (env["tmp"] / "ps_extra.txt").write_text("99 1 /usr/bin/python3 experiments/E9_scored_g4/run.py smoke\n")
    r = run(env)
    assert r.returncode == 2 and "is running" in r.stderr
    (env["tmp"] / "ps_extra.txt").unlink()
    assert "unknown step" in run(env, "--from", "nope").stderr
    assert "give --outcome" in run(env, "--from", "derive").stderr
    assert run(env, "--outcome", "MAYBE").returncode == 2
    r = run(env, PP_REPO="/mnt/c/dev/Rubiknetic")
    assert r.returncode == 2 and "real repository" in r.stderr
    (env["repo"] / PILOT / "logs" / "HEAD_at_launch.txt").write_text("head aaaaaaa\nhead bbbbbbb\n")
    r = run(env)
    assert r.returncode == 2 and "launch commit" in r.stderr
    (env["repo"] / PILOT / "logs" / "PILOT_DONE").unlink()
    r = run(env)
    assert r.returncode == 2 and "PR3 has not ended" in r.stderr
    assert not (env["tmp"] / "calls.jsonl").exists()


@linux
def test_list_and_help():
    r = subprocess.run(["bash", str(SCRIPT), "--list"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert r.returncode == 0 and r.stdout.split() == ("verify report rejudge reading derive commit scope merge2 "
                                                      "postmerge d3 d45 gif freeze").split()
    r = subprocess.run(["bash", str(SCRIPT), "--help"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert r.returncode == 0 and "never assumes a pass" in r.stdout


# ---- post_pr3_lib units ---------------------------------------------------------------------------------------------
def test_memory_rule_p186_2():
    assert LIB.mem_rule_gb(727) == 2.0 and LIB.mem_rule_gb(1365.3) == 2.0 and LIB.mem_rule_gb(1366) == 2.5
    assert LIB.mem_rule_gb(1138) == 2.0 and LIB.mem_rule_gb(3000) == 4.5
    m = LIB.mem_threshold(report(peak=1400.0), {"c_resources": {"peak_rss_mb_max": 727.0}})
    assert m["min_free_mem_gb"] == 2.5 and m["change_from_2_0"] is True
    with pytest.raises(LIB.Refused):
        LIB.mem_threshold(report(peak=None), {"c_resources": {"peak_rss_mb_max": 727.0}})


def test_selfcheck_key_is_the_lowest_seed_with_a_ledger_line(tmp_path):
    p = tmp_path / "LEDGER.txt"
    p.write_text("".join(json.dumps({"exp": "PR3", "tid": f"s{s}"}) + "\n" for s in (28170, 28164, 28164, 28166)))
    assert LIB.selfcheck_key(str(p)) == "PR3/s28164"
    p.write_text("")
    assert LIB.selfcheck_key(str(p)) is None


def test_launch_commit(tmp_path):
    (tmp_path / "HEAD_at_launch.txt").write_text("launch_utc x\nhead abc1234\nkill_resume 1\nhead abc1234\n")
    assert LIB.launch_commit(str(tmp_path)) == "abc1234"
    (tmp_path / "HEAD_at_launch.txt").write_text("head abc1234\nhead def5678\n")
    with pytest.raises(LIB.Refused, match="different launch commits"):
        LIB.launch_commit(str(tmp_path))


def test_reading_rules():
    assert LIB.reading(report(), trials())["mechanical_outcome"] == "PASS"
    assert LIB.reading(report(kr="FAIL"), trials())["mechanical_outcome"] == "FAIL"
    assert LIB.reading(report(d8="FAIL"), trials())["mechanical_outcome"] == "FAIL"
    assert LIB.reading(report(ids=[f"PR3/s{s}" for s in SEEDS[:9]]), trials())["mechanical_outcome"] == "FAIL"
    assert LIB.reading(report(kr="n/a"), trials())["mechanical_outcome"] == "FAIL"
    assert LIB.reading(report(kr="n/a"), trials(), kill_resume=False)["mechanical_outcome"] == "PASS"
    r = report()
    r["e_carry_slip"] = {"error": "robot MJCF absent"}
    x = LIB.reading(r, trials())
    assert x["mechanical_outcome"] == "PASS" and x["findings_unknown"] == ["7_n_rca_required"]
