"""Rules of the registered scored G4 trial list, experiments/E9_scored_g4/scored_trials.json (pre-registration DRAFT
§3.2-§4, §7.6; NOT IN FORCE). Pre-review B4 (docs/G4_PREREVIEW_2026-12-11.md).

run.py refuses a scored start (first start and every resume) unless `undecided()` and `list_problems()` are both empty.
verdict.py runs the same checks again on the registered list: a broken rule makes the run INVALID; a rule whose
parameter is not decided yet keeps the verdict PROVISIONAL ("final": false). The verdict-time check guards against a
list that was not checked at the start; it is the same code, not an independent implementation (this file and the list
are frozen paths, so integrity.code_problems pins both to the manifest commit).

Imports only the standard library: neither the executor nor the runner. Copies of the runner's and criteria's values
(SCORED_EXP_FAULT, FAULT_OP_KIND, HOLDS, N_CLEAN, ...) are checked against them by tests.

Rules (R-ids are this module's; sources cited):
  R1 seed range     every scored seed in 33000-33999 (P-183 D3; draft §3.4)                                  decided
  R2 blocks         exactly the six scored conditions G4-1..G4-6 with their faults (draft §4); G4-1 has N_CLEAN = 20
                    trials (P-183 D2); each fault block has n_TFk = N_FAULT_PER_TF = 2 trials, one per hold (P-187
                    #11 a; brief #11; Rev3 R3-14)                                                            decided
  R3 hold balance   each hold gets half of each block (draft §3.2, P-183 D9; G4-1 10 c1 / 10 straddle, P-183 D2). An
                    odd block size cannot meet this rule; no rounding is chosen here (format accepted, P-187) decided
  R4 hold parity    each trial's hold follows its seed's parity (P-187 #12 a: even c1, odd straddle; Rev3 R3-13)
                                                                                                             decided
  R5 sub-blocks     the seeds of each block lie in that block's registered sub-range (draft §3.4 PROPOSAL "clean tours
                    from 33000, fault tours from 33500"; P-187 #12 a: clean 33000-33019, faults 33500-33509 in the
                    order TF1 c1, TF1 straddle, ..., TF5 straddle; Rev3 R3-13). With R4 and n = 2 this fixes the
                    order: block G4-(k+1) (fault TFk) has seeds 33500 + 2(k-1) (c1) and 33501 + 2(k-1) (straddle)
                                                                                                             decided
  R6 D7 fault op    fault_op = the first operation of the fault's kind after the first turn of the trial's plan (P-183
                    D7; draft §4 "Fault placement"); a draw without one cannot be a fault trial (P-187 #13 a: it is a
                    §3.3 skip `no_eligible_fault_op`: take r + 1, listed, counted toward D6; Rev3 R3-11)     decided
  R7 skipped draws  every draw a trial skipped (r' < r of its seed) is listed in skipped_draws, and nothing else
                    (draft §3.3 (3): "every skipped draw is listed in the manifest with its reason"). Entry format
                    {"seed": int, "r": int, "reason": str[, "draw_seed": seed + 500000 + 1000 r]} (this module's
                    reading of §3.3 (3); format accepted by P-187). Reasons from the registered vocabulary
                    not_plannable, compile_failure, no_eligible_fault_op; the D6 counts come from the manifest
                    (P-187 N-R3-8 a, #13 a; Rev3 R3-11, R3-12). no_eligible_fault_op counts toward the 5 % total
                    in the "excluded" count; the reason stays listed with each draw (P-188 X-1 a)           decided
                    path_touches (P-278): the planner accepted the plan, but the gap check (experiments/
                    D64_scored_plan_checks/gap_check.py, P-239) finds a path that touches at the trial's hold: a planner
                    fault, category "separate" (counted toward the 5 % total under its own name)
                    target_out_of_reach (user decision, Y2): the planner accepted the plan, but arm A cannot reach a turned
                    target (P-277) within the robot's own tolerance, and no path touches: handled and counted like
                    path_touches, under its own name
  R8 D6 stop rule   D6-counted skipped draws / all draws <= 5 % (P-183 D6; draft §3.3 (4)); computed only when the
                    counts come from the manifest (R7)                                                  as R7
  R9 §7.6 re-run    the list registers its re-run trials as "selfcheck_rerun": ["<exp>/<tid>", ...] (pre-review R6,
                    B1; format accepted by P-187), naming exactly the trials whose seeds are the registered re-run
                    seeds (P-187 #12 a: 33000 (c1), 33001 (straddle); Rev3 R3-34)                            decided
  R10 compile       every plan and every skipped draw carries its compile provenance (G4 review 1 NR2; decided,
      provenance    P-192 NR2 a). Trial dicts are closed (run.py TRIAL_FIELDS), so the trials' entries
                    sit beside them: "compile_provenance": {"<exp>/<tid>": {"compiler_commit", "allowed_set",
                    "args"}} with exactly one entry per trial; each skipped draw carries the same three fields under
                    "compile" plus "evidence" of its reason (EVIDENCE_FIELDS). All entries share one compiler_commit
                    (a full 40-hex commit), the registered allowed_set label and one args dict (registered k,
                    exclude_ranks, length, carry_stand_gate_mm; allowed_tag and note chosen at the compile step).
                    Each trial's plan must record the same: meta.allowed = allowed_tag, meta.note = note, meta.seed =
                    draw_seed, meta.moves = sequence, carry_stand_gate_mm. no_eligible_fault_op evidence must show
                    no operation of the seed's fault kind after the first turn. This rule checks the format only;
                    that each hashed plan and each skip reason is what the frozen compiler gives is checked at the
                    freeze by plan_provenance.py (recompile and compare). R10 applies when the rules carry
                    "compile_provenance" (the registered rules do; rule sets without the key skip it)      decided

  R11 gap check     (P-278) the list names the one gap result its plans were measured in: "gap_check": {"result_sha256",
                    "programs_sha256", "below_5_mm", "go_on_row"}. The result is the frozen file GAP_RESULT_FILE; it is
                    opened here, so at every scored start and at the verdict. Checked: file and contents unchanged; made
                    by the measuring programs whose checksum is GAP_PROGRAMS (a change is an edit of this file with its
                    DECISION_LOG row); every trial's plan is in it with the same checksum, measured at the trial's hold,
                    and touches nowhere; every path_touches draw touches there; arm A's aimed receives (P-277) were
                    measured at their TURNED targets: the result names the registered aim_numbers.json, and for every
                    plan in use exactly the angles that aim_check.py (the judge's own reckoning, not the robot's program)
                    works out from the plan; no path is missing that the plan's operations must have (must_have); no value is
                    NaN or infinite; the planner files named in it are the ones here (the scene and the robot's shapes need
                    MuJoCo: plan_provenance.py measures again, and exit 0 of it is a condition of the freeze commit); no turned
                    target of a plan in use is out of reach; every target_out_of_reach draw is; the gaps below 5 mm at the trial's hold
                    are the ones listed, and if there is one, the user's decision to go on with all plans is named
                    (go_on_row). What the named rows say is checked by the fill and provenance tools
                    (log_row_problems, user_decision): the log is not a frozen path                           decided

Undecided parameters are None. They are never guessed: `undecided()` names each with the decision it waits for. Since
P-187 (2026-12-11/12) every rule parameter is decided; the mechanism stays for any later change.

`skeleton()` builds the list the rules expect from the constants alone (blocks, seeds, holds, fault order, re-run keys,
the decided config values, R10's registered provenance). The fields the compile step (critical path step 7) fills in
are None: each trial's sequence, plan and fault_op (and r / draw_seed change only for a skipped draw), each provenance
entry's compiler_commit, args allowed_tag and note. The config carries the decided values: min_free_mem_gb 2.0
(P-200 (2): max(2.0, 1.5 P) rounded up to 0.5 GB, P = the round-2 pilot of record's peak RSS, read mechanically by
pr2_mem_threshold.py; P-193 gave 2.0 from the D10 pilot; a value above 2.0 is set here only with its DECISION_LOG
row) and min_free_disk_gb 5.0 (P-189). It writes no file and compiles nothing; scored_trials.json is written at the freeze.

Usage (WSL, repo root): python experiments/E9_scored_g4/scored_list.py [FILE] [--plan-root DIR]
                        python experiments/E9_scored_g4/scored_list.py --skeleton     (prints the skeleton as JSON)
Exit codes: 0 no problem and nothing undecided, 1 otherwise (--skeleton: 0).
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SCORED_TRIALS_FILE = HERE / "scored_trials.json"

# ---- copies (tests check them against run.py and criteria.py) --------------------------------------------------------
SCORED_EXP_FAULT = {"G4-1": None, "G4-2": "TF1", "G4-3": "TF2", "G4-4": "TF3", "G4-5": "TF4", "G4-6": "TF5"}  # §4
FAULT_OP_KIND = {"TF1": "b_receive", "TF2": "b_receive", "TF3": "turn", "TF4": "turn", "TF5": "b_receive"}
HOLDS = ("c1", "straddle")
DRAW_OFFSET, DRAW_STEP = 500000, 1000                # §3.3 (1), (3)

# ---- decided ----------------------------------------------------------------------------------------------------------
SCORED_HOLDS = ("c1",)                               # R3/R4: round-3 variant B (P-NEW-B): scored trials use one-layer
                                                     # (c1) receives only; amends P-183 D9 ("both holds, balanced").
                                                     # HOLDS above stays the executor's vocabulary (handoff.HOLDS copy)
SCORED_SEED_RANGE = (33000, 33999)                   # R1: P-183 D3
N_CLEAN = 20                                         # R2: P-183 D2 as amended by P-NEW-B (20 c1)
N_FAULT_MIN = 2                                      # draft §4 sizing rule floor (n_TFk >= 2): a registered n below it
                                                     # is reported as a problem, not corrected
EXCLUSION_STOP_FRACTION = 0.05                       # R8: P-183 D6

# ---- decided by P-187 (2026-12-11/12). None would mean undecided (never guessed; see UNDECIDED) -----------------------
N_FAULT_PER_TF = 2             # R2: fault tours per fault (P-187 #11 a; b: 3 and c: 4 not chosen); both c1 under
                               # P-NEW-B. criteria.N_FAULT_PER_TF is the verdict's copy (a test checks they agree)
HOLD_BY_SEED_PARITY = {"even": "c1", "odd": "c1"}           # R4: P-NEW-B (was P-187 #12 a: even c1, odd straddle)
SEED_SUB_BLOCKS = {            # R5: P-187 #12 a: clean 33000-33019; faults 33500-33509 as TF1, TF1, TF2, ... (all c1)
    "G4-1": [33000, 33019],
    "G4-2": [33500, 33501],    # TF1
    "G4-3": [33502, 33503],    # TF2
    "G4-4": [33504, 33505],    # TF3
    "G4-5": [33506, 33507],    # TF4
    "G4-6": [33508, 33509],    # TF5
}
RERUN_SEEDS = [33000, 33001]   # R9: the §7.6 re-run trials (P-187 #12 a); both c1 under P-NEW-B
D6_COUNT_SOURCE = "manifest"   # R7/R8: the verdict derives the D6 counts from the manifest's skipped_draws; the
                               # command-line counts are a cross-check only (P-187 N-R3-8 a; Rev3 R3-12)
SKIPPED_DRAW_REASONS = {       # R7: {reason: D6 category}; a category is "excluded", "compile_failure", "separate"
                               # (counted toward D6's 5 % total, reported as its own count under its reason, in neither
                               # sub-count) or None (listed, not counted). The first three reasons are P-187 N-R3-8 a's
    "not_plannable": "excluded",           # Rev3 R3-12: not_plannable (excluded)
    "compile_failure": "compile_failure",  # Rev3 R3-12: compile_failure (PLANNER_FAILURE)
    "no_eligible_fault_op": "excluded",    # P-187 #13 a (counted toward D6's 5 %); P-188 X-1 a: in the "excluded"
                                           # count; the reason stays listed with each skipped draw
    "path_touches": "separate",            # P-278: a compiled plan with a touching path
    "target_out_of_reach": "separate",     # user decision (Y2): arm A cannot reach a turned target (P-277) of a compiled plan
}

UNDECIDED = {                  # rule parameter -> the decision it waits for
    "n_fault_per_tf": "R2 fault block size n_TFk (brief #11; draft §4 [pending: §9.2 Q6]; Rev3 R3-14)",
    "hold_by_seed_parity": "R4 hold by seed parity (brief #12; Rev3 R3-13)",
    "seed_sub_blocks": "R5 seed sub-blocks inside 33000-33999 (brief #12; draft §3.4; Rev3 R3-13)",
    "rerun_seeds": "R9 §7.6 re-run trials (brief #12; Rev3 R3-34)",
    "d6_count_source": "R7/R8 source of the D6 counts, manifest or command line (N-R3-8; Rev3 R3-12)",
    "skipped_draw_reasons": "R7 skipped-draw reason vocabulary and D6 categories (N-R3-8 a, brief #13; Rev3 R3-11, "
                            "R3-12)",
}
# ---- R10 compile provenance (G4 review 1 NR2; decided, P-192 NR2 a) ---------------------------------------------------
SEQ_LEN = 6                    # copy of run.SEQ_LEN (§3.3 (1): six-move draws)
ALLOWED_SET_LABEL = "P-184(1) k8 minus ranks 5,6,8; carry stand gate 10 mm (P-188 G-1 c)"
COMPILE_ARGS = {               # compile_batch arguments every scored plan and skipped draw is compiled with
    "k": 8, "exclude_ranks": [5, 6, 8],              # compile_batch --k 8 --exclude-ranks 5,6,8 (P-184 (1), P-188 G-1 c)
    "length": SEQ_LEN,                               # random_scramble(6, draw_seed)
    "carry_stand_gate_mm": 10.0,                     # compile.CARRY_STAND_GATE_MM (P-188 G-1 c; checked against the
}                                                    # plan's carry_stand_gate_mm here and the compiler's at the freeze)
COMPILE_ARGS_FREE = ("allowed_tag", "note")          # strings chosen at the compile step (compile_batch --allowed-tag,
                                                     # --note); every plan's meta records them
PROVENANCE_FIELDS = ("compiler_commit", "allowed_set", "args")
EVIDENCE_FIELDS = {            # per skip reason: the fields of the skipped draw's "evidence" ("result" = the reason)
    "not_plannable": ("result",),                                 # planner.plan over the allowed set gave no plan
    "compile_failure": ("result", "fail", "plan_sha256"),         # compile's fail dict; SHA-256 of the failed plan file
    "no_eligible_fault_op": ("result", "fault", "op_kinds", "plan_sha256"),   # the compiled plan's op kinds and hash
    "path_touches": ("result", "plan_sha256", "gap_result_sha256"),   # the compiled plan and the gap result (file bytes)
    "target_out_of_reach": ("result", "plan_sha256", "gap_result_sha256"),   # as above
}
# ---- R11 gap check (P-278) --------------------------------------------------------------------------------------------
GAP_RESULT_FILE = "experiments/D64_scored_plan_checks/results/scored_g4_gaps.json"
GAP_PROGRAMS = {"sha256": "ebe5449afab9fa8666f9ffb78af1149e3696cac8f432fd0e1b02efde121ed961", "row": "P-299"}
                               # the measuring programs (gap_check.py pin) and the DECISION_LOG row that fixes them. Any
                               # other value needs its own row, with the reason, before those programs measure (P-278)
PATHS_OF = {"carry": ("B goes up before the carry", "carry", "B comes down after the carry"),
            "b_receive": ("B's line to its grasp", "hand-over: one hand closes, the other opens"),
            "+x": ("B's line to the turn",), "side": ("B leaves its pre-grasp", "B's way to the turn", "B goes in", "B's last 40 mm to the turn"),
            "turn": ("turn", "B's open hand rolls back after the turn")}       # what a complete result has for every operation (must_have)
AIM_TOL_DEG = 1.5e-4           # both reckonings round the angle to 4 decimals
GAP_NEAR_MM = 5.0              # below it, without contact: the user decides about all plans (P-278); never a single plan
GAP_REASONS = {"path_touches": "touches", "target_out_of_reach": "out of reach"}    # skip reason -> what gap_state must say
GAP_CHECK_FIELDS = ("result_sha256", "programs_sha256", "below_5_mm", "go_on_row")
DECISIONS = {"DECISION: GO ON WITH ALL 30": "go on", "DECISION: STOP THE FREEZE": "stop"}    # the last words of the text of
                               # the user's DECISION_LOG row, outside every quotation (user_decision)
D6_SOURCES = ("manifest", "cli")
D6_CATEGORIES = ("excluded", "compile_failure", "separate", None)


def current_rules() -> dict:
    """The registered rules (read at call time, so a recorded decision is a one-line change of a constant above)."""
    return copy.deepcopy({"seed_range": tuple(SCORED_SEED_RANGE), "blocks": dict(SCORED_EXP_FAULT), "n_clean": N_CLEAN,
                          "n_fault_per_tf": N_FAULT_PER_TF, "hold_by_seed_parity": HOLD_BY_SEED_PARITY,
                          "seed_sub_blocks": SEED_SUB_BLOCKS, "rerun_seeds": RERUN_SEEDS,
                          "d6_count_source": D6_COUNT_SOURCE, "skipped_draw_reasons": SKIPPED_DRAW_REASONS,
                          "stop_fraction": EXCLUSION_STOP_FRACTION,
                          "compile_provenance": {"allowed_set": ALLOWED_SET_LABEL, "args": COMPILE_ARGS},
                          "gap_check": {"file": GAP_RESULT_FILE, "programs_sha256": GAP_PROGRAMS["sha256"],
                                        "near_mm": GAP_NEAR_MM}})
    # a copy: callers cannot change the rules


def undecided(rules: dict | None = None) -> list[str]:
    """Every rule parameter still undecided, with the decision it waits for. A scored start is refused while any is."""
    r = current_rules() if rules is None else rules
    out = [f"{k}: {UNDECIDED[k]}" for k in ("n_fault_per_tf", "hold_by_seed_parity", "seed_sub_blocks", "rerun_seeds",
                                             "d6_count_source") if r.get(k) is None]
    if r.get("d6_count_source") in (None, "manifest") and r.get("skipped_draw_reasons") is None:
        out.append(f"skipped_draw_reasons: {UNDECIDED['skipped_draw_reasons']}")
    return out


def _int(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _provenance_rule_ok(cp) -> bool:
    """R10's registered parameter is usable: a non-empty label and a non-empty args dict without the free args."""
    return (isinstance(cp, dict) and isinstance(cp.get("allowed_set"), str) and bool(cp["allowed_set"])
            and isinstance(cp.get("args"), dict) and bool(cp["args"]) and not set(cp["args"]) & set(COMPILE_ARGS_FREE))


