"""D31 RL-qualification ledger (P-168 R-3; UNSCORED; offline, records only, no simulation).

P-168 R-3 (docs/DECISION_LOG.md): "a skill qualifies for RL only if its failure rate under the best classical
controller stays >= 10 % (Wilson lower bound > 5 %) with failures inside the residual's authority (CMA-ES oracle design
reused)". This script counts, per skill and per source, the operations (n), the failures under the classical
controller (k), the rate, the Wilson 95 % interval and the R-3 rate screen. Definitions: README.md in this folder.

Reads committed records only (the folders listed in CATALOG) and, with --runner, a G4 runner results folder
(experiments/E9_scored_g4/run.py layout: <dir>/<exp>/<tid>.json, <tid>.trace.npz, LEDGER.txt). It writes one JSON
file. It imports nothing from any executor or analysis script: limits are its own copies (G2 pre-registration §4.1,
HD §6.4), and the only repository import is the independent cube oracle (src/rubiknetic/cube_logic), used to check a
record's observed cube states when the record carries them (P-185 records). Trace arrays (.npz) are opened one at a
time, and only "tr" and "phases" are read (memory: one trace, < 20 MB).

Usage (repo root):
  python experiments/D31_rl_qualification/ledger.py [--out FILE]
  python experiments/D31_rl_qualification/ledger.py --runner experiments/E9_scored_g4/pilot_d10/run/results \
      [--runner-source D10_pilot] [--no-catalog] [--out FILE]
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True                       # never write __pycache__ into src/ or into record folders

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
EXP = REPO / "experiments"

# ---- statistics ------------------------------------------------------------------------------------------------------
Z95 = 1.959963984540054                              # two-sided 95 % normal quantile
R3_RATE, R3_LB = 0.10, 0.05                          # P-168 R-3: rate >= 10 % and Wilson lower bound > 5 %


def wilson(k: int, n: int, z: float = Z95) -> tuple[float, float] | tuple[None, None]:
    """Wilson score interval for k successes (here: failures) in n trials. (None, None) for n = 0."""
    if n <= 0:
        return None, None
    if not 0 <= k <= n:
        raise ValueError((k, n))
    p, z2 = k / n, z * z
    den = 1.0 + z2 / n
    centre = (p + z2 / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / den
    lo, hi = centre - half, centre + half
    if k == 0:
        lo = 0.0
    if k == n:
        hi = 1.0
    return max(0.0, lo), min(1.0, hi)


def r3_screen(k: int, n: int) -> dict:
    """R-3's rate condition: k/n >= 0.10 and Wilson lower bound > 0.05 (strict). n = 0 never passes."""
    lo, hi = wilson(k, n)
    rate = None if n == 0 else k / n
    ok = bool(n > 0 and rate >= R3_RATE and lo > R3_LB)
    return {"n": n, "k": k, "rate": rate, "wilson95": [lo, hi], "rate_ge_10pct": bool(n > 0 and rate >= R3_RATE),
            "lb_gt_5pct": bool(n > 0 and lo > R3_LB), "passes": ok}


def n_to_exclude(k: int, n: int, limit: float = R3_RATE, n_max: int = 100000) -> int | None:
    """Smallest total N >= n at which the Wilson upper bound falls below `limit`, if failures keep the observed
    proportion (k/n; k = 0 -> no further failures). None if the observed proportion is >= limit."""
    p = 0.0 if n == 0 else k / n
    if p >= limit:
        return None
    for N in range(max(n, 1), n_max):
        kk = round(p * N) if n else 0
        if wilson(kk, N)[1] < limit:
            return N
    return None


def n_to_qualify(p: float, n_max: int = 100000) -> int | None:
    """Smallest N at which floor(p*N) failures give rate >= 10 % and Wilson LB > 5 % (expected-count design: the
    true rate equals p, no sampling variation). None if p < 0.10."""
    if p < R3_RATE:
        return None
    for N in range(1, n_max):
        if r3_screen(math.floor(p * N + 1e-9), N)["passes"]:
            return N
    return None


def _binom_pmf(N: int, p: float) -> list[float]:
    if p <= 0.0:
        return [1.0] + [0.0] * N
    lp, lq = math.log(p), math.log1p(-p)
    return [math.exp(math.lgamma(N + 1) - math.lgamma(k + 1) - math.lgamma(N - k + 1) + k * lp + (N - k) * lq)
            for k in range(N + 1)]


def power_qualify(p: float, N: int) -> float:
    """P(the R-3 rate screen passes on N operations) if failures are Binomial(N, p)."""
    pmf = _binom_pmf(N, p)
    return sum(pmf[k] for k in range(N + 1) if r3_screen(k, N)["passes"])


def power_exclude(p: float, N: int, limit: float = R3_RATE) -> float:
    """P(Wilson upper bound < limit on N operations) if failures are Binomial(N, p)."""
    pmf = _binom_pmf(N, p)
    return sum(pmf[k] for k in range(N + 1) if wilson(k, N)[1] < limit)


def n_for_power(fn, p: float, target: float = 0.8, n_max: int = 3000) -> int | None:
    """Smallest N with fn(p, N) >= target and fn(p, N') >= target for the next 10 N' (discreteness guard)."""
    for N in range(1, n_max):
        if fn(p, N) >= target and all(fn(p, N + j) >= target for j in range(1, 11)):
            return N
    return None


# ---- limits (own copies) ---------------------------------------------------------------------------------------------
# G2 pre-registration §4.1 (experiments/PHASE_2_G2_PREREGISTRATION.md, frozen 5aab69d), per move and per trial
G2 = {"turn_error_deg": 2.0, "drift_deg": 1.0, "pen_mm": 0.5, "move_slip_mm": 1.0, "move_rot_deg": 2.0,
      "rollback_deg": 1.0, "total_slip_mm": 2.0, "total_rot_deg": 2.0, "residual_end_deg": 4.0,
      "hold_slip_mm": 1.0, "hold_rot_deg": 1.0, "drop_shift_mm": 1.0, "t0_offset_mm": 3.0, "magnet_tilt_deg": 5.0}
# HD §6.4 pass signal 1 / analyze_pilot.mech_ok (PHASE_4_G4_HANDOFF_DESIGN.md): per handoff vs the receiver; solo holds
HD = {"handoff_mm": 1.0, "handoff_deg": 2.0, "hold_mm": 1.0, "hold_deg": 1.0, "core_drop_mm": 1.0}
CONTACTS = ("robot_cube_nonpad", "arm_arm", "robot_table", "robot_stand", "robot_block", "cube_stand")
MOVE_CONTACTS = tuple(c + "_max" for c in CONTACTS)
TILT_DELTA0_DEG = 1.5                                # P-163: delta0 > 1.5 deg marks the tilted start (reported only)
G3_BOUNDS = {"pos_mm": 3.0, "axis_deg": 2.0, "j7_deg": 1.5}   # PHASE_3_G3_ENV_SPEC.md §0 D2 (P-148 (3)): arm B setpoints

# P-183 D1 / P-184 (1): edges excluded from the G4 eligible set
EDGE5 = ["turn", "COAX-p97:n-y:y+z", "COAX-c1:n+y:y+x", 3]
EDGE6 = ["reorient", "A", "COAX-p97:n+y:y+z", "COAX-p97:n-x:y+y"]


def _edge_eq(a, b) -> bool:
    return a is not None and len(a) == len(b) and all(str(x) == str(y) for x, y in zip(a, b))


