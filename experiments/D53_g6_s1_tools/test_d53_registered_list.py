"""The builder of the registered lists, the independent check that shares no code with it, and the compile coverage of the other seeds. MuJoCo blocked;
nothing is compiled or started. The draws used here are test draws (880200-880239): the scrambles of the registered seeds are never computed."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import ast  # noqa: E402
from pathlib import Path  # noqa: E402
import copy  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402

import pytest  # noqa: E402

import d53_common as C  # noqa: E402
import g6_exec as X  # noqa: E402
import g6_go as GO  # noqa: E402
import g6_integrity as GI  # noqa: E402
import g6_list_check as K  # noqa: E402
import g6_registered_list as RL  # noqa: E402
import s1p2_preflight as PF  # noqa: E402
import seed_audit as SA  # noqa: E402
from test_d53_s1p2_compile import _launch, _refused, _synthetic_dev_spec  # noqa: E402
from test_d53_s1p2_compile import env as launcher_env  # noqa: E402,F401
from test_d53_s1p2_compile import U, _args  # noqa: E402

YES = "| **APPROVED (USER DECISION 2027-01-01)** |"
WORDS = ("registered lists: route camera; block B1; stage S 10 solves from seed 52200, names G6S_SEED; stage R 30 solves from seed 52210, names G6R_SEED; "
         "in the order of the seeds; caps 71 h and 418 h; marks 19 h and 37 h; memory 6 GB; disk 5 GB")
SETTINGS = {"retry_max_tour": 3, "seed_guard": "runner_seeds", "pose_log": True, "interruption_rule": "v3.1", "void_policy": "fail",
            "failure_reason_map": {"harness_exception": "OTHER", "void_start": "OTHER"}, "workers": 1}


SIGNED = {"G4": f"**G4 signed off; freeze commit {'a' * 40}.** G4 SIGNED OFF: PASS in simulation (c1 one-layer receives only, narrowed after PR2), with the limitations of the G4 "
                "report", "G5": "**G5 SIGNED OFF: PASS** for the simulation, with the limits of the report"}


def log(words=WORDS, *rows, gates=("G4", "G5"), last=YES):
    out = [f"| P-90{i} | {SIGNED[g]} {YES}" for i, g in enumerate(gates)]
    return [("log", "\n".join([*out, f"| P-960 | **G6 {words}** {last}", *rows]) + "\n")]


def go_file(decision="go"):
    data = json.dumps({"decision": decision, "system": {"settings": SETTINGS, "hold": "c1"}}).encode()
    return data, C.sha256_bytes(data)


SCRAMBLES: dict = {}


def once(rule, draw, _real=RL.PIPE.make_scramble):
    """The real scramble of a draw, computed once in this test process (a random state needs the solver)."""
    k = (rule.kind, rule.length, draw)
    if k not in SCRAMBLES:
        SCRAMBLES[k] = _real(rule, draw)
    return copy.deepcopy(SCRAMBLES[k])


@pytest.fixture
def ready(monkeypatch, tmp_path):
    """Everything the draft demands is there; the go result and the compared code are made up, the draws are test draws."""
    data, sha = go_file()
    monkeypatch.setattr(GO, "PLANNED", {})
    monkeypatch.setattr(RL.PIPE, "make_scramble", once)
    monkeypatch.setattr(RL, "go_result", lambda reg: (json.loads(data), sha, []))
    monkeypatch.setattr(GO, "start_problems", lambda doc, reg: [])
    monkeypatch.setattr(C, "DRAW_OFFSET", 828000)
    monkeypatch.setattr(K, "DRAW", 828000)
    monkeypatch.setattr(SA, "REGISTRY", tuple(e for e in SA.REGISTRY if not (e.space == "draw" and e.lo <= 880200 <= e.hi)))
    return {"go": data, "tmp": tmp_path}


def make(stage, texts=None, **kw):
    return RL.build(stage, texts=texts or log(), choices_pid="P-960", reg_path="none", **kw)


@pytest.fixture
def pair(ready):
    """A finished list of S and one of R (route camera)."""
    s, miss = make("S")
    assert miss == []
    f = ready["tmp"] / "S.json"
    f.write_bytes(RL.to_bytes(s))
    r, miss = make("R", stage_s_list=f)
    assert miss == []
    return {**ready, "s": s, "r": r, "f": f}


# ---- the two finished lists ------------------------------------------------------------------------------------------------------
def test_both_lists_follow_the_draft_and_pass_the_independent_check(pair):
    s, r = pair["s"], pair["r"]
    assert (len(s["trials"]), len(r["trials"]), s["config"]["compute_cap_h"], r["config"]["compute_cap_h"]) == (10, 30, 71, 418)
    assert [t["tid"] for t in s["trials"]][::9] == ["G6S_52200", "G6S_52209"] and [t["seed"] for t in r["trials"]] == list(range(52210, 52240))
    assert s["start_source"] == "camera" and all(t["plan"] is None and t["solution"] is None and t["scramble"]["moves"] for t in s["trials"] + r["trials"])
    assert r["stage_s_registered_list_sha256"] == GI.registered_list_sha256(s) == K.list_sha256(s) and K.list_sha256(r) == GI.registered_list_sha256(r)
    assert K.check(s, "S", pair["go"]) == [] == K.check(r, "R", pair["go"], s)
    again, _ = make("R", stage_s_list=pair["f"])                              # the same inputs, the same bytes
    for (kind, length, draw), sc in list(SCRAMBLES.items())[-4:]:             # also when the solver runs again for a random state
        assert once.__defaults__[0](RL.PIPE.DrawRule(kind, 0, length), draw) == sc
    assert RL.to_bytes(again) == RL.to_bytes(r) and not re.search(rb"20\d\d-\d\d|/mnt/|C:", RL.to_bytes(r))


def test_a_finished_camera_list_is_accepted_and_still_cannot_be_started_today(pair, monkeypatch):
    from rubiknetic.g6 import seq_tour_adapter as STA
    for d in (pair["s"], pair["r"]):
        with pytest.raises(X.Refusal, match="no G6 pre-registration is frozen"):
            X.load_g6_trials(d)
        assert any("cannot read a cube" in p for p in X.CR.start_problems(d, STA.SeqTourG6Executor))          # the real executor; G5 owes five parts
    monkeypatch.setattr(X, "G6_FROZEN", True)
    doc, info = X.load_g6_trials(pair["s"])                                     # as after the freeze: a list without plans is a list like any other
    assert len(info["blocks"]) == 10 and doc["plan_hashes"] == {} and all(b["solution"] is None for b in info["blocks"].values())


@pytest.mark.parametrize("change,needle", [
    (lambda d: d["trials"].pop(), "9 solves, the draft says 10"), (lambda d: d["config"].update(compute_cap_h=70), "cap 70 h"),
    (lambda d: d["config"].update(workers=2), "workers 2"), (lambda d: d["config"].update(interruption_rule=None), "no interruption rule"),
    (lambda d: d["config"].update(pose_log=False), "pose log is not on"), (lambda d: d["config"].update(retry_max_tour=10), "retry budget 10"),
    (lambda d: d["config"].update(min_free_mem_gb=4), "memory 4 GB"), (lambda d: d["config"].update(void_policy="exclude"), "void starts"),
    (lambda d: d["config"].update(go_result_sha256="0" * 64), "not the one the list names"), (lambda d: d["config"].update(seed_guard="dev"), "preparation solves"),
    (lambda d: d["trials"][3].update(hold="straddle"), "hold are not"), (lambda d: d["trials"][3].update(r=1), "draw rule or draw"),
    (lambda d: d["trials"][3].update(plan="x.json"), "holds a solution or a plan"), (lambda d: d["trials"].reverse(), "not consecutive"),
    (lambda d: d["trials"][3].update(scramble=d["trials"][4]["scramble"]), "not the one of its draw"),
    (lambda d: d["trials"][3]["scramble"]["cubie"]["cp"].reverse(), "disagree"), (lambda d: d.update(block=""), "no block"),
    (lambda d: d["trials"][3].update(tid="G6S_52200"), "used twice"), (lambda d: d.update(mode="preview"), "not a finished"),
    (lambda d: d["trials"][3].update(scramble={"cubie": {"cp": list(range(8)), "co": [0] * 8, "ep": list(range(12)), "eo": [0] * 12}, "moves": ""}), "nothing to solve"),
    (lambda d: d.update(skipped_draws=[{"seed": 1}]), "redraws"), (lambda d: [t.update(seed=t["seed"] - 100) for t in d["trials"]], "outside 52200-52999")])
def test_the_independent_check_finds_each_change(pair, change, needle):
    d = copy.deepcopy(pair["s"])
    change(d)
    assert any(needle in p for p in K.check(d, "S", pair["go"])), K.check(d, "S", pair["go"])


def test_the_independent_check_of_stage_r_looks_at_its_partner(pair):
    s, r, go = pair["s"], pair["r"], pair["go"]
    assert "needed to check" in K.check(r, "R", go)[-1]
    other = copy.deepcopy(s)
    other["config"]["compute_cap_h"] = 72
    assert any("SHA-256 of the stage S list is wrong" in p for p in K.check(r, "R", go, other))
    assert any("did not say go" in p for p in K.check(r, "R", go_file("stop")[0], s))
    x = copy.deepcopy(r)
    x["trials"][5]["scramble"]["cubie"]["eo"] = [1] * 12
    assert any("state is not the one of its draw" in p for p in K.check(x, "R", go, s))


def test_the_check_shares_no_code_with_the_builder_and_its_numbers_stand_in_the_draft():
    src = (C.HERE / "g6_list_check.py").read_text(encoding="utf-8")
    names = {n.name.split(".")[0] for x in ast.walk(ast.parse(src)) if isinstance(x, ast.Import) for n in x.names} | {
        x.module.split(".")[0] for x in ast.walk(ast.parse(src)) if isinstance(x, ast.ImportFrom)}
    assert names == {"__future__", "argparse", "hashlib", "json", "sys", "pathlib", "numpy"}
    v3 = (C.D49 / "PHASE_6_G6_PREREGISTRATION_DRAFT_v3_1.md").read_text(encoding="utf-8")
    v2 = (C.D49 / "PHASE_6_G6_PREREGISTRATION_DRAFT_v2.md").read_text(encoding="utf-8")
    for words in ("| **Stage S** | 10 registered short solves", "| **Stage R** | 30 registered solves", "71 h for stage S, 418 h for stage R", "at least 6 GB available",
                  "**It holds no solution and no plan, and it allows no redraw.**"):
        assert words in v3, words
    assert "52200-52999 registered (stages S and R disjoint, contiguous)" in v2 and "takes draw d_i = s_i + ⟦G-7 v2.1: 700000⟧" in v2 and 'void_policy: "fail"' in v2


def test_the_checks_own_cube_agrees_with_the_projects():
    from rubiknetic.cube_logic.cubie import SOLVED
    from rubiknetic.cube_logic.notation import parse, to_string
    from rubiknetic.cube_logic.scramble import random_scramble
    from rubiknetic.g6.cube import uniform_random_state
    for d in range(880900, 880940):
        m = K.draw_moves(d)
        c, u = SOLVED.apply_all(parse(m)), uniform_random_state(d)
        assert m == to_string(random_scramble(10, d)) and K.turn(K.HOME, m) == (list(c.cp), list(c.co), list(c.ep), list(c.eo))
        assert K.draw_state(d) == (list(u.cp), list(u.co), list(u.ep), list(u.eo))


# ---- nothing is written while something is missing ----------------------------------------------------------------------------------
def test_every_missing_item_is_named_and_nothing_is_written(monkeypatch, tmp_path, capsys):
    """The state of today: no go result, planned code open, no row, no sign-off."""
    monkeypatch.setattr(C, "decision_log_texts", lambda *a, **k: [("log", "")])
    monkeypatch.setattr(GO, "registry_of_record", lambda: tmp_path / "none.jsonl")
    out = tmp_path / "R.json"
    assert RL.main(["--stage", "R", "--choices", "P-960", "--out", str(out)]) == 2 and not out.exists()
    err = capsys.readouterr().err
    for w in ("camera route", "G-32", "G-9", "P-960 is not a row", "G4 is not signed off", "no go result", "stage S list"):
        assert w in err, w


@pytest.mark.parametrize("texts,needle", [
    (log(gates=("G5",)), "G4 is not signed off"), (log(gates=("G4",)), "G5 is not signed off"),
    (log(WORDS, f"| P-970 | **G4 signed off again, by mistake** {YES}"), "G4 is not signed off"),       # a second row that begins like a sign-off
    (log(last="| **APPROVED (USER STANDING APPROVAL, P-214)** |"), "own yes"), (log(WORDS.replace("; disk 5 GB", "")), "does not state the open values"),
    (log(WORDS + "; " + WORDS), "does not state the open values once"), (log(WORDS.replace("52210", "52250")), "contiguous"),
    (log(WORDS.replace("52200", "52100").replace("52210", "52110")), "outside the registered seeds"), (log(WORDS.replace("G6R", "G6S")), "different names")])
def test_a_wrong_or_missing_row_stops_the_builder(ready, texts, needle):
    doc, miss = make("S", texts)
    assert any(needle in m for m in miss), miss
    assert doc["mode"] == "preview" and "scramble" not in json.dumps(doc) or "HIDDEN" in json.dumps(doc)


def test_stop_means_no_stage_r_and_the_partner_list_must_fit(pair, monkeypatch):
    other = copy.deepcopy(pair["s"])
    other["config"]["compute_cap_h"] = 72
    pair["f"].write_bytes(RL.to_bytes(other))
    assert any("['config'] differ" in m for m in make("R", stage_s_list=pair["f"])[1])
    assert any("--stage-s-list is needed" in m for m in make("R")[1])
    data, sha = go_file("stop")
    monkeypatch.setattr(RL, "go_result", lambda reg: (json.loads(data), sha, []))
    assert any("no stage R under this plan" in m for m in make("R", stage_s_list=pair["f"])[1]) and make("S")[1] == []


def test_a_value_that_the_runner_refuses_is_not_written(ready):
    """The numbers of the row are not corrected by the builder; the runner's own estimate speaks."""
    assert any("compute_cap_h 10" in m for m in make("S", log(WORDS.replace("caps 71 h", "caps 10 h")))[1])
    s = make("S", log(WORDS.replace("stage R 30", "stage R 20")))[0]
    f = ready["tmp"] / "s.json"
    f.write_bytes(RL.to_bytes(s))
    assert any("needs 30 solves" in m for m in make("R", log(WORDS.replace("stage R 30", "stage R 20")), stage_s_list=f)[1])


