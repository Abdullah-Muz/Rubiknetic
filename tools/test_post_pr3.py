"""Tests of tools/post_pr3.sh and tools/post_pr3_lib.py (after-pilot walk for round 3; PROPOSAL, never run for real).

POST_PR3_TEST=1 with PP_REPO = a synthetic git repository under tmp_path holding stand-ins for the tools the walk calls
(report.py writes a given fake report; post_pilot_check.py, g4_criteria_dump.py, verify_g4.py print the real tools'
line formats; fill_rev3_pilot.py, freeze_groups.py), the real tools/post_pr3_lib.py, a PR3 trial list, logs and a
ledger; PP_P = this Python, PP_PS = a ps stand-in. No MuJoCo, no simulation, nothing outside tmp_path is written.

  cd /mnt/c/dev/<worktree> && OMP_NUM_THREADS=1 ~/.venvs/rubiknetic/bin/python -B -m pytest -q -p no:cacheprovider \
      tools/test_post_pr3.py

The tests of rulings V1-V4 and of review findings 2, 4, 7, 8 and 15 (docs/REVIEW_AFTER_PR3_TOOLS_2026-12-22.md,
adversarial cases W1-W8) were added 2026-12-22 after PR3 launched and before any PR3 record was read. The stand-in
report has the real D36 shape: a per-trial row for every registered trial, rows without a record marked present
false (report.py section a), and pilot.run_code_commit = the manifest commit (run.py: head + "+smoke").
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
json.dump({r["id"].split("/")[-1]: {"pass": r["pass_"]} for r in rows if r.get("present") is not False}, sys.stdout)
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


def report(state="COMPLETE", fail=(), verdict=None, kr="PASS", d8="PASS", errors=(), ids=None, peak=800.0,
           missing=(), commit=None, kr_checks=None):
    """The D36 report shape: one section-a row per registered trial; rows without a record are present false."""
    ids = ids or [f"PR3/s{s}" for s in SEEDS]
    miss = {f"PR3/s{s}" for s in missing}
    per = [{"id": i, "record": None, "present": False, "ledgered": False, "record_error": None} if i in miss else
           {"id": i, "pass_": i.split("/s")[-1] not in {str(f) for f in fail}} for i in ids]
    n_pass = sum(x.get("pass_") is True for x in per)
    n_rec = sum(x.get("present") is not False for x in per)
    r = {"status": {"run_state": {"state": state}},
         "pilot": {"label": "PR3", "seeds": list(SEEDS), "run_code_commit": commit},
         "a_verdict_criteria": {"per_trial": per, "verdict": {"status": verdict or ("PASS" if not fail else "NOT PASSED")},
                                "d8_judged_summary": {"gate": d8}},
         "h_round2": {"counting": {"all": {"n_tours": n_rec, "n_pass": n_pass, "n_fail": n_rec - n_pass,
                                           "n_not_evaluated": 0}},
                      "kill_resume_check": {"overall": kr, "checks": kr_checks if kr_checks is not None else []}},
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
    (repo / "docs").mkdir()
    (repo / "docs" / "DECISION_LOG.md").write_text("| P-218 | x |\n| P-219 | PR3 ended |\n| P-221 | resumed |\n")
    _git(tmp_path, "init", "-q", str(repo))
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base")
    head = _git(repo, "rev-parse", "HEAD")
    logs, res = repo / PILOT / "logs", repo / PILOT / "run" / "results"
    logs.mkdir(parents=True)
    res.mkdir(parents=True)
    (logs / "PILOT_DONE").write_text("DONE\n")
    (logs / "HEAD_at_launch.txt").write_text(f"launch_utc 2020-01-01T00:00:00Z\nhead {head}\nkill_resume 1\nlabel PR3\n")
    (logs / "start1.log").write_text("start1 exit 3\n")
    (logs / "start2.log").write_text("start2 exit 0\n")
    (res / "LEDGER.txt").write_text("".join(json.dumps({"exp": "PR3", "tid": f"s{s}"}) + "\n" for s in reversed(SEEDS)))
    ps = tmp_path / "ps.sh"
    ps.write_text("#!/bin/bash\necho '  PID  PPID COMMAND'\ncat \"$PP_PS_EXTRA\" 2> /dev/null\nexit 0\n")
    ps.chmod(0o755)
    (tmp_path / "proc").mkdir()                                  # ruling V8: a fabricated, empty /proc
    fake = tmp_path / "report.json"
    fake.write_text(json.dumps(report(commit=head + "+smoke")))
    e = {k: v for k, v in os.environ.items() if not k.startswith("PP_")}
    e.update(GIT_ENV, POST_PR3_TEST="1", PP_REPO=str(repo), PP_P=sys.executable, PP_PS=str(ps),
             PP_CALLS=str(tmp_path / "calls.jsonl"), PP_FAKE_REPORT=str(fake), PP_PS_EXTRA=str(tmp_path / "ps_extra.txt"),
             PP_PROC=str(tmp_path / "proc"), PP_V8_CAUSE=str(tmp_path / "v8cause" / "PR3_V8_CAUSE.json"))
    return {"repo": repo, "env": e, "tmp": tmp_path, "fake": fake, "head": head}


def run(k, *args, **extra):
    return subprocess.run(["bash", str(SCRIPT), *args], env={**k["env"], **extra}, capture_output=True, text=True,
                          timeout=120, stdin=subprocess.DEVNULL)


def put(k, **kw):
    """Write the stand-in report, naming the launch commit as the manifest commit unless told otherwise."""
    kw.setdefault("commit", k["head"] + "+smoke")
    k["fake"].write_text(json.dumps(report(**kw)))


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
    order = ["merge --no-ff g4-post-pr3-plan", "merge --no-ff g4-freeze-prep", "merge --no-ff g4-postpilot-prep",
             "merge --no-ff g4-freeze-r3",
             "R3_apply_freeze_patches.patch", "R3B_apply_freeze_patches_01R.patch",
             "P206_release_09_from_awaiting_review.patch", "SC1_01_fill_scored_trials_c1.patch",
             "E4A_allowed_tag_sg10_runbook_launcherfix.patch", "E7A_runbook_step14_launcher_launcherfix.patch",
             "merge --no-ff g7-techreport-update"]
    pos = [r.stdout.find(x) for x in order]
    assert all(p >= 0 for p in pos) and pos == sorted(pos), list(zip(order, pos))
    assert "APPLY_ORDER_VARIANT_B.md" in r.stdout and "FREEZE_COMMIT_EDITS.md section 4" in r.stdout
    assert f"zero-diff base 2276c24 as the PR3 launch commit {env['head']}" in r.stdout        # rehearsal section 7, P1
    assert "SC1_02" not in r.stdout                                       # SC1_02 stays after series S
    r = run(env, "--from", "postmerge", "--outcome", "PASS")
    assert r.returncode == 10, r.stdout + r.stderr
    assert f"zero-diff against the PR3 launch commit {env['head']}: empty" in r.stdout and "STOP [d3]" in r.stdout
    assert "B01) in force" in r.stdout
    assert "run_smoke.sh --pilot-of-record PR3" in r.stdout and "item T3" not in r.stdout      # G-1 / G-2
    assert "line 298" in r.stdout and "no\nfreeze-test group" in r.stdout and "must end before series S" in r.stdout
    assert "apply LS1-LS3 first, after that row and\nbefore D-3 starts" in r.stdout                               # closure N2
    r = run(env, "--from", "freeze", "--outcome", "PASS")
    assert r.returncode == 10 and "--selfcheck-key PR3/s28163" in r.stdout and "patch 01 regenerated" in r.stdout
    assert "B1-B8" in r.stdout and "P1-P4" not in r.stdout and "01R" in r.stdout                # G-2 citations
    assert "G4_SELFCHECK_RESULTS=experiments/E9_scored_g4/pilot_r3/run/results" in r.stdout
    # P-217 / rehearsal 2026-12-22: the rewrite on a branch with S; on main S, SC1_02, FC1, FC2, the tree check, the
    # reviewed PREREG files, the fill check, seed search reading 2 with --ack and every --own, then the freeze tests
    # review of the freeze fixes 2026-12-22: findings 1 (RB's paths only), 2 (own worktree), 10 (fill check before the
    # commit), 11 (one chain), FC3
    sc = ["review\nbranch that already carries series S",
          "git -C /c/dev/Rubiknetic worktree add /c/dev/Rubiknetic_wt_rev3_rewrite -b g4-rev3-rewrite main",
          "base commit RB = series S + SC1_02 + FC1 + FC2 + FC3",
          "PHASE_4_G4_PREREGISTRATION_DRAFT.md (section 2.8)",
          "tools/compute_cap_projection.py --pilot PR3", "Then the P9, cap and freeze rows",
          'RBP=$(git diff --name-only "$RB^" "$RB") && [ -n "$RBP" ] &&\n',
          "git diff --quiet && git diff --cached --quiet &&\n",
          'git diff --quiet "$RB^" HEAD -- $RBP $DRAFT &&\n',
          'git diff --quiet "$RB" g4-rev3-rewrite -- . ":(exclude)$CAND" ":(exclude)$DRAFT" &&\n',
          "apply_freeze_patches.sh --selfcheck-key PR3/s28163",
          "--check experiments/E9_scored_g4/patches/scored_c1/SC1_02_verify_g4_hold_scope.patch",
          "--index experiments/E9_scored_g4/patches/scored_c1/SC1_02_verify_g4_hold_scope.patch",
          "--index experiments/E9_scored_g4/patches/freeze_commit/FC1_test_g4_verdict_frozen_flag.patch",
          "--index experiments/E9_scored_g4/patches/freeze_commit/FC2_test_post_pr2_frozen_count.patch",
          "--index experiments/E9_scored_g4/patches/freeze_commit/FC3_test_scored_g4_runner_frozen_paths.patch",
          "EXTRA=$(git diff --cached --name-only -- . $(printf ' :(exclude)%s' $RBP $FREEZE_ADD)) && [ -z \"$EXTRA\" ] &&\n",
          'git diff --cached --quiet "$RB" -- $RBP &&\n',
          "git checkout g4-rev3-rewrite -- $CAND $DRAFT &&\n",
          "git reset --hard HEAD\n", "FC4A, or FC4B filled with the value",
          'git diff --quiet && echo "staged set: OK"',
          "freeze_commit/fill_check.py", "and only then the freeze commit", "seed_search.py --seeds 33000-33999",
          "--ack experiments/E9_scored_g4/seed_search_ack.json", "--own experiments/E9_scored_g4/scored_trials.json",
          "--own experiments/D28_g4_planner/results/compile_scored_g4_k8x568sg10.json",
          "G4_SELFCHECK_RESULTS="]
    pos = [r.stdout.find(x) for x in sc]
    assert all(p >= 0 for p in pos) and pos == sorted(pos), list(zip(sc, pos))
    assert "SC1_01_fill_scored_trials_c1.patch" not in r.stdout          # applied at merge2 (row SC1a)
    assert "P-217 (2)" in r.stdout and "P-217 (3)" in r.stdout and "change_from_2_0" in r.stdout
    assert "\\" not in r.stdout.replace("\\\n", "")                    # only line-end continuations
    assert "git diff --cached --quiet RB --" not in r.stdout and "git switch" not in r.stdout   # findings 1, 2
    assert "P-202 (2) (E2A / R33A / E9A)" in r.stdout                                        # finding 7
    assert "experiments/E9_scored_g4/fault_smoke_d3/test_fault_smoke_d3.py" in r.stdout          # closure N3: FREEZE_ADD
    assert r.stdout.count("EXTRA=$(git diff --cached --name-only -- . $(printf ' :(exclude)%s' $RBP $FREEZE_ADD))") == 2   # 3b, then before the commit
    assert "never git clean" in r.stdout and "\"report and continue\"" in r.stdout                 # closure N4, N1
    assert "(end of the walk" in r.stdout


@linux
def test_outputs_are_never_overwritten_and_reruns_reuse_them(env):
    assert run(env).returncode == 10
    before = (env["repo"] / D36 / "results" / "pr3_pilot_final_pr3_check.json").read_bytes()
    put(env, fail=[28165])                                                # a changed report is not re-read
    r = run(env)
    assert r.returncode == 10 and "reused, not regenerated" in r.stdout and "kept (never overwritten)" in r.stdout
    assert (env["repo"] / D36 / "results" / "pr3_pilot_final_pr3_check.json").read_bytes() == before


# ---- the FAIL path --------------------------------------------------------------------------------------------------
@linux
def test_fail_walk_ends_at_the_scope_stop_and_refuses_the_pass_steps(env):
    put(env, fail=[28167, 28170])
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


# ---- INCOMPLETE and UNDECIDABLE (review findings 4 and 8; rulings V1-V4) ----------------------------------------------
@linux
def test_incomplete_real_shape_agrees_and_reaches_commit_and_scope(env):
    put(env, state="INCOMPLETE", missing=SEEDS[6:])                       # W8/finding 4: rows for missing records
    r = run(env)
    assert r.returncode == 10 and "independent re-judge: AGREE" in r.stdout, r.stdout + r.stderr
    assert "mechanical PR3 reading: INCOMPLETE" in r.stdout
    c = check(env)
    assert c["missing_trials"] == [f"PR3/s{s}" for s in SEEDS[6:]] and c["failing_trials"] == []
    rj = json.loads((env["repo"] / D36 / "results" / "pr3_pilot_final_rejudge.json").read_text())
    assert rj["status"] == "AGREE" and rj["missing_records"] == [f"s{s}" for s in SEEDS[6:]]
    r = run(env, "--from", "derive", "--outcome", "INCOMPLETE")
    assert r.returncode == 10 and "resume or abandonment" in r.stdout and "--from commit" in r.stdout
    assert "PR3 CANNOT PASS after an unplanned interruption" in r.stdout                  # V2, where resume is offered
    assert "not decided by any row" not in r.stdout and "P-210 (2)" in r.stdout          # G-4
    r = run(env, "--from", "commit", "--outcome", "INCOMPLETE")                           # W6: commit for INCOMPLETE
    assert r.returncode == 10 and "STOP [commit]" in r.stdout and "only after the user chose abandonment" in r.stdout
    assert "--from scope" in r.stdout and "--abandon-row" in r.stdout
    r = run(env, "--from", "scope", "--outcome", "INCOMPLETE")
    assert r.returncode == 2 and "--abandon-row" in r.stderr
    r = run(env, "--from", "scope", "--outcome", "INCOMPLETE", "--abandon-row", "P-22x")
    assert r.returncode == 2 and "decision-log row" in r.stderr
    r = run(env, "--from", "scope", "--outcome", "INCOMPLETE", "--abandon-row", "P-219")
    assert r.returncode == 10 and "ABANDONED (INCOMPLETE, P-219)" in r.stdout and "The walk ends here" in r.stdout
    for step in ("merge2", "postmerge", "freeze"):
        assert run(env, "--from", step, "--outcome", "INCOMPLETE").returncode == 2, step


@linux
@pytest.mark.parametrize("fake,tr,why", [
    (dict(errors=("h_round2",)), None, "section error"),
    (dict(verdict="INVALID"), None, "INVALID"),
    (dict(d8="NO_HANDOFF"), None, "NO_HANDOFF"),
    (dict(), trials(hold="straddle"), "not the PR3 list"),
    (dict(ids=[f"PR2/s{s}" for s in SEEDS]), None, "not a subset"),
    (dict(ids=[f"PR3/s{s}" for s in SEEDS[:9]]), None, "V3"),                          # W3: 9 rows
    (dict(commit="0" * 40 + "+smoke"), None, "V4"),                                     # W4: another run commit
    (dict(commit=None), None, "V4"),
])
def test_undecidable_readings_commit_only(env, fake, tr, why):
    put(env, **fake)
    if tr:
        (env["repo"] / PILOT / "trials.json").write_text(json.dumps(tr))
    r = run(env, "--from", "report")
    assert r.returncode == 10, r.stdout + r.stderr
    c = check(env)
    assert c["mechanical_outcome"] == "UNDECIDABLE" and any(why in w for w in c["undecidable_why"]), c
    assert "--from commit --name pr3_pilot_final --outcome UNDECIDABLE" in r.stdout
    r = run(env, "--from", "derive", "--outcome", "PASS")
    assert r.returncode == 2 and "UNDECIDABLE" in r.stderr
    for step in ("derive", "scope", "merge2", "freeze"):
        r = run(env, "--from", step, "--outcome", "UNDECIDABLE")
        assert r.returncode == 2 and "only step this script continues with is commit" in r.stderr, step
    r = run(env, "--from", "commit", "--outcome", "UNDECIDABLE")                          # W7: commit for INVALID
    assert r.returncode == 10 and "STOP [commit]" in r.stdout and "undecidable_why" in r.stdout
    assert "(end of the walk" in r.stdout


@linux
def test_v1_disagreement_then_reading_is_undecidable(env):
    r = run(env, PP_FAKE_INDEP=json.dumps({"s28165": False}))                           # W1
    assert r.returncode == 10 and "STOP [rejudge]" in r.stdout and "Ruling V1" in r.stdout
    r = run(env, "--from", "reading", PP_FAKE_INDEP=json.dumps({"s28165": False}))
    assert r.returncode == 10
    c = check(env)
    assert c["mechanical_outcome"] == "UNDECIDABLE" and any(w.startswith("V1") for w in c["undecidable_why"])
    assert run(env, "--from", "freeze", "--outcome", "PASS").returncode == 2


@linux
def test_v3_pr2_seed_ids_labelled_pr3_are_undecidable(env):
    tr = trials()
    for t in tr["trials"]:
        t["tid"] = f"s{t['seed'] - 12}"                                                 # W3b: PR2 ids, label PR3
    (env["repo"] / PILOT / "trials.json").write_text(json.dumps(tr))
    put(env, ids=[f"PR3/s{s - 12}" for s in SEEDS])
    assert run(env).returncode == 10
    c = check(env)
    assert c["mechanical_outcome"] == "UNDECIDABLE" and any("exactly s28163-s28172" in w for w in c["undecidable_why"])


@linux
def test_postmerge_refuses_uncommitted_controller_change(env):
    assert run(env).returncode == 10
    (env["repo"] / "experiments/D28_g4_planner/seq_tour.py").write_text("# uncommitted edit\n")   # W5
    r = run(env, "--from", "postmerge", "--outcome", "PASS")
    assert r.returncode == 2 and "uncommitted changes under the controller paths" in r.stderr
    assert "seq_tour.py" in r.stderr


# ---- an interrupted or abandoned run: no PILOT_DONE (review finding 8, W8) -----------------------------------------
@linux
def test_run_ended_without_pilot_done_needs_an_explicit_declaration(env):
    logs = env["repo"] / PILOT / "logs"
    (logs / "PILOT_DONE").unlink()
    decl = env["repo"] / D36 / "results" / "pr3_run_ended.json"
    r = run(env)
    assert r.returncode == 2 and "PR3 has not ended" in r.stderr and "--declare-ended" in r.stderr
    assert "Never write PILOT_DONE by hand" in r.stderr
    assert run(env, "--run-ended").returncode == 2                                     # no declaration yet
    (env["tmp"] / "ps_extra.txt").write_text("99 1 bash experiments/E9_scored_g4/pilot_r3/run_pilot.sh\n")
    r = run(env, "--declare-ended", "P-219")
    assert r.returncode == 2 and "is running" in r.stderr and not decl.exists()
    (env["tmp"] / "ps_extra.txt").unlink()
    assert run(env, "--declare-ended", "219").returncode == 2 and not decl.exists()
    r = run(env, "--declare-ended", "P-999")                                            # second review, finding 2
    assert r.returncode == 2 and "not in" in r.stderr and not decl.exists()
    r = run(env, "--declare-ended", "P-219")
    assert r.returncode == 0 and "--run-ended" in r.stdout and "V2" in r.stdout and "V5" in r.stdout, r.stdout + r.stderr
    d = json.loads(decl.read_text())
    assert d["row"] == "P-219" and d["pilot_done_present"] is False and d["launch_commit"] == env["head"]
    assert not (logs / "PILOT_DONE").exists() and sorted(p.name for p in logs.iterdir()) == [
        "HEAD_at_launch.txt", "start1.log", "start2.log"]                               # nothing under pilot_r3/
    assert run(env, "--declare-ended", "P-219").returncode == 2                        # never overwritten
    put(env, state="INCOMPLETE", missing=SEEDS[8:])
    r = run(env, "--run-ended")
    assert r.returncode == 10 and "run ended by " in r.stdout and "declared" in r.stdout, r.stdout + r.stderr
    assert "mechanical PR3 reading: INCOMPLETE" in r.stdout and "--run-ended" in r.stdout
    r = run(env, "--from", "commit", "--outcome", "INCOMPLETE", "--run-ended")
    assert r.returncode == 10 and "pr3_run_ended.json" in r.stdout
    assert check(env)["fields"]["15_run_ended_by"]["declaration_row"] == "P-219"        # V5: stated in the check file
    put(env)                                                                            # V5: a clean 10 of 10, declared
    r = run(env, "--name", "d2", "--run-ended")
    assert r.returncode == 10 and "mechanical PR3 reading: UNDECIDABLE" in r.stdout and "V5" in r.stdout, r.stdout
    (logs / "start3.log").write_text("start 3\n")                                       # a later resume: lapsed
    r = run(env, "--name", "d3", "--run-ended")
    assert r.returncode == 2 and "moved after the declaration" in r.stderr
    (logs / "start3.log").unlink()
    (logs / "PILOT_DONE").write_text("DONE\n")
    assert run(env, "--run-ended").returncode == 2                                     # contradicts PILOT_DONE
    assert run(env, "--declare-ended", "P-220").returncode == 2


@linux
def test_pending_kill_resume_check_reads_undecidable_through_the_walk(env):
    """Second review, finding 1 (ruling V6): a start log without its exit line; a clean 10 of 10 is not a FAIL."""
    put(env, kr="PENDING", kr_checks=[{"check": "start 1 stopped by --stop-after 1 (exit 3)", "state": "PENDING",
                                       "detail": "start1.log has no 'start1 exit N' line yet"}])
    r = run(env)
    assert r.returncode == 10 and "mechanical PR3 reading: UNDECIDABLE" in r.stdout, r.stdout + r.stderr
    assert "start1.log has no 'start1 exit N' line yet" in r.stdout and "V6" in r.stdout
    assert check(env)["failing_trials"] == []
    assert run(env, "--from", "commit", "--outcome", "UNDECIDABLE").returncode == 10
    assert run(env, "--from", "derive", "--outcome", "FAIL").returncode == 2


@linux
def test_refused_when_ps_fails_or_prints_nothing(env, tmp_path):                       # second review, finding 8
    for body in ("exit 1", "true"):
        ps = tmp_path / f"ps_{body[:4]}.sh"
        ps.write_text(f"#!/bin/bash\n{body}\n")
        ps.chmod(0o755)
        for args in ((), ("--declare-ended", "P-219")):
            r = run(env, *args, PP_PS=str(ps))
            assert r.returncode == 2 and "process list could not be read" in r.stderr, args
    assert not (env["tmp"] / "calls.jsonl").exists()


@linux
def test_abandon_row_must_exist_in_the_decision_log(env):                              # second review, finding 2
    put(env, state="INCOMPLETE", missing=SEEDS[9:])
    assert run(env).returncode == 10
    r = run(env, "--from", "scope", "--outcome", "INCOMPLETE", "--abandon-row", "P-999")
    assert r.returncode == 2 and "no such row" in r.stderr
    r = run(env, "--from", "scope", "--outcome", "INCOMPLETE", "--abandon-row", "P-221")
    assert r.returncode == 10 and "STOP [scope]" in r.stdout


@linux
def test_runs_its_own_library_not_the_trees(env):
    (env["repo"] / "tools" / "post_pr3_lib.py").write_text("raise SystemExit('the tree library was used')\n")
    r = run(env)
    assert r.returncode == 10 and "mechanical PR3 reading: PASS" in r.stdout, r.stdout + r.stderr
    assert f"library {HERE / 'post_pr3_lib.py'}" in r.stdout


# ---- the second review's six-outcome rehearsal (docs/REVIEW2_AFTER_PR3_TOOLS_2026-12-22.md section 6) --------------
# Written 2026-12-22 after PR3 launched and before any PR3 record was read. The kill-and-resume section of each
# synthetic report is computed by the REAL round2.kill_resume_check (experiments/D36_pilot_report/round2.py, the same
# file as main 49cac47) from a synthetic section b; post_pr3.sh and its library are real; report.py and the re-judge
# are the stand-ins above. The reviewer's runner-level rehearsal (run.py's own main() with the kit's stand-in executor,
# the real report.py and verify_g4.py, in a clone of main at the launch commit) is not repeated here: it needs files
# that are not on this branch (pilot_r3/trials.json, the compiled plans) and spawns runner workers.
_r2spec = importlib.util.spec_from_file_location("d36_round2", HERE.parent / "experiments" / "D36_pilot_report"
                                                 / "round2.py")
R2 = importlib.util.module_from_spec(_r2spec)
_r2spec.loader.exec_module(R2)
KEY1 = "PR3/s28163/0"


def kr_section(start1_exit=3, start2_exit=0, start3=False):
    """round2.kill_resume_check on a synthetic section b: start 1 stopped after one record, start 2 reconciled it."""
    files = [{"file": "start1.log", "exit": start1_exit, "records": []},
             {"file": "start2.log", "exit": start2_exit, "records": []}]
    starts = [{"k": 1}, {"k": 2, "reconciled": [{"key": KEY1}]}] + ([{"k": 3}] if start3 else [])
    b = {"applicable": True, "starts": starts, "logs": {"files": files},
         "interrupted_trials": [{"reconciled_at_start": 2, "re_run_on_resume": False, "RECORD_log_lines": [],
                                 "record_start_k": 1, "ledger_sha_equals_reconciled_sha": True, "ledger_line": "x",
                                 "orphans_of_this_key": [], "resume_todo_line": {"todo": 9, "of": 10}}]}
    items = [{"id": "PR3/s28163", "key": KEY1, "record": {"start_k": 1}}] + [
        {"id": f"PR3/s{s}", "key": f"PR3/s{s}/0", "record": {"start_k": 2}} for s in SEEDS[1:]]
    return R2.kill_resume_check(b, items, True)


SIX = [  # (case, report state, missing, kill-and-resume, PILOT_DONE, reading now, reading at review 2)
    ("clean, planned stop and resume", "COMPLETE", (), {}, True, "PASS", "PASS"),
    ("the same, start1 exit line lost", "COMPLETE", (), {"start1_exit": None}, True, "UNDECIDABLE", "FAIL"),
    ("last record missing", "INCOMPLETE", SEEDS[9:], {"start2_exit": 3}, True, "INCOMPLETE", "INCOMPLETE"),
    ("the same, then a real start 3", "COMPLETE", (), {"start2_exit": 3, "start3": True}, True, "FAIL", "FAIL"),
    ("last record missing, no PILOT_DONE, declared", "INCOMPLETE", SEEDS[9:], {"start2_exit": 3}, False,
     "INCOMPLETE", "INCOMPLETE"),
    ("clean, no PILOT_DONE, declared", "COMPLETE", (), {}, False, "UNDECIDABLE", "PASS"),
]


@linux
@pytest.mark.parametrize("case,state,missing,kr,done,want,was", SIX, ids=[c[0] for c in SIX])
def test_six_outcome_rehearsal(env, case, state, missing, kr, done, want, was):
    krc = kr_section(**kr)
    rep = report(state=state, missing=missing, commit=env["head"] + "+smoke", kr=krc["overall"],
                 kr_checks=krc["checks"])
    env["fake"].write_text(json.dumps(rep))
    extra = ()
    if not done:
        (env["repo"] / PILOT / "logs" / "PILOT_DONE").unlink()
        assert run(env, "--declare-ended", "P-219").returncode == 0
        extra = ("--run-ended",)
    r = run(env, *extra)
    assert r.returncode == 10 and f"mechanical PR3 reading: {want}" in r.stdout, (case, r.stdout + r.stderr)
    c = check(env)
    assert c["mechanical_outcome"] == want and c["fields"]["15_run_ended_by"]["pilot_done_present"] is done
    if want == "UNDECIDABLE":
        assert any(w.startswith("V6" if done else "V5") for w in c["undecidable_why"]), c["undecidable_why"]
    if kr.get("start1_exit", 3) is None:
        assert any("start1.log has no 'start1 exit N' line yet" in x for x in c["kill_resume_pending"])
    nxt = {"PASS": "derive", "FAIL": "derive", "INCOMPLETE": "derive", "UNDECIDABLE": "commit"}[want]
    r = run(env, "--from", nxt, "--outcome", want, *extra)
    assert r.returncode == 10 and "STOP [" in r.stdout, (case, r.stdout + r.stderr)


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


def rd(rep=None, tr=None, rej="AGREE", launch="abc1234", **kw):
    return LIB.reading(rep if rep is not None else report(commit="abc1234+smoke"), tr or trials(), rej,
                       launch_commit=launch, **kw)


def test_reading_rules():
    assert rd()["mechanical_outcome"] == "PASS"
    assert rd(report(kr="FAIL", commit="abc1234+smoke"))["mechanical_outcome"] == "FAIL"
    assert rd(report(d8="FAIL", commit="abc1234+smoke"))["mechanical_outcome"] == "FAIL"
    assert rd(report(kr="n/a", commit="abc1234+smoke"))["mechanical_outcome"] == "UNDECIDABLE"       # V6
    x = rd(report(kr="n/a", commit="abc1234+smoke"), kill_resume=False)              # second review, finding 9
    assert x["mechanical_outcome"] == "UNDECIDABLE" and any("kill_resume 0" in w for w in x["undecidable_why"])
    r = report(commit="abc1234+smoke")
    r["e_carry_slip"] = {"error": "robot MJCF absent"}
    x = rd(r)
    assert x["mechanical_outcome"] == "PASS" and x["findings_unknown"] == ["7_n_rca_required"]


@pytest.mark.parametrize("rej", ["NOT RUN", "DISAGREE", "NOT_COMPARED"])
def test_v1_pass_and_fail_need_agree(rej):                                                  # W1, W2
    for rep in (report(commit="abc1234+smoke"), report(fail=[28165], commit="abc1234+smoke")):
        x = rd(rep, rej=rej)
        assert x["mechanical_outcome"] == "UNDECIDABLE" and any(w.startswith("V1") for w in x["undecidable_why"])
    assert LIB.reading(report(commit="abc1234+smoke"), trials(), launch_commit="abc1234")["mechanical_outcome"] \
        == "UNDECIDABLE"                                                                     # default: NOT RUN


def test_v3_exactly_the_ten_pr3_trials():
    nine = trials()
    nine["trials"] = nine["trials"][:9]
    ids9 = [f"PR3/s{s}" for s in SEEDS[:9]]
    x = rd(report(ids=ids9, commit="abc1234+smoke"), nine)                                  # W3: 9 of 9
    assert x["mechanical_outcome"] == "UNDECIDABLE" and any("exactly s28163-s28172" in w for w in x["undecidable_why"])
    one = trials()
    one["trials"] = one["trials"][:1]
    assert rd(report(ids=ids9[:1], commit="abc1234+smoke"), one)["mechanical_outcome"] == "UNDECIDABLE"   # 1 of 1
    dup = trials()
    dup["trials"][9] = dict(dup["trials"][0])
    assert rd(tr=dup)["mechanical_outcome"] == "UNDECIDABLE"
    x = rd(report(ids=ids9, commit="abc1234+smoke"))                                        # 9 rows for 10 trials
    assert x["mechanical_outcome"] == "UNDECIDABLE" and any(w.startswith("V3") for w in x["undecidable_why"])


def test_v4_manifest_commit_must_be_the_launch_commit():
    for c in ("def5678+smoke", None, "abc12345+smoke", "abc1234", "abc1234+dirty+smoke", "abc1234+smoke+x"):
        # second review, finding 7: exactly "<launch commit>+smoke"
        x = rd(report(commit=c))
        assert x["mechanical_outcome"] == "UNDECIDABLE" and any(w.startswith("V4") for w in x["undecidable_why"]), c
    assert rd(launch=None)["mechanical_outcome"] == "UNDECIDABLE"
    r = report(commit="abc1234+smoke")
    del r["pilot"]
    assert rd(r)["mechanical_outcome"] == "UNDECIDABLE"


def test_missing_records_are_not_failing_trials():                                          # findings 4 and 5
    x = rd(report(state="INCOMPLETE", missing=SEEDS[7:], fail=[28164], commit="abc1234+smoke"))
    assert x["mechanical_outcome"] == "INCOMPLETE"
    assert x["failing_trials"] == ["PR3/s28164"] and x["missing_trials"] == [f"PR3/s{s}" for s in SEEDS[7:]]


def test_rejudge_compare_skips_rows_without_a_record(tmp_path):                             # finding 4
    rep = tmp_path / "rep.json"
    rep.write_text(json.dumps(report(state="INCOMPLETE", missing=[28172], commit="x")))
    dump = tmp_path / "dump.json"
    dump.write_text(json.dumps({f"s{s}": {"pass": True} for s in SEEDS[:9]}))
    v = tmp_path / "v.txt"
    v.write_text("per tour (independent re-judge):\n" + "".join(f"  s{s} c1       clean PASS; x\n" for s in SEEDS[:9])
                 + "comparison with d (criteria.py, separate process): 9 of 9 tours agree\nG4 re-judge: OK\n")
    x = LIB.rejudge_compare(str(v), 0, str(dump), 0, str(rep))
    assert x["status"] == "AGREE" and x["missing_records"] == ["s28172"] and x["n_tours"] == 9, x["why"]


def _synthetic_logs(tmp_path):
    """A synthetic repository holding docs/DECISION_LOG.md and experiments/E9_scored_g4/pilot_r3/logs."""
    repo = tmp_path / "r"
    logs = repo / PILOT / "logs"
    logs.mkdir(parents=True)
    (repo / "docs").mkdir()
    (repo / "docs" / "DECISION_LOG.md").write_text("| P-219 | ended |\n| P-221 | resumed, ended |\n")
    (logs / "HEAD_at_launch.txt").write_text("launch_utc 2026-12-22T17:16:02Z\nhead abc1234\nkill_resume 1\n")
    (logs / "start1.log").write_text("start1 exit 3\n")
    (logs / "start2.log").write_text("start 2\n")
    (repo / PILOT / "run" / "results").mkdir(parents=True)
    (repo / PILOT / "run" / "results" / "STARTS.txt").write_text("{}\n{}\n")
    return logs


def test_declare_and_check_ended(tmp_path):
    """Review finding 8; second review finding 2 (row in the log, launch commit and time, lapses on a later start)."""
    logs = _synthetic_logs(tmp_path)
    d = LIB.declare_ended(str(logs), "P-219", "2026-12-23T00:00:00Z")
    assert d["row"] == "P-219" and d["launch_commit"] == "abc1234" and d["pilot_done_present"] is False
    assert d["launch_utc"] == "2026-12-22T17:16:02Z" and d["n_starts_lines"] == 2
    assert d["start_logs"] == ["start1.log", "start2.log"]
    f = tmp_path / "decl.json"
    f.write_text(json.dumps(d))
    assert LIB.check_ended(str(f), str(logs))["row"] == "P-219"
    for row, msg in (("P219", "look like"), ("P-999", "not in"), ("P-21", "look like")):
        with pytest.raises(LIB.Refused, match=msg):
            LIB.declare_ended(str(logs), row, "2026-12-23T00:00:00Z")
    with pytest.raises(LIB.Refused, match="before the launch"):
        LIB.declare_ended(str(logs), "P-219", "2026-12-22T17:00:00Z")
    bad = tmp_path / "pilot_r3" / "decl.json"
    with pytest.raises(LIB.Refused, match="pilot_r3"):
        LIB.check_ended(str(bad), str(logs))
    for k, v in (("pilot_done_present", True), ("row", "P-999"), ("launch_commit", "def5678"),
                 ("launch_utc", "2020-01-01T00:00:00Z"), ("declared_utc", "2026-12-22T17:00:00Z"),
                 ("n_starts_lines", 1), ("start_logs", ["start1.log"]), ("label", "PR2")):
        f.write_text(json.dumps(dict(d, **{k: v})))
        with pytest.raises(LIB.Refused):
            LIB.check_ended(str(f), str(logs))
    f.write_text(json.dumps(d))
    (logs / "start3.log").write_text("a manual resume\n")                   # the run moved: the declaration lapses
    with pytest.raises(LIB.Refused, match="moved after the declaration"):
        LIB.check_ended(str(f), str(logs))
    (logs / "start3.log").unlink()
    with open(logs.parent / "run" / "results" / "STARTS.txt", "a") as fh:
        fh.write("{}\n")
    with pytest.raises(LIB.Refused, match="moved after the declaration"):
        LIB.check_ended(str(f), str(logs))
    d2 = LIB.declare_ended(str(logs), "P-221", "2026-12-24T00:00:00Z")         # a new declaration under a new row
    f.write_text(json.dumps(d2))
    assert LIB.check_ended(str(f), str(logs))["row"] == "P-221"
    (logs / "PILOT_DONE").write_text("DONE\n")
    with pytest.raises(LIB.Refused, match="ended normally"):
        LIB.declare_ended(str(logs), "P-219", "2026-12-24T00:00:00Z")
    with pytest.raises(LIB.Refused, match="ended normally"):
        LIB.check_ended(str(f), str(logs))
    # the D58 tools validate the same file with the same code (one implementation)
    spec = importlib.util.spec_from_file_location(
        "run_ended", HERE.parent / "experiments" / "D58_pr3_rca" / "tools" / "run_ended.py")
    RE = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(RE)
    (logs / "PILOT_DONE").unlink()
    assert RE.check(f, logs)["row"] == "P-221"
    f.write_text(json.dumps(dict(d2, label="PR2")))
    with pytest.raises(RE.NotDeclared):
        RE.check(f, logs)


def test_v5_a_declared_run_never_reads_pass():
    ended = {"row": "P-219", "declared_utc": "2026-12-23T00:00:00Z"}
    x = rd(ended=ended)
    assert x["mechanical_outcome"] == "UNDECIDABLE" and any(w.startswith("V5") for w in x["undecidable_why"])
    assert x["fields"]["15_run_ended_by"] == {"pilot_done_present": False, "declaration_row": "P-219",
                                             "declared_utc": "2026-12-23T00:00:00Z", "dead_start": None}
    assert rd()["fields"]["15_run_ended_by"] == {"pilot_done_present": True}
    assert rd(report(fail=[28165], commit="abc1234+smoke"), ended=ended)["mechanical_outcome"] == "FAIL"
    assert rd(report(state="INCOMPLETE", missing=SEEDS[9:], commit="abc1234+smoke"),
              ended=ended)["mechanical_outcome"] == "INCOMPLETE"


def test_v6_a_pending_kill_and_resume_check_is_undecidable():
    pend = [{"check": "start 1 stopped by --stop-after 1 (exit 3)", "state": "PENDING",
             "detail": "start1.log has no 'start1 exit N' line yet"},
            {"check": "start 2 ended with exit 0", "state": "PASS", "detail": "start2 exit 0"}]
    x = rd(report(kr="PENDING", kr_checks=pend, commit="abc1234+smoke"))
    assert x["mechanical_outcome"] == "UNDECIDABLE" and x["kill_resume_pending"] == [
        "start 1 stopped by --stop-after 1 (exit 3): start1.log has no 'start1 exit N' line yet"]
    assert any(w.startswith("V6") and "start1 exit N" in w for w in x["undecidable_why"])
    fail = pend + [{"check": "one scripted resume only (no start k >= 3)", "state": "FAIL", "detail": "starts [1, 2, 3]"}]
    assert rd(report(kr="FAIL", kr_checks=fail, commit="abc1234+smoke"))["mechanical_outcome"] == "FAIL"   # V2
    assert rd(report(state="INCOMPLETE", missing=SEEDS[9:], kr="PENDING", kr_checks=pend,
                     commit="abc1234+smoke"))["mechanical_outcome"] == "INCOMPLETE"


PEND = [{"check": "start 1 stopped by --stop-after 1 (exit 3)", "state": "PENDING",
         "detail": "start1.log has no 'start1 exit N' line yet"}]
PEND_LINE = "start 1 stopped by --stop-after 1 (exit 3): start1.log has no 'start1 exit N' line yet"


def test_v7_failing_tour_with_a_pending_check_reads_fail():                                # addendum 3
    x = rd(report(kr="PENDING", kr_checks=PEND, fail=[28166], commit="abc1234+smoke"))
    assert x["mechanical_outcome"] == "FAIL" and x["undecidable_why"] == []
    assert x["kill_resume_pending"] == [PEND_LINE] and x["failing_trials"] == ["PR3/s28166"]
    assert any(n.startswith("V7") and "PR3/s28166" in n and "start1 exit N" in n for n in x["reading_notes"])


def test_v7_all_tours_passing_with_a_pending_check_stays_v6():
    x = rd(report(kr="PENDING", kr_checks=PEND, commit="abc1234+smoke"))
    assert x["mechanical_outcome"] == "UNDECIDABLE" and any(w.startswith("V6") for w in x["undecidable_why"])
    assert x["reading_notes"] == [] and x["kill_resume_pending"] == [PEND_LINE]


def test_v7_failing_tour_pending_and_disagree_is_v1_undecidable():
    x = rd(report(kr="PENDING", kr_checks=PEND, fail=[28166], commit="abc1234+smoke"), rej="DISAGREE")
    assert x["mechanical_outcome"] == "UNDECIDABLE" and any(w.startswith("V1") for w in x["undecidable_why"])
    assert x["reading_notes"] == []


def test_v7_failing_tour_pending_in_a_declared_run_reads_fail():
    ended = {"row": "P-219", "declared_utc": "2026-12-23T00:00:00Z"}
    x = rd(report(kr="PENDING", kr_checks=PEND, fail=[28166], commit="abc1234+smoke"), ended=ended)
    assert x["mechanical_outcome"] == "FAIL" and x["fields"]["15_run_ended_by"]["declaration_row"] == "P-219"
    assert x["kill_resume_pending"] == [PEND_LINE]
    x = rd(report(kr="PENDING", kr_checks=PEND, commit="abc1234+smoke"), ended=ended)      # nothing fails: V6
    assert x["mechanical_outcome"] == "UNDECIDABLE"


@linux
def test_v7_through_the_walk(env):
    put(env, kr="PENDING", kr_checks=PEND, fail=[28166])
    r = run(env)
    assert r.returncode == 10 and "mechanical PR3 reading: FAIL" in r.stdout and "V7" in r.stdout, r.stdout + r.stderr
    r = run(env, "--from", "derive", "--outcome", "FAIL")
    assert r.returncode == 10 and "STOP [commit]" in r.stdout


def test_v1_lists_the_tours_failing_under_both_scorers():                                 # second review, finding 6
    rj = {"status": "DISAGREE", "per_tour": {"s28165": {"verify_g4": False, "criteria_py": False, "d36_report": False},
                                             "s28166": {"verify_g4": True, "criteria_py": True, "d36_report": True}}}
    x = rd(report(fail=[28165], commit="abc1234+smoke"), rej="DISAGREE", rejudge=rj)
    assert x["mechanical_outcome"] == "UNDECIDABLE" and x["failing_under_both_scorers"] == ["s28165"]
    assert any("no way to PASS" in w for w in x["undecidable_why"])


def test_no_placeholder_rows_left():                                                        # finding 15, gap G-3
    for p in (SCRIPT, HERE / "post_pr3_lib.py"):
        assert "P-NEW" not in p.read_text(encoding="utf-8"), p
    assert "not decided by any row" not in SCRIPT.read_text(encoding="utf-8")              # gap G-4


# ---- review of the freeze fixes 2026-12-22, findings 13 and 14 -------------------------------------------------------
@linux
def test_postmerge_stops_when_freeze_groups_list_fails(env):
    assert run(env).returncode == 10
    (env["repo"] / "tools/freeze_groups.py").write_text("import sys\nsys.exit(3)\n")      # not a controller path
    r = run(env, "--from", "postmerge", "--outcome", "PASS")
    assert r.returncode == 1 and "freeze_groups.py list exit 3" in r.stderr, r.stdout + r.stderr
    assert "STOP [d3]" not in r.stdout


def test_commit_stop_names_rulings_v1_to_v7():
    src = (Path(__file__).with_name("post_pr3.sh")).read_text(encoding="utf-8")
    assert "the rulings V1-V7, R1-R7 and A1-A5" in src and "V1-V6" not in src


# ---- ruling V8 (PR3_CRASH_EXCEPTION_BEFORE_READING.md): tests added 2026-12-23 after PR3's start 2 was killed
# (00:57:19Z) and before any PR3 record was opened; rebuilt after the review's closure check (7e685880, N1): every
# ledger, record, STARTS line and start log comes from PR2's REAL committed files (v8_fixture.build), changed only where
# a three-start run differs, and section b and the kill-and-resume check are computed by D36 report.py and round2.py
# themselves. Cause files hold raw kernel lines only (v8_fixture.kern). Nothing under pilot_r3/ is read.
import copy  # noqa: E402
import re  # noqa: E402

sys.path.insert(0, str(HERE.parent / "experiments" / "D58_pr3_rca" / "tools"))
import v8 as V8  # noqa: E402
import v8_fixture as FX  # noqa: E402

V8_WAIVED = ["one scripted resume only (no start k >= 3)", "start 2 ended with exit 0"]
LAUNCH = "49cac47f" + "0" * 32
END3 = "2026-12-23T05:00:00Z"                      # the fabricated end of start 3 (start3.log time)


def _ts(s):
    import datetime as dt
    return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc).timestamp()


def _end(logs, when=END3):
    os.utime(logs / "start3.log", (_ts(when), _ts(when)))


@pytest.fixture(scope="module")
def honest(tmp_path_factory):
    """PR3's three-start run as the runner writes it (from PR2's files), with its real section b and check."""
    d = tmp_path_factory.mktemp("honest")
    FX.build(d, LAUNCH)
    _end(d / "logs")
    b, kr, items = FX.section_b(d)
    return {"dir": d, "logs": d / "logs", "b": b, "kr": kr, "items": items}


def v8_report(h, fail=(), d8="PASS", start1_exit=None, start2_exit=None, start3_exit="keep", bpp=1, int3=(),
              start4=False, heads=None, frozen=None, ledger=None, files=None):
    """The honest report with the named deviations applied to its real section b; round2 re-judges it."""
    b = copy.deepcopy(h["b"])
    fs = {f["file"]: f for f in b["logs"]["files"]}
    if start1_exit is not None:
        fs["start1.log"]["exit"] = None if start1_exit == "none" else start1_exit
    if start2_exit is not None:
        fs["start2.log"]["exit"] = start2_exit
    if start3_exit != "keep":
        fs["start3.log"]["exit"] = start3_exit
    fs["start2.log"]["interrupted"] = [FX.BPP] * bpp
    fs["start3.log"]["interrupted"] = list(int3)
    if start4:
        b["logs"]["files"].append({**copy.deepcopy(fs["start3.log"]), "file": "start4.log"})
        b["starts"].append({**copy.deepcopy(b["starts"][2]), "k": 4})
    for s in b["starts"]:
        if heads and s["k"] in heads:
            s["head"] = heads[s["k"]]
        if frozen and s["k"] in frozen:
            s["frozen_tree"] = frozen[s["k"]]
    if ledger is not None:
        b["ledger"] = ledger(b["ledger"])
    if files is not None:
        b["logs"]["files"] = [f for f in b["logs"]["files"] if f["file"] in files]
    kr = R2.kill_resume_check(b, h["items"], True)
    r = report(fail=fail, d8=d8, commit="L+smoke", kr=kr["overall"], kr_checks=kr["checks"])
    r["b_kill_resume"] = b
    return r


def v8_cause(base, doc=None, **kw):
    return FX.cause(base / "cause" / "PR3_V8_CAUSE.json", base / "causerepo", doc, **kw)


def v8_read(base, rep, c, h, ended=None, logs=None):
    return LIB.reading(rep, trials(), "AGREE", True, launch_commit="L", ended=ended,
                       v8_cause=None if c is None else str(c), logs=str(logs or h["logs"]),
                       git_repo=str(base / "causerepo"))


def test_v8_honest_three_start_run_from_pr2_files_reads_pass(tmp_path, honest):      # closure check N1
    b = honest["b"]
    led = {x["key"]: (x["start"], x["reconciled"]) for x in b["ledger"]}
    assert led["PR3/s28163"] == (2, True) and led["PR3/s28164"] == (2, False) and led["PR3/s28172"] == (3, False)
    assert [(s["k"], s["frozen_tree"]) for s in b["starts"]] == [(1, "clean"), (2, "clean"), (3, "clean")]
    kr = honest["kr"]
    assert kr["overall"] == "FAIL" and sorted(c["check"] for c in kr["checks"] if c["state"] == "FAIL") == V8_WAIVED
    rep = report(commit="L+smoke", kr=kr["overall"], kr_checks=kr["checks"])
    rep["b_kill_resume"] = b
    out = v8_read(tmp_path, rep, v8_cause(tmp_path), honest)
    assert out["mechanical_outcome"] == "PASS", (out["undecidable_why"], out["v8"])
    v = out["v8"]
    assert v["decision"] == "WAIVED" and v["waived"] == V8_WAIVED and v["pattern_fails"] == []
    assert out["fields"]["5_kill_resume_check"] == "FAIL"                       # the D36 report's own FAIL stays
    assert out["fields"]["5v8_kill_resume_after_v8"].startswith("D36 report: FAIL (unchanged); V8 WAIVED")
    assert v["cause_written_utc"] == "2026-12-23T02:00:00Z" and v["cause_commit_utc"] == "2026-12-23T02:05:00Z"
    assert v["start3_end_utc"] == END3 and v["cause_sha256"] == out["v8_cause_sha256"]
    assert "committed 2026-12-23T02:05:00Z, when the ledger had 4 line(s) (count only)" in v["text"]   # N5
    assert v["cause_classification"]["victim"]["size_mb"] == round(641234 / 1024, 1)


def test_v8_premise_the_runner_form_failed_under_the_old_w7(honest):
    """The closure check's N1: the runner's own ledger has s28163 from start 2, reconciled."""
    assert ("PR3/s28163", 2, True) in [(x["key"], x["start"], x["reconciled"]) for x in honest["b"]["ledger"]]
    assert V8.LEDGER_WANT["PR3/s28163"] == (2, True)


# ---- the cause, read from raw kernel lines (closure check N2-N4, N6) --------------------------------------------------
def _status(tmp_path, honest, doc=None, **kw):
    c = v8_cause(tmp_path, doc, **kw)
    return v8_read(tmp_path, v8_report(honest), c, honest)


@pytest.mark.parametrize("how,decision", [
    # N2: an honest log that the earlier tool refused for a formal reason
    ("anon-rss 330 MB, no process table", "WAIVED"),
    ("anon-rss 330 MB plus 400 MB in swap", "WAIVED"),
    ("our note says 'no segfault or traps: line at that time'", "WAIVED"),
    ("corrected time 76 s after the crash", "WAIVED"),
    ("saved with Windows line ends", "WAIVED"),
    ("byte-order mark", "WAIVED"),
    # N3: the raw lines decide, not typed fields
    ("raw line says 4.2 GB", "INTERNAL_V2"),
    ("1.2 GB anon + 0.4 GB swap (above 1.5 GB)", "INTERNAL_V2"),
    ("raw line names node", "CAUSE_NOT_CONFIRMED"),
    ("raw line from another hour", "CAUSE_NOT_CONFIRMED"),
    ("only raw line 'nothing relevant'", "CAUSE_NOT_CONFIRMED"),
    ("typed shares 60 and 86", "CAUSE_NOT_CONFIRMED"),
    ("typed shares 49 and 51", "CAUSE_NOT_CONFIRMED"),
    ("typed status", "CAUSE_NOT_CONFIRMED"),
    # N4: the process table decides the shares when it was logged; else the cited measurements
    ("process table: the victim held most", "CAUSE_NOT_CONFIRMED"),
    ("a python segfault line in the window", "INTERNAL_V2"),
    ("a segfault of another program in the window", "WAIVED"),
    ("a python segfault an hour earlier", "WAIVED"),
    ("6 minutes after the crash", "CAUSE_NOT_CONFIRMED"),
    # N6: a commit date set back by hand, before the file was written
    ("commit date before written_utc", "CAUSE_LATE"),
    # the first review's M3 cases
    ("event names PR2", "CAUSE_NOT_CONFIRMED"), ("no written_utc", "CAUSE_NOT_CONFIRMED"),
    ("written before the crash", "CAUSE_NOT_CONFIRMED"), ("duplicate key", "CAUSE_NOT_CONFIRMED"),
    ("no read_by", "CAUSE_NOT_CONFIRMED"), ("no clock correction", "CAUSE_NOT_CONFIRMED"),
    ("no file", "CAUSE_NOT_CONFIRMED"), ("not JSON", "CAUSE_NOT_CONFIRMED"), ("under pilot_r3", "CAUSE_NOT_CONFIRMED"),
])
def test_v8_cause_is_read_from_the_raw_kernel_lines(tmp_path, honest, how, decision):
    D, K = FX.cause_doc, FX.kern
    kw = {}
    if how == "anon-rss 330 MB, no process table":
        doc = D(K(anon_kb=330 * 1024, table=False))
    elif how == "anon-rss 330 MB plus 400 MB in swap":
        doc = D(K(anon_kb=330 * 1024, victim_swapents=400 * 256))
    elif how.startswith("our note"):
        doc = D(notes=["no segfault or traps: line at that time"])
    elif how == "corrected time 76 s after the crash":
        doc = D(K(t="00:37:35"))                                       # 00:37:35 + 21 min = 00:58:35Z
    elif how == "saved with Windows line ends":
        doc, kw = D(), {"crlf": True}
    elif how == "byte-order mark":
        doc, kw = None, {"raw": b"\xef\xbb\xbf" + json.dumps(D()).encode()}
    elif how == "raw line says 4.2 GB":
        doc = D(K(anon_kb=4200 * 1024))
    elif how.startswith("1.2 GB anon"):
        doc = D(K(anon_kb=1200 * 1024, victim_swapents=400 * 256))
    elif how == "raw line names node":
        doc = D(K(name="node"))
    elif how == "raw line from another hour":
        doc = D(K(t="23:36:01"))
    elif how.startswith("only raw line"):
        doc = D(["nothing relevant"])
    elif how.startswith("typed shares"):
        a, b = (60, 86) if "60" in how else (49, 51)
        doc = D(project_share_pct=a, other_projects_share_pct=b)
    elif how == "typed status":
        doc = D(status="external confirmed")
    elif how.startswith("process table: the victim"):
        doc = D(K(others=1, other_rss=1000))
    elif how == "a python segfault line in the window":
        doc = D(K(extra=["[Tue Dec 23 00:36:02 2026] python3[81234]: segfault at 0 ip 0000 sp 0000 error 4"]))
    elif how == "a segfault of another program in the window":
        doc = D(K(extra=["[Tue Dec 23 00:36:02 2026] node[5555]: segfault at 0 ip 0000 sp 0000 error 4"]))
    elif how == "a python segfault an hour earlier":
        doc = D(K(extra=["[Tue Dec 23 23:30:00 2026] python3[1]: segfault at 0 ip 0000 sp 0000 error 4"]))
    elif how == "6 minutes after the crash":
        doc = D(K(t="00:42:20"))
    elif how == "commit date before written_utc":
        doc, kw = D(), {"when": "2026-12-23T01:30:00Z"}
    elif how == "event names PR2":
        doc = D(event="PR2 start 2 killed 2026-12-23T00:57:19Z")
    elif how == "no written_utc":
        doc = D(drop=("written_utc",))
    elif how == "written before the crash":
        doc = D(written_utc="2026-12-23T00:50:00Z")
    elif how == "duplicate key":
        doc, kw = None, {"raw": json.dumps(D())[:-1] + ', "read_by": "someone else"}'}
    elif how == "no read_by":
        doc = D(read_by=" ")
    elif how == "no clock correction":
        doc = D()
        doc["kernel_log"]["clock_offset_s"] = None
    elif how == "no file":
        out = v8_read(tmp_path, v8_report(honest), tmp_path / "absent.json", honest)
        assert out["v8"]["decision"] == decision
        return
    elif how == "not JSON":
        doc, kw = None, {"raw": "{external confirmed"}
    else:
        c = FX.cause(tmp_path / "pilot_r3" / "c.json", tmp_path / "causerepo")
        assert v8_read(tmp_path, v8_report(honest), c, honest)["v8"]["decision"] == decision
        return
    out = _status(tmp_path, honest, doc, **kw)
    v = out["v8"]
    assert v["decision"] == decision, (how, v["cause_reason"], v["cause_late"])
    want = {"WAIVED": "PASS", "INTERNAL_V2": "FAIL", "CAUSE_NOT_CONFIRMED": "UNDECIDABLE", "CAUSE_LATE": "UNDECIDABLE"}
    assert out["mechanical_outcome"] == want[decision]
    assert out["fields"]["5_kill_resume_check"] == "FAIL"
    if decision == "CAUSE_NOT_CONFIRMED":
        assert any(w.startswith("V8: cause not confirmed") for w in out["undecidable_why"])
    if how == "anon-rss 330 MB plus 400 MB in swap":
        assert v["cause_classification"]["victim"]["size_mb"] == 730.0
        assert v["cause_classification"]["shares"]["source"].startswith("the kernel's process table")
    if how == "anon-rss 330 MB, no process table":
        assert "main session measurements before the crash" in v["cause_classification"]["shares"]["source"]


@pytest.mark.parametrize("how", ["written after start 3 ended", "committed after start 3 ended",
                                 "changed after its commit", "not committed"])
def test_v8_cause_settled_after_start3_ended_is_undecidable_never_pass(tmp_path, honest, how):
    if how == "written after start 3 ended":
        c = v8_cause(tmp_path, FX.cause_doc(written_utc="2026-12-23T05:30:00Z"), when="2026-12-23T05:35:00Z")
    elif how == "committed after start 3 ended":
        c = v8_cause(tmp_path, when="2026-12-23T06:00:00Z")
    elif how == "changed after its commit":
        c = v8_cause(tmp_path)
        c.write_text(json.dumps(FX.cause_doc(notes=["edited"])))
    else:
        c = v8_cause(tmp_path, commit=False)
    out = v8_read(tmp_path, v8_report(honest), c, honest)
    assert out["mechanical_outcome"] == "UNDECIDABLE" and out["v8"]["decision"] == "CAUSE_LATE", out["v8"]
    assert any(w.startswith("V8: cause settled after start 3 ended") for w in out["undecidable_why"])


def _drop(key):
    return lambda led: [x for x in led if x["key"] != key]


def _set(key, start, rec=False):
    return lambda led: [dict(x, start=start, reconciled=rec) if x["key"] == key else x for x in led]


@pytest.mark.parametrize("kw,why", [
    ({"start4": True}, "W2"),
    ({"bpp": 0}, "W3"), ({"bpp": 2}, "W3: 2 INTERRUPTED lines"),
    ({"start2_exit": 1}, "W3: start 2 exit 1"), ({"start2_exit": 0}, "W1"),
    ({"start1_exit": 0}, "W1"), ({"start1_exit": "none"}, "W1"),
    ({"start3_exit": 3}, "W4: start 3 exit 3"),
    ({"start3_exit": None}, "W4: start 3 has no exit line"),
    ({"int3": ["INTERRUPTED after 9 s: x"]}, "W4: start 3 has INTERRUPTED"),
    ({"heads": {3: "f" * 40}}, "W6: start 3 ran at"),                       # M1: start 3 at another commit
    ({"frozen": {3: "dirty"}}, "W6: start 3 frozen tree"),                 # M1: frozen paths changed
    ({"frozen": {2: "not read (check_git off)"}}, "W6: start 2 frozen tree"),
    ({"ledger": _set("PR3/s28164", 3)}, "W7"),                             # M2: s28164 re-run by start 3
    ({"ledger": _set("PR3/s28165", 2)}, "W7"),                             # M2: s28165 from start 2
    ({"ledger": _set("PR3/s28163", 1)}, "W7"),                             # the earlier (wrong) expectation
    ({"ledger": _set("PR3/s28163", 2, False)}, "W7"),                      # not reconciled: written again
    ({"ledger": lambda led: led + [{"start": 3, "key": "PR3/s28163", "reconciled": False, "sha256": "x"}]}, "W7"),
    ({"ledger": _drop("PR3/s28172")}, "W7"),
    ({"fail": (28166,)}, "W5"), ({"fail": (28165,)}, "W5"), ({"d8": "FAIL"}, "W5"),
    ({"files": ["start1.log", "start2.log"]}, "W2"),
])
def test_v8_any_deviation_keeps_fail_even_with_a_confirmed_cause(tmp_path, honest, kw, why):
    out = v8_read(tmp_path, v8_report(honest, **kw), v8_cause(tmp_path), honest)
    assert out["mechanical_outcome"] != "PASS", (kw, out["v8"])
    assert out["v8"]["decision"] == "NOT_APPLICABLE" and any(p.startswith(why) for p in out["v8"]["pattern_fails"]), \
        out["v8"]["pattern_fails"]
    if kw.get("start3_exit", 0) is None:
        assert "V8 does not cover this; back to the user" in out["v8"]["text"]


@pytest.mark.parametrize("how,why", [
    ("two exit lines in start3.log", "W4: exit lines per start log"),
    ("start4.log on disk", "W2"),
    ("no HEAD_at_launch.txt", "W6: no single launch commit"),
    ("launch commit differs", "W6: start 3 ran at"),
])
def test_v8_the_start_logs_are_checked_as_well_as_the_report(tmp_path, honest, how, why):
    logs = tmp_path / "logs"
    shutil.copytree(honest["logs"], logs)
    if how == "two exit lines in start3.log":
        with open(logs / "start3.log", "a") as fh:
            fh.write("start3 exit 0\n")
    elif how == "start4.log on disk":
        (logs / "start4.log").write_text("start4 exit 0\n")
    elif how == "no HEAD_at_launch.txt":
        (logs / "HEAD_at_launch.txt").unlink()
    else:
        (logs / "HEAD_at_launch.txt").write_text("head " + "b" * 40 + "\n")
    _end(logs)
    out = v8_read(tmp_path, v8_report(honest), v8_cause(tmp_path), honest, logs=logs)
    assert out["mechanical_outcome"] != "PASS" and out["v8"]["decision"] == "NOT_APPLICABLE"
    assert any(p.startswith(why) for p in out["v8"]["pattern_fails"]), out["v8"]["pattern_fails"]


@pytest.mark.parametrize("kw", [{"fail": (28166,)}, {"start4": True}, {"start2_exit": 1}])
def test_v8_no_cause_with_another_deviation_is_fail_not_undecidable(tmp_path, honest, kw):
    out = v8_read(tmp_path, v8_report(honest, **kw), None, honest)
    assert out["mechanical_outcome"] == "FAIL" and out["v8"]["decision"] == "NOT_APPLICABLE"


def test_v8_never_turns_a_kill_resume_pass_or_pending_into_anything_else(tmp_path, honest):
    c = v8_cause(tmp_path)
    out = v8_read(tmp_path, report(commit="L+smoke"), c, honest)           # kr PASS: V8 not consulted
    assert out["mechanical_outcome"] == "PASS" and out["v8"] is None
    rep = report(commit="L+smoke", kr="PENDING", kr_checks=[{"check": V8_WAIVED[0], "state": "PENDING", "detail": ""}])
    out = v8_read(tmp_path, rep, c, honest)
    assert out["mechanical_outcome"] == "UNDECIDABLE" and out["v8"] is None


def test_v8_tampered_check_names_or_extra_fail_items_are_not_waived(tmp_path, honest):
    c = v8_cause(tmp_path)
    rep = v8_report(honest)
    rep["h_round2"]["kill_resume_check"]["checks"].append({"check": "ledger SHA equals the reconciled SHA",
                                                          "state": "FAIL", "detail": "x"})
    assert v8_read(tmp_path, rep, c, honest)["mechanical_outcome"] == "FAIL"
    rep = v8_report(honest)
    for x in rep["h_round2"]["kill_resume_check"]["checks"]:
        if x["check"] == V8_WAIVED[1]:
            x["check"] = "start 2 ended with exit 0 (or 3)"
    assert v8_read(tmp_path, rep, c, honest)["mechanical_outcome"] == "FAIL"


def test_v8_internal_cause_v2_applies_fail(tmp_path, honest):
    out = _status(tmp_path, honest, FX.cause_doc(FX.kern(anon_kb=4200 * 1024)))
    assert out["mechanical_outcome"] == "FAIL" and out["v8"]["decision"] == "INTERNAL_V2"
    assert any("V2 applies" in n for n in out["reading_notes"])


def test_v8_declared_run_still_never_reads_pass(tmp_path, honest):
    c = v8_cause(tmp_path)
    out = v8_read(tmp_path, v8_report(honest), c, honest, ended={"row": "P-219", "declared_utc": "x"})
    assert out["mechanical_outcome"] == "UNDECIDABLE" and any(w.startswith("V5") for w in out["undecidable_why"])
    out = v8_read(tmp_path, v8_report(honest, start3_exit=None), c, honest,      # review H2: a dead start 3
                  ended={"row": "P-221", "declared_utc": "x", "pilot_done_present": True, "dead_start": 3})
    assert out["mechanical_outcome"] != "PASS"
    assert any("V8 does not cover this; back to the user" in n for n in out["reading_notes"])


# ---- the operator's commands: write-cause and check-cause (closure check, change 2) ----------------------------------
def _v8py(*args):
    return subprocess.run([sys.executable, "-B", str(HERE.parent / "experiments/D58_pr3_rca/tools/v8.py"), *args],
                          capture_output=True, text=True, timeout=60)


@pytest.mark.parametrize("lines,rc,word", [
    (FX.kern(), 0, "external confirmed"), (FX.kern(anon_kb=330 * 1024, table=False), 0, "external confirmed"),
    (FX.kern(name="node"), 1, "unconfirmed"), (["nothing relevant"], 1, "unconfirmed"),
    (FX.kern(anon_kb=4200 * 1024), 2, "internal"),
])
def test_v8_write_cause_then_check_cause(tmp_path, lines, rc, word):
    raw = tmp_path / "kern_lines.txt"
    raw.write_bytes(("\r\n".join(lines) + "\r\n").encode())                  # Windows line ends accepted
    led = tmp_path / "LEDGER.txt"
    led.write_text('{"x": 1}\n{"x": 2}\n{"x": 3}\n')
    out = tmp_path / "PR3_V8_CAUSE.json"
    r = _v8py("write-cause", "--lines", str(raw), "--clock-offset-s", "-1260", "--clock-basis", "a kmsg mark",
              "--source", "dmesg -T", "--command", "sudo dmesg -T", "--read-by", "the user", "--ledger", str(led),
              "--out", str(out))
    assert r.returncode == rc and f"{word}:" in r.stdout, r.stdout + r.stderr
    d = json.loads(out.read_text(encoding="utf-8"))
    assert d["ledger_lines_when_written"] == 3 and d["kernel_log"]["lines"] == lines
    assert re.fullmatch(V8.TIME_RE, d["written_utc"]) and b"\r" not in out.read_bytes()
    r2 = _v8py("check-cause", str(out))
    assert r2.returncode == rc and r2.stdout.strip().splitlines()[-1].startswith(word)
    r3 = _v8py("write-cause", "--lines", str(raw), "--clock-offset-s", "0", "--clock-basis", "x", "--source", "x",
               "--command", "x", "--read-by", "x", "--out", str(out))
    assert r3.returncode == 2 and "never overwritten" in r3.stderr
    bad = tmp_path / "pilot_r3" / "c.json"
    r4 = _v8py("write-cause", "--lines", str(raw), "--clock-offset-s", "0", "--clock-basis", "x", "--source", "x",
               "--command", "x", "--read-by", "x", "--out", str(bad))
    assert r4.returncode == 2 and not bad.exists()


def test_v8_check_cause_refuses_typed_fields_and_uses_nothing_from_pr3(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps(FX.cause_doc(status="external confirmed")))
    r = _v8py("check-cause", str(p))
    assert r.returncode == 3 and "unknown keys ['status']" in r.stdout
    src = (HERE.parent / "experiments/D58_pr3_rca/tools/v8.py").read_text(encoding="utf-8")
    body = src[src.index("def check_cause"):src.index("def write_cause")]
    assert "pilot_r3" not in body and "logs" not in body


def test_v8_docs_carry_the_review_fixes():
    root = HERE.parent
    rb = (root / "docs" / "G4_AFTER_PR3_RUNBOOK.md").read_text(encoding="utf-8")
    assert "compute_cap_projection.py --pilot PR3 --repo /mnt/c/dev/Rubiknetic" in rb
    assert "1b. **Start 3 died without its exit line**" in rb and "V8 does not cover it, it never reads PASS" in rb
    assert "D58_RUN_ENDED=/mnt/c/dev/Rubiknetic/experiments/D36_pilot_report/results/pr3_run_ended.json" in rb   # N7
    assert "as early as possible" in rb and "v8.py check-cause" in rb and "v8.py write-cause" in rb
    assert "sudo dmesg -T" in rb and "/dev/kmsg" in rb
    rows = (root / "docs" / "ROWS_AFTER_PR3_DRAFT.md").read_text(encoding="utf-8")
    assert "You wrote down that a manual resume can never pass." in rows and "`INTERPRETATION`" in rows
    src = SCRIPT.read_text(encoding="utf-8")
    assert "The one exception is" in src and "start3 exit 0, STARTS 3 lines" in src


# ---- the walk: PILOT_DONE is no proof of the end (ruling V8) ------------------------------------------------------
def _walk_run(env, start3=None):
    """The honest three-start run in the walk's repository (from PR2's files); writes its real report as the fake."""
    dest = env["repo"] / PILOT
    FX.build(dest, env["head"], trials=False)
    if start3 is not None:
        (dest / "logs" / "start3.log").write_text(start3)
    _end(dest / "logs")
    b, kr, _ = FX.section_b(dest, trials=dest / "trials.json")
    r = report(commit=env["head"] + "+smoke", kr=kr["overall"], kr_checks=kr["checks"])
    r["b_kill_resume"] = b
    env["fake"].write_text(json.dumps(r))
    return r


def _walk_cause(env, **kw):
    return FX.cause(Path(env["env"]["PP_V8_CAUSE"]), env["repo"], **kw)


def _proc(env, pid, cmd, ppid=1, cwd=False):
    d = env["tmp"] / "proc" / str(pid)
    d.mkdir()
    (d / "cmdline").write_bytes(b"\0".join(x.encode() for x in cmd.split()) + b"\0")
    (d / "stat").write_text(f"{pid} (x) S {ppid} {pid} {pid} 0\n")
    if cwd:
        (d / "cwd").symlink_to(env["repo"])


@linux
def test_v8_walk_refuses_while_start3_runs_although_pilot_done_exists(env):
    _walk_run(env, start3="start 3: commit x+smoke; 8 of 10 trials to run\n")
    r = run(env)
    assert r.returncode == 2 and "PILOT_DONE exists but PR3 has not ended" in r.stderr
    assert "start3.log has no 'start3 exit N' line" in r.stderr and "list F step 1b" in r.stderr
    assert not (env["repo"] / D36 / "results" / "pr3_pilot_final.json").exists()


@linux
@pytest.mark.parametrize("cmd,ppid,cwd,what", [
    ("bash experiments/E9_scored_g4/pilot_r3/run_pilot.sh", 1, False, "a PR3 runner"),
    ("python -u experiments/E9_scored_g4/run.py smoke --trials experiments/E9_scored_g4/pilot_r3/trials.json", 1,
     False, "a PR3 runner"),
    ("python -c from multiprocessing.spawn import spawn_main", 1, True, "leftover of a hard stop"),
    ("python -c from multiprocessing.resource_tracker import main;main(8)", 777, True, "leftover of a hard stop"),
])
def test_v8_walk_refuses_with_a_live_runner_or_orphan_worker(env, cmd, ppid, cwd, what):
    _walk_run(env)
    _proc(env, 4242, cmd, ppid, cwd)
    r = run(env)
    assert r.returncode == 2 and "runner processes are alive" in r.stderr and "4242" in r.stderr and what in r.stderr


@linux
def test_v8_walk_a_viewer_of_trials_json_is_not_a_runner(env):
    _walk_run(env)
    _proc(env, 4243, "less experiments/E9_scored_g4/pilot_r3/trials.json")
    _proc(env, 4244, "python -c from multiprocessing.spawn import spawn_main", 777, False)
    r = run(env)
    assert "runner processes are alive" not in r.stderr and r.returncode == 10, r.stdout + r.stderr


@linux
@pytest.mark.parametrize("how,msg", [("start3.log absent, STARTS.txt 3 lines", "a start log is missing"),
                                     ("two exit lines", "2 'start3 exit N' lines")])
def test_v8_walk_refuses_inconsistent_start_logs(env, how, msg):
    _walk_run(env)
    logs = env["repo"] / PILOT / "logs"
    if how.startswith("start3.log absent"):
        (logs / "start3.log").unlink()
    else:
        with open(logs / "start3.log", "a") as fh:
            fh.write("start3 exit 0\n")
    r = run(env)
    assert r.returncode == 2 and msg in r.stderr, r.stderr


@linux
def test_v8_walk_honest_run_reads_pass_only_with_the_confirmed_cause(env):              # closure check N1, walk
    _walk_run(env)
    r = run(env)
    assert r.returncode == 10 and "mechanical PR3 reading: UNDECIDABLE" in r.stdout, r.stdout + r.stderr
    assert "D36 kill-and-resume check: FAIL" in r.stdout and "V8 decision: CAUSE_NOT_CONFIRMED" in r.stdout
    _walk_cause(env)
    r = run(env, "--name", "pr3_pilot_final_v8")
    assert r.returncode == 10 and "mechanical PR3 reading: PASS" in r.stdout, r.stdout + r.stderr
    assert "D36 kill-and-resume check: FAIL (the D36 report, unchanged)" in r.stdout and "V8 decision: WAIVED" in r.stdout
    assert "RULING V8: this PASS rests on an exception decided after launch" in r.stdout
    c = check(env, "pr3_pilot_final_v8")
    assert c["fields"]["5_kill_resume_check"] == "FAIL" and c["v8"]["decision"] == "WAIVED"


@linux
@pytest.mark.parametrize("change", ["edited", "deleted", "re-committed changed", "repeat reading step"])
def test_v8_walk_stops_when_the_cause_file_changes_after_the_reading(env, change):     # review H1
    _walk_run(env)
    p = _walk_cause(env)
    nm = ("--name", "pr3_pilot_final_v8")
    r = run(env, *nm)
    assert r.returncode == 10 and "mechanical PR3 reading: PASS" in r.stdout, r.stdout + r.stderr
    r = run(env, *nm, "--from", "derive", "--outcome", "PASS")
    assert "matches its inputs" in r.stdout and "no longer matches" not in r.stderr, r.stdout + r.stderr
    assert "RULING V8" in r.stdout
    if change == "edited":
        p.write_text(json.dumps(FX.cause_doc(FX.kern(name="node"))))
    elif change == "deleted":
        p.unlink()
    else:
        _walk_cause(env, doc=FX.cause_doc(notes=["recommitted"]), when="2026-12-23T03:00:00Z")
    args = nm if change == "repeat reading step" else (*nm, "--from", "derive", "--outcome", "PASS")
    r = run(env, *args)
    assert r.returncode == 2 and "no longer matches its inputs" in r.stderr, r.stdout + r.stderr
    assert "STOP [" not in r.stdout


@linux
def test_v8_walk_dead_start3_has_a_documented_route_never_pass(env):                     # review H2
    _walk_run(env, start3="start 3: commit x+smoke; 8 of 10 trials to run\n")
    _walk_cause(env)
    r = run(env)
    assert r.returncode == 2 and "list F step 1b" in r.stderr and "--declare-ended" in r.stderr
    _proc(env, 4245, "bash experiments/E9_scored_g4/pilot_r3/run_pilot.sh")
    r = run(env, "--declare-ended", "P-221")
    assert r.returncode == 2 and "runner processes are alive" in r.stderr
    shutil.rmtree(env["tmp"] / "proc" / "4245")
    r = run(env, "--declare-ended", "P-221")
    assert r.returncode == 0 and "V8 does not cover this" in r.stdout, r.stdout + r.stderr
    d = json.loads((env["repo"] / D36 / "results" / "pr3_run_ended.json").read_text())
    assert d["pilot_done_present"] is True and d["dead_start"] == 3
    r = run(env, "--run-ended")
    assert r.returncode == 10 and "STOP [reading]" in r.stdout, r.stdout + r.stderr
    c = check(env)
    assert c["mechanical_outcome"] != "PASS" and c["fields"]["15_run_ended_by"]["dead_start"] == 3
    assert any("V8 does not cover this; back to the user" in n for n in c["reading_notes"])
    (env["repo"] / PILOT / "logs" / "start3.log").write_text("start3 exit 0\n")
    assert run(env, "--run-ended", "--name", "x2").returncode == 2


# ---- the worker-size rule (coordinator, 2026-12-23, fixed before anyone read kern.log for the crash time) -------------
# FACT (main session, 04:25:54Z, /proc status of start 3's tour worker): python, VmSize 1,127,680 kB, RssAnon 603,308 kB,
# oom_score_adj 0; a helper of the other project killed later: total-vm 128,788 kB, anon-rss 420 kB, oom_score_adj 1000.
HELPER = dict(name="python", total_vm=128788, anon_kb=420, adj=1000, pid=99001)


@pytest.mark.parametrize("how,status,word", [
    ("only a helper killed", "unconfirmed", "only helper-size processes killed"),
    ("python with total-vm 800,000 kB", "unconfirmed", "only helper-size processes killed"),
    ("worker size but oom_score_adj 1000", "unconfirmed", "no python kill of PR3's worker size"),
    ("python with total-vm 1.6 GB, anon 0.6 GB", "unconfirmed", "no python kill of PR3's worker size"),
    ("no kill at all in the window", "unconfirmed", "no process killed for lack of memory"),
    ("oom_score_adj not printed", "external confirmed", "oom_score_adj None"),
    ("the measured worker", "external confirmed", "total-vm 1127680 kB"),
    ("a helper, then the worker", "external confirmed", "total-vm 1127680 kB"),
    ("two worker-size lines", "external confirmed", "2 matching lines, the one nearest before the crash used"),
    ("worker size above 1.5 GB", "internal", "> 1536 MB"),
])
def test_v8_worker_size_rule(how, status, word):
    K = FX.kern
    lines = {
        "only a helper killed": K(**HELPER),
        "python with total-vm 800,000 kB": K(total_vm=800_000, anon_kb=500_000),
        "worker size but oom_score_adj 1000": K(adj=1000),
        "python with total-vm 1.6 GB, anon 0.6 GB": K(total_vm=1_600_000),
        "no kill at all in the window": K(t="23:00:00"),
        "oom_score_adj not printed": K(adj=None),
        "the measured worker": K(total_vm=1_127_680, anon_kb=603_308),
        "a helper, then the worker": K(t="00:35:00", **HELPER) + K(total_vm=1_127_680, anon_kb=603_308),
        "two worker-size lines": K(t="00:34:00", pid=81001) + K(t="00:37:00", pid=81002),
        "worker size above 1.5 GB": K(anon_kb=1_700_000),
    }[how]
    c = V8.classify(FX.cause_doc(lines))
    assert c["status"] == status and word in c["reason"], c["reason"]
    if how == "two worker-size lines":
        assert c["victim"]["pid"] == "81001" and c["victim"]["time_utc"] == "2026-12-23T00:55:00Z"
        assert len(c["matching_kills"]) == 2
    if how == "a helper, then the worker":
        assert c["victim"]["pid"] == "81234" and len(c["kills"]) == 2


def test_v8_helper_only_reads_cause_not_confirmed_never_pass(tmp_path, honest):
    out = _status(tmp_path, honest, FX.cause_doc(FX.kern(**HELPER)))
    assert out["mechanical_outcome"] == "UNDECIDABLE" and out["v8"]["decision"] == "CAUSE_NOT_CONFIRMED"
    assert "only helper-size processes killed" in out["v8"]["text"]


# ---- write-cause --kern-log: a copy of /var/log/kern.log; only the window's events are copied ----------------------
def _kern_log(prefix):
    """A kern.log with unrelated lines around one PR3 worker kill at 19:57:02 local (-05:00) = 00:57:02Z."""
    def ln(t, text):
        return f"{prefix(t)} myhost kernel: {text}"
    tab = ["[  pid  ]   uid  tgid total_vm      rss rss_anon rss_file rss_shmem pgtables_bytes swapents oom_score_adj "
           "name"] + [f"[  {70000 + i}]  1000 {70000 + i} 750000 250000 249900 100 0 1835008 2000 1000 python"
                      for i in range(20)] + ["[  81234]  1000 81234 281920 150827 150727 100 0 1835008 0 0 python3"]
    out = [ln("18:00:00", "usb 1-1: new device serial SECRET-SERIAL-123"),
           ln("19:56:00", "wlan0: associated with HomeNetwork-XYZ"),
           ln("19:57:01", "python invoked oom-killer: gfp_mask=0x140cca, order=0, oom_score_adj=1000"),
           ln("19:57:01", "Mem-Info:")] + [ln("19:57:01", x) for x in tab] + [
           ln("19:57:02", "oom-kill:constraint=CONSTRAINT_NONE,task=python3,pid=81234,uid=1000"),
           ln("19:57:02", "Out of memory: Killed process 81234 (python3) total-vm:1127680kB, anon-rss:603308kB, "
                          "file-rss:0kB, shmem-rss:0kB, UID:1000 pgtables:1800kB oom_score_adj:0"),
           ln("19:57:03", "oom_reaper: reaped process 81234 (python3), now anon-rss:0kB"),
           ln("19:58:00", "eth0: link up, user abdul-laptop"),
           ln("21:00:00", "python invoked oom-killer: gfp_mask=0x140cca"),
           ln("21:00:00", "Out of memory: Killed process 99001 (python) total-vm:128788kB, anon-rss:420kB, "
                          "oom_score_adj:1000")]
    return "\r\n".join(out) + "\r\n"                                         # Windows line ends accepted


@pytest.mark.parametrize("fmt", ["iso", "classic"])
def test_v8_write_cause_from_a_kern_log_copies_only_the_window_event(tmp_path, fmt):
    pre = ((lambda t: f"2026-12-22T{t}.123456-05:00") if fmt == "iso" else (lambda t: f"Dec 22 {t}"))
    src = tmp_path / "kern.log"
    src.write_bytes(_kern_log(pre).encode())
    out = tmp_path / "PR3_V8_CAUSE.json"
    args = ["write-cause", "--kern-log", str(src), "--command", "sudo cp /var/log/kern.log", "--read-by", "the user",
            "--out", str(out)]
    if fmt == "classic":
        r = _v8py(*args)
        assert r.returncode == 2 and "--local-offset" in r.stderr and not out.exists()
        args += ["--local-offset", "-05:00"]
    r = _v8py(*args)
    assert r.returncode == 0 and "external confirmed:" in r.stdout, r.stdout + r.stderr
    d = json.loads(out.read_text(encoding="utf-8"))
    lines = d["kernel_log"]["lines"]
    text = json.dumps(d)
    for gone in ("SECRET-SERIAL", "HomeNetwork", "abdul-laptop", "myhost", "oom_reaper", "99001", "21:00:00"):
        assert gone not in text, gone
    assert len(lines) == 2 + 22 + 2 and all("<host> kernel:" in x for x in lines)
    assert d["kernel_log"]["clock_offset_s"] == (0 if fmt == "iso" else -18000)
    assert d["kernel_log"]["source"].startswith("a copy of /var/log/kern.log")
    c = V8.classify(d)
    assert c["victim"]["time_utc"] == "2026-12-23T00:57:02Z" and c["victim"]["total_vm_kb"] == 1127680
    assert c["shares"]["source"].startswith("the kernel's process table")


def test_v8_iso_and_classic_prefixes_parse():
    assert V8.line_time("2026-12-22T19:57:02.123456-05:00 h kernel: x").isoformat() == "2026-12-23T00:57:02"
    assert V8.line_time("2026-12-23T00:57:02Z h kernel: x").isoformat() == "2026-12-23T00:57:02"
    assert V8.line_time("Dec 22 19:57:02 h kernel: x").isoformat() == "2026-12-22T19:57:02"
    assert V8.line_time("[Mon Dec 22 19:36:01 2026] x").isoformat() == "2026-12-22T19:36:01"


# ---- closure check 2 (f2db81b4): B1 line numbers, B2 crash lines of other processes, B4 the prefix's own offset ----
def test_v8_b1_grep_n_prefix_is_read_and_an_unreadable_time_refused():
    lines = [f"{i + 100}:{x}" for i, x in enumerate(FX.kern())]
    c = V8.classify(FX.cause_doc(lines))
    assert c["status"] == "external confirmed", c["reason"]
    c = V8.classify(FX.cause_doc(FX.kern() + ["kern.log: python3[81234]: segfault at 0 ip 0 sp 0 error 4"]))
    assert c["status"] == "unconfirmed" and "without a readable time" in c["reason"]


@pytest.mark.parametrize("extra,status,word", [
    ("[Tue Dec 23 00:36:02 2026] python3[81234]: segfault at 0 ip 0 sp 0 error 4", "internal", "worker size"),
    ("[Tue Dec 23 00:36:02 2026] python3[70001]: segfault at 0 ip 0 sp 0 error 4", "unconfirmed",
     "not tied to a process of PR3's worker size"),
    ("[Tue Dec 23 00:36:02 2026] python[5555]: segfault at 0 ip 0 sp 0 error 4", "unconfirmed", "printed, not decisive"),
])
def test_v8_b2_a_crash_line_decides_only_for_a_worker_size_process(extra, status, word):
    c = V8.classify(FX.cause_doc(FX.kern(extra=[extra])))
    assert c["status"] == status and word in c["reason"], c["reason"]


def test_v8_b2_a_large_python_of_another_program_is_listed_not_internal():
    lines = FX.kern(t="00:35:00", pid=70500, anon_kb=5_000_000, total_vm=5_600_000) + FX.kern()
    c = V8.classify(FX.cause_doc(lines))
    assert c["status"] == "external confirmed" and len(c["kills"]) == 2 and c["victim"]["pid"] == "81234"


def test_v8_identity_wording_and_own_memory_from_the_table():
    c = V8.classify(FX.cause_doc(FX.kern(victim_swapents=1000)))
    assert c["status"] == "external confirmed"
    for w in ("a python process of the worker's size was killed for lack of memory at the time of the crash",
              "That it was PR3's worker is an inference from name, size and time", "622 MB",
              "next largest python process has"):
        assert w in c["reason"], w
    assert c["shares"]["own_basis"] == "rss_anon + swapents"
    c = V8.classify(FX.cause_doc(FX.kern(table=False)))
    assert "No process table was logged with that kill, so the doubt is larger" in c["reason"]


def test_v8_b4_kern_log_with_minus_eight_hours_needs_no_correction(tmp_path):
    src = tmp_path / "kern.log"
    src.write_bytes(_kern_log(lambda t: f"2026-12-22T{t}.642138-08:00").encode())   # 19:57 at -08:00 = 03:57Z
    out = tmp_path / "c.json"
    r = _v8py("write-cause", "--kern-log", str(src), "--command", "cp", "--read-by", "u", "--out", str(out))
    assert r.returncode == 1 and "no process killed for lack of memory" in r.stdout, r.stdout + r.stderr
    assert json.loads(out.read_text(encoding="utf-8"))["kernel_log"]["lines"] == []
    src.write_bytes(_kern_log(lambda t: f"2026-12-22T{int(t[:2]) - 3:02d}{t[2:]}.642138-08:00").encode())
    out2 = tmp_path / "c2.json"
    r = _v8py("write-cause", "--kern-log", str(src), "--command", "cp", "--read-by", "u", "--out", str(out2))
    assert r.returncode == 0 and "external confirmed" in r.stdout, r.stdout + r.stderr
    d = json.loads(out2.read_text(encoding="utf-8"))
    assert d["kernel_log"]["clock_offset_s"] == 0 and "SECRET-SERIAL" not in json.dumps(d)
    assert V8.classify(d)["victim"]["time_utc"] == "2026-12-23T00:57:02Z"


# ---- review of the crash rules (f5c458b5), finding 1: WSL's CaptureCrash form (run 2026-12-23: passed) ---------------
def test_v8_capturecrash_line_is_printed_and_never_confirms():
    cc = ("[Tue Dec 23 00:36:02 2026] WSL (7045 - CaptureCrash): Capturing crash for pid: 3002866, executable: "
          "!usr!bin!python3.12, signal: 11")
    c = V8.classify(FX.cause_doc(FX.kern(extra=[cc])))
    assert c["status"] == "unconfirmed" and "not tied to a process of PR3's worker size" in c["reason"], c["reason"]
    assert c["python_crash_lines"] == [cc]
    assert V8.classify(FX.cause_doc(FX.kern()))["status"] == "external confirmed"


# ---- closure check of the crash rules (b2bab665), item 3: the reason names the log searched (written 2026-12-23 while
# PR3's start 3 ran, before any PR3 record was opened) --------------------------------------------------------------------
def test_v8_reason_names_the_log_searched_and_kern_log_alone_claims_no_absence():
    def reason(src):
        d = FX.cause_doc()
        d["kernel_log"]["source"] = src
        c = V8.classify(d)
        assert c["status"] == "external confirmed"                     # the reading itself does not change
        return c["reason"]
    r = reason("a copy of /var/log/kern.log: only the window's out-of-memory events")
    assert "searched: a copy of /var/log/kern.log" in r and "kern.log never holds WSL's CaptureCrash lines" in r
    assert "no python crash line;" not in r
    for src in ("dmesg -T", "a copy of /var/log/syslog"):
        r = reason(src)
        assert f"searched: {src}" in r and "never holds" not in r
