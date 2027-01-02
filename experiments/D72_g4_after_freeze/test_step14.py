"""Made-up folders only: collect_step14.sh, what a later seed search makes of its copies, and the drafts of ROW_DRAFTS.md. Needs bash, git and coreutils.

  python -B -m pytest -q -p no:cacheprovider -o addopts= experiments/D72_g4_after_freeze/test_step14.py
"""
import gzip
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
E9 = REPO / "experiments/E9_scored_g4"
FREEZE = "caa08d32bbc847d142f4116644d160e6597dde91"
SEED = 33 * 1000                                    # the first scored seed; not written out, or a seed search would name this file
DRAW = SEED + 500000
JOBS = ["indep_clean", "indep_poison", "indep_compare", "regress", "regress_compare", "freeze tests"]
LOG = "step13/step13.log"
sys.path.insert(0, str(E9 / "fault_smoke_d3"))
import approval  # noqa: E402


def sh(*a, **k):
    return subprocess.run([str(x) for x in a], capture_output=True, text=True, **k)


def made_up(tmp: Path) -> tuple[Path, Path]:
    """(SOURCE, the script with the checksum of the made-up skeleton)"""
    s = tmp / "prep"
    for d in ("indep", "regress", "freeze_tests"):
        (s / "step13" / d).mkdir(parents=True)
    w = lambda f, x: (s / f).write_text(x if isinstance(x, str) else json.dumps(x, indent=1), encoding="utf-8", newline="\n")  # noqa: E731
    w("seed_search.json", {"strong": [], "acknowledged": [{"key": f"s{SEED}", "seed": SEED, "text": f"seq_{DRAW}.json"}],
                           "stats": {"oversize_not_read": ["third_party_cad/made_up_part.step", "experiments/a.json"]}})
    w("seed_search.log", f"REVIEW docs/x.md: {SEED}-{SEED + 999}\n")
    w("provenance_report.json", {"results": [{"key": f"G4-1/s{SEED}", "draw_seed": DRAW, "plan": f"scored_g4/seq_{DRAW}.json"}]})
    w("skeleton.json", {"trials": [{"tid": f"s{SEED}", "seed": SEED, "draw_seed": DRAW}]})
    w("provenance.log", "plan_provenance: 30/30 match; 0 problem(s); OK\n")
    w("step13/STEP13_READING_RULES.md", "rules\n")
    w(LOG, f"STEP 13 START Fri\nHEAD {FREEZE}\n" + "".join(f"== {j} start Fri\n== {j} exit 0 Fri\n" for j in JOBS) + "STEP 13 END Fri\n")
    for j in ("indep_clean", "indep_poison"):
        w(f"step13/{j}.log", "x\n")
        w(f"step13/indep/{j}.json", {"harness_error": None, "handoffs_completed": 2, "missed": []})
        w(f"step13/indep/{j}.npz", "array")
    w("step13/indep_compare.log", 'INDEP_COMPARE {"steps_clean": 5, "first_diff_step": null, "decisions_equal": true, "pass": true}\n')
    w("step13/regress.log", 'TOUR_DONE {"seed": 29899, "harness_error": null}\n')
    w("step13/regress_compare.log", 'CMP_PREFIX {"tag": "29899_c1", "results": [{"diffs": {}}], "pass": true}\n')
    w("step13/regress/tour_29899_c1.json", {"seed": 29899})
    for x in ("trace", "signals"):
        w(f"step13/regress/{x}_29899_c1.npz", "array")
    groups = ["G1", "G2", "G3", "REST", "PLANS", "OFFLINE"]
    w("step13/freeze_tests/freeze_tests.log", f"commit: {FREEZE}\n" + "".join(f"=== group {g}: pytest exit 0, end Z\n" for g in groups) + "FREEZE TESTS RESULT: PASS; log folder: x\n")
    w("step13/freeze_tests/groups.json", {})
    for g in groups:
        w(f"step13/freeze_tests/pytest_{g}.txt", "3 passed\n")
        w(f"step13/freeze_tests/junit_{g}.xml", '<testsuite hostname="A-COMPUTER"/>')
    (tmp / "words").write_text("Somebody Private\n")
    text = (HERE / "collect_step14.sh").read_text(encoding="utf-8")
    real = re.search(r"^SKELETON=(\w{64})$", text, re.M)[1]
    assert real.startswith("91630a18") and f"FREEZE={FREEZE}\n" in text
    (tmp / "collect.sh").write_text(text.replace(real, hashlib.sha256((s / "skeleton.json").read_bytes()).hexdigest()), encoding="utf-8", newline="\n")
    return s, tmp / "collect.sh"


