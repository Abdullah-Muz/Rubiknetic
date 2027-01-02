"""D49 G6 run integrity: the run-level INVALID / INCOMPLETE step of the G6 verdict (UNSCORED; DRAFT PROPOSAL; NOT IN
FORCE). Review R1 (run-level INVALID promised but never computed), R3 (record not bound to its manifest trial) and R8
(the verdict's bookkeeping checks called the G4 RUNNER's helpers).

Read-only and deterministic: files are opened for reading only; nothing is written into the run folder. It imports
neither the executor (seq_tour), the G6 runner (g6_exec, g6_runner) nor the G4 runner (run.py): it reuses G4
``integrity.py`` READ-ONLY (``d49_readonly.g4_integrity()``; integrity.py itself imports neither executor nor runner and
reads run.py's FROZEN_PATHS by parsing its source) and copies the few G6 names it needs (TRIAL_FIELDS, CONFIG_REQUIRED,
MAX_STARTS, CODE_FILES; tests check each copy against its source).

INVALID (any one; ``FACT``: what ``integrity()`` checks)
  G4 bookkeeping, via G4 integrity.py helpers (same semantics as G4 §5.6 / §7.1-§7.4):
    no manifest or an unparsable one; a STARTS / LEDGER line that does not parse; a record that does not parse; a
    record without a ledger line or whose SHA-256 differs from it; a ledger key with more than one line, no record or
    not in the manifest; an array file missing, unlisted, or differing from its record or ledger line; any file the
    procedure does not produce (temporary files anywhere, unlogged _interrupted/ files, foreign files or folders);
    STARTS.txt numbering, more than MAX_STARTS starts, a record present at a start that is now missing or changed,
    a ledger line naming a start that does not exist, a reconciled line not in its start's plan; a broken STARTS
    hash chain (required on every line: the G6 runner always writes it);
  manifest and registration:
    manifest gate not G6 or mode not the registered mode; no registered trial list given; the manifest's trial list,
    config or skipped_draws differing from the registered list; trial entries with other fields than TRIAL_FIELDS;
    duplicate trial keys; a config without the required values; the manifest's compile_summaries differing from the
    registered list's; the skipped-draw rule broken (``g6_draws.skipped_draw_problems`` re-run at verdict time on the
    manifest, re-hashing every compile summary and evidence spec: review R4); (scored) failure_reason_map not all "OTHER" or
    workers != 1 (as G4 P-187 #8 a, #15 a); (scored) a hold other than the declared hold (review R7);
  code, frozen paths, artifacts:
    the manifest's frozen-path list differing from run.py's FROZEN_PATHS; a frozen path differing between the
    manifest commit and HEAD, or uncommitted; git not readable (fails closed); the D49 code (CODE_FILES) differing from
    the SHA-256s in the manifest; an artifact, compiled plan or plan spec differing from its manifest SHA-256;
  per record (R3 binding, as G4 record_problems / binding_problems, stricter where noted):
    runner metadata (experiment, trial_id, spec, scored / smoke, manifest_commit, draw_seed, replacement_r,
    plan_sha256, start_k, start_head, the G4 §7.1 fields) differing from the manifest entry or its start; the tour's
    own seed and hold missing (stricter than G4, which checks them only when present) or differing from the manifest;
    the tour's fault, ops (= the hashed plan's ops) or plan path differing from the registered trial; the record's g6
    block (trial_seed, r, draw_rule, draw_seed, scramble, solution, plan, plan_sha256, plan_spec, plan_spec_sha256)
    differing from the manifest trial; a stored ``pass`` key (G4 STORED_PASS_RULE "invalid_if_present", P-187 #7 a);
    (harness-exception records carry no tour fields; they are exempt from the tour-field binding only, and they
    fail as solves);
  H3 (draft §1.1: "a violation makes the run INVALID") on every record that is neither void nor a harness exception:
    a positive ``g6_verdict.hidden_reset`` finding (second H0, times going back, magnet step counters); a positive
    G4 ``5.1 edit-audit`` or ``5.1 model-audit`` finding. NOT a run-level cause (G-28 / G-26 option (c), P-202): a
    cube-state discontinuity (observed_state / final_observed_state != home + observed moves) fails the solve and flags
  the run for review (H3_DISCONTINUITY_RULE); recolouring: ``PATHS_DISAGREE`` = cubie / facelet paths disagree (G-26);
    also a recolouring STATE_DISCONTINUITY that the cube_logic replay of the same observed moves does not see (the
    geometric path disagrees with the scorer's own replay: a code fault; review F4, strict option).
  record format (review IR-11, RECORD_FORMAT_RULE): a record whose execution order cannot be established from
    ``g6.execution_order`` (``rubiknetic.g6.record_order``): an old-format record (no order block although it has
    phases / phase_end_core_pose / turn_logs / handoff_logs), or lists that are not exactly those objects' keys. No
    criterion falls back to JSON key order; H3 and recolouring are not judged on such a record.
  attempts (review IR-2, decision G-30): the registered list's SHA-256 (``registered_list_sha256``) not pinned (scored:
    REGISTERED_LIST_SHA256, filled in the freeze commit); the folder's attempt id (STARTS line 1) missing, not declared
    in the hash-chained attempt registry (ATTEMPT_REGISTRY), declared twice or over another list; a broken registry
    chain; a repeat attempt over the same registered list (REPEAT_ATTEMPT_RULE). Every declared attempt over the list
    is listed in the verdict (``check_reproduced``'s ``run_attempts``), so attempt 1 names its later attempts.
    Review F2: the registry's heads file not matching it (``heads_problems``), or the folder's STARTS line 1 registry
    anchor (its declaration's position, SHA-256 and registry prefix SHA-256) no longer matching the registry; the
    verdict states the registry head (SHA-256 and line count).
  NOT_CHECKABLE findings (a field missing) are not run-level causes here: they fail the solve (g6_verdict).
  G6 BEGUN.txt (review R2): its hash chain broken; a line naming a non-manifest trial or a start that does not exist;
    a record without a BEGUN line, or whose start_k is not its trial's last BEGUN start; a trial begun at a start
    where its record was already present.
INCOMPLETE  a manifest trial without a record (how k/N treats it: g6_verdict.aggregate, decision G-27).
None        integrity holds; g6_verdict decides each solve.

``check_reproduced`` runs the checks twice; a disagreement gives RERUN_REQUIRED, never a verdict (as G4 §7.4).

G4 causes that do not apply to G6 (``FACT``: reason): TF5 latency / fault-block kind (G6 v1 has no fault trials; a
record carrying a fault is caught by the binding check, fault must be None); G4's ``sequence`` trial field (G6 binds
``solution`` and the scramble instead); the G4 selfcheck_runs folder (the G6 reproducibility re-run is a separate
folder compared by g6_rerun.py, review R10 / decision G-24; until a REPRODUCED comparison is combined with the verdict
it stays unresolved); G4 scored_list.py rules R1-R10 (G6 equivalents: the skipped-draw rule, review R4, is checked here through g6_draws; hold parity, review R7, below).
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import d49_readonly as RO  # noqa: E402
import g6_draws as GD, g6_camera_run as CR  # noqa: E401,E402
import g6_verdict as V  # noqa: E402

from rubiknetic.cube_logic import SOLVED, parse  # noqa: E402
from rubiknetic.g6 import record_order as RORD  # noqa: E402

I = RO.g4_integrity()                                # G4 integrity.py, read-only (imports neither executor nor runner)
C = V.C                                              # G4 criteria.py, read-only
REPO = RO.REPO

# ---- copies (tests check each against its source) --------------------------------------------------------------
TRIAL_FIELDS = ("exp", "tid", "seed", "hold", "scored", "draw_rule", "draw_seed", "r", "scramble", "solution",
                "plan_spec", "plan_spec_sha256", "plan", "plan_sha256")              # g6_runner.TRIAL_FIELDS
CONFIG_REQUIRED = ("min_free_mem_gb", "min_free_disk_gb", "void_policy", "failure_reason_map", "seed_ranges",
                   "compute_cap_h", "per_solve_wall_cap_h", "seed_guard", "retry_max_tour")   # runner + g6_exec
MAX_STARTS = 6                                       # G4 run.py MAX_STARTS (decision G-23: 6 as G4)
SCORED_WORKERS = 1
RUNNER_FAILURE_REASON = "OTHER"
CODE_FILES = tuple(f"experiments/D49_g6_offline/{n}" for n in (
    "g6_exec.py", "g6_runner.py", "g6_pipeline.py", "g6_verdict.py", "g6_integrity.py", "d49_readonly.py",
    "seed_audit.py", "g6_draws.py", "g6_rescore.py", "g6_combined.py", "g6_reasons.py",
    "g6_rerun.py")) + tuple(f"src/rubiknetic/g6/{n}" for n in ("__init__.py", "cube.py", "stats.py",
        "ledger.py", "stage_solve.py", "recolour.py", "record_order.py", "seq_tour_adapter.py", "g4_freeze.py"))
G6_BLOCK_BOUND = ("trial_seed", "r", "draw_rule", "draw_seed", "solution", "plan", "plan_sha256", "plan_spec",
                  "plan_spec_sha256")                # g6 block field == manifest trial field (trial_seed <- seed)

# ---- user decisions (decided ones say so; open ones keep the STRICTEST option, never a failure counted a success) --
PATHS_DISAGREE_RULES = ("invalid_run", "fail_solve")
PATHS_DISAGREE_RULE = "invalid_run"   # G-26, P-204 (4)(c) DECIDED: cubie / facelet paths disagree (code fault): INVALID
H3_DISCONTINUITY_RULES = ("invalid_run", "fail_solve", "fail_solve_and_flag")
H3_DISCONTINUITY_RULE = "fail_solve_and_flag"  # G-28 / G-26 option (c), DECIDED (P-202, 2026-12-19): a discontinuity
#                       fails that solve and flags the run for review; only positive audit evidence voids a run
STORED_PASS_RULE = "invalid_if_present"   # as G4 P-187 #7 a (decided for G4; G6 adopts it)
RECORD_FORMAT_RULES = ("invalid_run",)
RECORD_FORMAT_RULE = "invalid_run"   # review IR-11: a record without a usable g6.execution_order makes the run INVALID
DECLARED_HOLD = "c1"                 # g6_runner.DECLARED_HOLD (G4 option B, P-211 (a); draft v2 §3.2; R7)
BEGUN = "BEGUN.txt"                  # G6 runner: one line per trial attempt handed to a worker (review R2)

# ---- review IR-2: registered-list pin and run-attempt registry (G4 P-188 D-6 a; G-30 DECIDED option a, P-202) ----
# G4 (decided, P-188 D-6 a; DECISION_LOG `main` line 267; g4-freeze-prep PREREG_REV3_CANDIDATE.md lines 1086-1091,
# read-only): every attempt and its verdict are reported, no best-of selection, a re-attempt needs a new revision and a
# fresh registered seed sub-block. G6 counterpart (G-30 decided as exactly this, P-202, 2026-12-19):
REGISTERED_LIST_FIELDS = ("mode", "config", "skipped_draws", "compile_summaries")   # + trials (TRIAL_FIELDS)
# Review F3 (G-29): a registered list of a two-stage block names its block; a stage-R list also names the registered-list
# SHA-256 of its stage S. Both are part of the registered-list SHA-256 when present, so pinning the stage-R list pins the
# pair (lists without them keep their earlier SHA-256).
G29_TIE_FIELDS = ("block", "stage_s_registered_list_sha256", "start_source", "planner_data_sha256", "gaps")     # start_source: the route, also hashed only when present
REGISTERED_LIST_SHA256: tuple = ()   # FREEZE: registered_list_sha256() of every registered list, set in the freeze
#                                      commit; a scored run over a list not in it is INVALID (empty today: none frozen)
ATTEMPT_REGISTRY = "experiments/D49_g6_offline/results/G6_RUN_ATTEMPTS.jsonl"   # relative to the plan root (= repo)
REPEAT_ATTEMPT_RULES = ("invalid_repeat",)
REPEAT_ATTEMPT_RULE = "invalid_repeat"   # G-30 DECIDED (P-202): a second run folder over the same list is INVALID and
#                                          is reported beside the first; the first stays the result (no best-of)
SCORED_REPEAT_START_RULE = "refuse"      # the runner refuses a scored first start over an already-declared list
# P-204 (4)(b), 2026-12-19 (G-24 with G-30): ONE declared re-attempt of an R10 reproducibility re-run, for the
# procedural causes listed in g6_rerun.RERUN_REATTEMPT_CAUSES only. Its registry line carries this kind, the attempt id
# of the first re-run (reattempt_of), the declared causes and the first re-run's folder. It is accepted only where
# the R10 comparison asks for it (``reattempt_ok``); anywhere else it is a repeat attempt (G-30). A second re-attempt
# is refused at declaration and makes the comparison INVALID.
REATTEMPT_KIND = "rerun_reattempt"
REATTEMPT_MAX = 1
# Review F2 (2026-12-19): the registry's own hash chain can be recomputed by anyone after a line is dropped, so it is
# anchored outside the file twice. (1) Every append also appends one hash-chained line to the HEADS file beside it
# (``heads_path``: n_lines, SHA-256 of the whole registry after the append); at verdict time every head must still
# match the registry's prefix of n_lines lines and the last head must count every line (``heads_problems``). (2) The
# runner writes the declaring line's position, its SHA-256 and the SHA-256 of the registry up to and including it into
# STARTS line 1 of the run folder (``registry_anchor``); at verdict time it must still match (``attempt_report``), so
# dropping, changing or inserting any line before a folder's own declaration makes that folder INVALID. Limit
# (``INFERENCE``): someone who rewrites the registry, the heads file AND every later run folder's STARTS chain
# consistently is not detected by files alone; committing the registry after each declaration (PROPOSAL, not
# automated here) would add a third anchor.
HEADS_SUFFIX = ".heads"
# Review F1 (2026-12-19): an R10 re-run started through g6_rerun (attempt line ``r10_log``: true) logs, in the same
# hash-chained registry, outside its own folder: one R10_BEGUN line before each trial is handed over (before BEGUN.txt),
# one R10_RECORD line after each record is written (record and array SHA-256s), one R10_SEAL line when a start ends
# (every file of the folder with SHA-256 and size), and g6_rerun records each comparison of a first re-run as one
# R10_COMPARISON line. Event lines carry ``of_attempt`` (never ``attempt_id`` or ``registered_list_sha256``), so they
# are never counted as attempts. g6_rerun.reattempt_problems reads them as evidence a folder cannot erase.
R10_BEGUN, R10_RECORD, R10_SEAL, R10_COMPARISON = "r10_begun", "r10_record", "r10_seal", "r10_comparison"
R10_EVENT_KINDS = (R10_BEGUN, R10_RECORD, R10_SEAL, R10_COMPARISON)


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def code_hashes(root: Path = REPO) -> dict:
    return {rel: _sha((root / rel).read_bytes()) for rel in pinned_code_files(root)}   # D53 F-3


def _canon(x):
    return json.loads(json.dumps(x, sort_keys=True))


# ------------------------------------------------------------------------------------------ IR-2: list and attempts
def registered_list_sha256(doc: dict) -> str:
    """SHA-256 of the canonical JSON of what a run is checked against: mode, config, skipped draws, compile summaries
    and the trial list restricted to TRIAL_FIELDS (the same fields ``integrity`` compares with the manifest), so it
    does not depend on whitespace, key order or the runner's added ``plan_hashes``."""
    doc = doc if isinstance(doc, dict) else {}
    body = {f: doc.get(f) for f in REGISTERED_LIST_FIELDS}
    body.update({f: doc[f] for f in G29_TIE_FIELDS if f in doc})     # review F3: hashed only when present
    body["trials"] = [{f: t.get(f) for f in TRIAL_FIELDS} for t in doc.get("trials") or [] if isinstance(t, dict)]
    return _sha(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))


