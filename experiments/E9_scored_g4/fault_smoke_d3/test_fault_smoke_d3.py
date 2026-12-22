"""Pure-Python tests of the D-3 fault smoke preparation (make_trials.py, the two launch scripts). No MuJoCo, no compile,
no simulation: synthetic plan files in a temporary folder stand in for compiled plans.

Run (WSL, repo root):
  PYTHONPATH=src python -B -m pytest -q -p no:cacheprovider experiments/E9_scored_g4/fault_smoke_d3
"""
from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import make_trials as M  # noqa: E402
import run as R  # noqa: E402
import scored_list as SL  # noqa: E402

TAG, NOTE = M.ALLOWED_TAG, "test note"
# op kinds of a typical gated plan (pilot_r2 seq_528151's first ops): first turn at 5, then b_receive 6, turn 9
KINDS = ["b_receive", "a_receive", "carry", "b_receive", "a_receive", "turn", "b_receive", "a_receive", "carry",
         "turn", "carry", "b_receive", "a_receive", "turn"]


def _plan(draw: int, kinds=KINDS, e_z_at=(), **over) -> dict:
    ops = [{"op": k, "pad_axis": "x", "A_gid": "COAX-p97:n+z:y-y" if i in e_z_at else "COAX-p97:n-x:y+y",
            "B_gid": "g", "nomA": None, "plan": {}} for i, k in enumerate(kinds)]
    p = {"meta": {"moves": R.scramble_string(draw), "allowed": TAG, "seed": draw, "note": NOTE},
         "plan_cost": [0, 0], "steps": [], "unrun_edges": [], "ops": ops, "fail": None, "search": {},
         "carry_stand_gate_mm": 10.0}
    p.update(over)
    return p


def _repo(tmp_path: Path, plans: dict | None = None) -> Path:
    d = tmp_path / "plans"
    d.mkdir()
    for s in M.FAULT_BY_SEED:
        draw = M.draw_of(s)
        p = (plans or {}).get(s, _plan(draw))
        (d / f"seq_{draw}.json").write_text(json.dumps(p), encoding="utf-8")
    return d


def _summary(draws=None) -> dict:
    return {"meta": {"k": 8, "exclude_ranks": [5, 6, 8], "length": 6, "allowed_tag": TAG, "note": NOTE,
                     "seeds": draws or [M.draw_of(s) for s in M.FAULT_BY_SEED]}, "compiled_ok": 5}


COMMIT = "0123456789abcdef0123456789abcdef01234567"


def test_seeds_and_faults_are_p188_d3():
    assert M.FAULT_BY_SEED == {28135: "TF1", 28137: "TF2", 28139: "TF3", 28141: "TF4", 28143: "TF5"}
    assert M.HOLD == "c1"
    # P-NEW-B (round-3 variant B): the scored parity rule R4 maps every seed to c1, so D-3's c1 now matches the scored
    # fault blocks (under P-187 #12 a it gave these odd seeds straddle, and D-3 used c1 on purpose)
    assert {SL.HOLD_BY_SEED_PARITY["odd" if s % 2 else "even"] for s in M.FAULT_BY_SEED} == {M.HOLD} == {"c1"}


def test_guards_pass_on_the_repository_sources():
    ok = M.seeds_ok()
    assert all(any(lo <= s <= hi for lo, hi in ok) for s in M.FAULT_BY_SEED)
    M.guards(ok, M.seq_tour_faults())


def test_fault_op_kind_copies_agree():
    import criteria as C
    import integrity as I
    want = M.seq_tour_faults()
    assert R.FAULT_OP_KIND == SL.FAULT_OP_KIND == C.FAULT_OP_KIND == I.FAULT_OP_KIND == want


def test_guards_refuse_a_seed_outside_seeds_ok():
    with pytest.raises(M.Stop, match="SEEDS_OK"):
        M.guards(((29875, 29899),), M.seq_tour_faults())


