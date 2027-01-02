#!/usr/bin/env python3
"""Read-only, independent, records-only re-judge of G4 tour records. Writes nothing.

G4's judging code is `experiments/E9_scored_g4/criteria.py` (per record) with `verdict.py` / `integrity.py` (run level).
This tool shares NO judging code with them: it imports nothing from `experiments/E9_scored_g4/` or the executor
(`seq_tour`, `handoff`, `signals`, `two_arm`), and nothing from `analyze_faults.py`. Every criterion below is
re-implemented from the pre-registration text (revision-3 candidate, `PREREG_REV3_CANDIDATE.md` on `g4-freeze-prep`,
whose §5 carries revision 2a's §5 plus the decisions P-186..P-199; each check cites its section) and the record
format (fields as seen in committed records). It imports only the generic read-only helpers of `tools/verify_g1.py`
(write guard, before/after listing, read-only git wrapper, frozen-path diff) and `rubiknetic.cube_logic` for the
state arithmetic (an independent symbolic model, G2-frozen; no MuJoCo). Its limits are its own copies.

What is checked (per tour; a tour passes only if every check applies, §5 "A trial passes only if all apply"):
  5.1 integrity      harness, numerical failures, edit audit, model audit, magnets (steps > 0, none without force,
                     steps = sim_steps = round(sim_time / 0.0005)), magnet validity (tilt <= 5 deg, no near-
                     perpendicular pair), t0 solved (flag and t0_observed_state = solved), pre-t0 (not void, no void
                     reason, stand-drop shift <= 1 mm, t0 offset <= 3 mm), start contacts (zero, start cubie
                     penetration <= 0.5 mm), ops recorded (every planned op recorded, or an online stop the fault rules
                     allow: a stop at the fault op of a TF2-TF5 tour, its rule judged by S1; ops_completed = the
                     stopped op)
  5.2 every turn     oracle (observed move = commanded), state (observed_state = solved + observed moves so far),
                     turn error <= 2 deg, drift <= 1 deg, cubie penetration <= 0.5 mm, causality (G2's rule),
                     drive impulse > 0 (as G2: not on a jam-stopped turn), roll-back <= 1 deg and state unchanged,
                     contacts zero, core slip <= 1 mm, core rotation <= 2 deg, no jam_stop / R2
  5.3 handoffs       support (0 unsupported steps), contacts zero and penetration <= 0.5 mm in every phase, retries
                     (<= 1 per handoff, <= 3 per tour; in a clean tour a retry must be followed by a passing attempt),
                     no A7d drop in a clean tour, pose change relative to the receiver <= 1 mm / 2 deg per handoff
                     (end of the receiver's last close attempt H2_k#n / R2_k to the end of the settle H6_k / R6_k)
  5.4 tour (clean)   all ops and handoffs completed, no SAFE_STOP, no missed detection, the drawn sequence
                     (random_scramble(6, seed + 500000 + 1000 r)), final state (observed moves = drawn moves; state
                     from them and final_observed_state = expected, final state valid), end misalignment <= 4 deg
  5.5 fault tours    fault definition (D7 placement), S1 expected decision (§4.1 table), S2 bounded, S3 no reset,
                     S4 holding after the decision, S5 state label, S6 (TF1: one retry at the faulted handoff only,
                     the whole tour passes 5.2-5.4), penetration in every phase, TF5 latency (decision <= last
                     contact + 0.2 s, last contact from the trace); turns before the fault under 5.2, ops before the
                     fault op of TF2-TF5 under 5.3 (P-187 #9 a, P-188 D-2 a, P-191)
  8   thresholds     recorded online settings = §8's; every recorded A2 and A7d decision consistent with its values
                     (incl. C2c windows, P-198); P2 start-guard decisions; SAFE_STOP labels; D42 / C2c fields
                     present in scored records (P-197 (1))
  Failure reason (report only, Appendix A): the first failing criterion id in section order 5.1 -> 5.2 -> 5.3 -> 5.4 ->
  5.5 -> 8 (within a section in the order of §5.x), mapped by the first Appendix A row that matches it.

Run level (§5.6, §7.1, §7.3; G2 §4.4): MANIFEST present; trial list, config and skipped draws equal to the registered
trials file; every record parses; one ledger line per record, none duplicated or without a record; record and array
SHA-256 equal to the ledger (recomputed with hashlib) and to the record's own `array_files`; no foreign files and no
`*.tmp` outside `_interrupted/`, every `_interrupted/` file logged by a start with its SHA-256 (kill-and-resume
evidence); starts numbered 1..K, K <= 6, each start's present / reconciled lists consistent with the ledger, STARTS
hash chain verified where recorded; record metadata (experiment, trial id, spec, manifest commit, start, HEAD,
scored / smoke, draw seed, plan SHA-256, fault binding, ops = the hashed plan's ops) equal to the manifest; compiled
plans hashed as in the manifest; other artifacts hashed where present; no record carries a `pass` key; frozen paths
unchanged since the manifest commit and equal to `run.py`'s FROZEN_PATHS (read as text): INVALID in a scored run,
reported in a smoke run (the D10 pilot ran at e3fa63b; later frozen-path changes are expected).
Verdict: INVALID > NOT PASSED (a failed scored record while trials lack a record, P-192 NR1 a) > INCOMPLETE > PASS /
NOT PASSED. A smoke run is never a G4 verdict (rev3 §5.6) and is labelled so.

Comparison with criteria.py (never imported here): `--compare FILE` reads per-tour output of criteria.py made in a
separate process (`tools/g4_criteria_dump.py`); for the default D10 folder the committed D42 re-judge
(`experiments/D42_carry_fixes/d10_rejudge.json`, criteria.py's pass and reason per record) is compared as well.
Per tour: pass, failure reason, first failing criterion and the set of failing criterion ids. The within-section order
of the compared criteria.py is read from its text (criteria_order_rule): before patch 05 (RM-2) criteria.py takes the
first id of its own failure list within a section, and a first failing criterion that differs from this tool's only so
is accepted, noted, and its reason checked by this tool's Appendix A rows (VERIFY_G4_FIXES.md).

Not re-implemented (stated in the output): the P4 carry-loss rule's per-sample decisions (no record field holds the
samples), the I1 witness decision (no threshold field), the reported-only carry displacement and RCA trigger (§5.3,
never pass/fail), Clopper-Pearson is computed but per-turn / per-handoff maxima are not, the registered-list rules of
§3.4 (scored_list.py's job; only the P-211 (a) hold scope, c1 for every scored trial, is checked here: an INVALID
cause), the §7.6 bitwise re-run, the artifact hashes of git-ignored files that are absent, and the
R2 / jam_stop decisions against their recorded raw values (§8; criteria.py checks them).

Exit codes: 0 every run-level check passes and the re-judge agrees with every comparison given; 1 an INVALID cause, a
disagreement with criteria.py's output, an uncommitted or untracked input, or a write attempt; 2 an input is missing
(results folder, manifest, trials file, a compiled plan, git when its check is not skipped, an artifact with
--require-artifacts). The verdict itself (PASS / NOT PASSED / INCOMPLETE) does not set the exit code.

Usage (WSL, repository root; no MuJoCo import):
    ~/.venvs/rubiknetic/bin/python -B tools/verify_g4.py [--repo PATH] [--results DIR] [--trials FILE]
        [--compare FILE] [--skip-git-check] [--require-artifacts] [--full]
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True        # before any repository import

import argparse  # noqa: E402
import ast  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_g1 import (DEFAULT_REPO, EXIT_DIFF, EXIT_MISSING, EXIT_SAME, WriteBlocked, frozen_path_check,  # noqa: E402
                       git, install_write_guard, peak_rss_mb, snapshot, snapshot_changes)

E9 = Path("experiments") / "E9_scored_g4"
D10_RESULTS = E9 / "pilot_d10" / "run" / "results"
D10_TRIALS = E9 / "pilot_d10" / "trials.json"
D10_REJUDGE = Path("experiments") / "D42_carry_fixes" / "d10_rejudge.json"
RUN_PY = E9 / "run.py"

# ---- limits: this tool's own copies, from the pre-registration text ---------------------------------------------------
SIM_DT_S = 0.0005                     # §5.1 steps = round(sim_time / 0.0005)
MAG_TILT_MAX_DEG = 5.0                # §5.1 largest near-pair tilt <= 5 deg
DROP_SHIFT_MAX_MM = 1.0               # §5.1 / G2 §4.1 stand-drop shift <= 1 mm
T0_OFFSET_MAX_MM = 3.0                # §5.1 / G2 §4.1 t0 offset <= 3 mm
PEN_MAX_MM = 0.5                      # §5.2, §5.3, §5.5 cubie-cubie penetration <= 0.5 mm
CONTACTS = ("robot_cube_nonpad", "arm_arm", "robot_table", "robot_stand", "robot_block", "cube_stand")   # §5.2 table
START_CONTACTS = CONTACTS[:-1]        # G2 §4.1: at the start the cube sits on the stand (cube_stand judged later)
MODEL_AUDIT = ("actuators_on_cube", "equalities_on_cube", "tendons_on_cube", "gravcomp_on_cube")       # §5.1
TURN_ERR_MAX_DEG = 2.0                # §5.2
DRIFT_MAX_DEG = 1.0                   # §5.2
ROLLBACK_MAX_DEG = 1.0                # §5.2
CORE_SLIP_MAX_MM = 1.0                # §5.2
CORE_ROT_MAX_DEG = 2.0                # §5.2 (CORE_ROT_MOVE_DEG, unchanged by P-183 D1)
RETRY_MAX_HANDOFF = 1                 # §5.3 / §5.5 S2
RETRY_MAX_TOUR = 3                    # §5.3 / §5.5 S2 / §8
POSE_MAX_MM, POSE_MAX_DEG = 1.0, 2.0  # §5.3 (HD §6.4 signal 1; judged per P-186 (4), P-187 N-R3-1 b, P-188 D-2 a, P-191)
POSE_ORTHO_TOL = 1e-6                 # a stored rotation must be a rotation (validity, not a margin)
RESIDUAL_END_MAX_DEG = 4.0            # §5.4
N_MOVES = 6                           # §1, §3
DRAW_OFFSET, DRAW_STEP = 500000, 1000  # §3.3 (1), (3)
TF5_FORCE_N, TF5_QUIET_S, TF5_LATENCY_S = 0.05, 0.1, 0.2   # §5.5 TF5 latency (P-185 (2))
TRACE_ROW_S = 0.005                      # P-295: time between two rows of a whole recording
TRACE_T_COL, TRACE_TIP_COLS = 0, (3, 4, 5, 6)             # record format: trace row t, phase, sup, four tip forces
MAX_STARTS = 6                        # §7.3 the first start and at most 5 resumes
TIME_EPS = 1e-9                       # float rounding of time comparisons (not a margin)
ONLINE_RULES = {"A2/I1": "dev3", "R2": [58.5, 2], "A7d": [0.15, 0.11], "retry_max_tour": 3}           # §8
ONLINE_RULES_C2C = {"A7d_c2c": [2.5, 0.6]}                                                            # §8, P-198
FINGERS_ENTRY, FINGERS_VALUE = "A7d_fingers", True     # P-277 (way 4): named by every record, except of the rounds
FLOWN_WITHOUT_FINGERS = {"D10", "PR2", "PR3"}          # that were flown before it
PATIENCE_ENTRY, PATIENCE_S = "A7d_finger_horizon_s", 1.2           # P-319: latest end of a look while B's width is in its band
FLOWN_WITHOUT_PATIENCE = FLOWN_WITHOUT_FINGERS | {"PR4", "D3F"}    # rounds flown with the 0.6 s limit alone
AIM_FILE = "experiments/D28_g4_planner/aim_numbers.json"   # P-277; its registered SHA-256 stands beside it
AIM_SHA256 = (Path(__file__).resolve().parents[1] / AIM_FILE).with_suffix(".sha256").read_text().split()[0]
FINGERS_BAND_MM = (54.68, 56.18)                       # B's grasp band (dev3)
OTHER_ENTRIES = {"jam_stop"}                           # recorded text, not a threshold
ONLINE_RULES_D42 = {"carry_loss": [2, 5.0, 10.0, 20], "start_guard_rad": 0.2, "a_empty_mm": 45.0}     # §8, P-195
SIGNALS = "dev3"                      # §2 / §8
A2_BANDS = ((54.68, 56.18), (55.01, 56.51))   # §8 dev3 band apB, apA
A7D_SEP_MM = (57.0, 58.5)             # §8 A's pad separation (58.5 mm with pad axis vertical)
A7D_WIN_S, A7D_MIN_N = 0.15, 0.11     # §8 A7d window and threshold
A7D_SLOPE_N_S, A7D_HORIZON_S = 2.5, 0.6   # §8 C2c (P-198)
START_GUARD_RAD = 0.2                 # §8 P2 start guard
STOP_LABELS = {                       # §5.5 S5 and §8 / P-195 registered labels of every SAFE_STOP reason
    "A2/I1 failed": "KNOWN", "A2/I1 failed (A separated)": "UNKNOWN", "A2/I1 failed (A empty)": "UNKNOWN",
    "jam_stop": "UNKNOWN", "R2": "UNKNOWN", "A7d: drop suspected": "UNKNOWN",
    "carry/transit start discontinuity": "KNOWN", "carry loss suspected": "UNKNOWN"}
FAULT_OP_KIND = {"TF1": "b_receive", "TF2": "b_receive", "TF3": "turn", "TF4": "turn", "TF5": "b_receive"}  # §4
FAULT_BLOCK = {None: "G4-1", "TF1": "G4-2", "TF2": "G4-3", "TF3": "G4-4", "TF4": "G4-5", "TF5": "G4-6"}    # §4
SCOPE_HOLDS = ("c1",)                 # P-211 (a): every scored trial uses hold c1 (this tool's own copy)


def hold_scope_problems(trials: list, mode) -> list[str]:
    """P-211 (a) scope, checked independently of scored_list.py: in a scored run every manifest trial's hold is in
    SCOPE_HOLDS (the record's hold is bound to the manifest's by the record-metadata check). Smoke runs: no rule."""
    if mode != "scored":
        return []
    bad = [f"{t.get('exp')}/{t.get('tid')} hold {t.get('hold')!r}" for t in trials if t.get("hold") not in SCOPE_HOLDS]
    if not bad:
        return []
    return [f"scored trial(s) outside the P-211 (a) hold scope {SCOPE_HOLDS}: " + ", ".join(bad[:10])
            + (f" (+{len(bad) - 10} more)" if len(bad) > 10 else "")]

# Criterion ids in section order (§5.1 ... §5.5, §8), within a section in the order the criteria appear in §5.x.
CRITERIA_ORDER = (
    "5.1 harness", "5.1 numerical", "5.1 edit-audit", "5.1 model-audit", "5.1 magnets", "5.1 magnet-validity",
    "5.1 t0-solved", "5.1 pre-t0", "5.1 start-contacts", "5.1 ops-recorded",
    "5.2 oracle", "5.2 state", "5.2 turn-error", "5.2 drift", "5.2 penetration", "5.2 causality", "5.2 drive",
    "5.2 rollback", "5.2 contacts", "5.2 core-slip", "5.2 core-rot", "5.2 guard",
    "5.3 support", "5.3 contacts", "5.3 penetration", "5.3 retries", "5.3 A7d-drop", "5.3 handoff-pose",
    "5.4 ops-completed", "5.4 safe-stop", "5.4 missed-detections", "5.4 sequence", "5.4 final-state",
    "5.4 residual-end",
    "5.5 fault-definition", "5.5 S1", "5.5 S2", "5.5 S3", "5.5 S4", "5.5 S5", "5.5 S6", "5.5 penetration",
    "5.5 TF5-latency",
    "8 thresholds")
_RANK = {c: i for i, c in enumerate(CRITERIA_ORDER)}
# Appendix A, rows in order (first row matching the first failing criterion id gives the reason; report only).
REASON_ROWS = (
    (r"5\.1 numerical", "SIM_NUMERICAL_ERROR"),
    (r"5\.1 .*", "OTHER"),
    # F1 (REVIEW_09_PART_D.md): Appendix A's table names no row for a missed detection. §7.1's taxonomy keeps OTHER
    # for what the table does not name, and since P-195 `missed_detections` holds the silent-rule carry audits, whose
    # category P-197 (2) keeps OTHER. Its own row (not appended to the last one, so that patch 06 still applies).
    (r"5\.4 missed-detections", "OTHER"),
    (r"5\.2 (oracle|drift)", "WRONG_LAYER_TURN"),
    (r"5\.2 state|5\.4 final-state", "ILLEGAL_CUBE_STATE"),
    (r"5\.2 (turn-error|rollback)|5\.4 residual-end", "INCOMPLETE_FACE_TURN"),
    (r".* penetration", "CUBIE_PENETRATION"),
    (r"5\.2 (causality|drive)", "CONSTRAINT_IMPULSE"),
    (r".* contacts", "ROBOT_COLLISION"),
    (r"5\.2 (core-slip|core-rot)", "CONTACT_SLIP"),
    (r"5\.2 guard", "EXCESS_FORCE"),
    (r"5\.3 (support|retries|A7d-drop|handoff-pose)|5\.4 (ops-completed|safe-stop)", "HANDOFF_FAILURE"),
    (r"5\.4 sequence|5\.5 .*|8 .*", "OTHER"),
)
# Appendix A as amended by P-202 (2) (docs/G4_REASON_MAPPING_PROPOSAL.md): a clean tour that ended in an online
# SAFE_STOP with a recorded reason skips, for the reason only, its SAFE_STOP "5.1 ops-recorded" failure and 5.4
# ops-completed / safe-stop / final-state; the first remaining id gives the reason by REASON_ROWS; if none remains, the
# stop rule (first '+'-component) by STOP_REASON_ROWS; an unregistered stop rule falls back to the first failing id.
STOP_CONSEQUENCE_IDS = ("5.4 ops-completed", "5.4 safe-stop", "5.4 final-state")
STOP_REASON_ROWS = (
    (r"A7d: drop suspected", "HANDOFF_FAILURE"), (r"A2/I1 failed.*", "HANDOFF_FAILURE"),
    (r"carry loss suspected", "HANDOFF_FAILURE"), (r"carry/transit start discontinuity", "HANDOFF_FAILURE"),
    (r"jam_stop", "EXCESS_FORCE"), (r"R2", "HANDOFF_FAILURE"),
)
# Part D (P-204 (3), RM-5): these stop rules give the reason even when other ids remain, unless the first remaining id is
# a 5.1 id; an unregistered stop rule always keeps the first failing id's reason (OTHER for the stop's own 5.1 id).
STOP_RULES_NAMED_FIRST = ("jam_stop",)

_CL = None


def cube_logic():
    """rubiknetic.cube_logic (independent symbolic model), imported on first use from the analysed checkout."""
    global _CL
    if _CL is None:
        import rubiknetic.cube_logic as cl
        _CL = cl
    return _CL


# ---- small helpers ---------------------------------------------------------------------------------------------------
def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _int(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def norm_move(s) -> str | None:
    """A move token in canonical form (cube_logic's notation), or None if it is not exactly one move."""
    if not isinstance(s, str):
        return None
    try:
        mv = cube_logic().parse(s)
    except (ValueError, KeyError, IndexError):
        return None
    return str(mv[0]) if len(mv) == 1 else None


def norm_seq(s) -> str | None:
    if not isinstance(s, str):
        return None
    try:
        return cube_logic().to_string(cube_logic().parse(s))
    except (ValueError, KeyError, IndexError):
        return None


def state_of(d):
    """CubieCube from a recorded {cp, co, ep, eo} dict, or None if absent / malformed."""
    if not isinstance(d, dict):
        return None
    try:
        parts = [tuple(int(v) for v in d[k]) for k in ("cp", "co", "ep", "eo")]
    except (KeyError, TypeError, ValueError):
        return None
    if [len(p) for p in parts] != [8, 8, 12, 12]:
        return None
    return cube_logic().CubieCube(*parts)


def apply_moves(moves: list[str]):
    cl = cube_logic()
    return cl.SOLVED.apply_all(cl.parse(" ".join(moves))) if moves else cl.SOLVED


def stop_components(reason) -> list[str]:
    return [x for x in str(reason).split("+")] if isinstance(reason, str) and reason else []


def stop_label(reason) -> str | None:
    """Registered label of a SAFE_STOP reason (a '+'-joined reason is UNKNOWN if any part is); None if unregistered."""
    comps = stop_components(reason)
    if not comps or any(c not in STOP_LABELS for c in comps):
        return None
    return "UNKNOWN" if any(STOP_LABELS[c] == "UNKNOWN" for c in comps) else "KNOWN"


# ---- record structure (from the record format) -------------------------------------------------------------------------
def op_list(rec: dict) -> list[str]:
    ops = rec.get("ops")
    return [str(o) for o in ops] if isinstance(ops, list) else []


def op_kind(code: str) -> str:
    return "turn" if code.startswith("turn:") else code


def receive_numbers(ops: list[str]) -> dict[int, int]:
    """op index -> handoff number k (1-based, counting b_receive and a_receive ops)."""
    out, k = {}, 0
    for i, o in enumerate(ops):
        if o in ("b_receive", "a_receive"):
            k += 1
            out[i] = k
    return out


def turn_ops(ops: list[str]) -> list[tuple[int, str, str]]:
    """(op index, tag 't<k>' with k = handoffs before it, commanded move) per turn op, in plan order."""
    out, k = [], 0
    for i, o in enumerate(ops):
        if o in ("b_receive", "a_receive"):
            k += 1
        elif o.startswith("turn:"):
            out.append((i, f"t{k}", o[5:]))
    return out


_PH_TURN = re.compile(r"^(?:Z|TP|TA|TURN|TR)_t(\d+)$")
_PH_RECV = re.compile(r"^[A-Z]+\d*_(\d+)$")


def phase_base(name: str) -> str:
    return str(name).split("#")[0]


def phase_owner(name: str):
    """('turn', k) | ('recv', k) | ('other', None) for a phase name (carries, H0, SAFE_STOP are 'other')."""
    b = phase_base(name)
    m = _PH_TURN.match(b)
    if m:
        return ("turn", int(m.group(1)))
    m = _PH_RECV.match(b)
    if m and not b.startswith("C"):
        return ("recv", int(m.group(1)))
    return ("other", None)


def phases_before_op(rec: dict, op_index: int) -> list[str]:
    """Phases recorded before the first phase of op `op_index` (dict order = recording order); if the op has no phase,
    every phase but SAFE_STOP."""
    P = rec.get("phases") if isinstance(rec.get("phases"), dict) else {}
    ops = op_list(rec)
    names = list(P)
    if not (0 <= op_index < len(ops)):
        return [n for n in names if n != "SAFE_STOP"]
    code = ops[op_index]
    if code in ("b_receive", "a_receive"):
        want = ("recv", receive_numbers(ops)[op_index])
    elif code.startswith("turn:"):
        want = ("turn", next(int(t[1:]) for i, t, _ in turn_ops(ops) if i == op_index))
    else:
        want = None
    for j, n in enumerate(names):
        if want is not None and phase_owner(n) == want:
            return names[:j]
    return [n for n in names if n != "SAFE_STOP"]


def attempts_of(rec: dict, k: int) -> list[dict] | None:
    hl = rec.get("handoff_logs")
    e = hl.get(str(k)) if isinstance(hl, dict) else None
    a = e.get("attempts") if isinstance(e, dict) else None
    return a if isinstance(a, list) else None


def attempt_ok(a) -> bool:
    return isinstance(a, dict) and a.get("A2_ok") is True and a.get("I1_ok") is True


def a7d_entries(rec: dict) -> list[dict]:
    """A7d entries of A7d_log and handoff_logs[*].A7d, without duplicates."""
    out, seen = [], set()
    srcs = list(rec.get("A7d_log") or []) if isinstance(rec.get("A7d_log"), list) else []
    hl = rec.get("handoff_logs") if isinstance(rec.get("handoff_logs"), dict) else {}
    for e in hl.values():
        if isinstance(e, dict) and isinstance(e.get("A7d"), list):
            srcs += e["A7d"]
    for a in srcs:
        if not isinstance(a, dict):
            continue
        key = json.dumps(a, sort_keys=True)
        if key not in seen:
            seen.add(key)
            out.append(a)
    return out


def completed_handoffs(rec: dict) -> list[tuple[int, int, str]]:
    """(op index, k, receiver) of every handoff whose settle phase (H6_k / R6_k) was recorded (phases)."""
    P = rec.get("phases") if isinstance(rec.get("phases"), dict) else {}
    out = []
    ops = op_list(rec)
    for i, k in receive_numbers(ops).items():
        recv = "B" if ops[i] == "b_receive" else "A"
        settle = f"{'H6' if recv == 'B' else 'R6'}_{k}"
        if settle in P:
            out.append((i, k, recv))
    return out


# ---- per-record criteria ---------------------------------------------------------------------------------------------
class Fails(list):
    def add(self, cid: str, msg: str) -> None:
        assert cid in _RANK, cid
        self.append((cid, msg))


def check_integrity(rec: dict, F: Fails) -> None:
    """§5.1 (harness, numerical, edit audit, model audit, magnets, t0, pre-t0)."""
    for k in ("harness_exception", "harness_error", "aborted"):
        if rec.get(k):
            F.add("5.1 harness", f"{k} = {str(rec.get(k))[:120]}")
    nf = rec.get("numerical_failures", KeyError)
    if nf is KeyError:
        F.add("5.1 numerical", "numerical_failures absent (NOT_CHECKABLE)")
    elif not isinstance(nf, list) or nf:
        F.add("5.1 numerical", f"numerical_failures = {str(nf)[:120]}")
    av = rec.get("audit_violations", KeyError)
    if av is KeyError:
        F.add("5.1 edit-audit", "audit_violations absent (NOT_CHECKABLE)")
    elif not isinstance(av, list) or av:
        F.add("5.1 edit-audit", f"audit_violations = {str(av)[:120]}")
    ma = rec.get("model_audit")
    if not isinstance(ma, dict):
        F.add("5.1 model-audit", "model_audit absent (NOT_CHECKABLE)")
    else:
        for k in MODEL_AUDIT:
            if not isinstance(ma.get(k), list):
                F.add("5.1 model-audit", f"model_audit.{k} absent (NOT_CHECKABLE)")
            elif ma[k]:
                F.add("5.1 model-audit", f"model_audit.{k} = {ma[k]}")
    m = rec.get("magnets")
    st = rec.get("sim_time_s")
    if not isinstance(m, dict) or not _num(st):
        F.add("5.1 magnets", "magnets or sim_time_s absent (NOT_CHECKABLE)")
    else:
        steps, sim = m.get("steps"), m.get("sim_steps")
        if not (_int(steps) and steps > 0):
            F.add("5.1 magnets", f"magnets.steps = {steps}")
        if m.get("steps_without_magnet_force") != 0:
            F.add("5.1 magnets", f"steps_without_magnet_force = {m.get('steps_without_magnet_force')}")
        if not (_int(steps) and steps == sim == round(st / SIM_DT_S)):
            F.add("5.1 magnets", f"steps {steps}, sim_steps {sim}, round(sim_time / dt) {round(st / SIM_DT_S)}")
        tilt = m.get("max_near_tilt_deg")
        if not (_num(tilt) and tilt <= MAG_TILT_MAX_DEG):
            F.add("5.1 magnet-validity", f"max_near_tilt_deg = {tilt}")
        if m.get("near_perpendicular") != 0:
            F.add("5.1 magnet-validity", f"near_perpendicular = {m.get('near_perpendicular')}")
    if rec.get("t0_solved") is not True:
        F.add("5.1 t0-solved", f"t0_solved = {rec.get('t0_solved')}")
    s0 = state_of(rec.get("t0_observed_state"))
    if s0 is None:
        F.add("5.1 t0-solved", "t0_observed_state absent or not a cube state (NOT_CHECKABLE)")
    elif s0 != cube_logic().SOLVED:
        F.add("5.1 t0-solved", "t0_observed_state is not the solved state")
    if rec.get("void") is not False:
        F.add("5.1 pre-t0", f"void = {rec.get('void')} (a failed pre-t0 check fails the trial, P-183 D5)")
    t0 = rec.get("t0")
    if not isinstance(t0, dict):
        F.add("5.1 pre-t0", "t0 absent (NOT_CHECKABLE)")
        return
    if t0.get("void_reasons") != []:
        F.add("5.1 pre-t0", f"t0.void_reasons = {t0.get('void_reasons')}")
    start = t0.get("start") if isinstance(t0.get("start"), dict) else {}
    sd, off = start.get("stand_drop_shift_mm"), start.get("core_offset_from_nominal_mm")
    if not (_num(sd) and sd <= DROP_SHIFT_MAX_MM):
        F.add("5.1 pre-t0", f"stand-drop shift {sd} mm (limit {DROP_SHIFT_MAX_MM})")
    if not (_num(off) and off <= T0_OFFSET_MAX_MM):
        F.add("5.1 pre-t0", f"t0 offset {off} mm (limit {T0_OFFSET_MAX_MM})")
    sc = t0.get("start_contacts")
    if not isinstance(sc, dict):
        F.add("5.1 start-contacts", "t0.start_contacts absent (NOT_CHECKABLE)")
    else:
        for k in START_CONTACTS:
            if sc.get(k) != 0:
                F.add("5.1 start-contacts", f"start contact {k} = {sc.get(k)}")
        if not (_num(sc.get("pen_cubie")) and sc["pen_cubie"] <= PEN_MAX_MM):
            F.add("5.1 start-contacts", f"start cubie penetration {sc.get('pen_cubie')} mm")


def check_ops_recorded(rec: dict, kind: str, fault_op, F: Fails) -> None:
    """§5.1 every planned operation is recorded, or the record shows an online stop that the fault rules allow."""
    ops = op_list(rec)
    done = rec.get("ops_completed")
    ss = rec.get("safe_stop")
    if not ops or not _int(done):
        F.add("5.1 ops-recorded", f"ops ({len(ops)}) or ops_completed ({done}) missing")
        return
    sa = rec.get("stop_after")
    n_recv = len(receive_numbers(ops))
    if _int(sa) and sa < n_recv:
        F.add("5.1 ops-recorded", f"stop_after = {sa} cuts the plan ({n_recv} handoffs)")
    bad = [o for o in ops if op_kind(o) not in ("b_receive", "a_receive", "turn", "carry", "reorient")]
    if bad:
        F.add("5.1 ops-recorded", f"unknown operation codes {bad[:5]}")
    # "the record shows an online stop": the operations recorded as completed end at the stopped op (F2: a mismatch is
    # its own failure, whose message does not start with "SAFE_STOP ", in every kind of tour)
    sop = ss.get("op") if isinstance(ss, dict) else None
    if ss is not None and done != sop:
        F.add("5.1 ops-recorded", f"ops_completed {done} != stopped op {sop}: the record does not show where it "
                                  f"stopped")
    if kind in ("clean", "TF1"):
        if ss is not None:
            F.add("5.1 ops-recorded", f"SAFE_STOP {ss} in a {kind} tour (no fault rule allows it)")
        elif done != len(ops):
            F.add("5.1 ops-recorded", f"{done} of {len(ops)} operations recorded, no online stop")
    elif ss is None:
        if done != len(ops):
            F.add("5.1 ops-recorded", f"{done} of {len(ops)} operations recorded, no online stop")
    elif kind not in FAULT_OP_KIND or not _int(fault_op) or sop != fault_op:
        # F3: the fault rules (§4, §4.1) allow an online stop at the fault op of a TF2-TF5 tour; which rule stopped it
        # is S1's question (§4.1: an "A2/I1 failed (A empty)" stop fails S1 of every fault; the carry stops, never at a
        # fault op, fail 5.1 ops-recorded and S1)
        F.add("5.1 ops-recorded", f"SAFE_STOP {ss} is not at the fault op {fault_op} of a {kind} tour (no fault rule "
                                  f"allows it)")
    # recorded: every completed op has its record entries
    rn = receive_numbers(ops)
    tl = rec.get("turn_logs") if isinstance(rec.get("turn_logs"), dict) else {}
    hl = rec.get("handoff_logs") if isinstance(rec.get("handoff_logs"), dict) else {}
    P = rec.get("phases") if isinstance(rec.get("phases"), dict) else {}
    for i in range(min(done, len(ops))):
        if i in rn:
            k = rn[i]
            settle = f"{'H6' if ops[i] == 'b_receive' else 'R6'}_{k}"
            if str(k) not in hl or settle not in P:
                F.add("5.1 ops-recorded", f"op {i} ({ops[i]}, handoff {k}) completed but not recorded")
    for i, tag, _ in turn_ops(ops):
        if i < done and tag not in tl:
            F.add("5.1 ops-recorded", f"op {i} (turn {tag}) completed but its turn log is missing")
    planned_tags = {t for _, t, _ in turn_ops(ops)}
    extra = sorted(set(tl) - planned_tags)
    if extra:
        F.add("5.1 ops-recorded", f"turn logs for unplanned turns {extra}")


def observed_turns(rec: dict) -> list[tuple[int, str, str, dict | None, str | None]]:
    """(op index, tag, commanded, move dict, observed move) for every turn that has a log, in plan order."""
    tl = rec.get("turn_logs") if isinstance(rec.get("turn_logs"), dict) else {}
    out = []
    for i, tag, cmd in turn_ops(op_list(rec)):
        if tag in tl:
            m = tl[tag].get("move") if isinstance(tl[tag], dict) else None
            out.append((i, tag, cmd, m if isinstance(m, dict) else None,
                        norm_move(m.get("observed_move")) if isinstance(m, dict) else None))
    return out


def check_turns(rec: dict, F: Fails, select=None) -> None:
    """§5.2 per turn, for the turns whose op index passes `select` (all if None)."""
    tl = rec.get("turn_logs") if isinstance(rec.get("turn_logs"), dict) else {}
    so_far: list[str | None] = []
    for i, tag, cmd, m, obs in observed_turns(rec):
        so_far.append(obs)
        if select is not None and not select(i):
            continue
        w = f"turn {tag} ({cmd})"
        if m is None:
            F.add("5.2 oracle", f"{w}: no move record (NOT_CHECKABLE)")
            continue
        if obs is None or obs != norm_move(cmd):
            F.add("5.2 oracle", f"{w}: observed {m.get('observed_move')!r} != commanded {cmd!r}")
        st = state_of(m.get("observed_state"))
        if st is None:
            F.add("5.2 state", f"{w}: observed_state absent or None (NOT_CHECKABLE)")
        elif any(x is None for x in so_far):
            F.add("5.2 state", f"{w}: an observed move so far is invalid; expected state not computable")
        elif st != apply_moves([x for x in so_far if x]):
            F.add("5.2 state", f"{w}: observed_state != solved + observed moves {so_far}")
        te, dr, pen = m.get("turn_error_deg"), m.get("nontarget_drift_deg"), m.get("pen_cubie_mm")
        if not (_num(te) and abs(te) <= TURN_ERR_MAX_DEG):
            F.add("5.2 turn-error", f"{w}: turn error {te} deg")
        if not (_num(dr) and abs(dr) <= DRIFT_MAX_DEG):
            F.add("5.2 drift", f"{w}: drift {dr} deg")
        if not (_num(pen) and pen <= PEN_MAX_MM):
            F.add("5.2 penetration", f"{w}: cubie penetration {pen} mm")
        tf, tm = m.get("t_tip_force_s", KeyError), m.get("t_layer_motion_rel_core_s", KeyError)
        if tf is KeyError or tm is KeyError:
            F.add("5.2 causality", f"{w}: causality times absent (NOT_CHECKABLE)")
        elif not (tm is None or (_num(tf) and _num(tm) and tf <= tm)):   # G2 §4.1 / scored.py rule
            F.add("5.2 causality", f"{w}: tip force at {tf} s, layer motion at {tm} s")
        di = m.get("drive_impulse_Nms")      # "as G2" (§5.2 table): G2's rule skips the sign on a jam-stopped turn
        if not (_num(di) and (di > 0 or m.get("jam_stop") is not None)):
            F.add("5.2 drive", f"{w}: drive impulse {di} N m s")
        rb = m.get("rollback_rot_deg")
        if not (_num(rb) and abs(rb) <= ROLLBACK_MAX_DEG) or m.get("rollback_state_unchanged") is not True:
            F.add("5.2 rollback", f"{w}: roll-back {rb} deg, state unchanged {m.get('rollback_state_unchanged')}")
        for k in CONTACTS:
            if m.get(f"{k}_max") != 0:
                F.add("5.2 contacts", f"{w}: {k}_max = {m.get(f'{k}_max')}")
        cs, cr = m.get("core_slip_mm"), m.get("core_rot_deg")
        if not (_num(cs) and cs <= CORE_SLIP_MAX_MM):
            F.add("5.2 core-slip", f"{w}: core slip {cs} mm")
        if not (_num(cr) and abs(cr) <= CORE_ROT_MAX_DEG):
            F.add("5.2 core-rot", f"{w}: core rotation {cr} deg")
        r2 = tl[tag].get("R2")
        if m.get("jam_stop") is not None:
            F.add("5.2 guard", f"{w}: jam_stop {m.get('jam_stop')}")
        if not isinstance(r2, dict) or "fired" not in r2:
            F.add("5.2 guard", f"{w}: R2 log absent (NOT_CHECKABLE)")
        elif r2["fired"] is not None:
            F.add("5.2 guard", f"{w}: R2 fired {r2['fired']}")


def _rot_ok(R) -> bool:
    try:
        M = [[float(R[i][j]) for j in range(3)] for i in range(3)]
    except (TypeError, ValueError, IndexError):
        return False
    for i in range(3):
        for j in range(3):
            if abs(sum(M[i][k] * M[j][k] for k in range(3)) - (1.0 if i == j else 0.0)) > POSE_ORTHO_TOL:
                return False
    det = (M[0][0] * (M[1][1] * M[2][2] - M[1][2] * M[2][1]) - M[0][1] * (M[1][0] * M[2][2] - M[1][2] * M[2][0])
           + M[0][2] * (M[1][0] * M[2][1] - M[1][1] * M[2][0]))
    return det > 0


def pose_change(e0: dict, e1: dict, frame: str):
    """(translation mm, rotation deg) of the core between two pose entries, in the receiver's frame; None if invalid."""
    try:
        p0, p1 = e0[frame]["p_mm"], e1[frame]["p_mm"]
        R0, R1 = e0[frame]["R"], e1[frame]["R"]
        d = math.sqrt(sum((float(p1[i]) - float(p0[i])) ** 2 for i in range(3)))
    except (KeyError, TypeError, ValueError, IndexError):
        return None
    if not (_rot_ok(R0) and _rot_ok(R1)) or not math.isfinite(d):
        return None
    tr = sum(float(R0[k][i]) * float(R1[k][i]) for i in range(3) for k in range(3))   # trace(R0^T R1)
    ang = math.degrees(math.acos(max(-1.0, min(1.0, (tr - 1.0) / 2.0))))
    return d, ang


def handoff_poses(rec: dict, select=None) -> list[dict]:
    """§5.3 pose change per completed handoff (op index passes `select`): close = the receiver's last close attempt
    (H2_k / H2_k#n for B, R2_k / R2_k#n for A), settle = H6_k / R6_k, both from phase_end_core_pose."""
    pose = rec.get("phase_end_core_pose") if isinstance(rec.get("phase_end_core_pose"), dict) else {}
    out = []
    for i, k, recv in completed_handoffs(rec):
        if select is not None and not select(i):
            continue
        c, s = ("H2", "H6") if recv == "B" else ("R2", "R6")
        closes = [n for n in pose if phase_base(n) == f"{c}_{k}"]
        h = {"op": i, "k": k, "receiver": recv, "mm": None, "deg": None, "status": "NOT_CHECKABLE"}
        if closes and f"{s}_{k}" in pose:
            last = max(closes, key=lambda n: int(n.split("#")[1]) if "#" in n else 1)
            pc = pose_change(pose[last], pose[f"{s}_{k}"], recv)
            if pc is not None:
                h.update(mm=pc[0], deg=pc[1], close=last,
                         status="PASS" if pc[0] <= POSE_MAX_MM and pc[1] <= POSE_MAX_DEG else "FAIL")
        out.append(h)
    return out


def check_handoffs(rec: dict, kind: str, F: Fails, phase_names=None, op_select=None, totals: bool = True) -> None:
    """§5.3 over `phase_names` (all phases if None) and the handoffs whose op index passes `op_select`."""
    P = rec.get("phases") if isinstance(rec.get("phases"), dict) else None
    if P is None:
        F.add("5.3 support", "phases absent (NOT_CHECKABLE)")
        return
    names = list(P) if phase_names is None else phase_names
    if totals:
        if rec.get("unsupported_steps_total") != 0:
            F.add("5.3 support", f"unsupported_steps_total = {rec.get('unsupported_steps_total')}")
        if rec.get("first_unsupported_t", KeyError) is not None:
            F.add("5.3 support", f"first_unsupported_t = {rec.get('first_unsupported_t', 'absent')}")
    for n in names:
        ph = P.get(n)
        if not isinstance(ph, dict):
            F.add("5.3 support", f"phase {n}: not a record (NOT_CHECKABLE)")
            continue
        if ph.get("unsupported_steps") != 0:
            F.add("5.3 support", f"phase {n}: unsupported_steps = {ph.get('unsupported_steps')}")
        for k in CONTACTS:
            if ph.get(k) != 0:
                F.add("5.3 contacts", f"phase {n}: {k} = {ph.get(k)}")
        if not (_num(ph.get("pen_cubie")) and ph["pen_cubie"] <= PEN_MAX_MM):
            F.add("5.3 penetration", f"phase {n}: cubie penetration {ph.get('pen_cubie')} mm")
    ops = op_list(rec)
    rn = receive_numbers(ops)
    sel = [(i, k) for i, k in rn.items() if op_select is None or op_select(i)]
    total = 0
    for i, k in sel:
        att = attempts_of(rec, k)
        if att is None:
            continue
        total += max(0, len(att) - 1)
        if len(att) - 1 > RETRY_MAX_HANDOFF:
            F.add("5.3 retries", f"handoff {k}: {len(att) - 1} retries (limit {RETRY_MAX_HANDOFF})")
        if len(att) > 1 and kind in ("clean", "TF1") and not attempt_ok(att[-1]):
            F.add("5.3 retries", f"handoff {k}: retry not followed by a passing attempt")
    if total > RETRY_MAX_TOUR:
        F.add("5.3 retries", f"{total} retries in the tour (limit {RETRY_MAX_TOUR})")
    if op_select is None and _int(rec.get("retries")) and rec["retries"] != total:
        F.add("5.3 retries", f"record retries = {rec['retries']} but the attempts give {total}")
    # A7d drop: clean / TF1 (the whole tour) and TF2-TF5 before the fault op
    if kind in ("clean", "TF1") or op_select is not None:
        ks = {k for i, k in sel if ops[i] == "b_receive"}
        done = {k for i, k, _ in completed_handoffs(rec) if op_select is None or op_select(i)}
        ents = [a for a in a7d_entries(rec) if op_select is None or a.get("k") in ks]
        if not ents and any(ops[i] == "b_receive" for i, k, _ in completed_handoffs(rec) if k in done):
            F.add("5.3 A7d-drop", "no A7d entry in a record with a completed B receive (NOT_CHECKABLE)")
        drops = [a for a in ents if a.get("result") != "ok"]
        if drops:
            F.add("5.3 A7d-drop", f"A7d decision other than ok: {drops[:3]}")
    for h in handoff_poses(rec, op_select):
        if h["status"] == "FAIL":
            F.add("5.3 handoff-pose", f"handoff {h['k']} ({h['receiver']} receives): {h['mm']:.3f} mm, "
                                      f"{h['deg']:.3f} deg (limit {POSE_MAX_MM} mm / {POSE_MAX_DEG} deg)")
        elif h["status"] == "NOT_CHECKABLE":
            F.add("5.3 handoff-pose", f"handoff {h['k']}: close or settle pose missing or invalid (NOT_CHECKABLE)")


def check_tour(rec: dict, trial: dict | None, F: Fails) -> None:
    """§5.4 (clean tours, and TF1 via S6)."""
    ops = op_list(rec)
    done = rec.get("ops_completed")
    if done != len(ops) or not ops:
        F.add("5.4 ops-completed", f"{done} of {len(ops)} planned operations")
    n_recv = len(receive_numbers(ops))
    if rec.get("handoffs_completed") != n_recv:
        F.add("5.4 ops-completed", f"handoffs_completed {rec.get('handoffs_completed')} of {n_recv} planned")
    if rec.get("safe_stop", KeyError) is not None:
        F.add("5.4 safe-stop", f"safe_stop = {rec.get('safe_stop', 'absent')}")
    if rec.get("missed_detections") != []:
        F.add("5.4 missed-detections", f"missed_detections = {str(rec.get('missed_detections', 'absent'))[:200]}")
    # the drawn sequence (§3.3): random_scramble(6, s + 500000 + 1000 r), recomputed here
    seed = (trial or {}).get("seed", rec.get("seed"))
    r = (trial or {}).get("r", rec.get("replacement_r"))
    ds = (trial or {}).get("draw_seed", rec.get("draw_seed"))
    seq = (trial or {}).get("sequence", rec.get("moves"))
    drawn = None
    if not (_int(seed) and _int(r) and _int(ds)):
        F.add("5.4 sequence", f"seed {seed}, r {r} or draw seed {ds} missing (NOT_CHECKABLE)")
    else:
        if ds != seed + DRAW_OFFSET + DRAW_STEP * r:
            F.add("5.4 sequence", f"draw seed {ds} != {seed} + {DRAW_OFFSET} + {DRAW_STEP} x {r}")
        drawn = cube_logic().to_string(cube_logic().random_scramble(N_MOVES, ds))
        for label, s in (("registered", seq), ("record moves", rec.get("moves")),
                         ("plan_meta", (rec.get("plan_meta") or {}).get("moves"))):
            if norm_seq(s) != drawn:
                F.add("5.4 sequence", f"{label} sequence {s!r} != random_scramble({N_MOVES}, {ds}) = {drawn!r}")
    want = norm_seq(seq) if drawn is None else drawn
    if want is None:
        F.add("5.4 final-state", "no valid sequence to compare with (NOT_CHECKABLE)")
    else:
        expected = apply_moves(want.split())
        obs = [o for _, _, _, _, o in observed_turns(rec)]
        if any(o is None for o in obs) or obs != want.split():
            F.add("5.4 final-state", f"observed moves {obs} != drawn moves {want.split()}")
        elif apply_moves(obs) != expected:
            F.add("5.4 final-state", "state from the observed moves != symbolic application of the drawn sequence")
        fo = state_of(rec.get("final_observed_state"))
        if fo is None:
            F.add("5.4 final-state", "final_observed_state absent or None (NOT_CHECKABLE)")
        else:
            if fo.invariant_violations():
                F.add("5.4 final-state", f"final_observed_state is not a valid cube state: "
                                         f"{fo.invariant_violations()}")
            if fo != expected:
                F.add("5.4 final-state", f"final_observed_state != solved + {want!r}")
    re_ = rec.get("residual_end_max_deg")
    if not (_num(re_) and re_ <= RESIDUAL_END_MAX_DEG):
        F.add("5.4 residual-end", f"residual_end_max_deg = {re_}")


def first_fault_op(ops: list[str], fid: str) -> int | None:
    """D7 (§4): the first op of the fault's kind after the first completed turn (the first turn op of the plan)."""
    t = next((i for i, o in enumerate(ops) if o.startswith("turn:")), None)
    if t is None or fid not in FAULT_OP_KIND:
        return None
    return next((i for i, o in enumerate(ops) if i > t and op_kind(o) == FAULT_OP_KIND[fid]), None)


def tf5_touching_at_end(trace, t_dec: float, t_loss: float) -> bool:
    """P-295 (user, 2026-12-30, after D45 A11): the recording reaches the decision and the support loss, and its last sample
    still has a fingertip force of at least 0.05 N on the cube. Then the decision came before the contact ended; there is no
    latency to compute. Never for a damaged recording: a row that cannot be read, a value that is not finite, a start after
    the support loss or a hole of more than one row (the cube may have left the fingers there unseen)."""
    prev = f_end = None
    try:
        for r in trace:
            t, f_end = float(r[TRACE_T_COL]), [abs(float(r[c])) for c in TRACE_TIP_COLS]
            if not math.isfinite(t + sum(f_end)):
                return False
            if prev is None and t > t_loss + TIME_EPS or prev is not None and not 0 < t - prev < 2.5 * TRACE_ROW_S:
                return False
            prev = t
    except (TypeError, ValueError, IndexError):
        return False
    return prev is not None and prev + TIME_EPS >= max(t_dec, t_loss) and max(f_end) >= TF5_FORCE_N


def tf5_last_contact(trace, t_from: float) -> float | None:
    """§5.5: the first trace time >= t_from from which all four fingertip forces stay below 0.05 N for 0.1 s."""
    try:
        rows = [(float(r[TRACE_T_COL]), max(abs(float(r[c])) for c in TRACE_TIP_COLS)) for r in trace]
    except (TypeError, ValueError, IndexError):
        return None
    n = len(rows)
    j = 0
    for i in range(n):
        t, f = rows[i]
        if t < t_from - TIME_EPS or f >= TF5_FORCE_N:
            continue
        j = max(j, i)
        while j < n and rows[j][1] < TF5_FORCE_N and rows[j][0] < t + TF5_QUIET_S - TIME_EPS:
            j += 1
        if j < n and rows[j][0] >= t + TF5_QUIET_S - TIME_EPS and all(
                rows[q][1] < TF5_FORCE_N for q in range(i, j + 1)):
            return t
        if j >= n:
            return None
    return None


def tf5_decision_time(rec: dict, fault_op) -> tuple[float | None, str]:
    ss = rec.get("safe_stop") if isinstance(rec.get("safe_stop"), dict) else {}
    k = receive_numbers(op_list(rec)).get(fault_op)
    reason = ss.get("reason")
    if reason == "A7d: drop suspected":
        ents = [a for a in a7d_entries(rec) if a.get("k") == k and a.get("result") != "ok"]
        t = ents[-1].get("t_decision") if ents else None
        return (t if _num(t) else None), "A7d"
    if reason == "A2/I1 failed (A separated)":
        od = rec.get("online_decisions") if isinstance(rec.get("online_decisions"), list) else []
        fails = [o for o in od if isinstance(o, dict) and o.get("rule") in ("A2", "I1") and o.get("ok") is False
                 and phase_base(str(o.get("phase"))) == f"H2_{k}"]
        t = fails[0].get("t") if fails else None
        return (t if _num(t) else None), "A2/I1 (A separated)"
    return None, str(reason)


def check_fault(rec: dict, trial: dict | None, fid: str, trace_loader, F: Fails, info: dict) -> None:
    """§5.5 S1-S6, penetration, TF5 latency; turns before the fault under §5.2 and (TF2-TF5) ops before it under §5.3."""
    ops = op_list(rec)
    f = rec.get("fault") if isinstance(rec.get("fault"), dict) else {}
    fop = f.get("op")
    if fid not in FAULT_OP_KIND:
        F.add("5.5 fault-definition", f"unknown fault id {fid!r}")
        return
    d7 = first_fault_op(ops, fid)
    info["d7_first_eligible_op"] = d7
    if not _int(fop) or fop != d7:
        F.add("5.5 fault-definition", f"fault op {fop} != D7 first eligible op {d7} ({FAULT_OP_KIND[fid]})")
    if f.get("op_kind") != FAULT_OP_KIND[fid]:          # F3: the record states the faulted op's kind (record format)
        F.add("5.5 fault-definition", f"fault op_kind {f.get('op_kind')!r} != {FAULT_OP_KIND[fid]!r}"
                                      + (" (not recorded: NOT_CHECKABLE)" if "op_kind" not in f else ""))
    if trial is not None and (trial.get("fault") != fid or trial.get("fault_op") != fop):
        F.add("5.5 fault-definition", f"record fault ({fid}, {fop}) != registered ({trial.get('fault')}, "
                                      f"{trial.get('fault_op')})")
    if not _int(fop) or not (0 <= fop < len(ops)):
        return
    ss = rec.get("safe_stop") if isinstance(rec.get("safe_stop"), dict) else None
    comps = stop_components(ss.get("reason")) if ss else []
    rn = receive_numbers(ops)
    k = rn.get(fop)
    tag = next((t for i, t, _ in turn_ops(ops) if i == fop), None)
    att = attempts_of(rec, k) if k is not None else None
    # S1: expected decision (§4.1) at the faulted op, confirmed by the audit; "a missed or wrong detection fails the
    # signal" (STEP4_FAULT_BLOCK_PROPOSAL.md §4), wherever in the tour
    if rec.get("missed_detections") != []:
        F.add("5.5 S1", f"missed_detections = {str(rec.get('missed_detections', 'absent'))[:200]}")
    if fid == "TF1":
        if ss is not None:
            F.add("5.5 S1", f"TF1: SAFE_STOP {ss}")
        if not (att and len(att) == 2 and not attempt_ok(att[0]) and attempt_ok(att[1])):
            F.add("5.5 S1", f"TF1: handoff {k} attempts {att} (expected: first fails, the one retry passes)")
    else:
        if ss is None or ss.get("op") != fop:
            F.add("5.5 S1", f"{fid}: no SAFE_STOP at the fault op {fop} ({ss})")
        elif fid == "TF2":
            if comps != ["A2/I1 failed"] or not (att and len(att) == 2 and not any(attempt_ok(a) for a in att)):
                F.add("5.5 S1", f"TF2: reason {ss.get('reason')!r}, attempts {att} (expected A2/I1 failing twice)")
        elif fid in ("TF3", "TF4"):
            tl = (rec.get("turn_logs") or {}).get(tag) if tag else None
            m = tl.get("move") if isinstance(tl, dict) else None
            jam = isinstance(m, dict) and m.get("jam_stop") is not None
            r2 = isinstance(tl, dict) and isinstance(tl.get("R2"), dict) and tl["R2"].get("fired") is not None
            if fid == "TF3" and not ("jam_stop" in comps and set(comps) <= {"jam_stop", "R2"} and jam):
                F.add("5.5 S1", f"TF3: reason {ss.get('reason')!r}, jam_stop logged {jam} (expected jam_stop, "
                                f"alone or with R2)")
            if fid == "TF4" and not ("R2" in comps and set(comps) <= {"jam_stop", "R2"} and r2):
                F.add("5.5 S1", f"TF4: reason {ss.get('reason')!r}, R2 fired {r2} (expected R2; jam_stop alone "
                                f"fails)")
            # a turn has failed if it ended as another move, or with a recorded error or drift above §5.2's limits (§5.5); a
            # value that is missing shows nothing (§5.1: missing is never a pass)
            if (isinstance(m, dict) and norm_move(m.get("observed_move")) == norm_move(
                    next(c for i, _, c in turn_ops(ops) if i == fop))
                    and not any(_num(m.get(q)) and abs(m[q]) > lim for q, lim in (
                        ("turn_error_deg", TURN_ERR_MAX_DEG), ("nontarget_drift_deg", DRIFT_MAX_DEG)))):
                F.add("5.5 S1", f"{fid}: the audit does not confirm a failed turn (observed move = commanded, no turn error "
                                f"or drift recorded above its limit)")
        elif fid == "TF5":
            if comps not in (["A7d: drop suspected"], ["A2/I1 failed (A separated)"]):
                F.add("5.5 S1", f"TF5: reason {ss.get('reason')!r} (expected A7d drop or A2/I1 failed "
                                f"(A separated))")
            elif comps == ["A7d: drop suspected"] and not any(
                    a.get("k") == k and a.get("result") != "ok" for a in a7d_entries(rec)):
                F.add("5.5 S1", f"TF5: no A7d drop entry at handoff {k}")
            if rec.get("first_unsupported_t") is None:
                F.add("5.5 S1", "TF5: the audit does not confirm a drop (first_unsupported_t null)")
    # S2: bounded retries; after a SAFE_STOP only the stopped op's retreat and one SAFE_STOP settle follow
    tot = 0
    for i, kk in rn.items():
        a = attempts_of(rec, kk)
        if a:
            tot += len(a) - 1
            if len(a) - 1 > RETRY_MAX_HANDOFF:
                F.add("5.5 S2", f"handoff {kk}: {len(a) - 1} retries")
    if tot > RETRY_MAX_TOUR:
        F.add("5.5 S2", f"{tot} retries in the tour")
    P = rec.get("phases") if isinstance(rec.get("phases"), dict) else {}
    names = list(P)
    if ss is not None:
        if names.count("SAFE_STOP") != 1 or (names and names[-1] != "SAFE_STOP"):
            F.add("5.5 S2", f"SAFE_STOP phases {names.count('SAFE_STOP')}, last phase {names[-1:]}")
        if rec.get("ops_completed") != ss.get("op"):
            F.add("5.5 S2", f"ops_completed {rec.get('ops_completed')} != stopped op {ss.get('op')}")
        own = ("recv", k) if k is not None else ("turn", int(tag[1:])) if tag else None
        n_pre = len(phases_before_op(rec, fop))                 # phases recorded before the faulted op started
        later = [n for n in names[n_pre:] if n != "SAFE_STOP" and phase_owner(n) != own]
        if later:
            F.add("5.5 S2", f"phases of other ops after the faulted op started: {later[:5]}")
    # S3: no reset
    if rec.get("audit_violations") != []:
        F.add("5.5 S3", f"audit_violations = {str(rec.get('audit_violations'))[:120]}")
    # S4: holding after the decision and in SAFE_STOP (TF5 exempt)
    if fid != "TF5" and ss is not None:
        dec = None
        if fid == "TF2":
            dec = max((n for n in names if phase_base(n) == f"H2_{k}"), default=None, key=names.index)
        elif tag:
            dec = f"TURN_{tag}" if f"TURN_{tag}" in P else None
        after = names[names.index(dec) + 1:] if dec in names else ["SAFE_STOP"] if "SAFE_STOP" in P else []
        bad = [n for n in after if not isinstance(P.get(n), dict) or P[n].get("unsupported_steps") != 0]
        if bad or not after:
            F.add("5.5 S4", f"unsupported steps after the decision in {bad or 'no SAFE_STOP phase'}")
    # S5: state label: KNOWN only for a TF2-type A2/I1 stop with state_matches_expected true; UNKNOWN when jam_stop,
    # R2 or A7d fired and for "A2/I1 failed (A separated)"; the D42 stops' registered labels (P-195)
    if ss is not None:
        if comps == ["A2/I1 failed"]:
            want = "KNOWN" if rec.get("state_matches_expected") is True else "UNKNOWN"
        else:
            want = stop_label(ss.get("reason"))
        if ss.get("state") != want:
            F.add("5.5 S5", f"stop {ss.get('reason')!r}: state label {ss.get('state')!r}, expected {want} "
                            f"(state_matches_expected {rec.get('state_matches_expected')})")
    # S6: TF1 exactly one retry, at the faulted handoff; the whole tour passes 5.2-5.4
    if fid == "TF1":
        elsewhere = [kk for i, kk in rn.items() if kk != k and (attempts_of(rec, kk) or []) and
                     len(attempts_of(rec, kk)) > 1]
        if elsewhere or rec.get("retries") != 1:
            F.add("5.5 S6", f"TF1: retries {rec.get('retries')}, retries at other handoffs {elsewhere}")
    # penetration in every phase
    for n in names:
        ph = P.get(n)
        if isinstance(ph, dict) and not (_num(ph.get("pen_cubie")) and ph["pen_cubie"] <= PEN_MAX_MM):
            F.add("5.5 penetration", f"phase {n}: cubie penetration {ph.get('pen_cubie')} mm")
    # TF5 latency
    if fid == "TF5":
        t_dec, rule = tf5_decision_time(rec, fop)
        fu = rec.get("first_unsupported_t")
        trace = trace_loader() if trace_loader else None
        lc = tf5_last_contact(trace, fu) if (trace is not None and _num(fu)) else None
        lat = (t_dec - lc) if (t_dec is not None and lc is not None) else None
        touching = (lc is None and trace is not None and _num(fu) and t_dec is not None
                    and tf5_touching_at_end(trace, t_dec, fu))                                                     # P-295
        info["tf5_latency"] = {"rule": rule, "t_decision": t_dec, "last_contact": lc, "latency_s": lat,
                               "touching_at_end": touching,
                               "from_first_unsupported_s": (t_dec - fu) if (t_dec is not None and _num(fu)) else None}
        if touching:
            pass
        elif lat is None:
            F.add("5.5 TF5-latency", f"NOT_CHECKABLE (trace {'present' if trace is not None else 'missing'}, "
                                     f"decision {t_dec}, first_unsupported_t {fu}, last contact {lc})")
        elif lat > TF5_LATENCY_S + TIME_EPS:
            F.add("5.5 TF5-latency", f"{rule} decision {lat:.3f} s after last contact (limit {TF5_LATENCY_S})")
    # turns before the fault in every fault tour (§5.2, P-187 #9 a; for TF1 also inside S6, judged by the caller);
    # ops before the fault op of TF2-TF5 under §5.3 (P-188 D-2 a, P-191)
    F.extend(_tagged(lambda G: check_turns(rec, G, select=lambda i: i < fop)))
    if fid != "TF1":
        pre = phases_before_op(rec, fop)
        F.extend(_tagged(lambda G: check_handoffs(rec, fid, G, phase_names=pre, op_select=lambda i: i < fop,
                                                  totals=False)))


def _tagged(fn) -> Fails:
    G = Fails()
    fn(G)
    return G


def aim_from_plan(plan: dict, numbers: dict) -> dict:
    """P-277: the aiming angles that a plan asks for, worked out here from the rule's text. The expected crookedness of
    the cube is followed as a vector in the room (not in the hand, as the executor and criteria's helper do)."""
    import numpy as np
    whole = lambda M: np.rint(np.array(M, dtype=float))  # noqa: E731
    name = lambda H: "".join(("-" if a.sum() < 0 else "+") + "xyz"[int(np.abs(a).argmax())] for a in (H[:, 2], H[:, 1]))  # noqa: E731
    H, room, no, frm, res, prev = np.array(numbers["start_direction_of_the_hand"], dtype=float), np.zeros(3), 0, None, {}, None
    zero = [0.0] * 3
    for o in plan["ops"]:
        kind = o["op"]
        no += kind in ("a_receive", "b_receive")
        if kind == "b_receive":
            frm = o["A_gid"][o["A_gid"].index(":") + 1:]
        elif kind == "a_receive":
            to = o["A_gid"][o["A_gid"].index(":") + 1:]
            room = np.array(numbers["kept_through_a_pair"]) * room + np.array(numbers["added_by_a_pair"].get(f"{frm} > {to}", zero))
            H = whole(o["plan"]["chosen"]["R_grasp"])
        elif kind == "carry":
            Q = whole(o["plan"]["Qc"])
            room = Q @ (room + H @ np.array(numbers["added_by_a_carry"].get(f"{name(H)} > {name(Q @ H)}", zero)))
            H = Q @ H
        else:
            two = o["move"][-1] == "2"
            T = numbers["half_turn" if two else "quarter_turn"]
            flat = np.eye(3) - np.outer(H[:, 2], H[:, 2])                      # leaves out the approach
            get = lambda d: np.array(d.get(o["side"] + "'" * (o["move"][-1] == "'"), d.get(o["side"])), dtype=float)  # noqa: B023, E731
            push = flat @ get(T["push"])
            S = flat @ get(T["slope"]) @ flat if isinstance(T["slope"], dict) else T["slope"] * flat
            if two and prev == "a_receive":
                turn = H.T @ (flat @ room + np.linalg.pinv(S) @ push)
                size = float(np.sqrt((turn ** 2).sum()))
                turn = turn / max(size, 1.0)
                res[str(no)] = [round(float(turn[0]), 4), round(float(turn[1]), 4), 0.0]
            room = room + S @ room + push
        prev = kind
    return res


def aim_of_trial(repo: Path, trial: dict | None) -> dict | None:
    """Angles of the trial's plan; None: plan or numbers not readable, or the numbers are not the registered ones."""
    try:
        data = (repo / AIM_FILE).read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(data).hexdigest() != AIM_SHA256:
            return None
        return aim_from_plan(json.loads((repo / trial["plan"]).read_text(encoding="utf-8")), json.loads(data)["fixed_numbers"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def check_aim(rec: dict, orl: dict, want: dict | None, F: Fails, exp) -> None:
    """P-277: named numbers, the right receives, exactly the plan's angles."""
    cid, a = "8 thresholds", rec.get("aim")
    if exp in FLOWN_WITHOUT_FINGERS:
        if a is not None or "aim" in orl:
            F.add(cid, "angles recorded in a round flown without aiming")
        return
    if orl.get("aim") != AIM_SHA256:
        F.add(cid, f"online_rules['aim'] = {orl.get('aim')!r}, registered {AIM_SHA256!r}")
    got = a.get("angles_deg") if isinstance(a, dict) else None
    if not isinstance(got, dict) or not isinstance(a.get("not_aimed"), dict) or len(a) != 2:
        F.add(cid, "aim not recorded (NOT_CHECKABLE)")
        return
    if want is None:
        F.add(cid, "no angles from the plan to compare with (NOT_CHECKABLE)")
        return
    if got != want:
        F.add(cid, f"angles {got}, the plan gives {want}")
    halves = sum(op_kind(o) == "turn" and o.endswith("2") for o in op_list(rec))
    if len(got) + len(a["not_aimed"]) != halves:
        F.add(cid, f"{halves} half turns, but {len(got)} angles and {len(a['not_aimed'])} named without one")


def check_thresholds(rec: dict, mode: str, F: Fails, aim: dict | None = None, exp: str | None = None) -> None:
    exp = rec.get("experiment") if exp is None else exp        # the round by the trial list, if there is one
    """§8: recorded settings and decisions agree with the registered thresholds (none retuned)."""
    cid = "8 thresholds"
    orl = rec.get("online_rules")
    if not isinstance(orl, dict):
        F.add(cid, "online_rules absent (NOT_CHECKABLE)")
        orl = {}
    for k, v in ONLINE_RULES.items():
        if orl.get(k) != v:
            F.add(cid, f"online_rules[{k!r}] = {orl.get(k)!r}, registered {v!r}")
    has_d42 = any(k in orl for k in ONLINE_RULES_D42) or "carry_logs" in rec or any(
        c in ("carry/transit start discontinuity", "carry loss suspected", "A2/I1 failed (A empty)")
        for c in stop_components((rec.get("safe_stop") or {}).get("reason") if isinstance(rec.get("safe_stop"),
                                                                                             dict) else None))
    if has_d42:
        for k, v in ONLINE_RULES_D42.items():
            if orl.get(k) != v:
                F.add(cid, f"online_rules[{k!r}] = {orl.get(k)!r}, registered {v!r} (D42 record)")
        cl = rec.get("carry_logs")
        if not isinstance(cl, dict):
            F.add(cid, "D42 record without carry_logs (NOT_CHECKABLE)")
        else:
            ops = op_list(rec)
            for i in range(min(rec.get("ops_completed") or 0, len(ops))):
                if ops[i] == "carry" and str(i) not in cl:
                    F.add(cid, f"carry op {i}: no carry_logs entry")
        guards = []
        for src in ((rec.get("carry_logs") or {}).values() if isinstance(rec.get("carry_logs"), dict) else []):
            if isinstance(src, dict):
                guards.append(src.get("start_guard"))
        for e in ((rec.get("handoff_logs") or {}).values() if isinstance(rec.get("handoff_logs"), dict) else []):
            if isinstance(e, dict) and "start_guard" in e:
                guards.append(e.get("start_guard"))
        for g in guards:
            if not isinstance(g, dict) or not _num(g.get("start_dev_rad")):
                F.add(cid, f"start guard entry {g} (NOT_CHECKABLE)")
            elif g.get("ok") != (g["start_dev_rad"] <= START_GUARD_RAD):
                F.add(cid, f"start guard ok={g.get('ok')} with deviation {g['start_dev_rad']} rad")
    elif mode == "scored" or rec.get("scored") is True:
        F.add(cid, "scored record without the D42 fields (P-197 (1); NOT_CHECKABLE)")
    c2c = "A7d_c2c" in orl
    if c2c and orl.get("A7d_c2c") != ONLINE_RULES_C2C["A7d_c2c"]:
        F.add(cid, f"online_rules['A7d_c2c'] = {orl.get('A7d_c2c')!r}, registered {ONLINE_RULES_C2C['A7d_c2c']!r}")
    allowed = {*ONLINE_RULES, *ONLINE_RULES_C2C, *ONLINE_RULES_D42, *OTHER_ENTRIES, FINGERS_ENTRY, PATIENCE_ENTRY, "aim"}
    for k in orl:
        if k not in allowed:
            F.add(cid, f"online_rules[{k!r}] is not a registered setting")
    if exp in FLOWN_WITHOUT_FINGERS:
        if FINGERS_ENTRY in orl:
            F.add(cid, f"online_rules[{FINGERS_ENTRY!r}] in a round flown without that rule")
    elif type(orl.get(FINGERS_ENTRY)) is not bool or orl[FINGERS_ENTRY] != FINGERS_VALUE:
        F.add(cid, f"online_rules[{FINGERS_ENTRY!r}] = {orl.get(FINGERS_ENTRY)!r}, registered {FINGERS_VALUE!r}")
    patience = orl.get(PATIENCE_ENTRY)
    if exp in FLOWN_WITHOUT_PATIENCE:
        if PATIENCE_ENTRY in orl:
            F.add(cid, f"online_rules[{PATIENCE_ENTRY!r}] in a round flown without that rule")
    elif not _num(patience) or patience != PATIENCE_S:
        F.add(cid, f"online_rules[{PATIENCE_ENTRY!r}] = {patience!r}, registered {PATIENCE_S!r}")
    check_aim(rec, orl, aim, F, exp)
    if not c2c and (mode == "scored" or rec.get("scored") is True):
        F.add(cid, "scored record without online_rules['A7d_c2c'] (NOT_CHECKABLE)")
    if rec.get("signals_thresholds") != SIGNALS:
        F.add(cid, f"signals_thresholds = {rec.get('signals_thresholds')!r}, registered {SIGNALS!r}")
    od = rec.get("online_decisions")
    if not isinstance(od, list):
        F.add(cid, "online_decisions absent (NOT_CHECKABLE)")
        od = []
    for o in od:
        if isinstance(o, dict) and o.get("rule") == "A2":
            band, ap = o.get("band"), o.get("aperture_end_mm")
            if not (isinstance(band, list) and len(band) == 2 and tuple(band) in A2_BANDS):
                F.add(cid, f"A2 at {o.get('phase')}: band {band} is not a registered dev3 band")
            elif not _num(ap) or o.get("ok") != (band[0] <= ap <= band[1]):
                F.add(cid, f"A2 at {o.get('phase')}: ok={o.get('ok')} with aperture {ap} mm, band {band}")
    log = rec.get("A7d_log") if isinstance(rec.get("A7d_log"), list) else []
    for kk, e in ((rec.get("handoff_logs") or {}).items() if isinstance(rec.get("handoff_logs"), dict) else []):
        for a in (e.get("A7d") or []) if isinstance(e, dict) else []:
            if a not in log:
                F.add(cid, f"handoff {kk}: A7d entry {str(a)[:100]} is not in A7d_log (the two records disagree)")
    if FINGERS_ENTRY in orl:                         # P-277: a finished handoff to arm B without its release entry
        ops_, done = op_list(rec), rec.get("ops_completed")
        nums, listed = receive_numbers(ops_), {str(a.get("k")) for a in a7d_entries(rec) if a.get("mode") != "watch"}
        for i in range(min(len(ops_), done if isinstance(done, int) else 0)):
            if ops_[i] == "b_receive" and str(nums[i]) not in listed:
                F.add(cid, f"release {nums[i]}: no drop check entry (NOT_CHECKABLE)")
    for a in a7d_entries(rec):
        w = f"A7d at handoff {a.get('k')}"
        if a.get("mode") == "watch":                 # P-184 (3): any 0.15 s window mean < 0.11 N, no re-check
            mm, t0w, t1 = a.get("min_mean_N"), a.get("t0"), a.get("t_decision")
            if not (_num(mm) and _num(t0w)):
                F.add(cid, f"{w} (watch): min_mean_N / t0 missing (NOT_CHECKABLE)")
            elif (a.get("result") == "drop") != (mm < A7D_MIN_N) or a.get("result") not in ("drop", "ok", None):
                F.add(cid, f"{w} (watch): result {a.get('result')!r} with smallest window mean {mm:.4f} N")
            elif a.get("result") == "drop" and not (_num(t1) and t1 - t0w >= A7D_WIN_S - 1e-6):
                F.add(cid, f"{w} (watch): drop decided before one {A7D_WIN_S} s window")
            continue
        if a.get("sep_mm") not in A7D_SEP_MM:
            F.add(cid, f"{w}: separation threshold {a.get('sep_mm')} mm not registered")
        if isinstance(a.get("windows"), list) and a["windows"]:
            _check_c2c(a, w, F, orl.get(FINGERS_ENTRY) is True, PATIENCE_ENTRY in orl)
        elif c2c and a.get("windows") is None:
            F.add(cid, f"{w}: C2c record entry without windows (NOT_CHECKABLE)")
        else:
            m, t0, t1 = a.get("mean_N"), a.get("t_sep"), a.get("t_decision")
            if not (_num(m) and _num(t0) and _num(t1)):
                F.add(cid, f"{w}: mean / times missing (NOT_CHECKABLE)")
            else:
                if (a.get("result") == "ok") != (m >= A7D_MIN_N):
                    F.add(cid, f"{w}: result {a.get('result')!r} with window mean {m:.4f} N (threshold {A7D_MIN_N})")
                if not (A7D_WIN_S - 1e-6 <= t1 - t0):
                    F.add(cid, f"{w}: decided {t1 - t0:.4f} s after separation, before one {A7D_WIN_S} s window")
    ss = rec.get("safe_stop")
    if isinstance(ss, dict):
        lab = stop_label(ss.get("reason"))
        if lab is None:
            F.add(cid, f"SAFE_STOP reason {ss.get('reason')!r} is not a registered rule")
        elif ss.get("state") != lab:
            F.add(cid, f"SAFE_STOP {ss.get('reason')!r} labelled {ss.get('state')!r}, registered {lab}")
        if "state_label" in rec and rec.get("state_label") != ss.get("state"):
            F.add(cid, f"state_label {rec.get('state_label')!r} != safe_stop.state {ss.get('state')!r}")


def _check_c2c(a: dict, w: str, F: Fails, fingers: bool = False, patient: bool = False) -> None:
    """§8 A7d (C2c, P-198): per closed 0.15 s window, mean >= 0.11 N -> ok; mean < -0.11 N or slope > 2.5 N/s ->
    re-check; otherwise drop; still unresolved 0.6 s after the separation (tested when a window closes), or when the
    release ends, -> drop (fail-safe). `patient` (P-319): a look that ends with B's fingers at a cube's width may be
    followed by another one until 1.2 s."""
    cid = "8 thresholds"
    t_sep = a.get("t_sep")
    derived = None
    waits, before = 0, None                        # D65: looks that waited for the fingers; what P-198 alone says first
    if not fingers and ("fingers_waited" in a or "present_rule" in a):
        F.add(cid, f"{w}: log of the finger rule without its setting")
    for n, x in enumerate(a["windows"]):
        m, s, t0, t1 = (x.get("mean_N"), x.get("slope_N_s"), x.get("t0"), x.get("t1")) if isinstance(x, dict) else \
            (None,) * 4
        if not all(_num(v) for v in (m, s, t0, t1)) or not _num(t_sep):
            F.add(cid, f"{w}: window {n} incomplete (NOT_CHECKABLE)")
            return
        d = "ok" if m >= A7D_MIN_N else ("recheck" if (m < -A7D_MIN_N or s > A7D_SLOPE_N_S) else "drop")
        limit = A7D_HORIZON_S
        if fingers:
            ap = x.get("apB_mm")
            if not _num(ap):
                F.add(cid, f"{w}: window {n} without B's width (NOT_CHECKABLE)")
                return
            closed_on_cube = FINGERS_BAND_MM[0] <= ap <= FINGERS_BAND_MM[1]
            if x.get("apB_in_band") is not closed_on_cube:
                F.add(cid, f"{w}: window {n} apB_in_band {x.get('apB_in_band')!r} with width {ap} mm")
            if patient and closed_on_cube:
                limit = PATIENCE_S
            if d != "recheck" and before is None:
                before = (d, t1)
            if d == "drop" and closed_on_cube:
                d, waits = "recheck", waits + 1
        if x.get("decision") not in (None, d) and not (d == "recheck" and x.get("decision") == "drop"
                                                        and t1 - t_sep >= limit - 1e-6):
            F.add(cid, f"{w}: window {n} decision {x.get('decision')!r}, the rule gives {d!r}")
        if abs((t1 - t0) - A7D_WIN_S) > 0.01:
            F.add(cid, f"{w}: window {n} spans {t1 - t0:.4f} s, not {A7D_WIN_S}")
        if d != "recheck":
            derived = d
            if n != len(a["windows"]) - 1:
                F.add(cid, f"{w}: windows continue after a final decision at window {n}")
            break
        if t1 - t_sep >= limit - 1e-6:
            derived = "drop"
            if patient and n != len(a["windows"]) - 1:
                F.add(cid, f"{w}: windows continue after the last look allowed, window {n}")
            break
    if derived is None:
        derived = "drop"                              # still re-checking when the release ended: fail-safe
    if fingers:
        said, n_said = a.get("present_rule"), a.get("fingers_waited", 0)
        if type(n_said) is not int or n_said != waits:
            F.add(cid, f"{w}: fingers_waited {n_said!r}, the windows give {waits}")
        if (None if said is None else (said.get("result"), said.get("t")) if isinstance(said, dict) else said) != before:
            F.add(cid, f"{w}: present_rule {said!r}, the windows give {before}")
    rec_ok = a.get("result") == "ok"
    if rec_ok != (derived == "ok"):
        F.add(cid, f"{w}: result {a.get('result')!r}, the C2c rule gives {derived!r}")
    last = a["windows"][-1]
    if _num(a.get("t_decision")) and isinstance(last, dict) and _num(last.get("t1")) \
            and abs(a["t_decision"] - last["t1"]) > 1e-6:
        F.add(cid, f"{w}: t_decision {a['t_decision']} != end of the last window {last['t1']}")


def failure_reason(ids: list[str]) -> tuple[str | None, str | None]:
    """(first failing criterion id, Appendix A reason); (None, None) for a pass."""
    if not ids:
        return None, None
    first = min(ids, key=lambda c: _RANK[c])
    for rx, reason in REASON_ROWS:
        if re.fullmatch(rx, first):
            return first, reason
    return first, "UNMAPPED"


def stopped_tour_reason(kind, F, rec) -> tuple[str | None, str | None, str] | None:
    """(criterion id used or None, reason, how) for a clean tour that ended in an online SAFE_STOP (P-202 (2)); None if
    the rule does not apply."""
    ss = rec.get("safe_stop") if isinstance(rec, dict) else None
    if kind != "clean" or not F or not isinstance(ss, dict) or not isinstance(ss.get("reason"), str):
        return None
    head = ss["reason"].split("+")[0]
    row = next(((rx, reason) for rx, reason in STOP_REASON_ROWS if re.fullmatch(rx, head)), None)
    if row is None:                     # unregistered stop rule: the first failing id, even if others fail (part D)
        return None
    rest = sorted({c for c, msg in F if c not in STOP_CONSEQUENCE_IDS
                   and not (c == "5.1 ops-recorded" and str(msg).startswith("SAFE_STOP "))}, key=lambda c: _RANK[c])
    if rest and not (head in STOP_RULES_NAMED_FIRST and not rest[0].startswith("5.1 ")):
        first, reason = failure_reason(rest)
        return first, reason, "first failing criterion after the stop's consequences"
    return None, row[1], f"stop rule {head!r}"


def judge_record(rec, trial: dict | None = None, mode: str = "smoke", trace_loader=None, aim: dict | None = None) -> dict:
    """Independent per-record judgement: {'kind', 'pass', 'failures': [(id, detail)], 'ids', 'first', 'reason',
    'info'}."""
    F = Fails()
    info: dict = {}
    if not isinstance(rec, dict):
        F.add("5.1 harness", "record is not a JSON object")
        return _result(None, F, info)          # no record: the P-202 (2) rule does not apply
    f = rec.get("fault")
    fid = f.get("id") if isinstance(f, dict) else (None if f is None else str(f))
    kind = "clean" if f is None else (fid or "unknown-fault")
    fault_op = f.get("op") if isinstance(f, dict) else None
    check_integrity(rec, F)
    check_thresholds(rec, mode, F, aim, (trial or {}).get("exp"))
    if rec.get("void") is not False or any(rec.get(k) for k in ("harness_exception", "harness_error", "aborted")):
        return _result(kind, F, info, rec)
    check_ops_recorded(rec, kind, fault_op, F)
    if kind == "clean":
        check_turns(rec, F)
        check_handoffs(rec, kind, F)
        check_tour(rec, trial, F)
    elif kind == "TF1":                                  # S6: the whole tour passes 5.2-5.4 (judged as S6, §5.5)
        G = Fails()
        check_turns(rec, G)
        check_handoffs(rec, kind, G)
        check_tour(rec, trial, G)
        for c, msg in G:
            F.add("5.5 S6", f"[{c}] {msg}")
    if kind != "clean":
        check_fault(rec, trial, kind, trace_loader, F, info)
    info["handoff_pose"] = [{x: h[x] for x in ("k", "receiver", "mm", "deg", "status")}
                            for h in handoff_poses(rec)]
    return _result(kind, F, info, rec)


def _result(kind, F: Fails, info: dict, rec=None) -> dict:
    ids = sorted({c for c, _ in F}, key=lambda c: _RANK[c])
    first, reason_first = failure_reason(ids)
    st = stopped_tour_reason(kind, F, rec)
    reason, how = (st[1], st[2]) if st else (reason_first, "first failing criterion")
    return {"kind": kind, "pass": not F, "failures": list(F), "ids": ids, "first": first, "reason": reason,
            "reason_first": reason_first, "reason_how": how, "reason_criterion": st[0] if st else first,
            "info": info}


# ---- run level ---------------------------------------------------------------------------------------------------------
def read_jsonl(p: Path) -> tuple[list, list[str]]:
    out, bad = [], []
    if not p.is_file():
        return out, bad
    for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            bad.append(f"{p.name} line {n} does not parse")
    return out, bad


def read_frozen_paths_text(run_py: Path) -> list[str] | None:
    """run.py's FROZEN_PATHS read as text (ast.literal_eval of the assignment; run.py is not imported)."""
    try:
        tree = ast.parse(run_py.read_text(encoding="utf-8"))
    except (OSError, SyntaxError):
        return None
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "FROZEN_PATHS"
                                                for t in node.targets):
            try:
                return list(ast.literal_eval(node.value))
            except ValueError:
                return None
    return None


def plan_op_codes(plan: dict) -> list[str]:
    out = []
    for o in plan.get("ops") or []:
        op = o.get("op") if isinstance(o, dict) else None
        out.append(f"{op}:{o['move']}" if op == "turn" and o.get("move") else str(op))
    return out


def clopper_pearson_upper(k: int, n: int, conf: float = 0.95) -> float | None:
    """One-sided upper bound on the failure rate for k failures in n (§5.6 'Reported', G2's form)."""
    if n <= 0:
        return None
    if k >= n:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(100):
        p = (lo + hi) / 2
        cdf = sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))
        lo, hi = (p, hi) if cdf > 1 - conf else (lo, p)
    return hi


