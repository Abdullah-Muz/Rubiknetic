"""Tests of tools/check_lost_tour_reruns.py on fabricated results folders (no simulation, no real record).
Written 2026-12-23 while PR3's start 3 ran, before any PR3 record was opened. UNTESTED when committed (laptop on
battery, no Python run allowed)."""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("check_lost_tour_reruns", HERE / "check_lost_tour_reruns.py")
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)

ORDER = [("G4-1", f"s3300{i}") for i in range(6)]


def build(tmp: Path, starts: list[tuple[list[int], int, str]], at_end: list[int], reruns=()) -> tuple[Path, Path]:
    """starts: (indices present at that start, exit code, extra log line); at_end: indices with a record at the end;
    reruns: (index, event, identical) lines for SELFCHECK_RUNS.txt."""
    res, logs, sc = tmp / "results", tmp / "scored_logs", tmp / "selfcheck_runs"
    for d in (res, logs, sc):
        d.mkdir(parents=True)
    man = json.dumps({"trials": [{"exp": e, "tid": t} for e, t in ORDER]}).encode()
    (res / "MANIFEST.json").write_bytes(man)
    sha = hashlib.sha256(man).hexdigest()
    (res / "STARTS.txt").write_text("".join(json.dumps({"k": k + 1, "present": [list(ORDER[i]) for i in pres]}) + "\n"
                                            for k, (pres, _, _) in enumerate(starts)))
    (res / "LEDGER.txt").write_text("".join(json.dumps({"exp": ORDER[i][0], "tid": ORDER[i][1]}) + "\n"
                                            for i in at_end))
    for k, (_, rc, extra) in enumerate(starts):
        (logs / f"start{k + 1}.log").write_text(f"RECORD x\n{extra}\nstart{k + 1} exit {rc}\n" if extra else
                                                f"RECORD x\nstart{k + 1} exit {rc}\n")
    att = 0
    lines = []
    for i, event, ident in reruns:
        key = f"{ORDER[i][0]}/{ORDER[i][1]}"
        att += 1
        lines.append({"event": "start", "attempt": att, "key": key, "manifest_sha256": sha})
        if event == "result":
            lines.append({"event": "result", "attempt": att, "key": key, "manifest_sha256": sha, "identical": ident})
    (sc / "SELFCHECK_RUNS.txt").write_text("".join(json.dumps(x) + "\n" for x in lines))
    return res, logs


def run(res, logs):
    return C.check(res, logs, res.parent / "selfcheck_runs")


def test_clean_run_has_no_lost_tour(tmp_path):
    res, logs = build(tmp_path, [([], 0, "")], [0, 1, 2, 3, 4, 5])
    assert run(res, logs) == (0, [])


def test_a_lost_tour_without_a_rerun_is_missing_and_with_one_is_ok(tmp_path):
    starts = [([], 3, "INTERRUPTED after 900 s: BrokenProcessPool"), ([0, 1], 0, "")]
    res, logs = build(tmp_path / "a", starts, [0, 1, 2, 3, 4, 5])
    rc, lost = run(res, logs)
    assert rc == 1 and [(x["tid"], x["status"]) for x in lost] == [("s33002", "MISSING")]
    res, logs = build(tmp_path / "b", starts, [0, 1, 2, 3, 4, 5], reruns=[(2, "start", None), (2, "result", True)])
    rc, lost = run(res, logs)
    assert rc == 0 and lost[0]["status"] == "OK" and lost[0]["aborted_attempts"] == 1


def test_non_identical_and_aborted_reruns(tmp_path):
    starts = [([], 3, ""), ([0, 1, 2], 0, "")]
    res, logs = build(tmp_path, starts, [0, 1, 2, 3, 4, 5], reruns=[(3, "result", False), (3, "start", None)])
    rc, lost = run(res, logs)
    assert rc == 1 and lost[0]["tid"] == "s33003" and lost[0]["status"] == "NOT IDENTICAL"
    assert lost[0]["aborted_attempts"] == 1


def test_a_memwait_stop_loses_no_tour(tmp_path):
    starts = [([], 3, "INTERRUPTED after 21700 s: low memory before tour G4-1/s33002: free 1.20 GB"), ([0, 1], 0, "")]
    res, logs = build(tmp_path, starts, [0, 1, 2, 3, 4, 5])
    assert run(res, logs) == (0, [])


def test_an_inside_stop_at_the_last_start_is_listed_not_missing(tmp_path):
    starts = [([], 3, ""), ([0], 3, "")]
    res, logs = build(tmp_path, starts, [0, 1, 2], reruns=[(1, "result", True)])
    rc, lost = run(res, logs)
    assert rc == 0 and [(x["tid"], x["status"][:9]) for x in lost] == [("s33001", "OK"), ("s33003", "NO RECORD")]


def test_reruns_of_another_manifest_do_not_count(tmp_path):
    res, logs = build(tmp_path, [([], 3, ""), ([0], 0, "")], [0, 1, 2, 3, 4, 5], reruns=[(1, "result", True)])
    p = res.parent / "selfcheck_runs" / "SELFCHECK_RUNS.txt"
    p.write_text(p.read_text().replace(hashlib.sha256((res / "MANIFEST.json").read_bytes()).hexdigest(), "f" * 64))
    rc, lost = run(res, logs)
    assert rc == 1 and lost[0]["status"] == "MISSING"


def test_cli_exit_codes(tmp_path, capsys):
    res, logs = build(tmp_path, [([], 3, ""), ([0], 0, "")], [0, 1, 2, 3, 4, 5])
    assert C.main(["--results", str(res), "--logs", str(logs)]) == 1
    assert "MISSING" in capsys.readouterr().out
    assert C.main(["--results", str(tmp_path / "nothing"), "--logs", str(logs)]) == 2


def test_reads_no_record_and_writes_nothing(tmp_path):
    res, logs = build(tmp_path, [([], 3, ""), ([0], 0, "")], [0, 1, 2, 3, 4, 5])
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    run(res, logs)
    assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before
    src = (HERE / "check_lost_tour_reruns.py").read_text()
    assert ".npz" not in src and "write_text" not in src and "open(" not in src
