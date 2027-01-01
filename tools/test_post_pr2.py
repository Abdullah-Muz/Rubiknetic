"""Tests of tools/post_pr2.sh (post-PR2 orchestrator; PROPOSAL, never run for real) in a fake environment.

POST_PR2_TEST=1 with PP_REPO = a synthetic git repository under tmp_path holding stand-ins for the tools the walk calls
(report.py, post_pilot_check.py, freeze_groups.py, pr2_mem_threshold.py, fill_rev3_pilot.py; each logs its call and
writes only its own report file), PP_P = this Python, PP_PS = a ps stand-in reading a file, PP_LAUNCH_COMMIT = the
synthetic repository's first commit. No MuJoCo, no simulation, nothing outside tmp_path is read or written (one test
passes the real repository path and checks the refusal happens before anything else).

  cd /mnt/c/dev/<worktree> && OMP_NUM_THREADS=1 ~/.venvs/rubiknetic/bin/python -B -m pytest -q -rA -p no:cacheprovider \
      tools/test_post_pr2.py
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "post_pr2.sh"
PR2 = "experiments/E9_scored_g4/pilot_r2"
D36 = "experiments/D36_pilot_report"
STEPS = "verify merge1 report rejudge p200 derive commit d3 merge2 postmerge d45 gif freeze".split()
GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@example.invalid", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="bash script; WSL/Linux")

LOGGER = """import json, os, sys
with open(os.environ["PP_CALLS"], "a") as fh:
    fh.write(json.dumps([os.path.relpath(__file__), sys.argv[1:]]) + "\\n")
def arg(name):
    a = sys.argv[1:]
    return a[a.index(name) + 1] if name in a else None
"""
STANDINS = {
    f"{D36}/report.py": LOGGER + """name = arg("--name")
src = os.environ["PP_FAKE_REPORT"]
os.makedirs("experiments/D36_pilot_report/results", exist_ok=True)
open(f"experiments/D36_pilot_report/results/{name}.json", "x").write(open(src).read())
open(f"experiments/D36_pilot_report/results/{name}.md", "x").write("# fake report\\n")
""",
    "tools/post_pilot_check.py": LOGGER + """CONTROLLER_PATHS = ["experiments/D28_g4_planner/seq_tour.py", "src/rubiknetic/cube_physics"]
""",
    "tools/freeze_groups.py": LOGGER + """EXTRA_REST = ("experiments/D36_pilot_report/test_report.py", "experiments/D36_pilot_report/test_pr2_report.py")
print(json.dumps({"groups": {"G1": [1], "G2": [1], "G3": [1] * 6, "REST": [1] * 40}, "unknown_env": {},
                  "partition_problems": []}))
""",
    "experiments/E9_scored_g4/pr2_mem_threshold.py": LOGGER + """open(arg("--out"), "x").write(json.dumps({"min_free_mem_gb": 2.0}))
""",
    "experiments/E9_scored_g4/fill_rev3_pilot.py": LOGGER + """open(arg("--out"), "x").write("filled\\n")
open(arg("--list-json"), "x").write("{}")
""",
    "experiments/E9_scored_g4/verdict.py": "# stand-in\n",
    f"{D36}/round2.py": "# stand-in\n",
    f"{D36}/test_pr2_report.py": "# stand-in\n",
    "tools/run_logged.sh": "# stand-in\n",
    "experiments/D28_g4_planner/seq_tour.py": "# controller stand-in\n",
    "src/rubiknetic/cube_physics/__init__.py": "# controller stand-in\n",
    # g7-repro-guide (merge 1 for the rejudge step): criteria.py's per-tour output from the fake report's per_trial
    # (PP_FAKE_CRIT overrides; PP_FAKE_DUMP_RC fails it), and verify_g4.py printing the real tool's line formats
    "tools/g4_criteria_dump.py": LOGGER + """rc = int(os.environ.get("PP_FAKE_DUMP_RC", "0"))
if rc:
    print("Traceback: boom", file=sys.stderr); sys.exit(rc)
if os.environ.get("PP_FAKE_CRIT"):
    res = json.load(open(os.environ["PP_FAKE_CRIT"]))
else:
    rows = json.load(open(os.environ["PP_FAKE_REPORT"]))["a_verdict_criteria"]["per_trial"]
    res = {r["id"].split("/")[-1]: {"pass": r["pass_"], "failures": [] if r["pass_"] else ["[5.1 ops-recorded] SAFE_STOP"],
                                    "first_failing": None if r["pass_"] else "5.1 ops-recorded",
                                    "reason": None if r["pass_"] else "OTHER"} for r in rows}
json.dump(res, sys.stdout, indent=1)
""",
    "tools/verify_g4.py": LOGGER + """mode = os.environ.get("PP_FAKE_VERIFY", "")
cmp_path = arg("--compare")
if mode == "missing":
    print(f"G4 re-judge: INPUTS MISSING (exit 2): {arg('--results')}/MANIFEST.json"); sys.exit(2)
theirs = json.load(open(cmp_path))
mine = {t: {"pass": v["pass"], "reason": v["reason"]} for t, v in theirs.items()}
for t, p in json.loads(os.environ.get("PP_FAKE_INDEP", "{}")).items():   # independent judgement overrides
    mine[t] = {"pass": p, "reason": None if p else "OTHER"}
print("G4 re-judge: records only, independent code (no import from experiments/E9_scored_g4 or the executor); no simulation")
print(f"mode: smoke (manifest commit 2276c24+smoke); {len(mine)} registered trials, {len(mine)} records, 2 start(s)")
print("artifacts: 12 of 47 hashed and compared; 35 absent here (not hashed)")
inv = ["record s28151 without a ledger line"] if mode == "invalid" else []
print("run-level checks (§5.6, §7.1, §7.3): " + ("OK" if not inv else f"{len(inv)} INVALID cause(s)"))
for x in inv:
    print(f"  INVALID: {x}")
print("per tour (independent re-judge; first failing criterion -> Appendix A reason):")
for t in sorted(mine):
    j = mine[t]
    print(f"  {t} {'c1':8s} clean {'PASS' if j['pass'] else 'FAIL'}"
          + ("" if j["pass"] else f"; first 5.1 ops-recorded -> {j['reason']}; ids 5.1 ops-recorded")
          + "; handoff pose max 0.100 mm / 0.200 deg over 14")
    if not j["pass"]:
        print("      [5.1 ops-recorded] SAFE_STOP {'op': 7, 'reason': 'A7d: drop suspected'}")