def rule_value_problems(r: dict) -> list[str]:
    """A registered (non-None) parameter that cannot be applied as written. Reported, never corrected."""
    probs = []
    n = r.get("n_fault_per_tf")
    if n is not None and (not _int(n) or n < N_FAULT_MIN):
        probs.append(f"rule R2: n_fault_per_tf {n!r} is not an integer >= {N_FAULT_MIN} (draft §4 sizing rule)")
    par = r.get("hold_by_seed_parity")
    if par is not None and (not isinstance(par, dict) or set(par) != {"even", "odd"}
                            or set(par.values()) != set(SCORED_HOLDS)):
        probs.append(f"rule R4: hold_by_seed_parity {par!r} must map 'even' and 'odd' onto the scored holds "
                     f"{SCORED_HOLDS} (P-NEW-B)")
    sub = r.get("seed_sub_blocks")
    lo, hi = r["seed_range"]
    if sub is not None:
        if not isinstance(sub, dict) or set(sub) != set(r["blocks"]):
            probs.append(f"rule R5: seed_sub_blocks must give a range for exactly the blocks {sorted(r['blocks'])}")
        else:
            for b, rg in sub.items():
                if not (isinstance(rg, (list, tuple)) and len(rg) == 2 and all(_int(x) for x in rg)
                        and lo <= rg[0] <= rg[1] <= hi):
                    probs.append(f"rule R5: sub-block {b} {rg!r} is not a range inside {lo}-{hi}")
    rs = r.get("rerun_seeds")
    if rs is not None and (not isinstance(rs, (list, tuple)) or not rs or not all(_int(s) for s in rs)):
        probs.append(f"rule R9: rerun_seeds {rs!r} must be a non-empty list of seeds")
    src = r.get("d6_count_source")
    if src is not None and src not in D6_SOURCES:
        probs.append(f"rule R7: d6_count_source {src!r} not in {D6_SOURCES}")
    voc = r.get("skipped_draw_reasons")
    if voc is not None and (not isinstance(voc, dict) or not voc
                            or not all(isinstance(k, str) and k and v in D6_CATEGORIES for k, v in voc.items())):
        probs.append(f"rule R7: skipped_draw_reasons {voc!r} must map reason strings to one of {D6_CATEGORIES}")
    cp = r.get("compile_provenance")
    if cp is not None and not _provenance_rule_ok(cp):
        probs.append(f"rule R10: compile_provenance {cp!r} must give a non-empty allowed_set label and the registered "
                     f"args (without the free {COMPILE_ARGS_FREE})")
    return probs


