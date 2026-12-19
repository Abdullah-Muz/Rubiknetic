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
