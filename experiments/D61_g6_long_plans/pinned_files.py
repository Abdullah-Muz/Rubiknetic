"""D61: the planner's five files as they were approved for G4 round 3 (DEVELOPMENT; UNSCORED; 2026-12-24; review finding F1).

SHA-256 with line ends as LF, equal to the files at commit 49cac47f. A change here is a change of the planner and needs a decision, not a repair.
The NAME of the edge set follows from the edges themselves: another set has no approved name, whatever a label says.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PINNED = {
    "experiments/D28_g4_planner/planner.py": "72b57f47037e6f5e562dd5b42c26af5957cfb9f1faca0674966847637a7d0900",
    "experiments/D22_face_reach/graph.py": "115de6128f8fa55540d53917f8441b386af2641e287f5745b9e7d00a0cdbf83a",
    "experiments/D22_face_reach/results/reach.json": "dbb0487d56293899778700a963515e0a15bd6591f927ac128ffe783cd8efdcb2",
    "experiments/D22_face_reach/results/graph.json": "444b7c53b46f11bdd38562b902496decd11086d8fd470b47480a88e400492e28",
    "experiments/D28_g4_planner/results/coverage_coax_L6.json": "65149d0ba7a2594be9cb33ca546addc025dfa440087be6dfc9ebd3e4e7c18bed"}
EDGE_SETS = {"ca2fc1d97947339edf05708a9d687b80a3f226aef96711faa79681ad6ac867ba": "k8-x568"}


def on_disk() -> dict:
    """{name: SHA-256, or "missing"} of the five files now."""
    out = {}
    for name in PINNED:
        p = REPO / name
        out[name] = hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest() if p.is_file() else "missing"
    return out


def changed(files: dict) -> list:
    """Names whose hash is not the pinned one. Files that are not on the list are not judged."""
    return sorted(k for k, v in files.items() if k in PINNED and v != PINNED[k])


def edges_sha256(edges) -> str:
    return hashlib.sha256(json.dumps(sorted([str(x) for x in e] for e in edges), separators=(",", ":")).encode()).hexdigest()


def edge_set_name(edges) -> str:
    sha = edges_sha256(edges)
    return EDGE_SETS.get(sha, f"not_approved-{sha[:12]}")
