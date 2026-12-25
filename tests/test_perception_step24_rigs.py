"""D47 step 24: several camera setups one after the other. The program that watches is tested with small stand-in programs; no picture, no MuJoCo, no result of the trial is needed."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parents[1] / "experiments/D47_g5_perception"
sys.path.insert(0, str(HERE))
import step18_render_plan as P  # noqa: E402
import step20_pictures as PI  # noqa: E402
import step24_gate as G  # noqa: E402
import step24_pictures as PN  # noqa: E402
import step24_plan as PL  # noqa: E402
import step24_poses as PO  # noqa: E402
import step24_run as RN  # noqa: E402
import step24_score as SC  # noqa: E402
import step24_verdict as V  # noqa: E402

PASS = {"outcome": "PASS", "d5": {"status": "CALIBRATED"}, "plan_camera_lines_decide_nothing": {"all_met": True}}
OUT = {"PASS": PASS, "BROKEN": {**PASS, "plan_camera_lines_decide_nothing": {"all_met": False}}, "FAIL": {**PASS, "outcome": "FAIL", "d5": {"status": "NOT_CALIBRATED"}},
       "SERIOUS": {**PASS, "outcome": "FAIL, SERIOUS"}, "NONE": {**PASS, "outcome": "NO READING"}}
# writes what a step has to write, notes that it has run, then does what the test asks for
CHILD = """
import json, os, signal, sys, time
home, names, content, log, what = sys.argv[1], json.loads(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5]
open(log, "a").write(sys.argv[6] + "\\n")
if what == "die": os.kill(os.getpid(), signal.SIGKILL)
if what == "slow": time.sleep(60)
if what == "later": sys.exit(3)
if what == "bad": sys.exit(1)
for x in names[:-1] if what == "missing" else names: open(os.path.join(home, x), "w").write(content)
if what == "die after": os.kill(os.getpid(), signal.SIGKILL)
"""


class Bench:
    """A trial in a scratch folder. ``plan``: {(rig, step): [what to do the first time, the second time, ...]}"""

    def __init__(self, tmp, outcomes=("PASS",) * 3, plan=None, **kw):
        self.tmp, self.outcomes, self.plan, self.log = tmp, outcomes, plan or {}, tmp / "ran.txt"
        (tmp / "poses.json").write_text("{}")
        self.trial = PL.Trial("T", (1, 2, 3)[:len(outcomes)], tmp / "poses.json", tmp / "out", tmp / "summary.json", **{"max_hours": 1.0, **kw})

    def command(self, _, n, step):
        seen = self.ran().count(f"{n} {step}")
        todo = self.plan.get((n, step), [])
        names = RN.outputs(step)
        names = [x for x in names if x != RN.last_file(step)] + [RN.last_file(step)]
        return [sys.executable, "-c", CHILD, str(self.trial.rig(n)), json.dumps(names), json.dumps(OUT[self.outcomes[n]]) if step == "score" else f"{n} {step}", str(self.log), todo[seen] if seen < len(todo) else "", f"{n} {step}"]

    def ran(self):
        return self.log.read_text().splitlines() if self.log.exists() else []

    def run(self, code="aaaaaaa", **kw):
        return RN.Runner(self.trial, code, self.command, beat=0.05, **kw).run(SC.summary)

    def stops(self, want, code="aaaaaaa", match=None, **kw):
        with pytest.raises(RN.Stop, match=match) as e:
            self.run(code, **kw)
        assert e.value.code == want


ALL = [f"{n} {s}" for n in range(3) for s in RN.STEPS]


def test_three_rigs_from_the_first_to_the_last_step(tmp_path):
    b = Bench(tmp_path)
    r = b.run()
    assert b.ran() == ALL and r["outcome"] == "ALL ACCEPTED AND GOOD" and json.loads(b.trial.summary.read_text())["outcomes"] == ["PASS"] * 3
    assert set(r["seconds_per_rig"][2]) == set(RN.STEPS)
    b.stops(RN.REFUSED, match="finished")
    assert b.ran() == ALL


def test_a_killed_step_is_started_again_and_nothing_else(tmp_path):
    b = Bench(tmp_path, plan={(1, "pictures-1"): ["die"], (1, "verdict"): ["die"]})
    b.stops(RN.LATER)
    b.stops(RN.LATER)
    assert b.run()["starts"] == 3
    assert sorted(b.ran()) == sorted([*ALL, "1 pictures-1", "1 verdict"])


def test_a_written_verdict_is_never_made_again(tmp_path):
    b = Bench(tmp_path, plan={(0, "verdict"): ["die after"]})            # written, then the process dies: the verdict counts
    b.run()
    assert b.ran().count("0 verdict") == 1


def test_power_failure_after_the_verdict_was_written(tmp_path):
    b = Bench(tmp_path, plan={(0, "score"): ["die"]})
    b.stops(RN.LATER)
    f = b.trial.folder / "journal.jsonl"                                 # take away everything after the start of the verdict
    lines = f.read_bytes().splitlines(keepends=True)
    k = max(i for i, x in enumerate(lines) if b'"begin"' in x and b'"verdict"' in x)
    f.write_bytes(b"".join(lines[:k + 1]) + b'{"event": "do')            # and half a line
    b.trial.folder.joinpath("alive.json").write_text('{"seconds": 40.0}')
    r = b.run()
    assert b.ran().count("0 verdict") == 1 and r["steps_lost_or_repeated"] == 1
    assert [x for x in RN.Journal(f).of("done") if x["step"] == "verdict"][0]["found"] is True and RN.Journal(f).of("lost")[0]["seconds"] == 40.0


def test_the_end_comes_at_once_after_an_accepted_bad_rig(tmp_path):
    b = Bench(tmp_path, ("PASS", "SERIOUS", "PASS"))
    r = b.run()
    assert r["outcome"] == "SERIOUS" and b.ran() == ALL[:10] and r["outcomes"] == ["PASS", "FAIL, SERIOUS", None]


def test_a_failed_step_needs_a_repair_that_was_read_and_only_one(tmp_path):
    b = Bench(tmp_path, plan={(0, "verdict"): ["bad", "bad"]})
    b.stops(RN.FAILED, match="exit 1")
    b.stops(RN.REFUSED, match="second reader")
    b.stops(RN.FAILED, code="bbbbbbb")
    b.stops(RN.REFUSED, code="ccccccc", match="no second one")
    assert b.ran().count("0 verdict") == 2


def test_one_repair_goes_on(tmp_path):
    b = Bench(tmp_path, plan={(0, "pictures-2"): ["missing"]})
    b.stops(RN.FAILED, match="missing")
    (b.trial.rig(0) / RN.PL.saved(2)[0]).unlink()
    assert b.run("bbbbbbb")["codes"] == ["aaaaaaa", "bbbbbbb"]


def test_not_now_too_slow_too_many_starts_too_many_hours(tmp_path):
    b = Bench(tmp_path / "a", plan={(0, "pictures-0"): ["later"] * 9}, max_starts=2) if (tmp_path / "a").mkdir() is None else None
    b.stops(RN.LATER)
    b.stops(RN.LATER)
    b.stops(RN.LIMIT, match="2 starts")
    (tmp_path / "b").mkdir()
    b = Bench(tmp_path / "b", plan={(0, "pictures-0"): ["slow"]})
    b.stops(RN.FAILED, match="longer than 1 s", seconds={**RN.SECONDS, "pictures-0": 1})
    (tmp_path / "c").mkdir()
    b = Bench(tmp_path / "c", plan={(0, "score"): ["die"]}, max_hours=1.0)
    b.stops(RN.LATER)
    RN.Journal(b.trial.folder / "journal.jsonl").write(event="lost", rig=0, step="score", seconds=3600.0)
    b.stops(RN.LIMIT, match="hours")


def test_changed_files_and_a_changed_journal_are_noticed(tmp_path):
    b = Bench(tmp_path, plan={(1, "verdict"): ["die"] * 3})
    b.stops(RN.LATER)
    f = b.trial.rig(0) / PL.VERDICT
    old = f.read_text()
    f.write_text("changed")
    b.stops(RN.REFUSED, match="not the file that was saved")
    f.write_text(old)
    b.stops(RN.LATER)
    b.trial.poses.write_text('{"other": 1}')
    b.stops(RN.REFUSED, match="lists")
    j = b.trial.folder / "journal.jsonl"
    j.write_bytes(j.read_bytes().replace(b'"rig": 0', b'"rig": 2', 1))
    b.stops(RN.REFUSED, match="journal is damaged")


def test_looking_changes_nothing(tmp_path, capsys):
    b = Bench(tmp_path, plan={(1, "verdict"): ["die"]})
    RN.status(b.trial)
    assert not b.trial.folder.exists()
    b.stops(RN.LATER)
    f = b.trial.folder / "journal.jsonl"
    f.write_bytes(f.read_bytes() + b'{"half')
    old = f.read_bytes()
    RN.status(b.trial)
    assert f.read_bytes() == old and "PASS" not in capsys.readouterr().out


@pytest.mark.parametrize("o, want", [
    (["PASS"] * 3, "ALL ACCEPTED AND GOOD"), (["PASS", "FAIL", "PASS"], "MIXED"), (["PASS", "FAIL", "FAIL"], "NOT THIS WAY"), (["FAIL"] * 3, "NOT THIS WAY"), (["NONE", "FAIL", "FAIL"], "NOT THIS WAY"),
    (["PASS", "NONE", "PASS"], "NOT FINISHED"), (["PASS", "NONE", "FAIL"], "NOT FINISHED"), (["FAIL", "FAIL", "SERIOUS"], "SERIOUS"), (["SERIOUS", None, None], "SERIOUS"), (["PASS", None, None], "NOT FINISHED"), (["PASS", "BROKEN", "PASS"], "ALL ACCEPTED AND GOOD")])
def test_outcome_of_the_whole_trial(o, want):
    r = SC.summary(PL.R6, [None if x is None else OUT[x] for x in o], {})
    assert r["outcome"] == want and r["accepted_rigs_that_break_the_plans_camera_lines"] == [i for i, x in enumerate(o) if x == "BROKEN"]
    assert "R1" in r["beside"][0] and "third development" in r["beside"][0] and "0.24" in r["beside"][1] and "no rate" in r["beside"][2]


# ------------------------------------------------------------------------------------------- lists, movements, streams
def test_seeds_and_movements():
    assert set(PL.R6.seeds) <= set(P.SEEDS) and not set(PL.R6.seeds) & {*range(34722, 34736)}
    m = np.array([np.abs(P.rig_move(s)) for s in P.SEEDS])
    assert (m <= PL.MOVE_LIMIT).all() and (P.RIG_MOVE_DEG, P.RIG_MOVE_REL) == (1.5, 0.015)


def test_items_of_a_rig(tmp_path):
    t = PL.Trial("T", (34736, 34737), tmp_path / "p.json", tmp_path, tmp_path / "s", 1.0)
    t.poses.write_text(json.dumps({"rigs": [{"seed": s, "poses": [{"k": 2 * i + 1, "q": [s + i] * 7} for i in range(80)]} for s in t.seeds]}))
    x = [PL.items(t, 1, p) for p in range(3)]
    assert [len(v) for v in x] == [40, 40, 8] and [v["pose"] for v in x[1]] == list(range(40)) and [v["draw"] for v in x[0][:8]] == [v["draw"] for v in x[2]] and x[1][0]["draw"] == 81
    assert all(len(v["frames"]) == 4 for v in x[0]) and sum(len(v["frames"]) for v in x[0]) == P.MAX_PER_PROCESS
    r = PL.reach_file(t, 1)["poses"]["R2/34737"]
    assert r[1] == {"q": [34737] * 7, "attempt": 0} and r[0] is None and r[159]["q"][0] == 34737 + 79
    t.poses.write_text(json.dumps({"rigs": [{"seed": 1, "poses": []}] * 2}))
    with pytest.raises(SystemExit):
        PL.lists(t)


def test_every_part_has_its_own_noise_and_every_rig_its_own_sensors():
    a = [PL.R6.noise(n, p) for n in range(3) for p in range(3)]
    b = [PL.R6.pattern(n) for n in range(3)]
    assert len(set(a)) == 9 and len(set(b)) == 3
    assert all(x["pattern"] == b[1] for x in V.parts_of(PL.R6, 1)) and [x["noise"] for x in V.parts_of(PL.R6, 1)] == a[3:6]


def rows(share, n=80):
    out, k = [], 0
    for s in share:
        for _ in range(n):
            out += [{"k": k, "q": None, "share": None}, {"k": k + 1, "q": [0.0] * 7, "share": s}]
            k += 2
    return out


def test_rule_for_a_list():
    good, bad = [0.5, 0.5, 0.5, 0.19], [0.5, 0.5, 0.5, 0.17]
    assert PO.choose(rows([good])[:-2])[2] is True
    x, tried, more = PO.choose(rows([bad, good]))
    assert len(x) == 80 and x[0]["k"] == 161 and len(tried) == 2 and not more
    with pytest.raises(SystemExit):
        PO.choose(rows([bad, bad, bad]))


def test_pictures_come_as_from_the_loader_of_r5(tmp_path):
    import step20_made_up as MU
    MU.make(tmp_path, 0, "R5", 2)
    a = PI.load("R5", [0], "nominal", 0.4, tmp_path, 2)
    b = PN.load(tmp_path, "R5", 0, "step18_R5_p0", 2, (47, 18, 30, 5, 0), (47, 18, 31, 5, 0), 0.4)
    assert all((x.im == y.im).all() for r, s in zip(a["images"], b["images"]) for x, y in zip(r, s)) and b["sha256"] == a["facts"]["0"]["sha256"] and len(b["raw"]) == 8 and not b["problems"]
    c = PN.load(tmp_path, "R5", 0, "step18_R5_p0", 2, (47, 18, 30, 5, 1), (47, 18, 31, 5, 0), 0.4)
    assert any((x.im != y.im).any() for r, s in zip(b["images"], c["images"]) for x, y in zip(r, s)) and c["raw"] == b["raw"]


# ------------------------------------------------------------------------------------------- the repaired comparison, one verdict
def test_the_same_calibration_is_recognised_after_a_refusal_by_both():
    """The case that R5's program got wrong: d3 and d5 refuse, so no camera is accepted, yet the judged ones are the same."""
    a, b = (json.loads((HERE / "out" / f).read_text(encoding="utf-8")) for f in ("step18_s1_R5_p0+1_nominal.json", "step23_moved_nominal.json"))
    assert b["same_calibration_as_R5"] is False and b["cams"] is None                                    # the fault, as it stands in the file
    new = [{"cams_judged": x["cams"] or x["diagnostics"]["rejected_cams"], "d3": {k: x[k] for k in ("status", "reasons")}, "diagnostics": x["diagnostics"]} for x in (a, b)]
    assert V.same_calibration(*new) is True
    other = json.loads(json.dumps(new[1]))
    other["cams_judged"][3]["pos"][0] += 1e-9
    assert V.same_calibration(new[0], other) is False and V.same_calibration(new[0], {"cams_judged": None}) is None


