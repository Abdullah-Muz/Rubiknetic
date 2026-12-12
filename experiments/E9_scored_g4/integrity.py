"""Run-integrity checks of a G4 results folder (experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md §5.6, §7.1-§7.4; DRAFT,
not in force). Read-only and deterministic: it opens files for reading only, never writes into the results folder, and
may be re-run. It imports neither the executor (seq_tour, handoff, signals, two_arm) nor the runner: every file-name
rule and limit below is its own copy (tests check the copies agree with run.py), and run.py's FROZEN_PATHS is read by
parsing its source, not by executing it.

INVALID     no manifest or an unparsable one; a record or ledger/start line that does not parse; a ledger SHA-256
            mismatch (record or array file); a record without a ledger line; a ledger key with more than one line, no
            record, or not in the manifest; an array file missing, unlisted or differing from its record; any file the
            run procedure does not produce, including a temporary file anywhere outside _interrupted/; an unlogged
            _interrupted/ file; an inconsistent STARTS.txt; more than MAX_STARTS starts; the manifest's trial list
            differing from the registered list; (scored) frozen paths differing from run.py's, or differing between the
            manifest commit and HEAD, or uncommitted; an artifact or plan SHA-256 differing from the manifest; a record's
            metadata differing from its manifest entry or from its start; a config without the required values; the
            manifest's config or skipped_draws differing from the registered list's (when the list document is given);
            (scored) a config whose failure_reason_map is not all "OTHER" (P-187 #8 a) or whose workers is not 1
            (P-187 #15 a);
            a record whose tour-written fault, ops or plan differ from its manifest entry and the hashed plan
            (binding_problems, pre-review B2);
            a broken STARTS hash chain (§7.3, R3-69: a chained line whose manifest_sha256 / prev_starts_sha256 do not
            match; in scored mode, or after a chained line, a line without the chain);
            (scored) a record without `mem_wait` (§7.1; smoke records of the older runner stay accepted).
INCOMPLETE  a manifest trial without a record; NOT PASSED once MAX_STARTS starts are used.
None        integrity holds: the criteria (criteria.py, §5) decide PASS / NOT PASSED.
Report only (P-188 D-4 a: the runner refuses a start with a dirty frozen path; option b, an integrity finding, was not
chosen): each STARTS line's `frozen_porcelain` (starts_tree_notes; check_reproduced's "starts_tree_notes"). Also report
only: smoke STARTS lines accepted without the hash chain (starts_chain_notes; check_reproduced's "starts_chain_notes").

§7.4: a file-read INVALID must reproduce: `check_reproduced` runs the checks twice and reports RERUN_REQUIRED when the
two runs disagree. Every verdict run is kept by `keep_verdict_run` as verdict_runs/VERDICT_<UTC, microseconds>.md/.json
in exclusive-create mode (never overwritten).

Usage: python integrity.py RESULTS_DIR --trials TRIALS_FILE [--mode scored|smoke] [--plan-root DIR] [--no-artifacts]
       [--no-code] [--keep]
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
RUNNER = HERE / "run.py"

MANIFEST, STARTS, LEDGER, INTERRUPTED = "MANIFEST.json", "STARTS.txt", "LEDGER.txt", "_interrupted"
ARRAY_NAMES = ("trace", "signals")
MAX_STARTS = 6
TRIAL_FIELDS = ("exp", "tid", "seed", "hold", "sequence", "plan", "fault", "fault_op", "scored", "draw_seed", "r")
CONFIG_REQUIRED = ("min_free_mem_gb", "min_free_disk_gb", "void_policy", "failure_reason_map", "seed_ranges")
TMP_SUFFIXES = (".json.tmp",) + tuple(f".{n}.npz.tmp" for n in ARRAY_NAMES)
FAULT_OP_KIND = {"TF1": "b_receive", "TF2": "b_receive", "TF3": "turn", "TF4": "turn", "TF5": "b_receive"}  # run.py copy
RUNNER_FAILURE_REASON = "OTHER"        # run.py copy: P-187 #8 a, the runner's reason for harness exceptions / void starts
SCORED_WORKERS = 1                     # run.py copy: P-187 #15 a, scored concurrency 1
CHAIN_KEYS = ("manifest_sha256", "prev_starts_sha256")   # run.py copy: §7.3 STARTS hash chain (R3-69)


def _require(cond: bool) -> None:
    """A shape check that survives python -O (an assert statement would be stripped)."""
    if not cond:
        raise ValueError("unexpected document shape")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canon(x):
    return json.loads(json.dumps(x, sort_keys=True))


def _lines(path: Path, label: str, probs: list[str]) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for i, x in enumerate(path.read_text(encoding="utf-8").splitlines()):
        if not x.strip():
            continue
        try:
            obj = json.loads(x)
        except ValueError:
            probs.append(f"{label} line {i + 1} does not parse")
            continue
        if not isinstance(obj, dict):
            probs.append(f"{label} line {i + 1} is not an object")
            continue
        out.append(obj)
    return out


def rec_path(out: Path, k: tuple) -> Path:
    return out / k[0] / f"{k[1]}.json"


def arr_path(out: Path, k: tuple, name: str) -> Path:
    return out / k[0] / f"{k[1]}.{name}.npz"


def runner_frozen_paths(runner: Path = RUNNER) -> list[str]:
    """run.py's FROZEN_PATHS, read from its source (no import, no execution)."""
    tree = ast.parse(runner.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "FROZEN_PATHS" for t in node.targets):
            return ast.literal_eval(node.value)
    raise ValueError(f"FROZEN_PATHS not found in {runner}")