def plan_kinds(plan_root: Path, rel: str) -> tuple[list | None, str | None]:
    """The operation kinds of a compiled plan (its ops' "op"), or (None, why)."""
    try:
        plan = json.loads((Path(plan_root) / rel).read_bytes())
    except (OSError, ValueError, TypeError) as e:
        return None, f"plan {rel} unreadable ({type(e).__name__})"
    ops = plan.get("ops") if isinstance(plan, dict) else None
    if not isinstance(ops, list) or not ops:
        return None, f"plan {rel} has no ops"
    return [o.get("op") if isinstance(o, dict) else None for o in ops], None


def first_eligible_fault_op(kinds: list, fault: str) -> int | None:
    """P-183 D7: the first operation of the fault's kind after the first turn (as criteria.first_eligible_fault_op)."""
    if "turn" not in kinds:
        return None
    t0 = kinds.index("turn")
    return next((i for i in range(t0 + 1, len(kinds)) if kinds[i] == FAULT_OP_KIND.get(fault)), None)


def rerun_keys(doc: dict | None) -> list[str] | None:
    """The list's registered §7.6 re-run keys ("<exp>/<tid>"), or None if the list registers none."""
    keys = doc.get("selfcheck_rerun") if isinstance(doc, dict) else None
    return list(keys) if isinstance(keys, list) and keys else None