def registry_path(root: Path = REPO) -> Path:
    return Path(root) / ATTEMPT_REGISTRY


def read_registry(path: Path, probs: list[str] | None = None) -> list[dict]:
    """The attempt registry: one hash-chained JSON line per declared run attempt (prev_attempt_sha256 = SHA-256 of every
    byte before the line). Chain or parse problems are appended to ``probs``."""
    probs = probs if probs is not None else []
    path = Path(path)
    out, prefix = [], b""
    for n, raw in enumerate(path.read_bytes().splitlines(keepends=True) if path.exists() else [], 1):
        if not raw.strip():
            prefix += raw
            continue
        try:
            obj = json.loads(raw)
        except ValueError:
            obj = None
        if not isinstance(obj, dict) or obj.get("prev_attempt_sha256") != _sha(prefix):
            probs.append(f"attempt registry line {n}: hash chain broken or unparsable (a line changed, removed or "
                         "inserted)")
        if isinstance(obj, dict):
            out.append(obj)
        prefix += raw
    return out


def attempt_start_problems(lines: list[dict], reg_sha: str, mode: str) -> list[str]:
    """Runner, before a FIRST start: a scored registered list is run once (G4 P-188 D-6 a mirrored, G-30)."""
    same = [x for x in lines if x.get("registered_list_sha256") == reg_sha]
    if mode == "scored" and same and SCORED_REPEAT_START_RULE == "refuse":
        return [f"registered list {reg_sha[:12]} already has {len(same)} declared attempt(s) "
                f"{[x.get('folder') for x in same]}: a scored re-attempt needs a new revision and a fresh registered "
                "seed sub-block (G4 P-188 D-6 a mirrored; G-30)"]
    return []