def test_build_passes_load_trials_and_uses_d7(tmp_path):
    plans = _repo(tmp_path)
    doc, prov, summ = M.build(plans, tmp_path, None, _summary(), COMMIT)
    R.load_trials(doc, plan_root=tmp_path)                 # raises on any problem
    assert doc["mode"] == "smoke" and doc["skipped_draws"] == []
    assert doc["config"]["seed_ranges"] == [[s, s] for s in sorted(M.FAULT_BY_SEED)]
    assert doc["config"]["workers"] == 1 and doc["config"]["min_free_mem_gb"] == 2.0
    by = {t["seed"]: t for t in doc["trials"]}
    assert set(by) == set(M.FAULT_BY_SEED)
    for s, t in by.items():
        assert set(t) == set(R.TRIAL_FIELDS)
        assert (t["fault"], t["hold"], t["r"], t["scored"], t["exp"], t["tid"]) == (M.FAULT_BY_SEED[s], "c1", 0, False,
                                                                                    "D3F", f"s{s}")
        assert t["draw_seed"] == s + 500000 and t["plan"] == f"plans/seq_{s + 500000}.json"
    # D7: first op of the fault's kind after the first turn (op 5): b_receive 6, turn 9
    assert {s: t["fault_op"] for s, t in by.items()} == {28135: 6, 28137: 6, 28139: 9, 28141: 9, 28143: 6}


def test_fault_op_matches_criteria_rule_on_record_form():
    import criteria as C
    rec = {"ops": [f"{k}:x" for k in KINDS]}               # records store ops as "kind:..." strings
    for fid in R.FAULT_OP_KIND:
        assert C.first_eligible_fault_op(rec, fid) == SL.first_eligible_fault_op(KINDS, fid)


def test_summary_counts_and_e_z(tmp_path):
    plans = _repo(tmp_path, {28143: _plan(M.draw_of(28143), e_z_at=(6,))})
    _, _, summ = M.build(plans, tmp_path, None, _summary(), COMMIT)
    tf1, tf2, tf3, tf5 = (summ[f"D3F/s{s}"] for s in (28135, 28137, 28139, 28143))
    assert tf1["ops_expected_to_run"] == len(KINDS)        # TF1 runs the whole plan (retry, then continue)
    assert tf2["ops_expected_to_run"] == 7 and tf3["ops_expected_to_run"] == 10   # TF2-TF5 stop at the fault op
    assert tf5["fault_op_is_e_z_release"] is True and tf2["fault_op_is_e_z_release"] is False
    assert tf3["fault_op_is_e_z_release"] is None
    assert tf2["handoffs_expected"] == 5 and tf2["carries_expected"] == 1 and tf2["turns_expected"] == 1
    assert tf2["wall_model_h"] == round((375 * 6 + 470) / 3600, 2)


def test_provenance_entries_have_r10_format(tmp_path):
    _, prov, _ = M.build(_repo(tmp_path), tmp_path, None, _summary(), COMMIT)
    reg = SL.current_rules()["compile_provenance"]
    assert set(prov) == {f"D3F/s{s}" for s in M.FAULT_BY_SEED}
    for k, e in prov.items():
        assert SL.provenance_entry_problems(e, reg, k) == []
        assert e["args"]["allowed_tag"] == TAG and e["args"]["note"] == NOTE


def test_refuses_plan_without_eligible_op(tmp_path):
    no_second_turn = [k for k in KINDS[:9]] + ["carry"]    # one turn only: no turn after the first turn (TF3)
    plans = _repo(tmp_path, {28139: _plan(M.draw_of(28139), kinds=no_second_turn)})
    with pytest.raises(M.Stop, match="no_eligible_fault_op"):
        M.build(plans, tmp_path, None, _summary(), COMMIT)


def test_refuses_failed_plan_missing_plan_and_wrong_tag(tmp_path):
    plans = _repo(tmp_path, {28137: _plan(M.draw_of(28137), fail={"kind": "continuity"})})
    with pytest.raises(M.Stop, match="failed"):
        M.build(plans, tmp_path, None, _summary(), COMMIT)
    (plans / f"seq_{M.draw_of(28137)}.json").unlink()
    with pytest.raises(M.Stop, match="missing"):
        M.build(plans, tmp_path, None, _summary(), COMMIT)


