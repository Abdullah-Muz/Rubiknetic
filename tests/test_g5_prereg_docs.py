"""G5 pre-registration documents (documents and committed JSON only; no MuJoCo, render, numpy or project import).

Checks: draft v0 is unchanged; draft v1 carries its banner, a numbered change log and every v0 placeholder; the v1
settings table equals the committed step-14 and step-15b configurations; the development figures quoted in v1 equal the
committed step-14 rows; the seed sub-blocks are disjoint and inside the block; every recommendation has one log row;
the `file.md:line` citations of v1 and the recommendations still point at the text they cite. Draft v2 (2026-12-22):
v1 and the reviewed rows are unchanged; settings, seeds, row format, exact-binomial figures and review coverage of v2. Draft v3 (2026-12-31):
v2.1 is unchanged; banner, settings, seeds, work items, every open rule listed and either asked or marked as open; the numbers it
quotes from result files."""
from __future__ import annotations

import hashlib
import json
import math
import re
from collections import defaultdict
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1] / "experiments" / "D47_g5_perception"
V0 = HERE / "PHASE_5_G5_PREREGISTRATION_DRAFT_v0.md"
V1 = HERE / "PHASE_5_G5_PREREGISTRATION_DRAFT_v1.md"
REC = HERE / "G5_RECOMMENDATIONS_2026-12-22.md"
V2 = HERE / "PHASE_5_G5_PREREGISTRATION_DRAFT_v2.md"
REC2 = HERE / "G5_RECOMMENDATIONS_2026-12-22_v2.md"
RESP = HERE / "RESPONSE_REVIEW_G5_DRAFT_V1.md"
V0_SHA256_LF = "0373abb660096cce689f5523774c604587e69c513e58cde21dbc7936a57e37f3"      # v0 as committed at 879329a2
V1_SHA256_LF = "dd31d97986841c18beb4f58d6e0a704808b993761c2249a8fc7fe6a58c875967"      # v1 as committed at 9a27e360
REC_SHA256_LF = "b631ac2175a0e934e694f4aead44c8b5844c8fe2aadde794fdce1c1cc458db1f"     # reviewed rows, 9a27e360
FLOOR = {"align_floor_model", "align_floor_psf_px", "align_floor_kmin"}