n = sum(j["pass"] for j in mine.values())
print(f"re-judged status: {'PASS' if n == len(mine) else 'NOT PASSED'} (smoke run: never a G4 verdict, rev3 §5.6); passes {n}/{len(mine)}")
dis = [t for t in sorted(set(mine) | set(theirs)) if mine.get(t, {}).get("pass") != (theirs.get(t) or {}).get("pass")]
print(f"comparison with {cmp_path} (criteria.py, separate process): {len(mine) - len(dis)} of {len(mine)} tours agree "
      "(pass, reason, first failing criterion, criterion-id set)")
for t in dis:
    print(f"  DISAGREE {t}: pass: mine {mine[t]['pass']}, criteria.py {theirs[t]['pass']}")
print("not re-implemented: P4 carry-loss per-sample decisions, I1 witness decision, ...")
print("frozen-path list: manifest frozen_paths (82) differ from experiments/E9_scored_g4/run.py FROZEN_PATHS (82) read as text (smoke run: reported only)")
print("git checks (inputs committed; frozen paths since the manifest commit): SKIPPED (--skip-git-check)")
print("no-write check of x: OK, nothing changed")
fails = ([f"{len(inv)} INVALID cause(s)"] if inv else []) + ([f"{len(dis)} disagreement(s) with criteria.py's output"] if dis else [])
print("G4 re-judge: " + (f"FAIL ({'; '.join(fails)})" if fails else "OK (status x)"))
sys.exit(1 if fails else 0)
""",
    "tools/verify_g1.py": "# stand-in (verify_g4.py imports its read-only helpers)\n",
}
MERGED = {f"{D36}/round2.py", f"{D36}/test_pr2_report.py", "tools/run_logged.sh"}
G7_TOOLS = ("tools/verify_g4.py", "tools/g4_criteria_dump.py", "tools/verify_g1.py")   # g7-repro-guide, merge 1
MERGED |= set(G7_TOOLS)


def report(state="COMPLETE", n_pass=10, verdict="PASS", kr="PASS", d8="PASS", errors=(), n_rca=0):
    per = [{"id": f"PR2/s{28151 + i}", "pass_": i < n_pass} for i in range(10)]
    r = {"status": {"run_state": {"state": state}},
         "a_verdict_criteria": {"per_trial": per, "verdict": {"status": verdict}, "d8_judged_summary": {"gate": d8}},
         "h_round2": {"counting": {"all": {"n_tours": 10, "n_pass": n_pass, "n_fail": 10 - n_pass,
                                           "n_not_evaluated": 0}, "core": {"n_tours": 10}},
                      "kill_resume_check": {"overall": kr, "checks": []}},
         "e_carry_slip": {"summary": {"n_rca_required": n_rca}},
         "c_resources": {"peak_rss_mb_max": 1100.0, "memory_rule_candidates_gb": {"a": 2.0}}}
    for e in errors:
        r[e] = {"error": "boom"}
    return r


def _git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, text=True,
                          env={**os.environ, **GIT_ENV}).stdout.strip()


@pytest.fixture
def env(tmp_path):
    repo = tmp_path / "repo"
    for rel, text in STANDINS.items():
        if rel in MERGED or rel == "experiments/E9_scored_g4/verdict.py":
            continue
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text)
    (repo / "experiments/E9_scored_g4/verdict.py").write_text("# stand-in, before g4-freeze-prep\n")
    (repo / ".gitignore").write_text(f"{PR2}/run/\n{PR2}/logs/\n")
    _git(repo.parent, "init", "-q", str(repo))
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "launch")
    launch = _git(repo, "rev-parse", "HEAD")
    logs, res = repo / PR2 / "logs", repo / PR2 / "run/results"
    logs.mkdir(parents=True)
    res.mkdir(parents=True)
    (logs / "start1.log").write_text("x\nstart1 exit 3\n")
    (logs / "start2.log").write_text("y\nstart2 exit 0\n")
    (logs / "PILOT_DONE").write_text("done\n")
    (res / "STARTS.txt").write_text("a\nb\n")
    (res / "LEDGER.txt").write_text("".join(json.dumps({"exp": "PR2", "tid": f"s{s}", "sha256": "0"}) + "\n"
                                            for s in (28160, 28153, 28151, 28152)))
    ps = tmp_path / "ps.txt"
    ps.write_text("PID PPID COMMAND\n1 0 /sbin/init\n")
    (tmp_path / "ps.sh").write_text(f"#!/bin/bash\ncat {ps}\n")
    rep = tmp_path / "report.json"
    rep.write_text(json.dumps(report()))
    e = {k: v for k, v in os.environ.items() if not k.startswith(("PP_", "POST_PR2"))}
    e.update(POST_PR2_TEST="1", PP_REPO=str(repo), PP_P=sys.executable, PP_PS=f"bash {tmp_path / 'ps.sh'}",
             PP_LAUNCH_COMMIT=launch, PP_CALLS=str(tmp_path / "calls.txt"), PP_FAKE_REPORT=str(rep), **GIT_ENV)
    return {"repo": repo, "env": e, "ps": ps, "rep": rep, "tmp": tmp_path}


def run(env, *args):
    return subprocess.run(["bash", str(SCRIPT), *args], env=env["env"], capture_output=True, text=True, timeout=60,
                          stdin=subprocess.DEVNULL)


def calls(env):
    f = env["tmp"] / "calls.txt"
    return [json.loads(x)[0] for x in f.read_text().splitlines()] if f.exists() else []


def merge1(env):
    for rel in MERGED:
        (env["repo"] / rel).parent.mkdir(parents=True, exist_ok=True)
        (env["repo"] / rel).write_text(STANDINS[rel])


def snapshot(root: Path):
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


# ---- refusals ------------------------------------------------------------------------------------------------------
def test_refuses_without_pilot_done_and_runs_nothing(env):
    (env["repo"] / PR2 / "logs/PILOT_DONE").unlink()
    for args in ((), ("--from", "report"), ("--from", "freeze", "--outcome", "PASS")):
        r = run(env, *args)
        assert r.returncode == 2 and "PILOT_DONE does not exist" in r.stderr, (args, r.stderr)
    assert calls(env) == [] and "post_pr2: repo" not in r.stdout


def test_pilot_done_is_checked_for_existence_only(env):
    f = env["repo"] / PR2 / "logs/PILOT_DONE"
    f.chmod(0)                                                    # unreadable: an existence check still passes
    try:
        r = run(env)
        assert r.returncode == 10 and "STOP [merge1]" in r.stdout, r.stderr
    finally:
        f.chmod(0o644)
    text = SCRIPT.read_text(encoding="utf-8")
    assert [x for x in text.splitlines() if "PILOT_DONE" in x and not x.lstrip().startswith("#")] == [
        '[ -e "$LOGS/PILOT_DONE" ] || die "$LOGS/PILOT_DONE does not exist: PR2 has not ended (run_pilot.sh writes it last)"']


@pytest.mark.parametrize("line", [
    "4242 1 /home/u/.venvs/rubiknetic/bin/python -u experiments/E9_scored_g4/run.py smoke --trials t.json",
    "4243 1 python -B run.py smoke",
    "4244 1 python -c import seq_tour; seq_tour.main()",
    "4245 1 bash experiments/E9_scored_g4/pilot_r2/run_pilot.sh",
    "4246 1 python experiments/D28_g4_planner/seq_tour.py --plan x",
])
def test_refuses_while_runner_or_seq_tour_runs(env, line):
    env["ps"].write_text(env["ps"].read_text() + line + "\n")
    for args in ((), ("--from", "postmerge", "--outcome", "PASS")):
        r = run(env, *args)
        assert r.returncode == 2 and "process is running" in r.stderr and line.split()[0] in r.stderr, r.stderr
    assert calls(env) == []


@pytest.mark.parametrize("line", [
    "5001 1 python experiments/D49_g6_offline/s0_dryrun.py",
    "5002 1 python -m pytest experiments/E9_scored_g4/test_run_scored.py",
    "5003 1 bash tools/run_logged.sh",
    "5004 1 vim notes_about_run.pyx",
])
def test_unrelated_processes_do_not_refuse(env, line):
    env["ps"].write_text(env["ps"].read_text() + line + "\n")
    r = run(env)
    assert r.returncode == 10 and "STOP [merge1]" in r.stdout, r.stderr


@pytest.mark.parametrize("line", [
    "6001 1 /home/u/.venvs/rubiknetic/bin/python -c from multiprocessing.spawn import spawn_main; "
    "spawn_main(tracker_fd=8, pipe_handle=13) --multiprocessing-fork",
    "6002 1 /home/u/.venvs/rubiknetic/bin/python -c from multiprocessing.resource_tracker import main;main(7)",
])
def test_verify_lists_leftover_spawn_workers_without_refusing(env, line):
    """Template A1 checks spawn workers and the resource_tracker (the 2026-12-19 launcher hang); verify lists them as a
    warning (they may belong to another job, so no refusal); freeze rehearsal 2026-12-19 finding."""
    r = run(env)
    assert r.returncode == 10 and "spawn worker / resource_tracker processes: none" in r.stdout, r.stderr
    env["ps"].write_text(env["ps"].read_text() + line + "\n")
    r = run(env)
    assert r.returncode == 10 and "STOP [merge1]" in r.stdout, r.stderr
    assert "WARNING (template A1): spawn worker / resource_tracker" in r.stdout and line.split()[0] in r.stdout
    r = run(env, "--from", "report")                              # verify only: later steps do not list them
    assert "spawn worker" not in r.stdout


def test_own_process_lines_are_ignored(env):
    # the ps stand-in cannot know the script's PID, so check the awk filter on $1/$2 == me by reading the source
    text = SCRIPT.read_text(encoding="utf-8")
    assert "awk -v me=$$ 'NR > 1 && $1 != me && $2 != me && $0 ~ ENVIRON[\"PP_RE\"]'" in text
    assert "PP_RE='(^|[ /])run\\.py( |$)|seq_tour|run_pilot\\.sh'" in text


def test_test_mode_refuses_the_real_repository(env):
    e = dict(env["env"], PP_REPO="/mnt/c/dev/Rubiknetic")
    r = subprocess.run(["bash", str(SCRIPT)], env=e, capture_output=True, text=True, timeout=30,
                       stdin=subprocess.DEVNULL)
    assert r.returncode == 2 and "test mode on the real repository" in r.stderr and r.stdout == ""


def test_usage_errors(env):
    assert run(env, "--from", "nonsense").returncode == 2
    assert run(env, "--outcome", "MAYBE").returncode == 2
    assert run(env, "--name", "../x").returncode == 2
    assert run(env, "--bogus").returncode == 2
    r = run(env, "--list")
    assert r.returncode == 0 and r.stdout.split() == STEPS


def test_production_values_are_fixed():
    text = SCRIPT.read_text(encoding="utf-8")
    assert "REAL_REPO=/mnt/c/dev/Rubiknetic" in text and "P=/home/fwdev/.venvs/rubiknetic/bin/python" in text
    assert "LAUNCH_COMMIT=2276c24" in text and "NAME=pr2_pilot_final" in text
    assert subprocess.run(["bash", "-n", str(SCRIPT)]).returncode == 0


def test_never_merges_commits_or_starts_a_job():
    """Outside heredoc text and comments, no git write, no launcher, no DECISION_LOG write."""
    code, term = [], None
    for x in SCRIPT.read_text(encoding="utf-8").splitlines():
        if term is not None:
            if x.strip() == term:
                term = None
            continue
        m = re.search(r"<<'?(\w+)'?\s*(\|\||$)", x)
        if m:
            term = m.group(1)
        if not x.lstrip().startswith("#"):
            code.append(x)
    bad = re.compile(r"\b(git|\$G)\s+(merge|commit|add|push|checkout|reset|revert|stash|rm)\b|run_smoke\.sh|"
                     r"run_stage0\.sh|make_tour_gif|freeze_tests\.sh|compile_plans\.sh|run_scored\.sh|"
                     r"import mujoco|>\s*\S*DECISION_LOG")
    assert [x for x in code if bad.search(x)] == []


# ---- the walk ------------------------------------------------------------------------------------------------------
def test_default_walk_stops_at_merge1_before_any_tool(env):
    r = run(env)
    assert r.returncode == 10, r.stderr
    assert "start2 exit 0" in r.stdout and "LEDGER.txt lines: 4" in r.stdout and "STARTS.txt lines: 2" in r.stdout
    assert "STOP [merge1]" in r.stdout and f"bash {SCRIPT} --from report --name pr2_pilot_final" in r.stdout
    assert "Do NOT merge g4-freeze-prep now" in r.stdout and calls(env) == []


def test_report_refuses_until_merge1_is_done(env):
    r = run(env, "--from", "report")
    assert r.returncode == 2 and "g4-launcher-fix is not merged" in r.stderr and calls(env) == []
    merge1(env)
    (env["repo"] / "tools/freeze_groups.py").write_text("# old EXTRA_REST\n")
    r = run(env, "--from", "report")
    assert r.returncode == 2 and "EXTRA_REST commit is missing" in r.stderr and calls(env) == []


def test_report_then_p200_pass_stop(env):
    merge1(env)
    pilot = snapshot(env["repo"] / PR2)
    r = run(env, "--from", "report")
    assert r.returncode == 10, r.stderr
    assert calls(env) == [f"{D36}/report.py", "tools/post_pilot_check.py", "tools/g4_criteria_dump.py",
                          "tools/verify_g4.py"]
    chk = json.loads((env["repo"] / D36 / "results/pr2_pilot_final_p200_check.json").read_text())
    assert chk["mechanical_outcome"] == "PASS" and chk["undecidable_why"] == []
    assert chk["independent_rejudge"] == "AGREE"
    assert "STOP [p200]: PR2 verdict per P-200 (1)" in r.stdout
    assert "--from derive --name pr2_pilot_final --outcome PASS" in r.stdout
    assert snapshot(env["repo"] / PR2) == pilot                    # nothing written in the pilot folder


def test_existing_report_and_check_are_reused_not_overwritten(env):
    merge1(env)
    assert run(env, "--from", "report").returncode == 10
    res = env["repo"] / D36 / "results"
    before = snapshot(res)
    env["rep"].write_text(json.dumps(report(n_pass=9)))             # a different report would now be produced
    r = run(env, "--from", "report")
    assert r.returncode == 10 and "exists: reused" in r.stdout and "exists: kept" in r.stdout
    assert snapshot(res) == before and calls(env).count(f"{D36}/report.py") == 1


@pytest.mark.parametrize("kw,want", [
    ({"n_pass": 9}, "FAIL"),
    ({"kr": "FAIL"}, "FAIL"),
    ({"d8": "NOT_CHECKABLE"}, "FAIL"),
    ({"d8": "FAIL"}, "FAIL"),
    ({"verdict": "NOT_PASSED", "n_pass": 9}, "FAIL"),
    ({"state": "INCOMPLETE"}, "INCOMPLETE"),
    ({"n_rca": 3}, "PASS"),                                         # a finding, not a failure (P-187 N-R3-2 A)
    ({"errors": ("h_round2",)}, "UNDECIDABLE"),
    ({"errors": ("e_carry_slip",)}, "PASS"),                        # an error outside a, b, h is shown, not decisive
    ({"d8": "NO_RECORDS"}, "UNDECIDABLE"),
    ({"verdict": "RERUN_REQUIRED"}, "UNDECIDABLE"),
])
def test_p200_mechanical_reading(env, kw, want):
    merge1(env)
    env["rep"].write_text(json.dumps(report(**kw)))
    r = run(env, "--from", "report")
    assert r.returncode == 10, r.stderr
    chk = json.loads((env["repo"] / D36 / "results/pr2_pilot_final_p200_check.json").read_text())
    assert chk["mechanical_outcome"] == want, (kw, chk)
    if want == "UNDECIDABLE":
        assert "--outcome" not in r.stdout.split("continue:")[-1]
        r2 = run(env, "--from", "derive", "--outcome", "FAIL")
        assert r2.returncode == 2 and "UNDECIDABLE" in r2.stderr


def test_after_verdict_needs_a_matching_outcome(env):
    merge1(env)
    assert run(env, "--from", "report").returncode == 10
    r = run(env, "--from", "derive")
    assert r.returncode == 2 and "give --outcome" in r.stderr
    r = run(env, "--from", "derive", "--outcome", "FAIL")
    assert r.returncode == 2 and "disagrees with the mechanical P-200 (1) reading PASS" in r.stderr
    n = len(calls(env))
    r = run(env, "--from", "commit", "--outcome", "PASS")           # skipping derive is allowed, it only reads
    assert r.returncode == 10 and "STOP [commit]" in r.stdout and len(calls(env)) == n


def test_derive_without_check_file_refuses(env):
    r = run(env, "--from", "derive", "--outcome", "PASS")
    assert r.returncode == 2 and "run the p200 step first" in r.stderr


def test_derive_pass_writes_only_new_report_files_then_commit_stop(env):
    merge1(env)
    assert run(env, "--from", "report").returncode == 10
    before = snapshot(env["repo"])
    r = run(env, "--from", "derive", "--outcome", "PASS")
    assert r.returncode == 10, r.stderr
    assert calls(env)[-2:] == ["experiments/E9_scored_g4/pr2_mem_threshold.py", "experiments/E9_scored_g4/fill_rev3_pilot.py"]
    assert "selfcheck key: PR2/s28151" in r.stdout and "| agree" in r.stdout and "change needed: no" in r.stdout
    after = snapshot(env["repo"])
    new = sorted(set(after) - set(before))
    assert new == [f"{D36}/results/pr2_pilot_final_mem_threshold.json",
                   "experiments/E9_scored_g4/PREREG_REV3_CANDIDATE_pr2_pilot_final_filled.json",
                   "experiments/E9_scored_g4/PREREG_REV3_CANDIDATE_pr2_pilot_final_filled.md"]
    assert all(after[k] == v for k, v in before.items())            # nothing existing changed
    assert "STOP [commit]" in r.stdout and "--from d3 --name pr2_pilot_final --outcome PASS" in r.stdout
    r = run(env, "--from", "derive", "--outcome", "PASS")           # a second pass keeps the files
    assert r.returncode == 10 and r.stdout.count("exists: kept") == 2


def test_incomplete_ends_the_walk(env):
    merge1(env)
    env["rep"].write_text(json.dumps(report(state="INCOMPLETE")))
    assert run(env, "--from", "report").returncode == 10
    n = len(calls(env))
    r = run(env, "--from", "derive", "--outcome", "INCOMPLETE")
    assert r.returncode == 10 and "resume or abandonment" in r.stdout and "The walk ends here" in r.stdout
    assert "continue:" not in r.stdout and len(calls(env)) == n     # no threshold, no fill
    r = run(env, "--from", "commit", "--outcome", "INCOMPLETE")
    assert r.returncode == 2 and "the walk ends at derive" in r.stderr


def test_fail_branch_d3_asks_for_the_scope_decision(env):
    merge1(env)
    env["rep"].write_text(json.dumps(report(n_pass=8)))
    assert run(env, "--from", "report").returncode == 10
    r = run(env, "--from", "d3", "--outcome", "FAIL")
    assert r.returncode == 10 and "scope decision after the RCA" in r.stdout and "no third pilot round" in r.stdout
    assert "--from merge2 --name pr2_pilot_final --outcome FAIL" in r.stdout


def test_pass_branch_d3_then_merge2(env):
    merge1(env)
    assert run(env, "--from", "report").returncode == 10
    r = run(env, "--from", "d3", "--outcome", "PASS")
    assert r.returncode == 10 and "Option A" in r.stdout and "Option B" in r.stdout and "BEFORE merge2" in r.stdout
    r = run(env, "--from", "merge2", "--outcome", "PASS")
    assert r.returncode == 10 and "STOP [merge2]" in r.stdout and "g4-freeze-prep" in r.stdout
    assert "--from postmerge" in r.stdout


def test_postmerge_checks_then_d45_gif_freeze_stops(env):
    merge1(env)
    assert run(env, "--from", "report").returncode == 10
    r = run(env, "--from", "postmerge", "--outcome", "PASS")
    assert r.returncode == 2 and "g4-freeze-prep is not merged" in r.stderr
    (env["repo"] / "experiments/E9_scored_g4/verdict.py").write_text("# p.add_argument('--run-stopped')\n")
    r = run(env, "--from", "postmerge", "--outcome", "PASS")
    assert r.returncode == 10, r.stderr
    assert "freeze_groups.py list exit 0" in r.stdout and "'REST': 40" in r.stdout
    assert "controller-path zero-diff against" in r.stdout and ": empty" in r.stdout
    assert "STOP [d45]" in r.stdout and "--from gif" in r.stdout
    r = run(env, "--from", "gif", "--outcome", "PASS")
    assert r.returncode == 10 and "STOP [gif]" in r.stdout and "--from freeze" in r.stdout
    r = run(env, "--from", "freeze", "--outcome", "PASS")
    assert r.returncode == 10 and "STOP [freeze]" in r.stdout and "end of the walk" in r.stdout


def test_postmerge_reports_a_controller_change(env):
    merge1(env)
    assert run(env, "--from", "report").returncode == 10
    (env["repo"] / "experiments/E9_scored_g4/verdict.py").write_text("# --run-stopped\n")
    (env["repo"] / "experiments/D28_g4_planner/seq_tour.py").write_text("# changed controller\n")
    _git(env["repo"], "commit", "-qam", "controller change")
    r = run(env, "--from", "postmerge", "--outcome", "PASS")
    assert r.returncode == 1 and "voids PR2" in r.stdout and "experiments/D28_g4_planner/seq_tour.py" in r.stdout
    assert "STOP [d45]" not in r.stdout


def test_whole_walk_never_writes_in_the_pilot_folder_or_git(env):
    merge1(env)
    pilot = snapshot(env["repo"] / PR2)
    head = _git(env["repo"], "rev-parse", "HEAD")
    (env["repo"] / "experiments/E9_scored_g4/verdict.py").write_text("# --run-stopped\n")
    codes = [run(env).returncode, run(env, "--from", "report").returncode]
    for s in STEPS[STEPS.index("derive"):]:
        codes.append(run(env, "--from", s, "--outcome", "PASS").returncode)
    assert codes == [10] * len(codes)
    assert snapshot(env["repo"] / PR2) == pilot and _git(env["repo"], "rev-parse", "HEAD") == head
    assert "mujoco" not in sys.modules


# ---- rehearsal 3 (docs/G4_FREEZE_REHEARSAL_3_2026-12-19.md) ----------------------------------------------------------
def test_continue_command_names_the_script_that_runs_when_it_is_not_the_repositorys_own(env, tmp_path):
    """Rehearsal 3 R3-1: until merge 2, tools/post_pr2.sh is not in the main tree (it comes with g4-postpilot-prep), so
    the walk runs from the worktree or a copy; the printed continue command must name that script, not a relative
    tools/post_pr2.sh that does not exist there. Run as the repository's own tools/post_pr2.sh it stays relative."""
    copy = tmp_path / "elsewhere" / "post_pr2.sh"
    copy.parent.mkdir()
    copy.write_text(SCRIPT.read_text(encoding="utf-8"), encoding="utf-8")
    r = subprocess.run(["bash", str(copy)], env=env["env"], capture_output=True, text=True, timeout=60,
                       stdin=subprocess.DEVNULL)
    assert r.returncode == 10 and f"bash {copy} --from report --name pr2_pilot_final" in r.stdout, r.stdout
    assert "bash tools/post_pr2.sh --from" not in r.stdout
    own = env["repo"] / "tools" / "post_pr2.sh"
    own.write_text(SCRIPT.read_text(encoding="utf-8"), encoding="utf-8")
    r = subprocess.run(["bash", "tools/post_pr2.sh"], cwd=env["repo"], env=env["env"], capture_output=True, text=True,
                       timeout=60, stdin=subprocess.DEVNULL)
    assert r.returncode == 10 and "  bash tools/post_pr2.sh --from report --name pr2_pilot_final" in r.stdout, r.stdout
    own.unlink()