def test_refuses_wrong_tag_gate_and_summary(tmp_path):
    bad = _plan(M.draw_of(28135))
    bad["meta"]["allowed"] = "k8-x568"
    with pytest.raises(M.Stop, match="share one"):
        M.build(_repo(tmp_path, {28135: bad}), tmp_path, None, _summary(), COMMIT)
    for s in M.FAULT_BY_SEED:
        p = _plan(M.draw_of(s))
        p["meta"]["allowed"] = "k8-x568"
        (tmp_path / "plans" / f"seq_{M.draw_of(s)}.json").write_text(json.dumps(p), encoding="utf-8")
    with pytest.raises(M.Stop, match="allowed"):
        M.build(tmp_path / "plans", tmp_path, None, _summary(), COMMIT)
    for s in M.FAULT_BY_SEED:
        (tmp_path / "plans" / f"seq_{M.draw_of(s)}.json").write_text(
            json.dumps(_plan(M.draw_of(s), carry_stand_gate_mm=None)), encoding="utf-8")
    with pytest.raises(M.Stop, match="carry_stand_gate_mm"):
        M.build(tmp_path / "plans", tmp_path, None, _summary(), COMMIT)


def test_refuses_summary_mismatch_and_bad_commit(tmp_path):
    plans = _repo(tmp_path)
    s = _summary()
    s["meta"]["exclude_ranks"] = [5, 6]
    with pytest.raises(M.Stop, match="compile summary"):
        M.build(plans, tmp_path, None, s, COMMIT)
    with pytest.raises(M.Stop, match="compile summary seeds"):
        M.build(plans, tmp_path, None, _summary(draws=[528135]), COMMIT)
    with pytest.raises(M.Stop, match="40-hex"):
        M.build(plans, tmp_path, None, _summary(), "abc123")


def test_replace_lists_skipped_draws(tmp_path):
    plans = _repo(tmp_path)
    d1 = M.draw_of(28139, 1)
    (plans / f"seq_{d1}.json").write_text(json.dumps(_plan(d1)), encoding="utf-8")
    rep = M.parse_replace("28139=1:no_eligible_fault_op")
    doc, _, _ = M.build(plans, tmp_path, rep, _summary(draws=[M.draw_of(s) for s in M.FAULT_BY_SEED] + [d1]), COMMIT)
    R.load_trials(doc, plan_root=tmp_path)
    assert doc["skipped_draws"] == [{"seed": 28139, "r": 0, "reason": "no_eligible_fault_op", "draw_seed": 528139}]
    t = next(t for t in doc["trials"] if t["seed"] == 28139)
    assert (t["r"], t["draw_seed"]) == (1, 529139)
    for bad in ("28139=0:no_eligible_fault_op", "28139=1:other", "28139:1"):
        with pytest.raises(M.Stop):
            M.parse_replace(bad)
    with pytest.raises(M.Stop, match="outside D-3"):
        M.build(plans, tmp_path, {28136: (1, "compile_failure")}, _summary(), COMMIT)


def test_main_writes_three_files_and_never_overwrites(tmp_path, monkeypatch):
    plans = _repo(tmp_path)
    monkeypatch.setattr(M, "REPO", tmp_path)              # plan paths and load_trials' plan root
    summ = tmp_path / "summary.json"
    summ.write_text(json.dumps(_summary()), encoding="utf-8")
    cc = tmp_path / "compiler_commit.txt"
    cc.write_text(COMMIT + "\n", encoding="utf-8")
    out = tmp_path / "out"
    argv = ["--plans", str(plans), "--summary-json", str(summ), "--compiler-commit-file", str(cc),
            "--out-dir", str(out)]
    assert M.main(argv) == 0
    assert {p.name for p in out.iterdir()} == {"trials.json", "compile_provenance.json", "plan_summary.json"}
    assert M.main(argv) == 1                               # refuses to overwrite
    assert M.main(argv + ["--force"]) == 0
    assert M.main(argv[:-2] + ["--out-dir", str(HERE.parent / "pilot_r2" / "x")]) == 1


