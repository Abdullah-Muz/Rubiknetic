"""D49 review R10 / decision G-24: the G6 reproducibility re-run (draft §7.6). UNSCORED; DRAFT PROPOSAL; NOT IN FORCE.

UNTESTED AGAINST REAL SIMULATION. Every test drives this module with the FAKE executor (``g6_fake_executor.py``,
replaying committed D10 records) and a deliberately non-deterministic fake; the command line refuses a real re-run
(``g6_exec.REAL_EXECUTION_ENABLED = False``).

What it does, given a finished G6 run folder ``OUT`` and its registered trials document:
  1. SELECT (``select_subset``): the re-run subset is a pure function of the registered trial list and constants fixed
     before the run (``RERUN_SUBSET_RULE``, ``RERUN_SEED``, ``RERUN_K_PER_STAGE``). Trials are grouped by stage (their
     draw-rule kind, ``STAGE_KEY``); inside each group every trial is ranked by SHA-256("seed|exp|tid") and the first k
     are taken. No record, outcome or run file is read, so the choice cannot depend on results. G-24 (i), (ii) open: these
     constants are the placeholder (strictest simple option: seeded, outcome-blind, one per stage as G-24 option a's
     count, but chosen by a fixed rule instead of by hand). ``g6_rerun.py`` is in ``g6_integrity.CODE_FILES``, so the
     constants are pinned by SHA-256 in every G6 manifest.
  2. RE-RUN (``run_rerun``): the selected trials, with the registered config, compile summaries and their own skipped
     draws, go through the same runner (``g6_exec.load_g6_trials`` + ``g6_exec.execute``) into a SEPARATE folder
     (refused if it is inside OUT, contains OUT, or is OUT), at the original manifest commit.
  3. COMPARE (``compare_runs``), every check strict (``TOLERANCES`` is empty):
       * the re-run folder passes ``g6_integrity.check_reproduced`` against the subset document (INVALID /
         RERUN_REQUIRED there -> NOT_REPRODUCED; INCOMPLETE -> INCOMPLETE);
       * manifests: gate, mode, runner, commit, compared environment keys, frozen paths, artifacts, config, compile
         summaries, D49 code SHA-256s and seed guard equal; re-run trial list = the selected subset of the original
         manifest's list (same entries, same order); skipped draws and estimates = the original's restricted to it;
       * per selected trial, the two records field by field after removing only ``HOST_FIELDS`` (host load, memory,
         wall time and start bookkeeping, which differ by construction and do not enter any criterion): every other
         leaf must be equal in its canonical JSON text (floats round-trip exactly, so this is bitwise on doubles; NaN
         and -0.0 are distinguished); JSON key order is compared too (``KEY_ORDER_COMPARED``, strict), and a record
         without a usable ``g6.execution_order`` (old format, review IR-11) is a mismatch with the format reason;
       * per array file (trace, signals): file SHA-256 equal AND decoded content equal (names, dtype, shape, raw
         bytes). Both are required: content equality explains a byte difference, it does not excuse it;
       * a selected trial without an original record (a NO_RECORD / never-started trial), or without a re-run record
         once the re-run has ended, cannot be reproduced: NOT_REPRODUCED, listed in ``no_record_cases`` apart from the
         genuine mismatches (``MISSING_ORIGINAL_RULE``; review IR-10: ``NO_RECORD_RERUN_RULE`` makes such a case
         RERUN_REQUIRED in the combined verdict, never INVALID, and says so).
     Status: NOT_REPRODUCED if any mismatch; otherwise INCOMPLETE if the re-run folder lacks a record; otherwise
     REPRODUCED. ``g6_combined.combined_verdict(..., rerun_out=DIR)`` turns a genuine mismatch into INVALID (G-24 (iii),
     P-202), a no-record case into RERUN_REQUIRED, and clears the R10 item from ``unresolved`` only on REPRODUCED.
  4. RE-ATTEMPT (``run_reattempt``, P-204 (4)(b)) and its evidence (review F1): every re-run started here logs R10
     evidence in the attempt registry (g6_integrity R10_BEGUN / R10_RECORD / R10_SEAL); the comparison of a first
     re-run is recorded there (R10_COMPARISON, ``record_comparison``, also by the ``compare`` command) before a
     re-attempt can be declared; ``reattempt_problems`` (see RERUN_REATTEMPT_CAUSES) reads that evidence, so a
     difference, once compared, cannot be hidden by renaming, emptying or deleting anything in the folder.

Why no tolerance list (``FACT``, read-only sources, nothing re-run here): the G4 executor's clean-path regressions were
bit-identical every time they were checked with ``experiments/D28_g4_planner/cmp_prefix.py`` (trace and every signal
array equal): D46 ``experiments/D46_c2c_check/README.md:8`` (trace 1 array, signals 407 arrays, 0 diffs against two
references); D28 ``experiments/D28_g4_planner/README.md:83`` (409 signal arrays), ``:186`` (407), ``:314-331`` (TF2 120
arrays, TF5 reruns, 193,262 steps with identical per-step ctrl hashes); D42 ``experiments/D42_carry_fixes/README.md:44-62``
(the acceptance procedure). Also ``FACT`` (checked 2026-12-19 in WSL, numpy 2.5.4): ``np.savez_compressed`` writes the
fixed zip time 1980-01-01, so equal arrays give equal ``.npz`` bytes under one environment. ``ASSUMPTION``: the
evidence covers prefixes to handoff 5 and fault tours of about 9-22 ops on one machine, never a 50-100-op G6 solve; a
full-length tour may still diverge (thread scheduling is pinned to 1 thread by the runner). A tolerance may only be
added before the G6 freeze with evidence; a mismatch in a registered re-run makes the run INVALID (G-24 (iii), P-202)
and starts an RCA, never a tolerance chosen afterwards.

Known limit (``INFERENCE``, open under G-24): the subset document keeps only its own trials' skipped draws, so in
scored mode ``g6_draws``' skip-fraction stop rule (PH-13) is evaluated on the subset; a scored re-run with any skipped
draw may be refused by it. Scored re-runs are refused anyway until ``G6_FROZEN``.

Usage (WSL, worktree root, PYTHONPATH=src):
  python experiments/D49_g6_offline/g6_rerun.py select --trials FILE
  python experiments/D49_g6_offline/g6_rerun.py run --out OUT --rerun-out DIR --trials FILE   # refused (real start)
  python experiments/D49_g6_offline/g6_rerun.py compare --out OUT --rerun-out DIR --trials FILE [--base DIR]
Exit codes (compare): 0 REPRODUCED, 1 INCOMPLETE, 4 NOT_REPRODUCED; (run) 2 refused.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import io
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import g6_exec as X  # noqa: E402
import g6_integrity as GI  # noqa: E402
import g6_verdict as V  # noqa: E402

from rubiknetic.g6 import recolour as RCL  # noqa: E402
from rubiknetic.g6 import record_order as RORD  # noqa: E402

R4 = X.R4                                            # G4 runner, read-only (file layout helpers)
Refusal = X.Refusal

# ---- G-24 (i), (ii), (iv) placeholders, (iii) decided P-202 (fixed before the run, pinned by the code SHA-256) -----
RERUN_SUBSET_RULE = "sha256_rank_per_stage"
RERUN_SEED = "g6-r10-subset-v1"     # a selection key, not a simulation seed (hashed with exp / tid only)
RERUN_K_PER_STAGE = 1               # G-24 option a: 2 trials for a two-stage block, one per stage
STAGE_KEY = V.STAGE_KEY             # stage = the trial's draw-rule kind; ONE key with the verdict's k/N (review IR-3)
MISSING_ORIGINAL_RULE = "not_reproduced"   # a selected trial without an original record cannot be reproduced
# what a genuine NOT_REPRODUCED mismatch does to the combined verdict: G-24 (iii) DECIDED (P-202, 2026-12-19) =
# "invalid_run", as the G4 precedent P-188 X-2 b (DECISION_LOG line 267, "a non-identical result is INVALID")
RERUN_MISMATCH_RULES = ("rerun_required", "invalid_run")
RERUN_MISMATCH_RULE = "invalid_run"
TOLERANCES: dict = {}               # none: every compared field and array bitwise (see the module docstring)
# Review IR-11: execution order is carried by g6.execution_order (lists, compared position by position like every other
# leaf); a record without a usable order block (old format) is a mismatch with the format reason. JSON key order no
# longer carries meaning, but stays compared (strict default; a re-run of the same executor writes the same order).
KEY_ORDER_COMPARED = True
# Review IR-10 / G-24 (iv), option b adopted P-215: "next_in_stage_ranking" re-runs, instead of a selected trial
# without an ORIGINAL record (NO_RECORD / never started; counted as a failed solve), the next trial of the same stage's
# ranking that HAS one (select_for_rerun: presence, checked against the ledger); the skipped trial stays a failure in
# k/N. Code default stays "rerun_required" (a: it stays selected, "not reproduced (no record)", combined
# RERUN_REQUIRED, never INVALID) until (iv) b passes a second independent review (P-215). A re-run that ENDS without
# a record is a no-record case under both rules (RERUN_REQUIRED, never INVALID, even under "invalid_run").
NO_RECORD_RERUN_RULES = ("rerun_required", "next_in_stage_ranking")
NO_RECORD_RERUN_RULE = "rerun_required"
# a harness-exception record's traceback carries file paths and line numbers of the host checkout; it is compared on
# its last line (exception type and message); every other field stays bitwise (review IR-10, G-24 (iv))
HARNESS_EXCEPTION_COMPARED = "last_line"
# record fields that differ between two executions by construction and enter no criterion (G4 criteria / g6_verdict
# read none of them): host load and memory at the start, peak RSS, wall time, memory wait, load-error retries (before
# the first control step), and the start bookkeeping (start number, HEAD at that start). manifest_commit is compared.
HOST_FIELDS = ("wall_s", "loadavg_start", "free_mem_gb_start", "peak_rss_mb", "mem_wait", "load_retries", "start_k",
               "start_head")
HOST_FIELDS_G6 = ("over_per_solve_wall_cap",)        # rec["g6"]: derived from wall_s
MANIFEST_EQUAL = ("gate", "mode", "runner", "status", "commit", "frozen_paths", "artifacts", "config",
                  "compile_summaries", "g6_code_sha256", "seed_guard")
STATUSES = ("REPRODUCED", "INCOMPLETE", "NOT_REPRODUCED")
EXIT = {"REPRODUCED": 0, "INCOMPLETE": 1, "NOT_REPRODUCED": 4}

# ---- P-204 (4)(b), DECIDED 2026-12-19 (G-24 with G-30): ONE declared re-attempt of an R10 re-run --------------------
# Allowed only when (1) the first re-run failed its OWN folder integrity check or the manifest comparison, and every
# one of those problems falls under one of the pre-listed procedural causes below, each matched by a fixed
# pattern on the problem text (nothing matched = not allowed); (2) the first re-run, compared as a FINISHED attempt
# (review F1), shows no record, array or leftover difference from the original in that comparison or in any comparison
# of it recorded in the registry (a real difference makes the run INVALID: G-24 (iii), P-202); every selected trial
# with ANY sign of having begun (the registry's R10_BEGUN / R10_RECORD lines, BEGUN / LEDGER lines, any file named for
# it anywhere in the folder) has a record that was compared and found equal and still has the SHA-256s the runner
# logged when it wrote it; every leftover of a selected trial decodes and equals the original (strict: one that cannot
# be compared blocks); for host_interruption_before_first_record no trial began at all (registry evidence, not the
# folder's); otherwise no selected trial lacks a record; the folder still holds every file of its last R10_SEAL and
# exactly the files of its last recorded comparison, which precedes the re-attempt (a missing folder blocks, except an
# interruption with no evidence at all); the first re-run's declaration has r10_log (started by g6_rerun); (3) the
# declared causes are exactly the causes found; (4) it is declared in the hash-chained, anchored attempt registry
# BEFORE it starts (g6_integrity.REATTEMPT_KIND line, attempt 2 of 2 over the subset list); a second re-attempt is
# refused (g6_integrity.REATTEMPT_MAX). Both attempts are reported in every R10 comparison and every combined verdict
# given a re-run folder (the primary verdict has no R10 part). The causes are derived from the brief §8.1 P202-Q2
# cases; none can follow from an outcome. Deliberately NOT listed: a missing or hand-edited record / ledger / array
# (could hide a difference), a broken registry chain, a repeat attempt, a re-run folder whose integrity check does not
# reproduce (RERUN_REQUIRED), a no-record case (G-24 (iv)). A "foreign directory" stays a stray-file problem only
# because its content is opened: a file in it named for a selected trial is compared like a leftover (review F1).
REATTEMPT_RULE = "one_declared_reattempt_for_listed_procedural_causes"
RERUN_REATTEMPT_CAUSES: dict[str, tuple[str, tuple[str, ...]]] = {
    "stray_or_partial_file": (
        "a file or directory in the re-run folder that the procedure does not produce, or a temporary / orphaned file "
        "left by a cut write (any of them that still decodes is compared with the original first)",
        (r"foreign file: ", r"foreign directory: ", r"temporary file at verdict time: ", r"unlogged file in _interrupted/: ",
         r"array file without its record: ")),
    "wrong_launch_argument": (
        "the re-run was launched from another checkout or environment than the original: its manifest's D49 code "
        "SHA-256s or compared environment keys (library versions, thread settings) differ. A launch with another "
        "trials file, subset or mode is declared over another registered list and is NOT covered (refused)",
        (r"manifest g6_code_sha256 differs$", r"manifest environment\.[\w.]+ differs: ",
         r"D49 code differs from the manifest: ")),
    "host_interruption_before_first_record": (
        "the host stopped the re-run's first start before any trial began, leaving a folder that cannot be resumed; "
        "established from the attempt registry (no R10_BEGUN, R10_RECORD or R10_SEAL line of the attempt), not from "
        "the folder, which must also show no record, BEGUN line or trial file (review F1)",
        (r"no manifest$", r"manifest does not parse or has no trial list$", r"run folder carries no attempt id ",
         r"STARTS\.txt line \d+ does not parse$", r"STARTS line \d+: not a JSON object")),
}


def _canon(x) -> str:
    return json.dumps(x, sort_keys=True, separators=(",", ":"))


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _load_doc(trials) -> dict:
    return json.loads(Path(trials).read_text(encoding="utf-8")) if isinstance(trials, (str, Path)) else trials


# --------------------------------------------------------------------------------------------------------- 1 select
def rank_key(seed: str, t: dict) -> str:
    return _sha(f"{seed}|{t['exp']}|{t['tid']}".encode())


def stage_of(t: dict) -> str:
    return V.stage_of(t)                # the verdict's stage function (review IR-3: R10 groups as k/N does)


def select_subset(doc: dict, seed: str = RERUN_SEED, k: int = RERUN_K_PER_STAGE) -> dict:
    """The re-run subset of a registered trials document: per stage (draw-rule kind, in order of first appearance),
    the k trials with the smallest SHA-256(seed|exp|tid). Reads only the trial list. Returns {rule, seed, k, stages:
    {stage: [tid ...]}, tids: [tid ...] in registered order, ranking: {tid: key}}. ``seed`` / ``k`` overrides are for
    tests; a registered re-run uses the constants."""
    if not isinstance(k, int) or isinstance(k, bool) or k < 1:
        raise ValueError(f"k must be an int >= 1, got {k!r}")
    trials = [t for t in doc.get("trials") or [] if isinstance(t, dict)]
    groups: dict[str, list[dict]] = {}
    for t in trials:
        groups.setdefault(stage_of(t), []).append(t)
    chosen, stages, ranking = set(), {}, {}
    for st, ts in groups.items():
        ranked = sorted(ts, key=lambda t: (rank_key(seed, t), t["exp"], t["tid"]))
        stages[st] = [t["tid"] for t in ranked[:k]]
        for t in ranked[:k]:
            chosen.add((t["exp"], t["tid"]))
            ranking[t["tid"]] = rank_key(seed, t)
    return {"rule": RERUN_SUBSET_RULE, "seed": seed, "k_per_stage": k, "stage_key": ".".join(STAGE_KEY),
            "stages": stages, "tids": [t["tid"] for t in trials if (t["exp"], t["tid"]) in chosen],
            "keys": sorted(chosen, key=lambda e: [t["tid"] for t in trials].index(e[1])), "ranking": ranking}


def subset_document(doc: dict, sel: dict) -> dict:
    """The registered document restricted to the selected trials (same mode, config, compile summaries; skipped
    draws of the selected trials' seeds only)."""
    keys = {tuple(x) for x in sel["keys"]}
    d = copy.deepcopy(doc)
    d["trials"] = [t for t in d.get("trials") or [] if isinstance(t, dict) and (t["exp"], t["tid"]) in keys]
    seeds = {t["seed"] for t in d["trials"]}
    d["skipped_draws"] = [s for s in d.get("skipped_draws") or [] if isinstance(s, dict) and s.get("seed") in seeds]
    return d


def has_original_record(out, t: dict) -> bool:
    """G-24 (iv) b: whether the original run folder holds trial ``t``'s record file. Presence only (the predicate
    ``_compare_one`` uses for "no original record"); the file is never opened, so no outcome is read."""
    return R4.record_path(Path(out), (t["exp"], t["tid"])).exists()


def original_ended(out, original_stopped: str | None = None) -> bool:
    """The original run can no longer resume: MAX_STARTS starts used, or the operator states a stop (RUN_STOP_REASONS),
    as ``g6_exec.run_verdict`` decides it."""
    if original_stopped is not None and original_stopped not in X.RUN_STOP_REASONS:
        raise ValueError(f"original_stopped {original_stopped!r} not in {X.RUN_STOP_REASONS}")
    return original_stopped is not None or len(R4.read_lines(Path(out) / R4.STARTS)) >= X.MAX_STARTS


def select_for_rerun(doc: dict, out=None, seed: str = RERUN_SEED, k: int = RERUN_K_PER_STAGE, rule: str | None = None,
                     *, require_ended: bool = False, original_stopped: str | None = None) -> dict:
    """The R10 re-run subset of record (every selection site uses this step). ``rule`` (default: the module's
    NO_RECORD_RERUN_RULE, read at call time):
      * "rerun_required" (G-24 (iv) a, the code default until (iv) b is reviewed, P-215): exactly ``select_subset``;
        nothing but the trial list is read;
      * "next_in_stage_ranking" (G-24 (iv) b, adopted P-215): the same per-stage SHA-256 ranking under the same key;
        in each stage the first k trials whose ORIGINAL record file exists in ``out`` are taken: a trial ranked ahead
        of them without an original record (a NO_RECORD / never-started trial, counted as a failed solve; a failed
        solve WITH a record is never skipped) is skipped and the next trial in that ranking THAT HAS A RECORD is
        re-run instead (a chain, review F4). Only the presence of record files is read (``has_original_record``),
        never their content; the callers that start a re-run first check that presence agrees with the original's
        ledger (``original_record_problems``, review F1). The skipped trial stays a failure in k/N: b is refused
        unless both G-27 counting rules are "count_as_failure" (``g27_problems``, review F2). A stage with fewer than
        k recorded trials fills its remaining places with its first-ranked trials without a record (rule a for those
        places: no-record cases, RERUN_REQUIRED, never INVALID), is listed in ``stages_without_record`` and stated;
        a trial it passes over is listed in ``skipped_no_record`` like any other (review F3).
    ``require_ended`` (the re-run starts, not the comparison): under b, a substitution is refused (Refusal) while the
    original run can still resume (``original_ended``), because a later record would change the subset of record.
    ``original_stopped`` is a bare statement here; the re-run steps make it durable first (``settle_original_stop``).
    Under b the result adds ``no_record_rule``, ``skipped_no_record`` {stage: [tid ...]}, ``substitutions``
    [{stage, skipped, taken}] and ``stages_without_record``; the other fields are as ``select_subset``'s."""
    rule = NO_RECORD_RERUN_RULE if rule is None else rule
    if rule not in NO_RECORD_RERUN_RULES:
        raise ValueError(f"no-record rule {rule!r} not in {NO_RECORD_RERUN_RULES}")
    base = select_subset(doc, seed, k)
    if rule == "rerun_required":
        return base
    if out is None:
        raise ValueError("G-24 (iv) b (next_in_stage_ranking) needs the original run folder")
    g27 = g27_problems()
    if g27:
        raise ValueError("G-24 (iv) b refused (review F2): " + "; ".join(g27))
    trials = [t for t in doc.get("trials") or [] if isinstance(t, dict)]
    groups: dict[str, list[dict]] = {}
    for t in trials:
        groups.setdefault(stage_of(t), []).append(t)
    chosen, stages, ranking, skipped, subs, short = set(), {}, {}, {}, [], []
    for st, ts in groups.items():
        ranked = sorted(ts, key=lambda t: (rank_key(seed, t), t["exp"], t["tid"]))
        rec = [t for t in ranked if has_original_record(out, t)]
        take = rec[:k]
        if len(take) < k:
            short.append(st)
            take += [t for t in ranked if t not in take][:k - len(take)]
        take_ids = {(t["exp"], t["tid"]) for t in take}
        last = max(ranked.index(t) for t in take)
        skip = [t for t in ranked[:last + 1] if (t["exp"], t["tid"]) not in take_ids]       # review F3: short too
        stages[st] = [t["tid"] for t in sorted(take, key=ranked.index)]
        for t in take + skip:
            ranking[t["tid"]] = rank_key(seed, t)
        chosen |= take_ids
        if skip:
            skipped[st] = [t["tid"] for t in skip]
            subs.append({"stage": st, "skipped": skipped[st], "taken": [t["tid"] for t in take
                                                                         if t["tid"] not in base["stages"][st]]})
    if subs and require_ended and not original_ended(out, original_stopped):
        raise Refusal(f"refusing the R10 selection under G-24 (iv) b: trial(s) {[s['skipped'] for s in subs]} have no "
                      f"original record and the original run {out} can still resume (fewer than {X.MAX_STARTS} starts "
                      "and no stated stop), so the subset of record is not fixed yet")
    order = [t["tid"] for t in trials]
    return {**base, "stages": stages, "tids": [t["tid"] for t in trials if (t["exp"], t["tid"]) in chosen],
            "keys": sorted(chosen, key=lambda e: order.index(e[1])), "ranking": ranking, "no_record_rule": rule,
            "skipped_no_record": skipped, "substitutions": subs, "stages_without_record": short}


def substitution_statement(sel: dict) -> str | None:
    """G-24 (iv) b: the sentence every comparison and combined verdict carries when a substitution happened, or when a
    stage has fewer than k recorded trials (review F3)."""
    subs, short = sel.get("substitutions") or [], sel.get("stages_without_record") or []
    if not (subs or short):
        return None
    text = "R10 re-run subset under NO_RECORD_RERUN_RULE = 'next_in_stage_ranking' (G-24 (iv) b, P-215): "
    if subs:
        parts = "; ".join(f"stage {s['stage']}: {s['skipped']} -> {s['taken']}" for s in subs)
        text += (f"selected trial(s) without an original record were replaced by the next trial in the same stage's "
                 f"SHA-256 ranking that has a record ({parts}); the replaced trial(s) stay a failure in k/N, by this "
                 "rule fixed before the run")
    if short:
        text += ("; " if subs else "") + (
            f"stage(s) {short} have fewer than k = {sel.get('k_per_stage')} trials with an original record: their "
            "remaining places keep the first-ranked trials without a record (no-record cases: RERUN_REQUIRED, never "
            "INVALID; the run stays non-final for R10)")
    return text


def g27_problems() -> list[str]:
    """Review F2: rule b re-runs another trial instead of a skipped one only if the skipped trial stays a failure in
    k/N, i.e. both G-27 counting rules of g6_verdict count a trial without a record as a failure."""
    return [f"g6_verdict.{n} = {getattr(V, n)!r}: under it a skipped trial would leave N instead of failing in k/N; "
            "rule b needs 'count_as_failure'" for n in ("NO_RECORD_RULE", "NEVER_STARTED_AT_END_RULE")
            if getattr(V, n) != "count_as_failure"]


# ---------------------------------------------------- review F1: guards around the record-aware selection (rule b)
def original_attempt_id(out) -> str | None:
    """The original run's attempt id (its STARTS line 1), or None."""
    try:
        starts = R4.read_lines(Path(out) / R4.STARTS)
    except (OSError, ValueError, Refusal):
        return None
    return starts[0].get("attempt_id") if starts and isinstance(starts[0], dict) else None


def original_identity(out, reg: dict) -> dict:
    """What an R10 declaration names as its original run (review F1 part 1): attempt id, registered list SHA-256 and
    folder. R10 attempts are counted per original run, whatever subset each one re-ran."""
    return {"original_attempt_id": original_attempt_id(out), "original_list_sha256": GI.registered_list_sha256(reg),
            "original_folder": str(Path(out).resolve())}


def is_r10_of(line: dict, ident: dict) -> bool:
    of = line.get("r10_of")
    if not isinstance(of, dict):
        return False
    if ident.get("original_attempt_id") is not None:
        return of.get("original_attempt_id") == ident["original_attempt_id"]
    return of.get("original_folder") == ident.get("original_folder")


def r10_original_lines(lines: list[dict], ident: dict, sub: dict) -> list[dict]:
    """Every R10 attempt declaration over this original run: lines naming it (``r10_of``), plus R10 lines
    (``r10_log``) over the same subset list (rule a's accounting), never the original's own; in registry order."""
    sha = GI.registered_list_sha256(sub)
    return [x for x in lines if "attempt_id" in x and "registered_list_sha256" in x
            and x.get("attempt_id") != ident.get("original_attempt_id")
            and (is_r10_of(x, ident) or (x.get("registered_list_sha256") == sha and x.get("r10_log")))]


def original_record_problems(out, registry=None, lines: list[dict] | None = None) -> list[str]:
    """Review F1 part 3 (rule b): "has an original record" is decided from the original's bookkeeping. The original's
    manifest must parse, its STARTS hash chain hold, every LEDGER line have its record file with the ledgered SHA-256,
    and every record file of a manifest trial have a LEDGER line. Any disagreement refuses the selection (a withheld,
    restored, padded or hand-made file would otherwise choose the re-run trial).
    REVIEW2 C1: with the attempt registry (``registry`` or its parsed ``lines``), every record logged there for the
    original's attempt must still exist with its logged SHA-256s (``g6_integrity.logged_record_problems``), so a record
    deleted together with its arrays and LEDGER line is found."""
    out = Path(out)
    man = out / R4.MANIFEST
    try:
        manifest = json.loads(man.read_text(encoding="utf-8"))
        ledger = R4.read_lines(out / R4.LEDGER)
    except (OSError, ValueError, Refusal) as e:
        return [f"original bookkeeping unreadable ({type(e).__name__}): manifest / LEDGER"]
    sp = out / R4.STARTS
    probs = list(R4.starts_chain_problems(sp.read_bytes() if sp.exists() else b"", man.read_bytes(), "scored")[0])
    try:
        probs += R4.ledger_problems(out, manifest) + R4.ledger_hash_problems(out)
    except (KeyError, TypeError, ValueError) as e:
        probs.append(f"original LEDGER malformed ({type(e).__name__})")
    led = {(x.get("exp"), x.get("tid")) for x in ledger if isinstance(x, dict)}
    probs += [f"record {R4.key_of(t)} exists without a LEDGER line" for t in manifest.get("trials") or []
              if R4.record_path(out, R4.key_of(t)).exists() and R4.key_of(t) not in led]
    if lines is None and registry is not None:
        lines = GI.read_registry(Path(registry))
    if lines is not None:
        probs += GI.logged_record_problems(out, lines, original_attempt_id(out))
    return [f"original bookkeeping (review F1): {p}" for p in probs]


def recorded_original_stop(registry, out) -> dict | None:
    """The stop of the original run recorded in the attempt registry (review F1 part 4), or None."""
    return GI.recorded_stop(GI.read_registry(Path(registry)), original_attempt_id(out))


def settle_original_stop(registry, out, original_stopped: str | None, record: bool = True) -> str | None:
    """Review F1 part 4: a stated stop of the original is made durable before it is used. A stop stated here is
    written to the attempt registry (``g6_integrity.declare_stop``) unless the same stop is already recorded; after
    that ``g6_exec.execute`` refuses every resume of the original and the verdicts use the recorded stop. A stated stop
    that contradicts a recorded one, or one for an original without an attempt id, is refused. Returns the effective
    stop (recorded or just recorded) or None. REVIEW2 C3: with ``record`` False nothing is written (the stop is checked
    and returned; ``record_original_stop`` writes it once every other check has passed)."""
    if original_stopped is not None and original_stopped not in X.RUN_STOP_REASONS:
        raise ValueError(f"original_stopped {original_stopped!r} not in {X.RUN_STOP_REASONS}")
    rec = recorded_original_stop(registry, out)
    if rec is not None:
        if original_stopped is not None and original_stopped != rec.get("reason"):
            raise Refusal(f"refusing: the original's stop is recorded as {rec.get('reason')!r} (registry seq "
                          f"{rec.get('seq')}), not {original_stopped!r}")
        return rec.get("reason")
    if original_stopped is None:
        return None
    aid = original_attempt_id(out)
    if aid is None:
        raise Refusal("refusing: a stop can only be recorded for an original with an attempt id (STARTS line 1)")
    if record:
        GI.declare_stop(Path(registry), out, aid, original_stopped, R4._now())
    return original_stopped


def record_original_stop(registry, out, stopped: str | None) -> dict | None:
    """REVIEW2 C3: writes the stated stop of the original (checked earlier by ``settle_original_stop(..., record=False)``)
    unless it is already recorded; called last, immediately before the R10 declaration. Returns the line written."""
    if stopped is None or recorded_original_stop(registry, out) is not None:
        return None
    settle_original_stop(registry, out, stopped)
    return recorded_original_stop(registry, out)


def selection_record(sel: dict, rule: str, stopped: str | None, out) -> dict:
    """Review F1 part 2: what the R10 declaration line records about its selection, before the re-run starts."""
    try:
        n_starts = len(R4.read_lines(Path(out) / R4.STARTS))
    except (OSError, ValueError, Refusal):
        n_starts = None
    return {"no_record_rule": rule, "keys": [list(x) for x in sel["keys"]], "tids": list(sel["tids"]),
            "skipped_no_record": sel.get("skipped_no_record") or {}, "substitutions": sel.get("substitutions") or [],
            "stages_without_record": sel.get("stages_without_record") or [], "original_starts_used": n_starts,
            "original_stopped": stopped}


def r10_guard_problems(out, rerun_out, sel: dict, sub: dict, ident: dict, lines: list[dict]) -> list[str]:
    """Review F1 at comparison time: (part 1) more than one ordinary R10 attempt over this original run (any subset):
    only the first is the R10 result, the given folder must be it (or the declared P-204 re-attempt, checked by the
    caller), and a later one is a repeat (no best-of; G-30); (part 2) the selection recorded in the given folder's
    declaration must equal the selection now, including the rule; (part 3, rule b) the original's bookkeeping."""
    probs = []
    rule = sel.get("no_record_rule", "rerun_required")
    olines = r10_original_lines(lines, ident, sub)
    ordinary = [x for x in olines if x.get("kind") != GI.REATTEMPT_KIND]
    given = Path(rerun_out).resolve()
    declared = [x for x in olines if Path(str(x.get("folder"))).resolve() == given]
    if len(ordinary) > 1 and not (declared and declared[0] is ordinary[0]):
        probs.append(f"R10 attempts are counted per original run (review F1): {len(ordinary)} ordinary R10 re-run "
                     f"attempts over original {ident.get('original_attempt_id')} "
                     f"({[x.get('folder') for x in ordinary]}); only the first ({ordinary[0].get('folder')}) is the "
                     "R10 result, and a further attempt over any subset is a repeat (no best-of; G-30)")
    decl = declared[0] if declared else None
    if decl is None and rule != "rerun_required":       # REVIEW2 R2-9: under b the given folder must be a named R10 one
        own = [x for x in lines if "attempt_id" in x and "registered_list_sha256" in x
               and Path(str(x.get("folder"))).resolve() == given]
        if own and not (isinstance(own[0].get("r10_of"), dict) and isinstance(own[0].get("r10_selection"), dict)):
            probs.append("R10 declaration of the given re-run folder carries no r10_of / r10_selection (REVIEW2 R2-9): "
                         "under rule b every R10 re-run is started by g6_rerun, which names the original and records "
                         "the selection")
    if decl is not None:
        rs = decl.get("r10_selection")
        if not isinstance(rs, dict):
            if rule != "rerun_required":
                probs.append("R10 declaration carries no recorded selection (review F1): required under rule b")
        elif rs.get("no_record_rule") != rule or rs.get("keys") != [list(x) for x in sel["keys"]]:
            probs.append(f"R10 selection recorded at the re-run's declaration (rule {rs.get('no_record_rule')!r}, "
                         f"trials {rs.get('tids')}) != the selection now (rule {rule!r}, trials {sel['tids']}) "
                         "(review F1)")
    if rule != "rerun_required":
        probs += original_record_problems(out, lines=lines)
    return probs


# --------------------------------------------------------------------------------------------------------- 2 re-run
def folder_problems(out: Path, rerun_out: Path) -> list[str]:
    a, b = Path(out).resolve(), Path(rerun_out).resolve()
    probs = []
    if a == b:
        probs.append("the re-run folder is the original run folder")
    elif a in b.parents:
        probs.append("the re-run folder is inside the original run folder (its files would make that run INVALID)")
    elif b in a.parents:
        probs.append("the original run folder is inside the re-run folder")
    return probs


def run_rerun(out, trials, rerun_out, *, executor, base: Path = X.REPO, env: dict, head: str,
              seed: str = RERUN_SEED, k: int = RERUN_K_PER_STAGE, original_stopped: str | None = None,
              **execute_kw) -> dict:
    """Re-executes the selected trials of the finished run ``out`` into ``rerun_out`` through ``g6_exec.execute``
    (in tests: the fake executor). Commit = the original manifest's commit. Raises Refusal / Interrupted / CapReached
    as ``execute``. Selection: ``select_for_rerun`` (G-24 (iv) b refuses a substitution while the original can still
    resume; ``original_stopped``: the operator states the original run's stop, as RUN_STOP_REASONS, made durable in
    the attempt registry first, ``settle_original_stop``). Under b the original's bookkeeping must agree with its files
    (``original_record_problems``). The declaration names the original run and records the selection and the rule
    (review F1 parts 1-2). Returns {selection, written}."""
    out, rerun_out = Path(out), Path(rerun_out)
    probs = folder_problems(out, rerun_out)
    man_p = out / R4.MANIFEST
    if not man_p.exists():
        probs.append(f"no manifest in {out} (not a G6 run folder)")
    if probs:
        raise Refusal("refusing re-run: " + "; ".join(probs))
    manifest = json.loads(man_p.read_text(encoding="utf-8"))
    if manifest.get("gate") != "G6":
        raise Refusal(f"refusing re-run: manifest gate {manifest.get('gate')!r} is not G6")
    reg = _load_doc(trials)
    registry = Path(execute_kw.get("attempt_registry") or GI.registry_path(base))
    sel, r10 = guarded_selection(out, reg, registry, seed, k, original_stopped, record_stop=False)
    doc, info = X.load_g6_trials(subset_document(reg, sel), base=base)
    stopped = r10["r10_selection"]["original_stopped"]
    # review F1: every R10 re-run logs its begun trials, records and end-of-start folder state in the attempt registry;
    # REVIEW2 C3: a stated stop of the original is written only after every check of execute, just before the declaration
    n = X.execute(rerun_out, doc, info, manifest["commit"], env, head, executor=executor, r10_log=r10,
                  before_declare=lambda: record_original_stop(registry, out, stopped), **execute_kw)
    return {"selection": sel, "written": n}


def guarded_selection(out, reg: dict, registry, seed: str = RERUN_SEED, k: int = RERUN_K_PER_STAGE,
                      original_stopped: str | None = None, record_stop: bool = True) -> tuple[dict, dict]:
    """(selection, declaration fields) for a re-run start (review F1): the original's stop checked, under rule b its
    bookkeeping checked (with the records logged in the attempt registry, REVIEW2 C1), the selection made with
    require_ended, and the fields every R10 declaration carries: the original run named (``r10_of``) and the selection
    with its rule (``r10_selection``). REVIEW2 C3: a stated stop is written only once all of that has passed, and
    only with ``record_stop`` (run_rerun / run_reattempt pass False and write it immediately before the declaration)."""
    out = Path(out)
    rule = NO_RECORD_RERUN_RULE
    stopped = settle_original_stop(registry, out, original_stopped, record=False)
    if rule != "rerun_required":
        bp = original_record_problems(out, registry)
        if bp:
            raise Refusal("refusing the R10 selection under G-24 (iv) b: " + "; ".join(bp))
    sel = select_for_rerun(reg, out, seed, k, rule, require_ended=True, original_stopped=stopped)
    fields = {"r10_of": original_identity(out, reg), "r10_selection": selection_record(sel, rule, stopped, out)}
    if record_stop:
        record_original_stop(registry, out, stopped)
    return sel, fields


# -------------------------------------------------------------------------------------------------------- 3 compare
def leaf_diffs(a, b, path: str = "", out: list | None = None, limit: int = 50) -> list[str]:
    """Paths where the canonical JSON of two values differs (dict keys, list positions, leaves)."""
    out = [] if out is None else out
    if len(out) >= limit:
        return out
    if isinstance(a, dict) and isinstance(b, dict):
        if KEY_ORDER_COMPARED and set(a) == set(b) and list(a) != list(b):   # review IR-11 (strict; see constant)
            out.append(f"{path or '<record>'}: key order differs (original {list(a)[:5]} vs re-run {list(b)[:5]})")
        for key in sorted(set(a) | set(b), key=str):
            p = f"{path}.{key}" if path else str(key)
            if key not in a or key not in b:
                out.append(f"{p}: only in {'re-run' if key not in a else 'original'}")
            else:
                leaf_diffs(a[key], b[key], p, out, limit)
        return out
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            leaf_diffs(x, y, f"{path}[{i}]", out, limit)
        return out
    if _canon(a) != _canon(b):
        out.append(f"{path}: original {_canon(a)[:60]} != re-run {_canon(b)[:60]}")
    return out


def comparable(rec: dict) -> dict:
    r = {k: v for k, v in rec.items() if k not in HOST_FIELDS}
    if HARNESS_EXCEPTION_COMPARED == "last_line" and isinstance(r.get("harness_exception"), str):
        lines = [x for x in r["harness_exception"].splitlines() if x.strip()]
        r["harness_exception"] = {"last_line": lines[-1] if lines else ""}
    if isinstance(r.get("g6"), dict):
        r["g6"] = X.CR.comparable_block({k: v for k, v in r["g6"].items() if k not in HOST_FIELDS_G6})
        if isinstance(r["g6"].get("camera"), dict):    # the file name of a plan made during the run holds its attempt; its operations are compared
            r.pop("plan", None)
    return r


def npz_content(data: bytes) -> tuple[dict | None, str | None]:
    import numpy as np
    try:
        with np.load(io.BytesIO(data), allow_pickle=False) as z:
            return {n: (z[n].dtype.str, list(z[n].shape), _sha(z[n].tobytes())) for n in z.files}, None
    except MemoryError:
        raise                                          # says nothing about the file
    except Exception as e:  # noqa: BLE001             object arrays need pickle: not decoded (bytes still compared). A cut file: errors of the zip format, of zlib, of Python's tokenizer
        return None, f"{type(e).__name__}: {e}"


def array_diffs(a: bytes, b: bytes, tag: str) -> list[str]:
    """File bytes (SHA-256) and decoded content (names, dtype, shape, raw bytes) must both be equal."""
    d = []
    if _sha(a) != _sha(b):
        d.append(f"{tag}: file SHA-256 differs")
    ca, ea = npz_content(a)
    cb, eb = npz_content(b)
    if ca is None or cb is None:
        if _sha(a) != _sha(b):
            d.append(f"{tag}: content not decodable without pickle ({ea or eb}); bytes differ")
        return d
    for n in sorted(set(ca) | set(cb)):
        if n not in ca or n not in cb:
            d.append(f"{tag}: array {n} only in {'re-run' if n not in ca else 'original'}")
        elif ca[n] != cb[n]:
            what = [w for w, x, y in zip(("dtype", "shape", "bytes"), ca[n], cb[n]) if x != y]
            d.append(f"{tag}: array {n} differs ({', '.join(what)})")
    return d


def manifest_diffs(mo: dict, mr: dict, sel: dict) -> list[str]:
    d = []
    for f in MANIFEST_EQUAL:
        if _canon(mo.get(f)) != _canon(mr.get(f)):
            d.append(f"manifest {f} differs")
    eo, er = mo.get("environment") or {}, mr.get("environment") or {}
    for key in R4.ENV_COMPARED:
        if _canon(eo.get(key)) != _canon(er.get(key)):
            d.append(f"manifest environment.{key} differs: {eo.get(key)!r} != {er.get(key)!r}")
    keys = {tuple(x) for x in sel["keys"]}
    want = [t for t in mo.get("trials") or [] if (t.get("exp"), t.get("tid")) in keys]
    if len(want) != len(keys):
        d.append(f"selected trials missing from the original manifest: "
                 f"{sorted(k[1] for k in keys - {(t.get('exp'), t.get('tid')) for t in want})}")
    if _canon(mr.get("trials")) != _canon(want):
        d.append("re-run trial list != the selected subset of the original manifest's trial list")
    seeds = {t.get("seed") for t in want}
    if _canon(mr.get("skipped_draws")) != _canon([s for s in mo.get("skipped_draws") or []
                                                   if isinstance(s, dict) and s.get("seed") in seeds]):
        d.append("re-run skipped draws != the original's restricted to the subset")
    tids = {t.get("tid") for t in want}
    if _canon(mr.get("estimates")) != _canon({t: e for t, e in (mo.get("estimates") or {}).items() if t in tids}):
        d.append("re-run estimates != the original's restricted to the subset")
    return d


def compare_runs(out, rerun_out, trials, plan_root: Path = X.REPO, *, seed: str = RERUN_SEED,
                 k: int = RERUN_K_PER_STAGE, rerun_stopped: str | None = None, **integrity_kw) -> dict:
    """R10 comparison of a re-run folder with the original run folder (read-only). ``integrity_kw``: passed to
    ``g6_integrity.check_reproduced`` for the re-run folder (code, git, check_code, check_artifacts,
    attempt_registry). ``rerun_stopped``: the operator states the re-run has ended (as g6_exec.RUN_STOP_REASONS); it
    has also ended once MAX_STARTS starts are used. A selected trial without a record in the original, or in an ended
    re-run, is a ``no_record_cases`` entry (IR-10), kept apart from genuine ``mismatches``.
    P-204 (4)(b): the attempt registry decides which folders are compared, not the caller. If it declares an R10
    re-attempt over the subset list, both declared folders are compared, the first one's causes are re-checked
    (``reattempt_problems``), the re-attempt is the comparison of record, and ``reattempt`` reports both; a given folder
    that is neither declared folder, a re-attempt that was not allowed, or a second re-attempt is a mismatch."""
    out, rerun_out = Path(out), Path(rerun_out)
    reg = _load_doc(trials)
    sel = select_for_rerun(reg, out, seed, k)            # G-24 (iv): the same subset of record as run_rerun
    sub = subset_document(reg, sel)
    if rerun_stopped is not None and rerun_stopped not in X.RUN_STOP_REASONS:
        raise ValueError(f"rerun_stopped {rerun_stopped!r} not in {X.RUN_STOP_REASONS}")
    if reg.get("mode") == "scored" and "pinned_sha256" not in integrity_kw and not GI.pin_problems(GI.registered_list_sha256(reg), "scored", None):
        # the freeze pins the registered list; the selection of its re-run follows from it and from the record files, so it counts as pinned
        integrity_kw = {**integrity_kw, "pinned_sha256": GI.registered_list_sha256(sub)}
    registry = integrity_kw.get("attempt_registry") or GI.registry_path(plan_root)
    lines = r10_attempt_lines(registry, sub)
    rx = [x for x in lines if x.get("kind") == GI.REATTEMPT_KIND]
    # review F1 (G-24 (iv) b review): attempts per ORIGINAL run, the recorded selection, the original's bookkeeping
    guard = r10_guard_problems(out, rerun_out, sel, sub, original_identity(out, reg), GI.read_registry(Path(registry)))
    if not rx:
        res = _compare_one(out, rerun_out, sel, sub, plan_root, rerun_stopped, False, integrity_kw)
        res["reattempt"] = None
        return _with_guard(res, guard)
    first_folder, re_folder = Path(str(lines[0].get("folder"))), Path(str(rx[0].get("folder")))
    # review F1: the first re-run is compared as a FINISHED attempt (a re-attempt abandons it): a selected trial without
    # a record is a no-record case, never "incomplete"
    first = _compare_one(out, first_folder, sel, sub, plan_root, FIRST_RERUN_ENDED, False, integrity_kw)
    allx = GI.read_registry(Path(registry))
    re_index = next((i for i, x in enumerate(allx) if x == rx[0]), None)
    second = _compare_one(out, re_folder, sel, sub, plan_root, rerun_stopped, True, integrity_kw)
    probs = []
    if rerun_out.resolve() not in (first_folder.resolve(), re_folder.resolve()):
        probs.append(f"the given re-run folder {rerun_out} is neither declared R10 attempt over the subset "
                     f"({first_folder}, {re_folder})")
    if lines[0].get("kind") == GI.REATTEMPT_KIND or len(lines) < 2 or lines[1] != rx[0]:
        probs.append("the re-attempt is not attempt 2 over the subset list, after one ordinary first re-run")
    if len(rx) > GI.REATTEMPT_MAX or len(lines) > 1 + GI.REATTEMPT_MAX:
        probs.append(f"{len(lines)} attempts ({len(rx)} re-attempts) over the subset list: at most "
                     f"{GI.REATTEMPT_MAX} re-attempt; a second re-attempt is refused")
    if rx[0].get("reattempt_of") != lines[0].get("attempt_id"):
        probs.append("the re-attempt does not name the first re-run's attempt id")
    if Path(str(rx[0].get("first_folder"))).resolve() != first_folder.resolve():
        probs.append("the re-attempt's first_folder is not the first declared re-run folder")
    probs += reattempt_problems(first, rx[0].get("causes"), out, first_folder, sel, registry=registry,
                                first_line=lines[0], before_index=re_index)
    res = _with_guard(dict(second), guard)
    res["mismatches"] = [f"R10 re-attempt not allowed (P-204 (4)(b)): {p}" for p in probs] + list(res["mismatches"])
    res["status"] = "NOT_REPRODUCED" if (res["mismatches"] or res["no_record_cases"]) else second["status"]
    allowed = not probs
    res["reattempt"] = {
        "rule": REATTEMPT_RULE, "allowed": allowed, "problems": probs,
        "declared": {f: rx[0].get(f) for f in ("seq", "attempt_id", "reattempt_of", "causes", "folder", "first_folder",
                                              "time", "mode")},
        "first_folder": str(first_folder), "first_status": first["status"],
        "first_rerun_integrity": first["rerun_integrity"], "first_mismatches": first["mismatches"],
        "first_trials": first["trials"], "first_causes_found": classify_problems(first)[0],
        "reattempt_folder": str(re_folder), "reattempt_status": second["status"],
        "statement": (
            f"R10 re-attempt (P-204 (4)(b)): the first re-run {first_folder} was {first['status']} (folder integrity "
            f"{first['rerun_integrity']}); one re-attempt {re_folder} was declared in the attempt registry before it "
            f"started (seq {rx[0].get('seq')}, cause(s) {rx[0].get('causes')}). "
            + ("Its causes are pre-listed procedural causes; no record, array or leftover of the first re-run differed "
               "from the original in any recorded comparison; every selected trial that began there has a record that "
               "was compared and found equal and still matches the registry's R10 evidence; so the re-attempt is the "
               f"comparison of record: {second['status']}. Both attempts are reported." if allowed else
               f"It is NOT allowed: {probs}; the R10 check fails and the run is INVALID (G-24 (iii), P-202). Both "
               "attempts are reported."))}
    return res


def _with_guard(res: dict, guard: list[str]) -> dict:
    """The review-F1 guard problems are genuine mismatches (the R10 check fails: INVALID under P-202)."""
    res["mismatches"] = list(guard) + list(res["mismatches"])
    res["r10_guard_problems"] = list(guard)
    if guard:
        res["status"] = "NOT_REPRODUCED"
    return res


def r10_attempt_lines(registry: Path, sub: dict) -> list[dict]:
    """Every attempt declared over the R10 subset list (its registered_list_sha256), in registry order."""
    sha = GI.registered_list_sha256(sub)
    return [x for x in GI.read_registry(Path(registry)) if x.get("registered_list_sha256") == sha]


def classify_problem(p) -> str | None:
    """The pre-listed procedural cause (RERUN_REATTEMPT_CAUSES) whose pattern matches problem text ``p``, else None."""
    import re
    if not isinstance(p, str):
        return None
    for cause, (_what, pats) in RERUN_REATTEMPT_CAUSES.items():
        if any(re.match(x, p) for x in pats):
            return cause
    return None


def classify_problems(cmp: dict) -> tuple[dict, list]:
    """({cause: [problem ...]}, [unclassified problem ...]) over a comparison's re-run-folder integrity problems and
    manifest differences."""
    found: dict[str, list[str]] = {}
    other = []
    for p in list(cmp.get("rerun_integrity_problems") or []) + list(cmp.get("manifest_diffs") or []):
        c = classify_problem(p)
        if c is None:
            other.append(p)
        else:
            found.setdefault(c, []).append(p)
    return found, other


def trial_activity(folder) -> list[str]:
    """Signs that a trial began in a re-run folder: a non-empty BEGUN or LEDGER file, or any file below a directory."""
    f = Path(folder)
    if not f.is_dir():
        return []
    act = [n for n in (GI.BEGUN, R4.LEDGER) if (f / n).is_file() and (f / n).read_bytes().strip()]
    act += sorted(p.relative_to(f).as_posix() for p in f.rglob("*") if p.is_file() and p.parent != f)
    return act


def _leftover_kind(rest: str):
    """What a file named ``<tid>.<rest>`` (leading dot stripped) of a selected trial holds: "record", an array name,
    or None (unknown)."""
    if rest == "json" or rest.startswith("json."):
        return "record"
    return next((n for n in GI.I.ARRAY_NAMES if rest == f"{n}.npz" or rest.startswith(f"{n}.npz.")), None)


def leftover_diffs(out, first_folder, sel: dict) -> tuple[list[str], list[str]]:
    """Every file of a selected trial in the first re-run folder other than its own record and array files (a record or
    array temp file, an orphan moved to _interrupted/, an array file without its record, a copy in a foreign or renamed
    directory: review F1): any file below the folder whose name, without a leading dot, starts with "<tid>.". Each one
    is decoded and compared with the original record / array like a record (a difference blocks the re-attempt). One
    that does not decode, or whose kind is unknown, cannot be compared: it is returned in the second list, and under the
    strict option (review F1) it blocks the re-attempt too."""
    out, first = Path(out), Path(first_folder)
    diffs, uncomparable = [], []
    files = sorted(p for p in first.rglob("*") if p.is_file()) if first.is_dir() else []
    for key in [tuple(x) for x in sel["keys"]]:
        exp, tid = key
        own = {R4.record_path(first, key)}
        if R4.record_path(first, key).exists():
            own |= {R4.array_path(first, key, n) for n in GI.I.ARRAY_NAMES}
        for path in files:
            name = path.name[1:] if path.name.startswith(".") else path.name
            if path in own or not name.startswith(f"{tid}."):
                continue
            rel = path.relative_to(first).as_posix()
            kind = _leftover_kind(name[len(tid) + 1:])
            data = path.read_bytes()
            if kind is None:
                uncomparable.append(f"{rel}: a file named for selected trial {tid} of unknown kind (not comparable)")
            elif kind == "record":
                try:
                    rec = json.loads(data)
                    if not isinstance(rec, dict):
                        raise ValueError("not an object")
                except ValueError:
                    uncomparable.append(f"{rel}: cut record file (does not decode), not comparable")
                    continue
                po = R4.record_path(out, key)
                if po.exists():
                    diffs += [f"{rel}: {x}" for x in leaf_diffs(comparable(json.loads(po.read_bytes())),
                                                                  comparable(rec))]
                else:
                    uncomparable.append(f"{rel}: no original record to compare it with")
            elif npz_content(data)[0] is None:
                uncomparable.append(f"{rel}: cut array file (does not decode), not comparable")
            else:
                ao = R4.array_path(out, key, kind)
                if ao.exists():
                    diffs += [f"{rel}: {x}" for x in array_diffs(ao.read_bytes(), data, f"array {kind}")]
                else:
                    uncomparable.append(f"{rel}: no original array {kind} to compare it with")
    return diffs, uncomparable


# ---- review F1: evidence of the first re-run that its folder cannot erase (the attempt registry's R10 lines) ------
FIRST_RERUN_ENDED = "abandoned"     # a declared re-attempt abandons the first re-run: it is compared as finished
APPEND_ONLY_FILES = (R4.STARTS, R4.LEDGER, GI.BEGUN)   # may only grow after a seal (a later start appends to them)


def attempt_line_of(lines: list[dict], folder) -> dict | None:
    """The ordinary (not re-attempt) declaration whose folder is ``folder``."""
    f = Path(folder).resolve()
    return next((x for x in lines if "registered_list_sha256" in x and x.get("kind") != GI.REATTEMPT_KIND
                 and Path(str(x.get("folder"))).resolve() == f), None)


def record_comparison(registry, folder, cmp: dict, out, sel: dict, attempt_id=None) -> dict:
    """Review F1: appends the comparison ``cmp`` of an R10 re-run folder to the attempt registry (R10_COMPARISON line:
    status, the trials whose record or array differed, leftover differences, the folder's files). Called before any
    re-attempt can be declared (``run_reattempt``) and by the ``compare`` command, so a comparison that showed a
    difference stays on record whatever happens to the folder afterwards."""
    registry, folder = Path(registry), Path(folder)
    if attempt_id is None:
        line = attempt_line_of(GI.read_registry(registry), folder)
        attempt_id = (line or {}).get("attempt_id") or (cmp.get("rerun_attempts") or {}).get("attempt_id")
    rd = {t: list(r["diffs"][:5]) for t, r in (cmp.get("trials") or {}).items() if r.get("compared") and r.get("diffs")}
    ld, lu = leftover_diffs(out, folder, sel)
    return GI.append_event(registry, GI.R10_COMPARISON, attempt_id, folder, R4._now(), status=cmp.get("status"),
                           record_diffs=rd, leftover_diffs=ld[:5], leftover_uncomparable=lu[:5],
                           files=GI.folder_files(folder))


def first_rerun_evidence(first_folder, sel: dict, lines: list[dict], attempt_id) -> dict:
    """Per selected trial, every sign that it began in the first re-run: R10_BEGUN / R10_RECORD lines in the registry,
    BEGUN.txt and LEDGER.txt lines and files named for it in the folder. Also the attempt's seals and recorded
    comparisons."""
    f = Path(first_folder)
    ev = GI.events_of(lines, attempt_id)
    begun_f = GI.begun_lines(f) if f.is_dir() else []
    ledger_f = GI.book_lines(f / R4.LEDGER, "LEDGER.txt", []) if f.is_dir() else []
    files = [p for p in f.rglob("*") if p.is_file()] if f.is_dir() else []
    per = {}
    for exp, tid in [tuple(x) for x in sel["keys"]]:
        signs = [f"registry {x['kind']} line (seq {x.get('seq')})" for x in ev
                 if x.get("kind") in (GI.R10_BEGUN, GI.R10_RECORD) and (x.get("exp"), x.get("tid")) == (exp, tid)]
        signs += [f"{GI.BEGUN} line (start {x.get('start')})" for x in begun_f if (x.get("exp"), x.get("tid")) == (exp, tid)]
        signs += [f"{R4.LEDGER} line" for x in ledger_f if (x.get("exp"), x.get("tid")) == (exp, tid)]
        signs += [p.relative_to(f).as_posix() for p in files
                  if (p.name[1:] if p.name.startswith(".") else p.name).startswith(f"{tid}.")]
        per[tid] = {"key": (exp, tid), "signs": signs,
                    "records": [x for x in ev if x.get("kind") == GI.R10_RECORD and (x.get("exp"), x.get("tid")) == (exp, tid)]}
    return {"trials": per, "events": ev, "seals": [x for x in ev if x.get("kind") == GI.R10_SEAL],
            "comparisons": [x for x in ev if x.get("kind") == GI.R10_COMPARISON]}


def seal_problems(folder, seal: dict) -> list[str]:
    """The folder against its last R10_SEAL: every sealed file still present with the sealed bytes (an append-only log
    may only have grown: its sealed bytes are a prefix). Files added since are not listed here (they are classified as
    the comparison's problems)."""
    f, probs = Path(folder), []
    for rel, s in sorted((seal.get("files") or {}).items()):
        p = f / rel
        if not p.is_file():
            probs.append(f"{rel}: sealed at the end of start {seal.get('start')} and now missing, moved or renamed")
            continue
        b = p.read_bytes()
        size = s.get("size") if isinstance(s, dict) else None
        if rel in APPEND_ONLY_FILES and isinstance(size, int) and len(b) >= size:
            b = b[:size]
        if not isinstance(s, dict) or GI._sha(b) != s.get("sha256") or len(b) != size:
            probs.append(f"{rel}: changed since it was sealed at the end of start {seal.get('start')}")
    return probs


def reattempt_problems(first: dict, causes, out, first_folder, sel: dict, *, registry=None, first_line=None,
                       before_index=None) -> list[str]:
    """Why the first re-run's comparison ``first`` does NOT allow the declared R10 re-attempt (empty = allowed;
    P-204 (4)(b)). ``first`` should be the comparison of the first re-run as a FINISHED attempt (``compare_runs`` and
    ``run_reattempt`` compare it with ``rerun_stopped = FIRST_RERUN_ENDED``). ``registry``: the attempt registry
    (default: the one named in ``first``); ``first_line``: the first re-run's declaration (default: found by folder);
    ``before_index``: position of the re-attempt declaration in the registry (recorded comparisons must precede it).
    Review F1 adds, on top of the P-204 checks: the declaration logs R10 evidence; every selected trial with any sign of
    having begun (registry R10 lines, BEGUN / LEDGER lines, files named for it) has a record that was compared and found
    equal and that still has the SHA-256s logged when it was written; for the interruption cause no trial began at
    all; the folder exists (interruption cause with no evidence at all excepted) and still holds every file of its last
    seal; at least one comparison of it was recorded before the re-attempt, none recorded a difference, and the latest
    one lists exactly the folder's current files; no leftover of a selected trial differs or is uncomparable."""
    probs = []
    causes = list(causes or [])
    if not causes:
        probs.append("no cause declared")
    bad = [c for c in causes if c not in RERUN_REATTEMPT_CAUSES]
    if bad:
        probs.append(f"declared cause(s) {bad} are not in the pre-listed procedural causes {list(RERUN_REATTEMPT_CAUSES)}")
    if first.get("status") != "NOT_REPRODUCED":
        probs.append(f"the first re-run is {first.get('status')}, not NOT_REPRODUCED (INCOMPLETE: resume it; nothing "
                     "to re-attempt)")
    if first.get("rerun_integrity") not in ("INVALID", "INCOMPLETE", None):
        probs.append(f"the first re-run folder's integrity check gave {first.get('rerun_integrity')!r} (checks that do "
                     "not reproduce are a code fault, not a procedural cause)")
    if not (first.get("rerun_integrity_problems") or first.get("manifest_diffs")):
        probs.append("the first re-run failed neither its own integrity check nor the manifest comparison (a "
                     "re-attempt is only for such a procedural failure)")
    if first.get("folder_problems") or first.get("original_problems"):
        probs.append(f"folder / original problems are not procedural causes: "
                     f"{(first.get('folder_problems') or []) + (first.get('original_problems') or [])}")
    trials = first.get("trials") or {}
    diffs = {t: r["diffs"] for t, r in trials.items() if r.get("compared") and r.get("diffs")}
    if diffs:
        probs.append(f"a record or array of the first re-run differed from the original (G-24 (iii), P-202: the run "
                     f"is INVALID): {diffs}")
    ldiffs, lunc = leftover_diffs(out, first_folder, sel)
    if ldiffs:
        probs.append(f"a decodable leftover of a cut write differs from the original: {ldiffs[:5]}")
    if lunc:
        probs.append(f"a leftover of a selected trial cannot be compared with the original (strict, review F1: it "
                     f"could hide a difference): {lunc[:5]}")
    found, other = classify_problems(first)
    if other:
        probs.append(f"problem(s) outside the pre-listed procedural causes: {other[:5]}")
    if set(found) != set(causes):
        probs.append(f"declared cause(s) {sorted(set(causes))} are not the cause(s) found {sorted(found)}")
    interruption = "host_interruption_before_first_record" in set(found) | set(causes)
    if interruption and trial_activity(first_folder):
        probs.append(f"host_interruption_before_first_record needs a folder in which no trial began; found "
                     f"{trial_activity(first_folder)[:5]}")
    # ---- review F1: evidence outside the folder (attempt registry R10 lines)
    registry = registry if registry is not None else (first.get("rerun_attempts") or {}).get("registry")
    if registry is None:
        return probs + ["no attempt registry: the first re-run's R10 evidence cannot be checked (review F1)"]
    lines = GI.read_registry(Path(registry))
    first_line = first_line if first_line is not None else attempt_line_of(lines, first_folder)
    if not isinstance(first_line, dict) or not first_line.get("attempt_id"):
        return probs + [f"the first re-run {first_folder} has no declaration in the attempt registry (review F1)"]
    if not first_line.get("r10_log"):
        probs.append("the first re-run was not started by g6_rerun (its declaration does not log R10 evidence, "
                     "r10_log): nothing outside its folder shows which trials began (review F1)")
    ev = first_rerun_evidence(first_folder, sel, lines, first_line["attempt_id"])
    began = {t: e["signs"] for t, e in ev["trials"].items() if e["signs"]}
    for tid, signs in began.items():
        r = trials.get(tid) or {}
        if not (r.get("compared") and not r.get("diffs")):
            probs.append(f"selected trial {tid} began in the first re-run ({signs[:4]}) but has no record that was "
                         "compared and found equal: it may hide a difference (review F1)")
    if interruption and (began or ev["seals"]):
        probs.append(f"host_interruption_before_first_record: the registry shows that a trial began or a start ended "
                     f"in the first re-run ({sorted(began)}, {len(ev['seals'])} seal(s)); not an interruption before "
                     "the first record (review F1)")
    if first.get("no_record_cases") and not (interruption and not began):
        probs.append(f"a selected trial without a record (G-24 (iv)) is not a procedural cause: "
                     f"{first['no_record_cases']}")
    f = Path(first_folder)
    for tid, e in ev["trials"].items():
        if not e["records"]:
            continue
        last = e["records"][-1]
        p = R4.record_path(f, e["key"])
        if not p.is_file() or GI._sha(p.read_bytes()) != last.get("record_sha256"):
            probs.append(f"selected trial {tid}: its record is missing or differs from the SHA-256 logged in the "
                         f"registry when it was written (seq {last.get('seq')}; review F1)")
        for n, sha in (last.get("arrays") or {}).items():
            a = R4.array_path(f, e["key"], n)
            if not a.is_file() or GI._sha(a.read_bytes()) != sha:
                probs.append(f"selected trial {tid}: array {n} is missing or differs from the SHA-256 logged in the "
                             "registry when it was written (review F1)")
    if not f.is_dir() and not (interruption and not began and not ev["seals"]
                               and not any(x.get("files") for x in ev["comparisons"])):
        probs.append(f"the first re-run folder {first_folder} is missing (review F1: a declared folder that ran or was "
                     "compared must stay in place)")
    if ev["seals"]:
        probs += [f"first re-run folder (review F1): {p}" for p in seal_problems(f, ev["seals"][-1])]
    idx = {id(x): i for i, x in enumerate(lines)}
    recorded = [x for x in ev["comparisons"] if before_index is None or idx.get(id(x), 0) < before_index]
    if not recorded:
        probs.append("no comparison of the first re-run was recorded in the attempt registry before the re-attempt "
                     "(record_comparison; review F1)")
    bad = [x.get("seq") for x in ev["comparisons"] if x.get("record_diffs") or x.get("leftover_diffs")]
    if bad:
        probs.append(f"a recorded comparison of the first re-run found a record, array or leftover difference "
                     f"(registry seq {bad}): G-24 (iii), P-202, the run is INVALID and no re-attempt can hide it "
                     "(review F1)")
    if recorded and recorded[-1].get("files") != GI.folder_files(f):
        probs.append("the first re-run folder changed after its last recorded comparison (files added, removed or "
                     "changed; review F1)")
    return probs


def _compare_one(out: Path, rerun_out: Path, sel: dict, sub: dict, plan_root, rerun_stopped, reattempt_ok: bool,
                 integrity_kw: dict) -> dict:
    """One re-run folder against the original (the comparison before P-204; ``reattempt_ok`` only for a declared
    re-attempt folder)."""
    rerun_out = Path(rerun_out)
    fprobs = folder_problems(out, rerun_out)
    mism, notes, per, no_rec = list(fprobs), [], {}, []
    rerun_ended = rerun_stopped is not None or len(R4.read_lines(rerun_out / R4.STARTS)) >= X.MAX_STARTS
    rr = GI.check_reproduced(rerun_out, registered=sub, plan_root=plan_root, reattempt_ok=reattempt_ok, **integrity_kw)
    incomplete = False
    if rr["status"] in ("INVALID", "RERUN_REQUIRED"):
        mism += [f"re-run folder integrity {rr['status']}: {p}" for p in rr["problems"][:10] if isinstance(p, str)]
        if rr["status"] == "RERUN_REQUIRED":
            mism.append("re-run folder integrity RERUN_REQUIRED (checks did not reproduce)")
    elif rr["status"] == "INCOMPLETE":
        incomplete = True
        notes += [str(p) for p in rr["problems"]]
    oprobs = []
    try:
        mo = json.loads((out / R4.MANIFEST).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        mo = {}
        oprobs.append(f"original manifest unreadable: {type(e).__name__}")
    mism += oprobs
    mr = rr["manifest"] or {}
    mdiffs = manifest_diffs(mo, mr, sel) if (mo and mr) else []
    mism += mdiffs
    for key in [tuple(x) for x in sel["keys"]]:
        tid = key[1]
        po, pr = R4.record_path(out, key), R4.record_path(rerun_out, key)
        row = {"original": po.exists(), "rerun": pr.exists(), "fields_compared": 0, "arrays_compared": 0,
               "diffs": []}
        per[tid] = row
        if not po.exists():
            if MISSING_ORIGINAL_RULE == "not_reproduced":
                row["diffs"].append("no original record (NO_RECORD / never started; counted as a failed solve): "
                                    "cannot be reproduced")
                no_rec.append(f"{tid}: {row['diffs'][-1]}")
            continue
        if not pr.exists():
            if rerun_ended:
                row["diffs"].append("the re-run has ended and left no record: not reproduced")
                no_rec.append(f"{tid}: {row['diffs'][-1]}")
            else:
                incomplete = True
            continue
        row["compared"] = True                         # review F1: both records exist and were compared
        ro, rn = json.loads(po.read_bytes()), json.loads(pr.read_bytes())
        for side, r in (("original", ro), ("re-run", rn)):     # review IR-11: order only from g6.execution_order
            row["diffs"] += [f"{side} record: {x}" for x in RORD.order_problems(r)]
        shots = [(((r.get("g6") or {}).get("camera")) or {}).get("pictures") for r in (ro, rn)]
        if shots[0] != shots[1]:                       # camera route: what was read and planned is compared; pictures are only reported
            notes.append(f"{tid}: the pictures of the repeat are not bit-identical; the state read and the plan are what is compared")
        co, cn = comparable(ro), comparable(rn)
        row["fields_compared"] = len(set(co) | set(cn))
        row["diffs"] += [f"record {x}" for x in leaf_diffs(co, cn)]
        names = sorted(set((ro.get("array_files") or {})) | set((rn.get("array_files") or {})))
        for n in names:
            ao, an = R4.array_path(out, key, n), R4.array_path(rerun_out, key, n)
            if not (ao.exists() and an.exists()):
                row["diffs"].append(f"array {n}: file missing in {'original' if not ao.exists() else 're-run'}")
                continue
            row["arrays_compared"] += 1
            row["diffs"] += array_diffs(ao.read_bytes(), an.read_bytes(), f"array {n}")
        mism += [f"{tid}: {x}" for x in row["diffs"]]
    status = "NOT_REPRODUCED" if (mism or no_rec) else "INCOMPLETE" if incomplete else "REPRODUCED"
    return {"label": "UNSCORED D49 R10 reproducibility re-run comparison (G-24 placeholder rule)", "status": status,
            "selection": sel, "rerun_integrity": rr["status"], "mismatches": mism, "no_record_cases": no_rec,
            "no_record_rule": sel.get("no_record_rule", NO_RECORD_RERUN_RULE),
            "substitution_statement": substitution_statement(sel), "rerun_ended": rerun_ended, "notes": notes, "trials": per,
            "tolerances": dict(TOLERANCES), "host_fields_excluded": list(HOST_FIELDS) + [
                f"g6.{x}" for x in HOST_FIELDS_G6], "missing_original_rule": MISSING_ORIGINAL_RULE,
            "rerun_folder": str(rerun_out), "folder_problems": fprobs, "original_problems": oprobs,
            "manifest_diffs": mdiffs, "rerun_integrity_problems": [p for p in rr["problems"] if isinstance(p, str)],
            "rerun_attempts": rr.get("run_attempts"),
            "g6_gate_statement": RCL.REPORT_WORDING["gate_status"]}            # G-31, review D3


def run_reattempt(out, trials, first_rerun_out, rerun_out, causes, *, executor, base: Path = X.REPO, env: dict,
                  head: str, seed: str = RERUN_SEED, k: int = RERUN_K_PER_STAGE, attempt_registry: Path | None = None,
                  check_kw: dict | None = None, original_stopped: str | None = None, **execute_kw) -> dict:
    """P-204 (4)(b): the one R10 re-attempt. Refused (Refusal, nothing written) unless the first re-run
    ``first_rerun_out`` is the only declared attempt over the subset list and ``reattempt_problems`` is empty for the
    declared ``causes``; then the re-attempt is declared in the attempt registry (hash-chained REATTEMPT_KIND line)
    BEFORE ``g6_exec.execute`` starts it in the fresh folder ``rerun_out`` with that declaration. ``check_kw``: passed
    to ``compare_runs`` (code, git, ...). Returns {selection, written, reattempt, first_comparison}."""
    out, first, rerun_out = Path(out), Path(first_rerun_out), Path(rerun_out)
    registry = Path(attempt_registry) if attempt_registry is not None else GI.registry_path(base)
    reg = _load_doc(trials)
    sel, r10 = guarded_selection(out, reg, registry, seed, k, original_stopped, record_stop=False)
    doc, info = X.load_g6_trials(subset_document(reg, sel), base=base)
    reg_sha = GI.registered_list_sha256(doc)
    probs = folder_problems(out, rerun_out) + [f"first re-run: {p}" for p in folder_problems(first, rerun_out)]
    rprobs: list[str] = []
    same = [x for x in GI.read_registry(registry, rprobs) if x.get("registered_list_sha256") == reg_sha]
    probs += rprobs + GI.heads_problems(registry) + GI.reattempt_declare_problems(same, first, rerun_out, causes)
    man_p = out / R4.MANIFEST
    if not man_p.exists():
        probs.append(f"no manifest in {out} (not a G6 run folder)")
    cmp1 = None
    if not probs:
        # review F1: the first re-run compared as a FINISHED attempt, and the comparison recorded in the registry
        # BEFORE anything is decided, so a refused or forced re-attempt can never erase a difference it showed
        cmp1 = compare_runs(out, first, reg, base, seed=seed, k=k, attempt_registry=registry,
                            rerun_stopped=FIRST_RERUN_ENDED, **(check_kw or {}))
        record_comparison(registry, first, cmp1, out, sel, attempt_id=same[0].get("attempt_id"))
        probs += reattempt_problems(cmp1, causes, out, first, sel, registry=registry, first_line=same[0])
    if probs:
        raise Refusal("refusing R10 re-attempt (P-204 (4)(b)): " + "; ".join(probs))
    manifest = json.loads(man_p.read_text(encoding="utf-8"))
    line: dict = {}

    def declare() -> dict:                            # called by execute after its last check, before the manifest (review C1)
        record_original_stop(registry, out, r10["r10_selection"]["original_stopped"])     # REVIEW2 C3: last, then declare
        line.update(GI.declare_attempt(registry, reg_sha, doc["mode"], rerun_out, R4._now(), extra={
            "kind": GI.REATTEMPT_KIND, "reattempt_of": same[0]["attempt_id"], "causes": sorted(set(causes)),
            "first_folder": str(first.resolve()), "r10_log": True, **r10}))
        return line
    n = X.execute(rerun_out, doc, info, manifest["commit"], env, head, executor=executor, attempt_registry=registry,
                  reattempt=declare, **execute_kw)
    return {"selection": sel, "written": n, "reattempt": line, "first_comparison": cmp1}


# ------------------------------------------------------------------------------------------------------------- CLI
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="D49 G6 reproducibility re-run (R10; UNSCORED DRAFT)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("select")
    s.add_argument("--trials", type=Path, required=True)
    s.add_argument("--out", type=Path, default=None, help="the original run folder (needed under G-24 (iv) b)")
    st = sub.add_parser("stop", help="REVIEW2 C3: record that the original run has stopped (irreversible: it never "
                        "resumes, and the verdicts count its unstarted trials as ended)")
    st.add_argument("--out", type=Path, required=True)
    st.add_argument("--reason", choices=X.STATED_STOP_REASONS, required=True)
    st.add_argument("--attempt-registry", type=Path, default=GI.registry_path(X.REPO), help=X.REGISTRY_HELP)
    for name in ("run", "reattempt", "compare"):
        p = sub.add_parser(name)
        p.add_argument("--out", type=Path, required=True)
        p.add_argument("--rerun-out", type=Path, required=True)
        p.add_argument("--trials", type=Path, required=True)
        p.add_argument("--base", type=Path, default=X.REPO)
        p.add_argument("--attempt-registry", type=Path, default=GI.registry_path(X.REPO), help=X.REGISTRY_HELP)
        if name == "reattempt":
            p.add_argument("--first-rerun-out", type=Path, required=True, help="the first re-run, which left no comparable record")
            p.add_argument("--cause", action="append", required=True, choices=tuple(RERUN_REATTEMPT_CAUSES), help="why (P-204 (4)(b)); may be given again")
        if name != "compare":
            p.add_argument("--stage-s-verdict", type=Path, help=X.STAGE_S_HELP)
            p.add_argument("--original-stopped", choices=X.STATED_STOP_REASONS, default=None,
                           help="the original run has stopped (G-24 (iv) b: needed for a substitution before "
                           f"{X.MAX_STARTS} starts)")
            p.add_argument("--approval", help="P-NNN: the DECISION_LOG row approving the real re-run (D53 T-1); it "
                           "must quote the original list's registered_list_sha256")
    a = ap.parse_args(argv)
    if a.cmd == "select":
        try:
            sel = select_for_rerun(_load_doc(a.trials), a.out)
        except ValueError as e:
            print(f"REFUSED: {e} (pass --out)", file=sys.stderr)
            return 2
        print(json.dumps(sel, indent=1, default=list))
        return 0
    if a.cmd == "stop":                               # REVIEW2 C3: a stop with no re-run is its own explicit command
        try:
            settle_original_stop(a.attempt_registry, a.out, a.reason)
        except Refusal as e:
            print(f"REFUSED: {e}", file=sys.stderr)
            return X.EXIT_REFUSED
        print(json.dumps(recorded_original_stop(a.attempt_registry, a.out), indent=1))
        return 0
    if a.cmd in ("run", "reattempt"):
        probs = folder_problems(a.out, a.rerun_out)
        if not X.REAL_EXECUTION_ENABLED:
            probs.append("REAL_EXECUTION_ENABLED = False (a real re-run needs the same approvals as a G6 start)")
        if not probs:                                 # D53 T-1 (patch 0003): the same gates as a real start
            sys.path.insert(0, str(X.REPO / "experiments" / "D53_g6_s1_tools"))
            import real_start as D53RS  # noqa: E402
            try:
                return D53RS.rerun_real_start(a)  # pragma: no cover  (tested with a fake seq_tour only)
            except Refusal as e:
                probs.append(str(e))
        print("REFUSED: " + "; ".join(probs), file=sys.stderr)
        return X.EXIT_REFUSED
    registry = a.attempt_registry                     # D53 F-4: the repository's registry, not one under --base
    r = compare_runs(a.out, a.rerun_out, a.trials, a.base, attempt_registry=registry)
    recorded = None
    if r["reattempt"] is None and attempt_line_of(GI.read_registry(registry), a.rerun_out) is not None:
        # review F1: every comparison of a declared R10 re-run made by this command is recorded in the registry
        recorded = record_comparison(registry, a.rerun_out, r, a.out, r["selection"]).get("seq")
    print(json.dumps({**{k: r[k] for k in ("label", "status", "selection", "rerun_integrity", "mismatches", "trials",
                                           "reattempt")}, "recorded_comparison_seq": recorded},
                     indent=1, default=list))
    return EXIT[r["status"]]


if __name__ == "__main__":
    sys.exit(main())
