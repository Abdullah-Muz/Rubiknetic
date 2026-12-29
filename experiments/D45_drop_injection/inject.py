"""D45 development wrapper for the A7d drop-injection test set (UNSCORED tooling; PROPOSAL, NOT RUN).

Implements the wrapper that experiments/D45_drop_injection/DESIGN.md §2 ("Development wrapper (inject.py, PROPOSAL)")
describes, with the ground truth of §3 and the seed rules of §6. Nothing has been run with it. Running it needs the
user's approval (DESIGN §9 items 1, 2, and 3 for class B-E_z). All results it would produce are UNSCORED development
evidence (P-193 (b)).

What it does (one trial per process):
- Calls the existing executors UNCHANGED: `seq_tour.run` (experiments/D28_g4_planner/seq_tour.py, module settings set
  exactly as its command line sets them) or `handoff.run` (experiments/D26_handoff_pilot/handoff.py). It sets only the
  fault options and module constants that the executors already expose (DESIGN §2, wrapper rule):
    AD   A/D, TF5 at an E_z b_receive (seq_tour FAULT="TF5", FAULT_OP=I, stop_after=k)                      stage 0/1
    E    clean E_z receive, the specificity set (seq_tour, no fault, stop_after=k)                           stage 1
    F    D26 F5 clear drop, A from -x (handoff fault "F5", RETURN=False)                                     stage 1
    B1   B weak grip 10 N, A from -x (handoff fault "F3", RETURN=False)                                      stage 2
    C0   B axial grasp short by s, A from -x (handoff fault "F2", F2_SHORT_M=s, RETURN=False)                stage 0
    B2   B weak grip 10 N at an E_z receive: one model-parameter write, set_grip(B, 10 N), before the first
         step of phase P1_k (DESIGN §2 class B row; approval item 3; PROPOSAL)                                stage 2
    APRIME, C_EZ   NotImplementedError: both need a new fault branch inside seq_tour's b_receive (controller path,
         DESIGN §2 and §9 item 5); a wrapper cannot reach that closure.
- Installs D41's two hooks (experiments/D41_rca_replay/replay.py): `Handoff.__init__` capture (a reference only) and
  `TwoArm.ctrl_step` replaced by `for _ in range(n): before(); ORIGINAL(self, 1); after()`. after() is read-only: it
  reads mjData/mjModel fields and calls mj_contactForce into the wrapper's own buffer; it never writes mjData, ctrl,
  the model or any controller attribute and draws no random number. Inside the audit window (from the first step of
  H1_k to the end of handoff k, or to the end of the trial for D26 singles and after a SAFE_STOP) it logs one row per
  monitor sample (200 Hz, the same steps the monitor samples): A's gripper actuator force, ctrl and driver angle, B's
  likewise, per pad (A0, A1, B0, B1) the normal force on the cube (Handoff.tip_forces' definition) and the world
  tangential force vector on the cube, the core pose in A's and B's gripper frames, the core position, and B's gripper
  actuator force range. before() only raises StopTrial for --prefix-check and, for B2 only, applies the one write.
- Seed guard (DESIGN §6): seq_tour seeds 28100-28150 and 29875-29899; D26 singles 29810-29849; always refused:
  28151-28199 (round-2 pilot, P-196) and 33000+ (G4 scored blocks).
- Ground truth (DESIGN §3; audit only, never a controller input) and detector scoring: label_release,
  a7d_offline (V0 and C2c recomputed from the monitor's own samples), detector_outcome.
- Prefix bit-identity (DESIGN §8): --prefix-check ID runs the clean twin to the first step of P1_k and compares the
  trace and monitor signals bitwise with the reference record; after a fault trial of a D10 twin (A03-A05) or of A06,
  the trial's prefix up to H4_k is compared the same way.

Usage (WSL, repository root): see README.md "inject.py". --dry-run validates and prints a trial without importing the
executors (no MuJoCo).
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import traceback
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
D28 = REPO / "experiments" / "D28_g4_planner"
D26 = REPO / "experiments" / "D26_handoff_pilot"
E9_RUN = REPO / "experiments" / "E9_scored_g4" / "run.py"
PILOT_REC = REPO / "experiments" / "E9_scored_g4" / "pilot_d10" / "run" / "results" / "D10"
TRIALS_FILE = HERE / "trials_proposed.json"
OUT_DEFAULT = HERE / "runs"                          # git-ignored (repository .gitignore: runs/)
STATUS = "UNSCORED development tooling (D45 inject.py); PROPOSAL, not approved to run"

# ---- seeds (DESIGN §6) -----------------------------------------------------------------------------------------------
RESERVED_R2 = (28151, 28199)                          # round-2 pilot of record (P-196): never used here
SCORED_MIN = 33000                                    # G4 scored blocks
SEQ_SEEDS = ((28100, 28150), (29875, 29899))          # seq_tour development seeds with repository records
D26_SEEDS = ((29810, 29849),)                         # D26 single-handoff development seeds (DESIGN §6 table)
HOLDS = ("c1", "straddle")
# P-290: since P-289 seq_tour.py aims its receives and asks B's fingers before a stop. Stage 0 flies with both off, i.e. with
# the program its plans, references and readings were written for: aiming would turn arm A before the fault, so no trial could
# equal its old record. The rule with the fingers is read from the same records (score_options.py, form (e)).
ROBOT_SWITCHES = {"AIM": False, "A7D_FINGERS": False}

# ---- ground truth (DESIGN §3) ----------------------------------------------------------------------------------------
SUPPORT_N = 0.5                                       # handoff.SUPPORT_N: a gripper supports when both tips exceed it
A_CONTACT_N = 0.5                                     # A's last contact: last time either A tip exceeds this
B_TIP_N = 0.2                                         # B tip "carrying" threshold of the drop / partial-load labels
MIN_INTERVAL_S = 0.1                                  # a condition "for >= 0.1 s": t[last] - t[first] >= 0.1 s
FALL_MM = 5.0                                         # dropped (clear): core falls more than this
SLIP_MM, SLIP_DEG = 1.0, 2.0                          # slip in B vs held
HD_LATENCY_S = 0.2                                    # HD §6.4: flag within 0.2 s
POSITIVE = ("dropped", "partial_load")                # labels a detector must catch (TP / FN)
NEGATIVE = ("held",)                                  # labels on which a firing detector is a false positive

# ---- A7d constants: copies of seq_tour.py (P-182, P-198) and signals.py dev3; equality is unit-tested ---------------
A7D_WIN_S, A7D_MIN_N = 0.15, 0.11
A7D_SLOPE_N_S, A7D_HORIZON_S = 2.5, 0.6
SEP_AP_MM, SEP_AP_VERT_MM, PADA_Z_VERT = 57.0, 58.5, 0.7

# ---- injection classes (DESIGN §2 table) -----------------------------------------------------------------------------
CLASSES = {
    "AD": {"executor": "seq_tour", "fault": "TF5", "stage": 0, "status": "implemented (executor unchanged)",
           "what": "A/D: TF5 at an E_z b_receive (A's ramped release after H1, before B closes)"},
    "E": {"executor": "seq_tour", "fault": None, "stage": 1, "status": "implemented (executor unchanged)",
          "what": "clean E_z receive (held-out specificity)"},
    "F": {"executor": "handoff", "fault": "F5", "stage": 1, "status": "implemented (executor unchanged)",
          "what": "D26 F5 clear drop, A from -x, k = 1 (RETURN = False)"},
    "B1": {"executor": "handoff", "fault": "F3", "stage": 2, "status": "implemented (executor unchanged)",
           "what": "B grip setting 10 N, A from -x, k = 1 (D26 F3, RETURN = False)"},
    "C0": {"executor": "handoff", "fault": "F2", "stage": 0, "status": "implemented (executor unchanged)",
           "what": "B axial grasp target short by s, A from -x, k = 1 (D26 F2, F2_SHORT_M = s, RETURN = False)"},
    "B2": {"executor": "seq_tour", "fault": None, "stage": 2,
           "status": "implemented as a PROPOSAL dev hook (one model-parameter write; DESIGN §9 item 3)",
           "what": "B grip setting 10 N at an E_z receive: set_grip(B, 10 N) before the first step of P1_k"},
    "APRIME": {"executor": "seq_tour", "fault": None, "stage": None, "status": "NOT IMPLEMENTED",
               "what": "A': E_z clear fall, A's release after P1 (needs a new branch in seq_tour b_receive)"},
    "C_EZ": {"executor": "seq_tour", "fault": None, "stage": None, "status": "NOT IMPLEMENTED",
             "what": "C at E_z: B's axial target short (tgt is computed inside the b_receive closure)"},
}
NOT_IMPLEMENTED = {
    "APRIME": "class A' (E_z clear fall: A releases after P1, B still at its pre-grasp) needs a new fault branch "
              "inside seq_tour's b_receive closure (controller path). DESIGN.md §2 (table row A', wrapper rule) and "
              "§9 item 5: a PROPOSAL that needs approval, a bit-identical clean regression and a pilot. Not "
              "implemented in inject.py; seq_tour.py is a frozen path (E9 run.py FROZEN_PATHS).",
    "C_EZ": "class C at E_z (B's axial grasp target short at an E_z receive) needs a new TF fault branch inside "
            "seq_tour's b_receive (tgt is computed in the closure). DESIGN.md §2 (table row C, wrapper rule) and "
            "§9 item 5: a PROPOSAL that needs approval, a bit-identical clean regression and a pilot; the "
            "per-step p_d rewrite hook is not recommended by DESIGN. Not implemented in inject.py.",
    "TURN_GUARD": "TF5 at an op with no turn before it (the k = 1 E_z receives) needs lifting P-181's guard "
                  "(DESIGN.md §9 item 5, a separate user decision). Not implemented: seq_tour asserts the guard.",
}
B2_GRIP_N = 10.0                                      # G2 minimum (D26 F3_GRIP_N)
C0_MAX_SHORT_MM = 14.0                                # c1 insertion (handoff.HOLDS["c1"] = 0.014 m)

# bitwise references for prefix checks: (seed, hold, plan relative to D28) -> (trace npz, signals npz)
PREFIX_REFS = {
    **{(s, h, f"results/compiled/pilot_d10/seq_5{s}.json"):
       (PILOT_REC / f"s{s}.trace.npz", PILOT_REC / f"s{s}.signals.npz")
       for s, h in ((28145, "c1"), (28146, "straddle"), (28147, "c1"), (28148, "straddle"), (28149, "c1"),
                    (28150, "straddle"))},
    (29899, "c1", "results/compiled/d22_tour.json"):
        (D28 / "seq_dev" / "p184" / "regress" / "trace_29899_c1.npz",
         D28 / "seq_dev" / "p184" / "regress" / "signals_29899_c1.npz"),
}


class Refusal(Exception):
    """A trial the wrapper refuses to run (exit 2; nothing is simulated)."""


class StopTrial(BaseException):
    """Raised by the before-hook (--prefix-check only) BEFORE a step: no `except Exception` in the executor catches it."""


# ======================================================================================================================
# Pure helpers (no MuJoCo): seeds, trial specs, plan checks, frozen paths
# ======================================================================================================================
def seed_refusal(executor: str, seed) -> str | None:
    """Why `seed` may not be used with `executor` (None = allowed)."""
    if isinstance(seed, bool) or not isinstance(seed, (int, np.integer)):
        return f"seed {seed!r} is not an integer"
    seed = int(seed)
    if RESERVED_R2[0] <= seed <= RESERVED_R2[1]:
        return f"seed {seed} is reserved for the round-2 pilot (28151-28199, P-196)"
    if seed >= SCORED_MIN:
        return f"seed {seed} is in the G4 scored blocks (33000+)"
    pools = {"seq_tour": SEQ_SEEDS, "handoff": D26_SEEDS}.get(executor)
    if pools is None:
        return f"unknown executor {executor!r}"
    if not any(lo <= seed <= hi for lo, hi in pools):
        return f"seed {seed} is not a D45 development seed for {executor} (allowed: {pools})"
    return None


def class_of_trial_id(tid: str) -> str:
    for pat, c in ((r"A\d\d", "AD"), (r"E\d\d", "E"), (r"B1-\d\d", "B1"), (r"B2-\d\d", "B2"),
                   (r"C0-\d+-\d+", "C0"), (r"F-\d\d", "F")):
        if re.fullmatch(pat, tid):
            return c
    raise Refusal(f"trial id {tid!r} matches no D45 class")


def load_trials(path: Path = TRIALS_FILE) -> dict:
    return {t["id"]: t for t in json.loads(Path(path).read_text(encoding="utf-8"))}


def _phase_names(cls: str, k: int | None) -> dict:
    """Phase names the hooks and labels use. seq_tour: H1_k ... H6_k (a retry's phases get a '#n' suffix);
    D26 singles: H1 ... H6 (a failed attempt's phases are renamed '<name>_try1')."""
    if CLASSES[cls]["executor"] == "seq_tour":
        return {"window_start": f"H1_{k}", "release": f"H4_{k}", "h3": rf"H3_{k}(#\d+)?", "handoff_end": f"H6_{k}",
                "p1": f"P1_{k}"}
    return {"window_start": "H1", "release": "H4", "h3": r"H3", "handoff_end": None, "p1": None}


def make_spec(cls: str, seed, hold: str, plan: str | None = None, op: int | None = None, k: int | None = None,
              short_mm: float | None = None, tid: str | None = None, stage: int | None = None) -> dict:
    """The wrapper's trial specification. Raises NotImplementedError for APRIME / C_EZ, Refusal for bad arguments."""
    if cls not in CLASSES:
        raise Refusal(f"unknown class {cls!r} (known: {sorted(CLASSES)})")
    if cls in NOT_IMPLEMENTED:
        raise NotImplementedError(NOT_IMPLEMENTED[cls])
    c = CLASSES[cls]
    if hold not in HOLDS:
        raise Refusal(f"hold {hold!r} not in {HOLDS}")
    spec = {"id": tid or f"adhoc_{cls}_{seed}", "class": cls, "what": c["what"], "executor": c["executor"],
            "stage": c["stage"] if stage is None else stage, "seed": seed, "hold": hold, "fault": c["fault"],
            "fault_op": None, "plan": None, "k": None, "stop_after": None, "module_constants": {}, "hook": None,
            "status": STATUS}
    if c["executor"] == "seq_tour":
        if plan is None or k is None:
            raise Refusal(f"class {cls} needs --plan and --k (and --op for AD)")
        if cls == "AD" and op is None:
            raise Refusal("class AD needs --op (the E_z b_receive's index in the plan's ops)")
        spec.update({"plan": plan, "k": int(k), "stop_after": int(k), "fault_op": None if cls != "AD" else int(op),
                     "op": None if op is None else int(op)})
        if cls == "B2":
            spec["hook"] = {"kind": "set_grip", "actuator": "B_gripper", "grip_B_N": B2_GRIP_N,
                            "at_phase": f"P1_{int(k)}", "when": "before the first step of the phase",
                            "status": "PROPOSAL (DESIGN §9 item 3)"}
    else:
        if plan is not None or op is not None or k is not None:
            raise Refusal(f"class {cls} runs a D26 single handoff (k = 1): --plan/--op/--k do not apply")
        spec.update({"k": 1, "module_constants": {"RETURN": False}})
        if cls == "C0":
            if short_mm is None:
                raise Refusal("class C0 needs --short-mm s (B's axial grasp shortfall, mm)")
            if not 0.0 < float(short_mm) < C0_MAX_SHORT_MM:
                raise Refusal(f"--short-mm {short_mm} outside (0, {C0_MAX_SHORT_MM}) mm (c1 insertion 14 mm)")
            spec["module_constants"]["F2_SHORT_M"] = float(short_mm) / 1000.0
        elif short_mm is not None:
            raise Refusal(f"--short-mm applies to class C0 only, not {cls}")
    spec["phases"] = _phase_names(cls, spec["k"])
    return spec


def spec_from_trial(entry: dict) -> dict:
    """Spec from a trials_proposed.json entry; the entry's arguments must agree with its class."""
    cls = class_of_trial_id(entry["id"])
    a = entry["args"]
    want = CLASSES[cls]["fault"]
    if a.get("fault") != want:
        raise Refusal(f"{entry['id']}: fault {a.get('fault')!r} but class {cls} uses {want!r}")
    if cls == "B2" and (a.get("hook") or {}).get("grip_B_N") != B2_GRIP_N:
        raise Refusal(f"{entry['id']}: B2 entry without the 10 N hook")
    if CLASSES[cls]["executor"] == "seq_tour":
        k = a["stop_after"]
        return make_spec(cls, a["seed"], a["hold"], plan=a["plan"], op=a.get("fault_op"), k=k, tid=entry["id"],
                         stage=entry["stage"])
    short = a.get("F2_SHORT_M")
    return make_spec(cls, a["seed"], a["hold"], short_mm=None if short is None else short * 1000.0, tid=entry["id"],
                     stage=entry["stage"])


def handoff_ops(ops: list) -> list[int]:
    """Indices of the handoff ops (b_receive / a_receive) in plan order: handoff k is handoff_ops(ops)[k - 1]."""
    return [i for i, o in enumerate(ops) if o["op"] in ("b_receive", "a_receive")]


def is_ez_receive(o: dict) -> bool:
    """E_z receive: A grasps from above (A_gid ':n+z:') and B's pads are on the top and bottom faces (pad axis z)."""
    return o.get("op") == "b_receive" and o.get("pad_axis") == "z" and ":n+z:" in str(o.get("A_gid", ""))


def plan_problems(plan: dict, spec: dict) -> list[str]:
    """Static checks of a seq_tour trial against its compiled plan (plan JSON only)."""
    ops = plan.get("ops") or []
    if plan.get("fail") is not None or not ops:
        return [f"compiled plan failed or empty ({plan.get('fail')})"]
    k, op = spec["k"], spec.get("op")
    hs = handoff_ops(ops)
    if not 1 <= k <= len(hs):
        return [f"k = {k} but the plan has {len(hs)} handoffs"]
    i_k = hs[k - 1]
    probs = []
    if op is not None and op != i_k:
        probs.append(f"op {op} is not handoff k = {k} (that is op {i_k})")
    if spec["stop_after"] != k:
        probs.append(f"stop_after {spec['stop_after']} != k {k}")
    if not is_ez_receive(ops[i_k]):
        probs.append(f"op {i_k} is not an E_z b_receive ({ops[i_k].get('op')}, pad axis {ops[i_k].get('pad_axis')}, "
                     f"A_gid {ops[i_k].get('A_gid')})")
    if spec["fault"] is not None and not any(o["op"] == "turn" for o in ops[:i_k]):
        probs.append("P-181 guard: no turn before the fault op. " + NOT_IMPLEMENTED["TURN_GUARD"])
    return probs


def sha256_file(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def frozen_paths(run_py: Path = E9_RUN) -> list[str]:
    """E9 run.py's FROZEN_PATHS, read with ast (run.py is not imported)."""
    tree = ast.parse(Path(run_py).read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "FROZEN_PATHS" for t in node.targets):
            return list(ast.literal_eval(node.value))
    raise RuntimeError("FROZEN_PATHS not found in " + str(run_py))


def under_frozen(rel: str, frozen: list[str]) -> bool:
    rel = rel.replace("\\", "/")
    return any(rel == f or rel.startswith(f.rstrip("/") + "/") for f in frozen)


def git_read(*args: str) -> str:
    """Read-only git (--no-optional-locks: the index is never refreshed)."""
    cmd = ["git", "--no-optional-locks", "-c", "core.filemode=false", "-c", "safe.directory=*", "-C", str(REPO), *args]
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.rstrip("\n")


def frozen_status() -> list[str]:
    return [x for x in git_read("status", "--porcelain", "--", *frozen_paths()).splitlines() if x.strip()]


def validate(spec: dict, plan_root: Path, allowed_stages: set) -> tuple[list[str], dict]:
    """All refusal reasons for a spec, and the resolved plan info (path, SHA-256)."""
    probs, info = [], {}
    r = seed_refusal(spec["executor"], spec["seed"])
    if r:
        probs.append(r)
    st = spec["stage"]
    if st is None or (st != 0 and st not in allowed_stages):
        probs.append(f"stage {st} trial: only stage 0 runs by default; pass --allow-stage {st} once the user has "
                     f"approved that stage (DESIGN §8, §9)")
    if spec["class"] == "B2" and 2 not in allowed_stages:
        probs.append("class B2 uses the PROPOSAL dev hook (DESIGN §9 item 3): needs --allow-stage 2")
    if spec["executor"] == "seq_tour":
        p = Path(plan_root) / spec["plan"]
        info["plan_path"] = str(p)
        if not p.is_file():
            probs.append(f"plan not found: {p} (batch plans are git-ignored; use --plan-root to point at a tree that "
                         f"has them)")
        else:
            info["plan_sha256"] = sha256_file(p)
            probs += plan_problems(json.loads(p.read_text(encoding="utf-8")), spec)
    return probs, info


# ======================================================================================================================
# Pure helpers (no MuJoCo): ground truth, offline A7d, detector outcome, bitwise prefix
# ======================================================================================================================
def runs(mask, t, min_dur: float) -> list[tuple[int, int]]:
    """Maximal runs (first, last index) of True in mask whose span t[last] - t[first] >= min_dur (1e-9 slack)."""
    mask = np.asarray(mask, bool)
    out, i, n = [], 0, len(mask)
    while i < n:
        if mask[i]:
            j = i
            while j + 1 < n and mask[j + 1]:
                j += 1
            if t[j] - t[i] >= min_dur - 1e-9:
                out.append((i, j))
            i = j + 1
        else:
            i += 1
    return out


def rot_angle_deg(R_ref, R) -> np.ndarray:
    """Angle (deg) of R_ref^T R for each R (n, 3, 3)."""
    M = np.einsum("ji,njk->nik", np.asarray(R_ref, float), np.asarray(R, float))
    return np.degrees(np.arccos(np.clip((np.trace(M, axis1=1, axis2=2) - 1.0) / 2.0, -1.0, 1.0)))


def label_release(t, tips, core_z, core_p_B, core_R_B, t_start: float, t_end: float | None = None,
                  t_ref: float | None = None) -> dict:
    """DESIGN §3 outcome label of one release (audit truth only).

    t (n,) s; tips (n, 4) normal force of pads A0, A1, B0, B1 on the cube (N); core_z (n,) world core height (m);
    core_p_B (n, 3) core position in B's gripper frame (m); core_R_B (n, 3, 3) core rotation in B's gripper frame.
    Window [t_start, t_end] = [H4_k start, end of the handoff or of the SAFE_STOP settle]. t_ref = end of H3_k (slip
    reference; default: the first sample after A's last contact).

    Labels (the earliest qualifying interval after A's last contact decides between 1 and 2):
      dropped       no support and both B tips < 0.2 N for >= 0.1 s, the core falling > 5 mm from the interval start;
                    t_loss = interval start; sub_label "B-closed loss" if B supported after t_Alc before it
      partial_load  no support but a B tip >= 0.2 N for >= 0.1 s; t_loss = t_rest = interval start; sub_label
                    "rests then falls" (a later dropped interval; t_fall), "rests then held by B", "rests" (still
                    resting at the end) or "rests, end state other"
      slip_in_B     B supports at every sample after t_Alc; core shift > 1 mm or rotation > 2 deg in B's frame vs t_ref
      held          as slip_in_B with shift < 1 mm and rotation < 2 deg
      unclassified  none of these (reason given)
    """
    t = np.asarray(t, float)
    tips = np.asarray(tips, float).reshape(-1, 4)
    core_z = np.asarray(core_z, float)
    core_p_B = np.asarray(core_p_B, float).reshape(-1, 3)
    core_R_B = np.asarray(core_R_B, float).reshape(-1, 3, 3)
    if not (len(t) == len(tips) == len(core_z) == len(core_p_B) == len(core_R_B)):
        raise ValueError("label_release: arrays of different lengths")
    t_end = float(t[-1]) if (t_end is None and len(t)) else t_end
    w = np.flatnonzero((t >= t_start - 1e-12) & (t <= (t_end if t_end is not None else np.inf) + 1e-12))
    out = {"t_start": float(t_start), "t_end": None if t_end is None else float(t_end), "label": "unclassified",
           "sub_label": None, "t_Alc": None, "first_unsupported_t": None, "t_loss": None, "t_fall": None}
    if w.size == 0:
        out["reason"] = "no samples in the window"
        return out
    tw, fw, zw = t[w], tips[w], core_z[w]
    fA, fB = fw[:, :2], fw[:, 2:]
    suppA, suppB = (fA > SUPPORT_N).all(axis=1), (fB > SUPPORT_N).all(axis=1)
    nsup = suppA.astype(int) + suppB.astype(int)
    a_any = (fA > A_CONTACT_N).any(axis=1)
    a_contact = bool(a_any.any())
    i_alc = int(np.flatnonzero(a_any)[-1]) if a_contact else -1
    out["A_contact_in_window"] = a_contact
    out["t_Alc"] = float(tw[i_alc]) if a_contact else float(tw[0])
    fu = np.flatnonzero(nsup == 0)
    out["first_unsupported_t"] = float(tw[fu[0]]) if fu.size else None
    out["support_count_min"] = int(nsup.min())
    out["core_drop_mm_max"] = float((zw[0] - zw.min()) * 1e3)
    out["core_drop_mm_end"] = float((zw[0] - zw[-1]) * 1e3)
    out["B_tips_end_N"] = [float(x) for x in fB[-1]]
    post = np.arange(i_alc + 1, len(tw))
    out["n_post_samples"] = int(post.size)
    out["unsupported_samples_after_Alc"] = int((nsup[post] == 0).sum()) if post.size else 0
    if post.size == 0:
        out["reason"] = "the window ends at A's last contact"
        return out
    tp, fBp, suppBp, zp = tw[post], fB[post], suppB[post], zw[post]
    # B-frame shift / rotation against the reference (reported for every label; judged for slip / held)
    gi = w[post]
    if t_ref is not None and np.any(t <= t_ref + 1e-12):
        i_ref = int(np.flatnonzero(t <= t_ref + 1e-12)[-1])
    else:
        i_ref = int(gi[0])
    out["t_ref"] = float(t[i_ref])
    shift = np.linalg.norm(core_p_B[gi] - core_p_B[i_ref], axis=1) * 1e3
    rot = rot_angle_deg(core_R_B[i_ref], core_R_B[gi])
    out["B_shift_mm_max"], out["B_rot_deg_max"] = float(shift.max()), float(rot.max())
    clear = ~suppBp & (fBp < B_TIP_N).all(axis=1)
    rest = ~suppBp & (fBp >= B_TIP_N).any(axis=1)

    def fall_mm(i):
        return float((zp[i] - zp[i:].min()) * 1e3)

    drop_runs = [(i, j) for i, j in runs(clear, tp, MIN_INTERVAL_S) if fall_mm(i) > FALL_MM]
    rest_runs = runs(rest, tp, MIN_INTERVAL_S)
    i_drop = drop_runs[0][0] if drop_runs else None
    i_rest = rest_runs[0][0] if rest_runs else None
    if i_drop is not None and (i_rest is None or i_drop < i_rest):
        out.update({"label": "dropped", "t_loss": float(tp[i_drop]), "fall_mm": fall_mm(i_drop),
                    "sub_label": "B-closed loss" if suppBp[:i_drop].any() else "clear fall"})
    elif i_rest is not None:
        out.update({"label": "partial_load", "t_loss": float(tp[i_rest]), "t_rest": float(tp[i_rest])})
        later = [r for r in drop_runs if r[0] > i_rest]
        if later:
            out.update({"sub_label": "rests then falls", "t_fall": float(tp[later[0][0]])})
        elif suppBp[-1]:
            out["sub_label"] = "rests then held by B"
        elif rest[-1]:
            out["sub_label"] = "rests"
        else:
            out["sub_label"] = "rests, end state other"
    elif suppBp.all():
        slip = out["B_shift_mm_max"] > SLIP_MM or out["B_rot_deg_max"] > SLIP_DEG
        out["label"] = "slip_in_B" if slip else "held"
    else:
        out["reason"] = "B's support is interrupted without a >= 0.1 s drop or rest interval"
    return out


def a7d_window_decision(ts, fz):
    """Copy of seq_tour.a7d_window_decision (P-198 C2c; equality unit-tested): ("ok"|"drop"|"recheck", mean, slope)."""
    m = float(np.mean(fz))
    slope = float(np.polyfit(np.asarray(ts) - ts[0], fz, 1)[0]) if len(ts) >= 2 and ts[-1] > ts[0] else 0.0
    if m >= A7D_MIN_N:
        return "ok", m, slope
    if m < -A7D_MIN_N or slope > A7D_SLOPE_N_S:
        return "recheck", m, slope
    return "drop", m, slope


def a7d_offline(ts, fz_tared, apA, padA_z) -> dict:
    """V0 (P-182: first 0.15 s window mean >= 0.11 N, else drop) and C2c (P-198) recomputed from the release phase's
    monitor samples exactly as seq_tour's on_sample / a7d_finish do: the separation sample (first apA above 57.0 mm,
    58.5 mm when A's pad axis is vertical on the phase's first sample) opens the window; a window closes at the first
    sample at or after win_t0 + 0.15 s (that sample is not in it and does not start the next window); re-check
    windows until a decision or the 0.6 s fail-safe; unresolved at the end of the phase -> drop (fail-safe)."""
    ts = np.asarray(ts, float)
    fz = np.asarray(fz_tared, float)
    apA = np.asarray(apA, float)
    out = {"sep_mm": None, "t_sep": None, "V0": None, "C2c": None, "windows": []}
    if len(ts) == 0:
        return out
    sep = SEP_AP_VERT_MM if float(np.asarray(padA_z, float)[0]) > PADA_Z_VERT else SEP_AP_MM
    out["sep_mm"] = sep
    t_sep, win_t0, wt, wf = None, None, [], []
    for i in range(len(ts)):
        s_t = float(ts[i])
        if t_sep is None and apA[i] > sep:
            t_sep, win_t0, wt, wf = s_t, s_t, [], []
            out["t_sep"] = t_sep
        if t_sep is None:
            continue
        if s_t < win_t0 + A7D_WIN_S - 1e-9:
            wt.append(s_t)
            wf.append(float(fz[i]))
            continue
        dec, m, slope = a7d_window_decision(wt, wf)
        if out["V0"] is None:
            out["V0"] = {"decision": "ok" if m >= A7D_MIN_N else "drop", "t_decision": s_t, "mean_N": m,
                         "slope_N_s": slope}
        out["windows"].append({"t0": win_t0, "t1": s_t, "n": len(wf), "mean_N": m, "slope_N_s": slope,
                               "decision": dec})
        failsafe = False
        if dec == "recheck" and s_t >= t_sep + A7D_HORIZON_S - 1e-9:
            dec, failsafe = "drop", True
        if dec == "recheck":
            win_t0, wt, wf = s_t, [], []
            continue
        out["C2c"] = {"decision": dec, "t_decision": s_t, "mean_N": m, "slope_N_s": slope, "failsafe": failsafe,
                      "n_windows": len(out["windows"])}
        break
    if out["C2c"] is None and out["windows"]:
        last = out["windows"][-1]
        out["C2c"] = {"decision": "drop", "t_decision": last["t1"], "mean_N": last["mean_N"],
                      "slope_N_s": last["slope_N_s"], "failsafe": True, "n_windows": len(out["windows"])}
    return out


def detector_outcome(label: dict, fired: bool, t_decision: float | None) -> dict:
    """DESIGN §3 detector outcome: TP/FN on dropped or partial_load, FP/TN on held; other labels are not scored.
    Latency = decision time - t_Alc (negative when the decision precedes A's last contact; still a TP), also reported
    against the first unsupported time and t_loss."""
    lab = label.get("label")
    fired = bool(fired)
    if lab in POSITIVE:
        oc = "TP" if fired else "FN"
    elif lab in NEGATIVE:
        oc = "FP" if fired else "TN"
    else:
        oc = "not scored"
    r = {"fired": fired, "t_decision": t_decision, "outcome": oc}
    if fired and t_decision is not None:
        for key, ref in (("latency_s", "t_Alc"), ("latency_vs_first_unsupported_s", "first_unsupported_t"),
                         ("latency_vs_t_loss_s", "t_loss")):
            r[key] = None if label.get(ref) is None else float(t_decision - label[ref])
        r["within_HD_0p2s"] = None if r["latency_s"] is None else bool(r["latency_s"] <= HD_LATENCY_S + 1e-12)
    return r


def _bits(a) -> np.ndarray:
    return np.ascontiguousarray(a, dtype=np.float64).view(np.uint64)


def _bits_equal(a, b) -> bool:
    a, b = np.asarray(a), np.asarray(b)
    return a.shape == b.shape and bool((_bits(a) == _bits(b)).all())


def prefix_bitwise(tr, tr_phases, sig: dict, ref_tr, ref_phases, ref_sig: dict, cut_phase: str) -> dict:
    """Bitwise (float64 bit patterns) prefix comparison of a run with a reference record, up to the first step of
    `cut_phase` (D41 method). Trace rows before the first row of cut_phase are compared; every signal phase whose first
    sample precedes cut_phase's first sample is compared whole, plus the tare. If the run has no row / sample of
    cut_phase (stopped before it), the whole run is compared as a prefix of the reference."""
    tr = np.asarray(tr, dtype=np.float64)
    ref_tr = np.asarray(ref_tr, dtype=np.float64)
    tr_phases, ref_phases = [str(x) for x in tr_phases], [str(x) for x in ref_phases]
    out = {"precision": "bitwise (float64 bit patterns)", "cut_phase": cut_phase, "first_mismatch": None}
    r_cut = len(tr)
    if cut_phase in tr_phases and len(tr):
        rows = np.flatnonzero(tr[:, 1] == tr_phases.index(cut_phase))
        if rows.size:
            r_cut = int(rows[0])
    out["trace_rows_compared"] = r_cut
    first = None
    if r_cut > len(ref_tr):
        first = {"what": "trace", "reason": f"reference has {len(ref_tr)} rows, run prefix {r_cut}"}
    elif r_cut:
        a, b = tr[:r_cut], ref_tr[:r_cut]
        if a.shape[1] != b.shape[1]:
            first = {"what": "trace", "reason": f"columns {a.shape[1]} vs {b.shape[1]}"}
        else:
            bad = np.flatnonzero((_bits(a) != _bits(b)).any(axis=1))
            if bad.size:
                first = {"what": "trace", "row": int(bad[0]), "t_run": float(a[bad[0], 0]),
                         "t_ref": float(b[bad[0], 0])}
        used = sorted({int(x) for x in tr[:r_cut, 1]})
        wrong = [i for i in used if i >= len(ref_phases) or i >= len(tr_phases) or tr_phases[i] != ref_phases[i]]
        if wrong and first is None:
            first = {"what": "phase names", "indices": wrong}
    out["trace_identical"] = first is None
    t_cut = None
    if f"{cut_phase}|t" in sig and len(sig[f"{cut_phase}|t"]):
        t_cut = float(np.asarray(sig[f"{cut_phase}|t"])[0])
    n_keys, sfirst = 0, None
    for key, v in sig.items():
        v = np.asarray(v)
        if key == "tare":
            ok = key in ref_sig and _bits_equal(v, ref_sig[key])
        else:
            if "|" not in key:
                continue
            ph = key.split("|")[0]
            tkey = f"{ph}|t"
            if t_cut is not None:
                if tkey not in sig or not len(sig[tkey]) or float(np.asarray(sig[tkey])[0]) >= t_cut:
                    continue
                ok = key in ref_sig and _bits_equal(v, ref_sig[key])
            else:
                r = np.asarray(ref_sig[key]) if key in ref_sig else None
                ok = r is not None and len(v) <= len(r) and _bits_equal(v, r[:len(v)])
        n_keys += 1
        if not ok and sfirst is None:
            sfirst = {"what": "signals", "key": key}
    out["signal_keys_compared"] = n_keys
    out["signals_identical"] = sfirst is None and n_keys > 0
    out["first_mismatch"] = first or sfirst
    out["identical"] = bool(out["trace_identical"] and out["signals_identical"] and r_cut > 0)
    return out


# ======================================================================================================================
# Runtime (MuJoCo; imported lazily, never by --dry-run, --list or the unit tests)
# ======================================================================================================================
ROW_COLS = [("t", 1), ("mon_k", 1), ("phase_idx", 1),
            ("qgA", 1), ("ctrl_gA", 1), ("actf_gA", 1), ("apA_mm", 1),
            ("qgB", 1), ("ctrl_gB", 1), ("actf_gB", 1), ("apB_mm", 1),
            ("tip_fn", 4), ("tip_ft_world", 12), ("core_world", 3),
            ("core_p_A", 3), ("core_R_A", 9), ("core_p_B", 3), ("core_R_B", 9), ("forcerange_gB", 2)]


def col_slices() -> dict:
    out, i = {}, 0
    for nm, wdt in ROW_COLS:
        out[nm] = (i, i + wdt)
        i += wdt
    return out


class Audit:
    """D41-pattern recorder. before(): StopTrial (--prefix-check) and the B2 write; after(): read-only rows."""

    def __init__(self, spec: dict, stop_before_phase: str | None = None):
        self.spec = spec
        ph = spec["phases"]
        self.win_start, self.hand_end = ph["window_start"], ph["handoff_end"]
        self.stop_before_phase = stop_before_phase
        self.hook = spec.get("hook")
        self.hook_log = None
        self.h = self.arm = None
        self.TA = self.LY = None
        self.active = self.closed = self.seen_end = False
        self.rows: list[np.ndarray] = []
        self.phase_names: list[str] = []
        self.n_ctrl_steps = 0
        self.last_mon_k = None
        self.overrides: list[str] = []
        self.ready = False
        self.window_t0 = self.window_t1 = None
        self.t_audit_wall = 0.0

    def before(self, arm) -> None:
        h = self.h
        ph = h.phase if h is not None else "pre"
        if self.stop_before_phase is not None and ph == self.stop_before_phase:
            raise StopTrial(f"first step of phase {ph} at t={float(arm.d.time):.4f}")
        if self.hook is not None and self.hook_log is None and ph == self.hook["at_phase"]:
            self.apply_hook(arm, ph)
        if not self.active and not self.closed and h is not None and h.mon is not None and ph == self.win_start:
            self.active, self.window_t0 = True, float(arm.d.time)
        if self.active and self.hand_end is not None:
            if ph == self.hand_end:
                self.seen_end = True
            elif self.seen_end:                           # first step after H6_k: the handoff is over
                self.active, self.closed, self.window_t1 = False, True, float(arm.d.time)

    def apply_hook(self, arm, ph) -> None:
        """B2 only (PROPOSAL, DESIGN §9 item 3): B's grip-force setting, a model parameter (actuator force range), as
        D26 F3 writes it; before the first step of P1_k (B open, unloaded). No state is written."""
        m, gB = arm.m, arm.gB
        before = [float(x) for x in m.actuator_forcerange[gB]]
        self.TA.TU.set_grip(m, self.LY.calib(), "B_gripper", float(self.hook["grip_B_N"]))
        self.hook_log = {"t": float(arm.d.time), "phase": ph, "grip_B_N": float(self.hook["grip_B_N"]),
                         "forcerange_before": before, "forcerange_after": [float(x) for x in m.actuator_forcerange[gB]]}

    def after(self, arm) -> None:
        self.n_ctrl_steps += 1
        if not self.active:
            return
        mon = self.h.mon
        if mon.k % mon.every != 0 or mon.k == self.last_mon_k:   # log exactly the steps the monitor samples
            return
        self.last_mon_k = mon.k
        w = time.perf_counter()
        if not self.ready:
            self.setup(arm)
        self.record(arm)
        self.t_audit_wall += time.perf_counter() - w

    def setup(self, arm) -> None:
        import mujoco
        self.mj = mujoco
        h = self.h
        self.pads = list(h.tipsA) + list(h.tipsB)
        self.pad_idx = {g: j for j, g in enumerate(self.pads)}
        self.cub = set(int(x) for x in h.cub)
        self.f6 = np.zeros(6)                             # the audit's own buffer
        self.cal = dict(h.mon.cal)
        self.ready = True

    def _ap(self, d, qadr) -> float:
        c = self.cal
        th = float(d.qpos[qadr])
        return 1e3 * (c["calib_width_m"] + (th - c["theta_at_calib_width_rad"]) * c["d_opening_d_theta_m_per_rad"])

    def record(self, arm) -> None:
        m, d, h, mj = arm.m, arm.d, self.h, self.mj
        ph = h.phase
        if ph not in self.phase_names:
            self.phase_names.append(ph)
        fn, ft = np.zeros(4), np.zeros((4, 3))
        for i in range(d.ncon):                            # Handoff.tip_forces' selection, plus the tangential part
            c = d.contact[i]
            g1, g2 = int(c.geom1), int(c.geom2)
            if g1 in self.pad_idx and g2 in self.cub:
                j, sg = self.pad_idx[g1], 1.0
            elif g2 in self.pad_idx and g1 in self.cub:
                j, sg = self.pad_idx[g2], -1.0
            else:
                continue
            mj.mj_contactForce(m, d, i, self.f6)
            fr = np.array(c.frame).reshape(3, 3)
            F = sg * (fr.T @ self.f6[:3])                  # world force on the cube (D41 convention)
            fn[j] += self.f6[0]
            ft[j] += F - (F @ fr[0]) * fr[0]
        RA = d.xmat[arm.baseA].reshape(3, 3)
        RB = d.xmat[arm.bodyB].reshape(3, 3)
        Rc = d.xmat[arm.core].reshape(3, 3)
        pc = np.array(d.xpos[arm.core])
        row = [float(d.time), h.mon.k, self.phase_names.index(ph),
               float(d.qpos[h.qgA]), float(d.ctrl[arm.gA]), float(d.actuator_force[arm.gA]), self._ap(d, h.qgA),
               float(d.qpos[h.qgB]), float(d.ctrl[arm.gB]), float(d.actuator_force[arm.gB]), self._ap(d, h.qgB),
               *fn, *ft.ravel(), *pc,
               *(RA.T @ (pc - d.xpos[arm.baseA])), *(RA.T @ Rc).ravel(),
               *(RB.T @ (pc - d.xpos[arm.bodyB])), *(RB.T @ Rc).ravel(),
               *m.actuator_forcerange[arm.gB]]
        self.rows.append(np.array(row, dtype=np.float64))


def install_hooks(HO, TA, audit: Audit, LY) -> dict:
    """D41's two monkeypatches (this process only; no tracked file is modified)."""
    orig_init, orig_cs = HO.Handoff.__init__, TA.TwoArm.ctrl_step
    audit.TA, audit.LY = TA, LY

    def handoff_init_capture(self, arm, *a, **k):
        orig_init(self, arm, *a, **k)
        audit.h, audit.arm = self, arm                     # references only
        import inspect
        for c in type(arm).__mro__:
            if c is not TA.TwoArm and "ctrl_step" in vars(c):
                src = inspect.getsource(vars(c)["ctrl_step"])
                assert "super().ctrl_step(1)" in src, f"{c.__name__}.ctrl_step does not call super().ctrl_step(1)"
                audit.overrides.append(f"{c.__module__}.{c.__name__}.ctrl_step")

    def ctrl_step_audit(self, n: int = 1) -> None:
        for _ in range(n):
            audit.before(self)
            orig_cs(self, 1)
            audit.after(self)

    HO.Handoff.__init__ = handoff_init_capture
    TA.TwoArm.ctrl_step = ctrl_step_audit
    return {"Handoff.__init__": str(HO.__file__), "TwoArm.ctrl_step": str(TA.__file__)}


def _import(name: str, folder: Path):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))
    import importlib
    return importlib.import_module(name)


def _json_default(o):
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (set, tuple)):
        return list(o)
    return str(o)