def test_a_preview_marks_what_is_missing_hides_the_scrambles_and_never_starts(ready, monkeypatch, capsys):
    monkeypatch.setattr(C, "decision_log_texts", lambda *a, **k: log(gates=("G4",)))
    monkeypatch.setattr(GO, "registry_of_record", lambda: ready["tmp"] / "none.jsonl")
    out = ready["tmp"] / "preview.json"
    assert RL.main(["--stage", "S", "--choices", "P-960", "--out", str(out), "--preview"]) == 1
    d = json.loads(out.read_text())
    assert d["mode"] == "preview" and d["PREVIEW_ONLY"] and "G5 is not signed off" in d["missing"][0] and all("HIDDEN" in t["scramble"] for t in d["trials"])
    assert K.check(d, "S", ready["go"]) == ["not a finished registered list (a preview, or a value is missing)"]
    monkeypatch.setattr(X, "G6_FROZEN", True)
    monkeypatch.setattr(X, "REAL_EXECUTION_ENABLED", True)
    for mode in ("smoke", "scored"):
        for doc in (d, {**d, "mode": mode}):                                   # not even with the mode changed by hand
            f = ready["tmp"] / "x.json"
            f.write_text(json.dumps(doc))
            assert X.main([mode, "--trials", str(f), "--out", str(ready["tmp"] / "run"), "--approval", "P-1"]) == X.EXIT_REFUSED
    assert not (ready["tmp"] / "run").exists()
    assert RL.main(["--stage", "S", "--choices", "P-960", "--out", str(out), "--preview"]) == 2       # never overwritten