# ---- catalog of committed records (chronological within each study; README cites each role) --------------------------
# role: rate (in rates), rerun (regression rerun of an existing plan prefix: never preferred, listed),
#       fault (injected fault: excluded, listed; its fault-free prefix is tallied separately), stress (deliberately
#       widened start or perturbed controller: excluded, listed), defect (results affected by a recorded code defect
#       fixed afterwards: excluded, listed), config (development configuration before the frozen pilot configuration:
#       excluded, listed)
D26, D28 = "D26_handoff_pilot", "D28_g4_planner"
CATALOG = [
    {"id": "G2-1", "source": "G2_scored", "kind": "g2", "path": "E8_scored_g2/results/G2-1", "role": "rate"},
    {"id": "G2-2", "source": "G2_scored", "kind": "g2", "path": "E8_scored_g2/results/G2-2", "role": "rate"},
    {"id": "G2-3", "source": "G2_scored", "kind": "g2", "path": "E8_scored_g2/results/G2-3", "role": "rate"},
    {"id": "G2-4", "source": "G2_scored", "kind": "g2", "path": "E8_scored_g2/results/G2-4", "role": "rate"},
    {"id": "G2-6", "source": "G2_scored", "kind": "g2", "path": "E8_scored_g2/results/G2-6", "role": "stress",
     "why": "G2-6 sensitivity screen: one changed setting per trial, reported only (G2 prereg §3)"},
    {"id": "G2-7", "source": "G2_scored", "kind": "g2", "path": "E8_scored_g2/results/G2-7", "role": "fault",
     "why": "G2-7 negative cases (injected faults, G2 prereg §4.3)"},
    {"id": "dev_runs", "source": "D26_dev", "kind": "d26_single", "path": f"{D26}/dev_runs", "role": "config",
     "why": "D26 slices 1-2, before the pilot configuration (P-169-P-171)"},
    {"id": "dev_runs3", "source": "D26_dev", "kind": "d26_single", "path": f"{D26}/dev_runs3", "role": "config",
     "why": "D26 slice 3: controller variants iso/aniso/cl/clff compared before P-169 fixed the configuration"},
    {"id": "dev_runs4", "source": "D26_dev", "kind": "d26_single", "path": f"{D26}/dev_runs4", "role": "config",
     "why": "D26 slice 4: before H3 torque nulling (P-170)"},
    {"id": "dev_runs5", "source": "D26_dev", "kind": "d26_single", "path": f"{D26}/dev_runs5", "role": "rate"},
    {"id": "pilot_runs", "source": "D26_pilot", "kind": "d26_single", "path": f"{D26}/pilot_runs", "role": "rate",
     "block_roles": {"A1": "rate", "B1": "rate", "A2": "stress", "B2": "stress", "A3": "stress", "F": "fault"},
     "why": "P-172 pilot; A2/B2 extended starts and A3 contact-made offsets are designed stresses, F1-F5 faults"},
    {"id": "dev_runs6", "source": "D26_dev", "kind": "d26_single", "path": f"{D26}/dev_runs6", "role": "rate"},
    {"id": "pilot_next", "source": "D26_pilot", "kind": "d26_single", "path": f"{D26}/pilot_next", "role": "rate"},
    {"id": "tour_dev", "source": "D26_dev", "kind": "tour", "path": f"{D26}/tour_dev", "role": "rate"},
    {"id": "tour_dev2", "source": "D26_dev", "kind": "tour", "path": f"{D26}/tour_dev2", "role": "defect",
     "why": "B's pad axis not reset after the carry (bug in tour.py; fixed by set_B_pads, D26 README step 2)"},
    {"id": "tour_dev3", "source": "D26_dev", "kind": "tour", "path": f"{D26}/tour_dev3", "role": "rate"},
    {"id": "pilot_tour", "source": "D26_pilot", "kind": "tour", "path": f"{D26}/pilot_tour", "role": "rate"},
    {"id": "tour_dev4", "source": "D26_dev", "kind": "tour", "path": f"{D26}/tour_dev4", "role": "defect",
     "why": "two re-centre bugs (nominal_A(0) overload; B re-centre target), fixed before tour_dev5 (D26 README)"},
    {"id": "tour_dev5", "source": "D26_dev", "kind": "tour", "path": f"{D26}/tour_dev5", "role": "rate"},
    {"id": "tour_dev6", "source": "D26_dev", "kind": "tour", "path": f"{D26}/tour_dev6", "role": "rate"},
    {"id": "turn_smoke", "source": "D26_dev", "kind": "tour", "path": f"{D26}/turn_smoke", "role": "rate"},
    {"id": "turn_dev1", "source": "D26_dev", "kind": "tour", "path": f"{D26}/turn_dev1", "role": "defect",
     "why": "B's turn grasp used the straddle handoff depth (fixed: turn grasp always one-layer, D26 README step 3)"},
    {"id": "turn_dev2", "source": "D26_dev", "kind": "tour", "path": f"{D26}/turn_dev2", "role": "defect",
     "why": "posture check too tight: harness error before the first step (D26 README step 3)"},
    {"id": "turn_dev3", "source": "D26_dev", "kind": "tour", "path": f"{D26}/turn_dev3", "role": "rate"},
    {"id": "turn_dev4", "source": "D26_dev", "kind": "tour", "path": f"{D26}/turn_dev4", "role": "rate"},
    {"id": "turn_pilot", "source": "D26_pilot", "kind": "tour", "path": f"{D26}/turn_pilot", "role": "rate"},
    {"id": "regress", "source": "D28_dev", "kind": "tour", "path": f"{D28}/seq_dev/regress", "role": "rerun",
     "why": "seq_tour regression: D22 prefix on used seed 29899, bitwise equal to turn_dev4 (D28 README 3b)"},
    {"id": "c3", "source": "D28_dev", "kind": "tour", "path": f"{D28}/seq_dev/c3", "role": "rate"},
    {"id": "s4_regress", "source": "D28_dev", "kind": "tour", "path": f"{D28}/seq_dev/s4_regress", "role": "rerun",
     "why": "step-4 clean-path regression, bitwise prefix-equal (D28 README step 4)"},
    {"id": "faults", "source": "D28_dev", "kind": "tour", "path": f"{D28}/seq_dev/faults", "role": "fault"},
    {"id": "faultpilot", "source": "D28_dev", "kind": "tour", "path": f"{D28}/seq_dev/faultpilot", "role": "fault"},
    {"id": "p184_v1", "source": "D28_dev", "kind": "tour", "path": f"{D28}/seq_dev/p184_v1", "role": "fault",
     "why": "first P-184 version of the 28143 rerun (kept; superseded by p184/faults)"},
    {"id": "p184_regress", "source": "D28_dev", "kind": "tour", "path": f"{D28}/seq_dev/p184/regress",
     "role": "rerun", "why": "P-184 clean-path regression, bitwise prefix-equal (D28 README)"},
    {"id": "p184_faults", "source": "D28_dev", "kind": "tour", "path": f"{D28}/seq_dev/p184/faults", "role": "fault"},
]
NOT_READ = {  # listed in the output so the reader sees what was left out and why
    f"{D28}/seq_dev/indep": "control-flow independence check (audit readers deliberately corrupted in the poison run)",
    f"{D28}/seq_dev/p184/indep": "control-flow independence check",
    f"{D28}/seq_dev/p185": "P-185 regression/independence reruns being written on 2026-12-10 (in flight, not reported)",
    f"{D26}/d22_straddle": "static kinematics recheck, no simulation records",
    "E8_scored_g2/pilot*, smoke*": "G2 pilots and runner smoke tests (pre-freeze development, not the scored run)",
    "G3_env/*": "G3 records: U-family turns under stress or B0/B1c start checks; outside this ledger's G2/G4 scope",
}

SOURCES_IN_RATES = ("G2_scored", "D26_pilot", "D26_dev", "D28_dev")


# ---- small helpers ---------------------------------------------------------------------------------------------------
def _load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def _base(phase: str) -> str:
    """Phase name without a retry / repeat suffix (#n in tours, _tryN in single handoffs)."""
    return re.sub(r"(#\d+|_try\d+)$", "", phase)


def _contacts_in(ph: dict) -> list[str]:
    out = [c for c in CONTACTS if (ph or {}).get(c)]
    if (ph or {}).get("pen_cubie", 0.0) > G2["pen_mm"]:
        out.append("pen_cubie")
    return out


def integrity_problems(rec: dict) -> list[str]:
    """Record-level validity (not a skill failure): a record with any of these is excluded from rates and listed."""
    out = []
    for k in ("harness_error", "harness_exception"):
        if rec.get(k):
            out.append(k)
    for k in ("audit_violations", "numerical_failures"):
        if rec.get(k):
            out.append(k)
    mag = (rec.get("trial") or {}).get("magnets") or rec.get("magnets")
    if rec.get("void"):
        return out                                    # a void start has no simulation after t0 to audit
    if not isinstance(mag, dict) or not mag.get("steps") or mag.get("steps_without_magnet_force") != 0:
        out.append("magnets not acting at every step")
    elif (mag.get("max_near_tilt_deg") or 0.0) > G2["magnet_tilt_deg"] or mag.get("near_perpendicular"):
        out.append("magnet force law outside validated range")
    audit = (rec.get("trial") or {}).get("model_audit") or rec.get("model_audit")
    if isinstance(audit, dict) and any(audit.get(k) for k in ("actuators_on_cube", "equalities_on_cube",
                                                               "tendons_on_cube", "gravcomp_on_cube")):
        out.append("model audit")
    return out


# ---- authority screen (PROPOSAL; README §2) ---------------------------------------------------------------------------
INSIDE, OUTSIDE, UNDET = "inside", "outside", "undetermined"


def authority(reasons: list[tuple[str, str]]) -> str | None:
    """Each reason carries its own category; an operation's failure is inside only if every reason is inside (the
    stress_b1c FROZEN.md §4 'reachable' rule), outside if any reason is outside, else undetermined."""
    if not reasons:
        return None
    cats = {c for _, c in reasons}
    if OUTSIDE in cats:
        return OUTSIDE
    if cats == {INSIDE}:
        return INSIDE
    return UNDET


# ---- cube oracle (independent; only for records that carry observed cube states) --------------------------------------
_CL = None