def _mem_available_gb() -> float | None:
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) / 1024 ** 2
    except OSError:
        pass
    return None


def _peak_rss_mb() -> float | None:
    try:
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    except (ImportError, OSError):
        return None


def _load_npz(p: Path) -> dict:
    z = np.load(p, allow_pickle=False)
    return {k: z[k] for k in z.files}


def _rows_view(rows: np.ndarray, phase_names: list[str]) -> dict:
    cs = col_slices()
    g = {nm: rows[:, a:b] for nm, (a, b) in cs.items()}
    return {"t": g["t"][:, 0], "phase": [phase_names[int(i)] for i in g["phase_idx"][:, 0]],
            "tips": g["tip_fn"], "core_z": g["core_world"][:, 2], "core_p_B": g["core_p_B"],
            "core_R_B": g["core_R_B"].reshape(-1, 3, 3)}


def score_trial(spec: dict, rows: np.ndarray, phase_names: list[str], signals: dict, rec: dict) -> dict:
    """Labels and detector outcomes of one finished trial (audit rows + monitor signals + executor record)."""
    ph = spec["phases"]
    res = {"label": None, "detectors": {}, "a7d_offline": None, "online": {}}
    if rows.size == 0:
        res["label"] = {"label": "no_release", "reason": "no audit rows (window never opened)"}
        return res
    v = _rows_view(rows, phase_names)
    rel = [i for i, p in enumerate(v["phase"]) if p == ph["release"]]
    if not rel:
        res["label"] = {"label": "no_release", "reason": f"no {ph['release']} phase (A never released)"}
        return res
    t_start = float(v["t"][rel[0]])
    h3 = [i for i, p in enumerate(v["phase"]) if re.fullmatch(ph["h3"], p) and v["t"][i] < t_start]
    t_ref = float(v["t"][h3[-1]]) if h3 else None
    lab = label_release(v["t"], v["tips"], v["core_z"], v["core_p_B"], v["core_R_B"], t_start, None, t_ref)
    res["label"] = lab
    key = ph["release"]
    tare = np.asarray(signals.get("tare", np.full(3, np.nan)), float)
    if f"{key}|t" in signals and not np.isnan(tare).any():
        f = np.asarray(signals[f"{key}|f"], float)
        off = a7d_offline(signals[f"{key}|t"], f[:, 2] - tare[2], signals[f"{key}|apA"], signals[f"{key}|padA_z"])
        res["a7d_offline"] = off
        for name in ("V0", "C2c"):
            d_ = off[name]
            res["detectors"][f"{name}_offline"] = detector_outcome(
                lab, d_ is not None and d_["decision"] == "drop", None if d_ is None else d_["t_decision"])
    logs = rec.get("handoff_logs") or {}
    hl = logs.get(spec["k"]) or logs.get(str(spec["k"])) or {}
    for a in hl.get("A7d", []) or []:
        if a is None:
            continue
        nm = "watch_online" if a.get("mode") == "watch" else "C2c_online"
        res["online"][nm] = {k_: a.get(k_) for k_ in ("result", "t_decision", "t_sep", "mean_N", "slope_N_s",
                                                       "failsafe", "min_mean_N")}
        res["detectors"][nm] = detector_outcome(lab, a.get("result") == "drop", a.get("t_decision"))
    if "C2c_online" in res["online"] and res["a7d_offline"] is not None:
        on, off = res["online"]["C2c_online"], res["a7d_offline"]["C2c"]
        res["online_offline_C2c_agree"] = bool(
            (on.get("result") or None) == (None if off is None else off["decision"])
            and (off is None or on.get("t_decision") is None or abs(on["t_decision"] - off["t_decision"]) < 1e-9))
    return res