# ---- pinned code ----------------------------------------------------------------------------------------------------------------------
def test_the_new_files_are_no_pinned_code():
    """So they, or a later change of them, cannot void a preparation solve."""
    new = {f"experiments/D53_g6_s1_tools/{f}" for f in ("g6_registered_list.py", "g6_list_check.py", "s1p2_compile.sh", "s1p2_preflight.py", "s1_trial_list.py")}
    assert all((C.REPO / f).is_file() for f in new)
    assert not new & (set(GO.solve_files()) | set(GI.pinned_code_files()) | set(GI.code_hashes()) | set(GO.code_now()))
    for f in GO.solve_files():                                                 # and no pinned file uses them
        if f.endswith(".py"):
            assert not re.search(r"(import|from)\s+(g6_registered_list|g6_list_check|s1p2_preflight|s1_trial_list)", (C.REPO / f).read_text(encoding="utf-8")), f


# ---- compile coverage -------------------------------------------------------------------------------------------------------------------
def pins(tmp, specs, name="p.json"):
    f = tmp / name
    f.write_text(json.dumps(PF.make_pins(specs, f)))
    return f


def test_every_seed_of_the_draft_is_covered_with_its_own_draw_rule(tmp_path):
    short, long = PF.rule_for("random_moves"), PF.rule_for("uniform_state")
    assert PF.rules() == {**dict.fromkeys((52000, 52001, 52002, 52010, 52100, 52101, 52102), short), 52003: long}
    specs = [_synthetic_dev_spec(tmp_path / f"{s}.json", s, draw_rule=r) for s, r in PF.rules().items()]
    assert PF.check_pins(pins(tmp_path, specs))[0] == []
    wrong = _synthetic_dev_spec(tmp_path / "w.json", 52003)                     # a long solve with the short rule
    assert any("is not the draft's" in p for p in PF.check_pins(pins(tmp_path, [wrong], "w_pins.json"))[0])