# ---- freeze rehearsal 2026-12-19 findings (F2, W1-W9; docs/G4_FREEZE_REHEARSAL_2026-12-19.md) -----------------------
PATCH = "experiments/E9_scored_g4/patches/p200_4_extra_rest.patch"


def _at_freeze_ready(env):
    merge1(env)
    assert run(env, "--from", "report").returncode == 10


def test_freeze_refuses_when_verdict_runs_exists(env):
    """F2: the freeze REST test test_live_pr2_partial_read_only asserts that pilot_r2/run/verdict_runs/ does not exist;
    the kept re-judge writes it. The freeze step refuses if it already exists (a re-judge ran before the freeze tests)."""
    _at_freeze_ready(env)
    vr = env["repo"] / PR2 / "run/verdict_runs"
    vr.mkdir()
    r = run(env, "--from", "freeze", "--outcome", "PASS")
    assert r.returncode == 2 and "verdict_runs" in r.stderr and "freeze tests" in r.stderr, r.stderr
    assert "STOP [freeze]" not in r.stdout
    vr.rmdir()
    r = run(env, "--from", "freeze", "--outcome", "PASS")
    assert r.returncode == 10 and "STOP [freeze]" in r.stdout, r.stderr


def test_freeze_stop_orders_freeze_tests_before_the_kept_rejudge(env):
    """F2 (a): freeze_tests.sh first, the kept verdict.py --mode smoke re-judge after it, both at the freeze commit."""
    _at_freeze_ready(env)
    out = run(env, "--from", "freeze", "--outcome", "PASS").stdout
    i_tests, i_rejudge = out.index("bash tools/freeze_tests.sh"), out.index("verdict.py")
    assert i_tests < i_rejudge and "--mode smoke" in out[i_rejudge:]
    assert "AFTER the freeze tests" in out
    (env["repo"] / "experiments/E9_scored_g4/verdict.py").write_text("# --run-stopped\n")
    r = run(env, "--from", "postmerge", "--outcome", "PASS")
    assert "not here: after the freeze tests" in r.stdout, r.stdout