def d6_counts(skipped: list, rules: dict | None = None) -> dict | None:
    """R7/R8 with the counts taken from the manifest: {"excluded", "compile_failures", "separate" ({reason: n} for the
    reasons of category "separate", every one listed, 0 if none), "d6_total" (excluded + compile failures + separate:
    the count D6's 5 % applies to), "not_counted", "unknown_reasons"} from the listed skipped draws and the registered
    vocabulary; None unless d6_count_source is "manifest" and the vocabulary is registered."""
    r = current_rules() if rules is None else rules
    voc = r.get("skipped_draw_reasons")
    if r.get("d6_count_source") != "manifest" or not isinstance(voc, dict):
        return None
    out = {"excluded": 0, "compile_failures": 0, "separate": {k: 0 for k, v in voc.items() if v == "separate"},
           "d6_total": 0, "not_counted": 0, "unknown_reasons": []}
    for s in skipped or []:
        reason = s.get("reason") if isinstance(s, dict) else None
        if reason not in voc:
            out["unknown_reasons"].append(reason)
        elif voc[reason] == "excluded":
            out["excluded"] += 1
        elif voc[reason] == "compile_failure":
            out["compile_failures"] += 1
        elif voc[reason] == "separate":
            out["separate"][reason] += 1
        else:
            out["not_counted"] += 1
    out["d6_total"] = out["excluded"] + out["compile_failures"] + sum(out["separate"].values())
    return out


def list_problems(doc: dict, plan_root: Path = REPO, rules: dict | None = None) -> list[str]:
    """Problems of the decided rules R1-R9 on a scored list (parsed JSON). Undecided rules are skipped here (see
    `undecided`). Each problem names its rule."""
    r = current_rules() if rules is None else rules
    probs = rule_value_problems(r)
    if not isinstance(doc, dict) or doc.get("mode") != "scored":
        return probs + ["the list is not a scored list (mode != 'scored')"]
    trials = doc.get("trials")
    if not isinstance(trials, list) or not trials or not all(isinstance(t, dict) for t in trials):
        return probs + ["the list has no trials"]
    lo, hi = r["seed_range"]
    by: dict = {}
    seed_r: dict = {}
    for t in trials:
        tag = f"{t.get('exp')}/{t.get('tid')}"
        s = t.get("seed")
        by.setdefault(t.get("exp"), []).append(t)
        if not _int(s) or not lo <= s <= hi:
            probs.append(f"R1 {tag}: seed {s!r} outside the scored block {lo}-{hi} (P-183 D3)")
        if _int(s):
            seed_r[s] = t.get("r")
    # R2 blocks and sizes
    blocks = r["blocks"]
    for b in sorted(set(by) - set(blocks), key=str):
        probs.append(f"R2: {b} is not a scored condition (draft §4)")
    for b, fault in blocks.items():
        ts = by.get(b, [])
        want = r["n_clean"] if fault is None else r.get("n_fault_per_tf")
        if want is not None and len(ts) != want:
            probs.append(f"R2: {b} has {len(ts)} trials, registered {want}")
        for t in ts:
            if t.get("fault") != fault:
                probs.append(f"R2 {b}/{t.get('tid')}: fault {t.get('fault')!r}, the condition registers {fault!r}")
    # R3 hold balance; R4 parity; R5 sub-blocks
    par, sub = r.get("hold_by_seed_parity"), r.get("seed_sub_blocks")
    for b, ts in sorted(by.items(), key=lambda kv: str(kv[0])):
        n = {h: sum(t.get("hold") == h for t in ts) for h in SCORED_HOLDS}
        if len(set(n.values())) > 1 or sum(n.values()) != len(ts):
            probs.append(f"R3: {b} holds {n} of {len(ts)}: every trial must use a scored hold {SCORED_HOLDS}, "
                         f"split equally (P-NEW-B, amending P-183 D9)")
        for t in ts:
            tag, s = f"{b}/{t.get('tid')}", t.get("seed")
            if isinstance(par, dict) and _int(s) and t.get("hold") != par.get("even" if s % 2 == 0 else "odd"):
                probs.append(f"R4 {tag}: hold {t.get('hold')!r} for seed {s}, parity rule {par}")
            if isinstance(sub, dict) and b in sub and _int(s):
                slo, shi = sub[b]
                if not slo <= s <= shi:
                    probs.append(f"R5 {tag}: seed {s} outside the {b} sub-block {slo}-{shi}")
    # R6 D7 first eligible fault op
    for t in trials:
        f = t.get("fault")
        if f is None:
            continue
        tag = f"{t.get('exp')}/{t.get('tid')}"
        kinds, why = plan_kinds(plan_root, str(t.get("plan")))
        if kinds is None:
            probs.append(f"R6 {tag}: {why}: the D7 fault operation cannot be checked")
            continue
        fe = first_eligible_fault_op(kinds, f)
        if fe is None:
            probs.append(f"R6 {tag}: the plan has no {FAULT_OP_KIND.get(f)} operation after its first turn: not a "
                         "fault trial (P-187 #13 a: skip the draw as no_eligible_fault_op, take r + 1)")
        elif t.get("fault_op") != fe:
            probs.append(f"R6 {tag}: fault_op {t.get('fault_op')!r} is not the first eligible operation {fe} "
                         "(P-183 D7)")
    # R7 skipped draws: exactly the draws the trials skipped
    skipped = doc.get("skipped_draws")
    if not isinstance(skipped, list):
        probs.append("R7: skipped_draws is not a list")
        skipped = []
    listed: dict = {}
    for i, s in enumerate(skipped):
        if not (isinstance(s, dict) and _int(s.get("seed")) and _int(s.get("r")) and s["r"] >= 0
                and isinstance(s.get("reason"), str) and s["reason"]):
            probs.append(f"R7: skipped draw {i} {s!r} is not {{seed, r, reason}}")
            continue
        if "draw_seed" in s and s["draw_seed"] != s["seed"] + DRAW_OFFSET + DRAW_STEP * s["r"]:
            probs.append(f"R7: skipped draw {i}: draw_seed {s['draw_seed']} != seed + {DRAW_OFFSET} + "
                         f"{DRAW_STEP} r")
        listed.setdefault(s["seed"], []).append(s["r"])
    for seed, rs in sorted(listed.items()):
        if len(set(rs)) != len(rs):
            probs.append(f"R7: seed {seed}: a skipped draw is listed twice")
        tr = seed_r.get(seed)
        if not _int(tr) or any(x >= tr for x in rs):
            probs.append(f"R7: seed {seed}: skipped draws r={sorted(rs)} are not draws before a trial's draw r={tr}")
    for seed, tr in sorted(seed_r.items()):
        if _int(tr) and set(range(tr)) - set(listed.get(seed, [])):
            probs.append(f"R7: seed {seed}: draws r={sorted(set(range(tr)) - set(listed.get(seed, [])))} were skipped "
                         "but are not listed (draft §3.3 (3))")
    counts = d6_counts(skipped, r)
    if counts is not None:
        if counts["unknown_reasons"]:
            probs.append(f"R7: skipped-draw reasons {sorted(map(str, counts['unknown_reasons']))} are not in the "
                         f"registered vocabulary {sorted(r['skipped_draw_reasons'])}")
        n_draws = len(trials) + len(skipped)
        frac = counts["d6_total"] / n_draws
        if frac > r["stop_fraction"]:
            sep = "".join(f", {n} {k}" for k, n in sorted(counts["separate"].items()))
            probs.append(f"R8: {counts['d6_total']} of {n_draws} draws counted toward D6 ({counts['excluded']} "
                         f"excluded, {counts['compile_failures']} compile failures{sep}; {frac:.1%} > "
                         f"{r['stop_fraction']:.0%}): the pre-registration does not freeze (P-183 D6, P-187 #13 a)")
    # R9 the §7.6 re-run trials
    keys = doc.get("selfcheck_rerun")
    names = {f"{t.get('exp')}/{t.get('tid')}": t for t in trials}
    if keys is not None or r.get("rerun_seeds") is not None:
        if not (isinstance(keys, list) and keys and all(isinstance(k, str) for k in keys)):
            probs.append(f"R9: selfcheck_rerun {keys!r} must be a non-empty list of '<exp>/<tid>' keys")
        else:
            if len(set(keys)) != len(keys):
                probs.append("R9: selfcheck_rerun names a trial twice")
            bad = [k for k in keys if k not in names]
            if bad:
                probs.append(f"R9: selfcheck_rerun names {bad}, not trials of the list")
            rs = r.get("rerun_seeds")
            if isinstance(rs, (list, tuple)) and not bad \
                    and sorted(names[k].get("seed") for k in set(keys)) != sorted(set(rs)):
                probs.append(f"R9: selfcheck_rerun seeds {sorted(names[k].get('seed') for k in set(keys))} != the "
                             f"registered re-run seeds {sorted(set(rs))}")
    # R10 compile provenance (format; the recompile is plan_provenance.py's, at the freeze)
    if r.get("compile_provenance") is not None and _provenance_rule_ok(r["compile_provenance"]):
        probs += provenance_problems(doc, plan_root, r["compile_provenance"])
    # R11 gap check: opens the frozen gap result (rule sets without the key skip it)
    if r.get("gap_check") is not None:
        probs += gap_problems(doc, plan_root, r["gap_check"])
    return probs