def test_registered_plans_need_the_users_row_with_route_paper(tmp_path):
    paper, probs = RL.read_choices(log(WORDS.replace("route camera", "route paper")), "P-960")
    camera, _ = RL.read_choices(log(), "P-960")
    assert probs == [] and len(PF.rules(paper)) == 8 + 40 and len(PF.rules(camera)) == 8
    s = [_synthetic_dev_spec(tmp_path / f"{x}.json", x, draw_rule=PF.rules(paper)[x]) for x in paper["seeds_R"]]
    f = pins(tmp_path, s)
    assert PF.check_pins(f, choices=paper)[0] == [] and PF.check_pins(f, choices=camera)[0] and PF.check_pins(f)[0]


@pytest.mark.parametrize("last,needle", [("| **APPROVED (USER STANDING APPROVAL, P-214)** |", "is not an approval"), ("| **APPROVED** |", "own yes"), ("|", "own yes"),
                                         ("| **APPROVED (USER DECISION 2027-01-01) unless PR3 fails** |", "is not an approval"), ("| **OPEN** |", "is not an approval")])
def test_the_launcher_asks_for_the_users_own_yes(launcher_env, last, needle):
    e, p = launcher_env
    f = p["root"] / "docs" / "DECISION_LOG.md"
    f.write_text(f.read_text() + f"| P-964 | **G6: compile approved; pins {p['sha']}** {last}\n")
    U.git(p["root"], "commit", "-qam", "row")
    _refused(_launch(_args(p, approval="P-964"), e), p, needle)