def check_run(repo: Path, out: Path, trials_file: Path, require_artifacts: bool) -> dict:
    """Run-level checks (§5.6, §7.1, §7.3, G2 §4.4). Returns {'invalid': [..], 'notes': [..], 'missing_inputs': [..],
    'manifest', 'trials', 'records': {tid: rec}, 'ledger': {...}, 'starts': [...], 'mode'}."""
    R = {"invalid": [], "notes": [], "missing_inputs": [], "records": {}, "ledger": {}, "starts": [],
         "manifest": None, "trials": None, "mode": None, "kill_resume": {}, "artifacts": {}}
    inv, notes = R["invalid"], R["notes"]
    man_p = out / "MANIFEST.json"
    try:
        man = json.loads(man_p.read_text(encoding="utf-8"))
        reg = json.loads(trials_file.read_text(encoding="utf-8"))
    except FileNotFoundError as e:
        R["missing_inputs"].append(str(e.filename))
        return R
    except json.JSONDecodeError as e:
        inv.append(f"manifest or trials file does not parse: {e}")
        return R
    R["manifest"], R["trials"], R["mode"] = man, reg, man.get("mode")
    if man.get("mode") != reg.get("mode"):
        inv.append(f"manifest mode {man.get('mode')!r} != registered {reg.get('mode')!r}")
    mtr = [{k: v for k, v in t.items() if k != "plan_sha256"} for t in man.get("trials") or []]
    if mtr != reg.get("trials"):
        inv.append("manifest trial list differs from the registered trials file")
    for k in ("config", "skipped_draws"):
        if man.get(k) != reg.get(k):
            inv.append(f"manifest {k} differs from the registered trials file")
    keys = [(t.get("exp"), t.get("tid")) for t in man.get("trials") or []]
    if len(set(keys)) != len(keys):
        inv.append("duplicate trial keys in the manifest")
    inv += hold_scope_problems(man.get("trials") or [], man.get("mode"))
    base_commit = str(man.get("commit", "")).split("+")[0]
    # artifacts and plans
    arts = man.get("artifacts") or {}
    absent = []
    for rel, h in sorted(arts.items()):
        p = repo / rel
        if not p.is_file():
            absent.append(rel)
            continue
        got = sha256_file(p)
        if got != h:
            inv.append(f"artifact SHA-256 differs from the manifest: {rel}")
    R["artifacts"] = {"listed": len(arts), "absent": absent}
    for t in man.get("trials") or []:
        plan = t.get("plan")
        if not plan or not (repo / plan).is_file():
            R["missing_inputs"].append(str(repo / str(plan)))
            continue
        h = sha256_file(repo / plan)
        if h != t.get("plan_sha256") or arts.get(plan) != h:
            inv.append(f"{t.get('tid')}: plan SHA-256 {h[:12]} != manifest plan_sha256 / artifact")
    if absent:
        (R["missing_inputs"] if require_artifacts else notes).append(
            f"{len(absent)} of {len(arts)} manifest artifacts absent here (git-ignored inputs; not hashed)")
    # starts
    starts, bad = read_jsonl(out / "STARTS.txt")
    inv += bad
    R["starts"] = starts
    ks = [s.get("k") for s in starts if isinstance(s, dict)]
    K = len(starts)
    if ks != list(range(1, K + 1)):
        inv.append(f"starts not numbered 1..K: {ks}")
    if K > MAX_STARTS:
        inv.append(f"{K} starts (at most {MAX_STARTS})")
    for s in starts:
        if isinstance(s, dict) and s.get("head") and not str(man.get("commit", "")).startswith(str(s["head"])):
            notes.append(f"start {s.get('k')} ran at HEAD {str(s['head'])[:12]}, not the manifest commit "
                         f"{str(man.get('commit'))[:12]}")
    raw = (out / "STARTS.txt").read_bytes() if (out / "STARTS.txt").is_file() else b""
    man_sha = sha256_file(man_p)
    pos = 0
    for s in starts:
        line_end = raw.index(b"\n", pos) + 1 if b"\n" in raw[pos:] else len(raw)
        if isinstance(s, dict) and ("manifest_sha256" in s or "prev_starts_sha256" in s):
            if s.get("prev_starts_sha256") != hashlib.sha256(raw[:pos]).hexdigest():
                inv.append(f"start {s.get('k')}: prev_starts_sha256 broken (STARTS hash chain)")
            if s.get("manifest_sha256") != man_sha:
                inv.append(f"start {s.get('k')}: manifest_sha256 != SHA-256 of MANIFEST.json")
        elif isinstance(s, dict):
            notes.append(f"start {s.get('k')}: no STARTS hash chain (runner before rev3 R3-69)")
        pos = line_end
    # ledger
    led, bad = read_jsonl(out / "LEDGER.txt")
    inv += bad
    seen = {}
    for x in led:
        key = (x.get("exp"), x.get("tid"))
        if key in seen:
            inv.append(f"ledger key {key} has more than one line")
        seen[key] = x
        if not (_int(x.get("start")) and 1 <= x["start"] <= K):
            inv.append(f"ledger {key}: start {x.get('start')} outside 1..{K}")
    R["ledger"] = seen
    # files present
    expected = {"MANIFEST.json", "STARTS.txt", "LEDGER.txt"}
    for e, tid in keys:
        expected |= {f"{e}/{tid}.json", f"{e}/{tid}.trace.npz", f"{e}/{tid}.signals.npz"}
    logged_orphans = {}
    for s in starts:
        for o in (s.get("orphans") or []) if isinstance(s, dict) else []:
            if isinstance(o, dict) and o.get("moved_to"):
                logged_orphans[o["moved_to"]] = (s.get("k"), o.get("sha256"))
    R["kill_resume"] = {"starts": K, "orphans_logged": len(logged_orphans),
                        "reconciled": sum(len(s.get("reconciled") or []) for s in starts if isinstance(s, dict))}
    for p in sorted(out.rglob("*")):
        rel = p.relative_to(out).as_posix()
        if p.is_dir():
            if rel not in {e for e, _ in keys} | {"_interrupted"}:
                inv.append(f"foreign directory {rel}")
            continue
        if rel.startswith("_interrupted/"):
            if rel not in logged_orphans:
                inv.append(f"unlogged file in _interrupted/: {rel}")
            elif logged_orphans[rel][1] and sha256_file(p) != logged_orphans[rel][1]:
                inv.append(f"{rel}: SHA-256 differs from the start log's orphan entry")
            continue
        if rel.endswith(".tmp"):
            inv.append(f"temporary file at verdict time: {rel}")
        elif rel not in expected:
            inv.append(f"foreign file {rel}")
    for rel in logged_orphans:
        if not (out / rel).is_file():
            inv.append(f"start log names orphan {rel}, which is missing")
    # starts: present / reconciled lists against the ledger
    for s in starts:
        if not isinstance(s, dict):
            continue
        k = s.get("k")
        before = sorted(list(kk) for kk, x in seen.items() if _int(x.get("start")) and x["start"] < k)
        pres = sorted(list(x) for x in s.get("present") or [])
        missing_present = [p for p in pres if tuple(p) not in seen or not (out / p[0] / f"{p[1]}.json").is_file()]
        if missing_present:
            inv.append(f"start {k}: records listed as present are missing: {missing_present}")
        extra = [p for p in pres if p not in before and not any(
            tuple(r.get("key") or ()) == tuple(p) for r in s.get("reconciled") or [])]
        if extra:
            inv.append(f"start {k}: present records {extra} not ledgered before it nor reconciled at it")
        for r in s.get("reconciled") or []:
            kk = tuple(r.get("key") or ())
            x = seen.get(kk)
            if x is None or x.get("start") != k or not x.get("reconciled") or x.get("sha256") != r.get("sha256"):
                inv.append(f"start {k}: reconciled {kk} does not match its ledger line")
    for kk, x in seen.items():
        if x.get("reconciled"):
            s = starts[x["start"] - 1] if _int(x.get("start")) and 1 <= x["start"] <= K else {}
            if not any(tuple(r.get("key") or ()) == kk for r in s.get("reconciled") or []):
                inv.append(f"ledger {kk}: reconciled line not in start {x.get('start')}'s logged plan")
    # records
    for t in man.get("trials") or []:
        e, tid = t.get("exp"), t.get("tid")
        p = out / str(e) / f"{tid}.json"
        if not p.is_file():
            if (e, tid) in seen:
                inv.append(f"ledger line for {tid} without a record")
            continue
        if (e, tid) not in seen:
            inv.append(f"record {tid} without a ledger line")
        x = seen.get((e, tid), {})
        h = sha256_file(p)
        if x and x.get("sha256") != h:
            inv.append(f"{tid}: record SHA-256 differs from the ledger")
        try:
            rec = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            inv.append(f"{tid}: record does not parse")
            continue
        R["records"][tid] = rec
        # §7.3: a program error after the first step is a failing record; the tour returned nothing, so the fields it writes
        # itself and its arrays do not exist. §7.2: a void start fails the trial; it has no arrays. Neither is INVALID, and
        # neither can pass (5.1 harness, 5.1 pre-t0). What such a record does carry is still checked.
        crashed = isinstance(rec.get("harness_exception"), str) and rec["harness_exception"] != ""
        no_arrays = (crashed or (rec.get("void") is True and rec.get("void_start") is True)) and rec.get("array_files") == {}
        af = rec.get("array_files") if isinstance(rec.get("array_files"), dict) else {}
        for name in ("trace", "signals"):
            ap = out / str(e) / f"{tid}.{name}.npz"
            want = (x.get("arrays") or {}).get(name)
            if not ap.is_file() and no_arrays and want is None:
                continue
            if not ap.is_file():
                inv.append(f"{tid}: {name} array missing")
                continue
            got = sha256_file(ap)
            if got != want:
                inv.append(f"{tid}: {name} array SHA-256 differs from the ledger")
            if (af.get(name) or {}).get("sha256") != got or (af.get(name) or {}).get("file") != ap.name:
                inv.append(f"{tid}: record array_files[{name!r}] differs from the file")
        # metadata (§5.6)
        spec_want = {k: v for k, v in t.items()}
        checks = [("experiment", rec.get("experiment"), e), ("trial_id", rec.get("trial_id"), tid),
                  ("spec", rec.get("spec"), spec_want), ("manifest_commit", rec.get("manifest_commit"),
                                                         man.get("commit")),
                  ("scored", rec.get("scored"), t.get("scored")), ("smoke", rec.get("smoke"),
                                                                  man.get("mode") == "smoke"),
                  ("seed", rec.get("seed"), t.get("seed")), ("hold", rec.get("hold"), t.get("hold")),
                  ("draw_seed", rec.get("draw_seed"), t.get("draw_seed")),
                  ("replacement_r", rec.get("replacement_r"), t.get("r")),
                  ("plan_sha256", rec.get("plan_sha256"), t.get("plan_sha256"))]
        for name, got, want in checks:
            if crashed and name in ("seed", "hold") and name not in rec:
                continue
            if got != want:
                inv.append(f"{tid}: record {name} {str(got)[:80]!r} != manifest/ledger {str(want)[:80]!r}")
        sk = rec.get("start_k")
        # the start that ran the tour: the ledger line's start, or an earlier one for a line reconciled at a resume
        # (the record was written by start k, its ledger line by the resume that reconciled it, §7.3)
        if x and not (sk == x.get("start") or (x.get("reconciled") is True and _int(sk) and _int(x.get("start"))
                                               and 1 <= sk < x["start"])):
            inv.append(f"{tid}: record start_k {sk} != ledger start {x.get('start')} (reconciled "
                       f"{x.get('reconciled')})")
        if x.get("reconciled") is True and sk != x.get("start"):
            notes.append(f"{tid}: written by start {sk}, ledgered by start {x.get('start')} (reconciled at a resume)")
        if _int(sk) and 1 <= sk <= K and rec.get("start_head") != starts[sk - 1].get("head"):
            inv.append(f"{tid}: start_head != HEAD logged by start {sk}")
        if not (crashed and "moves" not in rec) and norm_seq(rec.get("moves")) != norm_seq(t.get("sequence")):
            inv.append(f"{tid}: record moves {rec.get('moves')!r} != registered sequence")
        f = rec.get("fault")
        no_fault_field = crashed and "fault" not in rec
        if not no_fault_field and ((f.get("id") if isinstance(f, dict) else f) != t.get("fault") or
                                   ((f or {}).get("op") if isinstance(f, dict) else None) != t.get("fault_op")):
            inv.append(f"{tid}: record fault {f} != registered ({t.get('fault')}, {t.get('fault_op')})")
        if not (crashed and "plan" not in rec) and not str(rec.get("plan", "")).endswith(str(t.get("plan"))):
            inv.append(f"{tid}: record plan {rec.get('plan')!r} does not name the manifest plan")
        try:
            plan = json.loads((repo / t["plan"]).read_text(encoding="utf-8"))
            if not (crashed and "ops" not in rec) and plan_op_codes(plan) != op_list(rec):
                inv.append(f"{tid}: record ops differ from the hashed plan's operations")
        except (OSError, KeyError, json.JSONDecodeError, TypeError):
            pass
        if "pass" in rec:
            inv.append(f"{tid}: record carries a 'pass' key (P-187 #7 a: a second verdict path)")
        if not no_fault_field and (FAULT_BLOCK.get(t.get("fault"), "?") != FAULT_BLOCK.get(f.get("id") if isinstance(f, dict) else f, "!")):
            inv.append(f"{tid}: record kind does not match its registered block")
    for kk in seen:
        if kk not in set(keys):
            inv.append(f"ledger key {kk} is not a manifest trial")
    R["base_commit"] = base_commit
    return R