def _git(*args: str) -> str:
    """Read-only git (--no-optional-locks: `git status` never rewrites the index of the tree it reads)."""
    cmd = ["git", "--no-optional-locks", "-c", "core.filemode=false", "-c", "safe.directory=*", "-C", str(REPO), *args]
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip()


def starts_tree_notes(starts: list[dict]) -> list[str]:
    """REPORT ONLY (P-188 D-4 a, not an integrity finding): what each STARTS line logged as `frozen_porcelain` (run.py's
    `git status --porcelain -- FROZEN_PATHS` at that start). D-4 a makes the runner refuse a start with a dirty frozen
    path; option b (a dirty frozen path as an integrity finding) was not chosen, so these notes never change a status.
    A line that lists paths means the start was not made by a D-4 runner (or the check was bypassed): reported so the
    reader sees it. A line without the key comes from a runner before D-4 (e.g. the D10 pilot at e3fa63b); null means
    the runner did not read git (unit-test runs only)."""
    notes = []
    for s in starts:
        k = s.get("k")
        if "frozen_porcelain" not in s:
            notes.append(f"start {k}: frozen-path git status not logged (runner before P-188 D-4 a)")
        elif s["frozen_porcelain"] is None:
            notes.append(f"start {k}: frozen-path git status not read (check_git off)")
        elif s["frozen_porcelain"]:
            lines = s["frozen_porcelain"] if isinstance(s["frozen_porcelain"], list) else [s["frozen_porcelain"]]
            notes.append(f"start {k}: frozen paths dirty at the start (refused by a D-4 runner): "
                         + "; ".join(str(x) for x in lines))
    return notes