def collect(tmp, script, s, *opt):
    return sh("bash", script, *opt, s, tmp / "out/evidence", tmp / "words")


@pytest.fixture
def box(tmp_path):
    (tmp_path / "out").mkdir()
    return (tmp_path, *made_up(tmp_path))


def test_a_good_step_is_copied(box):
    tmp, s, script = box
    before = {p: p.read_bytes() for p in s.rglob("*") if p.is_file()}
    r = collect(tmp, script, s)
    assert r.returncode == 0, r.stderr
    out = tmp / "out/evidence"
    assert sh("sha256sum", "-c", "--quiet", "SHA256SUMS", cwd=out).returncode == 0
    assert [p.name for p in (tmp / "out").iterdir()] == ["evidence"]
    assert {p: p.read_bytes() for p in s.rglob("*") if p.is_file()} == before                       # the source is only read
    assert gzip.decompress((out / "skeleton.json.gz").read_bytes()) == (s / "skeleton.json").read_bytes()
    seeds = gzip.decompress((out / "seed_search.json.gz").read_bytes()).decode()
    assert "made_up_part" not in seeds and "experiments/a.json" in seeds and json.loads(seeds)
    assert not [p for p in out.rglob("*") if p.suffix in (".npz", ".xml")] and not (out / "FAILED.txt").exists()
    originals = dict(x.split("  ")[::-1] for x in (out / "ORIGINALS.sha256").read_text().splitlines())
    assert set(originals) == {p.relative_to(s).as_posix() for p in s.rglob("*") if p.is_file()}     # every file of the source is named
    assert all(hashlib.sha256((s / f).read_bytes()).hexdigest() == h for f, h in originals.items())


def edit(f, old, new):
    def go(s):
        t = (s / f).read_text()
        assert old in t
        (s / f).write_text(t.replace(old, new, 1), newline="\n")
    return go


ALWAYS = {
    "still running": edit(LOG, "STEP 13 END Fri\n", ""),
    "something after the end": edit(LOG, "STEP 13 END Fri\n", "STEP 13 END Fri\n== regress start Fri\n"),
    "another commit": edit(LOG, f"HEAD {FREEZE}", "HEAD " + "0" * 40),
    "another skeleton": edit("skeleton.json", "trials", "trialz"),
    "a private word": edit("step13/regress.log", "TOUR_DONE", "somebody private\nTOUR_DONE"),
    "a private word, packed": edit("seed_search.log", "REVIEW", "Somebody Private"),
    "a mail address": edit("provenance.log", "OK", "a.b" + "@" + "example.org"),
}
NOT_PASSED = {
    "a nonzero exit": edit(LOG, "== regress exit 0", "== regress exit 1"),
    "the tests' exit": edit(LOG, "== freeze tests exit 0", "== freeze tests exit 1"),
    "a missing exit": edit(LOG, "== indep_poison exit 0 Fri\n", ""),
    "independence": edit("step13/indep_compare.log", '"pass": true', '"pass": false'),
    "before handoff 2": edit("step13/indep/indep_clean.json", '"handoffs_completed": 2', '"handoffs_completed": 1'),
    "regression": edit("step13/regress_compare.log", '"pass": true', '"pass": false'),
    "harness error": edit("step13/regress.log", '"harness_error": null', '"harness_error": "KeyError"'),
    "freeze tests": edit("step13/freeze_tests/freeze_tests.log", "RESULT: PASS", "RESULT: FAIL"),
    "five processes": edit("step13/freeze_tests/freeze_tests.log", "=== group PLANS: pytest exit 0, end Z\n", ""),
    "a missing file": lambda s: (s / "step13/freeze_tests/pytest_G2.txt").unlink(),
}


FORMS = ["C:\\Users\\x", "C:\\\\Users\\\\x", "c:/users/x", "/mnt/c/Users/x", "/c/Users/x", "D:\\Users\\x", "OneDrive"]


@pytest.mark.parametrize("form", FORMS)
@pytest.mark.parametrize("f", ["step13/regress/tour_29899_c1.json", "seed_search.log"])
def test_every_form_of_a_windows_home_is_found(box, form, f):
    """C:\\\\Users, as JSON writes it, and C:/Users went through before (REVIEW_STEP14.md)."""
    tmp, s, script = box
    (s / f).write_text((s / f).read_text() + f'"{form}"\n', newline="\n")
    r = collect(tmp, script, s)
    assert r.returncode == 1 and "something private" in r.stderr and not list((tmp / "out").iterdir())


