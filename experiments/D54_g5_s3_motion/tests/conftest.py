"""Shared fixtures for the D54 tests (UNSCORED; no MuJoCo, no rendering)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
COMPILED = ROOT / "experiments" / "D28_g4_planner" / "results" / "compiled"
#: fixture plans already in the repo (compiled by D28; read-only). pilot_r2 is not used.
FIXTURE_PLANS = sorted([COMPILED / "d22_tour.json", *(COMPILED / "dev").glob("seq_*.json"),
                        *(COMPILED / "pilot_d10").glob("seq_*.json")])


def load(path: Path) -> dict:
    return json.loads(path.read_text())


@pytest.fixture(scope="session")
def plans() -> dict:
    assert len(FIXTURE_PLANS) == 9, FIXTURE_PLANS
    return {p.stem if p.parent.name == "compiled" else f"{p.parent.name}/{p.stem}": load(p) for p in FIXTURE_PLANS}


@pytest.fixture(scope="session")
def plan178000() -> dict:
    return load(COMPILED / "dev" / "seq_178000.json")