def cube_logic():
    global _CL
    if _CL is None:
        sys.path.insert(0, str(REPO / "src"))
        from rubiknetic import cube_logic as cl     # noqa: PLC0415  (pure-Python oracle, no physics)
        _CL = cl
    return _CL


def _state_eq(obs: dict | None, expect) -> bool | None:
    if not isinstance(obs, dict):
        return None
    cl = cube_logic()
    try:
        got = cl.CubieCube(**{k: tuple(int(x) for x in obs[k]) for k in ("cp", "co", "ep", "eo")})
    except (KeyError, TypeError, ValueError):
        return None
    return got == expect


# ---- per-operation checks ----------------------------------------------------------------------------------------------
def check_move(pm: dict | None, commanded: str | None) -> list[tuple[str, str]]:
    """G2 §4.1 'every move' from raw values (not ok_* flags); per-move core slip included (D28 README correction)."""
    if not isinstance(pm, dict):
        return [("per-move record missing", UNDET)]
    bad = []
    try:
        if commanded is not None and pm.get("move") != commanded:
            bad.append((f"record move {pm.get('move')} != commanded {commanded}", UNDET))
        if pm.get("observed_move") != pm.get("move"):
            bad.append(("oracle: observed move != commanded", INSIDE))
        if abs(pm["turn_error_deg"]) > G2["turn_error_deg"]:
            bad.append(("turn error", INSIDE))
        if pm["nontarget_drift_deg"] > G2["drift_deg"]:
            bad.append(("drift", INSIDE))
        if pm["pen_cubie_mm"] > G2["pen_mm"]:
            bad.append(("cubie penetration", INSIDE))
        tf, tm = pm.get("t_tip_force_s"), pm.get("t_layer_motion_rel_core_s")
        if not (tm is None or (tf is not None and tf <= tm)):
            bad.append(("causality", INSIDE))
        for c in MOVE_CONTACTS:
            if pm.get(c):
                bad.append((f"contact {c}", INSIDE))      # per-move check: 'reachable' under stress_b1c §4
        if not (pm["drive_impulse_Nms"] > 0.0 or pm.get("jam_stop") is not None):
            bad.append(("drive sign", INSIDE))
        if pm["rollback_rot_deg"] > G2["rollback_deg"] or not pm["rollback_state_unchanged"]:
            bad.append(("roll-back", INSIDE))
        if pm["core_rot_deg"] > G2["move_rot_deg"]:
            bad.append(("core rotation", INSIDE))
        if pm["core_slip_mm"] > G2["move_slip_mm"]:
            bad.append(("core slip", INSIDE))
        if pm.get("jam_stop") is not None:
            bad.append(("guard stop (jam_stop)", OUTSIDE))  # excluded from 'reachable' by stress_b1c §4
    except (KeyError, TypeError) as e:
        bad.append((f"per-move field missing: {e}", UNDET))
    return bad


def check_t0_g2(rec: dict) -> list[tuple[str, str]]:
    st = rec.get("start") or {}
    bad = [(f"start {x}", OUTSIDE) for x in _contacts_in({k: v for k, v in (st.get("contacts") or {}).items()
                                                          if k != "cube_stand"})]
    if "stand_drop_shift_mm" not in st or st["stand_drop_shift_mm"] > G2["drop_shift_mm"]:
        bad.append(("stand drop shift", OUTSIDE))
    if st.get("core_offset_from_nominal_mm", 99.0) > G2["t0_offset_mm"]:
        bad.append(("t0 offset", OUTSIDE))
    if not rec.get("t0_solved"):
        bad.append(("not solved at t0", OUTSIDE))
    return bad


def check_t0_b1c(rec: dict) -> list[tuple[str, str]]:
    """D26 / D28 / runner records (B1c start, P-163). void = the start's own pre-t0 checks failed."""
    t0 = rec.get("t0") or {}
    bad = []
    if rec.get("void") or t0.get("void_reasons"):
        bad.append(("void start: " + ",".join(map(str, t0.get("void_reasons") or [])), OUTSIDE))
    st = t0.get("start") or {}
    if st:
        if st.get("stand_drop_shift_mm", 0.0) > G2["drop_shift_mm"]:
            bad.append(("stand drop shift", OUTSIDE))
        if st.get("core_offset_from_nominal_mm", 0.0) > G2["t0_offset_mm"]:
            bad.append(("t0 offset", OUTSIDE))
    sc = {k: v for k, v in (t0.get("start_contacts") or {}).items() if k != "cube_stand"}
    bad += [(f"start {x}", OUTSIDE) for x in _contacts_in(sc)]
    h0 = (rec.get("phases") or {}).get("H0")
    if h0:
        bad += [(f"H0 {x}", OUTSIDE) for x in _contacts_in(h0)]
        if h0.get("unsupported_steps"):
            bad.append(("H0 unsupported steps", OUTSIDE))
    if "t0_solved" in rec and rec["t0_solved"] is not True:
        bad.append(("not solved at t0", OUTSIDE))
    if "t0_observed_state" in rec and rec.get("t0_observed_state") is not None:
        if _state_eq(rec["t0_observed_state"], cube_logic().SOLVED) is False:
            bad.append(("t0 observed state not solved (oracle)", OUTSIDE))
    return bad


# ---- trace reading (lazy, one file at a time, two arrays) ------------------------------------------------------------
class Trace:
    """Last trace sample of each phase; core position in A's (cols 7-9) and B's (cols 10-12) gripper frame, mm."""

    def __init__(self, path: Path | None):
        self.path, self._ok, self.last, self.first, self.rows = path, None, {}, {}, None

    def _open(self) -> bool:
        if self._ok is None:
            self._ok = False
            if self.path is not None and self.path.exists():
                import numpy as np                    # noqa: PLC0415
                with np.load(self.path, allow_pickle=False) as z:
                    if "tr" in z.files and "phases" in z.files:
                        tr, names = z["tr"], [str(x) for x in z["phases"]]
                        idx = tr[:, 1].astype(int)
                        for i, nm in enumerate(names):
                            w = np.nonzero(idx == i)[0]
                            if len(w):
                                self.first[nm], self.last[nm] = int(w[0]), int(w[-1])
                        self.rows = tr[:, 7:13].copy()   # keep only the six position columns
                        self._ok = True
        return self._ok

    def disp_mm(self, p0: str, p1: str, side: str) -> float | None:
        """|core(end of p1) - core(end of p0)| in the side's gripper frame."""
        if not self._open() or p0 not in self.last or p1 not in self.last:
            return None
        c = slice(0, 3) if side == "A" else slice(3, 6)
        a, b = self.rows[self.last[p0], c], self.rows[self.last[p1], c]
        return float(sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5)

    def max_disp_mm(self, start_phase: str, phases: list[str], side: str) -> float | None:
        """Largest |core(t) - core(first sample of start_phase)| over the given phases, in the side's frame."""
        if not self._open() or start_phase not in self.first:
            return None
        c = slice(0, 3) if side == "A" else slice(3, 6)
        r0 = self.rows[self.first[start_phase], c]
        best = 0.0
        for ph in phases:
            if ph in self.first:
                seg = self.rows[self.first[ph]:self.last[ph] + 1, c] - r0
                best = max(best, float(((seg ** 2).sum(axis=1) ** 0.5).max()))
        return best


def _pose_change(pose: dict | None, p0: str, p1: str, side: str) -> tuple[float | None, float | None]:
    """P-185 records: phase_end_core_pose[phase][side] = {p_mm, R}; translation mm and rotation deg between phases."""
    if not isinstance(pose, dict) or p0 not in pose or p1 not in pose:
        return None, None
    try:
        a, b = pose[p0][side], pose[p1][side]
        dp = sum((x - y) ** 2 for x, y in zip(a["p_mm"], b["p_mm"])) ** 0.5
        Ra, Rb = a["R"], b["R"]
        tr = sum(Rb[i][j] * Ra[i][j] for i in range(3) for j in range(3))   # trace(Rb Ra^T)
        ang = math.degrees(math.acos(max(-1.0, min(1.0, (tr - 1.0) / 2.0))))
        return float(dp), float(ang)
    except (KeyError, TypeError, IndexError):
        return None, None


# ---- operations from records ---------------------------------------------------------------------------------------------
def _op(skill: str, sub: str, desc, reasons: list[tuple[str, str]], **extra) -> dict:
    return {"skill": skill, "sub": sub, "desc": desc, "fail": bool(reasons),
            "reasons": [r for r, _ in reasons], "cats": [c for _, c in reasons], "authority": authority(reasons),
            **extra}


def _add_reasons(o: dict, reasons: list[tuple[str, str]]) -> None:
    o["reasons"] += [r for r, _ in reasons]
    o["cats"] += [c for _, c in reasons]
    o["fail"] = bool(o["reasons"])
    o["authority"] = authority(list(zip(o["reasons"], o["cats"])))