def test_freeze_stop_names_the_patch_series_command_before_the_freeze_tests(env):
    """P-202 (2): the freeze STOP prints the exact apply_freeze_patches.sh commands (check, then apply) with the derived
    key, before the freeze tests, and says the script never commits."""
    _at_freeze_ready(env)
    out = run(env, "--from", "freeze", "--outcome", "PASS").stdout
    chk = "bash tools/apply_freeze_patches.sh --check --selfcheck-key PR2/s28151"
    app = "bash tools/apply_freeze_patches.sh --selfcheck-key PR2/s28151"
    assert chk in out and app in out, out
    assert out.index(chk) < out.index(app) < out.index("bash tools/freeze_tests.sh")
    assert "experiments/E9_scored_g4/patches/APPLY_ORDER.md" in out and "never commits" in out


def test_freeze_stop_prints_the_derived_selfcheck_key(env):
    """W7: the freeze STOP prints the key derived from LEDGER.txt (lowest seed with a ledger line), not <key>."""
    _at_freeze_ready(env)
    out = run(env, "--from", "freeze", "--outcome", "PASS").stdout
    assert "G4_SELFCHECK_KEY=PR2/s28151" in out and "<key>" not in out


def test_verify_reports_tracked_changes_and_the_git_time(env):
    """W1: the read-only status is limited to tracked files, timed, and its result is stated."""
    r = run(env)
    assert r.returncode == 10 and "tracked changes: none" in r.stdout and "git status exit 0" in r.stdout, r.stdout
    assert "git update-index -q --refresh" in r.stdout                 # the hint for the slow /mnt/c case
    (env["repo"] / "experiments/D28_g4_planner/seq_tour.py").write_text("# edited\n")
    r = run(env)
    assert r.returncode == 10 and "WARNING (template A1): tracked changes" in r.stdout
    assert "experiments/D28_g4_planner/seq_tour.py" in r.stdout
    code = [x for x in SCRIPT.read_text(encoding="utf-8").splitlines() if not x.lstrip().startswith("#")]
    sts = [x for x in code if re.search(r"(\$G|\bgit)\s+status\b", x) and not x.lstrip().startswith("echo")]
    assert sts and all("--untracked-files=no" in x for x in sts), sts


