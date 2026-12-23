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
             PP_PROC=str(tmp_path / "proc"))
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
                                             "declared_utc": "2026-12-23T00:00:00Z"}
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
# (00:57:19Z) and before any PR3 record was opened. Fabricated reports and folders only. The kill-and-resume section is
# the REAL round2.kill_resume_check on a synthetic section b; tools/v8.py is the one implementation.
V8_WAIVED = ["one scripted resume only (no start k >= 3)", "start 2 ended with exit 0"]
BPP = "INTERRUPTED after 17170 s: BrokenProcessPool: A process in the process pool was terminated abruptly"


def v8_report(start1_exit=3, start2_exit=3, start3_exit=0, start4=False, bpp=True, fail=(), d8="PASS", commit=None,
              files=None):
    """The V8 case: start 1 planned stop, start 2 killed (exit 3, BrokenProcessPool), start 3 the one resume."""
    ks = [1, 2, 3] + ([4] if start4 else [])
    lf = files if files is not None else (
        [{"file": "start1.log", "exit": start1_exit, "records": [], "interrupted": ["INTERRUPTED stop-after 1"]},
         {"file": "start2.log", "exit": start2_exit, "records": [], "interrupted": [BPP] if bpp else []},
         {"file": "start3.log", "exit": start3_exit, "records": [], "interrupted": []}]
        + ([{"file": "start4.log", "exit": 0, "records": [], "interrupted": []}] if start4 else []))
    starts = [{"k": 1}, {"k": 2, "reconciled": [{"key": KEY1}]}] + [{"k": k} for k in ks[2:]]
    b = {"applicable": True, "starts": starts, "logs": {"files": lf},
         "interrupted_trials": [{"reconciled_at_start": 2, "re_run_on_resume": False, "RECORD_log_lines": [],
                                 "record_start_k": 1, "ledger_sha_equals_reconciled_sha": True, "ledger_line": "x",
                                 "orphans_of_this_key": [], "resume_todo_line": {"todo": 9, "of": 10}}]}
    items = [{"id": "PR3/s28163", "key": KEY1, "record": {"start_k": 1}}] + [
        {"id": f"PR3/s{s}", "key": f"PR3/s{s}/0", "record": {"start_k": 2 if s == 28164 else 3}} for s in SEEDS[1:]]
    krc = R2.kill_resume_check(b, items, True)
    r = report(fail=fail, d8=d8, commit=commit, kr=krc["overall"], kr_checks=krc["checks"])
    r["b_kill_resume"] = b
    return r


def cause(tmp_path, status="external confirmed", evidence=("kern.log 2026-12-23T00:57: Out of memory: Killed "
                                                         "process (python) of polypanda_v43train",),
          event="PR3 start 2 killed 2026-12-23T00:57:19Z", ruling="V8", where=None):
    p = where or tmp_path / "PR3_V8_CAUSE.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"ruling": ruling, "event": event, "status": status, "evidence": list(evidence),
                             "written_utc": "2026-12-23T10:00:00Z"}))
    return p


def v8_read(rep, c, ended=None):
    return LIB.reading(rep, trials(), "AGREE", True, launch_commit="L", ended=ended,
                       v8_cause=None if c is None else str(c))


def test_v8_premise_the_real_round2_fails_exactly_the_two_items():
    r = v8_report(commit="L+smoke")
    kr = r["h_round2"]["kill_resume_check"]
    assert kr["overall"] == "FAIL"
    assert sorted(c["check"] for c in kr["checks"] if c["state"] == "FAIL") == sorted(V8_WAIVED)
    assert all(c["state"] == "PASS" for c in kr["checks"] if c["check"] not in V8_WAIVED)


def test_v8_all_conditions_and_confirmed_external_cause_read_pass_with_the_d36_fail_beside(tmp_path):
    c = v8_read(v8_report(commit="L+smoke"), cause(tmp_path))
    assert c["mechanical_outcome"] == "PASS", c["undecidable_why"]
    assert c["fields"]["5_kill_resume_check"] == "FAIL"                      # the D36 report's own FAIL stays
    assert c["fields"]["5v8_kill_resume_after_v8"].startswith("D36 report: FAIL (unchanged); V8 WAIVED")
    assert c["v8"]["decision"] == "WAIVED" and c["v8"]["waived"] == V8_WAIVED
    assert c["v8"]["d36_kill_resume_overall"] == "FAIL" and "stays FAIL" in c["v8"]["d36_note"]
    assert any("waived" in n and "stays FAIL" in n for n in c["reading_notes"])