def ops_g2(rec: dict) -> list[dict]:
    ops = [_op("t0", "G2 start (B0)", ("t0", "g2-b0"), check_t0_g2(rec))]
    if rec.get("kind") == "hold":
        bad = []
        if not (rec.get("t0_solved") and rec.get("final_solved")):
            bad.append(("not solved at t0 / end", OUTSIDE))
        if rec["core_slip_mm"] > G2["hold_slip_mm"]:
            bad.append(("hold slip", OUTSIDE))
        if rec["core_rot_deg"] > G2["hold_rot_deg"]:
            bad.append(("hold rotation", OUTSIDE))
        bad += [(f"hold {x}", OUTSIDE) for x in _contacts_in(rec.get("contacts") or {})]
        if max(rec["residual_end_deg"]) > G2["residual_end_deg"]:
            bad.append(("end misalignment", OUTSIDE))
        ops.append(_op("hold", "G2-1 60 s hold (arm A alone)", ("hold",), bad))
        return ops
    seq = (rec.get("sequence") or "").split()
    pms = rec.get("per_move") or []
    app = [(f"approach {x}", INSIDE) for x in _contacts_in(rec.get("approach") or {})]
    for i, mv in enumerate(seq):
        pm = pms[i] if i < len(pms) else None
        bad = check_move(pm, mv) if pm is not None else [("move not recorded", UNDET)]
        if i == 0:
            bad = app + bad
        ops.append(_op("turn", "U-family (G2)", ("turn", mv, "g2"), bad, move=mv, op_index=i,
                       prefix=("g2",) + tuple(seq[:i + 1]),
                       core_rot_deg=None if pm is None else pm.get("core_rot_deg"),
                       core_slip_mm=None if pm is None else pm.get("core_slip_mm")))
    # trial level (G2 §4.1 'trial level' + final state); move failures carry their own categories
    bad = [(f"move {o['op_index'] + 1}: {r}", c) for o in ops[1:] if o["fail"] for r, c in zip(o["reasons"], o["cats"])]
    t = rec.get("trial") or {}
    if not rec.get("final_matches_oracle"):
        bad.append(("final state != oracle", INSIDE))
    if len(pms) != len(seq):
        bad.append(("moves recorded", UNDET))
    if t:
        if t["core_slip_total_mm"] > G2["total_slip_mm"]:
            bad.append(("total core slip", INSIDE))
        if t["core_rot_total_deg"] > G2["total_rot_deg"]:
            bad.append(("total core rotation", INSIDE))
        if max(t["residual_end_deg"]) > G2["residual_end_deg"]:
            bad.append(("end misalignment", INSIDE))
    else:
        bad.append(("trial block missing", UNDET))
    if ops[0]["fail"]:
        bad.append(("t0", OUTSIDE))
    # independent composition check: observed moves compose to the commanded sequence's state
    try:
        cl = cube_logic()
        obs = " ".join(pm.get("observed_move") or "?" for pm in pms)
        if "?" not in obs and cl.SOLVED.apply_all(cl.parse(obs)) != cl.SOLVED.apply_all(cl.parse(" ".join(seq))):
            bad.append(("composed observed moves != commanded (cube_logic)", INSIDE))
    except Exception as e:  # noqa: BLE001
        bad.append((f"oracle composition not computable: {e}", UNDET))
    ops.append(_op("sequence", "G2 trial (§4.1 all checks)", ("seq", rec.get("sequence")), bad))
    return ops


def ops_d26_single(rec: dict, block: str) -> list[dict]:
    ext = rec.get("start_mode") == "extended"
    ops = [_op("t0", "B1c start" + (" (extended)" if ext else ""), ("t0", "extended-b1c" if ext else "g2-b1c"),
               check_t0_b1c(rec))]
    if rec.get("void"):
        return ops
    ph = rec.get("phases") or {}
    names = list(ph)
    a2b = [n for n in names if _base(n) in ("H1", "H2", "H3", "H4", "H5", "H6", "HOLD", "BACK")]
    b2a = [n for n in names if _base(n) in ("T1", "R1", "R2", "R3", "R4", "R5", "R6", "HOLD2")]
    online = rec.get("online_decisions") or []
    tag = ("single", block, rec.get("hold"), rec.get("delta_deg"), rec.get("next_grasp"))

    def pose(key, lim_mm, lim_deg, label):
        v = rec.get(key)
        if not isinstance(v, dict):
            return []
        out = []
        if v["slip_mm"] > lim_mm:
            out.append((f"{label} {v['slip_mm']:.3f} mm > {lim_mm}", INSIDE))
        if v["rot_deg"] > lim_deg:
            out.append((f"{label} {v['rot_deg']:.3f} deg > {lim_deg}", INSIDE))
        return out

    def common(phs):
        bad = []
        for n in phs:
            for x in _contacts_in(ph[n]):
                # transit (T1) and retreat (BACK) contacts are path planning; inside a close: depth not recorded
                bad.append((f"{n} {x}", OUTSIDE if _base(n) in ("T1", "BACK") else UNDET))
            if ph[n].get("unsupported_steps"):
                bad.append((f"{n} unsupported steps {ph[n]['unsupported_steps']}", OUTSIDE))
        return bad

    # A -> B
    first_fail = [o for o in online if not o.get("ok") and _base(o.get("phase", "")) in ("H2", "H4")]
    retried = any(n.endswith("_try2") or "#" in n for n in a2b)
    bad = common(a2b)
    if "handoff_completed" in rec:
        done = bool(rec["handoff_completed"])
    else:                                             # slice 1-2 records: field not written; infer from the phases
        done = "H6" in ph and not rec.get("safe_stop")
    if not done:
        bad.append(("not completed" + (f": {rec['safe_stop'].get('reason')}" if rec.get("safe_stop") else ""),
                    _first_attempt_cat(first_fail)))
    else:
        bad += pose("cube_rel_B_H2_to_H6", HD["handoff_mm"], HD["handoff_deg"], "pose vs receiver B")
        bad += pose("cube_rel_B_H6_to_HOLD", HD["hold_mm"], HD["hold_deg"], "B solo hold")
    ops.append(_op("handoff", "A->B", tag + ("A->B",), bad, first_attempt_fail=bool(first_fail),
                   retried=retried, unrecovered=not done))
    # B -> A (return, or next grasp); only when it ran
    if any(_base(n) == "R1" for n in b2a):
        bad = common(b2a)
        done2 = "R6" in ph and not rec.get("safe_stop")
        if not done2:
            bad.append(("return not completed", UNDET))
        else:
            bad += pose("cube_rel_A_R2_to_R6", HD["handoff_mm"], HD["handoff_deg"], "pose vs receiver A")
            bad += pose("cube_rel_A_R6_to_HOLD2", HD["hold_mm"], HD["hold_deg"], "A solo hold at next grasp")
        ops.append(_op("handoff", "B->A", tag + ("B->A",), bad, first_attempt_fail=False, retried=False,
                       unrecovered=not done2))
    # record-level mechanics (HD §6.4 signal 1), attributed to the last handoff of the record
    rl = []
    if done and rec.get("core_drop_mm") is not None and rec["core_drop_mm"] > HD["core_drop_mm"]:
        rl.append((f"core drop {rec['core_drop_mm']:.2f} mm", UNDET))
    if done and rec.get("state_unchanged") is False:
        rl.append(("logical state changed", UNDET))
    if rec.get("residual_end_max_deg") is not None and rec["residual_end_max_deg"] > G2["residual_end_deg"]:
        rl.append(("cubie end misalignment > 4 deg", UNDET))
    if rl:
        _add_reasons(ops[-1], rl)
    return ops


def _first_attempt_cat(fails: list[dict]) -> str:
    """A2/I1 failure: inside if the receiver's closed aperture is within the G3 position bound (3 mm) of its band,
    i.e. a small target error the residual could correct; otherwise (a missed or empty grasp) outside."""
    if not fails:
        return UNDET
    worst = 0.0
    for o in fails:
        ap, band = o.get("aperture_end_mm"), o.get("band")
        if ap is None or not band:
            return UNDET
        worst = max(worst, band[0] - ap, ap - band[1], 0.0)
    return INSIDE if worst <= G3_BOUNDS["pos_mm"] else OUTSIDE