def starts_chain_problems(starts_bytes: bytes, manifest_bytes: bytes | None, mode: str) -> tuple[list[str], list[str]]:
    """§7.3 (R3-69) STARTS hash chain (run.py copy; a test checks they agree): (problems, notes). A line with the chain
    must carry `manifest_sha256` = SHA-256 of MANIFEST.json and `prev_starts_sha256` = SHA-256 of every STARTS.txt byte
    before it (the first line: of the empty file). A line without both keys (a runner before R3-69, e.g. the D10 pilot
    at e3fa63b) is a problem in scored mode, and in smoke mode once a chained line has appeared; otherwise it is
    accepted with a note (starts_chain_notes). A cut tail is not visible here (review 1 NM1)."""
    probs: list[str] = []
    notes: list[str] = []
    man_sha = None if manifest_bytes is None else sha256(manifest_bytes)
    prefix, n, chained = b"", 0, False
    for raw in starts_bytes.splitlines(keepends=True):
        if not raw.strip():
            prefix += raw
            continue
        n += 1
        try:
            obj = json.loads(raw)
        except ValueError:
            obj = None
        if not isinstance(obj, dict):
            probs.append(f"STARTS line {n}: not a JSON object (hash chain not checkable)")
            prefix += raw
            continue
        has = [k for k in CHAIN_KEYS if k in obj]
        if len(has) < len(CHAIN_KEYS):
            if has or mode == "scored" or chained:
                probs.append(f"STARTS line {n} (start {obj.get('k')}): hash chain keys missing "
                             f"({[k for k in CHAIN_KEYS if k not in obj]}; §7.3)")
            else:
                notes.append(f"start {obj.get('k')}: STARTS line without the hash chain (runner before §7.3 R3-69); "
                             "accepted in smoke mode")
        else:
            chained = True
            if obj["prev_starts_sha256"] != sha256(prefix):
                probs.append(f"STARTS line {n} (start {obj.get('k')}): prev_starts_sha256 is not the SHA-256 of the "
                             "STARTS content before it (an earlier line was changed, removed or inserted)")
            if obj["manifest_sha256"] != man_sha:
                probs.append(f"STARTS line {n} (start {obj.get('k')}): manifest_sha256 is not the SHA-256 of "
                             "MANIFEST.json")
        prefix += raw
    return probs, notes


def starts_chain(out: Path, mode: str) -> tuple[list[str], list[str]]:
    """starts_chain_problems on the folder's STARTS.txt and MANIFEST.json (read-only; absent files read as empty /
    None)."""
    sp, mp = Path(out) / STARTS, Path(out) / MANIFEST
    return starts_chain_problems(sp.read_bytes() if sp.exists() else b"", mp.read_bytes() if mp.exists() else None,
                                 mode)


def starts_chain_notes(out: Path, mode: str) -> list[str]:
    """REPORT ONLY: the STARTS lines accepted without the hash chain (smoke runs of a runner before R3-69)."""
    return starts_chain(out, mode)[1]


def code_problems(manifest: dict, git=_git) -> list[str]:
    """The verdict must run against the frozen code: no frozen path differs between the manifest commit and HEAD, and
    none has uncommitted changes."""
    base = str(manifest.get("commit", "")).split("+")[0]
    try:
        diff = git("diff", "--name-only", base, "HEAD", "--", *manifest["frozen_paths"])
        dirty = git("status", "--porcelain", "--", *manifest["frozen_paths"])
    except Exception as e:  # noqa: BLE001
        return [f"cannot verify the frozen code: {e}"]
    probs = []
    if diff:
        probs.append(f"frozen paths differ between the manifest commit and HEAD: {diff}")
    if dirty:
        probs.append(f"frozen paths have uncommitted changes: {dirty}")
    return probs


def registered_doc(trials_file: Path) -> dict:
    return json.loads(Path(trials_file).read_text(encoding="utf-8"))


def registered_trials(trials_file: Path) -> tuple[str, list[dict]]:
    doc = registered_doc(trials_file)
    return doc.get("mode"), [{k: t.get(k) for k in TRIAL_FIELDS} for t in doc.get("trials", [])]


def op_label(o) -> str:
    """seq_tour's record encoding of a compiled-plan op (rec["ops"]): "turn:<move>" for a turn, else the op kind (own
    copy; a test pins it to seq_tour.py's source)."""
    o = o if isinstance(o, dict) else {}
    return str(o.get("op")) + (":" + str(o.get("move")) if o.get("op") == "turn" else "")


