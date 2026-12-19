"""Seed / draw registry and trial-list builder for G5 S2 and S8 (DRAFT PROPOSAL; NOT IN FORCE).

Draft §3.2-§3.3 (`PROPOSAL`): a posed state's cube state is ``cube_logic.random_scramble(25, s)`` for a registered
seed s (a logical draw, never simulated); registered blocks S2 ⟦PH-5a⟧ and S8 ⟦PH-5c⟧ (S8 only after G4 sign-off).

Rule implemented here (``FACT`` = what the code does; the rule itself is a ``PROPOSAL``):
  * block [lo, hi] -> the first N seeds are the trials' PRIMARY seeds in list order; the rest is the RESERVE.
  * cells (S2: non_bright n = PH-8, bright n = PH-12, bump n = S2_N_BUMP; S8: PH-14) are interleaved by largest
    deficit, so a run cut short still holds every cell in proportion; the non-bright sub-conditions follow PH-15
    the same way. Condition assignment depends on the list position only, never on any outcome.
  * draw r = 0 of a trial is its primary seed. SKIPPED-DRAW RULE: a draw whose cube state is solved, equals the state
    of an earlier accepted trial of the list, or equals a development state (seeds 29800-29809, 34700-34739,
    ``DEV_SEED_RANGES``) is listed in ``skipped_draws`` with its reason and the trial takes the next unused reserve
    seed (r + 1). These reasons are decided from the logical draw alone, before any render or estimate; nothing
    that happens at run time can skip a trial (a failed render is a void record = a failure, draft §5.3).
    r <= MAX_R; skipped / all draws <= SKIP_STOP_FRACTION (scored: a problem; smoke: a warning).
  * per trial, list-level nuisance draws from ``numpy.random.default_rng([52, draw_seed, LIST_STREAM])``: whole-cube
    orientation (one of the 24 lattice orientations), arm-B posture (PH-13), and for a bump trial the bumped camera,
    1-3 deg magnitude and pan / tilt axis with sign. The executor's visual nuisance (lights, tint, pose jitter) uses
    the recorded stream key ``visual_stream = [52, draw_seed, k]`` (S2: k = VISUAL_STREAM_S2; S8: k = PH-5d).
  * the list is pinned by ``registered_list_sha256`` (canonical JSON of every registered field); ``verify_list``
    rebuilds the list from its own parameters and must reproduce it exactly, so a hand-edited trial, draw, skip or
    condition is detected by the runner (refusal) and by the verdict (INVALID).
"""
from __future__ import annotations

import hashlib
import itertools
import json

import numpy as np

from rubiknetic.cube_logic import CubieCube, random_scramble, to_string

from . import placeholders as P

SCHEMA = "d52-g5-trials-v1"
STAGES = ("S2", "S8")
STREAM_TAG = 52
LIST_STREAM = 1
VISUAL_STREAM_S2 = 2
SMOKE_VISUAL_STREAM_S8 = 99                     # smoke only; scored S8 uses PH-5d
SKIP_REASONS = ("solved_state", "duplicate_state", "development_state")
MAX_R = 5
SKIP_STOP_FRACTION = 0.05
DEV_SEED_RANGES = ((29800, 29809), (34700, 34739))   # draft §3.3: development seeds (used, never scored)
TRIAL_FIELDS = ("tid", "stage", "cell", "condition", "seed", "r", "draw_seed", "scramble", "orientation", "arm_b",
                "bump", "visual_stream")
REGISTERED_FIELDS = ("schema", "gate", "stage", "mode", "block", "cells", "config", "placeholders", "draw_rule",
                     "skipped_draws")
S2_REQUIRED_PH = ("PH-1", "PH-2", "PH-3", "PH-5a", "PH-6", "PH-7", "PH-8", "PH-12", "PH-13", "PH-15", "PH-16")
S8_REQUIRED_PH = ("PH-1", "PH-2", "PH-3", "PH-5c", "PH-5d", "PH-6", "PH-7", "PH-13", "PH-14", "PH-16")
SMOKE_S8_CELLS = {"heldout_interp": {"n": 6, "conditions": {"interp_light": 1}, "bump": False},
                  "heldout_extrap": {"n": 6, "conditions": {"extrap_light": 1}, "bump": False}}
BUMP_AXES = ("pan", "tilt")


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def canonical(x) -> bytes:
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def lattice_orientations() -> list[list[list[int]]]:
    """The 24 proper rotations with integer entries (identity first, then lexicographic)."""
    mats = []
    for perm in itertools.permutations(range(3)):
        for signs in itertools.product((1, -1), repeat=3):
            m = np.zeros((3, 3), int)
            for i, (j, s) in enumerate(zip(perm, signs)):
                m[i, j] = s
            if round(np.linalg.det(m)) == 1:
                mats.append(m.tolist())
    eye = np.eye(3, dtype=int).tolist()
    mats.sort()
    mats.remove(eye)
    return [eye] + mats