def stop_and_report(spec: dict, rec: dict, score: dict, prefix: dict | None, hooked_ok: bool) -> list[str]:
    """DESIGN §8 item 4 triggers (and integrity checks): any one means stop the series and report to the user."""
    flags = []
    if rec.get("harness_error"):
        flags.append("harness error")
    if rec.get("audit_violations"):
        flags.append("audit violations")
    if rec.get("numerical_failures"):
        flags.append("numerical failures")
    if not hooked_ok:
        flags.append("not every simulation step went through the audit hook")
    lab = (score.get("label") or {}).get("label")
    for nm, dct in score.get("detectors", {}).items():
        if nm.startswith("C2c") and dct["outcome"] == "FP":
            flags.append(f"C2c false positive ({nm})")
    if spec["class"] in ("B1", "B2") and lab not in ("held", None):
        flags.append(f"class B trial not held: {lab}")
    if prefix is not None and not prefix.get("identical"):
        flags.append("prefix differs from its reference record")
    if score.get("online_offline_C2c_agree") is False:
        flags.append("online C2c decision differs from its offline recomputation")
    return flags


def prefix_ref(spec: dict):
    return PREFIX_REFS.get((int(spec["seed"]), spec["hold"], spec.get("plan")))


def run_trial(spec: dict, out: Path, plan_info: dict, stop_before_phase: str | None = None) -> int:
    """Runs one trial in this process (MuJoCo). Returns the exit code (0 ok, 1 stop-and-report)."""
    audit = Audit(spec, stop_before_phase)
    t0 = time.perf_counter()
    rec, arrays, stop = {}, {}, None
    if spec["executor"] == "seq_tour":
        st = _import("seq_tour", D28)
        HO, TA, TR = st.HO, st.TA, st.TR
        hooks = install_hooks(HO, TA, audit, HO.LY)
        st.FAULT, st.FAULT_OP = spec["fault"], spec["fault_op"]        # as seq_tour.main sets them
        st.SCORED_SEEDS = frozenset()                                  # command-line guard (SEEDS_OK)
        st.REZERO, st.RECENTRE, st.FUSE = True, True, True             # main's defaults
        for name, val in ROBOT_SWITCHES.items():
            if not hasattr(st, name):
                raise Refusal(f"seq_tour.py has no switch {name}")
            setattr(st, name, val)
        stop_after = spec["stop_after"] if stop_before_phase is None else 10 ** 6
        try:
            rec = st.run(int(spec["seed"]), spec["hold"], plan_info["plan_path"], stop_after)
        except StopTrial as e:
            stop = str(e)
        except Exception as e:  # noqa: BLE001
            rec = {"seed": spec["seed"], "harness_error": f"{type(e).__name__}: {e}\n{traceback.format_exc()[-2500:]}"}
        finally:
            TR.MagnetSystem.uninstall()
        if stop is None:
            arrays = st.split_arrays(rec)
            rec["wall_s"] = time.perf_counter() - t0
            st.write_outputs(out, f"{spec['seed']}_{spec['id']}", rec, arrays)
        phases_list = [str(x) for x in HO.PHASES]
    else:
        HO = _import("handoff", D26)
        TA, TR = HO.TA, HO.TR
        hooks = install_hooks(HO, TA, audit, HO.LY)
        for name, val in spec["module_constants"].items():          # constants the executor exposes
            if not hasattr(HO, name):
                raise Refusal(f"handoff.py has no module constant {name}")
            setattr(HO, name, val)
        try:
            rec = HO.run(int(spec["seed"]), spec["fault"], spec["hold"])
        except Exception as e:  # noqa: BLE001
            rec = {"seed": spec["seed"], "harness_error": f"{type(e).__name__}: {e}\n{traceback.format_exc()[-2000:]}"}
        finally:
            TR.MagnetSystem.uninstall()
        tr, sig = rec.pop("_trace", None), rec.pop("_signals", None)
        rec["wall_s"] = time.perf_counter() - t0
        tag = f"{spec['seed']}_{spec['id']}"
        if tr is not None:
            np.savez_compressed(out / f"trace_{tag}.npz", tr=tr, phases=np.array(HO.PHASES))
            arrays["trace"] = {"tr": tr, "phases": np.array(HO.PHASES)}
        if sig is not None:
            np.savez_compressed(out / f"signals_{tag}.npz", **sig)
            arrays["signals"] = dict(sig)
        (out / f"handoff_{tag}.json").write_text(json.dumps(rec, indent=1, default=_json_default), encoding="utf-8")
        phases_list = [str(x) for x in HO.PHASES]
    wall = time.perf_counter() - t0
    h, arm = audit.h, audit.arm
    hooked_ok = arm is not None and int(arm.sim.steps) == audit.n_ctrl_steps
    summary = {"status": STATUS, "spec": spec, "plan": plan_info, "hooks": hooks, "ctrl_step_overrides": audit.overrides,
               "wall_s": wall, "peak_rss_mb": _peak_rss_mb(), "ctrl_steps_hooked": audit.n_ctrl_steps,
               "audited_sim_steps": None if arm is None else int(arm.sim.steps), "every_sim_step_hooked": hooked_ok,
               "audit_window": {"t0": audit.window_t0, "t1": audit.window_t1, "rows": len(audit.rows),
                                "audit_hook_wall_s": audit.t_audit_wall},
               "hook_write": audit.hook_log, "columns": col_slices(), "phase_names": audit.phase_names}
    try:
        summary["git_head"] = git_read("rev-parse", "HEAD")
        summary["frozen_porcelain"] = frozen_status()
    except Exception as e:  # noqa: BLE001
        summary["git_error"] = f"{type(e).__name__}: {e}"
    summary["robot_switches"] = {n: getattr(st, n) for n in ROBOT_SWITCHES} if spec["executor"] == "seq_tour" else None
    prefix = None
    ref = prefix_ref(spec)
    if stop_before_phase is not None:                                 # --prefix-check: clean run to P1_k
        summary["stop"] = stop
        if ref is not None and h is not None:
            rt, rs = _load_npz(ref[0]), _load_npz(ref[1])
            prefix = prefix_bitwise(np.array(h.trace), phases_list, h.mon.export(), rt["tr"], rt["phases"], rs,
                                    stop_before_phase)
        summary["prefix_bitwise"] = prefix
        flags = [] if (prefix is not None and prefix["identical"] and hooked_ok) else ["prefix check failed"]
    else:
        rows = np.array(audit.rows) if audit.rows else np.zeros((0, sum(wd for _, wd in ROW_COLS)))
        sig = arrays.get("signals", {})
        score = score_trial(spec, rows, audit.phase_names, sig, rec)
        summary["score"] = score
        summary["record_keys"] = {k_: rec.get(k_) for k_ in ("safe_stop", "handoffs_completed", "handoff_completed",
                                                             "first_unsupported_t", "fault", "fault_info",
                                                             "harness_error", "audit_violations")}
        if ref is not None and spec["fault"] is not None and "trace" in arrays:
            rt, rs = _load_npz(ref[0]), _load_npz(ref[1])
            prefix = prefix_bitwise(arrays["trace"]["tr"], arrays["trace"]["phases"], sig, rt["tr"], rt["phases"], rs,
                                    spec["phases"]["release"])
        summary["prefix_bitwise"] = prefix
        np.savez_compressed(out / "audit.npz", rows=rows, phase_names=np.array(audit.phase_names, dtype=str))
        flags = stop_and_report(spec, rec, score, prefix, hooked_ok)
    summary["stop_and_report"] = flags
    (out / "summary.json").write_text(json.dumps(summary, indent=1, default=_json_default), encoding="utf-8")
    lab = (summary.get("score") or {}).get("label") or {}
    print(f"D45 {spec['id']}: label {lab.get('label')} ({lab.get('sub_label')}), prefix "
          f"{None if prefix is None else prefix.get('identical')}, stop-and-report {flags or 'none'}, "
          f"wall {wall:.0f} s -> {out}")
    return 1 if flags else 0


