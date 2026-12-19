"""Which G4 Appendix A failure-reason mapping the loaded G4 ``criteria.py`` implements (UNSCORED; DRAFT; D49).

Why (``FACT``): the user approved under P-202 (2) (DECISION_LOG on ``main``, 085334c) the clearer G4 reason mapping of
``docs/G4_REASON_MAPPING_PROPOSAL.md`` (branch ``g4-postpilot-prep``, commit de3e15f), to be applied only at the G4
freeze. Before it, every clean tour that ended in an online SAFE_STOP gets the G4-table reason ``OTHER`` (its first
failing criterion is "5.1 ops-recorded"); after it, the reason names the cause (D10: s28147 ``ROBOT_COLLISION``,
s28148 / s28149 / s28150 ``HANDOFF_FAILURE``; proposal section 4). G6 reads that reason as its SECONDARY reason
(``g6_verdict`` ``reason_g4_table``, ``g6_reasons`` ``secondary_g4_table``) and from ``first_failing_criterion``
(sub-labels of rule M7), so G6 tests must hold explicit expected values for both mappings.

How (no frozen file is touched; the criteria module is only called):
  * version marker: the proposal's part A adds ``reason_detail`` and ``STOP_REASON_TABLE``, part B adds
    ``CRITERION_ORDER``;
  * behaviour probe: ``failure_reason`` on a synthetic stopped clean tour (``PROBE_STOP``; "OTHER" before,
    "HANDOFF_FAILURE" after) and ``first_failing_criterion`` on two ids of one section in reverse text order
    (``PROBE_ORDER``; list order before, section text order after).
Both must agree on one mapping; anything else (part A without part B, a marker without the behaviour, a changed
probe answer) raises ``MappingUnknown`` -- a test then fails instead of guessing which expectations apply.

``PATCHES``: parts A and B of the proposal, extracted byte-identically from its Appendix A with the proposal's awk line
(SHA-256 below; the same digest is checked in ``test_d49_g4_reason_mapping.py``). ``patched_criteria`` applies only
their ``criteria.py`` hunks to a COPY of a criteria file in a temporary directory (``git apply`` outside any
repository) and loads that copy under a private module name; it is used by tests only.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRE = "pre_p202_2"          # G4 criteria before the P-202 (2) mapping (main 085334c, g4-freeze-prep 0f0258a)
MAPPED = "p202_2"           # docs/G4_REASON_MAPPING_PROPOSAL.md parts A + B applied (at the G4 freeze)
MODES = (PRE, MAPPED)
SOURCE = "g4-postpilot-prep de3e15f docs/G4_REASON_MAPPING_PROPOSAL.md, Appendix A"
PATCH_DIR = HERE / "g4_p202_2"
PATCHES = (                 # (file, SHA-256 of the extracted block); applied in this order
    ("reason_mapping_A.patch", "388c7eb3450081a20dd13dc576c44b52e98a73d7e6f5fb241026bf01bf3725c6"),
    ("reason_mapping_B.patch", "856848aa011224a202acd34d8156a2ec9b5db3118760e8e146537aea6edb5fc0"),
)
CRITERIA_REL = "experiments/E9_scored_g4/criteria.py"
_SS = "{'k': 13, 'op': 10, 'reason': 'A7d: drop suspected', 't': 40.0, 'state': 'UNKNOWN'}"
PROBE_STOP = [f"[5.1 ops-recorded] SAFE_STOP {_SS} in a clean tour (no fault rule allows it)",
              "[5.4 ops-completed] 10 of 30 planned operations", f"[5.4 safe-stop] safe_stop = {_SS}",
              "[5.4 final-state] observed moves differ from the drawn moves"]
PROBE_STOP_ANSWER = {PRE: "OTHER", MAPPED: "HANDOFF_FAILURE"}
PROBE_ORDER = ["[5.2 core-rot] t0", "[5.2 drift] t2"]
PROBE_ORDER_ANSWER = {PRE: "5.2 core-rot", MAPPED: "5.2 drift"}
MARKERS = {"A": ("reason_detail", "STOP_REASON_TABLE"), "B": ("CRITERION_ORDER",)}

# ---- explicit expected G4-table (SECONDARY) reasons per mapping; nothing else G6 reports differs between them -------
# D10 (the six committed records seen as G6 solves). PRE: results/d10_g6_reason_expectations.json "secondary_g4_table"
# (committed before the code, 4cb22ed). MAPPED: the G4 lane's records-only re-mapping, proposal section 4 ("Reason
# after", FACT there: criteria.evaluate_record on the same six records with parts A + B), reproduced here through
# G6's own failure list in the patched copy (test_d49_g4_reason_mapping.py).
D10_G4_REASON = {
    PRE: {"s28145": None, "s28146": None, "s28147": "OTHER", "s28148": "OTHER", "s28149": "OTHER", "s28150": "OTHER"},
    MAPPED: {"s28145": None, "s28146": None, "s28147": "ROBOT_COLLISION", "s28148": "HANDOFF_FAILURE",
             "s28149": "HANDOFF_FAILURE", "s28150": "HANDOFF_FAILURE"},
}
D10_G4_REASON_COUNTS = {PRE: {"OTHER": 4}, MAPPED: {"HANDOFF_FAILURE": 3, "ROBOT_COLLISION": 1}}
# test_d49_reasons.test_stop_rule_labels: s28148 with its safe_stop.reason replaced by each of ten stop reasons. PRE:
# OTHER (first failing id "5.1 ops-recorded"). MAPPED (derived by hand from proposal section 2, then checked): the
# record keeps its "5.3 A7d-drop" failure (A7d_log drop decision at op 10), which is not one of the stop's consequences
# (STOP_CONSEQUENCES), so the first remaining failing criterion "5.3 A7d-drop" gives HANDOFF_FAILURE for EVERY stop
# reason; the stop-rule table is used only when nothing else fails. FINDING (FACT, probe 2026-12-19): so for "jam_stop",
# "jam_stop+R2" and an unregistered reason the mapped G4 reason (HANDOFF_FAILURE) differs from G6's primary reason
# (EXCESS_FORCE / EXCESS_FORCE / OTHER); the proposal's section 5 sentence "on G6's ten synthetic stop-rule cases, G4's
# new reason equals G6's reason" holds for 7 of the 10 cases only (its test-failure statement is correct).
STOP_CASE_G4_REASON = {PRE: "OTHER", MAPPED: "HANDOFF_FAILURE"}

# ---- criteria.py line citations (g6_reasons.RULES, README / brief / draft ANCHORS) under each mapping ---------------
# Parts A + B insert 38 lines after base line 258 (A: 20, B: 18) and B grows first_failing_criterion by 3 lines, so a
# cited line below CRITERIA_UNCHANGED_BELOW keeps its number and every cited line above it must be listed here (checked
# against the patched copy, token by token, in test_d49_g4_reason_mapping.py). Any OTHER edit of criteria.py at the G4
# freeze moves lines again: the citation tests then fail and the citations are re-pinned (intended).
CRITERIA_UNCHANGED_BELOW = 259
CRITERIA_LINE_AFTER_P202_2 = {400: 438, 463: 501, 493: 531, 549: 587, 743: 781, 770: 808, 978: 1016, 1802: 1843}


class MappingUnknown(RuntimeError):
    pass


def criteria_line(line: int, mode: str) -> int:
    """The line a criteria.py citation of the PRE file has under ``mode``; KeyError for an unlisted moved line."""
    if mode == PRE or line == 0 or line < CRITERIA_UNCHANGED_BELOW:
        return line
    if mode != MAPPED:
        raise ValueError(mode)
    return CRITERIA_LINE_AFTER_P202_2[line]


_IN_USE: list = []


def in_use() -> str:
    """The mapping of the criteria.py this worktree loads (d49_readonly.criteria(); cached)."""
    if not _IN_USE:
        import d49_readonly as RO
        _IN_USE.append(mapping_of(RO.criteria()))
    return _IN_USE[0]


def mapping_of(C) -> str:
    """PRE or MAPPED for a loaded criteria module; raises MappingUnknown unless marker and probes agree."""
    has = {p: all(hasattr(C, n) for n in names) for p, names in MARKERS.items()}
    stop, order = C.failure_reason(PROBE_STOP), C.first_failing_criterion(PROBE_ORDER)
    for mode in MODES:
        want_marker = mode == MAPPED
        if (has["A"] == want_marker and has["B"] == want_marker and stop == PROBE_STOP_ANSWER[mode]
                and order == PROBE_ORDER_ANSWER[mode]):
            return mode
    raise MappingUnknown(f"G4 criteria implement neither mapping cleanly: markers {has}, stop probe {stop!r}, "
                         f"order probe {order!r} (expected {PROBE_STOP_ANSWER} / {PROBE_ORDER_ANSWER})")


def patch_digest_problems() -> list[str]:
    out = []
    for name, sha in PATCHES:
        p = PATCH_DIR / name
        got = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
        if got != sha:
            out.append(f"{name}: SHA-256 {got} != {sha} (not the block extracted from {SOURCE})")
    return out


def apply_to_copy(criteria_src: Path, workdir: Path, parts: tuple = ("A", "B")) -> Path:
    """Copy ``criteria_src`` to ``workdir/experiments/E9_scored_g4/criteria.py`` and ``git apply`` the criteria.py hunks
    of ``parts`` (default A then B) there (outside any repository: GIT_CEILING_DIRECTORIES stops at ``workdir``'s
    parent). Also copies D28 ``analyze_faults.py`` beside it (criteria.py loads it lazily for fault tours). Returns the
    patched copy. Raises CalledProcessError if a part does not apply (the proposal must then be re-validated)."""
    probs = patch_digest_problems()
    if probs:
        raise ValueError("; ".join(probs))
    workdir = Path(workdir)
    dst = workdir / CRITERIA_REL
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(criteria_src, dst)
    af = Path(criteria_src).resolve().parents[2] / "experiments" / "D28_g4_planner" / "analyze_faults.py"
    if af.is_file():
        (workdir / "experiments" / "D28_g4_planner").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(af, workdir / "experiments" / "D28_g4_planner" / "analyze_faults.py")
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(workdir.resolve().parent))
    for name, _sha in PATCHES:
        if name.split("_")[-1].split(".")[0] not in parts:
            continue
        subprocess.run(["git", "apply", f"--include={CRITERIA_REL}", str(PATCH_DIR / name)], cwd=workdir, env=env,
                       check=True, capture_output=True, text=True)
    return dst


def patched_criteria(criteria_src: Path, workdir: Path, parts: tuple = ("A", "B")):
    """The criteria module with the P-202 (2) mapping applied to a temporary copy (tests only; private module name)."""
    import d49_readonly as RO
    dst = apply_to_copy(criteria_src, workdir, parts)
    return RO.load_frozen(dst, "d49_ro_g4_criteria_p202_2_" + "".join(parts))