ORIENTATIONS = lattice_orientations()
assert len(ORIENTATIONS) == P.N_ORIENTATIONS


def state_key(draw_seed: int, length: int) -> tuple:
    c = CubieCube().apply_all(random_scramble(length, int(draw_seed)))
    return (c.cp, c.co, c.ep, c.eo)


def development_keys(length: int) -> set:
    return {state_key(s, length) for lo, hi in DEV_SEED_RANGES for s in range(lo, hi + 1)}


def interleave(counts: dict) -> list[str]:
    """Names repeated counts[name] times, ordered by largest deficit (ties: dict order)."""
    total = sum(counts.values())
    got = {k: 0 for k in counts}
    out = []
    for i in range(total):
        best = max(counts, key=lambda k: (counts[k] * (i + 1) / total - got[k], -list(counts).index(k))
                   if got[k] < counts[k] else (-1e9, 0))
        got[best] += 1
        out.append(best)
    return out


def condition_sequence(weights: dict, n: int) -> list[str]:
    tot = sum(weights.values())
    counts, assigned = {}, 0
    for k, w in weights.items():                    # largest remainder so counts sum to n
        counts[k] = int(n * w // tot)
        assigned += counts[k]
    rem = sorted(weights, key=lambda k: (-(n * weights[k] / tot - counts[k]), list(weights).index(k)))
    for k in rem[: n - assigned]:
        counts[k] += 1
    return interleave({k: v for k, v in counts.items() if v > 0})


def s2_cells(mode: str) -> tuple[dict | None, list[str]]:
    n_nb, _ = P.resolve("PH-8", mode)
    n_b, _ = P.resolve("PH-12", mode)
    props, _ = P.resolve("PH-15", mode)
    if None in (n_nb, n_b, props):
        return None, ["S2 cells need PH-8, PH-12 and PH-15 (undecided)"]
    return {"non_bright": {"n": int(n_nb), "conditions": dict(props), "bump": False},
            "bright": {"n": int(n_b), "conditions": {"bright": 1}, "bump": False},
            "bump": {"n": int(P.S2_N_BUMP), "conditions": {"clean": 1}, "bump": True}}, []


def default_config(mode: str) -> dict:
    """The registered run configuration (values copied into the list; the runner and the verdict read them here)."""
    return {"scramble_len": P.SCRAMBLE_LEN, "min_free_mem_gb": P.MIN_FREE_MEM_GB, "max_starts": P.MAX_STARTS,
            "compute_cap_h": P.resolve("PH-16", mode)[0], "camera_model": P.resolve("PH-1", mode)[0],
            "exposure": P.resolve("PH-2", mode)[0], "cameras": list(P.CAMERAS),
            "arm_b_postures": list(P.resolve("PH-13", mode)[0] or []),
            "estimator_settings": "D47 evaluate_step9.STEP9 + alias_margin.ALIAS10 (PH-3); fixed at the freeze"}


def _block_problems(block, n_needed: int) -> list[str]:
    lo, hi = block.get("lo"), block.get("hi")
    if not (isinstance(lo, int) and isinstance(hi, int) and not isinstance(lo, bool) and lo <= hi):
        return [f"seed block {block!r} is not [lo, hi] integers with lo <= hi"]
    probs = []
    for a, b in P.SEED_EXCLUDED_RANGES + DEV_SEED_RANGES:
        if lo <= b and a <= hi:
            probs.append(f"seed block {lo}-{hi} overlaps the excluded / development range {a}-{b} (draft §3.3)")
    if hi - lo + 1 < n_needed:
        probs.append(f"seed block {lo}-{hi} has {hi - lo + 1} seeds < {n_needed} trials")
    return probs


def build_list(stage: str, block: dict, cells: dict, mode: str, config: dict, visual_stream: int,
               dev_keys: set | None = None) -> tuple[dict | None, list[str], list[str]]:
    """(doc, problems, warnings). ``doc`` is None when a problem prevents building."""
    if stage not in STAGES:
        return None, [f"stage {stage!r} not in {STAGES}"], []
    if mode not in P.MODES:
        return None, [f"mode {mode!r} not in {P.MODES}"], []
    n_total = sum(int(c["n"]) for c in cells.values())
    probs = _block_problems(block, n_total)
    postures = list(config.get("arm_b_postures") or [])
    if not postures:
        probs.append("config arm_b_postures is empty (PH-13)")
    cams = list(config.get("cameras") or [])
    if any(c.get("bump") for c in cells.values()) and not cams:
        probs.append("config cameras is empty (needed for bump trials)")
    if probs:
        return None, probs, []
    length = int(config["scramble_len"])
    dev = dev_keys if dev_keys is not None else development_keys(length)
    seeds = list(range(block["lo"], block["hi"] + 1))
    primary, reserve = seeds[:n_total], seeds[n_total:]
    order = interleave({k: int(c["n"]) for k, c in cells.items()})
    cond_iter = {k: iter(condition_sequence(c["conditions"], int(c["n"]))) for k, c in cells.items()}
    trials, skipped, seen = [], [], set()
    for i, (cell, seed) in enumerate(zip(order, primary)):
        tid = f"{stage}-{i:04d}"
        r, ds = 0, seed
        while True:
            key = state_key(ds, length)
            reason = ("solved_state" if key == state_key_solved(length) else "duplicate_state" if key in seen
                      else "development_state" if key in dev else None)
            if reason is None:
                break
            skipped.append({"tid": tid, "seed": seed, "r": r, "draw_seed": ds, "reason": reason})
            r += 1
            if r > MAX_R:
                probs.append(f"{tid}: more than MAX_R = {MAX_R} skipped draws")
                break
            if not reserve:
                probs.append(f"{tid}: the reserve of seed block {block['lo']}-{block['hi']} is exhausted")
                break
            ds = reserve.pop(0)
        if probs:
            return None, probs, []
        seen.add(key)
        rng = np.random.default_rng([STREAM_TAG, ds, LIST_STREAM])
        orient = int(rng.integers(len(ORIENTATIONS)))
        arm_b = postures[int(rng.integers(len(postures)))]
        bump = None
        if cells[cell].get("bump"):
            bump = {"camera": cams[int(rng.integers(len(cams)))],
                    "deg": round(float(rng.uniform(*P.BUMP_DEG)), 3),
                    "axis": BUMP_AXES[int(rng.integers(len(BUMP_AXES)))], "sign": int(rng.choice([-1, 1]))}
        trials.append({"tid": tid, "stage": stage, "cell": cell, "condition": next(cond_iter[cell]), "seed": seed,
                       "r": r, "draw_seed": ds, "scramble": to_string(random_scramble(length, ds)),
                       "orientation": orient, "arm_b": arm_b, "bump": bump,
                       "visual_stream": [STREAM_TAG, ds, int(visual_stream)]})
    warns = []
    n_draws = len(trials) + len(skipped)
    if n_draws and len(skipped) / n_draws > SKIP_STOP_FRACTION:
        msg = (f"{len(skipped)} of {n_draws} draws skipped (> {SKIP_STOP_FRACTION:.0%}): the list does not qualify "
               "for a freeze")
        (probs if mode == "scored" else warns).append(msg)
    doc = {"schema": SCHEMA, "gate": "G5", "stage": stage, "mode": mode, "block": dict(block),
           "cells": json.loads(json.dumps(cells)), "config": json.loads(json.dumps(config)),
           "placeholders": P.snapshot(mode),
           "draw_rule": {"rule": "primary seed, then next reserve seed per skipped draw", "max_r": MAX_R,
                         "skip_reasons": list(SKIP_REASONS), "stream_tag": STREAM_TAG, "list_stream": LIST_STREAM,
                         "dev_seed_ranges": [list(x) for x in DEV_SEED_RANGES]},
           "trials": trials, "skipped_draws": skipped,
           "status": "DRAFT; NOT IN FORCE" + ("; SMOKE (unregistered block)" if mode == "smoke" else "")}
    doc["registered_list_sha256"] = registered_list_sha256(doc)
    return (None if probs else doc), probs, warns


_SOLVED_KEY = {}


def state_key_solved(length: int) -> tuple:
    if "k" not in _SOLVED_KEY:
        c = CubieCube()
        _SOLVED_KEY["k"] = (c.cp, c.co, c.ep, c.eo)
    return _SOLVED_KEY["k"]


def registered_list_sha256(doc: dict) -> str:
    body = {f: doc.get(f) for f in REGISTERED_FIELDS}
    body["trials"] = [{f: t.get(f) for f in TRIAL_FIELDS} for t in doc.get("trials") or [] if isinstance(t, dict)]
    return _sha(canonical(body))


def build_s2(mode: str, block: dict | None = None, config: dict | None = None,
             cells: dict | None = None) -> tuple[dict | None, list[str], list[str]]:
    """S2 list. Scored: block = decided PH-5a and every S2_REQUIRED_PH decided. Smoke: ``block`` must be given
    (recorded as an unregistered smoke block); ``cells`` may shrink the list for smoke tests."""
    probs = []
    if mode == "scored":
        und = P.undecided(S2_REQUIRED_PH, mode)
        if und:
            probs.append(f"scored S2 list refused: placeholders undecided {und}")
        v, _ = P.resolve("PH-5a", mode)
        if v is not None:
            if block is not None and dict(block) != {"lo": v[0], "hi": v[1], "source": "PH-5a"}:
                probs.append("scored S2 block must be the decided PH-5a block")
            block = {"lo": v[0], "hi": v[1], "source": "PH-5a"}
        if cells is not None:
            probs.append("scored S2 cells come from the placeholders, never from the caller")
    elif block is None:
        probs.append("smoke S2 list needs an explicit (unregistered) seed block")
    else:
        block = {"lo": block["lo"], "hi": block["hi"], "source": "smoke_unregistered"}
    if probs:
        return None, probs, []
    if cells is None:
        cells, p = s2_cells(mode)
        if p:
            return None, p, []
    return build_list("S2", block, cells, mode, config or default_config(mode), VISUAL_STREAM_S2)


def build_s8(mode: str, block: dict | None = None, config: dict | None = None,
             cells: dict | None = None) -> tuple[dict | None, list[str], list[str]]:
    """S8 held-out list: scored only after G4 sign-off with PH-5c / PH-5d / PH-14 decided; smoke with an explicit
    block and (default) ``SMOKE_S8_CELLS``."""
    probs = []
    if mode == "scored":
        if not P.G4_SIGNED_OFF:
            probs.append("scored S8 list refused: G4 is not signed off (draft §3.3: S8 block after G4 sign-off)")
        und = P.undecided(S8_REQUIRED_PH, mode)
        if und:
            probs.append(f"scored S8 list refused: placeholders undecided {und}")
        v, _ = P.resolve("PH-5c", mode)
        block = {"lo": v[0], "hi": v[1], "source": "PH-5c"} if v is not None else block
        ph14, _ = P.resolve("PH-14", mode)
        if cells is not None:
            probs.append("scored S8 cells come from PH-14, never from the caller")
        cells = ph14
        vs = P.resolve("PH-5d", mode)[0]
    else:
        if block is None:
            probs.append("smoke S8 list needs an explicit (unregistered) seed block")
        else:
            block = {"lo": block["lo"], "hi": block["hi"], "source": "smoke_unregistered"}
        cells = cells or SMOKE_S8_CELLS
        vs = SMOKE_VISUAL_STREAM_S8
    if probs:
        return None, probs, []
    return build_list("S8", block, cells, mode, config or default_config(mode), vs)


def verify_list(doc: dict) -> list[str]:
    """Problems of a trial list: schema, stored SHA-256, placeholder snapshot vs the current placeholders, and the
    exact rebuild from the list's own parameters (trials, draws, skips, conditions, nuisance draws)."""
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA:
        return [f"trial list schema is not {SCHEMA}"]
    probs = []
    sha = registered_list_sha256(doc)
    if doc.get("registered_list_sha256") != sha:
        probs.append("registered_list_sha256 differs from the list's content (the list was edited)")
    if doc.get("mode") not in P.MODES:
        return probs + [f"trial list mode {doc.get('mode')!r} not in {P.MODES}"]
    if doc.get("placeholders") != P.snapshot(doc["mode"]):
        probs.append("placeholder snapshot differs from the current placeholders (a placeholder changed after the "
                     "list was built)")
    try:
        vs = int(doc["trials"][0]["visual_stream"][2]) if doc.get("trials") else VISUAL_STREAM_S2
        rebuilt, p, _ = build_list(doc["stage"], {k: doc["block"][k] for k in ("lo", "hi", "source")},
                                   doc["cells"], doc["mode"], doc["config"], vs)
    except (KeyError, TypeError, ValueError, IndexError) as e:
        return probs + [f"trial list cannot be rebuilt ({type(e).__name__}: {e})"]
    if rebuilt is None:
        return probs + [f"trial list cannot be rebuilt: {p}"]
    if registered_list_sha256(rebuilt) != sha:
        diff = [t["tid"] for t, u in zip(doc.get("trials") or [], rebuilt["trials"])
                if {f: t.get(f) for f in TRIAL_FIELDS} != u]
        probs.append(f"trial list is not the deterministic rebuild of its block and parameters (trials differing: "
                     f"{diff[:5]}{'...' if len(diff) > 5 else ''}; skipped draws equal: "
                     f"{doc.get('skipped_draws') == rebuilt['skipped_draws']})")
    pin = P.PINNED_LIST_SHA256.get(doc.get("stage"))
    if doc.get("mode") == "scored" and pin != sha:
        probs.append(f"scored list SHA-256 {sha[:12]} is not the pinned {str(pin)[:12]} (⟦FREEZE⟧)")
    return probs
