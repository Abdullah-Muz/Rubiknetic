"""G5 pre-registration documents (documents and committed JSON only; no MuJoCo, render, numpy or project import).

Checks: draft v0 is unchanged; draft v1 carries its banner, a numbered change log and every v0 placeholder; the v1
settings table equals the committed step-14 and step-15b configurations; the development figures quoted in v1 equal the
committed step-14 rows; the seed sub-blocks are disjoint and inside the block; every recommendation has one log row;
the `file.md:line` citations of v1 and the recommendations still point at the text they cite."""
from __future__ import annotations

import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1] / "experiments" / "D47_g5_perception"
V0 = HERE / "PHASE_5_G5_PREREGISTRATION_DRAFT_v0.md"
V1 = HERE / "PHASE_5_G5_PREREGISTRATION_DRAFT_v1.md"
REC = HERE / "G5_RECOMMENDATIONS_2026-12-22.md"
V0_SHA256_LF = "0373abb660096cce689f5523774c604587e69c513e58cde21dbc7936a57e37f3"      # v0 as committed at 879329a2
FLOOR = {"align_floor_model", "align_floor_psf_px", "align_floor_kmin"}

# cited file -> {line: text on that line}
ANCHORS = {
    "PHASE_5_G5_PREREGISTRATION_DRAFT_v0.md": {129: "H1 safety", 130: "H2 usefulness, single", 135: "H6 cost",
                                               202: "S1-S4 only", 234: "noise / blur only as held-out", 248: "PH-15"},
    "README.md": {786: "**0/78**", 970: "AE 25/78 (not met)", 971: "0/78", 1034: "**25/78**", 1045: "19/24",
                  1062: "stays missed by 1", 1133: "2.13 s"},
    "S3_DYNAMIC_READING_DESIGN.md": {40: "no first turn without a KNOWN B0"},
    "STEP15B_STATUS_PARTIAL.md": {52: "| nominal | 9", 76: "1.7-2.2 h", 79: "not judged"},
    "STEP15B_PROTOCOL.md": {114: "split the criterion, disclosed"},
    "G5_OPEN_DECISIONS.md": {214: "lower bound 0.87"},
    "G5_DECISION_BRIEF_DRAFT.md": {28: "FK of the robot's own joints", 43: "wrist view"},
    "G5_PREREG_OUTLINE_DRAFT.md": {116: "1.4-1.8x", 160: "pose estimator still missing"},
    "render_step9.py": {21: "1.3-1.7x"},
    "render_step5.py": {161: "-3e-3, 3e-3"},
}