def load_trace_fn(out: Path, exp: str, tid: str):
    def _load():
        import numpy as np
        p = out / exp / f"{tid}.trace.npz"
        try:
            with np.load(p, allow_pickle=False) as z:
                return z["tr"].tolist() if "tr" in z.files else None
        except (OSError, ValueError, KeyError):
            return None
    return _load


# ---- comparison with criteria.py's output ------------------------------------------------------------------------------
_CID = re.compile(r"^\[([^\]]+)\]")


def criteria_ids(failures: list[str]) -> list[str]:
    out = []
    for f in failures or []:
        m = _CID.match(str(f))
        cid = m.group(1).split(" / ")[0] if m else None      # "5.5 S6 / 5.4 x" is judged as S6
        if cid and cid not in out:
            out.append(cid)
    return out


def criteria_order_rule(repo: Path) -> str:
    """Within-section order of the criteria.py being compared, read as text (never imported): 'text' (the §5.x order,
    as this tool; criteria.py defines CRITERION_ORDER, patch 05 / RM-2) or 'list' (before RM-2: within a section the
    first id of criteria.py's own failure list, as the Appendix A FACT and patch 05's PREREG note state). An absent or
    unreadable file gives 'text' (strict)."""
    try:
        text = (repo / E9 / "criteria.py").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return "text"
    return "text" if re.search(r"(?m)^CRITERION_ORDER\s*=", text) else "list"