def test_a_file_is_written_once(tmp_path):
    f = tmp_path / "v.json"
    V.write_once(f, {"a": 1})
    with pytest.raises(FileExistsError):
        V.write_once(f, {"a": 2})
    assert json.loads(f.read_text()) == {"a": 1}
    with pytest.raises(ValueError):
        V.write_once(tmp_path / "w.json", {"a": float("nan")})
    assert not (tmp_path / "w.json").exists()
    with pytest.raises(SystemExit):
        V.verdict(tmp_path, [], f)
    with pytest.raises(SystemExit, match="closed"):
        SC.score(tmp_path, [], tmp_path / "none.json")


# ------------------------------------------------------------------------------------------- gate
ROW = "| P-260 | **R6: run_rigs.sh R6 with three moved camera setups** may run | APPROVED (USER DECISION 2026-12-26) |"


def test_gate_needs_row_and_reader(monkeypatch):
    code, why, read = G.gate(PL.R6, ["P-260"], "", log="")
    assert code == 4 and read == "" and any("run_rigs.sh R6" in w for w in why) and any("three moved camera setups" in w for w in why) and any("second reader" in w for w in why)
    why = G.gate(PL.R6, ["P-260"], "", log=ROW)[1]
    assert not any("user's own decision" in w for w in why)
    why = G.gate(PL.R6, ["P-260"], "", log=ROW.replace("USER DECISION", "USER STANDING APPROVAL, P-214"))[1]
    assert sum("user's own decision" in w for w in why) == 2