def _hex(x, n: int) -> bool:
    return isinstance(x, str) and len(x) == n and all(c in "0123456789abcdef" for c in x)


def provenance_entry_problems(e, reg: dict, tag: str) -> list[str]:
    """R10: one provenance entry {"compiler_commit", "allowed_set", "args"} against the registered label and args."""
    if not isinstance(e, dict):
        return [f"R10 {tag}: no compile provenance (G4 review 1 NR2)"]
    probs = []
    if set(e) != set(PROVENANCE_FIELDS):
        probs.append(f"R10 {tag}: provenance fields {sorted(e)} != {sorted(PROVENANCE_FIELDS)}")
    if not _hex(e.get("compiler_commit"), 40):
        probs.append(f"R10 {tag}: compiler_commit {e.get('compiler_commit')!r} is not a full 40-hex commit")
    if e.get("allowed_set") != reg["allowed_set"]:
        probs.append(f"R10 {tag}: allowed_set {e.get('allowed_set')!r} != the registered {reg['allowed_set']!r}")
    a = e.get("args")
    if not isinstance(a, dict):
        return probs + [f"R10 {tag}: args {a!r} is not a dict"]
    want = set(reg["args"]) | set(COMPILE_ARGS_FREE)
    if set(a) != want:
        probs.append(f"R10 {tag}: args keys {sorted(a)} != {sorted(want)}")
    for k, v in reg["args"].items():
        if k in a and a[k] != v:
            probs.append(f"R10 {tag}: args {k} {a[k]!r} != the registered {v!r}")
    for k in COMPILE_ARGS_FREE:
        if k in a and not (isinstance(a[k], str) and a[k]):
            probs.append(f"R10 {tag}: args {k} must be a non-empty string")
    return probs


def evidence_problems(s: dict, fault, tag: str) -> list[str]:
    """R10: a skipped draw's "evidence" of its reason (EVIDENCE_FIELDS); `fault` is the fault of the seed's trial."""
    ev, reason = s.get("evidence"), s.get("reason")
    if reason not in EVIDENCE_FIELDS:
        return [f"R10 {tag}: no evidence format for reason {reason!r}"]
    if not isinstance(ev, dict):
        return [f"R10 {tag}: no evidence of its reason {reason!r}"]
    probs = []
    if set(ev) != set(EVIDENCE_FIELDS[reason]):
        probs.append(f"R10 {tag}: evidence fields {sorted(ev)} != {sorted(EVIDENCE_FIELDS[reason])} ({reason})")
    if ev.get("result") != reason:
        probs.append(f"R10 {tag}: evidence result {ev.get('result')!r} != reason {reason!r}")
    if "plan_sha256" in EVIDENCE_FIELDS[reason] and not _hex(ev.get("plan_sha256"), 64):
        probs.append(f"R10 {tag}: evidence plan_sha256 {ev.get('plan_sha256')!r} is not a SHA-256 hex digest")
    if "gap_result_sha256" in EVIDENCE_FIELDS[reason] and not _hex(ev.get("gap_result_sha256"), 64):
        probs.append(f"R10 {tag}: evidence gap_result_sha256 {ev.get('gap_result_sha256')!r} is not a SHA-256 hex digest")
    if reason == "compile_failure" and not (isinstance(ev.get("fail"), dict) and ev["fail"]):
        probs.append(f"R10 {tag}: compile_failure evidence needs the compile's fail dict")
    if reason == "no_eligible_fault_op":
        kinds = ev.get("op_kinds")
        if fault is None or ev.get("fault") != fault:
            probs.append(f"R10 {tag}: evidence fault {ev.get('fault')!r} != the seed's trial fault {fault!r}")
        if not (isinstance(kinds, list) and kinds and all(isinstance(k, str) for k in kinds)):
            probs.append(f"R10 {tag}: evidence op_kinds {kinds!r} is not a list of op kinds")
        elif fault is not None and first_eligible_fault_op(kinds, fault) is not None:
            probs.append(f"R10 {tag}: evidence op_kinds have an eligible {FAULT_OP_KIND.get(fault)} operation (index "
                         f"{first_eligible_fault_op(kinds, fault)}): not a no_eligible_fault_op draw")
    return probs