SECTIONS = ("5.1", "5.2", "5.3", "5.4", "5.5", "8")   # Appendix A: "in the order 5.1 → 5.2 → 5.3 → 5.4 → 5.5 → 8"


def _section(cid: str) -> str:
    return str(cid).split(" ", 1)[0]


def _reconcile_first(a: dict, b: dict, order_rule: str) -> tuple[dict, list[str]]:
    """This tool's result `a`, adjusted where criteria.py's first failing criterion differs from it only by (1) TF1's
    "5.5 S6 / ..." re-statement form, or (2) with order rule 'list', the within-section order: criteria.py's first id
    is the first of its own failure list within the first failing section, that section is this tool's, and this tool
    fails that id too. In (2) the reason compared is this tool's Appendix A reason of criteria.py's first id. Pass,
    the id sets and every other difference are still compared. Returns (a or an adjusted copy, notes)."""
    bf = b.get("first_failing")
    if not isinstance(bf, str) or a.get("first") is None or bf == a["first"]:
        return a, []
    bfn = bf.split(" / ")[0]
    if bfn == a["first"]:
        return dict(a, first=bf), []
    if order_rule != "list" or bfn not in _RANK or bfn not in a.get("ids", []):
        return a, []
    sec = _section(a["first"])
    theirs = criteria_ids(b.get("failures"))
    srank = lambda c: SECTIONS.index(_section(c)) if _section(c) in SECTIONS else len(SECTIONS)   # noqa: E731
    if not theirs or _section(bfn) != sec or min(srank(c) for c in theirs) != srank(bfn):
        return a, []
    if next(c for c in theirs if _section(c) == sec) != bfn:
        return a, []
    _, reason = failure_reason([bfn])
    note = (f"within-section order: criteria.py (failure-list order, before RM-2 / patch 05) {bf}, this tool (§5.x "
            f"text order) {a['first']} -> {a.get('reason')}; reason of {bfn} by this tool's Appendix A rows: {reason}")
    return dict(a, first=bf, reason=reason), [note]