def test_the_launcher_refuses_a_doubled_row_and_hands_the_choices_on(launcher_env):
    e, p = launcher_env
    f = p["root"] / "docs" / "DECISION_LOG.md"
    f.write_text(f.read_text() + f"| P-960 | **G6: withdrawn, pins {p['sha']}** {YES}\n")
    U.git(p["root"], "commit", "-qam", "row")
    _refused(_launch(_args(p), e), p, "more than one row")
    f.write_text(f.read_text().rsplit("| P-960 |", 1)[0])
    U.git(p["root"], "commit", "-qam", "back")
    _refused(_launch([*_args(p)[:-1], "--choices", "P-977", _args(p)[-1]], e), p, "P-977 is not a row")


def test_plan_files_are_made_only_for_seeds_the_user_approved(tmp_path, monkeypatch):
    """Planning shows the scramble. Made here for a test draw; the real preparation seeds are not planned."""
    row = lambda s: [("log", f"| P-950 | **G6: preparation seeds {s} approved** {YES}\n")]  # noqa: E731
    with pytest.raises(ValueError, match="no approval|not a row"):
        PF.make_specs([52000], "P-951", tmp_path, row("52000"))
    with pytest.raises(ValueError, match="does not quote"):
        PF.make_specs([52000, 52001], "P-950", tmp_path, row("52000"))
    with pytest.raises(ValueError, match="no preparation seed"):
        PF.make_specs([52200], "P-950", tmp_path, row("52200"))
    assert not list(tmp_path.iterdir())
    monkeypatch.setattr(C, "DRAW_OFFSET", 828900)
    (f,) = PF.make_specs([52000], "P-950", tmp_path, row("52000"))
    g = json.loads(f.read_text())["g6"]
    assert f.name == "spec_880900.json" and g["status"] == "PLANNED_NOT_COMPILED" and g["solver"]["length"] == 10
    assert PF.check_pins(pins(tmp_path, [f]))[0] == []