def test_p200_unreadable_row7_is_named_in_the_stop(env):
    """W3: with section e in error, row 7 is UNREADABLE; the P-200 (1) reading stays PASS (row 7 is a finding, not a
    rule row) but the check file and the STOP name the unknown finding."""
    merge1(env)
    env["rep"].write_text(json.dumps(report(errors=("e_carry_slip",))))
    r = run(env, "--from", "report")
    assert r.returncode == 10, r.stderr
    chk = json.loads((env["repo"] / D36 / "results/pr2_pilot_final_p200_check.json").read_text())
    assert chk["mechanical_outcome"] == "PASS" and chk["findings_unknown"] == ["7_n_rca_required"]
    assert "FINDING UNKNOWN: row 7" in r.stdout and "re-report under a new --name" in r.stdout
    for f in (env["repo"] / D36 / "results").glob("pr2_pilot_final*"):   # a readable row 7: nothing named
        f.unlink()
    env["rep"].write_text(json.dumps(report(n_rca=2)))
    r = run(env, "--from", "report")
    chk = json.loads((env["repo"] / D36 / "results/pr2_pilot_final_p200_check.json").read_text())
    assert chk["mechanical_outcome"] == "PASS" and chk["findings_unknown"] == [] and "FINDING UNKNOWN" not in r.stdout