# ======================================================================================================================
# Command line
# ======================================================================================================================
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="D45 drop-injection development wrapper (UNSCORED; PROPOSAL, not run)")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--list", action="store_true", help="list the trials of trials_proposed.json (no simulation)")
    g.add_argument("--trial", help="a trial id of trials_proposed.json (A03, C0-8-1, ...)")
    g.add_argument("--class", dest="cls", choices=sorted(CLASSES), help="an ad-hoc trial of this class")
    g.add_argument("--prefix-check", metavar="ID",
                   help="clean twin of trial ID to the first step of P1_k, bitwise against its reference record")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--hold", choices=HOLDS, default="c1")
    ap.add_argument("--plan", help="compiled plan, relative to --plan-root (seq_tour classes)")
    ap.add_argument("--op", type=int, help="index of the target b_receive in the plan's ops (AD)")
    ap.add_argument("--k", type=int, help="handoff number of the target receive (stop after it)")
    ap.add_argument("--short-mm", type=float, help="C0: B's axial grasp shortfall s in mm")
    ap.add_argument("--id", help="ad-hoc trial name (output folder)")
    ap.add_argument("--stage", type=int, help="--list: only this stage")
    ap.add_argument("--allow-stage", type=int, action="append", default=[],
                    help="also allow trials of this stage (stage 0 is allowed by default)")
    ap.add_argument("--plan-root", default=str(D28), help="folder the plan paths are relative to")
    ap.add_argument("--trials-file", default=str(TRIALS_FILE))
    ap.add_argument("--out", default=str(OUT_DEFAULT), help="parent folder of the per-trial output folder")
    ap.add_argument("--min-free-gb", type=float, default=2.0)
    ap.add_argument("--dry-run", action="store_true", help="validate and print; import no executor (no MuJoCo)")
    return ap