def _tour_ops_from_phases(rec: dict) -> list[dict]:
    """Executed operations in phase order: ('handoff', k), ('turn', tag) or ('carry', n) with their phase names."""
    ops, carry_n, cur_carry = [], 0, None
    seen = {}
    for name in rec.get("phases") or {}:
        b = _base(name)
        m = re.match(r"^(Z|P1|H[1-6]|BACK|T1|R[1-6])_(\d+)$", b)
        if m:
            key = ("handoff", int(m.group(2)))
        elif re.match(r"^(Z|TP|TA|TURN|TR)_t\d+\+*$", b):
            key = ("turn", b.split("_", 1)[1])
        elif b.startswith("C1_park"):
            carry_n += 1
            key = ("carry", carry_n)
            cur_carry = key
        elif b.startswith("C2_carry") or b.startswith("C3_unpark"):
            key = cur_carry or ("carry", 0)
        else:
            continue                                  # H0 (t0), HOLD_end, SAFE_STOP
        if key not in seen:
            seen[key] = {"kind": key[0], "id": key[1], "phases": []}
            ops.append(seen[key])
        seen[key]["phases"].append(name)
    for o in ops:
        if o["kind"] == "handoff":
            o["dir"] = "A->B" if any(_base(p).startswith(("H", "P1")) for p in o["phases"]) else "B->A"
    return ops


def _turn_key(d26: bool, tag: str) -> str:
    return tag[1:] if d26 else tag


def _stop_at(ss: dict | None, op_index: int, kind: str, k: int | None = None) -> bool:
    """Does the record's SAFE_STOP belong to this operation? seq_tour records name the op index; D26 tour.py records
    give only the handoff count k and a reason (a turn's stop: 'turn oracle failed' / jam)."""
    if not ss:
        return False
    if "op" in ss:
        return ss["op"] == op_index
    turnish = any(w in str(ss.get("reason", "")).lower() for w in ("turn", "jam", "r2"))
    if kind == "handoff":
        return not turnish and ss.get("k") == k
    return False


def ops_tour(rec: dict, trace: Trace, plan: dict | None, d26: bool) -> tuple[list[dict], dict]:
    """D26 tour.py, D28 seq_tour.py and runner records. Returns (ops, sequence-level info)."""
    ops_out = [_op("t0", "B1c start", ("t0", "g2-b1c"), check_t0_b1c(rec))]
    if rec.get("void"):
        return ops_out, {}
    ph = rec.get("phases") or {}
    executed = _tour_ops_from_phases(rec)
    rec_ops = rec.get("ops")
    steps = (plan or {}).get("steps")
    pose = rec.get("phase_end_core_pose")
    ss = rec.get("safe_stop") or None
    online = rec.get("online_decisions") or []
    turns_spec = rec.get("turns") or {}
    fault = rec.get("fault") or None
    fault_op = fault.get("op") if isinstance(fault, dict) else None
    plan_tag = "D22" if (d26 or str(rec.get("plan", "")).endswith("d22_tour.json")) else "plan"
    prefix, cl = [], None
    expect = None
    if any(o["kind"] == "turn" for o in executed):
        try:
            cl = cube_logic()
            expect = cl.SOLVED
        except Exception:  # noqa: BLE001
            cl = None
    mismatch = []
    for i, ex in enumerate(executed):
        planned = rec_ops[i] if isinstance(rec_ops, list) and i < len(rec_ops) else None
        edge = steps[i].get("edge") if isinstance(steps, list) and i < len(steps) else None
        if ex["kind"] == "turn":
            tl = (rec.get("turn_logs") or {}).get(_turn_key(d26, ex["id"])) or {}
            mv = (planned or "").split(":", 1)[1] if planned and planned.startswith("turn:") else \
                turns_spec.get(ex["id"][1:].rstrip("+")) if d26 else None
            if planned is not None and not planned.startswith("turn"):
                mismatch.append((i, planned, "turn"))
            desc = ("turn", mv)
        elif ex["kind"] == "carry":
            if planned is not None and planned != "carry":
                mismatch.append((i, planned, "carry"))
            desc = ("carry",)
        else:
            want = "b_receive" if ex["dir"] == "A->B" else "a_receive"
            if planned is not None and planned != want:
                mismatch.append((i, planned, want))
            desc = (want,)
        prefix.append(desc + ((plan_tag, json.dumps(edge)) if plan_tag == "plan" else (plan_tag,)))
        common = {"op_index": i, "edge": edge, "prefix": tuple(prefix),
                  "pre_fault": fault_op is None or i < fault_op, "is_fault_op": fault_op == i}
        phs = ex["phases"]
        if ex["kind"] == "turn":
            pm = tl.get("move")
            bad = check_move(pm, mv)
            for n in phs:
                if _base(n).startswith("TURN_"):
                    continue                          # the move itself: judged by the per-move checks above
                for x in _contacts_in(ph[n]):
                    bad.append((f"{n} {x}", OUTSIDE))   # B's planned transit / approach / retreat: path planning
            for n in phs:
                if ph[n].get("unsupported_steps"):
                    bad.append((f"{n} unsupported steps", UNDET))
            if (tl.get("R2") or {}).get("fired"):
                bad.append(("R2 (B's aperture left its grip band)", OUTSIDE))
            if isinstance(pm, dict) and "observed_state" in pm and cl is not None and mv:
                try:
                    expect = expect.apply_all(cl.parse(mv))
                    if _state_eq(pm["observed_state"], expect) is not True:
                        bad.append(("observed state != solved + commanded moves (cube_logic)", INSIDE))
                except ValueError as e:
                    bad.append((f"oracle: {e}", UNDET))
            ops_out.append(_op("turn", "tour turn", desc, bad, move=mv,
                               core_rot_deg=(pm or {}).get("core_rot_deg"),
                               core_slip_mm=(pm or {}).get("core_slip_mm"),
                               excluded_edge=_edge_eq(edge, EDGE5), **common))
            continue
        if ex["kind"] == "carry":
            # reorient = the 3c rule (G4 draft §5.3): completed, no unsupported steps; plus cubie penetration <= 0.5 mm
            # and cubie misalignment <= 4 deg after it. carry = no judged contact in its phases (edge-6 finding).
            contact = []
            mech = []
            for n in phs:
                for x in _contacts_in(ph[n]):
                    if x == "pen_cubie":
                        mech.append((f"{n} cubie penetration > 0.5 mm", OUTSIDE))
                    else:
                        contact.append((f"{n} {x}", OUTSIDE))
                if ph[n].get("unsupported_steps"):
                    mech.append((f"{n} unsupported steps {ph[n]['unsupported_steps']}", OUTSIDE))
            if _stop_at(ss, i, "carry"):
                mech.append((f"safe stop in carry: {ss.get('reason')}", OUTSIDE))
            if not any(_base(n).startswith("C2_carry") for n in phs):
                mech.append(("carry motion not recorded (incomplete)", UNDET))
            # REPORTED, NOT JUDGED: the core's displacement in A's gripper frame over the carry (A alone holds; the
            # gravity direction turns in A's frame). Max over the carry phases from the trace (translation), or the
            # P-185 phase-end poses (translation and rotation). No recorded criterion exists for it.
            c2 = [n for n in phs if _base(n).startswith("C2_carry")]
            c1 = [n for n in phs if _base(n).startswith("C1_park")]
            slip, rot = None, None
            if pose and c1 and c2:
                slip, rot = _pose_change(pose, c1[0], c2[-1], "A")
            if slip is None and c1:
                slip = trace.max_disp_mm(c1[0], phs, "A")
            st = [s for s in rec.get("stages") or [] if s.get("k") == "carry"]
            n_carry = int(ex["id"])
            if len(st) >= n_carry and st[n_carry - 1].get("residual_max_deg", 0.0) > G2["residual_end_deg"]:
                mech.append(("cubie misalignment > 4 deg after carry", OUTSIDE))
            x6 = _edge_eq(edge, EDGE6)
            ops_out.append(_op("reorient", "carry op: grip and cube", desc, mech, slip_mm=slip, rot_deg=rot,
                               excluded_edge=x6, **common))
            ops_out.append(_op("carry", "carry op: collision-free transport", desc, contact, excluded_edge=x6,
                               **common))
            continue
        # handoff k
        k = int(ex["id"])
        first = [o for o in online if not o.get("ok") and re.match(rf"^(H2|H4|R2|R4)_{k}(#\d+)?$", o.get("phase", ""))]
        retried = any("#" in n for n in phs if _base(n).startswith(("H1", "H2", "BACK", "R1", "R2"))) or \
            any(_base(n).startswith("BACK") for n in phs)
        bad = []
        for n in phs:
            b = _base(n)
            for x in _contacts_in(ph[n]):
                bad.append((f"{n} {x}", OUTSIDE if b.startswith(("T1", "P1", "Z", "BACK")) else UNDET))
            if ph[n].get("unsupported_steps"):
                bad.append((f"{n} unsupported steps {ph[n]['unsupported_steps']}", OUTSIDE))
        stop_here = _stop_at(ss, i, "handoff", k)
        completed = k <= (rec.get("handoffs_completed") or 0) and not stop_here
        if not completed:
            why = f"not completed: {ss.get('reason')}" if stop_here else "not completed"
            bad.append((why, _first_attempt_cat(first) if first else UNDET))
        side = "B" if ex["dir"] == "A->B" else "A"
        close = [n for n in phs if _base(n) == (f"H2_{k}" if side == "B" else f"R2_{k}")]
        settle = f"H6_{k}" if side == "B" else f"R6_{k}"
        dmm = ddeg = None
        if completed and close and settle in ph:
            dmm, ddeg = _pose_change(pose, close[-1], settle, side)
            if dmm is None:
                dmm = trace.disp_mm(close[-1], settle, side)
            if dmm is not None and dmm > HD["handoff_mm"]:
                bad.append((f"pose vs receiver {dmm:.3f} mm > 1.0", INSIDE))
            if ddeg is not None and ddeg > HD["handoff_deg"]:
                bad.append((f"pose vs receiver {ddeg:.3f} deg > 2.0", INSIDE))
        ops_out.append(_op("handoff", ex["dir"], desc, bad, first_attempt_fail=bool(first), retried=retried,
                           unrecovered=not completed, pose_mm=dmm, pose_deg=ddeg,
                           pose_checkable={"translation": dmm is not None, "rotation": ddeg is not None},
                           first_attempt_authority=_first_attempt_cat(first) if first else None, **common))
    # sequence level
    planned_n = len(rec_ops) if isinstance(rec_ops, list) else None
    stop_after = rec.get("stop_after")
    seq_bad = []
    if ss:
        seq_bad.append((f"safe stop: {ss.get('reason')}", UNDET))
    if rec.get("state_matches_expected") is False:
        seq_bad.append(("final state != expected (oracle)", INSIDE))
    if "final_observed_state" in rec and cl is not None and rec.get("ops_completed") == planned_n:
        try:
            exp_end = cl.SOLVED.apply_all(cl.parse(rec.get("moves") or ""))
            if _state_eq(rec.get("final_observed_state"), exp_end) is not True:
                seq_bad.append(("final observed state != solved + sequence (cube_logic)", INSIDE))
        except ValueError as e:
            seq_bad.append((f"oracle: {e}", UNDET))
    if (rec.get("residual_end_max_deg") or 0.0) > G2["residual_end_deg"]:
        seq_bad.append(("cubie end misalignment > 4 deg", INSIDE))
    full = (planned_n is not None and (stop_after is None or stop_after >= 10 ** 5)) or \
        (d26 and stop_after == 10)
    info = {"full_plan": bool(full), "prefix": tuple(prefix), "op_mismatch": mismatch, "seq_bad": seq_bad,
            "executed": len(executed), "planned": planned_n}
    return ops_out, info


