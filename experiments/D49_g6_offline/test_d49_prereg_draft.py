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


def test_v1_placeholders_are_brief_ids_and_every_v0_placeholder_is_mapped():
    text = DRAFT_V1.read_text(encoding="utf-8")
    assert "⟦PH-" not in text                                  # v0's PH placeholders are all replaced
    used = {int(n) for n in re.findall(r"⟦G-(\d+)", text)}
    assert used and used <= set(range(1, 32))                   # brief G-1..G-31 (G-29..G-31: tenth session)
    rows = re.findall(r"^\| G-(\d+) \|[^|]*\| ([^|]*) \|", text, flags=re.M)
    assert [int(g) for g, _ in rows] == list(range(1, 32))      # §9.2 lists every decision once, in order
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
