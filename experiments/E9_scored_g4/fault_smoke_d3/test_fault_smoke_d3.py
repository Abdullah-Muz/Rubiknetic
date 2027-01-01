"""Tests of the D-3 kit (planned-fault tours, round 4 version). No simulation, no compile, no MuJoCo model: synthetic plans and made-up records (stand_in/fault_records.py). The way through the whole kit (test_whole_way*)
runs in a throwaway clone and needs a git that works under Linux.

Run (WSL, repo root):
  PYTHONPATH=src python -B -m pytest -q -p no:cacheprovider experiments/E9_scored_g4/fault_smoke_d3
"""
from __future__ import annotations

import ast
import copy
import datetime
import functools
import json
import os
import re
import shutil
import signal
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE / "stand_in"))
import make_trials as M  # noqa: E402
import run as R  # noqa: E402
import scored_list as SL  # noqa: E402

TAG, NOTE = M.ALLOWED_TAG, "test note"
ANGLES = M.AIMS.aims.expected
HERE_WORKS = sys.platform == "linux" and subprocess.run(["git", "-c", "safe.directory=*", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True).returncode == 0


@pytest.fixture(autouse=True)
def synthetic_plans_have_no_angles(monkeypatch):
    """The synthetic plans below hold no hand poses, from which the angles are worked out; real plans are left alone."""
    monkeypatch.setattr(M.AIMS.aims, "expected", lambda plan, N=None: {} if not plan["ops"][0]["plan"] else ANGLES(plan, N))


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
    assert tf2["wall_model_h"] == round((160 + 3 * 194 + 2 * 334 + 115 + 338) / 3600, 2)


def test_summary_names_the_aimed_receives_that_are_flown():
    p = json.loads((REPO / "experiments/D28_g4_planner/results/compiled/pilot_r4/seq_528173.json").read_bytes())      # half turns after receives 2, 10 and 14
    s = {f: M.summarize(p, f, F.fault_op([o["op"] for o in p["ops"]], f)) for f in ("TF1", "TF2")}
    assert list(s["TF1"]["aimed_receives_deg"]) == s["TF1"]["aimed_receives_flown"] == ["2", "10", "14"] and s["TF2"]["aimed_receives_flown"] == ["2"]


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
    for n in (2, 3, 4):
        assert M.main(argv[:-2] + ["--out-dir", str(HERE.parent / f"pilot_r{n}" / "x")]) == 1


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


SCRIPTS = ("make_clone.sh", "compile_plans.sh", "measure_gaps.sh", "run_smoke.sh", "after_tours.sh")


@pytest.mark.parametrize("script", (*SCRIPTS, "common.sh"))
def test_shell_scripts_parse(script):
    r = subprocess.run(["bash", "-n", str(HERE / script)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_what_flies_needs_the_row():
    for s in ("compile_plans.sh", "measure_gaps.sh", "run_smoke.sh"):
        t = (HERE / s).read_text(encoding="utf-8")
        assert t.index(' approved "$') < t.index("$P -B"), s
        for bad in ((), ("--check",), ("--approval",), ("P-188",)):
            c = subprocess.run(["bash", str(HERE / s), *bad], capture_output=True, text=True)
            assert c.returncode == 2 and "usage" in c.stderr, (s, bad, c.stderr)


def test_no_mujoco_loaded():
    assert "mujoco" not in sys.modules


# ---- the row that allows the tours ------------------------------------------------------------------------------------
import approval as A  # noqa: E402
import fault_records as F  # noqa: E402
import frozen_check as FC  # noqa: E402
import gaps_aimed as GA  # noqa: E402
import gaps_here as GH  # noqa: E402
import reading as RD  # noqa: E402
import ready as RY  # noqa: E402

sys.path.append(str(HERE.parent / "pilot_r4"))
import starts as S4  # noqa: E402

LOG = (REPO / "docs/DECISION_LOG.md").read_text(encoding="utf-8")
HASH = "0123456789abcdef0123456789abcdef01234567"
TODAY = datetime.date.today()


def fill(name, row, answer="Yes", **places):
    """The draft of LOG_ROW_DRAFT.md with its places filled in."""
    x = A.draft(name).replace(name, row, 1)
    for a, b in {"DATE": str(TODAY), "ANSWER": answer, "FREEZE": HASH, "GAPS": "a" * 64, "PLANS": "b" * 64, "N": "2", "SHOWN": "tour 28137, arm A beside the stand, 4.2 mm; tour 28141, behind the planned stop, 3.9 mm", **places}.items():
        x = x.replace(f"<{a}>", str(b))
    return x


GOOD = fill("P-NNN", "P-9999")


def gap_row(g="a" * 64, p="b" * 64, n=2, name="P-10000", answer="Yes"):
    return fill("P-MMM", name, answer, GAPS=g, PLANS=p, N=n)


def test_every_row_that_exists_is_refused():
    names = re.findall(r"^\|\s*(P-\d+)\s*\|", LOG, re.M)
    assert len(names) > 250 and {"P-188", "P-201", "P-290", "P-293", "P-296"} <= set(names)
    assert not re.search(r"\*\*D-3 may (be started|go on)", LOG), "a row allows D-3 now: this test has done its work and is to be changed with that row"
    for r in names:
        with pytest.raises(ValueError):
            A.freeze_commit(LOG, r)


def refused(log, row="P-9999", **k):
    with pytest.raises(ValueError) as e:
        A.freeze_commit(log, row, TODAY, **k)
    return str(e.value)


def test_the_drafts_as_they_stand():
    page = (HERE / "LOG_ROW_DRAFT.md").read_text(encoding="utf-8")
    start, gaps = A.draft("P-NNN"), A.draft("P-MMM")
    asked = [x[2:] for x in page.splitlines() if x.startswith("> ")]
    assert len(asked) == 2 and f'"{asked[0]}"' in start and f'"{asked[1]}"' in gaps                   # what is asked is what is quoted
    assert sorted(set(re.findall(r"<[A-Z]+>", start))) == ["<ANSWER>", "<DATE>", "<FREEZE>"] and set(re.findall(r"<[A-Z]+>", start + gaps)) == set(A.PLACES)
    assert start.startswith("| P-NNN | **D-3 may be started:** all five planned-fault tours (" + ", ".join(f"{s} {f}" for s, f in M.FAULT_BY_SEED.items()) + ")")
    assert A.freeze_commit(LOG + "\n" + GOOD, "P-9999", TODAY) == HASH
    A.gaps_accepted(GOOD + "\n" + gap_row(), "P-10000", "P-9999", "a" * 64, "b" * 64, 2, TODAY)
    refused(start.replace("P-NNN", "P-9999"))                                                          # not filled in


def test_the_question_promises_no_more_than_the_program_checks():
    """frozen_check.py compares what flies and what judges; the log, this kit and the launch helpers are not compared, and plans and gaps are new."""
    assert "nothing at all" not in A.draft("P-NNN") and A.draft("P-NNN").count("Before every start a program checks that nothing that flies or judges has changed since the freeze.") == 1


def test_a_start_row_is_the_draft_letter_by_letter():
    user, end = f"APPROVED by the user {TODAY}", "NOT covered: "
    for more in ("Only these two tours: 28135, 28137. ", "Without TF5. ", "Not before Friday. ", "The plans only. ", "Taken back by the user. ", "Cancelled by the user. ", "Superseded by P-10001. ", "Something harmless. ", " "):
        for x in (GOOD.replace(end, more + end), GOOD.replace(f" | {user}", f". {more.strip()} | {user}"), GOOD.replace("Question, ", more + "Question, ")):
            assert x != GOOD and "letter by letter" in refused(x), x
    for old, new in (("**D-3 may be started:**", "**D-3 may be started only after the scored run:**"), ("28143 TF5", "28143 TF4"), ("all five", "All five"), (user, f"RECORDED {TODAY}"), (user, user + " (order and preparation only)"), (user, f"**APPROVED (USER DECISION {TODAY})**"), (f"`{HASH}`", "`0123abcdef`"), ("May I start", "May I not start")):
        assert old in GOOD and "letter by letter" in refused(GOOD.replace(old, new))
    for day in ("2027-99-99", str(TODAY + datetime.timedelta(1))):
        refused(GOOD.replace(user, f"APPROVED by the user {day}"))
    assert "younger" in refused(GOOD.replace(user, f"APPROVED by the user {TODAY - datetime.timedelta(1)}"))
    for name in ("P-999", "9999", "", None, "P-9999|"):
        refused(GOOD, name)
    refused(GOOD + "\n" + GOOD)


def test_which_answers_are_a_yes():
    for yes in ("Yes", "yep", "OK", "okay.", "Approved", "all approved", "I approve", "I approve your recommendations", "I approved your recommendations.", "approved, go with your recommendations", "Go ahead!", "do it", "Start it", "Yes, go ahead", "ok and start it", "Yes, approved", "yes please", "Yes, please", "Yes. No objections", "Ok, no objections.",
                "please start it", "Yes, do it please", "Yes, and go ahead"):
        assert A.freeze_commit(fill("P-NNN", "P-9999", yes), "P-9999", TODAY) == HASH, yes
    for no in ("Yes for TF1 and TF2", "Yes, once the laptop is free", "Ok, hold on", "Yes, never mind, cancel it", "No", "Yes, but wait", "Yes, if the gaps are fine", "Not yet", "Maybe", "No objections", "please", "", "Yes?", "Yes, yes, yes", "Yes, after the weekend", "Which tours?", "Yes, tomorrow", "go", "I approve the first", "do it later", "Yes, no"):
        assert "ask the user again" in refused(fill("P-NNN", "P-9999", no)), no
        with pytest.raises(ValueError, match="ask the user again"):
            A.gaps_accepted(GOOD + "\n" + gap_row(answer=no), "P-10000", "P-9999", "a" * 64, "b" * 64, 2, TODAY)


def test_any_later_line_about_the_same_matter_ends_the_yes():
    d = "2026-12-31"
    ends = [f"| P-10000 | {x} | {s} {d} |" for x, s in (("USER: D-3 is not to be started for now", "RECORDED"), ("**D-3 is on hold** because of the laptop", "RECORDED"), ("The user has stopped D-3 (P-9999)", "DONE"), ("**The planned-fault tours are not flown**", "APPROVED by the user"), ("**The fault smoke tours wait**", "RECORDED"),
                                                       ("**P-9999 changes:** two tours", "RECORDED"), ("**Another matter.** NOT covered: D-3", "APPROVED by the user"), ("**D-3, for information only:** the user has changed his mind", "APPROVED by the user"), ("As said, **D-3, for information only:** x", "RECORDED"),
                                                       ("Nothing flies at `0123456`", "RECORDED"), ("Nothing flies at 0123456789ab", "RECORDED"), *((f"No tour with {s}", "RECORDED") for s in M.FAULT_BY_SEED), *((f"No {f} for now", "RECORDED") for f in M.FAULT_BY_SEED.values()), ("The practice tours wait", "RECORDED"), ("D 3 waits", "RECORDED"),
                                                       *((f"D{h}3 waits", "RECORDED") for h in ("‐", "‑", "–", "—", "−", "")), ("planned‑fault flights wait", "RECORDED"))]
    ends += [f"| P-10000 | **P-9999 is withdrawn** | RECORDED {d}", "P-10000: the user has stopped the fault tours", f"| P-10000 | **D-3, for information only:** stopped | RECORDED {d}", GOOD.replace("P-9999", "P-10000"), gap_row(answer="No"), gap_row()]
    for x in ends:
        assert "later than P-9999" in refused(GOOD + "\n" + x), x
        if x.startswith("| P-10000"):
            assert "P-10000, later than P-9999" in refused(x + "\n" + GOOD), x                        # a higher number further up is later, too
        assert A.freeze_commit(x.replace("P-10000", "P-9998") + "\n" + GOOD, "P-9999", TODAY) == HASH, x     # an earlier one does not
    for x in (f"| P-10000 | **D-3, for information only:** five plans made, gaps in order (P-9999) | RECORDED {d} (FACT) |", f"| P-10000 | **Something else**, D30, 281350, P-99990 | APPROVED by the user {d} |", "| G4 Bimanual autonomy | **AUTHORISED** |"):
        assert A.freeze_commit(GOOD + "\n" + x, "P-9999", TODAY) == HASH, x
    x = f"| P-10000 | **Another matter.** NOT covered: D-3 | APPROVED by the user {d} |"               # the way on: the row is written once more
    assert A.freeze_commit("\n".join((GOOD, x, fill("P-NNN", "P-10001"))), "P-10001", TODAY) == HASH


def test_the_row_about_the_gaps_speaks_of_one_measurement():
    log, good = GOOD + "\n" + gap_row(), ("P-10000", "P-9999", "a" * 64, "b" * 64, 2)
    A.gaps_accepted(log, *good, TODAY)
    assert A.freeze_commit(log, "P-9999", TODAY, "P-10000") == HASH and "--gaps P-10000" in refused(log)
    for args in (("P-10000", "P-9999", "c" * 64, "b" * 64, 2), ("P-10000", "P-9999", "a" * 64, "c" * 64, 2), ("P-10000", "P-9999", "a" * 64, "b" * 64, 3), ("P-9999", "P-9999", "a" * 64, "b" * 64, 2), ("P-10000", "P-1", "a" * 64, "b" * 64, 2), ("P-10000", "", "a" * 64, "b" * 64, 2)):
        with pytest.raises(ValueError):
            A.gaps_accepted(log, *args, TODAY)
    no = gap_row(name="P-10001", answer="No").replace("APPROVED by the user", "RECORDED")              # a later no, in the very words of the row
    for bad in (gap_row() + "\n" + GOOD, log + "\n| P-10001 | **P-10000 is withdrawn** | RECORDED 2026-12-31 |", log + "\n" + no, log + "\n" + gap_row(name="P-10001"), GOOD + "\n" + gap_row().replace("NOT covered", "Not on Friday. NOT covered")):
        with pytest.raises(ValueError):
            A.gaps_accepted(bad, *good, TODAY)
        refused(bad, gaps_row="P-10000")


# ---- the frozen code, and round 4's robot in it --------------------------------------------------------------------------
def test_round4s_launch_commit_and_the_two_lists():
    assert f"head {FC.PR4_LAUNCH}\n" in (HERE.parent / "pilot_r4/logs/HEAD_at_launch.txt").read_text()
    src = (REPO / FC.RUN_PY).read_text(encoding="utf-8")
    frozen, ctrl = FC.constant(src, "FROZEN_PATHS"), FC.controller_paths(REPO)
    assert frozen == list(R.FROZEN_PATHS) and all(FC.under(c, frozen) for c in ctrl)                     # no number here: the freeze adds paths, and the check asks the freeze commit
    assert {f"experiments/D28_g4_planner/{f}" for f in ("seq_tour.py", "aim.py", "aim_numbers.json", "aim_numbers.sha256", "turn_log.py")} <= set(ctrl)
    assert not any(FC.under((HERE / f).relative_to(REPO).as_posix(), frozen) for f in ("run_smoke.sh", "trials.json"))


def test_controller_paths_match_runbook_step7():
    text = (REPO / "docs" / "G4_POST_PILOT_RUNBOOK.md").read_text(encoding="utf-8")
    sec = text[text.index("## 7. Re-judge the pilot records"):]
    assert tuple(re.search(r'CP="([^"]+)"', sec).group(1).split()) == FC.controller_paths(REPO)


def _git(repo: Path, *a: str) -> str:
    r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", "-c", "safe.directory=*", "-C", str(repo), *a], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def test_frozen_check_in_a_small_repository(tmp_path, capsys):
    repo, robot, judge = tmp_path / "repo", "experiments/D28_g4_planner/seq_tour.py", "experiments/E9_scored_g4/criteria.py"

    def put(rel, text, msg="x"):
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")
        _git(repo, "add", "-A")
        _git(repo, "commit", "-q", "-m", msg)
        return _git(repo, "rev-parse", "HEAD")
    repo.mkdir()
    _git(repo, "init", "-q")
    run = lambda frozen, more="": f"FROZEN = {frozen}\nFROZEN_PATHS = ['{FC.RUN_PY}', '{robot}', '{judge}'{more}]\n"  # noqa: E731
    put(robot, "x = 1\n")
    put(judge, "x = 1\n")
    put(FC.CONTROLLERS, f"CONTROLLER_PATHS = ('{robot}',)\n")
    tools = ("tools/verify_g4.py", "tools/g4_criteria_dump.py", "tools/verify_g1.py", "tools/post_pr3_lib.py", "experiments/D36_pilot_report/report.py")
    for x in tools:
        put(x, "x = 1\n")
    flown = put(FC.RUN_PY, run(False))
    say = lambda freeze: (FC.main(["--freeze", freeze, "--base", flown, "--repo", str(repo)]), capsys.readouterr())  # noqa: E731
    code, x = say(flown)
    assert code == 1 and "is not a freeze" in x.err                                             # before the freeze: refused (P-290)
    put(judge, "x = 2\n")
    freeze = put(FC.RUN_PY, run(True))
    code, x = say(freeze)
    assert code == 0 and "2 other frozen paths differ from round 4" in x.out                     # the freeze's own changes are told, not refused
    put("docs/log.md", "row\n")
    put("experiments/D36_pilot_report/results/pr9.json", "{}\n")                                     # a new report is no other judge
    assert say(freeze)[0] == 0
    good = _git(repo, "rev-parse", "HEAD")
    for rel, text, want in (*((x, "x = 2\n", f"a judge or report changed since the freeze: {x}") for x in tools), (judge, "x = 3\n", "changed since the freeze"), (robot, "x = 2\n", "changed since round 4 has flown"), (FC.RUN_PY, run(True, ", 'docs/log.md'"), "not the one of the freeze"), (FC.RUN_PY, run(False), "FROZEN is not True")):
        put(rel, text)
        code, x = say(freeze)
        assert code == 1 and want in x.err, x.err
        _git(repo, "reset", "-q", "--hard", good)
    put(robot, "x = 2\n")
    moved = put(FC.RUN_PY, run(True) + "# again\n")
    code, x = say(moved)
    assert code == 1 and "changed since round 4 has flown" in x.err                              # a freeze that changes the robot does not help
    assert say("0" * 40)[0] == 2


def test_the_versions_are_those_of_round_4(monkeypatch):
    then = json.loads(FC.FLOWN_WITH.read_bytes())["environment"]
    here = {k: then[k] for k in ("python", "mujoco", "numpy", "scipy")}
    assert FC.versions(here=here) == []
    for k in here:
        assert FC.versions(here={**here, k: "0.0"}) == [f"{k} is 0.0 here, round 4 flew with {then[k]}"]
    monkeypatch.setattr(FC, "problems", lambda *a: ([], "in order"))
    monkeypatch.setattr(FC, "versions", lambda: ["numpy is 0.0 here"])
    assert FC.main(["--freeze", "x"]) == 1                                                          # the command asks for them


# ---- gaps -------------------------------------------------------------------------------------------------------------------
def made_up_gaps(repo: Path, trials: list, change=lambda t, rows: None) -> dict:
    """A made-up result of gap_check.py for the plans of ``trials``: every path that must be there, 9 mm everywhere. ``change`` alters a plan's rows."""
    G = GA.GC
    body = {"kind": G.KIND, "commit": "c" * 40, "settings": {"aim": True, "jump_named_from_rad": 0.2}, "inputs": GH.made_up_inputs(repo), "plans": {}}
    for t in trials:
        data = (repo / t["plan"]).read_bytes()
        ops = json.loads(data)["ops"]
        aims, rows, recv, n = ANGLES(json.loads(data)), [], None, 0
        order = {i: None for i in range(len(ops))}
        for i, o in enumerate(ops):                                                                   # the aimed receive that each step's paths belong to
            before, n = recv, n + (o["op"] in ("a_receive", "b_receive"))
            recv = str(n) if o["op"] == "a_receive" and str(n) in aims else None if o["op"] == "a_receive" else recv
            order[i] = before, recv
        for i, path, at in sorted(G.must_have(ops, {int(k) for k in aims}), key=str):
            k = None if at is None else order[i][0] if ops[i]["op"] == "a_receive" and path in (G.LEAVES, "B centres the cube") else order[i][1]
            rows.append({"op": i, "path": path, "grip_depth": t["hold"], "used_by_trial": True, "word": "free", "below_5_mm": [], "nearest": {"mm": 9.0}, "start_jump_rad": 0.0, **({"aim": {"receive": int(k), "hand_deg": aims[k], "arm_A": at}} if at else {})})
        change(t, rows)
        body["plans"][t["plan"]] = {"plan_sha256": G.T.sha(data), "draw": t["draw_seed"], "grip_depth_of_the_trial": t["hold"], "aimed_receives": aims, "paths": rows}
    return json.loads(json.dumps(body))


def joined(body, trials, repo):
    return GA.together(body, trials, repo, GH.made_up_inputs(repo), HASH)


@pytest.fixture
def five(tmp_path):
    robot = tmp_path / "experiments/D28_g4_planner/seq_tour.py"
    robot.parent.mkdir(parents=True)
    shutil.copy(REPO / "experiments/D28_g4_planner/seq_tour.py", robot)
    (tmp_path / "kit").mkdir()
    lay_out(tmp_path / "kit", tmp_path)
    return tmp_path, json.loads((tmp_path / "kit/trials.json").read_bytes())["trials"]


def test_gaps_behind_the_planned_stop_are_marked_and_still_named(five):
    repo, trials = five
    at = lambda **k: lambda t, rows: [r.update(word="touches") for r in rows if t["fault"] == k["fault"] and r["op"] == t["fault_op"] + k["step"] and r["op"] >= 0]  # noqa: E731
    assert joined(made_up_gaps(repo, trials), trials, repo)["to_ask_about"] == []
    for fault, step, late in (("TF2", 0, False), ("TF2", 1, True), ("TF5", -1, False), ("TF1", 1, False)):
        x = joined(made_up_gaps(repo, trials, at(fault=fault, step=step)), trials, repo)
        p = next(p for p in x["plans"].values() if p["fault"] == fault)
        assert p["to_ask_about"] and p["never_flown_if_the_robot_stops_as_planned"] == (p["to_ask_about"] if late else [])
        assert len(x["to_ask_about"]) == len(p["to_ask_about"]) and all(("never flown" in y) is late for y in x["to_ask_about"])


def test_the_gap_result_is_read_by_round_4s_rule_and_only_if_complete(five):
    repo, trials = five
    aimed = next(t for t in trials if ANGLES(json.loads((repo / t["plan"]).read_bytes())))
    first = lambda f: lambda t, rows: f(rows, next(r for r in rows if (r.get("aim") or {}).get("arm_A") == GA.GC.G.TURNED)) if t is aimed else None  # noqa: E731
    d = str(aimed["draw_seed"])

    def ask(f):
        return joined(made_up_gaps(repo, trials, first(f)), trials, repo)["plans"][d]
    k = next(iter(ANGLES(json.loads((repo / aimed["plan"]).read_bytes()))))
    fine = ask(lambda rows, r: None)
    assert set(fine["with_the_angle"].values()) == {9.0} and fine["paths_after_an_aimed_receive"] > 5
    low = ask(lambda rows, r: r.update(below_5_mm=[{"mm": 4.9}], nearest={"mm": 4.9}))
    assert low["with_the_angle"][k] == 4.9 and low["to_ask_about"][0].startswith(f"turned target of receive {k}: step") and low["to_ask_about"][0].endswith("free, 4.9 mm")
    out = ask(lambda rows, r: r.update(word="out of reach"))
    assert out["with_the_angle"][k] is None and "NOT REACHED" in out["to_ask_about"][0]
    assert "first posture" in ask(lambda rows, r: r.update(start_jump_rad=0.3))["to_ask_about"][0] and "not measured" in ask(lambda rows, r: r.update(word="not measured"))["to_ask_about"][0]
    told = ask(lambda rows, r: r.update(word="below the planner's limit"))
    assert told["to_ask_about"] == [] and len(told["named_but_no_reason_to_stop"]["below_the_planners_own_limit"]) == 1
    every = lambda b: [r for p in b["plans"].values() for r in p["paths"]]  # noqa: E731
    with pytest.raises(SystemExit, match="paths are missing"):
        ask(lambda rows, r: rows.remove(r))
    for why, f in (("other programs", lambda b: b["inputs"]["programs"].update({"gap_check.py": "0" * 64})), ("other programs", lambda b: b.update(kind=GA.GC.OLD_KIND)), ("turned targets", lambda b: b["settings"].update(aim=False)), ("turned targets", lambda b: b["inputs"].update(aim_numbers_sha256="0")),
                   ("planner's files", lambda b: b["inputs"]["planner_files"].update({"x.py": "0"})), ("exactly the five", lambda b: b["plans"].pop(aimed["plan"])), ("another plan", lambda b: b["plans"][aimed["plan"]].update(plan_sha256="0")),
                   ("angles", lambda b: b["plans"][aimed["plan"]]["aimed_receives"].update({k: [1.0, 1.0, 1.0]})),
                   ("the scene is another", lambda b: b["inputs"].update(scene_sha256="0" * 64)), ("robot's shapes", lambda b: b["inputs"].update(files_outside_the_repository={"number": 1, "sha256_of_all": "0"})), ("another version", lambda b: b["inputs"].update(versions={"mujoco": "9.9"})),
                   ("planner's files", lambda b: b["inputs"].update(planner_files={})), ("unknown words: looks fine", lambda b: every(b)[0].update(word="looks fine")),
                   ("belong to no trial", lambda b: [r.update(used_by_trial=False, word="touches") for r in every(b) if not r.get("aim")]), ("belong to no trial", lambda b: b["plans"][aimed["plan"]]["paths"].append({**every(b)[0], "grip_depth": "straddle", "used_by_trial": False, "word": "touches"}))):
        b = made_up_gaps(repo, trials)
        f(b)
        with pytest.raises(SystemExit, match=why):
            joined(b, trials, repo)


def test_round_4s_own_gaps_come_out_the_same(monkeypatch):
    """Round 4's ten plans, measured again by today's programs (D64 results): the same smallest gaps at the turned targets as round 4's two halves gave, and nothing named."""
    import gzip
    body = json.loads(gzip.decompress((REPO / GA.D64 / "results/round4_gaps_2026-12-30.json.gz").read_bytes()))["body"]
    then = json.loads((HERE.parent / "pilot_r4/gaps.json").read_bytes())["plans"]
    monkeypatch.setattr(GA.GC, "programs", lambda: body["inputs"]["programs"])                       # the result says itself what it rests on
    trials = [{"plan": n, "draw_seed": p["draw"], "hold": p["grip_depth_of_the_trial"], "fault": "TF1", "fault_op": 0} for n, p in body["plans"].items()]
    now = GA.together(body, trials, REPO, body["inputs"], HASH)
    assert now["to_ask_about"] == [] and set(now["plans"]) == set(then) and len(then) == 10
    for d, p in now["plans"].items():
        assert p["plan_sha256"] == then[d]["plan_sha256"] and p["with_the_angle"].keys() == then[d]["with_the_angle"].keys()
        assert all(abs(v - then[d]["with_the_angle"][k]) < 0.0051 for k, v in p["with_the_angle"].items())


def test_the_gap_programs_must_be_those_of_the_freeze(tmp_path):
    (tmp_path / GA.D64).mkdir(parents=True)
    for f in GA.GC.TOOL:
        shutil.copy(REPO / GA.D64 / f, tmp_path / GA.D64 / f)
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "x")
    freeze = _git(tmp_path, "rev-parse", "HEAD")
    assert GA.programs(freeze, tmp_path) == []
    (tmp_path / GA.D64 / "gap_measure.py").write_text("# other\n")
    assert [x for x in GA.programs(freeze, tmp_path) if "gap_measure.py" in x] == GA.programs(freeze, tmp_path) != []
    assert len(GA.programs("0" * 40, tmp_path)) == 3 and GA.main(["programs"]) == GA.main(["together"]) == 2


# ---- can today's programs read a fault record that today's robot writes? ---------------------------------------------------
import aim_check  # noqa: E402
import criteria as C  # noqa: E402

sys.path[:0] = [str(REPO / "tools"), str(REPO / "experiments/D28_g4_planner")]
import analyze_faults as AF  # noqa: E402
import verify_g4 as V  # noqa: E402

BASE = {"TF1": "s28173", "TF2": "s28174", "TF3": "s28175", "TF4": "s28176", "TF5": "s28177"}
_made = {}


def made(fid, how="A07"):
    if (fid, how) not in _made:
        rec, arrays = F.make(*F.of_pr4(BASE[fid]), fid, how)
        n = int(BASE[fid][1:]) + 500000
        rec = json.loads(json.dumps(rec, default=float))
        rec.update(experiment="D3F", scored=False, draw_seed=n, replacement_r=0)
        t = {"exp": "D3F", "tid": BASE[fid], "seed": n - 500000, "draw_seed": n, "r": 0, "sequence": rec["moves"], "fault": fid, "fault_op": rec["fault"]["op"], "plan": f"experiments/D28_g4_planner/results/compiled/pilot_r4/seq_{n}.json", "scored": False, "hold": "c1"}
        _made[fid, how] = rec, arrays["trace"], t
    rec, trace, t = _made[fid, how]
    return copy.deepcopy(rec), trace, t


def judges(rec, trace, t):
    """(criteria.py's result, verify_g4.py's, where they differ)."""
    a = C.evaluate_record(rec, t["draw_seed"], t["sequence"], trace=trace["tr"], trace_phases=[str(x) for x in trace["phases"]], aim_angles=aim_check.expected_of_file(REPO / t["plan"]), exp="D3F")
    b = V.judge_record(rec, t, "smoke", lambda: trace["tr"], V.aim_of_trial(REPO, t))
    c = {t["tid"]: {"pass": a["pass"], "failures": a["failures"], "first_failing": C.first_failing_criterion(a["failures"]), "reason": C.failure_reason(a["failures"])}}
    return a, b, V.compare({t["tid"]: b}, c, True, V.criteria_order_rule(REPO))[0]["diffs"]


def say(rec, trace, t, second=None):
    a, b, _ = judges(rec, trace, t)
    return RD.one(t, rec, {"pass": a["pass"], "failures": a["failures"]}, b["pass"] if second is None else second, b["failures"])


@pytest.mark.parametrize("fid, how", [("TF1", "A07"), ("TF2", "A07"), ("TF3", "A07"), ("TF4", "A07"), ("TF5", "A07"), ("TF5", "A11")])
def test_both_judges_and_the_fault_analysis_read_todays_fault_records(fid, how):
    rec, trace, t = made(fid, how)
    assert rec["online_rules"]["A7d_fingers"] is True and rec["online_rules"]["aim"] == C.AIM_NUMBERS_SHA256 and rec["aim"] and rec["carry_logs"] is not None and rec["turn_places"]
    a, b, diff = judges(rec, trace, t)
    assert (a["pass"], b["pass"], diff) == (True, True, []), (a["failures"], b["failures"])
    x = AF.analyze_record(rec, None, t["tid"], trace["tr"])
    assert x["verdict"] == "PASS"
    r = say(rec, trace, t)
    assert (r["tour"], r["reaction"]) == ("PASSED", "AS EXPECTED")
    if fid == "TF5":
        assert r["stopped_by"] == "the watch" and "NEEDS THE WATCH" in r["must_be_said"]
        if how == "A11":
            assert x["timing"]["in_contact_at_end"] is a["info"]["tf5_latency"]["in_contact_at_end"] is b["info"]["tf5_latency"]["touching_at_end"] is True
        else:
            assert x["timing"]["latency_last_contact_s"] == pytest.approx(0.055, abs=1e-6)


def test_the_made_up_twist_has_the_form_of_the_recorded_ones():
    real = json.loads((REPO / "experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28157.json").read_bytes())
    rec = F.twist(made("TF2")[0])
    (a,), (b,) = real["missed_detections"], rec["missed_detections"]
    assert set(a) == set(b) and (a["ok_oracle"], a["failed"]) == (b["ok_oracle"], b["failed"]) and real["ops"][a["op"]].startswith("turn:") and rec["ops"][b["op"]].startswith("turn:")
    m, n = real["turn_logs"][a["turn"]]["move"], rec["turn_logs"][b["turn"]]["move"]
    assert {k for k, v in m.items() if k.startswith("ok_") and not v} == {k for k, v in n.items() if k.startswith("ok_") and not v} == set(a["failed"])


def turn_of(rec):
    return list(rec["turn_logs"].values())[-1]


def test_failures_that_the_page_tells_apart():
    rec, tr, t = made("TF4")
    turn_of(rec)["R2"]["fired"], rec["safe_stop"]["reason"] = None, "jam_stop"                       # stopped by the wrong rule
    x = say(rec, tr, t)
    assert (x["tour"], x["reaction"], x["failing"]) == ("FAILED", "NOT AS EXPECTED", ["5.5 S1"])
    rec, tr, t = made("TF2")
    F.twist(rec)                                                                                     # a turn before the fault, as the robot writes it: the tour fails, the reaction is as expected
    x = say(rec, tr, t)
    assert (x["tour"], x["reaction"], x["failing"], x["largest_twist_deg"]) == ("FAILED", "AS EXPECTED", ["5.2 core-rot", "5.5 S1"], 2.1)
    rec, tr, t = made("TF3")
    rec.update(safe_stop={"k": 1, "op": 0, "reason": "A2/I1 failed", "state": "KNOWN", "t": 1.0}, ops_completed=0)     # stopped before the fault
    x = say(rec, tr, t)
    assert (x["tour"], x["reaction"]) == ("FAILED", "SAYS NOTHING") and "before the fault" in x["why"]
    x = RD.one(t, {"harness_exception": "x"}, {"pass": False, "failures": ["[5.1 harness] x"]}, False)
    assert (x["tour"], x["reaction"]) == ("FAILED", "SAYS NOTHING")
    assert RD.one(t, None, None, None)["tour"] == RD.one(t, None, None, None, None, ["outside: window"])["tour"] == "SAYS NOTHING"
    for c in (["inside", "inside"], ["outside: memory", "not known"]):
        x = RD.one(t, None, None, None, None, c)
        assert x["tour"] == "BROKE OFF" and ", ".join(c) in x["why"]
    for first, second in ((None, True), ({"pass": True, "failures": []}, None), ({"pass": True, "failures": []}, "NO LINE")):
        assert RD.one(t, {"ops_completed": 9}, first, second)["tour"] == "NOT JUDGED"
    x = RD.one(t, {"ops_completed": 9}, {"pass": False, "failures": ["[5.2 core-rot] x"]}, False, [("5.5 S1", "TF2: reason x")])
    assert x["reaction"] == "THE JUDGES DISAGREE"                                                     # the second judge is asked about the reaction, too
    rec, tr, t = made("TF1")
    assert say(rec, tr, t, second=False)["tour"] == "THE JUDGES DISAGREE"


def test_all_five_together():
    ts = [{"tid": f"s{s}", "seed": s, "hold": "c1", "fault": f, "fault_op": 1} for s, f in M.FAULT_BY_SEED.items()]
    recs = {t["tid"]: {"ops_completed": 1} for t in ts}
    dump = {t["tid"]: {"pass": True, "failures": []} for t in ts}
    J = lambda **k: {"status": "x", "per_tour": {t["tid"]: {"verify_g4": k.get(t["tid"], True)} for t in ts}}  # noqa: E731
    whole = lambda *a, **k: RD.reading(ts, *a, **k)["whole"]  # noqa: E731
    without = {k: v for k, v in recs.items() if k != "s28143"}
    bad = {**dump, "s28139": {"pass": False, "failures": ["[5.5 S1] x"]}}
    assert whole(recs, dump, J()) == "ALL FIVE PASSED"
    assert whole(without, dump, J()) == "INCOMPLETE" and whole(without, dump, J(), breaks={"s28143": ["inside", "inside"]}) == "NOT CLEARLY FROM OUTSIDE"
    assert whole(recs, bad, J(s28139=False)) == whole(without, bad, J(s28139=False), breaks={"s28143": ["inside"]}) == "NOT ALL PASSED"
    assert whole(recs, bad, J()) == "THE USER DECIDES" and RD.reading(ts[:4], recs, dump, J())["whole"] == "THE USER DECIDES"
    x = RD.reading(ts, recs, bad, J(s28139=False, s28135=False))                                     # one tour failed, the judges differ on another: failed, and the other is named
    assert x["whole"] == "NOT ALL PASSED" and x["also"] == {"THE JUDGES DISAGREE": ["s28135"]}
    x = RD.reading(ts, recs, {}, {"status": "NOT_COMPARED", "per_tour": {}})                         # the first judge broke off
    assert x["whole"] == "THE USER DECIDES" and len(x["also"]["NOT JUDGED"]) == 5


def test_whatever_the_second_judge_calls_invalid_goes_to_the_user():
    ts = [{"tid": f"s{s}", "seed": s, "hold": "c1", "fault": f, "fault_op": 1} for s, f in M.FAULT_BY_SEED.items()]
    recs = {**{t["tid"]: {"ops_completed": 1} for t in ts}, "s28139": {"harness_exception": "x", "array_files": {}}}
    dump = {t["tid"]: {"pass": t["tid"] != "s28139", "failures": [] if t["tid"] != "s28139" else ["[5.1 harness] x"]} for t in ts}
    J = {"status": "DISAGREE", "per_tour": {t["tid"]: {"verify_g4": t["tid"] != "s28139"} for t in ts}}
    assert RD.reading(ts, recs, dump, J, [])["whole"] == "NOT ALL PASSED"
    for x in ("s28139: record SHA-256 differs from the ledger", "s28137: trace array SHA-256 differs from the ledger", "s28139: trace array missing"):
        assert RD.reading(ts, recs, dump, J, [x])["whole"] == "THE USER DECIDES", x


def test_every_start_that_broke_off_is_told(tmp_path):
    ts, f = [{"tid": "s28139", "fault": "TF3"}], tmp_path / "starts.jsonl"
    assert RD.broke_off(f, ts) == []
    f.write_text("\n".join(json.dumps(x) for x in ({"what": "begin", "k": 1}, {"what": "closed", "k": 1, "cause": "inside", "tour": "s28139"}, {"what": "closed", "k": 2, "cause": "not known", "tour": None}, {"what": "closed", "k": 3, "cause": "complete", "tour": None})), encoding="utf-8")
    assert RD.broke_off(f, ts) == ["start 1, s28139 TF3: inside", "start 2, no tour open: not known"]    # also after the last tour


def test_a_line_of_the_starts_with_a_gap_does_not_cost_the_reading(tmp_path):
    """Told, never counted: what is only told must not break off a reading that the words above do not need it for (causes() never asked for the number)."""
    f = tmp_path / "starts.jsonl"
    f.write_text('{"what": "closed", "cause": "inside", "tour": "s1"}\n\n{"what": "closed", "cause": "outside: window"}\n{"what": "end"}\n')
    assert RD.causes(f) == {"s1": ["inside"]} and RD.broke_off(f, [{"tid": "s28139", "fault": "TF3"}]) == ["start ?, s1 (not in the list): inside", "start ?, no tour open: outside: window"]
    f.write_text("")
    assert RD.causes(f) == {} and RD.broke_off(f, []) == []


@pytest.mark.parametrize("limit, word", [("2h", "whole seconds only"), ("-5", "whole seconds only"), ("3600.5", "whole seconds only"), ("0", "3600 or more"), ("1800", "3600 or more"), ("7200", ""), ("", "")])
def test_the_limit_for_a_silent_compiler_cannot_end_a_healthy_one(limit, word):
    """Before, "2h" meant 2 looks, and 0 none: a healthy compiler was ended within minutes. Asked before everything else; here the script then stops because this is not its clone."""
    e = {k: v for k, v in os.environ.items() if not k.startswith(("PR4_", "D3_"))}
    r = subprocess.run(["bash", str(HERE / "compile_plans.sh"), "--approval", "P-0"], env={**e, "D3_SILENT_S": limit}, capture_output=True, text=True, timeout=60)
    assert r.returncode == 2 and ("D3_SILENT_S" in r.stderr and word in r.stderr if word else "REFUSED" in r.stderr and "D3_SILENT_S" not in r.stderr), r.stderr


def test_known_differences_between_the_judges():
    """What is left after the repair of the second judge (2a50f194, cc6dd7b2): D3_READINGS_BEFORE_RUN.md, section 5. If one of these lines fails, a judge has been changed: change the page too."""
    def unseen(log):
        for q in ("t_sep", "windows", "win_t0", "present_rule", "mean_N", "slope_N_s", "t_decision"):
            log.pop(q, None)
        log["result"] = None
    rec, tr, t = made("TF5")                                                                         # 1: no separation seen while arm A lets go, then the watch stops
    k = str(rec["safe_stop"]["k"])
    for log in (rec["A7d_log"], rec["handoff_logs"][k]["A7d"]):
        unseen(next(x for x in log if str(x["k"]) == k and x.get("mode") != "watch"))
    a, b, _ = judges(rec, tr, t)
    assert not a["pass"] and not b["pass"]                                                         # the first judge passed it until Y3b
    rec, tr, t = made("TF1")                                                                         # 1 reaches clean tours, too
    clean, plain = json.loads(json.dumps({**F.of_pr4(BASE["TF1"])[0], **{k: rec[k] for k in ("experiment", "scored", "draw_seed", "replacement_r")}}, default=float)), {**t, "fault": None, "fault_op": None}
    assert judges(clean, tr, plain)[0]["pass"]
    for log in (clean["A7d_log"], clean["handoff_logs"]["1"]["A7d"]):
        unseen(log[0])
    a, b, _ = judges(clean, tr, plain)
    assert not a["pass"] and not b["pass"]                                                         # the first judge passed it until Y3b
    error = {"harness_exception": "x", "failure_reason": "OTHER", "scored": True}                     # 2: a program error in a fault tour of the scored run
    entry = lambda block: {"id": "x", "record": error, "block": block, "scored": True}  # noqa: E731
    assert C.aggregate([entry("G4-4")])["status"] == C.aggregate([entry("G4-1")])["status"] == "NOT PASSED"       # INVALID until Y3a
    assert C.aggregate([{k: v for k, v in entry("").items() if k != "block"}])["status"] == "NOT PASSED"           # D-3 has no blocks


def test_a_parting_never_seen_is_no_pass_before_and_after_the_freeze():
    """P-300 (3): such a release fails. criteria.py learns it with the freeze (patch Y3b); until then the judges disagree and the user decides. In neither state may reading.py say PASSED."""
    rec, tr, t = made("TF5")
    k = str(rec["safe_stop"]["k"])
    for log in (rec["A7d_log"], rec["handoff_logs"][k]["A7d"]):
        x = next(x for x in log if str(x["k"]) == k and x.get("mode") != "watch")
        for q in set(x) - {"k", "sep_mm"}:
            del x[q]
        x["result"] = None
    a, b, _ = judges(rec, tr, t)
    learnt = "arm A's parting was never seen" in (REPO / "experiments/E9_scored_g4/criteria.py").read_text(encoding="utf-8")
    assert b["pass"] is False and a["pass"] is not learnt
    x = say(rec, tr, t)
    assert (x["tour"], x["reaction"]) == ("FAILED" if learnt else "THE JUDGES DISAGREE", "AS EXPECTED")
    ts = [{"tid": f"s{s}", "fault": f, "fault_op": 1} for s, f in M.FAULT_BY_SEED.items()]
    recs, dump = {y["tid"]: {"ops_completed": 1} for y in ts}, {y["tid"]: {"pass": True, "failures": []} for y in ts}
    dump["s28143"], J = {"pass": a["pass"], "failures": a["failures"]}, {"status": "x", "per_tour": {y["tid"]: {"verify_g4": y["tid"] != "s28143"} for y in ts}}
    assert RD.reading(ts, recs, dump, J)["whole"] == ("NOT ALL PASSED" if learnt else "THE USER DECIDES")


def test_a_program_error_reads_alike_before_and_after_the_freeze():
    """P-300 (2) is about the scored run; in D-3 the tour fails in both states, and the reaction says nothing."""
    _, tr, t = made("TF3")
    rec = {"harness_exception": "Traceback: made up", "fail_reasons": ["made up"], "failure_reason": "OTHER", "experiment": "D3F", "scored": False, "draw_seed": t["draw_seed"], "replacement_r": 0, "array_files": {}}
    a, b, _ = judges(rec, tr, t)
    x = say(rec, tr, t)
    assert not a["pass"] and not b["pass"] and (x["tour"], x["reaction"]) == ("FAILED", "SAYS NOTHING")
    assert C.aggregate([{"id": t["tid"], "record": rec, "exp": "D3F"}])["status"] == "NOT PASSED"


def test_what_the_judges_now_read_alike():
    for fid in BASE:                                                                                 # a turn above the limit, as the robot writes it
        rec, tr, t = made(fid)
        a, b, diff = judges(F.twist(rec), tr, t)
        assert not a["pass"] and not b["pass"] and diff == [], (fid, diff)
        x = say(rec, tr, t)
        assert (x["tour"], x["reaction"]) == ("FAILED", "AS EXPECTED") and "5.5 S1" in x["failing"] and "5.5 S1" in x["failing_verify_g4"], fid
        rec["missed_detections"].append({"k": 1, "op": t["fault_op"], "failed": ["ok_support"]})      # missed at the fault itself: the reaction, for both
        assert say(rec, tr, t)["reaction"] == "NOT AS EXPECTED", fid
    rec, tr, t = made("TF4")                                                                         # a twist AND the wrong rule: the exception hides nothing
    F.twist(rec)
    turn_of(rec)["R2"]["fired"], rec["safe_stop"]["reason"] = None, "jam_stop"
    assert say(rec, tr, t)["reaction"] == "NOT AS EXPECTED"
    rec, tr, t = made("TF3")                                                                         # the faulted turn arrives at the asked-for state, but 2.5 degrees off
    turn_of(rec)["move"].update(observed_move=turn_of(rec)["move"]["move"], turn_error_deg=2.5)
    a, b, diff = judges(rec, tr, t)
    assert a["pass"] and b["pass"] and diff == []


# ---- list, plans, gaps, switches -------------------------------------------------------------------------------------------
def lay_out(d: Path, repo: Path, freeze: str = HASH) -> None:
    """Made-up plans, list, gate and gaps in ``d`` (the kit's folder in ``repo``)."""
    plans = repo / "experiments/D28_g4_planner/results/compiled/smoke_d3"
    plans.mkdir(parents=True, exist_ok=True)
    for s, tid in zip(sorted(M.FAULT_BY_SEED), BASE.values(), strict=True):
        n = M.draw_of(s)
        (plans / f"seq_{n}.json").write_text(json.dumps(F.made_up_plan(tid, n, R.scramble_string(n), "MADE UP for the dry run")), encoding="utf-8")
    doc, _, _ = M.build(plans, repo)
    (d / "trials.json").write_text(json.dumps(doc), encoding="utf-8")
    (d / "plan_check.json").write_text(json.dumps({"per_seed": {str(s): {"gates_failed": []} for s in M.FAULT_BY_SEED}}))
    (d / "gaps.json").write_text(json.dumps({"freeze": freeze, "programs": GA.GC.programs(), "plans": {str(t["draw_seed"]): {"plan_sha256": M.AIMS.sha(repo / t["plan"]), "with_the_angle": {k: 12.0 for k in ANGLES(json.loads((repo / t["plan"]).read_bytes()))}, "paths_after_an_aimed_receive": 9, "to_ask_about": []} for t in doc["trials"]}}))


def test_ready(tmp_path):
    ready = functools.partial(RY.problems, freeze=HASH)
    d, robot = tmp_path / "kit", tmp_path / "experiments/D28_g4_planner/seq_tour.py"
    d.mkdir()
    robot.parent.mkdir(parents=True)
    shutil.copy(REPO / "experiments/D28_g4_planner/seq_tour.py", robot)
    assert "trials.json is missing" in ready(d, tmp_path)[0]
    lay_out(d, tmp_path)
    assert ready(d, tmp_path) == [] and "no gap has to be accepted" in ready(d, tmp_path, "P-9999", "P-10000")[0]
    (tmp_path / "docs").mkdir()

    def but(name, f, row=None):
        old = (d / name).read_text()
        x = json.loads(old)
        f(x)
        (d / name).write_text(json.dumps(x))
        g, p = RY.checksums(d, tmp_path)
        (tmp_path / "docs/DECISION_LOG.md").write_text(GOOD + "\n" + (row or gap_row)(g, p), encoding="utf-8")
        bad = ready(d, tmp_path), ready(d, tmp_path, "P-9999", "P-10000", TODAY)
        (d / name).write_text(old)
        return bad
    aimed = lambda x: next(p for p in x["plans"].values() if p["with_the_angle"])  # noqa: E731
    named = lambda x: aimed(x).update(to_ask_about=["step 1: touches", "step 2, transit: free, 4.0 mm"])  # noqa: E731
    for name, f in (("trials.json", lambda x: x["trials"][0].update(fault_op=x["trials"][0]["fault_op"] + 5)), ("plan_check.json", lambda x: x["per_seed"]["28139"].update(gates_failed=["G1"])), ("gaps.json", lambda x: aimed(x).update(plan_sha256="x")), ("gaps.json", lambda x: x.update(programs={**x["programs"], "gap_check.py": "0" * 64})), ("gaps.json", lambda x: x.pop("programs")), ("gaps.json", lambda x: x.update(freeze="1" * 40)), ("gaps.json", lambda x: x.pop("freeze")), ("gaps.json", lambda x: aimed(x).update(with_the_angle={})),
                    ("gaps.json", lambda x: (named(x), aimed(x)["with_the_angle"].update({next(iter(aimed(x)["with_the_angle"])): 4.9}))), ("gaps.json", lambda x: (named(x), aimed(x).update(paths_after_an_aimed_receive=0)))):
        a, b = but(name, f)
        assert a and b, name                                                                        # these no row can accept
    assert "other gap programs" in but("gaps.json", lambda x: x.update(programs={}))[1][0] and "measured for the freeze 1111" in but("gaps.json", lambda x: x.update(freeze="1" * 40))[1][0]
    assert "none was given" in RY.problems(d, tmp_path)[0]
    a, b = but("gaps.json", named)
    assert "the user decides" in a[-1] and "**D-3 may go on with its gaps as measured:** gap file `" in a[-1] and "2 named." in a[-1] and a[0].endswith("step 1: touches")
    assert b == []                                                                                   # the way on
    other = tmp_path / "main_log.md"                                                                 # taken back on GitHub's main
    old = (d / "gaps.json").read_text()
    x = json.loads(old)
    named(x)
    (d / "gaps.json").write_text(json.dumps(x))
    log = GOOD + "\n" + gap_row(*RY.checksums(d, tmp_path))
    (tmp_path / "docs/DECISION_LOG.md").write_text(log, encoding="utf-8")
    for more, fine in (("", True), ("\n| P-10001 | P-10000 is withdrawn | RECORDED 2026-12-31 |", False)):
        other.write_text(log + more, encoding="utf-8")
        assert (ready(d, tmp_path, "P-9999", "P-10000", TODAY, other) == []) is fine
    (d / "gaps.json").write_text(old)
    assert but("gaps.json", named, lambda g, p: gap_row(g, p, 1))[1] and but("gaps.json", named, lambda g, p: gap_row("c" * 64, p))[1] and but("gaps.json", named, lambda g, p: gap_row(g, "c" * 64))[1]
    robot.write_text(re.sub(r"(?m)^AIM = True", "AIM = False", robot.read_text(encoding="utf-8")), encoding="utf-8")
    assert "AIM is not True" in ready(d, tmp_path)[0]


# ---- the whole way, with made-up records -----------------------------------------------------------------------------------
K = "experiments/E9_scored_g4/fault_smoke_d3"
way = pytest.mark.skipif(not HERE_WORKS, reason="git does not work here under Linux; run it in a clone")
ROW = "P-9999"


def save(d, msg="dry run", *more):
    _git(d, "add", "-A", "--sparse", ".")
    _git(d, "commit", "-q", "-m", msg, *more)
    on_github(d)
    return _git(d, "rev-parse", "HEAD")


def on_github(d):
    """The clone's commit is on GitHub, on its branch and on main (here a bare copy beside it)."""
    _git(d, "push", "-q", "-f", "origin", "HEAD:refs/heads/main", "HEAD:refs/heads/g4-d3-run")
    _git(d, "update-ref", "refs/remotes/origin/g4-d3-run", "HEAD")


@pytest.fixture(scope="module")
def clone(tmp_path_factory):
    d = tmp_path_factory.mktemp("d3") / "clone"
    _git(REPO, "clone", "-q", "--shared", "--no-checkout", str(REPO), str(d))
    _git(REPO, "clone", "-q", "--shared", "--bare", str(REPO), str(d.parent / "github.git"))
    _git(d, "remote", "set-url", "origin", str(d.parent / "github.git"))
    for a in (("config", "user.name", "dry"), ("config", "user.email", "dry@example.invalid"), ("config", "core.autocrlf", "false"),
              ("sparse-checkout", "set", "--no-cone", "/*", "!*.npz", "!*.gif", "!*.mp4", "!*.png", "!*.pdf", "/experiments/E9_scored_g4/pilot_r4/run/results/PR4/*.npz", f"/{K}/stand_in/*.npz"), ("checkout", "-q", "-B", "g4-d3-run", _git(REPO, "rev-parse", "HEAD"))):
        _git(d, *a)
    for f in _git(REPO, "ls-files", "-m", "-o", "--exclude-standard", K, "tools").split():                # not yet committed: tried as it lies there
        (d / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / f, d / f)
    fake = d / "third_party_cad/robot/generated"
    fake.mkdir(parents=True)
    (fake / "xarm7_g2_1305+.xml").write_text("<mujoco/>")                                         # empty, as in round 4's dry run: the report's carry section says StopIteration
    (fake / "xarm7_g2_1305+_gripper_calibration.json").write_text("{}")
    run = d / FC.RUN_PY
    run.write_text(re.sub(r"(?m)^FROZEN = \w+", "FROZEN = True", run.read_text(encoding="utf-8")), encoding="utf-8")
    freeze = save(d, "a made-up freeze", "--allow-empty")                                        # empty where the code is frozen already: the real freeze commit is then behind it
    log = d / "docs/DECISION_LOG.md"
    log.write_text(log.read_text(encoding="utf-8") + "\n" + GOOD.replace(HASH, freeze) + "\n", encoding="utf-8")
    for x in ("trials.json", "plan_check.json", "gaps.json", "logs", "run"):                       # once the real tours are flown, their files are committed: out of this copy
        shutil.rmtree(d / K / x) if (d / K / x).is_dir() else (d / K / x).unlink(missing_ok=True)
    lay_out(d / K, d, freeze)
    save(d)
    return d


def env(d, **kw):
    t = d.parent
    (t / "ps.sh").write_text("#!/bin/bash\necho '  PID  PPID COMMAND'\ncat \"$(dirname \"$0\")/ps_extra\" 2> /dev/null\n")
    (t / "mem").write_text("MemAvailable: 9000000 kB\n")
    (t / "python.sh").write_text((HERE / "stand_in/python.sh").read_text().replace('H=$(cd "$(dirname "$0")" && pwd)', f'H={d / K / "stand_in"}'))
    for n in ("ps.sh", "python.sh"):
        (t / n).chmod(0o755)
    for n in ("kernel", "script"):
        if not (t / n).exists():
            (t / n).write_text("[1.0] boot\n" if n == "kernel" else "{}")
    return {**{k: v for k, v in os.environ.items() if not k.startswith(("PR4_", "GIT_", "D3_"))}, "PR4_TEST": "1", "PR4_P": str(t / "python.sh"), "PR4_PS": str(t / "ps.sh"), "PR4_MEMINFO": str(t / "mem"), "PR4_KERNEL": str(t / "kernel"), "PR4_BOOT": "b1", "DRY_SCRIPT": str(t / "script"),
            "PR4_WATCH_EVERY_S": "0.2", "PYTHONPATH": str(d / "src"), **kw}


def go(d, script="run_smoke.sh", *a, row=ROW, **kw):
    c = subprocess.run(["bash", f"{K}/{script}", *(["--approval", row] if row else []), *a], cwd=d, env=env(d, **kw), capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=500)
    return c.returncode, c.stdout + c.stderr


def fresh(d, script: dict):
    for f in ("logs", "run"):
        shutil.rmtree(d / K / f, ignore_errors=True)
    (d.parent / "script").write_text(json.dumps(script))
    (d.parent / "kernel").write_text("[1.0] boot\n")


@way
def test_whole_way_refusals(clone):
    d = clone
    fresh(d, {})
    code, text = go(d, "run_smoke.sh", "--check")
    assert code == 0 and "nothing started" in text, text
    assert not (d / K / "logs").exists() and not (d / K / "run").exists()
    for script in ("run_smoke.sh", "compile_plans.sh", "measure_gaps.sh"):
        for row in ("P-188", "P-201", "P-290", "P-293", "P-296", "P-1"):
            code, text = go(d, script, row=row)
            assert code == 2 and "no approval" in text, (script, row, text)
    assert "exists; nothing is written over" in go(d, "compile_plans.sh")[1] and "exists; nothing is written over" in go(d, "measure_gaps.sh")[1]
    (d.parent / "ps_extra").write_text("  77  1 python experiments/E9_scored_g4/run.py smoke\n")
    assert "one at a time" in go(d)[1]
    (d.parent / "ps_extra").unlink()
    assert "of disk free" in go(d, D3_DISK_GB="3")[1]
    good = _git(d, "rev-parse", "HEAD")

    def back():
        _git(d, "reset", "-q", "--hard", good)
        on_github(d)
    f = d / K / "gaps.json"
    f.write_text(f.read_text().replace("12.0", "4.0"))
    assert "differ from the commit" in go(d)[1]
    save(d)
    assert "contradicts itself" in go(d)[1]
    back()
    _git(d, "update-ref", "refs/remotes/origin/g4-d3-run", "HEAD~1")
    assert "not on GitHub" in go(d)[1]
    back()
    for rel, want in (("experiments/E9_scored_g4/criteria.py", "changed since the freeze"), ("experiments/D28_g4_planner/aim.py", "changed since round 4 has flown")):
        (d / rel).write_text((d / rel).read_text(encoding="utf-8") + "\n# changed\n", encoding="utf-8")
        save(d)
        code, text = go(d)
        assert code == 2 and want in text, text
        back()
    log = d / "docs/DECISION_LOG.md"
    log.write_text(log.read_text(encoding="utf-8") + "| P-10000 | **P-9999 is withdrawn** | RECORDED 2026-12-31 |\n", encoding="utf-8")
    save(d)
    assert "P-10000, later than P-9999" in go(d)[1]
    back()
    # taken back on main after the clone was made: seen, and nothing in the clone changes
    log.write_text(log.read_text(encoding="utf-8") + "| P-10000 | **P-9999 is withdrawn** | RECORDED 2026-12-31 |\n", encoding="utf-8")
    save(d)
    _git(d, "reset", "-q", "--hard", good)
    _git(d, "update-ref", "refs/remotes/origin/g4-d3-run", good)
    for script in ("run_smoke.sh", "compile_plans.sh", "measure_gaps.sh"):
        code, text = go(d, script)
        assert code == 2 and "P-10000, later than P-9999" in text and "GitHub's main does not allow" in text, (script, text)
    assert _git(d, "rev-parse", "HEAD") == good and _git(d, "status", "--porcelain", "--untracked-files=no") == "" and _git(d, "rev-parse", "refs/remotes/origin/g4-d3-run") == good
    back()
    _git(d, "remote", "set-url", "origin", str(d.parent / "nowhere.git"))
    code, text = go(d)
    _git(d, "remote", "set-url", "origin", str(d.parent / "github.git"))
    assert code == 2 and "GitHub's main cannot be read" in text and "the same command again" in text, text
    # a tag called main must not win against the branch
    _git(d, "push", "-q", "-f", "origin", f"{good}:refs/tags/main")
    log.write_text(log.read_text(encoding="utf-8") + "| P-10000 | **P-9999 is withdrawn** | RECORDED 2026-12-31 |\n", encoding="utf-8")
    save(d)
    _git(d, "reset", "-q", "--hard", good)
    _git(d, "update-ref", "refs/remotes/origin/g4-d3-run", good)
    code, text = go(d)
    _git(d, "push", "-q", "origin", ":refs/tags/main")
    assert code == 2 and "P-10000, later than P-9999" in text, text
    back()
    code, text = go(d, D3_FETCH_S="0.001")
    assert code == 2 and "after 0.001 seconds" in text and "D3_FETCH_S=600" in text, text
    assert go(d, "run_smoke.sh", "--check")[0] == 0
    assert not (d / K / "run").exists()


def measured(d, touch: bool):
    """A made-up result of gap_check.py for the five plans, in measure_gaps.sh's work folder."""
    w = d / K / "gaps_work"
    shutil.rmtree(w, ignore_errors=True)
    w.mkdir()
    ts = json.loads((d / K / "trials.json").read_bytes())["trials"]
    body = made_up_gaps(d, ts, lambda t, rows: rows[0].update(word="touches") if touch and t["fault"] == "TF2" else None)
    (w / "plans.json").write_text("{}")
    (w / "paths.json").write_text(json.dumps({"sha256": GA.GC.T.sha(GA.GC.canonical(body)), "body": body}))


@way
def test_whole_way_gaps_a_closed_window_and_the_users_yes(clone):
    d, good = clone, _git(clone, "rev-parse", "HEAD")
    fresh(d, {})
    try:
        (d / K / "gaps.json").unlink()
        save(d)
        measured(d, touch=False)
        (d / K / "gaps_paths.json.gz").mkdir()                                                      # broken off between the results: nothing may look finished
        code, text = go(d, "measure_gaps.sh")
        assert code == 2 and not (d / K / "gaps.json").exists(), text
        (d / K / "gaps_paths.json.gz").rmdir()
        code, text = go(d, "measure_gaps.sh")
        assert code == 0 and "ALL GAPS IN ORDER" in text and all((d / K / f).is_file() for f in ("gaps.json", "gaps_paths.json.gz")), text
        (d / K / "gaps.json").unlink()
        measured(d, touch=True)
        code, text = go(d, "measure_gaps.sh")
        assert code == 1 and "STOP, THE USER DECIDES" in text, text
        shutil.rmtree(d / K / "gaps_work")
        save(d)
        code, text = go(d, "run_smoke.sh", "--check")
        words = re.search(r"\*\*D-3 may go on with its gaps as measured:\*\* gap file `(\w+)`, plans `(\w+)`, (\d+) named\.", text)
        assert code == 2 and words, text
        log = d / "docs/DECISION_LOG.md"
        log.write_text(log.read_text(encoding="utf-8") + gap_row(*words.groups()) + "\n", encoding="utf-8")
        save(d)
        code, text = go(d, "run_smoke.sh", "--check")                                               # the row has to be named
        assert code == 2 and "--gaps P-10000" in text, text
        code, text = go(d, "run_smoke.sh", "--gaps", "P-10000", "--check")
        assert code == 0 and "P-10000 accepts the named gaps" in text and "nothing started" in text, text
        assert go(d, "run_smoke.sh", "--gaps", "P-9999", "--check")[0] == 2
        log.write_text(log.read_text(encoding="utf-8") + gap_row(*words.groups(), name="P-10001", answer="No").replace("APPROVED by the user", "RECORDED") + "\n", encoding="utf-8")
        save(d)
        code, text = go(d, "run_smoke.sh", "--gaps", "P-10000", "--check")                          # a later no
        assert code == 2 and "P-10001, later than P-9999" in text, text
    finally:
        _git(d, "reset", "-q", "--hard", good)
        _git(d, "clean", "-q", "-f", "-d", K)
        on_github(d)


@way
def test_whole_way_the_plans(clone):
    """compile_plans.sh with a made-up compiler: good plans; a killed worker, for which the real compiler would wait for ever; an error of our own, which it ends with 0; a plan that fails the gate."""
    d, good = clone, _git(clone, "rev-parse", "HEAD")
    C, mine = "experiments/D28_g4_planner/results", ("compiler_commit.txt", "plan_check.json", "trials.json", "compile_provenance.json", "plan_summary.json")
    left = lambda: {f for f in mine if (d / K / f).exists()}  # noqa: E731

    def away():
        shutil.rmtree(d / C / "compiled/smoke_d3", ignore_errors=True)
        for f in (d / C / "compile_smoke_d3_k8x568.json", d / C / "compile_smoke_d3.log", *(d / K / f for f in (*mine, "gaps.json"))):
            f.unlink(missing_ok=True)
    try:
        away()
        save(d)
        t = datetime.datetime.now()
        code, text = go(d, "compile_plans.sh", DRY_COMPILE="silent", D3_SILENT_S="3", D3_SILENT_POLL_S="0.5")
        assert code == 3 and "no sign of the compiler for 3 seconds" in text and "No plan is at fault" in text and "plan gate" not in text, text
        assert (datetime.datetime.now() - t).total_seconds() < 120 and left() == {"compiler_commit.txt"}
        assert "nothing is written over" in go(d, "compile_plans.sh", DRY_COMPILE="ok")[1]                # nothing is made on top of a half-made set
        subprocess.run(["bash", "-c", re.search(r"(rm -rf [^,]+), then the same command", text)[1]], cwd=d, check=True)      # the way on that it prints
        p = subprocess.Popen(["bash", f"{K}/compile_plans.sh", "--approval", ROW], cwd=d, env=env(d, DRY_COMPILE="silent"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, stdin=subprocess.DEVNULL, start_new_session=True)
        said = ""
        while "waiting" not in said:
            said += p.stdout.readline()
        os.killpg(p.pid, signal.SIGINT)                                                              # Ctrl-C still reaches the compiler, and the limit does not outlive it
        said += p.communicate(timeout=60)[0]
        assert p.returncode not in (0, 3) and "An interrupted run: remove" in said and "no sign" not in said, said
        away()
        t = datetime.datetime.now()
        code, text = go(d, "compile_plans.sh", DRY_COMPILE="deaf", D3_SILENT_S="2", D3_SILENT_POLL_S="0.5")           # it would wait 90 s; killed after 10 more
        assert code == 3 and "no sign of the compiler for 2 seconds" in text and (datetime.datetime.now() - t).total_seconds() < 80, text
        away()
        code, text = go(d, "compile_plans.sh", DRY_COMPILE="own_error")
        assert code == 3 and "AN ERROR OF OUR OWN" in text and "MemoryError()" in text and "fails the plan gate" not in text and left() == {"compiler_commit.txt"}, text
        away()
        code, text = go(d, "compile_plans.sh", DRY_COMPILE="bad_gate")
        assert code == 2 and "a plan fails the plan gate: back to the user" in text and "OUR OWN" not in text, text
        away()
        code, text = go(d, "compile_plans.sh", DRY_COMPILE="ok", D3_SILENT_S="60", D3_SILENT_POLL_S="0.5")
        assert code == 0 and "Next: commit and push" in text and left() == set(mine) and "launcher:" not in text, text
    finally:
        away()
        _git(d, "reset", "-q", "--hard", good)
        on_github(d)


@way
def test_whole_way_a_torn_line_after_a_power_cut(clone):
    """The remedy of RUN_CARD.md, as it stands there: starts.py cannot read a torn last line, and the runner, which could mend it, is asked only after it."""
    d = clone
    lines = re.search(r"<!-- torn line -->\n```\n(.*?)```", (HERE / "RUN_CARD.md").read_text(encoding="utf-8"), re.S)[1]
    for torn in ("run/results/LEDGER.txt", "run/results/STARTS.txt", "logs/starts.jsonl"):
        fresh(d, {"1:28137": "killed"})
        assert go(d)[0] == 3
        j = d / K / "logs/starts.jsonl"
        j.write_text(j.read_text().splitlines(keepends=True)[0])                                      # a power cut: the launcher wrote nothing about the end
        with open(d / K / torn, "a") as f:
            f.write('{"exp": "D3F", "tid": "s28')
        code, text = go(d, PR4_BOOT="b2")
        assert code == 2 and "JSONDecodeError" in text, text
        subprocess.run(["bash", "-c", lines], cwd=d, check=True)
        assert [x for x in (d / K / "logs").glob("torn_*") if x.read_text().endswith('"s28')], "the torn file is kept"
        code, text = go(d, PR4_BOOT="b2")
        assert code == 0 and "All five tours have ended" in text and '"cause": "outside: restart"' in j.read_text(), (torn, text)


@way
def test_whole_way_with_breaks_to_five_passes(clone):
    d = clone
    fresh(d, {"1:28137": "killed", "2:28139": "vanished", "3:28143": "touching"})
    code, text = go(d)
    assert code == 3 and "start 1: outside: memory, tour s28137" in text, text
    first = (d / K / "run/results/D3F/s28135.json").read_bytes()
    code, text = go(d)
    assert code == 3 and "start 2: inside, tour s28139" in text, text
    code, text = go(d)
    assert code == 0 and "All five tours have ended" in text, text
    assert (d / K / "run/results/D3F/s28135.json").read_bytes() == first and len((d / K / "run/results/LEDGER.txt").read_text().splitlines()) == 5      # no finished tour was flown again
    assert go(d)[0] == 2
    code, text = go(d, "after_tours.sh", row=None)
    print(text)
    assert code == 0 and "READING: ALL FIVE PASSED (judges: AGREE)" in text and "verdict.py --mode smoke: exit 0" in text and "NEEDS THE WATCH" in text, text
    out = d / "experiments/D36_pilot_report/results"
    rep = json.loads((out / "d3_fault_smoke.json").read_bytes())
    errors = {k: v["error"][:200] for k, v in rep.items() if isinstance(v, dict) and "error" in v}
    print(errors)
    assert set(errors) <= {"e_carry_slip"}, errors
    x = json.loads((out / "d3_fault_smoke_reading.json").read_bytes())["per_tour"]
    assert x["s28143"]["times"]["in_contact_at_end"] is True and all("not worked out" not in str(v["times"]) for v in x.values())
    assert x["s28139"]["breaks"] == ["inside"]
    line = {x.split()[0]: x for x in text.splitlines() if re.match(r"  s281\d\d TF", x)}                 # a break is said beside its tour and in the last lines, though the word is a pass
    assert "BROKE OFF BEFORE: inside" in line["s28139"] and "BROKE OFF BEFORE: outside: memory" in line["s28137"] and "BROKE OFF" not in line["s28135"], text
    end = text[text.index("STARTS THAT BROKE OFF"):]
    assert "start 1, s28137 TF2: outside: memory" in end and "start 2, s28139 TF3: inside" in end and text.index("STARTS THAT BROKE OFF") > text.index("  s28143 TF5"), text
    # the first judge breaks off: the comparison goes on, the reading does not
    w, e = d.parent, env(d)
    (w / "empty.json").write_text("")
    c = subprocess.run([e["PR4_P"], "-B", "tools/post_pr3_lib.py", "rejudge-compare", str(out / "d3_fault_smoke_rejudge.txt"), "0", str(w / "empty.json"), "1", str(out / "d3_fault_smoke.json"), str(w / "rejudge.json")], cwd=d, env=e, capture_output=True, text=True)
    assert c.returncode == 0 and json.loads((w / "rejudge.json").read_bytes())["status"] == "NOT_COMPARED"
    c = subprocess.run([e["PR4_P"], "-B", f"{K}/reading.py", f"{K}/run/results", f"{K}/trials.json", str(w / "rejudge.json"), str(w / "empty.json"), f"{K}/logs/starts.jsonl", str(w / "reading.json")], cwd=d, env=e, capture_output=True, text=True)
    assert c.returncode == 5 and "THE USER DECIDES" in c.stdout and "NOT JUDGED: s28135, s28137, s28139, s28141, s28143" in c.stdout, c.stdout + c.stderr
    # another commit than at the start: other judges
    good = _git(d, "rev-parse", "HEAD")
    _git(d, "commit", "-q", "--allow-empty", "-m", "later")
    assert "another commit than at the first start" in go(d, "after_tours.sh", "third", row=None)[1]
    _git(d, "reset", "-q", "--soft", good)


@way
def test_whole_way_tours_fail(clone):
    d = clone
    fresh(d, {"1:28137": "twist", "1:28141": "no_stop", "1:28139": "exception"})
    assert go(d)[0] == 0
    code, text = go(d, "after_tours.sh", "second", row=None)
    print(text)
    assert code == 1 and "READING: NOT ALL PASSED" in text, text
    said = json.loads((d / "experiments/D36_pilot_report/results/second_rejudge.json").read_bytes())["why"]
    assert not any("INVALID" in x for x in said) and "NOT PASSED" in (d / "experiments/D36_pilot_report/results/second_verdict.txt").read_text()       # a program error fails its tour, not the run
    for want in ("s28137 TF2: tour FAILED; reaction AS EXPECTED", "s28141 TF4: tour FAILED; reaction NOT AS EXPECTED", "s28139 TF3: tour FAILED; reaction SAYS NOTHING", "s28143 TF5: tour PASSED"):
        assert want in text, text


@way
def test_whole_way_the_same_tour_twice_from_inside_and_given_up(clone):
    d = clone
    fresh(d, {f"{k}:28139": "vanished" for k in range(1, 7)})
    assert go(d)[0] == 3 and go(d, "run_smoke.sh", "--end")[0] == 2
    code, text = go(d)
    assert code == 3, text
    code, text = go(d)
    assert code == 4 and "tour s28139 broke off twice" in text, text
    code, text = go(d, "after_tours.sh", "incomplete", row=None)
    assert code == 6 and "READING: NOT CLEARLY FROM OUTSIDE" in text and "s28139 TF3: tour BROKE OFF" in text and "inside, inside" in text and "s28143 TF5: tour SAYS NOTHING" in text, text
    fresh(d, {"1:28137": "killed"})
    assert go(d)[0] == 3
    size = int(S4.KILL.search((d.parent / "kernel").read_text())[2])
    seen = json.loads((d / K / "logs/watch1.json").read_bytes())["processes"].values()
    assert size > 80_000_000 and not [p for p in seen if not p["ours"] and abs(p["kb"] - size) < 0.01 * size]          # no other Python on this computer can be taken for the worker, or the worker for it
    _git(d, "remote", "set-url", "origin", str(d.parent / "nowhere.git"))                          # giving up needs no internet
    code, text = go(d, "run_smoke.sh", "--end", "no time left")
    _git(d, "remote", "set-url", "origin", str(d.parent / "github.git"))
    assert code == 4 and go(d)[0] == 2, text
    code, text = go(d, "after_tours.sh", "given_up", row=None)
    assert code == 4 and "READING: INCOMPLETE" in text and "outside: memory" in text, text


@way
def test_whole_way_no_memory_at_first(clone):
    d = clone
    fresh(d, {})
    env(d)
    (d.parent / "low").write_text("MemAvailable: 1000000 kB\n")
    code, text = go(d, PR4_MEMINFO=str(d.parent / "low"), PR4_MEM_WAIT_MAX_S="0")
    assert code == 3 and "4 GB needed" in text, text
    assert go(d)[0] == 0
    h = (d / K / "logs/HEAD_at_launch.txt").read_text()
    assert h.count("head ") == 1 and f"approval {ROW}" in h and "gaps in order" in h