# cited file -> {line: text on that line}
ANCHORS = {
    "PHASE_5_G5_PREREGISTRATION_DRAFT_v0.md": {129: "H1 safety", 130: "H2 usefulness, single", 135: "H6 cost",
                                               202: "S1-S4 only", 234: "noise / blur only as held-out", 248: "PH-15"},
    "README.md": {128: "−1.25°", 571: "**0.017**", 648: "Lagged exposure", 786: "**0/78**", 970: "AE 25/78 (not met)", 971: "0/78", 1034: "**25/78**", 1045: "19/24",
                  1062: "stays missed by 1", 1133: "2.13 s"},
    "S3_DYNAMIC_READING_DESIGN.md": {40: "no first turn without a KNOWN B0"},
    "STEP15B_STATUS_PARTIAL.md": {52: "| nominal | 9", 76: "1.7-2.2 h", 79: "not judged"},
    "STEP15B_PROTOCOL.md": {114: "split the criterion, disclosed"},
    "G5_OPEN_DECISIONS.md": {214: "lower bound 0.87"},
    "G5_FEASIBILITY_DESIGN.md": {43: "~1° bias"},
    "G5_DECISION_BRIEF_DRAFT.md": {130: "2.5 mm", 28: "FK of the robot's own joints", 43: "wrist view"},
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


@pytest.mark.parametrize("doc", [V1, REC, V2], ids=["v1", "recommendations", "v2"])
def test_line_citations(doc):
    text = _text(doc)
    alias = {"v0": V0.name, "README": "README.md", "S3 note": "S3_DYNAMIC_READING_DESIGN.md"}
    text = re.sub(r"D52 README:\d+", "", text)                            # other branch: not checkable here
    names = "|".join(re.escape(n) for n in sorted([*ANCHORS, *alias], key=len, reverse=True))
    cites = re.findall(rf"(?<![\w/])({names}):(\d+)", text)
    assert len(cites) >= 8                                                # the pattern still finds citations
    for name, line in cites:
        f = alias.get(name, name)
        token = ANCHORS[f][int(line)]                                     # KeyError: register the new citation
        assert token in _text(HERE / f).splitlines()[int(line) - 1], (f, line)


# ------------------------------------------------------------------------------------------- draft v2 (2026-12-22)
def _tail(n: int, k: int, p: float) -> float:
    """P(X >= k) for X ~ Bin(n, p), exact sum."""
    return math.fsum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


def test_v1_and_the_reviewed_rows_are_kept_unchanged():
    for path, sha in ((V1, V1_SHA256_LF), (REC, REC_SHA256_LF)):
        assert hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == sha


def test_v2_banner_settings_seeds_and_placeholders():
    v1, v2 = _text(V1), _text(V2)
    assert "DRAFT v2 — NOT IN FORCE" in v2.splitlines()[2]
    settings = [re.findall(r"^\| \w+ \| .+? \|$", t.split("\n## 8. Settings", 1)[1].split("\n## 9.", 1)[0], flags=re.M)
                for t in (v1, v2)]
    assert settings[0] == settings[1] and len(settings[1]) > 50            # v1's table is checked against the JSON
    sec = v2.split("### 3.5 Seeds", 1)[1].split("### 3.6", 1)[0]
    rows = re.findall(r"^\s*\| (\d{5})-(\d{5}) \|[^|]*\| (?:(\d+) \+ (\d+)|none) \|", sec, flags=re.M)
    assert rows[0][0] == "54000" and rows[-1][1] == "55999"
    assert all(int(b[0]) == int(a[1]) + 1 for a, b in zip(rows, rows[1:]))
    assert all(int(n) + int(r) <= int(b) - int(a) + 1 for a, b, n, r in rows if n)
    ph = dict(re.findall(r"^\| PH-(\d+) \|[^|]*\| ([^|]*) \|", v2, flags=re.M))
    recs = set(re.findall(r"^### (G5-\d+):", _text(REC2), flags=re.M))
    assert set(ph) == {str(i) for i in range(1, 24)} and set(ph.values()) <= recs
    assert set(re.findall(r"W-(\d+)", v2)) - {"n"} <= set(re.findall(r"^\| W-(\d+) \|", v2, flags=re.M))


def test_v2_rows_stand_alone():
    parts = re.split(r"^### (G5-\d+):", _text(REC2).split("\n## 3.", 1)[0], flags=re.M)[1:]
    ids = parts[::2]
    assert ids == [f"G5-{i}" for i in range(1, 19)]
    for i, body in zip(ids, parts[1::2]):
        logs = re.findall(r"^```text\n(\| P-2xx \|.*\|)\n```$", body, flags=re.M)
        assert len(logs) == 1 and f"**{i}: " in logs[0] and logs[0].count(" | ") == 2, i
        assert re.search(rf"Source: `experiments/D47_g5_perception/{re.escape(REC2.name)}` {i}, branch "
                         r"`g5-perception-kickoff`, commit `(?:[0-9a-f]{8}|@@COMMIT@@)`\.", logs[0]), i
        assert "not in force" in logs[0] and "v1 §" not in logs[0] and "v2 §" not in logs[0], i
    text = _text(REC2)
    assert "(amends P-181 R1" in text and "(amends P-202 (1)" in text


def test_v2_binomial_figures():
    for n, k, lo, a in ((315, 267, .80, .025), (60, 37, .50, .05), (12, 10, .50, .05), (150, 142, .90, .05),
                        (120, 114, .90, .05), (165, 156, .90, .05)):       # k is the smallest count meeting the line
        assert _tail(n, k, lo) <= a < _tail(n, k - 1, lo), (n, k)
    assert 1 - _tail(420, 18, .0625) <= .05 < 1 - _tail(420, 19, .0625)     # alias line: at most 17 of 420
    limit = 1 - .5 ** (1 / 24.1)
    assert round(limit, 3) == .028 and (1 - limit) ** 105 <= .05 < (1 - limit) ** 104
    for value, want in ((_tail(420, 300, .77), "0.997"), (_tail(420, 300, .72), "0.626"), (_tail(420, 300, .70), "0.281"),
                        (_tail(360, 300, .77), "0.002"), (_tail(60, 37, .7) ** 4, "0.770"), (_tail(60, 37, .6) ** 4, "0.041")):
        assert f"{value:.3f}" == want
    assert f"{_tail(315, 267, .77):.4f}" == "0.0004"
    assert _tail(404, 300, .77) >= .90 > _tail(403, 300, .77)


def test_v2_alias_fault_figures_equal_the_committed_rows():
    kinds, alias_states = defaultdict(int), set()
    for r in _rows("results_noise14_A_nominal.json"):
        if r["set"] in ("step9", "step10_view2"):
            for cam, kind in (r.get("camera_faults") or {}).items():
                kinds[cam, kind] += 1
                if kind == "alignment_alias":
                    assert "pose_jitter" in r["tag"]
                    alias_states.add(int(re.match(r"[BR](\d+)_", r["tag"]).group(1)))
    assert kinds == {("rig_az270_el15", "alignment_alias"): 3, ("low_az30_el15", "poor_alignment"): 20}
    assert len(alias_states) == 2


def test_response_covers_every_finding():
    text = _text(RESP)
    found = {int(n) for n in re.findall(r"^\| (\d+) ", text, flags=re.M)}
    assert found >= set(range(1, 19))
    log = _text(V2).split("## Change log v1 → v2", 1)[1].split("\n## 0.", 1)[0]
    cited = {int(n) for cell in re.findall(r"^\| V2-\d+ \| ([\d, ]+)", log, flags=re.M) for n in re.findall(r"\d+", cell)}
    assert cited >= set(range(1, 19))


# ----------------------------------------------------------------------------------------- draft v2.1 (2026-12-22)
V21 = HERE / "PHASE_5_G5_PREREGISTRATION_DRAFT_v2_1.md"
REC21 = HERE / "G5_RECOMMENDATIONS_2026-12-22_v2_1.md"
RESP2 = HERE / "RESPONSE_REVIEW2_G5_DRAFT_V2.md"
V2_SHA256_LF = "5ee64e4f091f0622742fb47eb4d44ea7976bfd0ccf5491d5bea6656044e6845b"       # v2 as committed at a61a8ac9
REC2_SHA256_LF = "eede37c885c7501db329b87d521e42fcc1375befbd0e48fe03ec7cc244e0bcb9"     # rows v2, d5b936b8


def test_v2_and_its_rows_are_kept_unchanged():
    for path, sha in ((V2, V2_SHA256_LF), (REC2, REC2_SHA256_LF)):
        assert hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == sha


def test_v21_banner_settings_seeds_and_work_items():
    v2, v21 = _text(V2), _text(V21)
    assert "DRAFT v2.1 — NOT IN FORCE" in v21.splitlines()[2]
    table = [t.split("\n## 8. Settings", 1)[1].split("\n## 9.", 1)[0] for t in (v2, v21)]
    assert table[0] == table[1]
    sec = v21.split("### 3.5 Seeds", 1)[1].split("### 3.6", 1)[0]
    rows = re.findall(r"^\s*\| (\d{5})-(\d{5}) \|[^|]*\| (?:(\d+) \+ (\d+)|none) \|", sec, flags=re.M)
    assert rows[0][0] == "54000" and rows[-1][1] == "55999"
    assert all(int(b[0]) == int(a[1]) + 1 for a, b in zip(rows, rows[1:]))
    assert all(int(n) + int(r) <= int(b) - int(a) + 1 for a, b, n, r in rows if n)
    work = [int(n) for n in re.findall(r"^\| W-(\d+) \|", v21, flags=re.M)]
    assert work == list(range(1, 18))
    assert {int(n) for n in re.findall(r"W-(\d+)", v21)} == set(work)
    for phrase in ("115-151", "with probability 0.25", "at most **2 of 105** in S2 and **4 of 165** in S8a"):
        assert phrase in v21


def test_v21_rows_unchanged_or_repointed():
    pat = r"^#{2,3} (G5-\d+):.*?^```text\n(\| P-2xx \|.*?\|)\n```$"
    old, new = (dict(re.findall(pat, _text(p), flags=re.M | re.S)) for p in (REC2, REC21))
    assert list(new) == [f"G5-{i}" for i in range(1, 19)] == list(old)
    same = {i for i in new if new[i] == old[i]}
    assert same == {"G5-1", "G5-4", "G5-5", "G5-6", "G5-7", "G5-9", "G5-15"}
    for i in set(new) - same:
        assert re.search(rf"Source: `experiments/D47_g5_perception/{re.escape(REC21.name)}` {i}, branch "
                         r"`g5-perception-kickoff`, commit `(?:[0-9a-f]{8}|@@COMMIT@@)`\.", new[i]), i
        assert "draft v2.1, not in force" in new[i] and new[i].count(" | ") == 2, i
    assert "narrower" not in _text(REC21) and "gate-reading question" not in _text(REC21)


def test_v21_binomial_figures():
    def ub(k, n, p):                                            # P(X <= k): the line is met iff this is <= 0.05
        return 1 - _tail(n, k + 1, p)
    assert ub(2, 105, .062) <= .05 < ub(3, 105, .062) and ub(4, 165, .062) <= .05 < ub(5, 165, .062)
    assert .972 ** 106 <= .05 < .972 ** 105 and .972 ** 120 <= .05
    assert ub(2, 105, 3 / 15) < 1e-6 and ub(4, 165, 3 / 15) < 1e-6
    for n, k, lo in ((30, 20, .50), (30, 28, .80)):
        assert _tail(n, k, lo) <= .05 < _tail(n, k - 1, lo)
    assert f"{_tail(12, 10, .7):.2f}" == "0.25" and f"{_tail(12, 10, .5):.2f}" == "0.02"
    r = math.sqrt(3) * 28.5
    assert abs(r - 49.4) < .05 and round(math.degrees(2 * math.asin(.7 / 2 / r)), 1) == .8


def test_response2_covers_every_finding():
    found = {int(n) for n in re.findall(r"N(\d+)", _text(RESP2).split("**Other points", 1)[0])}
    assert found >= set(range(1, 15))


def test_v21_line_citations():
    text = _text(V21)
    alias = {"README": "README.md", "S3 note": "S3_DYNAMIC_READING_DESIGN.md"}
    names = "|".join(re.escape(n) for n in sorted([*ANCHORS, *alias], key=len, reverse=True))
    cites = re.findall(rf"(?<![\w/])({names}):(\d+)", text)
    assert len(cites) >= 7
    for name, line in cites:
        f = alias.get(name, name)
        assert ANCHORS[f][int(line)] in _text(HERE / f).splitlines()[int(line) - 1], (f, line)


# ------------------------------------------------------------------------------------------- draft v3 (2026-12-31)
V3 = HERE / "PHASE_5_G5_PREREGISTRATION_DRAFT_v3.md"
CHG3, ASK3 = HERE / "PHASE_5_G5_V3_CHANGES.md", HERE / "PHASE_5_G5_V3_QUESTIONS.md"
V21_SHA256_LF = "1ed8a0fb95aaa300d584d79feaf704b027f844931f9475da44fb434228da8663"      # v2.1 as last committed on 2026-12-22
REC21_SHA256_LF = "2027b8574c11437963a8ab9272ea9ada771a68045d46a7b5ef4e386df3b5e9ca"


def test_v21_is_kept_unchanged():
    for path, sha in ((V21, V21_SHA256_LF), (REC21, REC21_SHA256_LF)):
        assert hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == sha


def test_v3_banner_settings_seeds_and_work_items():
    v21, v3 = _text(V21), _text(V3)
    assert "DRAFT v3 — NOT IN FORCE" in v3.splitlines()[2]
    settings = [re.findall(r"^\| \w+ \| .+? \|$", x.split("\n## 8. Settings", 1)[1].split("\n## 9.", 1)[0], flags=re.M) for x in (v21, v3)]
    assert settings[0] == settings[1] and len(settings[1]) > 50
    sec = v3.split("### 3.5 Seeds", 1)[1].split("### 3.6", 1)[0]
    rows = re.findall(r"^\s*\| (\d{5})-(\d{5}) \|[^|]*\| (?:(\d+) \+ (\d+)|none) \|", sec, flags=re.M)
    assert rows[0][0] == "54000" and rows[-1][1] == "55999"
    assert all(int(b[0]) == int(a[1]) + 1 for a, b in zip(rows, rows[1:]))
    assert all(int(n) + int(r) <= int(b) - int(a) + 1 for a, b, n, r in rows if n)
    work = [int(n) for n in re.findall(r"^\| W-(\d+) \|", v3, flags=re.M)]
    assert work == list(range(1, 22))
    assert {int(n) for n in re.findall(r"W-(\d+)", v3)} == set(work)


def test_v3_hypotheses_and_their_numbers_are_those_of_v21():
    pick = lambda x: re.findall(r"^\| H\d+x? .*\|$", _text(x), flags=re.M)  # noqa: E731
    assert pick(V3) == pick(V21) and len(pick(V3)) == 12          # ten hypotheses, two rows of section 6.2


def test_v3_every_open_rule_is_listed_and_asked_or_marked():
    v3, ask = _text(V3), _text(ASK3)
    listed = {int(o): q for o, q in re.findall(r"^\| O-(\d+) \|.*\| ([^|]*) \|$", v3, flags=re.M)}
    assert list(listed) == list(range(1, 11))
    body = v3.split("### 9.2 Open rules", 1)[0]
    used = {int(o) for m in re.findall(r"⟦OPEN ([^⟧]*)⟧", body) for o in re.findall(r"O-(\d+)", m)}
    assert used == set(listed)
    for m in re.findall(r"⟦OPEN ([^⟧]*)⟧", v3):                            # a mark that names a question names the right one
        for o, q in re.findall(r"^O-(\d+), (Q\d)", m):
            assert listed[int(o)].startswith(f"**{q}**"), m
    asked = sorted(q for v in listed.values() for q in re.findall(r"\*\*Q(\d)\*\*", v))
    quoted = re.findall(r"^> \*\*(\d)\. ", ask, flags=re.M)
    assert asked == quoted == [str(i) for i in range(1, 7)]
    assert ask.count("> - **I recommend") == 6 and ask.count("> - **Strongest objection:**") == 6
    for part in re.split(r"^> \*\*\d\. ", ask, flags=re.M)[1:]:           # every question says whether a yes makes passing easier or harder
        assert re.search(r"makes passing (much )?(easier|harder)|A yes does both", part), part[:80]


def test_v3_change_table_is_complete():
    text = _text(CHG3)
    ids = [int(n) for n in re.findall(r"^\| V3-(\d+) \|", text, flags=re.M)]
    assert sorted(ids) == list(range(1, len(ids) + 1)) and len(ids) == 30
    first = text.split("## 1. ", 1)[1].split("## 2. ", 1)[0]
    for row in re.findall(r"^\| V3-\d+ \|.*$", first, flags=re.M):
        cells = [c.strip() for c in row.strip("| ").split(" | ")]
        assert len(cells) == 7 and re.search("easier|harder|same|both", cells[4]), row
        assert re.search(r"yes|no\b|after|look", cells[5]), row


def test_v3_numbers_equal_the_result_files():
    v3 = _text(V3)
    acc = [r["truth"] for r in _rows("results_step22_count.json") if r["d5"] == "CALIBRATED"]
    broken = [x for x in acc if not x["plan_camera_lines_met"]]
    place = [x for x in broken if max(x["camera_position_mm"]) > 1.0]
    assert (len(acc), len(broken), len(place)) == (69, 14, 13)
    assert "Of 69\n  made-up setups that d5 accepted, 14 break at least one of the five: 13 the 1 mm line, 1 only another one" in v3
    r5 = json.loads(_text(HERE / "results_step23_r5_score.json"))
    r6 = json.loads(_text(HERE / "results_step24_r6.json"))["rigs"]
    assert f"{r5['values']['cube_120_mm']:.3f}" == "0.042" and "at most 0.042 mm off" in v3
    assert [f"{r['values']['cube_120_mm']:.3f}" for r in r6] == ["0.032", "0.043", "0.038"] and "0.032, 0.043 and 0.038 mm" in v3
    assert r5["lines"] == {"cube_120_mm": .35, "sticker_mean_shift_px": 3.0, "sticker_residual_px": .5, "silhouette_p99_px": 2.0}
    src = _text(HERE / "step22_d5.py")
    for field, value in (("quarter_px", "0.20"), ("repeat_px", "0.55"), ("cube_mm", "0.15"), ("size_pct", "0.5")):
        assert re.search(rf"^    {field}: float = {re.escape(value)}\b", src, flags=re.M), field
        assert f"above {value}" in v3
    assert f"{_tail(60, 54, .95):.2f} {_tail(60, 54, .90):.2f}" == "0.97 0.61" and "0.97 if d5 refuses 5 %" in v3
    assert f"{_tail(40, 38, .95):.2f}" == "0.68"


def test_v3_line_citations():
    text = _text(V3)
    alias = {"README": "README.md", "S3 note": "S3_DYNAMIC_READING_DESIGN.md"}
    names = "|".join(re.escape(n) for n in sorted([*ANCHORS, *alias], key=len, reverse=True))
    cites = re.findall(rf"(?<![\w/])({names}):(\d+)", text)
    assert len(cites) >= 7
    for name, line in cites:
        f = alias.get(name, name)
        assert ANCHORS[f][int(line)] in _text(HERE / f).splitlines()[int(line) - 1], (f, line)


def test_v3_the_plan_the_changes_and_the_questions_say_the_same_about_a_failed_s1_and_the_table_of_slides():
    v3, chg, ask = _text(V3), _text(CHG3), _text(ASK3)
    choice = _text(HERE / "BLIND_TEST_SLIDE_CHOICE_DRAFT.md")
    assert "**That holds until the user has answered.**" in v3 and "the old plan says that the camera part has failed" in ask
    assert "**easier,** twice" in chg and "which allowed repeats" not in chg
    assert "simulator's true cube poses" in v3 and "simulation's true positions, not from cameras" in ask and "narrower" in ask
    for text in (v3, chg, ask):
        assert "BLIND_TEST_SLIDE_CHOICE_DRAFT.md" in text
    assert "The user has chosen way 1 (2026-12-31" in choice and "before the first scored tour of G4 flies" in choice