# ---- reading the catalog -------------------------------------------------------------------------------------------------
def _tour_files(d: Path) -> list[Path]:
    return sorted(p for p in d.glob("tour_*.json") if p.name != "tour_summary.json")


def _plan_for(rec: dict, base: Path) -> dict | None:
    p = rec.get("plan") or (rec.get("spec") or {}).get("plan")
    if not p:
        return None
    for cand in (base / p, REPO / p, EXP / D28 / p):
        if cand.exists():
            try:
                return _load(cand)
            except (OSError, ValueError):
                return None
    return None


def read_entry(ent: dict) -> list[dict]:
    """Records of one catalog entry -> list of {file, seed, hold, role, source, fault, ops, seq, integrity}."""
    d = EXP / ent["path"]
    out = []
    if not d.exists():
        return out
    if ent["kind"] == "g2":
        for f in sorted(d.glob("*.json")):
            if f.name.startswith("VERDICT"):
                continue
            rec = _load(f)
            seed = int(re.search(r"_s(\d+)$", rec.get("trial_id", f.stem)).group(1))
            ops = ops_g2(rec)
            start_fault = "offcentre" in str(rec.get("trial_id"))   # G2-7 offcentre: the fault is the start offset
            for o in ops:
                o["pre_fault"] = (o["skill"] == "t0" and not start_fault) or rec.get("experiment") != "G2-7"
            out.append({"file": str(f.relative_to(REPO)), "seed": seed, "hold": "g2", "role": ent["role"],
                        "source": ent["source"], "entry": ent["id"], "fault": rec.get("experiment") == "G2-7",
                        "ops": [o for o in ops if o["skill"] != "sequence"],
                        "seq": next((o for o in ops if o["skill"] == "sequence"), None),
                        "seq_key": ("g2", seed, rec.get("sequence")), "integrity": integrity_problems(rec)})
        return out
    if ent["kind"] == "d26_single":
        for f in sorted(d.glob("handoff_*.json")):
            rec = _load(f)
            parts = f.stem.split("_")
            block = parts[-1]
            role = ent["role"]
            if "block_roles" in ent:
                role = ent["block_roles"].get(block, ent["block_roles"].get(block[0], role))
            if rec.get("fault"):
                role = "fault"
            ops = ops_d26_single(rec, block)
            for o in ops:
                o["prefix"] = (o["desc"],)
                o["pre_fault"] = o["skill"] == "t0" or not rec.get("fault")
            out.append({"file": str(f.relative_to(REPO)), "seed": int(rec["seed"]), "hold": rec.get("hold"),
                        "role": role, "source": ent["source"], "entry": ent["id"], "fault": bool(rec.get("fault")),
                        "block": block, "ops": ops, "seq": None, "integrity": integrity_problems(rec)})
        return out
    for f in _tour_files(d):
        rec = _load(f)
        tag = f.stem[len("tour_"):]
        trace = Trace(d / f"trace_{tag}.npz")
        d26 = ent["path"].startswith(D26)
        out.append(_tour_item(rec, trace, d26, ent["role"], ent["source"], ent["id"], f,
                              _plan_for(rec, EXP / D28)))
    return out


def _tour_item(rec, trace, d26, role, source, entry, f, plan) -> dict:
    ops, info = ops_tour(rec, trace, plan, d26)
    fault = bool(rec.get("fault"))
    if fault:
        role = "fault"
    seq = None
    if info:
        bad = [(f"{o['skill']} {o['sub']}: " + "; ".join(o["reasons"]), UNDET) for o in ops if o["fail"]]
        bad += info["seq_bad"]
        seq = _op("sequence", "tour (all operations + final state)", ("seq",), bad)
        seq["full_plan"] = info["full_plan"]
        seq["op_mismatch"] = info["op_mismatch"]
    return {"file": str(f.relative_to(REPO)) if REPO in f.parents else str(f), "seed": int(rec.get("seed", -1)),
            "hold": rec.get("hold"), "role": role, "source": source, "entry": entry, "fault": fault,
            "fault_info": rec.get("fault"), "ops": ops, "seq": seq,
            "seq_key": ("tour", rec.get("seed"), rec.get("hold"), info.get("prefix") if info else None),
            "integrity": integrity_problems(rec)}


def read_runner(folder: Path, source: str) -> tuple[list[dict], dict]:
    """A G4 runner results folder (E9_scored_g4/run.py): <dir>/<exp>/<tid>.json (+ .trace.npz), LEDGER.txt.
    Only records with a ledger line are read (a record without one is in flight or unreconciled: listed)."""
    if (folder / "results" / "MANIFEST.json").exists() and not (folder / "MANIFEST.json").exists():
        folder = folder / "results"
    ledger_path = folder / "LEDGER.txt"
    ledgered = set()
    if ledger_path.exists():
        for line in ledger_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                x = json.loads(line)
                ledgered.add((x["exp"], x["tid"]))
    items, skipped = [], []
    for f in sorted(folder.glob("*/*.json")):
        if f.parent.name.startswith("_"):
            continue                                  # _interrupted/
        key = (f.parent.name, f.stem)
        if ledger_path.exists() and key not in ledgered:
            skipped.append({"file": str(f), "why": "no ledger line"})
            continue
        rec = _load(f)
        spec = rec.get("spec") or {}
        if rec.get("harness_exception") and not rec.get("phases"):
            items.append({"file": str(f), "seed": int(spec.get("seed", -1)), "hold": spec.get("hold"),
                          "role": "rate", "source": source, "entry": "runner", "fault": bool(spec.get("fault")),
                          "ops": [], "seq": _op("sequence", "tour", ("seq",), [("harness exception", UNDET)]),
                          "seq_key": ("runner", key), "integrity": ["harness_exception"]})
            continue
        rec.setdefault("seed", spec.get("seed"))
        rec.setdefault("hold", spec.get("hold"))
        if spec.get("fault") and not rec.get("fault"):
            rec["fault"] = {"id": spec.get("fault"), "op": spec.get("fault_op")}
        src = ("G4_scored" if rec.get("scored") else source)
        item = _tour_item(rec, Trace(f.with_name(f"{f.stem}.trace.npz")), False, "rate", src, "runner", f,
                          _plan_for(rec, REPO) or _plan_for({"plan": spec.get("plan")}, REPO))
        items.append(item)
    return items, {"folder": str(folder), "ledger_lines": len(ledgered), "skipped": skipped}


# ---- dedup and tallies -----------------------------------------------------------------------------------------------------
ORDER = {e["id"]: i for i, e in enumerate(CATALOG)}