def test_main_refuses_without_commit_file_or_summary(tmp_path):
    plans = _repo(tmp_path)
    assert M.main(["--plans", str(plans), "--summary-json", str(tmp_path / "none.json"),
                   "--out-dir", str(tmp_path / "o")]) == 1
    summ = tmp_path / "summary.json"
    summ.write_text(json.dumps(_summary()), encoding="utf-8")
    assert M.main(["--plans", str(plans), "--summary-json", str(summ), "--compiler-commit-file",
                   str(tmp_path / "none.txt"), "--out-dir", str(tmp_path / "o")]) == 1


def _compile_batch_flags() -> set:
    src = (REPO / "experiments" / "D28_g4_planner" / "compile_batch.py").read_text(encoding="utf-8")
    flags = set()
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Call) and getattr(node.func, "attr", None) == "add_argument":
            flags |= {a.value for a in node.args if isinstance(a, ast.Constant) and str(a.value).startswith("--")}
    return flags


def test_compile_script_uses_existing_flags_and_the_fixed_draws():
    text = (HERE / "compile_plans.sh").read_text(encoding="utf-8")
    blk = text[text.index("$P -B compile_batch.py"):text.index("|| RC=$?")]
    used = set(re.findall(r"(--[a-z][a-z-]*)", blk))
    assert {"--seeds", "--k", "--exclude-ranks", "--allowed-tag", "--workers", "--keep", "--out", "--note"} <= used
    assert used <= _compile_batch_flags(), used - _compile_batch_flags()
    assert "--seeds 528135,528137,528139,528141,528143" in text
    assert "--k 8 --exclude-ranks 5,6,8 --allowed-tag k8-x568-sg10" in text
    assert SL.COMPILE_ARGS["exclude_ranks"] == [5, 6, 8] and SL.COMPILE_ARGS["k"] == 8


def test_check_plans_defaults_match_this_compile():
    src = (HERE.parent / "pilot_r2" / "check_plans.py").read_text(encoding="utf-8")
    assert '"--allowed-tag", default="k8-x568-sg10"' in src and '"--gate-mm", default="10.0"' in src
    assert '"--exclude-ranks", default="5,6,8"' in src and '"--tol", type=float, default=0.2' in src