@pytest.mark.parametrize("how", ["no file given", "file absent", "unconfirmed", "empty evidence", "no event",
                                 "not V8", "not JSON", "unknown status", "under pilot_r3"])
def test_v8_cause_not_confirmed_is_undecidable_never_pass(tmp_path, how):
    c = {"no file given": None, "file absent": tmp_path / "absent.json",
         "unconfirmed": lambda: cause(tmp_path, status="unconfirmed", evidence=()),
         "empty evidence": lambda: cause(tmp_path, evidence=()),
         "no event": lambda: cause(tmp_path, event="a crash"),
         "not V8": lambda: cause(tmp_path, ruling="V9"),
         "not JSON": lambda: (tmp_path / "x.json").write_text("{external confirmed") and tmp_path / "x.json",
         "unknown status": lambda: cause(tmp_path, status="external"),
         "under pilot_r3": lambda: cause(tmp_path, where=tmp_path / "pilot_r3" / "c.json")}[how]
    c = c() if callable(c) else c
    out = v8_read(v8_report(commit="L+smoke"), c)
    assert out["mechanical_outcome"] == "UNDECIDABLE" and out["v8"]["decision"] == "CAUSE_NOT_CONFIRMED"
    assert any(w.startswith("V8: cause not confirmed") for w in out["undecidable_why"])
    assert out["fields"]["5_kill_resume_check"] == "FAIL"


def test_v8_internal_cause_v2_applies_fail(tmp_path):
    out = v8_read(v8_report(commit="L+smoke"), cause(tmp_path, status="internal", evidence=("our job leaked",)))
    assert out["mechanical_outcome"] == "FAIL" and out["v8"]["decision"] == "INTERNAL_V2"
    assert any("V2 applies" in n for n in out["reading_notes"])


@pytest.mark.parametrize("kw,why", [
    ({"start4": True}, "W2"),                                    # a start 4: V8 does not apply
    ({"bpp": False}, "W3: no INTERRUPTED line"),                 # no BrokenProcessPool line
    ({"start2_exit": 1}, "W3: start 2 exit 1"),                  # start 2 exited otherwise
    ({"start2_exit": 0}, "W1"),                                  # only the start-k item fails: not the V8 pattern
    ({"start1_exit": 0}, "W1"),                                  # another kill-and-resume item FAILs
    ({"start1_exit": None}, "W1"),                               # another item PENDING
    ({"start3_exit": 3}, "W4: start 3 exit 3"),                  # the resume did not finish cleanly
    ({"start3_exit": None}, "W4"),
    ({"fail": (28166,)}, "W5"),                                  # V7: a failing tour fails PR3 whatever V8 says
    ({"fail": (28165,)}, "W5"),                                  # the re-run tour itself fails
    ({"d8": "FAIL"}, "W5"),
    ({"files": [{"file": "start1.log", "exit": 3}, {"file": "start2.log", "exit": 3, "interrupted": [BPP]}]}, "W2"),
])
def test_v8_any_deviation_or_failing_item_keeps_fail_even_with_a_confirmed_cause(tmp_path, kw, why):
    out = v8_read(v8_report(commit="L+smoke", **kw), cause(tmp_path))
    assert out["mechanical_outcome"] == "FAIL", (kw, out["undecidable_why"], out["v8"])
    assert out["v8"]["decision"] == "NOT_APPLICABLE" and any(p.startswith(why) for p in out["v8"]["pattern_fails"])
    assert out["fields"]["5_kill_resume_check"] == "FAIL"


@pytest.mark.parametrize("kw", [{"fail": (28166,)}, {"start4": True}, {"start2_exit": 1}])
def test_v8_unconfirmed_cause_with_another_deviation_is_fail_not_undecidable(kw):
    out = v8_read(v8_report(commit="L+smoke", **kw), None)
    assert out["mechanical_outcome"] == "FAIL" and out["v8"]["decision"] == "NOT_APPLICABLE"


def test_v8_never_turns_a_kill_resume_pass_or_pending_into_anything_else(tmp_path):
    out = v8_read(report(commit="L+smoke"), cause(tmp_path))                  # kr PASS: V8 not consulted
    assert out["mechanical_outcome"] == "PASS" and out["v8"] is None
    assert out["fields"]["5v8_kill_resume_after_v8"] is None
    rep = report(commit="L+smoke", kr="PENDING", kr_checks=[{"check": V8_WAIVED[0], "state": "PENDING", "detail": ""}])
    out = v8_read(rep, cause(tmp_path))
    assert out["mechanical_outcome"] == "UNDECIDABLE" and out["v8"] is None   # V6 as before


