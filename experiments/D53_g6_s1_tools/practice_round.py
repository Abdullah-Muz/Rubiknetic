"""G6 flies the robot that G4's practice round flew: the same versions, the same robot files (UNSCORED; standard library; read-only git; nothing of G4 is imported or run).

G4 asks this before its own first scored start (``pilot_differences`` in experiments/E9_scored_g4/run.py), and the planned-fault tours asked it, too (fault_smoke_d3/frozen_check.py). The G4 freeze pin of G6 covers only what git sees. The robot model, its meshes, the
gripper calibration and the magnet table are not in git, and nothing else in a G6 start compares them or the versions with what G4 was signed off with.

Which round: the one that the freeze names. ``run.py`` at the freeze commit holds its versions (PILOT_ENVIRONMENT) and one checksum over its files (PILOT_SHAPES); ``MANIFEST`` below is that round's own list, read at the same commit. The list must fit both; then it says
by name what differs. Whatever cannot be read is a refusal, never "in order".
"""
from __future__ import annotations

import ast
import hashlib
import json

RUN = "experiments/E9_scored_g4/run.py"
MANIFEST = "experiments/E9_scored_g4/pilot_r4/run/results/MANIFEST.json"
ROUND = "G4's practice round 4"
NAMES = ("PILOT_ENVIRONMENT", "PILOT_SHAPES")


def constants(source: str) -> dict:
    """The two values of run.py, read as text."""
    out = {t.id: ast.literal_eval(n.value) for n in ast.parse(source).body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name) and t.id in NAMES}
    if set(out) != set(NAMES) or not out[NAMES[0]] or set(out[NAMES[1]]) != {"number", "sha256"}:
        raise ValueError(f"{RUN} at the freeze does not hold {' and '.join(NAMES)}")
    return out


def checksum(files: dict) -> dict:
    """As pilot_differences reckons it."""
    own = sorted([k, h] for k, h in files.items())
    return {"number": len(own), "sha256": hashlib.sha256(json.dumps(own, separators=(",", ":")).encode()).hexdigest()}


def flown_with(git, freeze: str) -> tuple[dict, dict]:
    """(versions, {file: SHA-256} without plans) of the round that the freeze names."""
    want = constants(git("show", f"{freeze}:{RUN}"))
    man = json.loads(git("show", f"{freeze}:{MANIFEST}"))
    plans = {t["plan"] for t in man["trials"]}
    files = {k: h for k, h in man["artifacts"].items() if k not in plans}
    versions = {k: man["environment"].get(k) for k in want["PILOT_ENVIRONMENT"]}
    if versions != want["PILOT_ENVIRONMENT"] or checksum(files) != want["PILOT_SHAPES"]:
        raise ValueError(f"{MANIFEST} is not the list of the round that the freeze names in {RUN}")
    return versions, files


def problems(git, freeze: str, env: dict, arts: dict, plans) -> list[str]:
    """What differs here from that round; empty = nothing. ``env``, ``arts``: what this start would write into its own manifest; ``plans``: the names of its plans, which are never the round's."""
    try:
        versions, files = flown_with(git, freeze)
    except Exception as e:  # noqa: BLE001  (no such commit or file, another form, no JSON: nothing to compare with)
        return [f"the versions and robot files of {ROUND} cannot be read at the freeze {str(freeze)[:12]}: {type(e).__name__}: {str(e)[:200]}"]
    here = {k: h for k, h in arts.items() if k not in set(plans)}
    out = [f"{k} is {env.get(k)} here, {ROUND} flew with {v}" for k, v in versions.items() if env.get(k) != v]
    out += [f"robot file is not the one of {ROUND}: {k}" for k in sorted(files) if k in here and here[k] != files[k]]
    out += [f"robot file of {ROUND} is missing: {k}" for k in sorted(files) if k not in here]
    return out + [f"robot file that {ROUND} did not have: {k}" for k in sorted(here) if k not in files]