@pytest.mark.parametrize("script", ["compile_plans.sh", "run_smoke.sh"])
def test_shell_scripts_parse(script):
    r = subprocess.run(["bash", "-n", str(HERE / script)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_run_script_refuses_bad_args_before_any_check():
    # G-1 (docs/G4_AFTER_PR3_RUNBOOK.md): the pilot of record is an explicit, required argument. Every case here
    # stops in the argument parsing, before the script changes directory or checks anything.
    for args, needle in (([], "usage"), (["--force"], "usage"), (["--resume"], "usage"),
                         (["--pilot-of-record"], "usage"), (["--pilot-of-record", "r3"], "must be PR<N>"),
                         (["--pilot-of-record", "PR0"], "must be PR<N>"),
                         (["--pilot-of-record", "PR3", "--force"], "usage")):
        r = subprocess.run(["bash", str(HERE / "run_smoke.sh"), *args], capture_output=True, text=True)
        assert r.returncode == 2 and needle in r.stderr, (args, r.stderr)


def test_run_script_pilot_of_record_mapping_and_no_round2_default():
    # --print-pilot exits right after mapping PR<N> to its kit folder (an existence test only; nothing is read).
    if not Path("/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3").is_dir():
        pytest.skip("main tree's pilot_r3 kit not present")
    r = subprocess.run(["bash", str(HERE / "run_smoke.sh"), "--pilot-of-record", "PR3", "--print-pilot"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == ("pilot_of_record PR3 dir experiments/E9_scored_g4/pilot_r3 "
                                "logs experiments/E9_scored_g4/pilot_r3/logs")
    r = subprocess.run(["bash", str(HERE / "run_smoke.sh"), "--pilot-of-record", "PR97", "--print-pilot"],
                       capture_output=True, text=True)
    assert r.returncode == 2 and "no pilot kit for PR97" in r.stderr
    text = (HERE / "run_smoke.sh").read_text(encoding="utf-8")
    assert "R2L" not in text and "pilot_r2/logs" not in text                     # no round-2 pilot hard-coded
    body = text[text.index("{\n"):]
    assert body.index('[ -n "$POR" ] || usage') < body.index("cd /mnt/c/dev/Rubiknetic")   # parse before cd
    assert '"$PRL/PILOT_DONE"' in text and '"$PRL/HEAD_at_launch.txt"' in text


def test_no_mujoco_loaded():
    assert "mujoco" not in sys.modules


# ---- frozen_check.py (option B of README "Frozen-path check: options A and B"; PROPOSAL) ------------------------------
import frozen_check as FC  # noqa: E402

FREEZE_PREP_FILES = ("experiments/E9_scored_g4/criteria.py", "experiments/E9_scored_g4/plan_provenance.py",
                     "experiments/E9_scored_g4/run.py", "experiments/E9_scored_g4/scored_list.py",
                     "experiments/E9_scored_g4/verdict.py", "tests/test_g4_scored_list.py", "tests/test_g4_verdict.py")


def test_frozen_check_lists_on_the_repository_sources():
    frozen = FC.frozen_paths(REPO)
    assert frozen == list(R.FROZEN_PATHS) and len(frozen) == 82        # ast parse == the imported list
    ctrl = FC.controller_paths(REPO)
    assert len(ctrl) == 41 and "experiments/D28_g4_planner/seq_tour.py" in ctrl and "src/rubiknetic/cube_logic" in ctrl
    assert "experiments/D17_real_holder_m7/hold.py" in ctrl     # 2026-12-19 extension (tools/sim_import_graph.py)
    assert FC.list_problems(frozen, ctrl, FC.ALLOWED_TO_DIFFER) == []   # allowed, controller in FROZEN; disjoint
    assert set(FREEZE_PREP_FILES) <= set(FC.ALLOWED_TO_DIFFER)        # g4-freeze-prep's 7 frozen files
    assert len(set(FC.ALLOWED_TO_DIFFER)) == len(FC.ALLOWED_TO_DIFFER) == 8


def test_controller_paths_match_runbook_step7():
    text = (REPO / "docs" / "G4_POST_PILOT_RUNBOOK.md").read_text(encoding="utf-8")
    sec = text[text.index("## 7. Re-judge the pilot records"):]
    cp = re.search(r'CP="([^"]+)"', sec).group(1).split()
    assert tuple(cp) == FC.controller_paths(REPO)


def test_classify_freeze_prep_controller_and_unlisted():
    ctrl, allowed = FC.controller_paths(REPO), FC.ALLOWED_TO_DIFFER
    c = FC.classify(list(FREEZE_PREP_FILES), ctrl, allowed)
    assert c == {"controller": [], "allowed": list(FREEZE_PREP_FILES), "other": []}
    c = FC.classify(["experiments/D28_g4_planner/seq_tour.py", "src/rubiknetic/cube_physics/x.py",
                     "experiments/D17_real_holder_m7/hold.py", "experiments/E9_scored_g4/integrity.py"], ctrl, allowed)
    assert c["controller"] == ["experiments/D28_g4_planner/seq_tour.py", "src/rubiknetic/cube_physics/x.py",
                               "experiments/D17_real_holder_m7/hold.py"]       # a controller path since 2026-12-19
    assert c["other"] == ["experiments/E9_scored_g4/integrity.py"]
    assert not FC.under("src/rubiknetic/cube_logicX/a.py", ["src/rubiknetic/cube_logic"])


def test_list_problems_catches_bad_lists():
    p = FC.list_problems(["a.py", "d"], ("d", "b.py"), ("a.py", "d/x.py", "c.py"))
    assert p == ["controller path not in FROZEN_PATHS: b.py", "allowed path not in FROZEN_PATHS: c.py",
                 "allowed path is a controller path: d/x.py"]


def _git(repo: Path, *a: str) -> str:
    r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                        "-C", str(repo), *a], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def _synthetic_repo(tmp_path: Path) -> tuple[Path, str]:
    repo = tmp_path / "repo"
    frozen = list(FC.ALLOWED_TO_DIFFER) + ["experiments/D28_g4_planner/seq_tour.py", "src/rubiknetic/cube_logic",
                                           "experiments/D17_real_holder_m7/hold.py"]
    files = {f: "x = 1\n" for f in frozen if f != "src/rubiknetic/cube_logic"}
    files["src/rubiknetic/cube_logic/state.py"] = "s = 0\n"
    files["experiments/E9_scored_g4/run.py"] = f"FROZEN_PATHS = {frozen!r}\n"
    files["tools/post_pilot_check.py"] = ('CONTROLLER_PATHS = ("experiments/D28_g4_planner/seq_tour.py", '
                                          '"src/rubiknetic/cube_logic")\n')
    files["docs/notes.md"] = "not frozen\n"
    for f, s in files.items():
        (repo / f).parent.mkdir(parents=True, exist_ok=True)
        (repo / f).write_text(s, encoding="utf-8")
    _git(repo, "init", "-q")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base")
    return repo, _git(repo, "rev-parse", "HEAD")


def _change_and_check(repo: Path, base: str, rel: str, capsys) -> tuple[int, str, str]:
    p = repo / rel
    p.write_text(p.read_text(encoding="utf-8") + "# changed\n", encoding="utf-8")
    _git(repo, "commit", "-q", "-am", f"change {rel}")
    rc = FC.main(["--base", base, "--repo", str(repo)])
    out = capsys.readouterr()
    return rc, out.out, out.err


def test_main_on_a_synthetic_git_repo(tmp_path, capsys):
    repo, base = _synthetic_repo(tmp_path)
    assert FC.main(["--base", base, "--repo", str(repo)]) == 0                       # nothing changed
    assert "accepted" in capsys.readouterr().out
    rc, out, _ = _change_and_check(repo, base, "docs/notes.md", capsys)            # not frozen: ignored
    assert rc == 0 and "note:" not in out
    for rel in ("experiments/E9_scored_g4/verdict.py", "tests/test_g4_verdict.py"):   # allowed: noted, accepted
        rc, out, _ = _change_and_check(repo, base, rel, capsys)
        assert rc == 0 and f"note: frozen path differs, on the allowed scoring/report/documentation list: {rel}" in out
    rc, _, err = _change_and_check(repo, base, "experiments/D17_real_holder_m7/hold.py", capsys)   # unlisted
    assert rc == 1 and "neither controller paths nor on ALLOWED_TO_DIFFER" in err and "hold.py" in err
    assert "CONTROLLER" not in err
    rc, _, err = _change_and_check(repo, base, "src/rubiknetic/cube_logic/state.py", capsys)       # controller
    assert rc == 1 and "CONTROLLER paths differ" in err and "src/rubiknetic/cube_logic/state.py" in err
    assert FC.main(["--base", "0" * 40, "--repo", str(repo)]) == 2                  # unknown base: error, not accept
    assert "ERROR" in capsys.readouterr().err


def test_main_refuses_inconsistent_lists(tmp_path, capsys):
    repo, base = _synthetic_repo(tmp_path)
    (repo / "tools/post_pilot_check.py").write_text('CONTROLLER_PATHS = ("experiments/E9_scored_g4/verdict.py",)\n',
                                                     encoding="utf-8")
    assert FC.main(["--base", base, "--repo", str(repo)]) == 2
    assert "allowed path is a controller path" in capsys.readouterr().err


def test_run_smoke_uses_option_b_check():
    text = (HERE / "run_smoke.sh").read_text(encoding="utf-8")
    assert '$P -B $D/frozen_check.py --base "$PH" || die' in text
    assert 'diff --name-only "$PH"' not in text                                     # option A's whole-list diff gone
    dirty = text[text.index("DIRTY=$("):text.index('[ -z "$DIRTY" ]')]
    assert "$D/frozen_check.py" in dirty and "tools/post_pilot_check.py" in dirty