def test_merge_stops_follow_merge_plan_9_6(env):
    """W5, W6: merge plan section 9.6 supersedes section 7; g6/g5 are merged only after the G4 freeze (P-201 (3))."""
    r = run(env)
    assert "section 9.6" in r.stdout and "section 7 steps" not in r.stdout
    _at_freeze_ready(env)
    out = run(env, "--from", "merge2", "--outcome", "PASS").stdout
    assert "section 9.6" in out and "section 7 steps" not in out
    assert not re.search(r"merge --no-ff (g6-offline-tools|g5-perception-kickoff)", out)
    assert "after the G4 freeze (P-201 (3))" in out
    assert "section 7 steps" not in SCRIPT.read_text(encoding="utf-8")


def test_merge1_prints_the_extra_rest_patch_command(env):
    """M1: the P-200 (4) EXTRA_REST edit is a committed patch; merge1 prints the exact check/apply/commit commands."""
    assert (HERE.parent / PATCH).is_file()
    out = run(env).stdout
    show = f"git -C /c/dev/Rubiknetic show g4-postpilot-prep:{PATCH}"
    assert f"{show} | git -C /c/dev/Rubiknetic apply --check" in out
    assert f"{show} | git -C /c/dev/Rubiknetic apply --index" in out
    assert 'git -C /c/dev/Rubiknetic commit -m "P-200 (4): EXTRA_REST' in out