def op_key(item: dict, o: dict) -> tuple:
    if o["skill"] == "t0":
        return ("t0", item["seed"], o["desc"])
    return (o["skill"], o["sub"], item["seed"], item["hold"], o.get("prefix") or (o["desc"],))


def dedup(items: list[dict]) -> tuple[list[tuple[dict, dict]], list[dict]]:
    """DEDUP RULE (README §3): an operation is identified by (skill, seed, hold, the planned operations up to and
    including it). The same key in several records (a rerun of the same start draw and plan prefix) is counted once:
    the record from the latest catalog entry wins; a regression rerun (role 'rerun') never wins against another role;
    runner records come after the catalog. Records of excluded roles take part in the same rule only among themselves
    (their own listing). Returns ([(item, op)] winners, [duplicate notes])."""
    best: dict = {}
    notes = []
    for item in items:
        if item["integrity"]:
            continue
        for o in item["ops"]:
            grp = "rate" if item["role"] in ("rate", "rerun") else item["role"]
            key = (grp, op_key(item, o))
            rank = (0 if item["role"] == "rerun" else 1, ORDER.get(item["entry"], len(ORDER)))
            if key in best:
                prev_item, prev_o, prev_rank = best[key]
                win = (item, o, rank) if rank >= prev_rank else (prev_item, prev_o, prev_rank)
                lose = (prev_item, prev_o) if win[0] is item else (item, o)
                notes.append({"key": repr(key[1])[:200], "kept": win[0]["file"], "dropped": lose[0]["file"],
                              "outcomes_agree": lose[1]["fail"] == win[1]["fail"],
                              "dropped_fail_reasons": lose[1]["reasons"]})
                best[key] = win
            else:
                best[key] = (item, o, rank)
    return [(i, o) for (i, o, _) in best.values()], notes


def tally(pairs: list[tuple[dict, dict]], skill: str, sub: str | None = None, flt=None) -> dict:
    sel = [(i, o) for i, o in pairs if o["skill"] == skill and (sub is None or o["sub"] == sub)
           and (flt is None or flt(i, o))]
    n = len(sel)
    fails = [(i, o) for i, o in sel if o["fail"]]
    k_in = sum(o["authority"] == INSIDE for _, o in fails)
    k_und = sum(o["authority"] == UNDET for _, o in fails)
    row = {"n": n, "k": len(fails), "k_inside": k_in, "k_undetermined": k_und,
           "k_outside": len(fails) - k_in - k_und, "rate": None if n == 0 else len(fails) / n,
           "wilson95": list(wilson(len(fails), n)),
           "r3_flag": r3_screen(k_in, n)["passes"],     # R-3 rate screen on failures inside the authority
           "r3_all_failures": r3_screen(len(fails), n),
           "r3_inside_only": r3_screen(k_in, n),
           "r3_inside_plus_undetermined": r3_screen(k_in + k_und, n),
           "n_total_to_exclude_10pct": n_to_exclude(len(fails), n),
           "failures": [{"file": i["file"], "op_index": o.get("op_index"), "sub": o["sub"], "reasons": o["reasons"],
                         "authority": o["authority"]} for i, o in fails],
           "seeds": len({i["seed"] for i, _ in sel})}
    if skill == "handoff":
        row["first_attempt_failures"] = sum(bool(o.get("first_attempt_fail")) for _, o in sel)
        row["retried"] = sum(bool(o.get("retried")) for _, o in sel)
        row["unrecovered"] = sum(bool(o.get("unrecovered")) for _, o in sel)
        row["first_attempt_wilson95"] = list(wilson(row["first_attempt_failures"], n))
        row["pose_translation_checked"] = sum(bool((o.get("pose_checkable") or {"translation": True})["translation"])
                                              for _, o in sel)
        row["pose_rotation_checked"] = sum(bool((o.get("pose_checkable") or {"rotation": True})["rotation"])
                                           for _, o in sel)
        mm = [o.get("pose_mm") for _, o in sel if o.get("pose_mm") is not None]
        row["pose_translation_max_mm"] = max(mm) if mm else None
    if skill == "turn":
        cr = [o.get("core_rot_deg") for _, o in sel if o.get("core_rot_deg") is not None]
        cs = [o.get("core_slip_mm") for _, o in sel if o.get("core_slip_mm") is not None]
        row["core_rot_max_deg"] = max(cr) if cr else None
        row["core_slip_max_mm"] = max(cs) if cs else None
        row["core_rot_over_1p5_deg"] = sum(x > 1.5 for x in cr)
    if skill == "reorient":
        sl = [o.get("slip_mm") for _, o in sel if o.get("slip_mm") is not None]
        row["in_grip_displacement_reported_only"] = {
            "n_measured": len(sl), "max_mm": max(sl) if sl else None, "min_mm": min(sl) if sl else None,
            "over_1mm": sum(x > 1.0 for x in sl),
            "what": "max |core - core at C1_park start| in A's gripper frame over the carry phases (trace "
                    "translation); not a criterion"}
    return row


SKILLS = [("t0", None), ("turn", None), ("handoff", "A->B"), ("handoff", "B->A"), ("handoff", None),
          ("reorient", None), ("carry", None), ("hold", None)]


def build(items: list[dict], extra_sources: tuple[str, ...] = ()) -> dict:
    rate_items = [i for i in items if i["role"] in ("rate", "rerun")]
    pairs, dup_notes = dedup(rate_items)
    rows = []
    sources = list(SOURCES_IN_RATES) + [s for s in extra_sources if s not in SOURCES_IN_RATES]
    for skill, sub in SKILLS:
        for src in sources:
            t = tally(pairs, skill, sub, lambda i, o, s=src: i["source"] == s)
            if t["n"] == 0:
                continue
            rows.append({"skill": skill, "sub": sub or "all", "source": src, "scope": "all recorded edges", **t})
            if skill in ("turn", "reorient", "carry") and src in ("D28_dev",) + tuple(extra_sources):
                t2 = tally(pairs, skill, sub, lambda i, o, s=src: i["source"] == s and not o.get("excluded_edge"))
                rows.append({"skill": skill, "sub": sub or "all", "source": src,
                             "scope": "allowed set (edges 5, 6 excluded: P-183 D1, P-184)", **t2})
        unscored = [s for s in sources if s != "G2_scored"]
        t = tally(pairs, skill, sub, lambda i, o: i["source"] in unscored)
        if t["n"]:
            rows.append({"skill": skill, "sub": sub or "all", "source": "POOLED_UNSCORED(" + "+".join(unscored) + ")",
                         "scope": "POOLED, labelled: unscored pilots and development; not a pre-registered estimate",
                         **t})
        t = tally(pairs, skill, sub)
        if t["n"]:
            rows.append({"skill": skill, "sub": sub or "all", "source": "POOLED_ALL(" + "+".join(sources) + ")",
                         "scope": "POOLED, labelled: G2 scored + unscored + development; not a pre-registered "
                                  "estimate", **t})
    # sequence level (whole trials / full tours only)
    seq_rows = []
    for src in sources:
        sel = {}
        for i in rate_items:
            if i["source"] != src or not i.get("seq") or i["integrity"]:
                continue
            if i["seq"].get("full_plan") is False:
                continue
            key = i.get("seq_key")
            rank = (0 if i["role"] == "rerun" else 1, ORDER.get(i["entry"], len(ORDER)))
            if key not in sel or rank >= sel[key][1]:
                sel[key] = (i, rank)
        n = len(sel)
        k = sum(i["seq"]["fail"] for i, _ in sel.values())
        if n:
            seq_rows.append({"skill": "sequence", "source": src, "n": n, "k": k, "rate": k / n,
                             "wilson95": list(wilson(k, n)),
                             "failures": [{"file": i["file"], "reasons": i["seq"]["reasons"]}
                                          for i, _ in sel.values() if i["seq"]["fail"]]})
    # excluded roles: listed with their own tallies (never pooled into rates)
    excluded = []
    for role in ("fault", "stress", "defect", "config"):
        its = [i for i in items if i["role"] == role]
        if not its:
            continue
        p2, _ = dedup(its)
        for skill, sub in SKILLS:
            t = tally(p2, skill, sub)
            if t["n"]:
                excluded.append({"role": role, "skill": skill, "sub": sub or "all", "n": t["n"], "k": t["k"],
                                 "failures": t["failures"]})
        if role == "fault":                           # the fault-free prefix of fault runs (ops before the fault op)
            pre = [(i, o) for i, o in p2 if o.get("pre_fault")]
            for skill, sub in SKILLS:
                t = tally(pre, skill, sub)
                if t["n"]:
                    excluded.append({"role": "fault_prefix (ops before the injected fault; NOT in rates)",
                                     "skill": skill, "sub": sub or "all", "n": t["n"], "k": t["k"],
                                     "rate": t["rate"], "wilson95": t["wilson95"], "failures": t["failures"]})
            for scope, f in (("carry edge 6 only, all runs incl. fault runs",
                              lambda i, o: o.get("excluded_edge") and o["skill"] == "carry"),):
                sel = [(i, o) for i, o in dedup([x for x in items if x["role"] in ("rate", "fault")])[0]
                       if f(i, o)]
                k6 = sum(o["fail"] for _, o in sel)
                excluded.append({"role": "edge-6 check (rate + fault records, deduplicated)", "skill": "carry",
                                 "sub": scope, "n": len(sel), "k": k6, "wilson95": list(wilson(k6, len(sel))),
                                 "note": "edge 6 is excluded from the G4 set (P-184 (1)); counted on every "
                                         "recorded run of the edge, fault runs included, so NOT a rate",
                                 "runs": [{"file": i["file"], "op_index": o.get("op_index"), "fail": o["fail"],
                                           "reasons": o["reasons"], "pre_fault": o.get("pre_fault")}
                                          for i, o in sel]})
    integ = [{"file": i["file"], "role": i["role"], "problems": i["integrity"]} for i in items if i["integrity"]]
    return {"rows": rows, "sequence_rows": seq_rows, "excluded_listing": excluded, "integrity_excluded": integ,
            "duplicates": dup_notes}


