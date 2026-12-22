"""D49: the G6 pre-registration draft v0 quotes the mandatory recolouring wording verbatim and carries its status
banner (documents only; no simulation)."""
from __future__ import annotations

import re

import d49_readonly as RO
from rubiknetic.g6.recolour import REPORT_WORDING

DRAFT = RO.REPO / "experiments" / "D49_g6_offline" / "PHASE_6_G6_PREREGISTRATION_DRAFT_v0.md"


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s)


def test_report_wording_quoted_verbatim():
    text = _norm(DRAFT.read_text(encoding="utf-8"))
    for key in ("claim_term", "method_sentence", "what_it_shows", "what_it_does_not_show"):
        assert _norm(REPORT_WORDING[key]) in text, key
    for phrase in REPORT_WORDING["forbidden_phrases"]:
        assert f'"{phrase}"' in text


def test_status_banner_and_placeholders():
    text = DRAFT.read_text(encoding="utf-8")
    assert "DRAFT v0 — NOT IN FORCE" in text.splitlines()[2]
    assert "Requires G4 sign-off and user decisions" in text.splitlines()[2]
    used = set(re.findall(r"⟦PH-(\d+)", text))
    table = set(re.findall(r"^\| PH-(\d+) \|", text, flags=re.M))
    assert used <= table                      # every placeholder used in the text is listed in §9.2


# --------------------------------------------------------------------------------------------- draft v1 (ninth session)
DRAFT_V1 = RO.HERE / "PHASE_6_G6_PREREGISTRATION_DRAFT_v1.md"
V0_SHA256_LF = "b1f4a738b17e6e8efa29194bf8036a184d755200cc91e091c722cdd65de1321e"   # v0 as committed at 8584df4