def test_commit_stop_names_the_orchestrator_files(env):
    """W8 (commit list): the p200 check and the memory-threshold files are named for the records commit."""
    _at_freeze_ready(env)
    out = run(env, "--from", "commit", "--outcome", "PASS").stdout
    assert f"{D36}/results/pr2_pilot_final_p200_check.json" in out
    assert f"{D36}/results/pr2_pilot_final_mem_threshold.json" in out
    assert "PREREG_REV3_CANDIDATE_pr2_pilot_final_filled" in out


def test_d3_and_d45_stops_cite_p201(env):
    """P-201 (1) decided D-3 option B; P-201 (2) approved D45 stage 0 (items 1, 2, 6, 7)."""
    _at_freeze_ready(env)
    out = run(env, "--from", "d3", "--outcome", "PASS").stdout
    assert "P-201 (1)" in out and "Option B" in out
    (env["repo"] / "experiments/E9_scored_g4/verdict.py").write_text("# --run-stopped\n")
    out = run(env, "--from", "postmerge", "--outcome", "PASS").stdout
    assert "P-201 (2)" in out and "Not authorised yet" not in out and "run_stage0.sh --approval P-201" in out


# ---- rejudge: independent second judge (tools/verify_g4.py, g7-repro-guide) vs criteria.py ------------------------
REJ = f"{D36}/results/pr2_pilot_final_rejudge.json"
REJ_FILES = [f"{D36}/results/pr2_pilot_final_criteria_dump.json", REJ, f"{D36}/results/pr2_pilot_final_rejudge.txt"]


def _args_of(env, tool):
    f = env["tmp"] / "calls.txt"
    return [json.loads(x)[1] for x in f.read_text().splitlines() if json.loads(x)[0] == tool]


def test_rejudge_agree_writes_three_new_files_and_continues_to_p200(env):
    merge1(env)
    pilot = snapshot(env["repo"] / PR2)
    before = snapshot(env["repo"])
    r = run(env, "--from", "report")
    assert r.returncode == 10 and "STOP [p200]" in r.stdout and "STOP [rejudge]" not in r.stdout, r.stdout + r.stderr
    new = sorted(set(snapshot(env["repo"])) - set(before))
    assert set(REJ_FILES) <= set(new)
    rej = json.loads((env["repo"] / REJ).read_text())
    assert rej["status"] == "AGREE" and rej["why"] == [] and rej["n_tours"] == 10, rej
    assert rej["per_tour"]["s28151"] == {"verify_g4": True, "criteria_py": True, "d36_report": True}
    assert any("52" in x or "82" in x for x in rej["report_only"]) and any("35 absent" in x for x in rej["report_only"])
    v = _args_of(env, "tools/verify_g4.py")[0]
    assert "--skip-git-check" in v and v[v.index("--results") + 1] == f"{PR2}/run/results"
    assert v[v.index("--trials") + 1] == f"{PR2}/trials.json" and "--compare" in v
    assert not v[v.index("--compare") + 1].startswith(str(env["repo"]))     # the dump is compared from outside the repo
    assert "independent re-judge (A3b): AGREE" in r.stdout
    assert snapshot(env["repo"] / PR2) == pilot                             # nothing written in the pilot folder


def test_rejudge_disagreement_stops_and_is_never_resolved(env):
    merge1(env)
    env["env"]["PP_FAKE_INDEP"] = json.dumps({"s28155": False})
    r = run(env, "--from", "report")
    assert r.returncode == 10 and "STOP [rejudge]" in r.stdout and "STOP [p200]" not in r.stdout, r.stdout + r.stderr
    assert "DISAGREE s28155" in r.stdout and "never resolves" in r.stdout
    assert f"bash {SCRIPT} --from p200 --name pr2_pilot_final" in r.stdout
    assert not (env["repo"] / D36 / "results/pr2_pilot_final_p200_check.json").exists()
    rej = json.loads((env["repo"] / REJ).read_text())
    assert rej["status"] == "DISAGREE" and rej["per_tour"]["s28155"]["verify_g4"] is False
    assert any("s28155" in x for x in rej["why"]), rej["why"]
    n = len(calls(env))
    del env["env"]["PP_FAKE_INDEP"]                                         # a second walk keeps the record ...
    r = run(env, "--from", "rejudge")
    assert r.returncode == 10 and "exists: kept" in r.stdout and "STOP [rejudge]" in r.stdout   # ... and stops again
    assert len(calls(env)) == n
    r = run(env, "--from", "p200")                                          # going on is the user's decision
    assert r.returncode == 10 and "STOP [p200]" in r.stdout
    chk = json.loads((env["repo"] / D36 / "results/pr2_pilot_final_p200_check.json").read_text())
    assert chk["independent_rejudge"] == "DISAGREE" and chk["mechanical_outcome"] == "PASS"   # P-200 (1) unchanged
    assert "independent re-judge (A3b): DISAGREE" in r.stdout


def test_rejudge_criteria_dump_disagreeing_with_the_report_stops(env):
    """verify_g4 agrees with the criteria.py dump, but the dump differs from the D36 report's per-trial pass_ (the
    P-200 (1) input): a disagreement too."""
    merge1(env)
    crit = {f"s{28151 + i}": {"pass": i != 3, "failures": [], "first_failing": None, "reason": None} for i in range(10)}
    (env["tmp"] / "crit.json").write_text(json.dumps(crit))
    env["env"]["PP_FAKE_CRIT"] = str(env["tmp"] / "crit.json")
    r = run(env, "--from", "report")
    assert r.returncode == 10 and "STOP [rejudge]" in r.stdout, r.stdout + r.stderr
    rej = json.loads((env["repo"] / REJ).read_text())
    assert rej["status"] == "DISAGREE" and any("s28154" in x and "D36 report" in x for x in rej["why"]), rej["why"]