def plan_binding(plan_root: Path, t: dict) -> tuple[list[str] | None, str | None]:
    """(the record ops the manifest's hashed plan implies, None) or (None, why not)."""
    try:
        data = (Path(plan_root) / t["plan"]).read_bytes()
    except (OSError, TypeError, KeyError) as e:
        return None, f"plan {t.get('plan')} unreadable ({type(e).__name__})"
    if sha256(data) != t.get("plan_sha256"):
        return None, f"plan {t.get('plan')} differs from the manifest's SHA-256"
    try:
        ops = json.loads(data).get("ops")
        _require(isinstance(ops, list))
    except (ValueError, AttributeError):
        return None, f"plan {t.get('plan')} has no ops list"
    return [op_label(o) for o in ops], None


def _same_plan(recorded, registered: str) -> bool:
    """The record's plan path (seq_tour writes the absolute path it opened) names the manifest's repo-relative plan."""
    if not isinstance(recorded, str) or not recorded:
        return False
    r = recorded.replace("\\", "/")
    return r == registered or r.endswith("/" + registered)


def binding_problems(k: tuple, rec: dict, t: dict, plan_ops: list[str] | None, plan_why: str | None) -> list[str]:
    """Pre-review B2: the tour-written fields must be those of the trial the manifest registers, so a fault trial is
    never judged as another kind (criteria takes the kind from the record's own `fault`):
      * rec["fault"] == the manifest's fault: None for a clean trial, else {"id": fault, "op": fault_op, "op_kind":
        FAULT_OP_KIND[fault]} (seq_tour's format); a missing field cannot be confirmed and is a problem;
      * rec["ops"] == the ops of the manifest's hashed plan, in seq_tour's encoding (op_label);
      * rec["plan"] names the manifest's plan file.
    Not applied to a runner exception record (harness_exception set by run.exception_record: the tour returned
    nothing, so these fields do not exist); criteria fails such a record ([5.1 harness]), so it can never pass."""
    if rec.get("harness_exception"):
        return []
    bad = []
    want = None if t.get("fault") is None else {"id": t["fault"], "op": t.get("fault_op"),
                                                 "op_kind": FAULT_OP_KIND.get(t["fault"])}
    if "fault" not in rec:
        bad.append("fault not recorded")
    else:
        f = rec["fault"]
        got = None if f is None else ({x: f.get(x) for x in ("id", "op", "op_kind")} if isinstance(f, dict) else f)
        if canon(got) != canon(want):
            bad.append(f"fault {f!r} != registered {want!r}")
    if plan_ops is None:
        bad.append(f"ops cannot be checked: {plan_why}")
    elif rec.get("ops") != plan_ops:
        bad.append("ops differ from the manifest's hashed plan")
    if not _same_plan(rec.get("plan"), t.get("plan")):
        bad.append(f"plan {rec.get('plan')!r} is not the manifest's {t.get('plan')!r}")
    return [f"record {k}: does not carry its registered trial (B2): {'; '.join(bad)}"] if bad else []


def _is_tmp_of(rel_parts: tuple, keys: set) -> bool:
    if len(rel_parts) != 2 or not rel_parts[1].startswith("."):
        return False
    return any(rel_parts[1].endswith(s) and (rel_parts[0], rel_parts[1][1:-len(s)]) in keys for s in TMP_SUFFIXES)


def file_problems(out: Path, manifest: dict, starts: list[dict]) -> list[str]:
    """Every file must be one the procedure produces: MANIFEST/STARTS/LEDGER, a manifest trial's record or array
    file, or a logged _interrupted/ file. At verdict time no temporary file may remain anywhere."""
    keys = {(t["exp"], t["tid"]) for t in manifest["trials"]}
    exps = {t["exp"] for t in manifest["trials"]}
    allowed = {rec_path(out, k) for k in keys} | {arr_path(out, k, n) for k in keys for n in ARRAY_NAMES}
    logged = {o.get("moved_to") for s in starts for o in s.get("orphans", []) if isinstance(o, dict)}
    probs = []
    for p in sorted(out.iterdir()):
        if p.is_file():
            if p.name not in (MANIFEST, STARTS, LEDGER):
                probs.append(f"foreign file: {p.name}")
        elif p.name == INTERRUPTED:
            for f in sorted(p.rglob("*")):
                rel = f.relative_to(out).as_posix()
                if f.is_dir() or rel not in logged:
                    probs.append(f"unlogged file in {INTERRUPTED}/: {rel}")
        elif p.name not in exps:
            probs.append(f"foreign directory: {p.name}/")
        else:
            for f in sorted(p.rglob("*")):
                rel = f.relative_to(out)
                if _is_tmp_of(rel.parts, keys):
                    probs.append(f"temporary file at verdict time: {rel.as_posix()}")
                elif f not in allowed:
                    probs.append(f"foreign file: {rel.as_posix()}")
    return probs