def test_v0_is_kept_unchanged():
    import hashlib
    assert hashlib.sha256(DRAFT.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == V0_SHA256_LF


def test_v1_banner_wording_and_change_log():
    text = DRAFT_V1.read_text(encoding="utf-8")
    assert "DRAFT v1 — NOT IN FORCE" in text.splitlines()[2]
    assert "Requires G4 sign-off and user decisions" in text.splitlines()[2]
    assert text.index("## Change log v0 → v1") < text.index("## 0. Disclosure")
    norm = _norm(text)
    for key in ("claim_term", "method_sentence", "what_it_shows", "what_it_does_not_show"):
        assert _norm(REPORT_WORDING[key]) in norm, key
    for phrase in REPORT_WORDING["forbidden_phrases"]:
        assert f'"{phrase}"' in norm


def _n_brief_ids() -> int:
    text = (RO.HERE / "G6_DECISION_BRIEF_DRAFT.md").read_text(encoding="utf-8")
    ids = [int(g) for g in re.findall(r"^\| G-(\d+) \|", text.split("## 2. Full list", 1)[1].split("\n## ", 1)[0], flags=re.M)]
    assert ids == list(range(1, len(ids) + 1)) and len(ids) >= 33
    return len(ids)


def test_v1_placeholders_are_brief_ids_and_every_v0_placeholder_is_mapped():
    text = DRAFT_V1.read_text(encoding="utf-8")
    assert "⟦PH-" not in text                                  # v0's PH placeholders are all replaced
    used = {int(n) for n in re.findall(r"⟦G-(\d+)", text)}
    n = _n_brief_ids()
    assert used and used <= set(range(1, n + 1))                # brief G-1..G-n (G-32, G-33: eleventh session)
    rows = re.findall(r"^\| G-(\d+) \|[^|]*\| ([^|]*) \|", text, flags=re.M)
    assert [int(g) for g, _ in rows] == list(range(1, n + 1))   # §9.2 lists every decision once, in order
    mapped = {int(p) for _, cell in rows for p in re.findall(r"PH-(\d+)", cell)}
    assert mapped == set(range(1, 27)) - {21}                   # PH-21 was the freeze slot
    assert "PH-21" in text and "⟦FREEZE" in text


def test_v1_code_anchors_hold():
    """§13: every listed D49 `file:line` still holds its token (so the draft's code citations are current)."""
    text = DRAFT_V1.read_text(encoding="utf-8")
    sec = _norm(text.split("## 13. Code anchors checked by test", 1)[1])
    anchors = re.findall(r"`([\w]+\.py):(\d+)` ([^;`]+?)(?:;|\.\s*$)", sec)
    assert len(anchors) >= 30
    for f, line, token in anchors:
        lines = (RO.HERE / f).read_text(encoding="utf-8").splitlines()
        assert token.strip() in lines[int(line) - 1], (f, line, token)


# --------------------------------------------------------------------------------------------- draft v2 (twenty-first session)
DRAFT_V2 = RO.HERE / "PHASE_6_G6_PREREGISTRATION_DRAFT_v2.md"
V1_SHA256_LF = "aaea0c93bd801b0550752ede8578f2ba8377b2a98f67ad1654966efc4c89d597"   # v1 as committed at 23bfd20
G4_SCOPE_PHRASE = "(c1 one-layer receives only, narrowed after PR2)"                  # P-211 (b), verbatim


def test_v1_is_kept_unchanged():
    import hashlib
    assert hashlib.sha256(DRAFT_V1.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == V1_SHA256_LF


def test_v2_banner_wording_and_change_log():
    text = DRAFT_V2.read_text(encoding="utf-8")
    assert "DRAFT v2 — NOT IN FORCE" in text.splitlines()[2]
    assert "Requires G4 sign-off and user decisions" in text.splitlines()[2]
    assert text.index("## Change log v1 → v2") < text.index("## Change log v0 → v1") < text.index("## 0. Disclosure")
    norm = _norm(text)
    for key in ("claim_term", "method_sentence", "what_it_shows", "what_it_does_not_show"):
        assert _norm(REPORT_WORDING[key]) in norm, key
    for phrase in REPORT_WORDING["forbidden_phrases"]:
        assert f'"{phrase}"' in norm
    v2_rows = re.findall(r"^\| V2-(\d+) \|", text, flags=re.M)
    assert [int(r) for r in v2_rows] == list(range(1, len(v2_rows) + 1)) and len(v2_rows) >= 7


def test_v2_placeholders_and_decision_table():
    text = DRAFT_V2.read_text(encoding="utf-8")
    assert "⟦PH-" not in text and "⟦P-NNN⟧" not in text
    used = {int(n) for n in re.findall(r"⟦G-(\d+)", text)}
    n = _n_brief_ids()
    assert used and used <= set(range(1, n + 1))
    rows = re.findall(r"^\| G-(\d+) \|[^|]*\| ([^|]*) \|", text, flags=re.M)
    assert [int(g) for g, _ in rows] == list(range(1, n + 1))
    mapped = {int(p) for _, cell in rows for p in re.findall(r"PH-(\d+)", cell)}
    assert mapped == set(range(1, 27)) - {21}


def test_v2_code_anchors_hold():
    text = DRAFT_V2.read_text(encoding="utf-8")
    sec = _norm(text.split("## 13. Code anchors checked by test", 1)[1])
    anchors = re.findall(r"`([\w]+\.py):(\d+)` ([^;`]+?)(?:;|\.\s*$)", sec)
    assert len(anchors) >= 31
    for f, line, token in anchors:
        lines = (RO.HERE / f).read_text(encoding="utf-8").splitlines()
        assert token.strip() in lines[int(line) - 1], (f, line, token)


def test_v2_hold_rule_and_scope_phrase():
    """V2-1 / V2-3: §3.2 states the declared hold the code enforces; the G4 scope phrase of P-211 (b) is carried."""
    import g6_integrity as GI
    import g6_runner as RN
    text = DRAFT_V2.read_text(encoding="utf-8")
    sec32 = _norm(text.split("### 3.2 Start state and holds", 1)[1].split("### 3.3", 1)[0])
    assert f'`DECLARED_HOLD = "{GI.DECLARED_HOLD}"`' in sec32 and GI.DECLARED_HOLD == RN.DECLARED_HOLD == "c1"
    assert "P-211" in sec32 and "withdrawn" in sec32
    assert not hasattr(GI, "HOLD_BY_SEED_PARITY") and not hasattr(RN, "HOLD_BY_SEED_PARITY")
    sec35 = _norm(text.split("### 3.5 Scramble realisation", 1)[1].split("\n## ", 1)[0])
    assert sec35.count(G4_SCOPE_PHRASE) >= 3                    # the P-211 quote, the G6 form, the claim sentence
    sec54 = _norm(text.split("### 5.4 Verdict", 1)[1].split("\n## ", 1)[0])
    assert "a hold other than the declared hold (c1)" in sec54 and "hold parity" not in sec54
    assert G4_SCOPE_PHRASE in _norm(text.split("## 0. Disclosure", 1)[1].split("\n## 1.", 1)[0])