def test_the_estimates_of_the_launcher_are_the_stated_ones():
    text = (C.HERE / "s1p2_compile.sh").read_text(encoding="utf-8")
    h = {k: [round(n * o * s / 3600, 1) for s in (24.2, 32.2)] for k, n, o in (("3s", 3, 50.4), ("L", 1, 99.35), ("M", 1, 50.4), ("S", 10, 50.4), ("R", 30, 99.35))}
    assert h == {"3s": [1.0, 1.4], "L": [0.7, 0.9], "M": [0.3, 0.5], "S": [3.4, 4.5], "R": [20.0, 26.7]}
    assert "3 short plans 1.0-1.4 CPU-h, 1 long 0.7-0.9, 1 machine check 0.3-0.5, stage S (10) 3.4-4.5, stage R (30) 20-27" in text and "ESTIMATE" in text
    d = C.REPO / "experiments/D28_g4_planner/results/compiled/pilot_d10"
    kb = sum(f.stat().st_size for f in d.glob("seq_*.json")) / 1000 / sum(len(json.loads(f.read_text())["ops"]) for f in d.glob("seq_*.json"))
    assert 3.9 < kb < 4.7 and round(50 * 4.3 / 1000, 1) == 0.2 and round(99 * 4.3 / 1000, 1) == 0.4 and round((10 * 50 + 30 * 99) * 4.3 / 1000) == 15


def test_the_route_is_part_of_the_pinned_hash():
    assert "start_source" in GI.G29_TIE_FIELDS                                  # hashed when present; tested in test_d49_camera_run.py


def test_the_row_offered_to_the_user_is_the_one_the_builder_reads():
    text = (C.D49 / "G6_OPEN_CHOICES_LISTS_2026-12-24.md").read_text(encoding="utf-8")
    (row,) = re.findall(r"^`(\| P-NNN \| \*\*G6 registered lists.*\|)`$", text, flags=re.M)
    ch, probs = RL.read_choices([("log", row.replace("P-NNN", "P-960").replace("yyyy-mm-dd", "2027-01-01") + "\n")], "P-960")
    assert probs == [] and WORDS in row and (ch["route"], ch["seeds_S"][0], ch["seeds_R"][-1], ch["mark_R"]) == ("camera", 52200, 52239, 37)
    assert RL.read_choices([("log", row.replace("P-NNN", "P-960") + "\n")], "P-960")[0] is None              # as printed there it approves nothing
    for kb, mb in ((150 * 4.3, "0.6 MB"), (99 * 4.3, "0.4 MB"), (50 * 4.3, "0.2 MB"), (500 * 4.3, "2 MB"), (30 * 99 * 4.3, "13 MB")):
        assert f"{kb / 1000:.1f} MB" == mb or f"{round(kb / 1000)} MB" == mb, (kb, mb)
        assert mb in text