def starts_problems(out: Path, starts: list[dict], ledger: list[dict]) -> list[str]:
    """STARTS.txt consistency: numbered 1..K; at most MAX_STARTS; every ledger line's start in 1..K; reconciled lines
    match the logged plans; every record present at a start still exists with its ledger SHA-256."""
    probs = []
    if len(starts) > MAX_STARTS:
        probs.append(f"{len(starts)} starts logged; at most {MAX_STARTS} are allowed")
    ks = [s.get("k") for s in starts]
    if ks != list(range(1, len(starts) + 1)):
        probs.append(f"STARTS.txt numbering {ks}")
    if ledger and not starts:
        probs.append("ledger lines but no start logged")
    planned = {(s.get("k"), tuple(r.get("key", ()))) for s in starts for r in s.get("reconciled", [])}
    for x in ledger:
        if not isinstance(x.get("start"), int) or not 1 <= x["start"] <= len(starts):
            probs.append(f"ledger line {x.get('exp')}/{x.get('tid')} has start {x.get('start')}")
        if x.get("reconciled") and (x.get("start"), (x.get("exp"), x.get("tid"))) not in planned:
            probs.append(f"reconciled ledger line {x.get('exp')}/{x.get('tid')} not in the logged plan")
    led = {(x.get("exp"), x.get("tid")): x.get("sha256") for x in ledger}
    for s in starts:
        for k in s.get("present", []):
            k = tuple(k)
            p = rec_path(out, k)
            if not p.exists():
                probs.append(f"record {k} present at start {s.get('k')} is missing")
            elif k in led and led[k] != sha256(p.read_bytes()):
                probs.append(f"record {k} changed since start {s.get('k')}")
    return probs


def ledger_problems(out: Path, manifest: dict, ledger: list[dict]) -> list[str]:
    keys = {(t["exp"], t["tid"]) for t in manifest["trials"]}
    count: dict = {}
    for x in ledger:
        k = (x.get("exp"), x.get("tid"))
        count[k] = count.get(k, 0) + 1
    probs = [f"ledger key {k} has {n} lines" for k, n in count.items() if n > 1]
    probs += [f"ledger key {k} is not a manifest trial" for k in count if k not in keys]
    probs += [f"ledger key {k} has no record" for k in count if k in keys and not rec_path(out, k).exists()]
    return probs


def artifact_problems(manifest: dict, plan_root: Path = REPO, repo: Path = REPO) -> list[str]:
    probs = []
    for rel, h in sorted((manifest.get("artifacts") or {}).items()):
        p = Path(rel) if Path(rel).is_absolute() else repo / rel
        try:
            if sha256(p.read_bytes()) != h:
                probs.append(f"artifact SHA-256 differs from the manifest: {rel}")
        except OSError as e:
            probs.append(f"artifact unreadable: {rel} ({type(e).__name__})")
    for t in manifest["trials"]:
        try:
            if sha256((plan_root / t["plan"]).read_bytes()) != t.get("plan_sha256"):
                probs.append(f"plan SHA-256 differs from the manifest: {t['exp']}/{t['tid']} {t['plan']}")
        except OSError as e:
            probs.append(f"plan unreadable: {t['plan']} ({type(e).__name__})")
    return probs


