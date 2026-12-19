"""Every G5 pre-registration placeholder the D52 tools depend on (DRAFT PROPOSAL; NOT IN FORCE).

Source: ``experiments/D47_g5_perception/PHASE_5_G5_PREREGISTRATION_DRAFT_v0.md`` §9.2 (PH ids), §3.1 (S2 row),
§6 (statistics), ``G5_DECISION_BRIEF_DRAFT.md`` (brief ids) and ``S2_BUDGET.md``. ``FACT``: on 2026-12-19 no
placeholder is decided (DECISION_LOG gate table: G5 NOT STARTED); every ``decided`` flag below is False.

Resolution rule (``resolve``):
  * decided            -> the decided value (basis "decided");
  * undecided, smoke   -> the draft's proposal value, labelled "proposal_smoke_only" in every output;
  * undecided, scored  -> None (basis "undecided"): the builder refuses a scored list and the verdict reports the
                          criterion NOT_JUDGED, never PASS.
Deciding a placeholder = setting ``decided=True`` and ``value`` here in a reviewed commit recorded in
``docs/DECISION_LOG.md`` (a pinned-file change: the manifest's code hashes and placeholder snapshot change with it).

Constants without a PH id are copied from the draft's text (section given) and are equally NOT IN FORCE.
"""
from __future__ import annotations

from dataclasses import dataclass

MODES = ("smoke", "scored")


@dataclass(frozen=True)
class Placeholder:
    pid: str
    text: str
    brief: str
    proposal: object
    decided: bool = False
    value: object = None

    def resolve(self, mode: str) -> tuple[object, str]:
        if mode not in MODES:
            raise ValueError(f"mode {mode!r} not in {MODES}")
        if self.decided:
            return self.value, "decided"
        if mode == "smoke":
            return self.proposal, "proposal_smoke_only"
        return None, "undecided"


_PH = (
    Placeholder("PH-1", "camera model: noise / blur / distortion (executor config)", "B1, E4-1",
                "noiseless_pinhole"),
    Placeholder("PH-2", "exposure: auto-exposure per observation (metering frame) or lagged", "B2, E3-3",
                "auto_exposure_per_observation"),
    Placeholder("PH-3", "alias check / camera-fault criterion: maximum camera faults on unperturbed cameras in S2, "
                "and the bump rule (flagged or compensated within 2 px, step-10 A3) in force", "C1, E2-5, E3-1",
                {"alias_check": "edge_ALIAS10", "max_unperturbed_camera_faults": 0, "bump_rule_in_force": True}),
    Placeholder("PH-5a", "S2 registered seed block [lo, hi]", "A7, E2-3", None),
    Placeholder("PH-5c", "S8 held-out registered seed block [lo, hi] (after G4 sign-off)", "A7, E2-3", None),
    Placeholder("PH-5d", "held-out visual stream index (S8)", "A7", None),
    Placeholder("PH-6", "H1 sample size: minimum reported (KNOWN) states per cell for a PASS", "A3", 300),
    Placeholder("PH-7", "H2 single-instant pass line: exact two-sided 95 % lower bound of the identification rate",
                "E2-1", 0.50),
    Placeholder("PH-8", "S2 non-bright n", "E2-1", 100),
    Placeholder("PH-12", "S2 bright n (reported without a pass line)", "E2-1", 30),
    Placeholder("PH-13", "arm-B postures for posed states", "D1",
                ("B_grasp_open", "B_away", "B_mid")),     # stand-in: the 3 DEVELOPMENT postures (planner postures
                                                          # from recorded tours do not exist yet; README gap G3)
    Placeholder("PH-14", "held-out ranges / S8 cells {cell: [condition, ...]}", "B1 (outline §4)", None),
    Placeholder("PH-15", "condition proportions within the non-bright cell", "E2-1",
                {"clean": 1, "light_shade": 1, "pose_jitter": 1}),
    Placeholder("PH-16", "compute cap for the run (hours of summed record wall time)", "A6", 48.0),
    Placeholder("PH-UNK", "(NEW, proposed by D52) UNKNOWN cap per cell (maximum UNKNOWN fraction); None = reported "
                "by reason only (brief C5: caps only after S3)", "C5", None),
    Placeholder("PH-BRIGHT", "(NEW, proposed by D52) H2 pass line for the bright cell; None = reported only "
                "(PH-12 proposal: reported without a pass line)", "E2-1", None),
)
PLACEHOLDERS: dict[str, Placeholder] = {p.pid: p for p in _PH}

# ---- constants copied from the draft's text (NOT IN FORCE) ------------------------------------------------------
CONFIDENCE = 0.95                      # §6.1: exact two-sided 95 % intervals, one-sided 95 % bounds
H1_BOUND_MAX = 0.01                    # §1.1 H1: one-sided exact 95 % upper bound <= 1.0 % (with PH-6 = 300)
WRONG_FACELET_MAX = 0.005              # §3.1 S2 row: confident wrong facelets <= 0.5 % of read
S2_N_BUMP = 20                         # §3.1 S2 row: >= 20 one-camera bumps of 1-3 deg
BUMP_DEG = (1.0, 3.0)                  # §3.1 S2 row
BUMP_COMPENSATED_TOL_PX = 2.0          # D47 README step 10, rule A3: compensated = alignment within 2 px of required
SCRAMBLE_LEN = 25                      # §3.2: random_scramble(25, s)
MAX_STARTS = 6                         # §7.3 (as G4 draft §7.3): the first start and at most 5 resumes
MIN_FREE_MEM_GB = 5.0                  # §0 item 8 / §6.3: renders wait while MemAvailable < 5 GB
CAMERAS = ("rig_az60_el-30", "rig_az270_el15", "rig_az240_el-60", "low_az30_el15")   # brief B3 option B (FIX4)
N_ORIENTATIONS = 24                    # §3.2: whole-cube orientation uniform over the 24 lattice orientations
SEED_EXCLUDED_RANGES = (               # §3.3: development (used) and excluded ranges; the D49 registry and every G4
    (29800, 29809),                    # block are checked by the operator (step-9 method), not by this constant
    (34000, 34999),
    (28151, 28199),
)
G4_SIGNED_OFF = False                  # DECISION_LOG: G4 AUTHORISED for design and unscored pilots (P-168), not signed
G5_FROZEN = False                      # no G5 pre-registration is frozen: the runner refuses a scored start
PINNED_LIST_SHA256 = {"S2": None, "S8": None}   # ⟦FREEZE⟧: the registered lists' SHA-256, set at the freeze commit


def resolve(pid: str, mode: str) -> tuple[object, str]:
    return PLACEHOLDERS[pid].resolve(mode)


def snapshot(mode: str) -> dict:
    """{pid: {"value", "basis", "decided"}} for the manifest and every verdict (JSON-able)."""
    out = {}
    for pid, p in PLACEHOLDERS.items():
        v, basis = p.resolve(mode)
        out[pid] = {"value": list(v) if isinstance(v, tuple) else v, "basis": basis, "decided": p.decided}
    return out


def undecided(pids, mode: str) -> list[str]:
    """The pids among ``pids`` without a usable value in ``mode`` (scored: every undecided one)."""
    return [p for p in pids if PLACEHOLDERS[p].resolve(mode)[1] == "undecided"]