def provenance_problems(doc: dict, plan_root: Path, reg: dict) -> list[str]:
    """R10 on a scored list: every trial has one provenance entry (and no other entry exists), every skipped draw has
    "compile" and "evidence", all share one compiler_commit and one args, and each trial's plan records the same."""
    probs = []
    trials = [t for t in doc.get("trials") or [] if isinstance(t, dict)]
    prov = doc.get("compile_provenance")
    if not isinstance(prov, dict):
        return [f"R10: compile_provenance {type(prov).__name__} is not a dict keyed by '<exp>/<tid>' (G4 review 1 NR2)"]
    keys = [f"{t.get('exp')}/{t.get('tid')}" for t in trials]
    for k in sorted(set(prov) - set(keys)):
        probs.append(f"R10: compile_provenance names {k}, not a trial of the list")
    entries = []
    fault_by_seed = {t.get("seed"): t.get("fault") for t in trials}
    for k, t in zip(keys, trials):
        e = prov.get(k)
        p = provenance_entry_problems(e, reg, k)
        probs += p
        if isinstance(e, dict):
            entries.append(e)
        if p:
            continue
        a = e["args"]
        try:
            plan = json.loads((Path(plan_root) / str(t.get("plan"))).read_bytes())
        except (OSError, ValueError, TypeError) as ex:
            probs.append(f"R10 {k}: plan {t.get('plan')} unreadable ({type(ex).__name__})")
            continue
        meta = plan.get("meta") if isinstance(plan, dict) else None
        meta = meta if isinstance(meta, dict) else {}
        for field, want in (("allowed", a["allowed_tag"]), ("note", a["note"]), ("seed", t.get("draw_seed")),
                            ("moves", t.get("sequence"))):
            if meta.get(field) != want:
                probs.append(f"R10 {k}: plan meta.{field} {meta.get(field)!r} != {want!r}")
        if plan.get("carry_stand_gate_mm") != a["carry_stand_gate_mm"]:
            probs.append(f"R10 {k}: plan carry_stand_gate_mm {plan.get('carry_stand_gate_mm')!r} != "
                         f"{a['carry_stand_gate_mm']!r} (P-188 G-1 c)")
    for i, s in enumerate(doc.get("skipped_draws") or []):
        if not isinstance(s, dict):
            continue                                  # R7 reports it
        tag = f"skipped draw {i} (seed {s.get('seed')}, r {s.get('r')})"
        e = s.get("compile")
        probs += provenance_entry_problems(e, reg, tag)
        if isinstance(e, dict):
            entries.append(e)
        probs += evidence_problems(s, fault_by_seed.get(s.get("seed")), tag)
    commits = sorted({str(e.get("compiler_commit")) for e in entries})
    if len(commits) > 1:
        probs.append(f"R10: {len(commits)} compiler commits {commits}: every plan and skipped draw must come from one")
    args = sorted({json.dumps(e.get("args"), sort_keys=True) for e in entries})
    if len(args) > 1:
        probs.append(f"R10: {len(args)} different compile args: every plan and skipped draw must share one")
    labels = sorted({str(e.get("allowed_set")) for e in entries})
    if len(labels) > 1:
        probs.append(f"R10: {len(labels)} allowed-set labels {labels}: every plan and skipped draw must share one")
    return probs


# ---- R11 gap check (P-278); written for this module, no code of the measuring programs is used -----------------------
def _canonical(x) -> bytes:
    return json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()      # ValueError for NaN, infinity


def _sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def must_have(ops: list, aimed: set) -> set:
    """{(step, path, where arm A's hand is)}: every path that a complete gap result has for a plan, by the order in which the
    robot moves (seq_tour.py). From an aimed receive on until a carry, or until arm A has given the cube away and arm B has
    centred it, every path is there twice: with the hand turned back, and still turned."""
    need, n, moved = set(), 0, False
    for i, o in enumerate(ops):
        kind, where = o["op"], ("turned back", "still turned") if moved else (None,)
        n += kind in ("a_receive", "b_receive")
        if kind == "a_receive":
            need |= {(i, "A leaves its old grasp", w) for w in where} | {(i, "transit", None)}
            if moved:
                need.add((i, "B centres the cube", "turned back"))
            moved = n in aimed
            hand = "turned" if moved else None
            need |= {(i, "A goes to its turned grasp" if moved else "A goes to its new grasp", hand), (i, PATHS_OF["b_receive"][1], hand),
                     (i, "B leaves after A took the cube", hand)}
            if moved:
                need.add((i, "arm A turns back with the cube", "turned back"))
            continue
        paths = PATHS_OF[kind] + (PATHS_OF["+x" if o["side"] == "+x" else "side"] if kind == "turn" else ())
        need |= {(i, p, w) for p in paths for w in where}
        moved = moved and kind != "carry"
    return need