def record_problems(k: tuple, rec: dict, t: dict, manifest: dict, starts: list[dict], mode: str) -> list[str]:
    """§7.1 record schema: the runner's metadata must equal the manifest entry and the start it names."""
    probs = []
    spec = rec.get("spec")
    want = {"experiment": t["exp"], "trial_id": t["tid"], "manifest_commit": manifest.get("commit"),
            "scored": mode == "scored", "smoke": mode != "scored", "draw_seed": t.get("draw_seed"),
            "replacement_r": t.get("r"), "plan_sha256": t.get("plan_sha256")}
    bad = [f for f, v in want.items() if rec.get(f) != v]
    if canon(spec) != canon(t):
        bad.append("spec")
    for f in ("seed", "hold"):                                   # the tour's own fields, when the tour recorded them
        if f in rec and rec[f] != t.get(f):
            bad.append(f)
    sk = rec.get("start_k")
    if not isinstance(sk, int) or not 1 <= sk <= len(starts):
        bad.append("start_k")
    elif rec.get("start_head") != starts[sk - 1].get("head"):
        bad.append("start_head")
    for f in ("loadavg_start", "free_mem_gb_start", "peak_rss_mb", "failure_reason", "load_retries"):
        if f not in rec:
            bad.append(f"{f} (missing)")
    if mode == "scored":              # §7.1 (P-186 (3), P-187 N-R3-6 a): scored records only; the D10 smoke records
        if "mem_wait" not in rec:     # were written at e3fa63b without it and stay accepted in smoke mode
            bad.append("mem_wait (missing)")
        elif rec["mem_wait"] is not None and not isinstance(rec["mem_wait"], dict):
            bad.append("mem_wait (not null or an object)")
    if bad:
        probs.append(f"record {k}: metadata differs from the manifest or its start: {bad}")
    return probs