@pytest.mark.parametrize("words, found", [(b"\xef\xbb\xbfSomebody Private\r\n", True), (b"  Somebody Private \r\n\r\n", True), ("Somebody Private\r\n".encode("utf-16"), None)])
def test_a_list_of_words_from_a_windows_editor_works_or_is_refused(box, words, found):
    tmp, s, script = box
    (tmp / "words").write_bytes(words)
    edit("step13/regress.log", "TOUR_DONE", "somebody private\nTOUR_DONE")(s)
    r = collect(tmp, script, s)
    assert r.returncode == 1 and ("something private" if found else "not plain text") in r.stderr


def test_a_private_word_behind_a_zero_byte_is_found(box):
    tmp, s, script = box
    (s / "step13/regress.log").write_bytes(b"\0\n" + (s / "step13/regress.log").read_bytes() + b"somebody private\n")
    assert "something private" in collect(tmp, script, s).stderr


def test_a_name_of_the_private_folder_without_quotation_marks_is_refused(box):
    tmp, s, script = box
    edit("seed_search.log", "REVIEW", "not read: third_party_cad/made_up_part.step\nREVIEW")(s)
    r = collect(tmp, script, s)
    assert r.returncode == 1 and "something private in seed_search.log.gz, line 1" in r.stderr


def test_the_forms_of_the_real_logs_are_accepted(box):
    """step13.log as tools/freeze_tests.sh really fills it: its own lines and the last lines of each process stand between; a word REFUSED there is no refusal of the step."""
    tmp, s, script = box
    edit(LOG, "== freeze tests exit 0", "freeze tests  20270101T194459Z\n=== group G1: 1 files, start Z\n  | UserWarning: REFUSED is a word\n  | 35 passed in 369.14s (0:06:09)\n=== group G1: pytest exit 0, end Z\n== freeze tests exit 0")(s)
    r = collect(tmp, script, s)
    assert r.returncode == 0 and "all three passed" in r.stdout, r.stderr


@pytest.mark.parametrize("what", [*ALWAYS, *NOT_PASSED])
def test_refused_and_nothing_left_behind(box, what):
    tmp, s, script = box
    {**ALWAYS, **NOT_PASSED}[what](s)
    r = collect(tmp, script, s)
    assert r.returncode == 1 and "REFUSED" in r.stderr and not list((tmp / "out").iterdir())
    r = collect(tmp, script, s, "--failed")
    if what in ALWAYS:
        assert r.returncode == 1 and not list((tmp / "out").iterdir())
    elif what != "a missing file":                                                                  # a step that has ended and not passed
        assert r.returncode == 0 and (tmp / "out/evidence/FAILED.txt").read_text().strip() and "NOT PASSED" in r.stdout


def test_other_refusals(box):
    tmp, s, script = box
    assert "everything has passed" in collect(tmp, script, s, "--failed").stderr
    assert sh("bash", HERE / "collect_step14.sh", s, tmp / "out/evidence", tmp / "words").returncode == 1    # the real checksum, the made-up skeleton
    (tmp / "words").write_text("\n")
    assert "private words" in collect(tmp, script, s).stderr
    (tmp / "words").write_text("x y z\n")
    (tmp / "out/evidence").mkdir()
    assert "there already" in collect(tmp, script, s).stderr


def search(root, *more):
    r = sh(sys.executable, "-B", E9 / "seed_search.py", "--seeds", f"{SEED}-{SEED + 999}", "--root", root, "--out", root.parent / "report.json", *more)
    return r, json.loads((root.parent / "report.json").read_text())


@pytest.mark.parametrize("branches", [False, True])
def test_a_later_seed_search_passes_over_the_copies(box, branches):
    tmp, s, script = box
    assert collect(tmp, script, s).returncode == 0
    repo = tmp / "repo"
    ev = repo / "experiments/D72_g4_after_freeze/evidence"
    shutil.copytree(tmp / "out/evidence", ev)
    for f in ("collect_step14.sh", "test_step14.py", "README.md", "ROW_DRAFTS.md", ".gitattributes"):
        shutil.copy(HERE / f, ev.parent)
    git = lambda *a: sh("git", "-C", repo, "-c", "user.name=x", "-c", "user.email=x", *a)  # noqa: E731
    git("init", "-q", "-b", "main")
    commit = lambda: (git("add", "-A"), git("commit", "-q", "-m", "x"))  # noqa: E731
    commit()
    more = [] if branches else ["--no-branches"]
    r, rep = search(repo, *more)
    assert r.returncode == 0 and rep["verdict"] == "PASS" and rep["counts"] == {"strong_unacknowledged": 0, "strong_acknowledged": 0, "review": 0}, rep
    for f in ("seed_search.json", "provenance_report.json", "skeleton.json"):                       # the same file as plain JSON stops it
        shutil.copy(s / f, ev / f)
        commit()
        if branches:                                                                                # on a branch alone, not in the folder
            (ev / f).unlink()
        r, rep = search(repo, *more)
        assert r.returncode != 0 and rep["verdict"] != "PASS" and rep["counts"]["strong_unacknowledged"] > 0, f
        (ev / f).unlink(missing_ok=True)
        commit()