def claims_check(items: list[dict]) -> dict:
    """P-173: 'the handoff closed-chain phase does not qualify for RL (0/55 mechanical failures)': the 55 A/B trials of
    the P-172 pilot (A1, A2, A3, B1, B2), recomputed here; and P-172's per-block mechanics counts."""
    pil = [i for i in items if i["entry"] == "pilot_runs" and not i["fault"]]
    by = {}
    for i in pil:
        b = i.get("block")
        by.setdefault(b, {"n": 0, "mech_fail": 0, "first_attempt_fail": 0, "files": []})
        fail = any(o["fail"] for o in i["ops"] if o["skill"] in ("handoff",)) or bool(i["integrity"])
        by[b]["n"] += 1
        by[b]["mech_fail"] += int(fail)
        by[b]["first_attempt_fail"] += int(any(o.get("first_attempt_fail") for o in i["ops"]))
        if fail:
            by[b]["files"].append(i["file"])
    n = sum(v["n"] for v in by.values())
    k = sum(v["mech_fail"] for v in by.values())
    nat = {b: v for b, v in by.items() if b in ("A1", "B1")}
    n_nat, k_nat = sum(v["n"] for v in nat.values()), sum(v["mech_fail"] for v in nat.values())

    def turns(entries):
        sel = [(i, o) for i in items if i["entry"] in entries for o in i["ops"] if o["skill"] == "turn"]
        sl = [o.get("core_slip_mm") for _, o in sel if o.get("core_slip_mm") is not None]
        return {"entries": list(entries), "n_turns": len(sel), "max_core_slip_mm": max(sl) if sl else None,
                "turns_failing_here": [{"file": i["file"], "reasons": o["reasons"]} for i, o in sel if o["fail"]]}

    a2i1 = {}
    for i in items:
        for o in i["ops"]:
            if o["skill"] == "handoff" and o.get("first_attempt_fail"):
                a2i1.setdefault(i["role"], []).append(i["file"])
    return {"P-173_0_of_55": {"n_trials": n, "mech_failures": k, "per_block": by,
                              "natural_blocks_A1_B1": {"n": n_nat, "k": k_nat, "wilson95": list(wilson(k_nat, n_nat))},
                              "wilson95": list(wilson(k, n)), "agrees": n == 55 and k == 0,
                              "note": "trial = A->B handoff, its solo hold and (A1/A2/B1/B2) the B->A return; "
                                      "A2/B2 extended starts and A3 offsets included as P-172 counted them"},
            "D28_README_correction_56_clean_turns_max_core_slip_0.32mm": {
                "stated_folders": turns(("turn_dev3", "turn_dev4", "turn_pilot", "c3")),
                "with_turn_dev1_and_turn_smoke": turns(("turn_dev1", "turn_smoke", "turn_dev3", "turn_dev4",
                                                        "turn_pilot", "c3"))},
            "P-184_(3)_no_clean_record_has_an_A2/I1_failure": {
                "first_attempt_A2/I1_failures_by_role": {r: sorted(set(v)) for r, v in a2i1.items()}}}


def sample_sizes(rows: list[dict]) -> dict:
    out = {"rule": "Wilson 95 %. (a) exclusion: smallest total n whose upper bound is < 10 % if the observed "
                   "proportion continues (0 failures: none further); (b) qualification, expected-count design: "
                   "smallest n with floor(p n)/n >= 10 % and lower bound > 5 % if the true rate is p; (c) 80 % "
                   "power: smallest n (stable for the next 10 n) at which the screen passes, or the upper bound "
                   "falls below 10 %, with probability >= 0.8 under Binomial(n, p)",
           "exclude_from_zero_failures": n_to_exclude(0, 0),
           "qualify_if_true_rate_expected_count": {f"{p:.2f}": n_to_qualify(p) for p in (0.10, 0.12, 0.15, 0.20,
                                                                                          0.30)},
           "qualify_80pct_power": {f"{p:.2f}": n_for_power(power_qualify, p) for p in (0.12, 0.15, 0.20, 0.30)},
           "exclude_80pct_power": {f"{p:.2f}": n_for_power(power_exclude, p) for p in (0.0, 0.01, 0.02, 0.05)}}
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runner", action="append", default=[], help="a G4 runner results folder (repeatable)")
    ap.add_argument("--runner-source", action="append", default=[], help="source name per --runner (default D10_pilot)")
    ap.add_argument("--no-catalog", action="store_true", help="read only the --runner folders")
    ap.add_argument("--out", default=None, help="default results/ledger_<today>.json")
    a = ap.parse_args(argv)
    if a.out is None:
        import datetime                               # noqa: PLC0415
        a.out = str(HERE / "results" / f"ledger_{datetime.date.today().isoformat()}.json")
    items = []
    if not a.no_catalog:
        for ent in CATALOG:
            items += read_entry(ent)
    runners, extra = [], []
    for j, folder in enumerate(a.runner):
        name = a.runner_source[j] if j < len(a.runner_source) else "D10_pilot"
        its, meta = read_runner(Path(folder).resolve(), name)
        items += its
        runners.append({"source": name, **meta, "records": len(its)})
        extra += sorted({i["source"] for i in its})
    res = build(items, tuple(extra))
    out = {"meta": {"script": "experiments/D31_rl_qualification/ledger.py", "unscored": True,
                    "r3": "P-168 R-3: failure rate >= 10 % with Wilson 95 % lower bound > 5 %, failures inside the "
                          "residual's authority (CMA-ES oracle design reused). The 'inside' category here is a "
                          "screening PROPOSAL (README §2), not the oracle.",
                    "limits": {"G2_per_move_and_trial": G2, "HD_handoff": HD, "G3_residual_bounds": G3_BOUNDS},
                    "catalog": CATALOG, "not_read": NOT_READ, "runners": runners,
                    "records_read": len(items),
                    "records_by_role": {r: sum(i["role"] == r for i in items)
                                        for r in sorted({i["role"] for i in items})},
                    "delta0_over_1p5_deg": _delta0(items)},
           **res, "claims_check": claims_check(items) if not a.no_catalog else None,
           "sample_size": sample_sizes(res["rows"])}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    for r in res["rows"]:
        lo, hi = r["wilson95"]
        print(f"{r['skill']:9s} {r['sub']:6s} {r['source'][:40]:40s} {r['scope'][:28]:28s} n={r['n']:4d} "
              f"k={r['k']:3d} in={r['k_inside']:2d} und={r['k_undetermined']:2d} "
              f"rate={r['rate']:.3f} W95=[{lo:.3f},{hi:.3f}] R3in={r['r3_inside_only']['passes']}")
    for r in res["sequence_rows"]:
        print(f"sequence  {r['source']:12s} n={r['n']} k={r['k']}")
    print("wrote", a.out)


def _delta0(items: list[dict]) -> dict:
    """P-163's tilt marker at t0 (reported only), from records that carry it; counted once per seed."""
    seen = {}
    for i in items:
        if i["role"] != "rate":
            continue
        try:
            rec = _load(REPO / i["file"]) if not Path(i["file"]).is_absolute() else _load(Path(i["file"]))
        except (OSError, ValueError):
            continue
        v = (rec.get("t0") or {}).get("delta0_t0_deg")
        if v is not None:
            seen[(i["source"], i["seed"])] = v
    by = {}
    for (src, _), v in seen.items():
        b = by.setdefault(src, {"n": 0, "over": 0, "max": 0.0})
        b["n"] += 1
        b["over"] += int(v > TILT_DELTA0_DEG)
        b["max"] = max(b["max"], v)
    return by


if __name__ == "__main__":
    main()