def test_v8_tampered_check_names_or_extra_fail_items_are_not_waived(tmp_path):
    rep = v8_report(commit="L+smoke")
    rep["h_round2"]["kill_resume_check"]["checks"].append({"check": "ledger SHA equals the reconciled SHA",
                                                          "state": "FAIL", "detail": "x"})
    assert v8_read(rep, cause(tmp_path))["mechanical_outcome"] == "FAIL"
    rep = v8_report(commit="L+smoke")
    for x in rep["h_round2"]["kill_resume_check"]["checks"]:
        if x["check"] == V8_WAIVED[1]:
            x["check"] = "start 2 ended with exit 0 (or 3)"
    assert v8_read(rep, cause(tmp_path))["mechanical_outcome"] == "FAIL"


def test_v8_declared_run_still_never_reads_pass(tmp_path):
    out = v8_read(v8_report(commit="L+smoke"), cause(tmp_path), ended={"row": "P-219", "declared_utc": "x"})
    assert out["mechanical_outcome"] == "UNDECIDABLE" and any(w.startswith("V5") for w in out["undecidable_why"])


# ---- the walk: PILOT_DONE is no proof of the end (ruling V8) ------------------------------------------------------
def _v8_logs(env, start3="start 3\nstart3 exit 0\n"):
    logs = env["repo"] / PILOT / "logs"
    (logs / "start2.log").write_text(BPP + "\nstart2 exit 3\n")
    if start3 is not None:
        (logs / "start3.log").write_text(start3)
    return logs


@linux
def test_v8_walk_refuses_while_start3_runs_although_pilot_done_exists(env):
    _v8_logs(env, start3="start 3 commit 49cac47f 8 of 10 trials to run\n")
    r = run(env)
    assert r.returncode == 2 and "PILOT_DONE exists but PR3 has not ended" in r.stderr
    assert "start3.log has no 'start3 exit N' line" in r.stderr
    assert not (env["repo"] / D36 / "results" / "pr3_pilot_final.json").exists()


@linux
@pytest.mark.parametrize("cmd,ppid,cwd", [
    ("bash experiments/E9_scored_g4/pilot_r3/run_pilot.sh", 1, False),
    ("python -c from multiprocessing.spawn import spawn_main", 1, True),           # an orphan spawn worker
])
def test_v8_walk_refuses_with_a_live_runner_or_orphan_worker(env, cmd, ppid, cwd):
    _v8_logs(env)
    d = env["tmp"] / "proc" / "4242"
    d.mkdir()
    (d / "cmdline").write_bytes(b"\0".join(x.encode() for x in cmd.split()) + b"\0")
    (d / "stat").write_text(f"4242 (x) S {ppid} 4242 4242 0\n")
    if cwd:
        (d / "cwd").symlink_to(env["repo"])
    r = run(env)
    assert r.returncode == 2 and "runner processes are alive" in r.stderr and "4242" in r.stderr


@linux
def test_v8_walk_reads_pass_only_with_the_confirmed_cause_and_shows_the_d36_fail(env):
    _v8_logs(env)
    env["fake"].write_text(json.dumps(v8_report(commit=env["head"] + "+smoke")))
    r = run(env)
    assert r.returncode == 10 and "mechanical PR3 reading: UNDECIDABLE" in r.stdout, r.stdout + r.stderr
    assert "D36 kill-and-resume check: FAIL" in r.stdout and "V8 decision: CAUSE_NOT_CONFIRMED" in r.stdout
    assert "V8: cause not confirmed" in json.dumps(check(env)["undecidable_why"])
    cause(env["tmp"], where=env["repo"] / "experiments/D58_pr3_rca/PR3_V8_CAUSE.json")
    r = run(env, "--name", "pr3_pilot_final_v8")
    assert r.returncode == 10 and "mechanical PR3 reading: PASS" in r.stdout, r.stdout + r.stderr
    assert "D36 kill-and-resume check: FAIL (the D36 report, unchanged)" in r.stdout and "V8 decision: WAIVED" in r.stdout
    c = check(env, "pr3_pilot_final_v8")
    assert c["fields"]["5_kill_resume_check"] == "FAIL" and c["v8"]["decision"] == "WAIVED"
    env["fake"].write_text(json.dumps(v8_report(commit=env["head"] + "+smoke", fail=(28165,))))
    r = run(env, "--name", "pr3_pilot_final_v8b")
    assert r.returncode == 10 and "mechanical PR3 reading: FAIL" in r.stdout, r.stdout + r.stderr  # V7
