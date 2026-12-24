"""D59: the blind test of the table of the usual slide. Rule and counting: BLIND_TEST_SLIDE.md, fixed before any of these tours exists. No MuJoCo; records are only read.

  PYTHONPATH=src python -B blind_slide_test.py --records RUN/results/NAME --repo REPOSITORY

RUN: G4's next regular run (its MANIFEST.json lies beside NAME). REPOSITORY: any checkout that knows the commit of that run; nothing is taken from its working files. Robot, versions and commit come from
the run's own manifest, the programs from git at that commit (review V6). Prints JSON; the table is not changed. Ends with 0: PASS, 1: FAIL, 2: INCOMPLETE or not a blind test.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.modules["mujoco"] = None
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402

import expected_slide as X  # noqa: E402

FROZEN = "25680295def27c9896b2bedf6b389b54240277bee7d96eb7f284adb61af2b577"                                       # SHA-256 of results/expected_slide.json (line ends as in git)
TOURS, CARRIES = 10, 40
MOST_MM, MOST_DEG, MOST_UNKNOWN = 0.5, 0.5, 0.05


def settings_of_run(manifest: dict, repo: Path) -> dict:
    """What the run was made with: ``expected_slide.settings_now`` on the texts of its commit; the robot, the calibration and MuJoCo's version as its manifest names them."""
    commit = manifest["commit"].split("+")[0]
    git = lambda *a: subprocess.run(["git", "--no-replace-objects", "-C", str(repo), *a], capture_output=True, check=True).stdout  # noqa: E731
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        cube = [x for x in git("ls-tree", "-r", "--name-only", commit, X.CUBE).decode().splitlines() if x.endswith(".py")]
        for f in (*X.PROGRAMS.values(), *cube):
            (d / f).parent.mkdir(parents=True, exist_ok=True)
            (d / f).write_bytes(git("show", f"{commit}:{f}"))
        named = {Path(k).name: h for k, h in manifest["artifacts"].items() if k.startswith(X.FOLDER + "/")}
        models, grips = ([k for k in named if k.endswith(e)] for e in (".xml", ".json"))
        now = X.settings_now(d, {"file": models[0], "sha256": named[models[0]]} if len(models) == 1 else {"file": None, "sha256": None})
    return {**now, "gripper_calibration_sha256": named[grips[0]] if len(grips) == 1 else None, "mujoco_version": manifest["environment"].get("mujoco")}


def not_counted(rec: dict, raw: bytes, table: dict, manifest: dict) -> list[str]:
    """Why a tour is none of those that the rule names."""
    out = [f"hold {rec.get('hold')}"] if rec.get("hold") != "c1" else []
    out += ["injected fault"] if rec.get("fault") is not None else []
    out += ["another commit than the run's"] if rec.get("manifest_commit") != manifest["commit"] else []
    return out + (["it made the table"] if rec.get("trial_id") in table["records_sha256"] or hashlib.sha256(raw).hexdigest() in table["records_sha256"].values() else [])


def stopped_carry(rec: dict) -> dict | None:
    """A carry that the robot's own loss rule stopped: it may have no end in the record, so it is counted here."""
    s, ops = rec.get("safe_stop") or {}, rec.get("ops") or []
    hit = isinstance(s.get("op"), int) and s["op"] < len(ops) and ops[s["op"]] == "carry" and s.get("state") == "UNKNOWN"
    return {"tour": rec.get("trial_id"), "phase": f"operation {s['op']}", "kind": None, "lost": True} if hit else None


def judge(rows: list[dict], tours: int, table: X.Table) -> dict:
    """``rows``: carries with kind, mm (3), deg (3), and ``lost``. A lost cube is a carry beside the line, whatever its kind, and is named (rule fixed on 2026-12-24)."""
    lost = [(r["tour"], r["phase"]) for r in rows if r.get("lost")]
    whole = [r for r in rows if not r.get("lost")]
    known = [r for r in whole if r["kind"] in table.rows]
    off = [(float(np.linalg.norm(r["mm"] - table.rows[r["kind"]][0])), float(np.linalg.norm(r["deg"] - table.rows[r["kind"]][1])), r["tour"], r["phase"]) for r in known]
    unknown = 1 - len(known) / len(whole) if whole else 1.0
    out = {"tours": tours, "carries": len(rows), "cube_lost_in": lost, "unknown_share": round(unknown, 3), "most_mm": round(max((x[0] for x in off), default=0.0), 2), "most_deg": round(max((x[1] for x in off), default=0.0), 2),
           "beside_the_line": [(t, p, round(a, 2), round(b, 2)) for a, b, t, p in off if a > MOST_MM or b > MOST_DEG]}
    out["result"] = "FAIL" if lost or out["beside_the_line"] else "INCOMPLETE" if tours < TOURS or len(rows) < CARRIES else "FAIL" if unknown > MOST_UNKNOWN else "PASS"
    return out


def main() -> int:
    import carry_slide_study as C
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", type=Path, required=True)
    ap.add_argument("--repo", type=Path, required=True)
    a = ap.parse_args()
    raw = X.TABLE.read_bytes().replace(b"\r\n", b"\n")
    t, man = json.loads(raw), json.loads((a.records.parent / "MANIFEST.json").read_bytes())
    why = ([] if hashlib.sha256(raw).hexdigest() == FROZEN else ["this is not the table that was frozen for the test"]) + X.problems(t, settings_of_run(man, a.repo))
    if why:
        print(json.dumps({"result": "NOT A BLIND TEST", "why": why}, indent=1))
        return 2
    rows, tours, left = [], 0, {}
    for f in sorted(a.records.glob("s*.json")):
        if tours and tours % TOURS == 0 and (len(rows) >= CARRIES or tours >= 2 * TOURS):       # the first ten; the next ten only if there were too few carries; no third time
            break
        b = f.read_bytes()
        rec = json.loads(b)
        no = not_counted(rec, b, t, man)
        if no:
            left[f.stem] = no
            continue
        tours += 1
        got = C.slides({rec["trial_id"]: C.looks(rec, json.loads(Path(rec["plan"]).read_bytes()))})
        stop = stopped_carry(rec)
        rows += got + ([stop] if stop and not any(r["lost"] for r in got) else [])
    out = {**judge(rows, tours, X.Table.load()), "not_counted": left}
    print(json.dumps(out, indent=1))
    return {"PASS": 0, "FAIL": 1}.get(out["result"], 2)


if __name__ == "__main__":
    sys.exit(main())