def test_the_readers_word(monkeypatch, tmp_path):
    real, r = G.CS._git, G.RULES["R6"]
    f = HERE / r["protocol"]
    if not f.exists():
        pytest.skip("protocol not written yet")
    name, said, changed = G.CS.blob(f.read_bytes())[:12], {}, {"x": ""}
    monkeypatch.setattr(G.CS, "_git", lambda *a: said["x"] if a[0] == "show" else changed["x"] if a[0] == "diff" else real(*a))
    said["x"] = f"- agree: protocol {name}, code abcdef12\n"
    args = ("1234567", r["protocol"], r["reader"], r["before"])
    assert G.reader_agrees(*args) == ("", "abcdef12")
    for x in ("step24_run.py", "run_rigs.sh", "results_step24_r6_poses.json", "STEP24_R6_PROTOCOL.md"):
        changed["x"] = f"experiments/D47_g5_perception/{x}\n"
        assert x in G.reader_agrees(*args)[0]
    changed["x"] = "experiments/D47_g5_perception/results_step24_r6.json\n"
    assert G.reader_agrees(*args)[0] == ""
    said["x"] = f"I do not agree: protocol {name}, code abcdef12"
    assert "second reader" in G.reader_agrees(*args)[0]


def test_programs_of_r5_are_untouched():
    assert G.changed_since(G.R5_COMMIT, G.R5_FILES) == [] and G.G23.d5_changed() == []