# ---- the words that sign a gate off (item I) --------------------------------------------------------------------------------------------------------
def test_the_exact_words_sign_off_g5_and_nothing_passes_by_accident(capsys):
    good = f"| P-900 | **G5 SIGNED OFF: PASS** for the simulation, with the limits of the report {YES}"
    ask = lambda *rows, g="G5": RL.signed_off([("log", "\n".join(rows) + "\n")], g)  # noqa: E731
    assert ask(good) and ask("| P-1 | something else | **RECORDED** |", good)
    for bad in ("", f"| P-900 | **G5 is NOT signed off** {YES}", f"| P-900 | **G5 NOT SIGNED OFF: PASS not reached** {YES}", f"| P-900 | **G5 SIGNED OFF: FAIL** {YES}",
                f"| P-900 | **G6: stages S and R start after G5 SIGNED OFF: PASS** {YES}", f"| P-900 | **Proposal.** Once G5 is signed off, G6 may start {YES}",
                good.replace("G5", "G4"), good.replace("G5", "G15"), good.replace("APPROVED", "PROPOSED"), good.replace("(USER DECISION 2027-01-01)", "(USER STANDING APPROVAL, P-214)"),
                good.replace(YES, "|"), "  " + good, good.replace("PASS**", "PASSABLE**"), good.replace("**G5 SIGNED", "**(draft) G5 SIGNED"),
                good.replace(" for the", " unless PR3 fails, for the")):
        assert not ask(bad), bad
    for more in (good, f"| P-900 | another row {YES}", good.replace("P-900", "P-901").replace("PASS", "FAIL")):
        assert not ask(good, more), more                                    # said twice, a number used twice, or a second row that begins like a sign-off
    capsys.readouterr()
    assert ask(good, "| P-901 | **G5 sign-off withdrawn** after an error | **RECORDED** |") and "WARNING: row P-901" in capsys.readouterr().err       # only a warning (review A1)
    assert not ask(good.replace("**G5", "WITHDRAWN **G5"))                  # taken back in its own row
    freeze = "a" * 40
    g4 = f"| P-900 | {SIGNED['G4']} {YES}"
    assert ask(g4, g="G4") and not ask(g4.replace(freeze, "a" * 39), g="G4") and not ask(g4.replace("G4 signed off;", "G4 not signed off;"), g="G4")
    text = (C.D49 / "G6_OPEN_CHOICES_LISTS_2026-12-24.md").read_text(encoding="utf-8")
    (row,) = re.findall(r"^`(\| P-NNN \| \*\*G5.*\|)`$", text, flags=re.M)
    assert not ask(row) and ask(row.replace("P-NNN", "P-900").replace("yyyy-mm-dd", "2027-01-01"))           # the row offered in the document


def test_the_old_plan_command_refuses_g6_seeds(tmp_path, capsys):
    """It uses one fixed solver setting; the draft asks for the rule of each stage (item H)."""
    import g6_pipeline as P
    base = ["spec", "--kind", "random_moves", "--length", "10", "--offset", "700000"]
    for s in (52000, 52010, 52100, 52200, 52999):
        out = tmp_path / f"{s}.json"
        assert P.main([*base, "--seed", str(s), "--out", str(out)]) == 2 and not out.exists()
        assert "s1p2_preflight.py specs" in capsys.readouterr().err
    assert P.main(["spec", "--kind", "random_moves", "--length", "4", "--offset", "842000", "--seed", "38930", "--out", str(tmp_path / "dev.json")]) == 0
    assert "one fixed solver setting" in capsys.readouterr().out


# the one agreed text of the G4 sign-off row: FREEZE_COMMIT_EDITS.md section 2.10 on g4-freeze-r3 (ad2f1dd7); only number, commit and date are filled in
G4_ROW = ("| P-NNN | **G4 signed off; freeze commit FULL-40-CHARACTER-COMMIT.** G4 SIGNED OFF: PASS in simulation (c1 one-layer receives only, narrowed after PR2), "
          "with the limitations of the G4 report | **APPROVED (USER DECISION yyyy-mm-dd)** |")


