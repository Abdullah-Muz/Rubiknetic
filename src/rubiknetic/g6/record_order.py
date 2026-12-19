"""Execution order of a G6 record, carried as explicit lists (review IR-11). UNSCORED; DRAFT PROPOSAL; not in force.

Problem (``FACT``, review IR-11): the G4 executor (``seq_tour``, G4-frozen) writes ``phases``, ``phase_end_core_pose``,
``turn_logs`` and ``handoff_logs`` as JSON objects whose KEY ORDER is the execution order, and the G4 criteria
(``criteria.turn_entries``: "the record keeps them in execution order") and the G6 checks (hidden reset, carry
attribution, per-turn state chain, recolouring, H3 discontinuities) read that order. RFC 8259 objects are unordered; a
key-sorted copy of a passing record failed with 10 H3 "violations" (turn ``t10`` sorts before ``t2``; handoff ``"10"``
before ``"2"``).

Format change (this module; record block ``d49-g6-record-block-v2``): the G6 runner (``g6_exec.run_job``, the adapter
boundary; nothing in the frozen executor changes) writes ``g6.execution_order`` =
``{"schema": ORDER_SCHEMA, <field>: [key, ...] for every ORDERED_FIELDS field that is an object in the record}``,
taken from the executor's in-memory record (Python dicts keep insertion order = execution order) right after the
runner's JSON round trip. Lists keep their order under any JSON re-serialisation (``sort_keys`` included).

Reading: ``ordered_view(rec)`` returns a copy whose ordered objects are rebuilt in the listed order, so every consumer
(G4 criteria read-only, ``g6_verdict``, ``g6_integrity``, ``recolour``) sees execution order whatever the file's key
order. A record that needs the block and lacks it (every record written before this change), or whose lists are not
exactly the object's keys (missing, extra, duplicate, wrong type, wrong schema), is REJECTED with the reason
(``OLD_FORMAT_RULE``): the solve fails (``[5.1 record-format]``) and the run is INVALID (``g6_integrity``). Execution
order is never taken from key order. The independent re-scorer (``g6_rescore.py``) has its own copy of these rules.
"""
from __future__ import annotations


ORDER_SCHEMA = "d49-g6-execution-order-v1"
ORDER_KEY = "execution_order"                    # inside the record's g6 block
ORDERED_FIELDS = ("phases", "phase_end_core_pose", "turn_logs", "handoff_logs")
OLD_FORMAT_RULES = ("reject",)
OLD_FORMAT_RULE = "reject"                       # strict: no fallback to JSON key order (review IR-11)
FAILURE_ID = "5.1 record-format"


def execution_order(rec: dict) -> dict:
    """WRITER side (g6_exec.run_job): the order block of a record whose ordered objects are still in execution order
    (the executor's in-memory dicts, or their JSON round trip)."""
    out = {"schema": ORDER_SCHEMA}
    for f in ORDERED_FIELDS:
        if isinstance(rec.get(f), dict):
            out[f] = [str(k) for k in rec[f]]
    return out


def needs_order(rec: dict) -> list[str]:
    """The ordered fields present as non-empty objects (an empty or absent object carries no order)."""
    return [f for f in ORDERED_FIELDS if isinstance(rec.get(f), dict) and rec[f]]


def order_problems(rec) -> list[str]:
    """Why the record's execution order cannot be established ([] = it can). Strings start with 'record format'."""
    if OLD_FORMAT_RULE not in OLD_FORMAT_RULES:
        raise ValueError("OLD_FORMAT_RULE not in its option list")
    if not isinstance(rec, dict):
        return []
    g = rec.get("g6")
    eo = g.get(ORDER_KEY) if isinstance(g, dict) else None
    need = needs_order(rec)
    if eo is None:
        if not need:
            return []
        return [f"record format: g6.{ORDER_KEY} missing, so the execution order of {need} would have to be read "
                "from JSON object key order, which is not part of the record format (RFC 8259 objects are unordered; "
                "review IR-11); records written before the IR-11 format change (record block "
                "d49-g6-record-block-v1, or a G4 record without a G6 block) are rejected"]
    if not isinstance(eo, dict):
        return [f"record format: g6.{ORDER_KEY} is {type(eo).__name__}, not an object"]
    out = []
    if eo.get("schema") != ORDER_SCHEMA:
        out.append(f"record format: g6.{ORDER_KEY}.schema {eo.get('schema')!r} != {ORDER_SCHEMA!r}")
    extra = sorted(set(eo) - {"schema", *ORDERED_FIELDS})
    if extra:
        out.append(f"record format: g6.{ORDER_KEY} has unknown keys {extra}")
    for f in ORDERED_FIELDS:
        obj, lst = rec.get(f), eo.get(f)
        if not isinstance(obj, dict):
            if lst is not None:
                out.append(f"record format: g6.{ORDER_KEY}.{f} given but the record has no {f} object")
            continue
        if not isinstance(lst, list) or not all(isinstance(x, str) for x in lst):
            out.append(f"record format: g6.{ORDER_KEY}.{f} missing or not a list of keys")
            continue
        dup = sorted({x for x in lst if lst.count(x) > 1})
        miss = [str(k) for k in obj if str(k) not in set(lst)]
        unk = [x for x in lst if x not in {str(k) for k in obj}]
        if dup or miss or unk:
            out.append(f"record format: g6.{ORDER_KEY}.{f} is not exactly the keys of {f} (duplicates {dup[:5]}, "
                       f"not listed {miss[:5]}, not in the record {unk[:5]})")
    return out


def ordered_view(rec):
    """(copy of rec with every ordered object rebuilt in its listed order, []) or (rec unchanged, problems)."""
    probs = order_problems(rec)
    if probs or not isinstance(rec, dict):
        return rec, probs
    eo = (rec.get("g6") or {}).get(ORDER_KEY) if isinstance(rec.get("g6"), dict) else None
    if eo is None:                               # nothing to order (no non-empty ordered object)
        return rec, []
    out = dict(rec)
    for f in ORDERED_FIELDS:
        obj = rec.get(f)
        if isinstance(obj, dict):
            by = {str(k): v for k, v in obj.items()}
            out[f] = {k: by[k] for k in eo[f]}          # values shared (consumers read only)
    return out, []


def format_failures(rec) -> list[str]:
    """``order_problems`` as solve failures (criterion id FAILURE_ID)."""
    return [f"[{FAILURE_ID}] {p}" for p in order_problems(rec)]