def integrity(out: Path, mode: str = "scored", trials_file: Path | None = None, registered: list | None = None,
              plan_root: Path = REPO, check_artifacts: bool = True, check_code: bool = True,
              frozen_paths: list | None = None, git=_git, repo: Path = REPO):
    """Returns (status, problems, manifest, records). status: "INVALID", "INCOMPLETE", "NOT PASSED" (incomplete after
    MAX_STARTS starts) or None (integrity holds). The registered list comes from `trials_file` (or `registered`: the
    list document as a dict, or for tests a list of trial dicts, which skips the config / skipped_draws comparison)."""
    out = Path(out)
    man_p = out / MANIFEST
    if not man_p.exists():
        return "INVALID", ["no manifest"], {}, {}
    try:
        manifest = json.loads(man_p.read_text(encoding="utf-8"))
        _require(isinstance(manifest, dict) and isinstance(manifest.get("trials"), list))
    except ValueError:
        return "INVALID", ["manifest does not parse or has no trial list"], {}, {}
    probs: list[str] = []
    starts = _lines(out / STARTS, "STARTS.txt", probs)
    ledger = _lines(out / LEDGER, "LEDGER.txt", probs)

    if manifest.get("gate") != "G4" or manifest.get("mode") != mode:
        probs.append(f"manifest gate/mode {manifest.get('gate')}/{manifest.get('mode')} != G4/{mode}")
    reg_doc = None
    if registered is None:
        if trials_file is None:
            probs.append("no registered trial list given")
            registered = []
        else:
            try:
                reg_doc = registered_doc(trials_file)
                _require(isinstance(reg_doc, dict) and isinstance(reg_doc.get("trials", []), list))
            except (OSError, ValueError):
                return "INVALID", ["the registered trial list does not parse"], manifest, {}
    elif isinstance(registered, dict):
        reg_doc = registered
    if reg_doc is not None:
        if reg_doc.get("mode") != mode:
            probs.append(f"registered list mode {reg_doc.get('mode')} != {mode}")
        registered = reg_doc.get("trials") or []
        for field in ("config", "skipped_draws"):            # pre-review B4 (a resume compares them; the verdict too)
            if canon(manifest.get(field)) != canon(reg_doc.get(field)):
                probs.append(f"manifest {field} differs from the registered {mode} list")
    man_trials = [{k: t.get(k) for k in TRIAL_FIELDS} for t in manifest["trials"]]
    if canon(man_trials) != canon([{k: t.get(k) for k in TRIAL_FIELDS} for t in registered]):
        probs.append(f"manifest trial list differs from the registered {mode} list")
    if any(set(t) != set(TRIAL_FIELDS) | {"plan_sha256"} for t in manifest["trials"]):
        probs.append("manifest trial entries have unexpected fields")
    keys = [(t.get("exp"), t.get("tid")) for t in manifest["trials"]]
    if len(set(keys)) != len(keys):
        probs.append("manifest trial keys are not unique")
    cfg = manifest.get("config") or {}
    missing_cfg = [k for k in CONFIG_REQUIRED if cfg.get(k) is None]
    if missing_cfg:
        probs.append(f"manifest config lacks {missing_cfg}")
    fm = cfg.get("failure_reason_map")
    if mode == "scored" and isinstance(fm, dict) and any(v != RUNNER_FAILURE_REASON for v in fm.values()):
        probs.append(f"manifest config failure_reason_map {fm} is not all {RUNNER_FAILURE_REASON!r} (P-187 #8 a)")
    if mode == "scored" and cfg.get("workers", 1) != SCORED_WORKERS:
        probs.append(f"manifest config workers {cfg.get('workers')!r} != {SCORED_WORKERS} (scored concurrency 1, "
                     "P-187 #15 a)")
    if mode == "scored":
        fp = frozen_paths if frozen_paths is not None else runner_frozen_paths()
        if manifest.get("frozen_paths") != fp:
            probs.append("manifest frozen paths differ from run.py FROZEN_PATHS")
        if check_code:
            probs += code_problems(manifest, git)
    probs += starts_chain(out, mode)[0]                       # §7.3 (R3-69) STARTS hash chain
    if check_artifacts:
        probs += artifact_problems(manifest, plan_root, repo)

    probs += file_problems(out, manifest, starts)
    probs += starts_problems(out, starts, ledger)
    probs += ledger_problems(out, manifest, ledger)
    led = {(x.get("exp"), x.get("tid")): x for x in ledger}
    recs, missing, plans = {}, [], {}
    for t in manifest["trials"]:
        k = (t["exp"], t["tid"])
        p = rec_path(out, k)
        if not p.exists():
            missing.append(f"{k[0]}/{k[1]}")
            for n in ARRAY_NAMES:
                if arr_path(out, k, n).exists():
                    probs.append(f"array file without its record: {k} {n}")
            continue
        data = p.read_bytes()
        try:
            rec = json.loads(data)
            _require(isinstance(rec, dict))
        except ValueError:
            probs.append(f"record {k} does not parse")
            continue
        line = led.get(k)
        if line is None:
            probs.append(f"record {k} has no ledger line")
        elif line.get("sha256") != sha256(data):
            probs.append(f"record {k}: ledger SHA-256 differs")
        files = rec.get("array_files")
        if not isinstance(files, dict) or set(files) - set(ARRAY_NAMES):
            probs.append(f"record {k}: array_files missing or with unknown names")
            files = {}
        for n in ARRAY_NAMES:
            ap = arr_path(out, k, n)
            if n not in files:
                if ap.exists():
                    probs.append(f"record {k}: array file {ap.name} not listed in the record")
                continue
            f = files[n]
            if not isinstance(f, dict) or f.get("file") != ap.name or not ap.exists():
                probs.append(f"record {k}: array {n} missing")
                continue
            h = sha256(ap.read_bytes())
            if h != f.get("sha256"):
                probs.append(f"record {k}: array {n} SHA-256 differs from the record")
            if line is not None and (line.get("arrays") or {}).get(n) != h:
                probs.append(f"record {k}: array {n} SHA-256 differs from the ledger")
        if line is not None and set(line.get("arrays") or {}) != set(files):
            probs.append(f"record {k}: ledger arrays {sorted(line.get('arrays') or {})} != record {sorted(files)}")
        probs += record_problems(k, rec, t, manifest, starts, mode)
        pk = (t.get("plan"), t.get("plan_sha256"))
        if pk not in plans:
            plans[pk] = plan_binding(plan_root, t)
        probs += binding_problems(k, rec, t, *plans[pk])
        recs[k] = rec
    if probs:
        return "INVALID", probs, manifest, recs
    if missing:
        msg = [f"{len(missing)} trials without a record: {missing[:10]}"]
        if len(starts) >= MAX_STARTS:
            return "NOT PASSED", msg + [f"incomplete after {MAX_STARTS} starts (§7.3)"], manifest, recs
        return "INCOMPLETE", msg, manifest, recs
    return None, [], manifest, recs