def launcher_accepts(row: str) -> bool:
    """The real lines of ``s1_compile.sh`` that look for the sign-off row, run on this text (one row or a whole log)."""
    import subprocess
    text = (C.D49 / "s1_compile.sh").read_text(encoding="utf-8")
    rule = text[text.index("AGREED="):text.index("\n}\n", text.index("signoff_of() {")) + 3]
    assert "SIGNOFF=$(signoff_of <<< \"$LOG_TEXT\")" in text
    r = subprocess.run(["bash", "-c", f"{rule}\nLOG_TEXT=$(cat)\nSIGNOFF=$(signoff_of <<< \"$LOG_TEXT\")\n[ -n \"$SIGNOFF\" ]"], input=row + "\n", text=True, timeout=20)
    return r.returncode == 0


def test_the_three_checks_accept_the_agreed_g4_row_and_nothing_near_it():
    from rubiknetic.g6 import g4_freeze as FZ
    template = G4_ROW.replace("P-NNN", "P-1").replace("FULL-40-CHARACTER-COMMIT", "a" * 40).replace("yyyy-mm-dd", "2027-01-01")
    assert FZ.SIGNOFF_TEXT["G4"].fullmatch(template) and not any(FZ.SIGNOFF_TEXT["G4"].fullmatch(template[:i] + "~" + template[i + 1:]) for i in range(len(template)))
    commit = "0123456789abcdef0123456789abcdef01234567"                         # made up
    row = G4_ROW.replace("P-NNN", "P-900").replace("FULL-40-CHARACTER-COMMIT", commit).replace("yyyy-mm-dd", "2027-01-01")
    checks = {"builder": lambda r: RL.signed_off([("log", r + "\n")], "G4"), "freeze pin": lambda r: not FZ.signoff_row_problems(r, "P-900", commit), "launcher": launcher_accepts}
    assert {k: f(row) for k, f in checks.items()} == dict.fromkeys(checks, True)
    refused = {"not signed off": row.replace("G4 signed off", "G4 is NOT signed off"), "both forms negated": row.replace("G4 signed off", "G4 NOT signed off").replace("SIGNED OFF: PASS", "NOT SIGNED OFF"),
               "no commit": row.replace(commit, ""), "short commit": row.replace(commit, commit[:12]), "template": G4_ROW,
               "fail": row.replace("G4 signed off; freeze", "G4 NOT PASSED; freeze").replace("SIGNED OFF: PASS", "SIGNED OFF: FAIL"),
               "signed off and FAIL": row.replace("SIGNED OFF: PASS", "SIGNED OFF: FAIL")}
    for name, r in refused.items():
        assert {k: f(r) for k, f in checks.items()} == dict.fromkeys(checks, False), name


def test_a_real_start_of_a_camera_list_asks_for_g5_and_for_a_real_reader():
    import g6_camera_g5 as G5
    import real_start as RSTART
    real = type("E", (), {"camera_side": G5.Side, "run_camera_tour": staticmethod(G5.run_camera_tour)})()
    fake = type("F", (), {"camera_side": type("S", (), {"STAND_IN": True}), "run_camera_tour": None, "STAND_IN": True})()
    row = f"| P-900 | **G5 SIGNED OFF: PASS** for the simulation, with the limits of the report {YES}\n"
    ask = lambda doc, ex, text="": RSTART.camera_gate(doc, ex, [("log", text)])  # noqa: E731
    cam = {"start_source": "camera", "mode": "scored"}
    assert any("G5 is not signed off" in p for p in ask(cam, real)) and not any("not signed off" in p for p in ask(cam, real, row))
    assert any("G5 is not signed off" in p for p in ask(cam, real, row.replace("SIGNED", "NOT SIGNED")))
    owed = ask(cam, real, row)                                                                 # the sign-off alone is not enough
    assert len(owed) == 6 and [sum(w in p for p in owed) for w in ("G5 has not delivered", "built, not connected: the guarded separate process")] == [5, 1]
    for mode in ("smoke", "scored"):
        assert any("stand-in" in p for p in ask({**cam, "mode": mode}, fake, row))             # never in a real start, whatever the mode
    assert ask({"mode": "scored"}, fake) == [] and "probs += camera_gate(doc, executor, texts)" in Path(RSTART.__file__).read_text(encoding="utf-8")
