"""Verdict-side integrity of a G5 run folder (DRAFT PROPOSAL; NOT IN FORCE). Every problem makes the run INVALID.

Checks (``FACT`` for the code): the manifest exists and pins the same registered list, trials and placeholder
snapshot as the trial list; the list is the deterministic rebuild of its block (``trials.verify_list``: edited trials,
draws, skips or conditions); the code SHA-256s are those of the manifest (``check_code``); STARTS / BEGUN / LEDGER
hash chains (STARTS against the manifest SHA-256); at most ``max_starts`` starts; ledger lines vs records and arrays;
every record has a ledger line and a BEGUN line of its start; records parse, carry the record schema and the trial's
registered fields; no foreign file and no unlogged _interrupted/ file; the attempt registry (declared once for this
list and folder, chain and heads intact, STARTS line 1 anchor unchanged; a repeat attempt over the list).
"""
from __future__ import annotations

import json
from pathlib import Path

from . import attempts as A
from . import runio as IO
from . import trials as T
from .runner import RECORD_SCHEMA, REPO, code_hashes


def integrity(out: Path, doc: dict, registry: Path, *, check_code: bool = True, code: dict | None = None,
              root: Path = REPO) -> tuple[list[str], dict]:
    out = Path(out)
    probs: list[str] = []
    man_p = out / IO.MANIFEST
    if not man_p.exists():
        return [f"no {IO.MANIFEST} in {out}"], {}
    man_b = man_p.read_bytes()
    try:
        manifest = json.loads(man_b)
    except ValueError:
        return [f"{IO.MANIFEST} does not parse"], {}
    sha = T.registered_list_sha256(doc) if isinstance(doc, dict) else None
    probs += [f"trial list: {p}" for p in T.verify_list(doc)]
    for f, want in (("registered_list_sha256", sha), ("trials", doc.get("trials")),
                    ("placeholders", doc.get("placeholders")), ("config", doc.get("config")),
                    ("skipped_draws", doc.get("skipped_draws")), ("cells", doc.get("cells")), ("stage", doc.get("stage")),
                    ("mode", doc.get("mode"))):
        if manifest.get(f) != want:
            probs.append(f"manifest {f} differs from the trial list")
    if check_code:
        cur = code if code is not None else code_hashes(root)
        mc = manifest.get("code") or {}
        changed = sorted(k for k in set(mc) | set(cur) if mc.get(k) != cur.get(k))
        if changed:
            probs.append(f"code SHA-256s differ from the manifest (the verdict must run on the run's code): {changed[:8]}")
    for name in (IO.STARTS, IO.BEGUN, IO.LEDGER):
        probs += IO.chain_problems(out / name, man_b)
    probs += IO.cross_link_problems(out)
    starts = IO.read_lines(out / IO.STARTS)
    max_starts = int((doc.get("config") or {}).get("max_starts", 6))
    if len(starts) > max_starts:
        probs.append(f"{len(starts)} starts > max_starts {max_starts}")
    if not starts:
        probs.append("no STARTS line")
    trials = doc.get("trials") or []
    probs += IO.ledger_problems(out, trials)
    probs += [f"foreign file: {f}" for f in IO.foreign_files(out, trials, starts)
              if not IO.is_inflight_tmp(f, trials)]
    begun = IO.read_lines(out / IO.BEGUN)
    ledger_tids = {x.get("tid") for x in IO.read_lines(out / IO.LEDGER)}
    begun_by = {}
    for b in begun:
        begun_by.setdefault(b.get("tid"), []).append(b.get("start"))
    tids = {t["tid"] for t in trials}
    probs += [f"BEGUN line for {x!r}: not a trial of the list" for x in begun_by if x not in tids]
    for t in trials:
        rp = IO.record_path(out, t)
        if not rp.exists():
            continue
        try:
            rec = json.loads(rp.read_bytes())
        except ValueError:
            probs.append(f"record {t['tid']} does not parse")
            continue
        if rec.get("schema") != RECORD_SCHEMA:
            probs.append(f"record {t['tid']}: schema {rec.get('schema')!r} != {RECORD_SCHEMA}")
        bad = [f for f in T.TRIAL_FIELDS if rec.get(f) != t.get(f)]
        if bad:
            probs.append(f"record {t['tid']}: registered fields {bad} differ from the trial list")
        if t["tid"] not in ledger_tids:
            probs.append(f"record {t['tid']} has no ledger line (resume once to reconcile it, then re-run the verdict)")
        if rec.get("start") not in begun_by.get(t["tid"], []):
            probs.append(f"record {t['tid']}: no BEGUN line of its start {rec.get('start')!r}")
        if not isinstance(rec.get("start"), int) or not 1 <= rec["start"] <= max(len(starts), 1):
            probs.append(f"record {t['tid']}: start {rec.get('start')!r} outside the STARTS lines")
    ap, info = A.attempt_problems(registry, sha or "", out, starts)
    probs += ap
    return probs, {"attempts": info, "n_starts": len(starts), "begun": begun_by, "manifest": manifest}