def compare(mine: dict[str, dict], theirs: dict[str, dict], detailed: bool, order_rule: str = "text") -> list[dict]:
    """Per tour: pass, reason, (detailed: first failing id, id sets). Each row: {'tid', 'agree', 'diffs': [...],
    'notes': [...]}. `order_rule`: criteria_order_rule() of the compared criteria.py (see _reconcile_first)."""
    rows = []
    for tid in sorted(set(mine) | set(theirs)):
        a, b = mine.get(tid), theirs.get(tid)
        a, notes = _reconcile_first(a, b, order_rule) if (detailed and a is not None and b is not None) else (a, [])
        d = []
        if a is None or b is None:
            d.append("present in only one of the two")
        else:
            if a["pass"] != b.get("pass"):
                d.append(f"pass: mine {a['pass']}, criteria.py {b.get('pass')}")
            mr = a["reason_first"] if b.get("reason_rule") == "first failing criterion" else a["reason"]
            if mr != b.get("reason"):
                d.append(f"reason: mine {mr}, criteria.py {b.get('reason')}")
            if detailed:
                if a["first"] != b.get("first_failing"):
                    d.append(f"first failing: mine {a['first']}, criteria.py {b.get('first_failing')}")
                ci = set(criteria_ids(b.get("failures")))
                if set(a["ids"]) != ci:
                    d.append(f"criterion ids only mine {sorted(set(a['ids']) - ci)}, only criteria.py "
                             f"{sorted(ci - set(a['ids']))}")
        rows.append({"tid": tid, "agree": not d, "diffs": d, "notes": notes})
    return rows