def check_reproduced(out: Path, **kw) -> dict:
    """§7.4: runs the checks twice; an INVALID (or any status) must reproduce. A disagreement (e.g. a transient empty
    read on /mnt/c) gives RERUN_REQUIRED, never a verdict."""
    s1, p1, _, r1 = integrity(out, **kw)
    s2, p2, _, r2 = integrity(out, **kw)
    notes = starts_tree_notes(_lines(Path(out) / STARTS, "STARTS.txt", []))    # report only (P-188 D-4 a)
    chain_notes = starts_chain_notes(out, kw.get("mode", "scored"))             # report only (R3-69, smoke)
    if (s1, p1) != (s2, p2):
        return {"status": "RERUN_REQUIRED", "problems": ["integrity checks did not reproduce", p1, p2],
                "reproduced": False, "starts_tree_notes": notes, "starts_chain_notes": chain_notes}
    return {"status": s1, "problems": p1, "reproduced": True, "n_records": len(r1), "starts_tree_notes": notes,
            "starts_chain_notes": chain_notes}


def keep_verdict_run(results_dir: Path, text: str, obj: dict, now: datetime | None = None) -> tuple[Path, Path]:
    """§7.4: writes verdict_runs/VERDICT_<UTC %Y%m%dT%H%M%S.%fZ>.md and .json next to the results folder, in
    exclusive-create mode (an existing name is never overwritten: FileExistsError)."""
    ts = (now or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%S.%fZ")
    runs = Path(results_dir).parent / "verdict_runs"
    runs.mkdir(exist_ok=True)
    md, js = runs / f"VERDICT_{ts}.md", runs / f"VERDICT_{ts}.json"
    if js.exists():
        raise FileExistsError(js)
    with open(md, "x", encoding="utf-8") as f:
        f.write(text + "\n")
    with open(js, "x", encoding="utf-8") as f:
        f.write(json.dumps(obj, indent=1, default=list))
    return md, js


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("results", type=Path)
    ap.add_argument("--trials", type=Path, required=True, help="the registered trial list")
    ap.add_argument("--mode", choices=("scored", "smoke"), default="scored")
    ap.add_argument("--plan-root", type=Path, default=REPO)
    ap.add_argument("--no-artifacts", action="store_true")
    ap.add_argument("--no-code", action="store_true")
    ap.add_argument("--keep", action="store_true", help="keep this run under verdict_runs/ (exclusive create)")
    a = ap.parse_args()
    res = check_reproduced(a.results, mode=a.mode, trials_file=a.trials, plan_root=a.plan_root,
                           check_artifacts=not a.no_artifacts, check_code=not a.no_code)
    res["mode"] = a.mode
    text = (f"# G4 run integrity ({a.mode}): **{res['status'] or 'INTEGRITY OK (criteria decide)'}**\n\n"
            + "\n".join(f"- {p}" for p in res["problems"] if isinstance(p, str)))
    if res.get("starts_tree_notes"):
        text += ("\n\nFrozen-path git status per start (P-188 D-4 a; reported, not an integrity finding):\n"
                 + "\n".join(f"- {n}" for n in res["starts_tree_notes"]))
    if res.get("starts_chain_notes"):
        text += ("\n\nSTARTS lines without the hash chain (§7.3 R3-69; accepted in smoke mode, reported):\n"
                 + "\n".join(f"- {n}" for n in res["starts_chain_notes"]))
    print(text)
    if a.keep:
        md, js = keep_verdict_run(a.results, text, res)
        print(f"kept: {md}, {js}")


if __name__ == "__main__":
    main()