def _aim_check():
    """aim_check.py: the judge's own reckoning of the aiming angles (P-277; standard library only, a frozen path)."""
    spec = importlib.util.spec_from_file_location("_g4_list_aim_check", HERE / "aim_check.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def read_gap_result(root: Path, reg: dict) -> tuple[dict | None, str | None, str | None]:
    """(body, SHA-256 of the file, None) of the gap result, or (None, SHA-256 or None, why it cannot be used)."""
    f = Path(root) / reg["file"]
    try:
        data = f.read_bytes()
    except OSError as e:
        return None, None, f"gap result {reg['file']} unreadable ({type(e).__name__})"
    sha = _sha256(data)
    try:
        doc = json.loads(data)
        body = doc["body"]
        programs = _sha256(_canonical(body["inputs"]["programs"]))
        good = doc["sha256"] == _sha256(_canonical(body)) and str(body["kind"]).startswith("G4 gap check") \
            and isinstance(body["plans"], dict) and isinstance(body["settings"]["jump_named_from_rad"], (int, float))
        near, aimed = body["settings"].get("shown_below_mm"), body["settings"].get("aim")
        numbers, files = body["inputs"].get("aim_numbers_sha256"), dict(body["inputs"].get("planner_files") or {})
    except (ValueError, KeyError, TypeError):
        return None, sha, f"gap result {reg['file']} is not a result of the gap check, or a value in it is no number"
    if not good:
        return None, sha, f"gap result {reg['file']} was changed after it was written"
    if programs != reg["programs_sha256"]:
        return None, sha, (f"gap result {reg['file']} was made by programs {programs}, registered are {reg['programs_sha256']} "
                           f"({GAP_PROGRAMS['row']})")
    if aimed is not True or numbers != _aim_check().REGISTERED:
        return None, sha, (f"gap result {reg['file']} was not measured at arm A's turned targets with the registered numbers "
                           f"(P-277; aim {aimed!r}, numbers {numbers!r})")
    other = sorted(p for p, h in files.items() if not (Path(root) / p).is_file() or _sha256((Path(root) / p).read_bytes()) != h)
    if other or not files:
        return None, sha, f"gap result {reg['file']} was measured with other planner files than those here: {other[:5] or 'it names none'}"
    if near != reg["near_mm"]:
        return None, sha, f"gap result {reg['file']} does not note the gaps below {reg['near_mm']} mm (it notes {near!r})"
    return body, sha, None


def gap_state(body: dict, rel, hold) -> str:
    """'touches' | 'out of reach' | 'not measured' | 'free' for one plan at one hold (paths without a grip depth count for every hold)."""
    rows = [x for x in (body["plans"].get(rel) or {}).get("paths") or [] if x.get("grip_depth") in (None, hold)]
    if any(x.get("word") == "touches" for x in rows):
        return "touches"
    if any(x.get("word") == "out of reach" for x in rows):
        return "out of reach"
    jump = body["settings"]["jump_named_from_rad"]
    if not any(x.get("grip_depth") == hold for x in rows) or any(
            x.get("word") not in ("free", "below the planner's limit") or x.get("start_jump_rad", 0) > jump for x in rows):
        return "not measured"
    return "free"


def aim_problems(body: dict, rel, hold, data: bytes) -> list[str]:
    """Was the plan measured with its own angles (P-277), and on every path that its operations must have? data: the plan
    file's bytes."""
    p = body["plans"].get(rel) or {}
    try:
        want = _aim_check().expected(json.loads(data))
    except (ValueError, KeyError, TypeError, IndexError) as e:
        return [f"its aiming angles cannot be worked out ({type(e).__name__})"]
    got = p.get("aimed_receives")
    try:
        same = set(got) == set(want) and all(len(got[k]) == 3 and all(abs(a - b) <= AIM_TOL_DEG for a, b in zip(got[k], want[k]))
                                             for k in want)
    except (TypeError, KeyError):
        same = False
    if not same:
        return [f"measured with the angles {got}, the plan's own are {want}"]
    try:
        need = must_have(json.loads(data)["ops"], {int(k) for k in want})
    except (KeyError, TypeError) as e:
        return [f"its operations cannot be read ({type(e).__name__})"]
    rows, out = [x for x in p.get("paths") or [] if x.get("grip_depth") in (None, hold)], []
    aim = lambda x: x.get("aim") if isinstance(x.get("aim"), dict) else {}  # noqa: E731
    for k in want:
        if any(aim(x).get("hand_deg") != got[k] for x in rows if aim(x).get("receive") == int(k)):
            out.append(f"receive {k}: a path was measured with another angle")
    gone = sorted(need - {(x.get("op"), x.get("path"), aim(x).get("arm_A")) for x in rows}, key=str)
    if gone:
        out.append(f"{len(gone)} paths are missing, the first: " + "; ".join(f"step {i}, {p_}" + (f" ({w})" if w else "") for i, p_, w in gone[:4]))
    return out


def gaps_below(body: dict, trials: list) -> list[dict]:
    """The gaps below 5 mm without contact of the plans in use at their hold: plan, step, path, gap, mm; no turn of the
    cube. Raises ValueError if a row does not note them."""
    out = []
    for t in trials:
        for x in (body["plans"].get(t.get("plan")) or {}).get("paths") or []:
            if x.get("grip_depth") not in (None, t.get("hold")) or x.get("word") in ("not measured", "out of reach"):
                continue
            if not isinstance(x.get("below_5_mm"), list):
                raise ValueError(f"{t.get('plan')} step {x.get('op')}: the gap result does not note the gaps below 5 mm")
            out += [{"plan": t["plan"], "step": x.get("op"), "path": x.get("path"), "gap": g["gap"], "mm": g["mm"]}
                    for g in x["below_5_mm"]]
    return sorted(out, key=lambda g: (g["mm"], g["plan"], str(g["step"]), g["path"], g["gap"]))


def gap_problems(doc: dict, plan_root: Path, reg: dict) -> list[str]:
    """R11 on a scored list."""
    g = doc.get("gap_check")
    if not isinstance(g, dict) or set(g) != set(GAP_CHECK_FIELDS):
        return [f"R11: gap_check must give exactly {GAP_CHECK_FIELDS} (P-278)"]
    body, sha, why = read_gap_result(plan_root, reg)
    if g["result_sha256"] != sha:
        return [f"R11: the list names gap result {g['result_sha256']!r}, {reg['file']} has {sha}"] + ([f"R11: {why}"] if why else [])
    if why:
        return [f"R11: {why}"]
    probs = []
    if g["programs_sha256"] != reg["programs_sha256"]:
        probs.append(f"R11: the list names measuring programs {g['programs_sha256']!r}, registered are {reg['programs_sha256']}")
    trials = [t for t in doc.get("trials") or [] if isinstance(t, dict)]
    for t in trials:
        k, rel = f"{t.get('exp')}/{t.get('tid')}", t.get("plan")
        try:
            data = (Path(plan_root) / str(rel)).read_bytes()
            same = _sha256(data) == (body["plans"].get(rel) or {}).get("plan_sha256")
        except OSError:
            same = False
        if not same:
            probs.append(f"R11 {k}: plan {rel} is not a plan of the gap result")
        elif (s := gap_state(body, rel, t.get("hold"))) != "free":
            probs.append(f"R11 {k}: plan {rel}: {s} at hold {t.get('hold')}")
        else:
            probs += [f"R11 {k}: plan {rel}: {x}" for x in aim_problems(body, rel, t.get("hold"), data)]
    hold = {t.get("seed"): t.get("hold") for t in trials}
    for s in doc.get("skipped_draws") or []:
        if not (isinstance(s, dict) and s.get("reason") in GAP_REASONS and _int(s.get("seed")) and _int(s.get("r"))):
            continue
        d = s["seed"] + DRAW_OFFSET + DRAW_STEP * s["r"]
        rel = next((p for p, v in body["plans"].items() if v.get("draw") == d), None)
        ev = s.get("evidence") if isinstance(s.get("evidence"), dict) else {}
        if rel is None or gap_state(body, rel, hold.get(s["seed"])) != GAP_REASONS[s["reason"]]:
            probs.append(f"R11 draw {d}: listed as {s['reason']}, but the gap result does not say so")
        elif ev.get("plan_sha256") != body["plans"][rel].get("plan_sha256") or ev.get("gap_result_sha256") != sha:
            probs.append(f"R11 draw {d}: its evidence names another plan file or gap result")
    try:
        near = gaps_below(body, trials)
    except ValueError as e:
        return probs + [f"R11: {e}"]
    if g["below_5_mm"] != near:
        probs.append(f"R11: the list names {len(g['below_5_mm']) if isinstance(g['below_5_mm'], list) else g['below_5_mm']!r} "
                     f"gaps below {reg['near_mm']} mm, the gap result has {len(near)}")
    row = g["go_on_row"]
    if near and not (isinstance(row, str) and re.fullmatch(r"P-\d+", row)):
        probs.append(f"R11: {len(near)} gaps below {reg['near_mm']} mm and no DECISION_LOG row with the user's decision to go on")
    if not near and row is not None:
        probs.append(f"R11: go_on_row {row!r}, but no gap is below {reg['near_mm']} mm")
    return probs


def _log_lines(root: Path) -> list[str]:
    return (Path(root) / "docs" / "DECISION_LOG.md").read_text(encoding="utf-8").splitlines()


def log_row_problems(root: Path, row, needles: tuple) -> list[str]:
    """Is there exactly one DECISION_LOG row of that number, holding every needle? For the fill and provenance tools only;
    no scored start reads the log."""
    try:
        lines = [x for x in _log_lines(root) if x.startswith(f"| {row} |")]
    except OSError as e:
        return [f"docs/DECISION_LOG.md unreadable ({type(e).__name__})"]
    if len(lines) != 1:
        return [f"DECISION_LOG has {len(lines)} rows {row}, not one"]
    return [f"row {row} does not hold {n!r}" for n in needles if n not in lines[0]]


def gap_sentence(near: list) -> str:
    """How the user's row names what he was shown."""
    return f"Gaps below {GAP_NEAR_MM:g} mm: {len(near)}, smallest {min(g['mm'] for g in near):g} mm."


def decisions_for(root: Path, gap_sha: str) -> dict[str, list[str]]:
    """{"go on": [rows], "stop": [rows]}: every row of the log that names this gap result and holds a decision field."""
    out: dict[str, list[str]] = {"go on": [], "stop": []}
    for x in _log_lines(root):
        if x.startswith("| P-") and gap_sha in x:
            for words, what in DECISIONS.items():
                if words in x:
                    out[what].append(x.split("|")[1].strip())
    return out


def user_decision(root: Path, row, gap_sha: str, near: list) -> tuple[str | None, list[str]]:
    """What the user decided about these gaps: ("go on" | "stop", []) or (None, why the row does not say it).

    The log quotes questions word for word, so words somewhere in the row prove nothing: a "stop" row holds "go on" in its
    question. The decision is therefore a field of its own: the last words of the row's text, after a full stop or a closing
    quotation mark, and nowhere else in the row. The row also quotes question and answer, names this gap result and what the
    user was shown, and is a decision of the user himself, not his standing approval (P-214)."""
    probs = log_row_problems(root, row, (gap_sha,))
    if probs:
        return None, probs
    line = next(x for x in _log_lines(root) if x.startswith(f"| {row} |"))
    m = re.fullmatch(r"\| P-\d+ \| (.*) \| \*\*APPROVED \(USER DECISION 20\d\d-\d\d-\d\d\)\*\* \|\s*", line)
    if m is None:
        return None, [f"the status of row {row} is not **APPROVED (USER DECISION yyyy-mm-dd)**"]
    text, what = m.group(1), None
    fields = [w for w in DECISIONS for _ in range(line.count(w))]
    if len(fields) != 1 or line.count("DECISION:") != 1 or not re.search(r"""[."] """ + re.escape(fields[0]) + "$", text):
        probs.append(f"row {row} must end its text with exactly one of {' and '.join(map(repr, DECISIONS))}, as a sentence of its "
                     "own, and hold neither anywhere else")
    else:
        what = DECISIONS[fields[0]]
    if not re.search(r'Question, 20\d\d-\d\d-\d\d: "[^|]*\S[^|]*" .*Answer: "[^"|]*[^"|\s][^"|]*"', text):
        probs.append(f"row {row} does not quote the question (Question, yyyy-mm-dd: \"...\") and then the answer (Answer: \"...\")")
    said = re.findall(r"Gaps below 5 mm: (\d+), smallest (\d+(?:\.\d+)?) mm\.", text)
    if [(int(n), float(mm)) for n, mm in said] != [(len(near), min(g["mm"] for g in near))]:
        probs.append(f"row {row} must hold once what the user was shown: {gap_sentence(near)!r}")
    if re.search(r"P-214\b|standing approval", line, re.I):
        probs.append(f"row {row} names the standing approval (P-214): it does not cover this decision")
    both = decisions_for(root, gap_sha)
    if both["go on"] and both["stop"]:
        probs.append(f"rows {', '.join(both['go on'] + both['stop'])} decide differently about the same gap result")
    return (None, probs) if probs else (what, [])


# ---- the expected list (input of the compile step; no plan is compiled here) -----------------------------------------
SKELETON_CONFIG = {            # the scored list's config as decided so far (run.py config_problems checks the list's)
    "min_free_mem_gb": 2.0,    # P-200 (2): the rule on the round-2 pilot of record's peak RSS (pr2_mem_threshold.py;
                               # P-193 gave 2.0 on D10); a higher value only with its DECISION_LOG row
    "min_free_disk_gb": 5.0,   # P-189 (FRP recommendation; about 1.1 GB needed for 30 tours + 2 re-runs)
    "void_policy": "fail",     # P-183 D5
    "failure_reason_map": {"harness_exception": "OTHER", "void_start": "OTHER"},   # P-187 #8 a
    "seed_ranges": [list(SCORED_SEED_RANGE)],                                      # P-183 D3
    "workers": 1,              # P-187 #15 a (P-183 D11): scored concurrency 1
}
SKELETON_FILL = ("sequence", "plan", "fault_op")     # per trial: filled by the compile step
SKELETON_PROVENANCE_FILL = ("compiler_commit",) + tuple(f"args.{k}" for k in COMPILE_ARGS_FREE)   # R10, ditto


def tid_of(seed: int) -> str:
    """The trial id of a scored seed ("s<seed>", as the D10 pilot's trial ids)."""
    return f"s{seed}"


def skeleton(rules: dict | None = None) -> dict:
    """The scored list the rules expect, built from the rule constants only: for each block (draft §4 order) its
    sub-block's seeds in increasing order, the hold by seed parity, the block's fault, r = 0 and its draw seed (the
    compile step takes r + 1 for a skipped draw, §3.3, and lists the skip), None for SKELETON_FILL; selfcheck_rerun
    names the trials of the re-run seeds; skipped_draws is empty. Raises ValueError while a needed parameter is
    undecided or unusable, or when a sub-block does not hold exactly its block's size."""
    r = current_rules() if rules is None else rules
    need = [k for k in ("n_fault_per_tf", "hold_by_seed_parity", "seed_sub_blocks", "rerun_seeds") if r.get(k) is None]
    if need:
        raise ValueError(f"cannot build the skeleton: undecided {need}")
    probs = rule_value_problems(r)
    if probs:
        raise ValueError("cannot build the skeleton: " + "; ".join(probs))
    par, sub = r["hold_by_seed_parity"], r["seed_sub_blocks"]
    trials = []
    for b, fault in r["blocks"].items():
        lo, hi = sub[b]
        want = r["n_clean"] if fault is None else r["n_fault_per_tf"]
        if hi - lo + 1 != want:
            raise ValueError(f"sub-block {b} {lo}-{hi} holds {hi - lo + 1} seeds; the block has {want} trials")
        for s in range(lo, hi + 1):
            trials.append({"exp": b, "tid": tid_of(s), "seed": s, "hold": par["even" if s % 2 == 0 else "odd"],
                           "sequence": None, "plan": None, "fault": fault, "fault_op": None, "scored": True,
                           "draw_seed": s + DRAW_OFFSET, "r": 0})
    by_seed = {t["seed"]: t for t in trials}
    missing = [s for s in r["rerun_seeds"] if s not in by_seed]
    if missing:
        raise ValueError(f"re-run seeds {missing} are not trials of the skeleton")
    out = {"mode": "scored", "config": json.loads(json.dumps(SKELETON_CONFIG)), "skipped_draws": [], "trials": trials,
           "selfcheck_rerun": [f"{by_seed[s]['exp']}/{by_seed[s]['tid']}" for s in r["rerun_seeds"]]}
    cp = r.get("compile_provenance")
    if isinstance(cp, dict):                          # R10: compiler_commit, allowed_tag, note filled by the compile step
        out["compile_provenance"] = {
            f"{t['exp']}/{t['tid']}": {"compiler_commit": None, "allowed_set": cp["allowed_set"],
                                       "args": {**json.loads(json.dumps(cp["args"])),
                                                **{k: None for k in COMPILE_ARGS_FREE}}} for t in trials}
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("file", type=Path, nargs="?", default=SCORED_TRIALS_FILE)
    ap.add_argument("--plan-root", type=Path, default=REPO)
    ap.add_argument("--skeleton", action="store_true", help="print the expected list skeleton (JSON); writes no file")
    a = ap.parse_args(argv)
    if a.skeleton:
        print(json.dumps(skeleton(), indent=1))
        return 0
    try:
        doc = json.loads(Path(a.file).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"cannot read {a.file}: {type(e).__name__}: {e}")
        return 1
    und, probs = undecided(), list_problems(doc, a.plan_root)
    print("undecided:" + "".join(f"\n- {u}" for u in und) if und else "undecided: none")
    print("problems:" + "".join(f"\n- {p}" for p in probs) if probs else "problems: none")
    return 1 if und or probs else 0


if __name__ == "__main__":
    sys.exit(main())