def heads_path(path: Path) -> Path:
    """The registry's heads file (review F2): ``X.jsonl`` -> ``X.heads.jsonl``."""
    p = Path(path)
    return p.with_name(p.stem + HEADS_SUFFIX + p.suffix)


def _append_fsync(path: Path, raw: bytes) -> None:
    with open(path, "ab") as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())


def _append_registry(path: Path, obj: dict) -> dict:
    """Appends one hash-chained registry line (prev_attempt_sha256 = SHA-256 of every byte before it) and one heads
    line (review F2), both with fsync; returns the line as written."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    before = path.read_bytes() if path.exists() else b""
    line = {**obj, "prev_attempt_sha256": _sha(before)}
    raw = (json.dumps(line, sort_keys=True) + "\n").encode("utf-8")
    _append_fsync(path, raw)
    hp = heads_path(path)
    hb = hp.read_bytes() if hp.exists() else b""
    head = {"n_lines": sum(1 for x in (before + raw).splitlines() if x.strip()), "registry_sha256": _sha(before + raw),
            "line_sha256": _sha(raw), "prev_head_sha256": _sha(hb)}
    _append_fsync(hp, (json.dumps(head, sort_keys=True) + "\n").encode("utf-8"))
    return line


def declare_attempt(path: Path, reg_sha: str, mode: str, folder: Path, time: str, extra: dict | None = None) -> dict:
    """Appends one hash-chained line (fsync) declaring a new run attempt; returns it. Called by the runner before the
    manifest of a first start is written; the attempt id is then logged in STARTS line 1 with the line's registry
    anchor (review F2). ``extra``: further fields (an R10 re-attempt's kind, reattempt_of, causes, first_folder;
    P-204 (4)(b); ``r10_log`` for an R10 re-run, review F1)."""
    path = Path(path)
    lines = read_registry(path)
    return _append_registry(path, {"seq": len(lines) + 1, "attempt_id": uuid.uuid4().hex,
                                   "registered_list_sha256": reg_sha, "mode": mode,
                                   "folder": str(Path(folder).resolve()), "time": time, **(extra or {})})


def append_event(path: Path, kind: str, of_attempt, folder: Path, time: str, **fields) -> dict:
    """Review F1: one R10 evidence line (R10_EVENT_KINDS) in the attempt registry, hash-chained like a declaration."""
    if kind not in R10_EVENT_KINDS:
        raise ValueError(f"unknown registry event kind {kind!r}")
    path = Path(path)
    return _append_registry(path, {"seq": len(read_registry(path)) + 1, "kind": kind, "of_attempt": of_attempt,
                                   "folder": str(Path(folder).resolve()), "time": time, **fields})


def events_of(lines: list[dict], attempt_id, kinds=R10_EVENT_KINDS) -> list[dict]:
    """The R10 evidence lines of one attempt, in registry order."""
    return [x for x in lines if x.get("kind") in kinds and attempt_id is not None and x.get("of_attempt") == attempt_id]


def folder_files(folder: Path) -> dict:
    """{relative path: {sha256, size}} of every file below ``folder`` (empty if it does not exist)."""
    f = Path(folder)
    if not f.is_dir():
        return {}
    out = {}
    for p in sorted(f.rglob("*")):
        if p.is_file():
            b = p.read_bytes()
            out[p.relative_to(f).as_posix()] = {"sha256": _sha(b), "size": len(b)}
    return out


def registry_anchor(path: Path, attempt_id) -> dict | None:
    """Review F2: where the declaration of ``attempt_id`` sits in the registry: {seq (1-based among non-empty lines),
    line_sha256, prefix_sha256 (every byte up to and including the line)}; None if it is not declared."""
    path = Path(path)
    prefix, n = b"", 0
    for raw in path.read_bytes().splitlines(keepends=True) if path.exists() else []:
        prefix += raw
        if not raw.strip():
            continue
        n += 1
        try:
            obj = json.loads(raw)
        except ValueError:
            continue
        if isinstance(obj, dict) and attempt_id is not None and obj.get("attempt_id") == attempt_id \
                and "registered_list_sha256" in obj:
            return {"seq": n, "line_sha256": _sha(raw), "prefix_sha256": _sha(prefix)}
    return None


def heads_problems(path: Path) -> list[str]:
    """Review F2: the heads file must be an unbroken chain, every head must match the registry's prefix of its n_lines
    lines, and the last head must count every registry line (a dropped, changed, inserted or unlogged line breaks it)."""
    path, hp = Path(path), heads_path(path)
    data = path.read_bytes() if path.exists() else b""
    ends, prefix = [], b""
    for raw in data.splitlines(keepends=True):
        prefix += raw
        if raw.strip():
            ends.append(prefix)
    if not hp.exists():
        return [f"attempt registry has {len(ends)} line(s) but no heads file {hp.name} (review F2 anchor)"] if ends \
            else []
    probs, hprefix, last = [], b"", None
    for k, raw in enumerate(hp.read_bytes().splitlines(keepends=True), 1):
        if not raw.strip():
            hprefix += raw
            continue
        try:
            h = json.loads(raw)
        except ValueError:
            h = None
        if not isinstance(h, dict) or h.get("prev_head_sha256") != _sha(hprefix):
            probs.append(f"attempt registry heads line {k}: hash chain broken or unparsable (review F2)")
        hprefix += raw
        if not isinstance(h, dict):
            continue
        n = h.get("n_lines")
        if not isinstance(n, int) or not 1 <= n <= len(ends) or _sha(ends[n - 1]) != h.get("registry_sha256"):
            probs.append(f"attempt registry heads line {k}: the registry's first {n!r} line(s) no longer match the "
                         "head written when they were appended (a line was removed, changed or inserted; review F2)")
        last = h
    if (last or {}).get("n_lines") != len(ends):
        probs.append(f"attempt registry has {len(ends)} line(s) but its heads file counts "
                     f"{(last or {}).get('n_lines')!r} (a line was removed or appended without the registry code; "
                     "review F2)")
    return probs


def attempt_report(out: Path, registered: dict | None, manifest: dict, starts: list[dict],
                   registry: Path, reattempt_ok: bool = False) -> tuple[list[str], dict]:
    """(problems, info) for the attempt rules (IR-2). Problems (each makes the run INVALID): no attempt id in STARTS
    line 1; the attempt not declared in the registry, declared twice or over another list; a broken registry chain; a
    repeat attempt (ordinal > 1) over the same registered list (REPEAT_ATTEMPT_RULE). ``info`` lists every declared
    attempt over this registered list and states them, so a first attempt's verdict names its later attempts too.
    ``reattempt_ok`` (P-204 (4)(b); only the R10 comparison sets it): this folder may be the one declared R10
    re-attempt (REATTEMPT_KIND line, attempt 2 of 2, naming attempt 1); ``reattempt_line_problems`` checks its form;
    whether its causes were allowed is decided by ``g6_rerun.compare_runs``."""
    probs: list[str] = []
    reg_sha = registered_list_sha256(registered if isinstance(registered, dict) else manifest)
    lines = read_registry(registry, probs)
    probs = [f"{p} ({registry})" for p in probs]
    aid = starts[0].get("attempt_id") if starts and isinstance(starts[0], dict) else None
    same = [x for x in lines if x.get("registered_list_sha256") == reg_sha]
    mine = [x for x in lines if aid is not None and x.get("attempt_id") == aid]
    ordinal = None
    if aid is None:
        probs.append("run folder carries no attempt id (STARTS line 1): not started by a runner that declares its "
                     "attempts in the attempt registry (IR-2)")
    elif not mine:
        probs.append(f"run attempt {aid} is not declared in the attempt registry {registry} (IR-2: every run folder "
                     "over a registered list is declared)")
    elif len(mine) > 1:
        probs.append(f"run attempt {aid} is declared {len(mine)} times in the attempt registry")
    elif mine[0].get("registered_list_sha256") != reg_sha:
        probs.append(f"run attempt {aid} was declared over registered list "
                     f"{str(mine[0].get('registered_list_sha256'))[:12]}, not this list {reg_sha[:12]}")
    else:
        ordinal = same.index(mine[0]) + 1
    probs += [f"{p} ({registry})" for p in heads_problems(registry)]          # review F2: anchor outside the file
    if ordinal is not None:                                                    # review F2: anchor in the run folder
        anchor, cur = starts[0].get("registry_anchor"), registry_anchor(registry, aid)
        if not isinstance(anchor, dict):
            probs.append(f"run attempt {aid}: STARTS line 1 carries no attempt-registry anchor (the runner writes one; "
                         "review F2)")
        elif anchor != cur:
            probs.append(f"attempt registry rewritten: the declaration of run attempt {aid} or a line before it was "
                         f"changed, removed or inserted after this folder's first start (STARTS line 1 anchor {anchor} "
                         f"!= registry now {cur}; review F2)")
    is_re = ordinal is not None and mine[0].get("kind") == REATTEMPT_KIND
    if is_re and reattempt_ok:                       # P-204 (4)(b): the one declared R10 re-attempt, form checked here
        probs += reattempt_line_problems(mine[0], same)
    elif ordinal is not None and ordinal > 1 and REPEAT_ATTEMPT_RULE == "invalid_repeat":
        probs.append(f"repeat attempt {ordinal} of {len(same)} over registered list {reg_sha[:12]} (earlier: "
                     f"{[x.get('folder') for x in same[:ordinal - 1]]}): a second run over the same list is not a "
                     "registered result and is reported beside the first (no best-of; G4 P-188 D-6 a mirrored; G-30)"
                     + ("; it is declared as an R10 re-attempt (P-204 (4)(b)), which is valid only as a reproducibility"
                        " re-run folder compared by g6_rerun.compare_runs" if is_re else ""))
    rows = [{"seq": x.get("seq"), "attempt_id": x.get("attempt_id"), "folder": x.get("folder"), "time": x.get("time"),
             "this": x.get("attempt_id") == aid, "kind": x.get("kind", "attempt"),
             **({"reattempt_of": x.get("reattempt_of"), "causes": x.get("causes")}
                if x.get("kind") == REATTEMPT_KIND else {})} for x in same]
    re_rows = [r for r in rows if r["kind"] == REATTEMPT_KIND]
    re_text = (f"; declared R10 re-attempt(s) (P-204 (4)(b)): "
               f"{[(r['seq'], r['folder'], r['causes']) for r in re_rows]}" if re_rows else "")
    if ordinal is None:
        text = (f"this run folder is not a declared attempt over registered list {reg_sha[:12]}; declared attempts "
                f"over it: {len(same)}")
    elif len(same) == 1:
        text = f"attempt 1 of 1 over registered list {reg_sha[:12]}"
    elif is_re and reattempt_ok:
        text = (f"R10 re-attempt: attempt {ordinal} of {len(same)} over registered list {reg_sha[:12]}, of attempt 1 "
                f"{same[0].get('folder')}, declared cause(s) {mine[0].get('causes')}; both attempts are reported "
                "(P-204 (4)(b); allowed only if the R10 comparison accepts the first attempt's causes)")
    else:
        others = [f"#{r['seq']} {r['folder']}" for r in rows if not r["this"]]
        text = (f"attempt {ordinal} of {len(same)} over registered list {reg_sha[:12]}; every attempt and its verdict "
                f"must be reported together (no best-of); other attempt(s): {others}"
                + ("; this first attempt is the result of record" if ordinal == 1 else
                   "; this repeat attempt is INVALID (REPEAT_ATTEMPT_RULE)"))
    text += re_text
    rb = Path(registry).read_bytes() if Path(registry).exists() else b""
    head = {"registry_sha256": _sha(rb), "lines": sum(1 for x in rb.splitlines() if x.strip())}
    text += f"; attempt registry head {head['registry_sha256'][:12]} ({head['lines']} line(s); review F2)"
    return probs, {"registered_list_sha256": reg_sha, "attempt_id": aid, "ordinal": ordinal, "count": len(same),
                   "attempts": rows, "registry": str(registry), "rule": REPEAT_ATTEMPT_RULE, "statement": text,
                   "reattempt": dict(mine[0]) if is_re else None, "registry_head": head}


# ------------------------------------------------------------------- P-204 (4)(b): the one declared R10 re-attempt
def reattempt_line_problems(line: dict, same: list[dict]) -> list[str]:
    """Form of a declared R10 re-attempt line among the attempts ``same`` over its (subset) list: it is attempt 2,
    attempt 1 is an ordinary attempt and the one it names, and no further attempt exists (REATTEMPT_MAX = 1)."""
    probs = []
    pre = "R10 re-attempt (P-204 (4)(b)): "
    pos = next((i for i, x in enumerate(same) if x is line or x == line), None)
    if pos != 1:
        probs.append(pre + f"it is attempt {None if pos is None else pos + 1} over its list, not attempt 2 (it must "
                     "follow exactly one first re-run)")
    if same and same[0].get("kind") == REATTEMPT_KIND:
        probs.append(pre + "attempt 1 over the list is itself a re-attempt")
    if same and line.get("reattempt_of") != same[0].get("attempt_id"):
        probs.append(pre + f"it names attempt {line.get('reattempt_of')!r}, not attempt 1 {same[0].get('attempt_id')!r}")
    n_re = sum(1 for x in same if x.get("kind") == REATTEMPT_KIND)
    if len(same) > 1 + REATTEMPT_MAX or n_re > REATTEMPT_MAX:
        probs.append(pre + f"{len(same)} attempts ({n_re} re-attempt(s)) over the list: at most {REATTEMPT_MAX} "
                     "re-attempt; a second re-attempt is refused")
    return probs


def reattempt_declare_problems(same: list[dict], first_folder: Path, folder: Path, causes) -> list[str]:
    """Before an R10 re-attempt is declared (g6_rerun.run_reattempt): exactly one attempt over the subset list, an
    ordinary attempt, in ``first_folder``; the new folder is another folder; at least one cause is declared."""
    pre = "R10 re-attempt (P-204 (4)(b)): "
    probs = []
    if len(same) != 1:
        probs.append(pre + f"the subset list has {len(same)} declared attempt(s); a re-attempt follows exactly one "
                     "declared first re-run" + ("; a second re-attempt is refused" if len(same) > 1 else ""))
    elif same[0].get("kind") == REATTEMPT_KIND:
        probs.append(pre + "the declared attempt is itself a re-attempt; a second re-attempt is refused")
    elif Path(str(same[0].get("folder"))).resolve() != Path(first_folder).resolve():
        probs.append(pre + f"the first re-run declared over the subset is {same[0].get('folder')}, not {first_folder}")
    if Path(folder).resolve() == Path(first_folder).resolve():
        probs.append(pre + "the re-attempt folder is the first re-run's folder")
    if not causes:
        probs.append(pre + "no cause declared")
    return probs


def reattempt_start_problems(lines: list[dict], line, reg_sha: str, out: Path) -> list[str]:
    """Runner, before the first start of a declared R10 re-attempt: the line is in the registry as written (declared
    BEFORE this start), over this list, for this folder, and it is attempt 2 of 2 over the list."""
    pre = "R10 re-attempt (P-204 (4)(b)): "
    if not isinstance(line, dict) or line.get("kind") != REATTEMPT_KIND:
        return [pre + "the given declaration is not a re-attempt line"]
    if line not in lines:
        return [pre + "not declared in the attempt registry (it must be declared before it starts)"]
    probs = []
    if line.get("registered_list_sha256") != reg_sha:
        probs.append(pre + "declared over another registered list")
    if Path(str(line.get("folder"))).resolve() != Path(out).resolve():
        probs.append(pre + f"declared for folder {line.get('folder')}, not {Path(out).resolve()}")
    same = [x for x in lines if x.get("registered_list_sha256") == reg_sha]
    probs += reattempt_line_problems(line, same)
    return probs


def pin_problems(reg_sha: str, mode, pinned_sha256) -> list[str]:
    """The registered list must be the one pinned in the freeze commit (IR-2). ``pinned_sha256``: str / tuple given by
    the caller (tests, smoke runs); None = REGISTERED_LIST_SHA256 for scored runs, no pin check for smoke runs."""
    pins = pinned_sha256 if pinned_sha256 is not None else (REGISTERED_LIST_SHA256 if mode == "scored" else None)
    if pins is None:
        return []
    pins = (pins,) if isinstance(pins, str) else tuple(pins)
    if reg_sha not in pins:
        return [f"registered list SHA-256 {reg_sha[:12]} is not a pinned registered list "
                f"({'none pinned' if not pins else [p[:12] for p in pins]}; IR-2: pinned in the freeze commit)"]
    return []


# ------------------------------------------------------------------------------------------------- per record
def no_tour_data(rec: dict) -> bool:
    """Void starts and harness-exception records carry no tour; any other record without phases and turn logs neither
    (review IR-13: an aborted / harness_error record WITH tour data is checked for H3 like any other)."""
    return bool(rec.get("void") or rec.get("harness_exception") or not (rec.get("phases") or rec.get("turn_logs")))


def format_problems(k: tuple, rec: dict) -> list[str]:
    """Review IR-11: a record whose execution order cannot be established from g6.execution_order (an old-format
    record, or lists that are not exactly the objects' keys). Under RECORD_FORMAT_RULE = "invalid_run" the run is
    INVALID: the record was not written by the registered runner's format, and no criterion may fall back to JSON key
    order."""
    if RECORD_FORMAT_RULE != "invalid_run":
        return []
    return [f"record {k}: {p}" for p in RORD.order_problems(rec)]


def h3_problems(k: tuple, rec: dict) -> list[str]:
    """Positive H3 evidence (no NOT_CHECKABLE): hidden reset, edit / model audit, cube-state discontinuity. Execution
    order from g6.execution_order (review IR-11); a record whose order is unusable is reported by format_problems
    (run INVALID), and H3 is not judged from its JSON key order."""
    if no_tour_data(rec):
        return []
    rec, fmt = RORD.ordered_view(rec)
    if fmt:
        return []
    found = [f for f in V.hidden_reset(rec) if "NOT_CHECKABLE" not in f]
    found += [f for f in C.integrity(rec) if (f.startswith("[5.1 edit-audit]") or f.startswith("[5.1 model-audit]"))
              and "not recorded" not in f]
    if H3_DISCONTINUITY_RULE == "invalid_run":         # superseded option a; decided rule: discontinuity_report
        found += state_discontinuities(rec)
    return [f"record {k}: H3 violation: {f}" for f in found]


def state_discontinuities(rec: dict) -> list[str]:
    """The oracle's physical state must change only through observed moves: after each turn, observed_state = home +
    every observed move so far; at the end, final_observed_state = home + every observed move. Checked only while every
    observed move up to that point is readable (otherwise NOT_CHECKABLE, a solve failure in criteria / g6_verdict).
    Turn order from g6.execution_order (review IR-11)."""
    rec = RORD.ordered_view(rec)[0]
    out, moves = [], []
    for _i, mv, tag, tl in C.turn_entries(rec):
        pm = tl.get("move") if isinstance(tl.get("move"), dict) else {}
        om = C._norm_move(pm.get("observed_move"))
        if om is None:
            return out
        try:
            moves += parse(om)
        except (ValueError, IndexError):
            return out
        got, _why = C.observed_cube(pm, "observed_state")
        if got is not None and got != SOLVED.apply_all(moves):
            out.append(f"cube-state discontinuity at {tag} {mv}: observed_state != home + observed moves so far")
    fin, _why = C.observed_cube(rec, "final_observed_state")
    if fin is not None and fin != SOLVED.apply_all(moves):
        out.append("cube-state discontinuity at the end: final_observed_state != state from the observed moves")
    return out


def declared_hold_problems(trials: list[dict]) -> list[str]:
    """R7 (scored runs): each trial's hold is the declared hold (G4 option B: c1 for every solve)."""
    return [f"trial {t.get('exp')}/{t.get('tid')}: hold {t.get('hold')} != {DECLARED_HOLD} "
            "(declared hold, R7)" for t in trials
            if t.get("hold") != DECLARED_HOLD]


def binding_problems(k: tuple, rec: dict, t: dict, plan_ops, plan_why) -> list[str]:
    """R3: G4 binding (fault, ops = hashed plan ops, plan path) plus the tour's seed / hold (required) and the g6
    block (``G6_BLOCK_BOUND``, and every registered scramble field: cubie and moves, RS-1) equal to the manifest
    trial."""
    probs = []
    if not rec.get("harness_exception") and not rec.get("start_failed"):
        probs += I.binding_problems(k, rec, t, plan_ops, plan_why)
        bad = [f for f in ("seed", "hold") if f not in rec or rec[f] != t.get(f)]
        if bad:
            probs.append(f"record {k}: tour {bad} missing or != the manifest trial's (R3)")
    g = rec.get("g6")
    if not isinstance(g, dict):
        return probs + [f"record {k}: g6 block missing (R3)"]
    want = {f: t.get("seed" if f == "trial_seed" else f) for f in G6_BLOCK_BOUND}
    bad = [f for f, v in want.items() if _canon(g.get(f)) != _canon(v)]
    gs, ts = g.get("scramble"), t.get("scramble")      # RS-1: every registered scramble field (cubie AND moves)
    if not isinstance(gs, dict) or not isinstance(ts, dict) or any(_canon(gs.get(f)) != _canon(v)
                                                                   for f, v in ts.items()):
        bad.append("scramble")
    if bad:
        probs.append(f"record {k}: g6 block {bad} != the manifest trial's (R3)")
    return probs


def colour_problems(k: tuple, rec: dict) -> list[str]:
    if PATHS_DISAGREE_RULE != "invalid_run" or rec.get("void") or any(
            rec.get(x) for x in ("harness_exception", "harness_error", "aborted")):
        return []                                    # no tour data to recolour (the solve fails anyway)
    if RORD.order_problems(rec):
        return []                                    # format_problems makes the run INVALID (review IR-11)
    col = V.colour_block(rec)
    # G-26 option (c) (P-202): "geometric cube != final_observed_state" is the recolouring status STATE_DISCONTINUITY,
    # the same physical event as the G-28 discontinuity (solve FAIL + review flag, discontinuity_report), not this cause
    if col is not None and col.get("status") == "PATHS_DISAGREE":
        return [f"record {k}: recolouring PATHS_DISAGREE (cubie / facelet paths disagree: oracle-model or code "
                f"inconsistency; G-26: the run is INVALID): {col.get('colour_solved_paths')}"]
    # Review F4 (strict option): STATE_DISCONTINUITY is the physical event only when the cube_logic replay of the same
    # observed moves (state_discontinuities) finds it too; otherwise the recolouring's geometric path disagrees with the
    # scorer's own replay -- a code fault, never a robot failure -- and the run is INVALID like PATHS_DISAGREE.
    if col is not None and col.get("status") == "STATE_DISCONTINUITY" and not state_discontinuities(rec):
        return [f"record {k}: recolouring PATHS_DISAGREE (geometric path: geometric cube != final_observed_state, but "
                "the cube_logic replay of the same observed moves equals it: the scorer's own paths disagree, a code "
                "fault, not a physical discontinuity; review F4, G-26 / P-204 (4)(c): the run is INVALID)"]
    return []


DISCONTINUITY_NOTE = (
    "A record cannot tell an unobserved physical slip or drop (a robot failure) from a hidden state edit (an integrity "
    "fault). Decision G-28 / G-26 option (c) (P-202, 2026-12-19), H3_DISCONTINUITY_RULE = {rule!r}: {effect}")
DISCONTINUITY_EFFECT = {
    "fail_solve_and_flag": (
        "each listed solve fails (its failed criteria and first failed op give the reason) and the run is scored with "
        "every other result kept; the run is flagged for review: the flag triggers a root-cause analysis and is never "
        "a verdict change; only positive audit evidence (hidden reset, edit audit, model audit) voids a run."),
    "fail_solve": "each listed solve fails; the run is scored (no review flag).",
    "invalid_run": "the whole run is INVALID and reports no rate (superseded option a)."}


def discontinuity_report(recs: dict) -> dict:
    """Review IR-4 / decision G-28 (c): every cube-state discontinuity in the run's records and what the decided rule
    does to it. {"trials": [{exp, tid, where}], "rule", "flag_for_review", "statement"}."""
    rows = []
    for k, rec in sorted(recs.items(), key=lambda kv: str(kv[0])):
        if isinstance(rec, dict) and not no_tour_data(rec):
            where = state_discontinuities(rec)
            if where:
                rows.append({"exp": k[0], "tid": k[1], "where": where})
    effect = DISCONTINUITY_EFFECT[H3_DISCONTINUITY_RULE]
    return {"trials": rows, "rule": H3_DISCONTINUITY_RULE,
            "flag_for_review": bool(rows) and H3_DISCONTINUITY_RULE == "fail_solve_and_flag",
            "statement": (f"{len(rows)} record(s) with a cube-state discontinuity: "
                          f"{[r['tid'] for r in rows]}. " + DISCONTINUITY_NOTE.format(
                              rule=H3_DISCONTINUITY_RULE, effect=effect)) if rows else None}


def array_problems(out: Path, k: tuple, rec: dict, line: dict | None) -> list[str]:
    """As G4 integrity(): array files listed, present, equal to the record and the ledger line."""
    probs = []
    files = rec.get("array_files")
    if not isinstance(files, dict) or set(files) - set(I.ARRAY_NAMES):
        probs.append(f"record {k}: array_files missing or with unknown names")
        files = {}
    for n in I.ARRAY_NAMES:
        ap = I.arr_path(out, k, n)
        if n not in files:
            if ap.exists():
                probs.append(f"record {k}: array file {ap.name} not listed in the record")
            continue
        f = files[n]
        if not isinstance(f, dict) or f.get("file") != ap.name or not ap.exists():
            probs.append(f"record {k}: array {n} missing")
            continue
        h = _sha(ap.read_bytes())
        if h != f.get("sha256"):
            probs.append(f"record {k}: array {n} SHA-256 differs from the record")
        if line is not None and (line.get("arrays") or {}).get(n) != h:
            probs.append(f"record {k}: array {n} SHA-256 differs from the ledger")
    if line is not None and set(line.get("arrays") or {}) != set(files):
        probs.append(f"record {k}: ledger arrays {sorted(line.get('arrays') or {})} != record {sorted(files)}")
    return probs


# --------------------------------------------------------------------------------------------------- the run
def integrity(out: Path, registered: dict | None = None, plan_root: Path = REPO, check_artifacts: bool = True,
              check_code: bool = True, code: dict | None = None, git=None, frozen_paths: list | None = None,
              repo: Path = REPO, pinned_sha256=None, attempt_registry: Path | None = None,
              reattempt_ok: bool = False):
    """(status, problems, manifest, records): status "INVALID", "INCOMPLETE" or None. ``registered``: the registered
    trials document (dict; required: without it the run is INVALID). ``code``: the current D49 code hashes (tests);
    None = computed from CODE_FILES. ``git``: read-only git callable (tests); None = G4 integrity's ``_git``.
    ``pinned_sha256`` / ``attempt_registry``: review IR-2 (``pin_problems``, ``attempt_report``); the registry defaults
    to ``registry_path(plan_root)``. ``reattempt_ok``: set only by the R10 comparison (P-204 (4)(b), attempt_report)."""
    out = Path(out)
    man_p = out / I.MANIFEST
    if not man_p.exists():
        return "INVALID", ["no manifest"], {}, {}
    try:
        manifest = json.loads(man_p.read_text(encoding="utf-8"))
        I._require(isinstance(manifest, dict) and isinstance(manifest.get("trials"), list)
                   and all(isinstance(t, dict) for t in manifest["trials"]))
    except ValueError:
        return "INVALID", ["manifest does not parse or has no trial list"], {}, {}
    probs: list[str] = []
    starts = book_lines(out / I.STARTS, "STARTS.txt", probs)
    ledger = book_lines(out / I.LEDGER, "LEDGER.txt", probs)
    # ---- manifest and registration
    mode = registered.get("mode") if isinstance(registered, dict) else manifest.get("mode")
    if manifest.get("gate") != "G6" or manifest.get("mode") != mode:
        probs.append(f"manifest gate/mode {manifest.get('gate')}/{manifest.get('mode')} != G6/{mode}")
    if not isinstance(registered, dict):
        probs.append("no registered trial list given (the run cannot be checked against its registration)")
        reg_trials = []
    else:
        if registered.get("mode") != manifest.get("mode"):
            probs.append(f"registered list mode {registered.get('mode')} != manifest mode {manifest.get('mode')}")
        for field in ("config", "skipped_draws", "compile_summaries", "start_source", "planner_data_sha256", "gaps"):
            if _canon(manifest.get(field)) != _canon(registered.get(field)):
                probs.append(f"manifest {field} differs from the registered list")
        reg_trials = registered.get("trials") if isinstance(registered.get("trials"), list) else []
    pick = [{f: t.get(f) for f in TRIAL_FIELDS} for t in manifest["trials"]]
    if _canon(pick) != _canon([{f: t.get(f) for f in TRIAL_FIELDS} for t in reg_trials if isinstance(t, dict)]):
        probs.append("manifest trial list differs from the registered list")
    if any(set(t) != set(TRIAL_FIELDS) for t in manifest["trials"]):
        probs.append("manifest trial entries have fields other than TRIAL_FIELDS")
    keys = [(t.get("exp"), t.get("tid")) for t in manifest["trials"]]
    if len(set(keys)) != len(keys):
        probs.append("manifest trial keys are not unique")
    cfg = manifest.get("config") if isinstance(manifest.get("config"), dict) else {}
    miss = [k for k in CONFIG_REQUIRED if cfg.get(k) is None]
    if miss:
        probs.append(f"manifest config lacks {miss}")
    fm = cfg.get("failure_reason_map")
    if mode == "scored" and isinstance(fm, dict) and any(v != RUNNER_FAILURE_REASON for v in fm.values()):
        probs.append(f"manifest config failure_reason_map {fm} is not all {RUNNER_FAILURE_REASON!r}")
    if mode == "scored":
        probs += declared_hold_problems(manifest["trials"])
    if mode == "scored" and cfg.get("workers", 1) != SCORED_WORKERS:
        probs.append(f"manifest config workers {cfg.get('workers')!r} != {SCORED_WORKERS} (scored)")
    # ---- code, frozen paths, artifacts
    fp = frozen_paths if frozen_paths is not None else I.runner_frozen_paths()
    if manifest.get("frozen_paths") != fp:
        probs.append("manifest frozen paths differ from run.py FROZEN_PATHS")
    if check_code:
        probs += I.code_problems(manifest, git if git is not None else I._git) + GD.planner_data_problems(manifest)
        cur = code if code is not None else code_hashes(repo)
        mc = manifest.get("g6_code_sha256") if isinstance(manifest.get("g6_code_sha256"), dict) else {}
        diff = sorted(f for f in set(mc) | set(cur) if mc.get(f) != cur.get(f))
        if diff:
            probs.append(f"D49 code differs from the manifest: {diff}")
    probs += I.starts_chain(out, "scored")[0]
    probs += [f"skipped-draw rule (R4): {p}" for p in GD.skipped_draw_problems(manifest, plan_root, mode)[0]]
    if check_artifacts:
        probs += I.artifact_problems(CR.without_plans(manifest), plan_root, repo)
        for t in CR.without_plans(manifest)["trials"]:
            try:
                if _sha((Path(plan_root) / t["plan_spec"]).read_bytes()) != t.get("plan_spec_sha256"):
                    probs.append(f"plan spec SHA-256 differs from the manifest: {t.get('exp')}/{t.get('tid')}")
            except (OSError, TypeError, KeyError) as e:
                probs.append(f"plan spec unreadable: {t.get('plan_spec')} ({type(e).__name__})")
    # ---- files, starts, ledger
    probs += extra_file_filter(I.file_problems(out, manifest, starts))
    probs += I.starts_problems(out, starts, ledger)
    probs += I.ledger_problems(out, manifest, ledger)
    begun = begun_lines(out, probs)
    led = {(x.get("exp"), x.get("tid")): x for x in ledger}
    recs, missing, plans = {}, [], {}
    for t in manifest["trials"]:
        k = (t.get("exp"), t.get("tid"))
        p = I.rec_path(out, k)
        if not p.exists():
            missing.append(k)
            for n in I.ARRAY_NAMES:
                if I.arr_path(out, k, n).exists():
                    probs.append(f"array file without its record: {k} {n}")
            continue
        data = p.read_bytes()
        try:
            rec = json.loads(data)
            I._require(isinstance(rec, dict))
        except ValueError:
            probs.append(f"record {k} does not parse")
            continue
        line = led.get(k)
        if line is None:
            probs.append(f"record {k} has no ledger line")
        elif line.get("sha256") != _sha(data):
            probs.append(f"record {k}: ledger SHA-256 differs")
        probs += array_problems(out, k, rec, line)
        probs += I.record_problems(k, rec, t, manifest, starts, mode)
        b, root = CR.bound_trial(out, manifest, t, rec, plan_root); pk = (b.get("plan"), b.get("plan_sha256"))  # noqa: E702
        if pk not in plans:
            plans[pk] = I.plan_binding(root, b)
        probs += binding_problems(k, rec, b, *plans[pk])
        if "pass" in rec and STORED_PASS_RULE == "invalid_if_present":
            probs.append(f"record {k}: carries a stored pass ({rec['pass']!r}); the runner stores none")
        probs += format_problems(k, rec)
        probs += h3_problems(k, rec)
        probs += colour_problems(k, rec)
        recs[k] = rec
    probs += begun_problems(out, manifest, starts, begun, recs) + interruption_problems(out, manifest, registered, starts, begun, recs, attempt_registry, plan_root) + camera_problems(out, manifest, starts, begun, recs, attempt_registry, plan_root)  # noqa: E501
    # ---- review IR-2: registered list pinned; this folder a declared, first attempt over it
    probs += pin_problems(registered_list_sha256(registered if isinstance(registered, dict) else manifest), mode,
                          pinned_sha256)
    probs += attempt_report(out, registered, manifest, starts,
                            attempt_registry if attempt_registry is not None else registry_path(plan_root),
                            reattempt_ok)[0]
    if probs:
        return "INVALID", probs, manifest, recs
    if missing:
        return "INCOMPLETE", [f"{len(missing)} trials without a record: {[f'{a}/{b}' for a, b in missing][:10]}"], \
            manifest, recs
    return None, [], manifest, recs


def extra_file_filter(probs: list[str]) -> list[str]:
    """G4 file_problems lists every top-level file other than MANIFEST / STARTS / LEDGER; G6 adds BEGUN.txt."""
    return [p for p in probs if p != f"foreign file: {BEGUN}"]


def begun_lines(out: Path, probs: list[str] | None = None) -> list[dict]:
    return book_lines(Path(out) / BEGUN, BEGUN, probs if probs is not None else [])


def begun_problems(out: Path, manifest: dict, starts: list[dict], begun: list[dict], recs: dict) -> list[str]:
    """BEGUN.txt (review R2): hash chain (each line's prev_begun_sha256 = SHA-256 of every byte before it); each line
    names a manifest trial and an existing start; every record was begun, in the start that wrote it, and not begun
    again after it (record start_k = the trial's last begun start); a trial present at a start is not begun in it."""
    probs = []
    bp = Path(out) / BEGUN
    prefix, n = b"", 0
    for raw in (bp.read_bytes() if bp.exists() else b"").splitlines(keepends=True):
        if not raw.strip():
            prefix += raw
            continue
        n += 1
        try:
            obj = json.loads(raw)
        except ValueError:
            obj = None
        if not isinstance(obj, dict) or obj.get("prev_begun_sha256") != _sha(prefix):
            probs.append(f"{BEGUN} line {n}: hash chain broken (a line was changed, removed or inserted)")
        prefix += raw
    keys = {(t.get("exp"), t.get("tid")) for t in manifest["trials"]}
    by_key: dict = {}
    for x in begun:
        k = (x.get("exp"), x.get("tid"))
        if k not in keys:
            probs.append(f"{BEGUN}: {k} is not a manifest trial")
        if not isinstance(x.get("start"), int) or not 1 <= x["start"] <= len(starts):
            probs.append(f"{BEGUN}: {k} names start {x.get('start')!r}, not one of 1..{len(starts)}")
        by_key.setdefault(k, []).append(x.get("start"))
    for s in starts:
        for k in s.get("present", []):
            if s.get("k") in by_key.get(tuple(k), []):
                probs.append(f"{BEGUN}: {tuple(k)} begun at start {s.get('k')} although its record was present")
    for k, rec in recs.items():
        bs = [b for b in by_key.get(k, []) if isinstance(b, int)]
        if not bs:
            probs.append(f"record {k} has no {BEGUN} line (the trial was not begun by the logged procedure)")
        elif rec.get("start_k") not in bs or max(bs) != rec.get("start_k"):
            probs.append(f"record {k}: start_k {rec.get('start_k')} is not its last {BEGUN} start {sorted(bs)}")
    return probs


def attempts(begun: list[dict]) -> dict:
    """{(exp, tid): number of BEGUN lines} (re-runs after interruptions; review R27 reports them)."""
    out: dict = {}
    for x in begun:
        k = (x.get("exp"), x.get("tid"))
        out[k] = out.get(k, 0) + 1
    return out


def check_reproduced(out: Path, **kw) -> dict:
    """Runs ``integrity`` twice; disagreement -> RERUN_REQUIRED (as G4 §7.4). Report-only notes: each start's
    frozen-path git status (G4 starts_tree_notes)."""
    s1, p1, m1, r1 = integrity(out, **kw)
    s2, p2, _m2, _r2 = integrity(out, **kw)
    starts = book_lines(Path(out) / I.STARTS, "STARTS.txt", [])
    notes = I.starts_tree_notes(starts)
    reg = kw.get("attempt_registry") or registry_path(kw.get("plan_root", REPO))
    att = attempt_report(out, kw.get("registered"), m1 or {}, starts, reg,       # IR-2: every attempt, stated
                         bool(kw.get("reattempt_ok")))[1]
    # REVIEW2 C1: every record logged for this attempt in the registry must still be in the folder, unchanged
    lp = logged_record_problems(out, read_registry(Path(reg)), att.get("attempt_id"))
    if lp:
        s1, p1 = "INVALID", [p for p in (p1 if s1 != "INCOMPLETE" else []) if p] + lp
        s2, p2 = s1, p1
    if (s1, p1) != (s2, p2):
        return {"status": "RERUN_REQUIRED", "problems": ["integrity checks did not reproduce", p1, p2],
                "reproduced": False, "manifest": m1, "records": r1, "starts_tree_notes": notes, "run_attempts": att}
    return {"status": s1, "problems": p1, "reproduced": True, "manifest": m1, "records": r1,
            "starts_tree_notes": notes, "run_attempts": att}


# ---- D53 F-3: parent-side code of other G6 lanes, pinned whenever it is present -----------------------------------
# The D53 lane (branch g6-s1-tools, merged here 2026-12-20) adds parent-side orchestration (real_start.py,
# d53_common.py) and package modules (seq_tour_adapter.py, g4_freeze.py). Since the merge, D53 patch 0002 puts the
# two package modules in CODE_FILES (so they left this list; CODE_FILES and this list stay disjoint). The two
# experiment files stay here, outside CODE_FILES (draft v1 §2.1 counts 12 D49 files): every path below that EXISTS
# under the root is pinned with CODE_FILES: it is hashed into the manifest at the first start, a resume refuses if
# the set or a hash changed, and the verdict's code check reports a difference (a file that appears or disappears
# after the start changes the set, so the run is INVALID). The list stays as it is at the freeze: moving it would change the
# pinned code and void the preparation solves (review of 2026-12-24).
PIN_WHEN_PRESENT = ("experiments/D53_g6_s1_tools/real_start.py", "experiments/D53_g6_s1_tools/d53_common.py", "experiments/D53_g6_s1_tools/practice_round.py",
                    "src/rubiknetic/g6/pose_log.py", "experiments/D49_g6_offline/g6_pose_rescore.py",
                    "experiments/D49_g6_offline/g6_camera_start.py", "experiments/D49_g6_offline/g6_camera_run.py", "experiments/D49_g6_offline/g6_camera_g5.py", *(f"experiments/D49_g6_offline/g6_guard{n}.py" for n in ("", "_child", "_probe", "_no_generator")), "experiments/D49_g6_offline/results/guard_made_up_readings_2026-12-24.json", "src/rubiknetic/cube_solve/__init__.py", "src/rubiknetic/cube_solve/facelets.py", "src/rubiknetic/cube_solve/solver.py", "src/rubiknetic/g6/reading_solver.py", "experiments/D49_g6_offline/g6_interruptions.py",
                    "experiments/D49_g6_offline/g6_go.py", "experiments/D49_g6_offline/g6_go_rule.py",
                    # draft v2 §2.1 / §10 item 7: the compile driver, its launcher and the logging wrapper
                    "experiments/D49_g6_offline/g6_compile.py", "experiments/D49_g6_offline/g6_compile_inside.py", "experiments/D49_g6_offline/gap_check.py", "experiments/D49_g6_offline/s1_compile.sh",
                    "experiments/D49_g6_offline/run_logged.sh", *GD.PLANNER_DATA)


def pinned_code_files(root: Path = REPO) -> tuple:
    """CODE_FILES plus every PIN_WHEN_PRESENT path present under ``root`` (D53 F-3), in that order, no duplicates."""
    return CODE_FILES + tuple(f for f in PIN_WHEN_PRESENT if f not in CODE_FILES and (Path(root) / f).is_file())


# Review of G-24 (iv) b, finding F1 part 4 (2026-12-22): a stated stop of a run (g6_exec.RUN_STOP_REASONS) is made
# durable as one hash-chained RUN_STOP_KIND line (``of_attempt`` = the run's attempt id; like an event line it is never
# counted as an attempt). Once it exists g6_exec.execute refuses every resume of that run and the verdicts use it.
RUN_STOP_KIND = "run_stop"


def declare_stop(path: Path, folder: Path, attempt_id, reason: str, time: str) -> dict:
    """Review F1 part 4: records the stop of run attempt ``attempt_id`` (hash-chained, fsync, heads line)."""
    if attempt_id is None:
        raise ValueError("a stop needs the run's attempt id")
    path = Path(path)
    return _append_registry(path, {"seq": len(read_registry(path)) + 1, "kind": RUN_STOP_KIND, "of_attempt": attempt_id,
                                   "folder": str(Path(folder).resolve()), "reason": reason, "time": time})


def recorded_stop(lines: list[dict], attempt_id) -> dict | None:
    """The first recorded stop of run attempt ``attempt_id`` (RUN_STOP_KIND line), or None."""
    return next((x for x in lines if x.get("kind") == RUN_STOP_KIND and attempt_id is not None
                 and x.get("of_attempt") == attempt_id), None)


def stop_resume_problems(lines: list[dict], attempt_id) -> list[str]:
    """Review F1 part 4: a run whose stop is recorded never resumes."""
    st = recorded_stop(lines, attempt_id)
    return [] if st is None else [f"the stop of run attempt {attempt_id} ({st.get('reason')!r}) is recorded in the "
                                  f"attempt registry (seq {st.get('seq')}): a stopped run never resumes (review F1)"]


# Second review of G-24 (iv) b, change C1 (REVIEW2 R2-1, 2026-12-22): every G6 run attempt logs each record it writes in
# the hash-chained attempt registry, outside its own folder: an R10 re-run as before (R10_RECORD), any other attempt as
# one RUN_RECORD line (``of_attempt``; never counted as an attempt), both with the record's and its arrays' SHA-256s.
# The runner logs the line after the record's LEDGER line; a crash between the two leaves a record with no line, and
# the next start of the run logs it then (``late``: true, ``logged_at_start``). ``logged_record_problems`` is checked by
# the verdict (``check_reproduced``) and by g6_rerun before and at an R10 comparison: a logged record that is missing
# or differs, or a record logged twice, makes the run INVALID / refuses the re-run. It turns the consistent deletion of
# a record, its arrays and its LEDGER line (R2-1) into a registry rewrite, the general limit stated above (``LIMIT``).
RUN_RECORD = "run_record"
RECORD_EVENT_KINDS = (R10_RECORD, RUN_RECORD)
LIMIT = ("a consistent rewrite of the attempt registry together with its heads file (for example both cut back to an "
         "earlier line) is not detectable from the files alone, under either R10 rule; an anchor outside the files "
         "(PROPOSAL, not built: commit the registry's head SHA-256 at each start and end) would make it detectable")


def log_record(path: Path, kind: str, attempt_id, folder: Path, time: str, **fields) -> dict:
    """REVIEW2 C1: one record line (RECORD_EVENT_KINDS) in the attempt registry, hash-chained like a declaration."""
    if kind not in RECORD_EVENT_KINDS:
        raise ValueError(f"unknown record event kind {kind!r}")
    if attempt_id is None:
        raise ValueError("a record line needs the run's attempt id")
    path = Path(path)
    return _append_registry(path, {"seq": len(read_registry(path)) + 1, "kind": kind, "of_attempt": attempt_id,
                                   "folder": str(Path(folder).resolve()), "time": time, **fields})


def logged_records(lines: list[dict], attempt_id) -> list[dict]:
    """The record lines (RECORD_EVENT_KINDS) logged for run attempt ``attempt_id``, in registry order."""
    return [x for x in lines if x.get("kind") in RECORD_EVENT_KINDS and attempt_id is not None
            and x.get("of_attempt") == attempt_id]


def unlogged_records(out: Path, ledger: list[dict], lines: list[dict], attempt_id) -> list[dict]:
    """LEDGER lines of ``out`` whose record has no record line for ``attempt_id`` yet (a crash between the LEDGER line
    and the registry line, or a record reconciled at a resume); the runner logs them at its next start."""
    seen = {(x.get("exp"), x.get("tid")) for x in logged_records(lines, attempt_id)}
    return [x for x in ledger if isinstance(x, dict) and (x.get("exp"), x.get("tid")) not in seen
            and (Path(out) / str(x.get("exp")) / f"{x.get('tid')}.json").is_file()]


def logged_record_problems(out: Path, lines: list[dict], attempt_id) -> list[str]:
    """REVIEW2 C1: every record logged for run attempt ``attempt_id`` must still exist in ``out`` with the logged record
    SHA-256 and array SHA-256s, and no record may be logged twice (a record is written once; a second line means it
    was removed and written again)."""
    probs, seen = [], set()
    out = Path(out)
    for x in logged_records(lines, attempt_id):
        k = (x.get("exp"), x.get("tid"))
        if k in seen:
            probs.append(f"record {k} of run attempt {attempt_id} is logged twice in the attempt registry (seq "
                         f"{x.get('seq')}): it was removed and written again (REVIEW2 C1)")
            continue
        seen.add(k)
        p = out / str(k[0]) / f"{k[1]}.json"
        if not p.is_file():
            probs.append(f"record {k} logged in the attempt registry (seq {x.get('seq')}) for run attempt {attempt_id} "
                         "is missing from the run folder (removed with its arrays and LEDGER line?; REVIEW2 C1)")
            continue
        if _sha(p.read_bytes()) != x.get("record_sha256"):
            probs.append(f"record {k} differs from the SHA-256 logged in the attempt registry (seq {x.get('seq')}; "
                         "REVIEW2 C1)")
        for n, s in sorted((x.get("arrays") or {}).items()):
            ap = out / str(k[0]) / f"{k[1]}.{n}.npz"
            if not ap.is_file() or _sha(ap.read_bytes()) != s:
                probs.append(f"array {n} of record {k} is missing or differs from the SHA-256 logged in the attempt "
                             f"registry (seq {x.get('seq')}; REVIEW2 C1)")
    return probs


def registry_problems(path: Path) -> list[str]:
    """REVIEW2 R2-6: the registry's hash chain and its heads file, as the verdict checks them (used by a resume)."""
    probs: list[str] = []
    read_registry(Path(path), probs)
    return probs + heads_problems(Path(path))


# ---- draft v3.1: memory and restart rule (g6_interruptions.py) ---------------------------------------------------------
def log_interruption(path: Path, kind: str, attempt_id, folder: Path, time: str, **fields) -> dict:
    """One line of the interruption rule (``g6_interruptions.KINDS``) in the attempt registry, hash-chained; never counted as a run attempt."""
    import g6_interruptions as IN
    if kind not in IN.KINDS:
        raise ValueError(f"unknown interruption event kind {kind!r}")
    if attempt_id is None:
        raise ValueError("an interruption line needs the run's attempt id")
    path = Path(path)
    return _append_registry(path, {"seq": len(read_registry(path)) + 1, "kind": kind, "of_attempt": attempt_id,
                                   "folder": str(Path(folder).resolve()), "time": time, **fields})


def interruption_problems(out: Path, manifest: dict, registered, starts: list[dict], begun: list[dict], recs: dict,
                          attempt_registry, plan_root: Path) -> list[str]:
    """Each problem makes the run INVALID. The rule is on if the registered list or the manifest asks for it."""
    import g6_interruptions as IN
    if not (IN.required(manifest) or IN.required(registered)):
        return []
    reg = Path(attempt_registry) if attempt_registry is not None else registry_path(plan_root)
    lines = read_registry(reg)
    import g6_go                                      # a scored run needs the go rule's result, checked again here
    go = g6_go.start_problems(manifest, reg)
    aid = starts[0].get("attempt_id") if starts and isinstance(starts[0], dict) else None
    return go + [f"interruption rule: {p}" for p in IN.problems(out, begun, set(recs), lines, aid, len(starts))]


# ---- draft v3.1 §3: the start of a camera solve (g6_camera_run.py) ----------------------------------------------------------------------
def log_camera(path: Path, kind: str, attempt_id, folder: Path, time: str, **fields) -> dict:
    """One line of ``g6_camera_run.KINDS`` in the attempt registry, hash-chained; written by the runner, never counted as a run attempt. If the same line stands
    there already (its answer could not be written, review L1), it is returned and not written again."""
    if kind not in CR.KINDS or attempt_id is None:
        raise ValueError(f"camera line {kind!r} of attempt {attempt_id!r}")
    path = Path(path)
    for x in read_registry(path):
        if (x.get("kind"), x.get("of_attempt")) == (kind, attempt_id) and all(x.get(q) == fields.get(q) for q in ("exp", "tid", "attempt")):
            if any(x.get(q) != v for q, v in fields.items()):
                raise ValueError(f"camera line {kind!r} for {fields.get('tid')} attempt {fields.get('attempt')} stands there with another file: nothing is read twice")
            return x
    return _append_registry(path, {"seq": len(read_registry(path)) + 1, "kind": kind, "of_attempt": attempt_id,
                                   "folder": str(Path(folder).resolve()), "time": time, **fields})


def camera_problems(out: Path, manifest: dict, starts: list[dict], begun: list[dict], recs: dict, attempt_registry, plan_root: Path) -> list[str]:
    reg = Path(attempt_registry) if attempt_registry is not None else registry_path(plan_root)
    aid = starts[0].get("attempt_id") if starts and isinstance(starts[0], dict) else None
    return CR.problems(out, manifest, begun, recs, read_registry(reg), aid)


def book_lines(path: Path, label: str, probs: list[str]) -> list[dict]:
    """G4's ``_lines``. Bytes that are no UTF-8 (a bad disk) are a line that does not parse, as in the second scorer; there they end the verdict with an error."""
    try:
        return I._lines(path, label, probs)
    except UnicodeDecodeError:
        out = []
    for i, raw in enumerate(Path(path).read_bytes().splitlines(), 1):
        try:
            obj = json.loads(raw) if raw.strip() else None
        except ValueError:
            probs.append(f"{label} line {i} does not parse")
            continue
        if isinstance(obj, dict):
            out.append(obj)
        elif raw.strip():
            probs.append(f"{label} line {i} is not an object")
    return out