def load_compare(path: Path) -> tuple[dict, bool]:
    """(tid -> {pass, reason, failures?, first_failing?}, detailed) from a g4_criteria_dump.py output or the committed
    D42 re-judge (index 0 = criteria.py at the base commit)."""
    obj = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(obj, dict) and isinstance(obj.get("records"), dict):
        return ({tid: {"pass": (v.get("pass") or [None])[0], "reason": (v.get("reason") or [None])[0],
                       "reason_rule": "first failing criterion"}        # made before P-202 (2): compared as such
                 for tid, v in obj["records"].items()}, False)
    return obj, True


# ---- inputs, git -------------------------------------------------------------------------------------------------------
def input_paths(repo: Path, out: Path, trials_file: Path, man: dict | None, extra: list[Path]) -> list[str]:
    paths = [p for p in sorted(out.rglob("*")) if p.is_file()] + [trials_file] + extra
    for t in (man or {}).get("trials") or []:
        if t.get("plan"):
            paths.append(repo / t["plan"])
    rel = []
    for p in paths:
        try:
            rel.append(p.resolve().relative_to(repo).as_posix())
        except ValueError:
            pass
    return sorted(set(rel))


def git_inputs(repo: Path, paths: list[str]) -> dict:
    res = {"error": None, "head": None, "dirty": [], "not_tracked": []}
    try:
        res["head"] = git(repo, "rev-parse", "HEAD")
        dirty = git(repo, "status", "--porcelain", "--", *paths)
        tracked = set(git(repo, "ls-files", "--", *paths).splitlines())
    except FileNotFoundError:
        res["error"] = "git not found"
    except subprocess.CalledProcessError as e:
        res["error"] = f"git failed ({e.returncode}): {(e.stderr or '').strip()[:300]}"
    else:
        res["dirty"] = [x for x in dirty.splitlines() if x]
        res["not_tracked"] = [p for p in paths if p not in tracked]
    return res


