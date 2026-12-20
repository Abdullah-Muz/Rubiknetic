"""D57 decision table section 3 as code (decide.py): the markdown rows and ROWS agree; gates, events, the fixed
cross-event order (review M3), the S1 change (review M2), no row -> no candidate (review m8). Pure; no MuJoCo."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import decide as DD  # noqa: E402

TABLE = (HERE / "DECISION_TABLE.md").read_text(encoding="utf-8")


def md_rows() -> dict:
    """| R1 | outcome | First | Second | ... rows of section 3."""
    sec = TABLE.split("## 3.", 1)[1].split("\n## 4.", 1)[0]
    out = {}
    for ln in sec.splitlines():
        m = re.match(r"\|\s*(R\d+|S\d+)\s*\|", ln)
        if m:
            cells = [c.strip() for c in re.split(r"(?<!\\)\|", ln.strip())[1:-1]]     # "\|" is a literal bar
            out[m.group(1)] = cells
    return out


def cand_in(cell: str, cand) -> bool:
    if cand is None:
        return not re.search(r"\*\*A[1-5]p?\*\*", cell)
    fam, var = cand
    return f"**{fam}**" in cell and var.split("=")[-1] in cell


def test_markdown_rows_match_code():
    rows = md_rows()
    assert set(rows) == set(DD.ROWS) | set(DD.MODIFIERS), sorted(set(rows) ^ (set(DD.ROWS) | set(DD.MODIFIERS)))
    for r, (check, fst, snd) in DD.ROWS.items():
        cells = rows[r]
        assert cells[1] == check, (r, cells[1])
        assert cand_in(cells[3], fst), (r, cells[3])
        if snd is not None:
            assert snd[0] in cells[4] and snd[1].split("=")[-1] in cells[4], (r, cells[4])


def test_s1_follows_d51_a1_first():
    """M2: D51 cause 2's fixes are squaring and c1-only receives; roll matching is second."""
    assert DD.ROWS["S1"][1] == ("A1", "sides=B") and DD.ROWS["S1"][2] == ("A2", "mode=ab")
    r = DD.decide(["S1"])
    assert [(x["family"], x["variant"]) for x in r["order"]] == [("A1", "sides=B"), ("A2", "mode=ab")]


def test_reviewer_example_has_one_fixed_order():
    """M3: R1 (A1), R4 (A5 ym2), R7 (A4) fire together: one event each, ties A5 -> A4 -> A1."""
    r = DD.decide(["R1", "R4", "R7"])
    firsts = [(x["family"], x["variant"]) for x in r["order"] if x["as"] == "first"]
    assert firsts == [("A5", "ym2"), ("A4", "scope=x_only"), ("A1", "sides=AB")]
    seconds = [x["family"] for x in r["order"] if x["as"] == "second"]
    assert seconds == []                                     # every Second (A4, A4, A1) is already a First


def test_counts_beat_ties_and_variants_merge():
    r = DD.decide(["R2", "R9", "R5", "S2"])                  # A5 y2 (E18), A5 x2 (E8), A4 all (E4), A1 B (K7)
    o = r["order"]
    assert (o[0]["family"], o[0]["variant"], o[0]["events"]) == ("A5", "y2x2", ["E18", "E8"])
    assert [x["family"] for x in o if x["as"] == "first"] == ["A5", "A4", "A1"]
    assert DD.merge("A5", ["ym2", "x2"]) == "all2" and DD.merge("A5", ["y2", "ym2"]) == "yy2"
    assert DD.merge("A4", ["scope=x_only", "scope=all"]) == "scope=all"
    assert DD.merge("A1", ["sides=B", "sides=AB"]) == "sides=AB" and DD.merge("A1", ["sides=B"]) == "sides=B"


def test_r17_puts_a5_before_a4():
    r = DD.decide(["R5", "R7", "R15", "R17"])                # A4 for E4 and E8 (2 events), A5 for E18 (1)
    assert [x["family"] for x in r["order"] if x["as"] == "first"] == ["A5", "A4"]
    r = DD.decide(["R5", "R7", "R15"])
    assert [x["family"] for x in r["order"] if x["as"] == "first"] == ["A4", "A5"]


def test_within_event_priority():
    r = DD.decide(["R1", "R15"])                             # X4 governs t18 over Q1
    assert r["governing"]["E18"] == "R1" and "R15" in r["overruled"]
    r = DD.decide(["R12", "R8"])                             # C5b governs t8 over Q4
    assert r["governing"]["E8"] == "R8" and not any("R12" in f for f in r["flags"])
    r = DD.decide(["R12"])
    assert r["order"] == [] and any("engineering review" in f for f in r["flags"])
    r = DD.decide(["S1", "S3"])                              # X7 governs k7 over Q2
    assert r["governing"]["K7"] == "S3" and r["order"][0]["variant"] == "sides=AB"


def test_gates():
    r = DD.decide(["R1", "R4", "R7"], q1_void=True)          # G1: only C5b / Q4 / Q3 / Q2 rows
    assert set(r["dropped"]) == {"R1", "R4"} and [x["family"] for x in r["order"]] == ["A4", "A1"]
    r = DD.decide(["R2", "R7"], x6="unstable")               # G2
    assert "R2" in r["dropped"] and r["governing"] == {"E8": "R7"}
    r = DD.decide(["R2"], x6="between")                      # G3
    assert any(f.startswith("G3") for f in r["flags"])
    r = DD.decide(["R7"], void_checks={"C5b"})               # G4
    assert r["order"] == [] and "E8" in r["events_without_candidate"]


def test_no_row_no_candidate_and_refusals():
    r = DD.decide([])
    assert r["order"] == [] and r["events_without_candidate"] == sorted(DD.EVENTS)
    r = DD.decide(["R14", "R16"])
    assert r["order"] == [] and {"E2", "E18"} <= set(r["events_without_candidate"])
    with pytest.raises(DD.DecisionError, match="more than one row"):
        DD.decide(["R1", "R2"])
    with pytest.raises(DD.DecisionError, match="unknown rows"):
        DD.decide(["R99"])
    with pytest.raises(DD.DecisionError, match="unknown checks"):
        DD.decide(["R1"], void_checks={"Q9"})
    with pytest.raises(SystemExit, match="REFUSED"):
        DD.main(["--fired", "R1,R2"])