def main(argv=None) -> int:
    ap = build_parser()
    a = ap.parse_args(argv)
    if a.list:
        for tid, e in load_trials(Path(a.trials_file)).items():
            if a.stage is None or e["stage"] == a.stage:
                print(f"{tid:<9} stage {e['stage']}  {e['class'][:46]:<46} {json.dumps(e['args'])}")
        return 0
    adhoc_only = ("seed", "plan", "op", "k", "short_mm", "id")
    if a.cls is None and any(getattr(a, x) is not None for x in adhoc_only):
        ap.error("--seed/--plan/--op/--k/--short-mm/--id apply to --class only")
    stop_before = None
    try:
        if a.cls is not None:
            if a.seed is None:
                ap.error("--class needs --seed")
            spec = make_spec(a.cls, a.seed, a.hold, plan=a.plan, op=a.op, k=a.k, short_mm=a.short_mm, tid=a.id)
        else:
            tid = a.trial or a.prefix_check
            trials = load_trials(Path(a.trials_file))
            if tid not in trials:
                raise Refusal(f"trial {tid!r} is not in {a.trials_file}")
            spec = spec_from_trial(trials[tid])
            if a.prefix_check:
                if prefix_ref(spec) is None:
                    raise Refusal(f"{tid} has no bitwise reference record (references: D10 twins and 29899 d22)")
                stop_before = spec["phases"]["p1"]
                spec = {**spec, "id": f"{tid}_prefix", "fault": None, "fault_op": None, "hook": None,
                        "stage": 0, "prefix_check_of": tid}
        probs, info = validate(spec, Path(a.plan_root), set(a.allow_stage))
    except NotImplementedError as e:
        print(f"NOT IMPLEMENTED: {e}")
        return 2
    except Refusal as e:
        print(f"REFUSED: {e}")
        return 2
    if probs:
        print("REFUSED: " + "; ".join(probs))
        return 2
    plan_line = f" --plan {info['plan_path']}" if "plan_path" in info else ""
    print(f"D45 trial {spec['id']} ({spec['class']}: {spec['what']})\n  executor {spec['executor']} seed "
          f"{spec['seed']} hold {spec['hold']}{plan_line} fault {spec['fault']} fault_op {spec['fault_op']} "
          f"stop_after {spec['stop_after']} constants {spec['module_constants']} hook {spec['hook']}"
          + (f"\n  stop before the first step of {stop_before} (prefix check)" if stop_before else ""))
    if a.dry_run:
        print("DRY RUN: validated; nothing imported or simulated")
        return 0
    free = _mem_available_gb()
    if free is not None and free < a.min_free_gb:
        print(f"REFUSED: MemAvailable {free:.1f} GB < {a.min_free_gb} GB")
        return 2
    out = Path(a.out) / spec["id"]
    if out.exists() and any(out.iterdir()):
        print(f"REFUSED: {out} exists and is not empty (outputs are never overwritten)")
        return 2
    out.mkdir(parents=True, exist_ok=True)
    return run_trial(spec, out, info, stop_before)


if __name__ == "__main__":
    sys.exit(main())