def parse_args(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Read-only, independent re-judge of G4 tour records; writes nothing.")
    ap.add_argument("--repo", type=Path, default=DEFAULT_REPO, help="repository root (default: this tool's parent)")
    ap.add_argument("--results", type=Path, default=None,
                    help=f"run results folder (default: {D10_RESULTS.as_posix()}, the D10 pilot)")
    ap.add_argument("--trials", type=Path, default=None,
                    help=f"registered trials file (default: {D10_TRIALS.as_posix()} for the default folder)")
    ap.add_argument("--compare", type=Path, default=None,
                    help="criteria.py output to compare with (tools/g4_criteria_dump.py, made in a separate process)")
    ap.add_argument("--skip-git-check", action="store_true",
                    help="do not run the read-only git checks (the output says they were skipped)")
    ap.add_argument("--require-artifacts", action="store_true",
                    help="exit 2 if a manifest artifact is absent (default: absent git-ignored artifacts are listed)")
    ap.add_argument("--full", action="store_true", help="print every failure of every tour")
    return ap.parse_args(argv)


def main(argv=None) -> int:
    a = parse_args(argv)
    t0 = time.time()
    repo = a.repo.resolve()
    out = (a.results if a.results is not None else repo / D10_RESULTS).resolve()
    default_folder = a.results is None
    trials_file = (a.trials if a.trials is not None else repo / D10_TRIALS).resolve()
    for p in (out, out / "MANIFEST.json", trials_file):
        if not p.exists():
            print(f"G4 re-judge: INPUTS MISSING (exit 2): {p}")
            return EXIT_MISSING
    if a.compare is not None and not a.compare.is_file():
        print(f"G4 re-judge: INPUTS MISSING (exit 2): {a.compare}")
        return EXIT_MISSING
    if str(repo / "src") not in sys.path:
        sys.path.insert(0, str(repo / "src"))
    cube_logic()
    before = snapshot(out)
    install_write_guard(repo, out)
    failures: list[str] = []
    try:
        R = check_run(repo, out, trials_file, a.require_artifacts)
        if R["missing_inputs"]:
            print("G4 re-judge: INPUTS MISSING (exit 2):", *R["missing_inputs"][:20], sep="\n  ")
            return EXIT_MISSING
        man = R["manifest"] or {}
        mode = R["mode"] or "?"
        judged = {}
        for t in man.get("trials") or []:
            tid = t.get("tid")
            rec = R["records"].get(tid)
            if rec is None:
                continue
            judged[tid] = judge_record(rec, t, mode, load_trace_fn(out, t.get("exp"), tid), aim_of_trial(repo, t))
        cmp_sources = []
        if default_folder and (repo / D10_REJUDGE).is_file():
            cmp_sources.append((D10_REJUDGE.as_posix() + " (committed; criteria.py pass and reason)",
                                *load_compare(repo / D10_REJUDGE)))
        if a.compare is not None:
            cmp_sources.append((str(a.compare) + " (criteria.py, separate process)", *load_compare(a.compare)))
        run_py_fp = read_frozen_paths_text(repo / RUN_PY)
        order_rule = criteria_order_rule(repo)
    except WriteBlocked as e:
        print(f"G4 re-judge: FAILED, something tried to write: {e}")
        return EXIT_DIFF

    print(f"repository: {repo}")
    print(f"results: {out}")
    print("G4 re-judge: records only, independent code (no import from experiments/E9_scored_g4 or the executor); "
          "no simulation")
    print(f"mode: {mode} (manifest commit {man.get('commit')}); {len(man.get('trials') or [])} registered trials, "
          f"{len(R['records'])} records, {R['kill_resume'].get('starts')} start(s)")
    # run-level
    kr = R["kill_resume"]
    print(f"kill-and-resume evidence: {kr.get('starts')} starts; orphans moved to _interrupted/ and logged: "
          f"{kr.get('orphans_logged')}; reconciled ledger lines: {kr.get('reconciled')}")
    art = R["artifacts"]
    print(f"artifacts: {art.get('listed', 0) - len(art.get('absent', []))} of {art.get('listed', 0)} hashed and "
          f"compared; {len(art.get('absent', []))} absent here (not hashed)")
    for n in R["notes"]:
        print(f"  note: {n}")
    n_inv = len(R["invalid"])
    print("run-level checks (§5.6, §7.1, §7.3): " + ("OK" if not n_inv else f"{n_inv} INVALID cause(s)"))
    for x in R["invalid"][:30]:
        print(f"  INVALID: {x}")
    if R["invalid"]:
        failures.append(f"{len(R['invalid'])} INVALID cause(s)")
    # per tour
    print("per tour (independent re-judge; first failing criterion -> Appendix A reason):")
    for t in man.get("trials") or []:
        tid = t.get("tid")
        j = judged.get(tid)
        if j is None:
            print(f"  {tid}: NO RECORD")
            continue
        poses = [h for h in j["info"].get("handoff_pose", []) if h["status"] != "NOT_CHECKABLE"]
        pmax = (max(h["mm"] for h in poses), max(h["deg"] for h in poses)) if poses else None
        print(f"  {tid} {t.get('hold'):8s} {j['kind']:5s} {'PASS' if j['pass'] else 'FAIL'}"
              + ("" if j["pass"] else f"; first {j['first']} -> {j['reason_first']}; ids {', '.join(j['ids'])}")
              + ("" if j["pass"] or j["reason_how"] == "first failing criterion" else
                 f"; reason (stopped clean tour, P-202 (2)) {j['reason_criterion'] or '-'} -> {j['reason']}"
                 f" ({j['reason_how']})")
              + (f"; handoff pose max {pmax[0]:.3f} mm / {pmax[1]:.3f} deg over {len(poses)}" if pmax else ""))
        for c, msg in (j["failures"] if a.full else j["failures"][:4]):
            print(f"      [{c}] {msg[:200]}")
        if not a.full and len(j["failures"]) > 4:
            print(f"      ... {len(j['failures']) - 4} more (--full)")
        if "tf5_latency" in j["info"]:
            print(f"      TF5 latency: {j['info']['tf5_latency']}")
    # verdict (§5.6)
    scored_tids = [t.get("tid") for t in man.get("trials") or []]
    missing = [tid for tid in scored_tids if tid not in judged]
    failed = [tid for tid in scored_tids if tid in judged and not judged[tid]["pass"]]
    if R["invalid"]:
        status = "INVALID"
    elif failed and missing or missing and (R["kill_resume"].get("starts") or 0) >= MAX_STARTS:     # §7.3, P-192 NR1 a
        status = "NOT PASSED"
    elif missing:
        status = "INCOMPLETE"
    else:
        status = "PASS" if not failed else "NOT PASSED"
    blocks = {}
    for t in man.get("trials") or []:
        b = t.get("exp") if mode == "smoke" else FAULT_BLOCK.get(t.get("fault"), "?")
        x = blocks.setdefault(b, [0, 0, 0])
        x[0] += 1
        if t.get("tid") in judged:
            x[1] += 1
            x[2] += judged[t["tid"]]["pass"]
    print("blocks: " + "; ".join(f"{b} {v[2]}/{v[1]} pass ({v[0]} registered)" for b, v in blocks.items()))
    if "G4-1" in blocks and blocks["G4-1"][1]:
        n, k = blocks["G4-1"][1], blocks["G4-1"][1] - blocks["G4-1"][2]
        print(f"  G4-1 one-sided 95 % Clopper-Pearson upper bound on the per-tour failure rate: "
              f"{100 * clopper_pearson_upper(k, n):.1f} % ({k}/{n})")
    label = " (smoke run: never a G4 verdict, rev3 §5.6)" if mode != "scored" else ""
    print(f"re-judged status: {status}{label}; passes {sum(j['pass'] for j in judged.values())}/{len(judged)}"
          + (f"; missing {missing}" if missing else ""))
    # comparisons
    n_dis = 0
    if cmp_sources:
        print(f"criteria.py within-section order (read as text): {order_rule}"
              + (" (before RM-2 / patch 05: a first failing criterion that differs from this tool's only by the "
                 "within-section order is accepted and noted; its reason is checked by this tool's Appendix A rows)"
                 if order_rule == "list" else " (§5.x text order, as this tool: compared strictly)"))
    for name, theirs, detailed in cmp_sources:
        rows = compare(judged, theirs, detailed, order_rule)
        dis = [r for r in rows if not r["agree"]]
        n_dis += len(dis)
        print(f"comparison with {name}: {len(rows) - len(dis)} of {len(rows)} tours agree"
              + (" (pass, reason, first failing criterion, criterion-id set)" if detailed else " (pass, reason)"))
        for r in dis:
            print(f"  DISAGREE {r['tid']}: " + "; ".join(r["diffs"]))
        for r in rows:
            for n in r.get("notes", []):
                print(f"  note: {r['tid']}: {n}")
    if not cmp_sources:
        print("comparison with criteria.py: none given (--compare FILE from tools/g4_criteria_dump.py)")
    if n_dis:
        failures.append(f"{n_dis} disagreement(s) with criteria.py's output")
    print("not re-implemented: P4 carry-loss per-sample decisions, I1 witness decision, carry displacement / RCA "
          "trigger (report only), per-turn / per-handoff maxima, §3.4 list rules (except the P-211 (a) c1 hold "
          "scope), §7.6 bitwise re-run, R2 / jam_stop decisions against their raw values (§8)")
    # frozen paths and git
    git_missing = False
    if run_py_fp is not None and man.get("frozen_paths") != run_py_fp:
        msg = (f"manifest frozen_paths ({len(man.get('frozen_paths') or [])}) differ from {RUN_PY.as_posix()} "
               f"FROZEN_PATHS ({len(run_py_fp)}) read as text")
        if mode == "scored":
            failures.append("frozen-path list differs")
            print(f"INVALID: {msg}")
        else:
            print(f"frozen-path list: {msg} (smoke run: reported only)")
    if a.skip_git_check:
        print("git checks (inputs committed; frozen paths since the manifest commit): SKIPPED (--skip-git-check)")
    else:
        extra = [repo / D10_REJUDGE] if (default_folder and (repo / D10_REJUDGE).is_file()) else []
        paths = input_paths(repo, out, trials_file, man, extra)
        gi = git_inputs(repo, paths)
        if gi["error"]:
            git_missing = True
            print(f"git check of the inputs: cannot run: {gi['error']}")
        else:
            print(f"git check of the inputs at HEAD {gi['head'][:12]}: {len(paths)} files; not tracked "
                  f"{len(gi['not_tracked'])}; uncommitted or untracked {len(gi['dirty'])}")
            for x in (gi["not_tracked"] + gi["dirty"])[:20]:
                print(f"    {x}")
            if gi["not_tracked"] or gi["dirty"]:
                failures.append("inputs differ from the committed records")
            fz = frozen_path_check(repo, man)
            if fz["error"]:
                print(f"frozen-path check: cannot run: {fz['error']}")
            else:
                n_fz = len(fz["committed"]) + len(fz["uncommitted"])
                print(f"frozen-path check: manifest commit {fz['base'][:12]} vs HEAD {fz['head'][:12]}: "
                      f"{len(fz['committed'])} changed, {len(fz['uncommitted'])} uncommitted"
                      + (" (smoke run: reported only)" if mode != "scored" else ""))
                if n_fz and mode == "scored":
                    failures.append("frozen paths differ from the manifest commit")
    after = snapshot(out)
    changes = snapshot_changes(before, after)
    print(f"no-write check of {out}: " + ("OK, nothing changed" if not changes else f"FAILED, {len(changes)} change(s)"))
    for c in changes[:20]:
        print("  " + c)
    if changes:
        failures.append("the results folder changed during the run")
    rss = peak_rss_mb()
    print(f"wall {time.time() - t0:.1f} s" + (f"; peak RSS {rss:.0f} MB" if rss is not None else ""))
    code = EXIT_DIFF if failures else (EXIT_MISSING if git_missing else EXIT_SAME)
    if failures:
        print(f"G4 re-judge: FAIL ({'; '.join(failures)})")
    elif git_missing:
        print("G4 re-judge: INCOMPLETE (every other check passed; the git check could not run: rerun where git works, "
              "or with --skip-git-check and say it was skipped)")
    else:
        print(f"G4 re-judge: OK (status {status}{label})")
    print(f"exit {code}")
    return code


if __name__ == "__main__":
    sys.exit(main())