def _text(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def _rows(name: str) -> list[dict]:
    return json.loads(_text(HERE / name))["rows"]


def test_v0_is_kept_unchanged():
    assert hashlib.sha256(V0.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == V0_SHA256_LF


def test_v1_banner_and_change_log():
    text = _text(V1)
    assert "DRAFT v1 — NOT IN FORCE" in text.splitlines()[2]
    assert text.index("## Change log v0 → v1") < text.index("## 0. Disclosure")
    ids = [int(n) for n in re.findall(r"^\| V1-(\d+) \|", text, flags=re.M)]
    assert ids == list(range(1, len(ids) + 1)) and len(ids) >= 19
    assert "⟦PH-" not in text and "⟦WAIT" in text and "⟦FREEZE" in text


def test_v1_maps_every_v0_placeholder_to_a_recommendation_or_wait():
    v0_ids = set(re.findall(r"^\| PH-(\d+) \|", _text(V0), flags=re.M))
    rows = dict(re.findall(r"^\| PH-(\d+) \|[^|]*\| ([^|]*) \|", _text(V1), flags=re.M))
    assert set(rows) == v0_ids and len(v0_ids) == 23
    recs = set(re.findall(r"^### (G5-\d+):", _text(REC), flags=re.M))
    assert all(r == "wait" or r in recs for r in rows.values())
    assert set(re.findall(r"Rec (G5-\d+)", _text(V1))) <= recs


def test_v1_settings_equal_the_committed_configurations():
    sec = _text(V1).split("## 8. Settings", 1)[1].split("\n## 9.", 1)[0]
    table = {k: json.loads(v) for k, v in re.findall(r"^\| (\w+) \| (.+?) \|$", sec, flags=re.M) if k != "Field"}
    cfg14 = json.loads(_text(HERE / "results_noise14_A_nominal.json"))["cfg"]
    cfg15b = json.loads(_text(HERE / "results_step15b_dev_levels_c1_opt_white.json"))["cfg"]
    assert table == cfg15b
    assert {k: v for k, v in table.items() if k not in FLOOR} == cfg14


def test_v1_development_figures_equal_the_committed_rows():
    rows = _rows("results_noise14_A_nominal.json")
    by_state = defaultdict(list)
    for r in rows:
        if r["set"] == "step10_fused":
            by_state[r["tag"]].append(r["outcome"] == "identified")
    assert len(by_state) == 22 and all(len(v) == 3 for v in by_state.values())
    assert sum(all(v) for v in by_state.values()) == 21 and sum(any(v) for v in by_state.values()) == 21
    single = [sum(r["set"] == "step9" and r["seed"] == s and r["outcome"] == "identified" for r in rows)
              for s in (0, 1, 2)]
    assert single == [9, 9, 7]
    bright = [r["outcome"] for r in rows if r["set"] == "step10_fused" and "_bright_" in r["tag"]]
    assert bright == ["identified"] * 15
    text = _text(V1)
    for quoted in ("**21/22**", "9, 9 and 7", "15/15", "25/78", "63/66", "0/78, 0/66"):
        assert quoted in text


def test_seed_sub_blocks_are_disjoint_and_inside_the_block():
    sec = _text(V1).split("### 3.3 Seeds", 1)[1].split("### 3.4", 1)[0]
    blocks = [(int(a), int(b)) for a, b in re.findall(r"^\s*\| (\d{5})-(\d{5}) \|", sec, flags=re.M)]
    assert blocks[0][0] == 54000 and blocks[-1][1] == 55999
    assert all(b[0] == a[1] + 1 for a, b in zip(blocks, blocks[1:]))
    sizes = re.findall(r"^\s*\| (\d{5})-(\d{5}) \|[^|]*\| (\d+) \+ (\d+) \|", sec, flags=re.M)
    assert len(sizes) == 4 and all(int(n) + int(r) <= int(b) - int(a) + 1 for a, b, n, r in sizes)
    excluded = [(28151, 28199), (29800, 29809), (33000, 33999), (34000, 34999), (52000, 52999)]
    assert all(hi < 54000 or lo > 55999 for lo, hi in excluded)


def test_every_recommendation_has_one_option_list_and_one_log_row():
    parts = re.split(r"^### (G5-\d+):", _text(REC).split("\n## 2.", 1)[0], flags=re.M)[1:]
    ids = parts[::2]
    assert ids == [f"G5-{i}" for i in range(1, len(ids) + 1)] and len(ids) == 15
    for i, body in zip(ids, parts[1::2]):
        assert body.count("- **Options:**") == 1 and body.count("**Recommendation") == 1, i
        logs = re.findall(r"^```text\n(\| P-2xx \|.*\|)\n```$", body, flags=re.M)
        assert len(logs) == 1 and f"**{i}: " in logs[0] and logs[0].count(" | ") == 2, i
        assert "not in force" in logs[0] and "P-214" in logs[0], i


@pytest.mark.parametrize("doc", [V1, REC], ids=["v1", "recommendations"])
def test_line_citations(doc):
    text = _text(doc)
    alias = {"v0": V0.name, "README": "README.md", "S3 note": "S3_DYNAMIC_READING_DESIGN.md"}
    text = re.sub(r"D52 README:\d+", "", text)                            # other branch: not checkable here
    names = "|".join(re.escape(n) for n in sorted([*ANCHORS, *alias], key=len, reverse=True))
    cites = re.findall(rf"(?<![\w/])({names}):(\d+)", text)
    assert len(cites) >= 10
    for name, line in cites:
        f = alias.get(name, name)
        token = ANCHORS[f][int(line)]                                     # KeyError: register the new citation
        assert token in _text(HERE / f).splitlines()[int(line) - 1], (f, line)