# ---- the drafts ---------------------------------------------------------------------------------------------------------
def drafts() -> dict:
    return dict(re.findall(r"^### (\w+)\n.*?```text\n(.*?)\n```", (HERE / "ROW_DRAFTS.md").read_text(encoding="utf-8"), re.M | re.S))


def log_with(row: str, gate: str, start: str = "") -> str:
    lines = (REPO / "docs/DECISION_LOG.md").read_text(encoding="utf-8").splitlines()
    lines = [x for x in lines if not ((m := re.match(r"\| P-(\d+) \|", x)) and int(m[1]) > 312)]      # the log as it was at the freeze: the real P-313 came on 2027-01-01, later rows after it
    at = next(i for i, x in enumerate(lines) if x.startswith("| P-312 |"))
    lines.insert(at + 1, row)
    g = next(i for i, x in enumerate(lines) if x.startswith("| G4 Bimanual autonomy |"))
    lines[g] = gate or lines[g]
    p15 = next(i for i, x in enumerate(lines) if x.startswith("| P-15 |"))
    lines[p15 + 1:p15 + 1] = [start] if start else []
    return "\n".join(lines) + "\n"


def command_7(tmp: Path, log: str) -> str:
    """Command 7 of FREEZE_PROCEDURE_R4.md, as it stands there, in a made-up repository whose git knows the freeze commit."""
    text = (E9 / "patches/r4/FREEZE_PROCEDURE_R4.md").read_text(encoding="utf-8")
    (cmd,) = [x for x in text.splitlines() if x.startswith("FC=$(git rev-parse") and "STEP 13: PASS" in x]
    (tmp / "docs").mkdir(exist_ok=True)
    (tmp / "docs/DECISION_LOG.md").write_text(log, encoding="utf-8", newline="\n")
    cmd = cmd.replace("$(git rev-parse --verify --short=8 '<freeze commit>^{commit}')", FREEZE[:8])
    assert "<freeze" not in cmd
    return sh("bash", "-c", cmd, cwd=tmp).stdout


def test_command_7_finds_the_first_row_and_not_the_second(tmp_path):
    d = drafts()
    got = command_7(tmp_path, log_with(d["ROW_PASSED"], d["GATE_PASSED"]))
    assert got.startswith("| P-313 |") and got.count("\n") == 1
    assert command_7(tmp_path, log_with(d["ROW_FAILED"], d["GATE_FAILED"])).startswith("NO ROW")
    for k in ("ROW_PASSED", "ROW_FAILED"):
        assert "\n" not in d[k] and re.sub(r"`[^`]*`", "", d[k]).count("|") == 4 and FREEZE in d[k]


def start_row() -> str:
    row = approval.draft("P-NNN").replace("| P-NNN |", "| P-314 |")
    for k, v in {"<FREEZE>": FREEZE, "<DATE>": "2027-01-01", "<ANSWER>": "Yes"}.items():
        row = row.replace(k, v)
    return row


def test_the_gate_line_does_not_end_a_later_approval():
    d = drafts()
    assert approval.freeze_commit(log_with(d["ROW_PASSED"], d["GATE_PASSED"], start_row()), "P-314") == FREEZE
    bad = d["GATE_PASSED"].replace("the scored run has not flown", "D-3 and the scored run have not flown")
    assert bad != d["GATE_PASSED"]
    with pytest.raises(ValueError, match="same matter"):
        approval.freeze_commit(log_with(d["ROW_PASSED"], bad, start_row()), "P-314")


def test_plan_line_names_nothing_that_ends_an_approval():
    for k, x in drafts().items():
        if k.startswith(("GATE", "PLAN")):
            assert not re.search(rf"{FREEZE[:7]}|{approval.NAMES}", x, re.I), k