@pytest.mark.parametrize("kw,needle", [
    ({"PP_FAKE_VERIFY": "invalid"}, "INVALID"),
    ({"PP_FAKE_VERIFY": "missing"}, "exit 2"),
    ({"PP_FAKE_DUMP_RC": "3"}, "g4_criteria_dump.py exit 3"),
])
def test_rejudge_invalid_missing_input_or_tool_error_stops(env, kw, needle):
    merge1(env)
    env["env"].update(kw)
    r = run(env, "--from", "report")
    assert r.returncode == 10 and "STOP [rejudge]" in r.stdout and needle in r.stdout, r.stdout + r.stderr
    rej = json.loads((env["repo"] / REJ).read_text())
    assert rej["status"] in ("DISAGREE", "NOT_COMPARED") and any(needle in x for x in rej["why"]), rej


def test_rejudge_refuses_clearly_when_verify_g4_is_missing(env):
    merge1(env)
    for t in G7_TOOLS:
        (env["repo"] / t).unlink()
    r = run(env, "--from", "report")
    assert r.returncode == 2, r.stdout + r.stderr
    assert "tools/verify_g4.py absent" in r.stderr and "g7-repro-guide is not merged" in r.stderr
    assert "--from p200" in r.stderr and "independent re-judge: not run" in r.stderr
    assert (env["repo"] / D36 / "results/pr2_pilot_final.json").exists()      # the report step ran
    assert not (env["repo"] / REJ).exists() and not (env["repo"] / D36 / "results/pr2_pilot_final_p200_check.json").exists()
    r = run(env, "--from", "p200")                                          # the user's decision: go on without it
    assert r.returncode == 10 and "independent re-judge (A3b): NOT RUN" in r.stdout
    chk = json.loads((env["repo"] / D36 / "results/pr2_pilot_final_p200_check.json").read_text())
    assert chk["independent_rejudge"] == "NOT RUN"


def test_rejudge_refuses_partial_outputs(env):
    """A dump or text file without the summary (an interrupted earlier step) is never overwritten."""
    merge1(env)
    assert run(env, "--from", "report").returncode == 10
    (env["repo"] / REJ).unlink()
    r = run(env, "--from", "rejudge")
    assert r.returncode == 2 and "partial" in r.stderr and "--name" in r.stderr, r.stderr


def test_merge1_and_commit_stops_name_the_rejudge(env):
    out = run(env).stdout
    assert "git -C /c/dev/Rubiknetic merge --no-ff g7-repro-guide" in out
    i_pr2, i_g7 = out.index("merge --no-ff g4-pr2-report"), out.index("merge --no-ff g7-repro-guide")
    assert i_pr2 < i_g7
    _at_freeze_ready(env)
    out = run(env, "--from", "commit", "--outcome", "PASS").stdout
    for f in REJ_FILES:
        assert f in out
    out = run(env, "--from", "merge2", "--outcome", "PASS").stdout
    assert "merge --no-ff g7-repro-guide" not in out and "g7-repro-guide (merged at merge1" in out


# A real-tool check: the committed D10 records through the real verify_g4.py and g4_criteria_dump.py (only where
# g7-repro-guide is merged; records only, no MuJoCo, ~50 MB). The D10 report's per_trial is criteria.py's result.
ROOT = HERE.parent
D10_RES = ROOT / "experiments/E9_scored_g4/pilot_d10/run/results"
REAL = [ROOT / t for t in G7_TOOLS]


@pytest.mark.skipif(not all(p.is_file() for p in REAL) or not (D10_RES / "MANIFEST.json").is_file(),
                    reason="tools/verify_g4.py (g7-repro-guide) or the D10 records absent: run after merge 1")
def test_rejudge_with_the_real_tools_on_the_d10_records(env):
    import shutil
    merge1(env)
    repo = env["repo"]
    for t in G7_TOOLS + ("experiments/E9_scored_g4/criteria.py", "experiments/E9_scored_g4/run.py",
                         "experiments/E9_scored_g4/aim_check.py", "experiments/D28_g4_planner/aim_numbers.json",      # both judges
                         "experiments/D28_g4_planner/aim_numbers.sha256", "src/rubiknetic/__init__.py"):          # read them (P-277)
        (repo / t).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / t, repo / t)
    shutil.copytree(ROOT / "src/rubiknetic/cube_logic", repo / "src/rubiknetic/cube_logic",
                    ignore=shutil.ignore_patterns("__pycache__"))
    shutil.rmtree(repo / PR2 / "run/results")
    shutil.copytree(D10_RES, repo / PR2 / "run/results")
    shutil.copyfile(ROOT / "experiments/E9_scored_g4/pilot_d10/trials.json", repo / PR2 / "trials.json")
    man = json.loads((D10_RES / "MANIFEST.json").read_text())
    for t in man["trials"]:
        (repo / t["plan"]).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / t["plan"], repo / t["plan"])
    env["rep"].write_text((ROOT / "experiments/D36_pilot_report/results/d10_pilot_final.json").read_text())
    r = run(env, "--from", "report")
    assert r.returncode == 10 and "STOP [rejudge]" not in r.stdout, r.stdout[-3000:] + r.stderr[-2000:]
    rej = json.loads((repo / REJ).read_text())
    assert rej["status"] == "AGREE" and rej["n_tours"] == 6 and rej["verify_g4_exit"] == 0, rej
    assert [t for t, v in sorted(rej["per_tour"].items()) if v["verify_g4"]] == ["s28145", "s28146"]
    # run.py's own count, read as text (87 before freeze series S since round 4, 90 after it: 01R and 02 add three paths; 95 with the D64 gap check)
    import ast
    n_frozen = next(len(n.value.elts) for n in ast.parse((ROOT / "experiments/E9_scored_g4/run.py").read_text(
        encoding="utf-8")).body if isinstance(n, ast.Assign) and any(getattr(x, "id", None) == "FROZEN_PATHS"
                                                                       for x in n.targets))
    assert n_frozen in (87, 90, 95, 97), n_frozen
    assert any("frozen_paths (52)" in x and f"({n_frozen})" in x for x in rej["report_only"]), rej["report_only"]
    assert any("35 absent" in x or "absent here" in x for x in rej["report_only"]), rej["report_only"]
