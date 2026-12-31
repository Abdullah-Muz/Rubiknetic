"""D59: the blind test of the table of the usual slide. Rule and counting: BLIND_TEST_SLIDE.md, fixed before any of these tours exists. No MuJoCo; records are only read.

  PYTHONPATH=src python -B blind_slide_test.py --records RUN/results/NAME --repo REPOSITORY

RUN: G4's next regular run (its MANIFEST.json lies beside NAME). REPOSITORY: any checkout that knows the commit of that run; nothing is taken from its working files. Robot, versions and commit come from
the run's own manifest, the programs from git at that commit (review V6). Prints JSON; the table is not changed. Ends with 0: PASS, 1: FAIL, 2: INCOMPLETE, REFUSED or not a blind test.

**The tours are fixed by their numbers** (repaired on 2026-12-31): they come from the run's manifest, not from the files that happen to lie there. A named tour without a usable record (missing, void start, crash
of the tour program, another commit) is named under "not_usable"; no other tour takes its place, and the test is INCOMPLETE, unless what can be read already gives FAIL. The next ten are opened only if the first
ten are all usable and hold too few carries. The plan is read from git at the run's commit; if its checksum is not that of the record and of the manifest, nothing is judged: REFUSED.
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


class Refused(Exception):
    """The evidence does not belong together; nothing is judged."""


def named_tours(manifest: dict, block: str) -> list[dict]:
    """The trials of this block of the run with hold c1 and no planned fault, in the order of their numbers."""
    return sorted((x for x in manifest["trials"] if x["exp"] == block and x["hold"] == "c1" and x["fault"] is None), key=lambda x: x["seed"])


def not_usable(rec, raw: bytes, trial: dict, table: dict, manifest: dict) -> list[str]:
    """Why the record of a named tour cannot be counted; [] if it can. A tour that the robot stopped is usable up to its stop."""
    if not isinstance(rec, dict):
        return ["the record is no record"]
    if "harness_exception" in rec:
        return ["the tour program ended with an error (harness_exception)"]
    if rec.get("void") or rec.get("void_start"):
        return ["void start: the tour never began"]
    out = [f"trial_id {rec.get('trial_id')}"] if rec.get("trial_id") != trial["tid"] else []
    out += [f"no field {k}" for k in ("hold", "ops", "plan_sha256") if k not in rec]
    out += [] if isinstance(rec.get("phase_end_core_pose"), dict) and rec["phase_end_core_pose"] else ["no poses at the ends of the phases (phase_end_core_pose)"]
    return out + [x for x in not_counted(rec, raw, table, manifest) if not (x == "hold None" and "hold" not in rec)]


def plan_of(rec: dict, trial: dict, read) -> dict:
    """The plan of the tour; ``read(path)`` gives its bytes at the run's commit."""
    raw = read(trial["plan"])
    sha = hashlib.sha256(raw).hexdigest()
    other = [n for n, x in (("record", rec["plan_sha256"]), ("manifest", trial["plan_sha256"])) if x != sha]
    if other:
        raise Refused(f"{trial['tid']}: the plan {trial['plan']} has the checksum {sha[:12]}, not that of the {' and the '.join(other)}")
    return json.loads(raw)


def carries_of(rec: dict, plan: dict) -> list[dict]:
    import carry_slide_study as C
    return C.slides({rec["trial_id"]: C.looks(rec, plan)})


def look(folder: Path, manifest: dict, table: dict, rows_of: X.Table, read) -> dict:
    """The one look at the run: the first ten named tours; the next ten only if all of these are usable and hold too few carries; no third time."""
    named = named_tours(manifest, folder.name)
    known = [x["tid"] for x in named[:TOURS] if x["tid"] in table["records_sha256"]]
    if known:
        return {"result": "NOT A BLIND TEST", "why": [f"these tours made the table: {known}"]}
    rows, bad, looked, out = [], {}, [], {}
    for part in (named[:TOURS], named[TOURS:2 * TOURS]):
        for trial in part:
            looked.append(trial["tid"])
            try:
                raw = (folder / f"{trial['tid']}.json").read_bytes()
                rec = json.loads(raw)
            except FileNotFoundError:
                bad[trial["tid"]] = ["no record"]
                continue
            except ValueError:
                bad[trial["tid"]] = ["the record cannot be read"]
                continue
            why = not_usable(rec, raw, trial, table, manifest)
            if why:
                bad[trial["tid"]] = why
                continue
            plan = plan_of(rec, trial, read)
            try:
                got = carries_of(rec, plan)
            except (KeyError, IndexError, TypeError, ValueError) as e:         # never a reason to leave the tour out
                bad[trial["tid"]] = [f"the carries cannot be read: {type(e).__name__}: {e}"]
                continue
            stop = stopped_carry(rec)
            rows += got + ([stop] if stop and not any(r["lost"] for r in got) else [])
        out = judge(rows, len(looked) - len(bad), rows_of)
        if len(looked) < TOURS:
            bad["the run"] = [f"names only {len(looked)} clean c1 tours in {folder.name}, {TOURS} are needed"]
        if bad and out["result"] != "FAIL":
            out["result"] = "INCOMPLETE"
        if bad or out["result"] == "FAIL" or len(rows) >= CARRIES or len(named) < 2 * TOURS:
            break
    return {**out, "named": looked, "not_usable": bad}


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
    commit = man["commit"].split("+")[0]

    def read(path: str) -> bytes:
        got = subprocess.run(["git", "--no-replace-objects", "-C", str(a.repo), "show", f"{commit}:{path}"], capture_output=True)
        if got.returncode:
            raise Refused(f"the plan {path} is not in git at the run's commit {commit[:12]}")
        return got.stdout
    try:
        out = look(a.records.resolve(), man, t, X.Table.load(), read)
    except Refused as e:
        out = {"result": "REFUSED", "why": [str(e)]}
    print(json.dumps(out, indent=1))
    return {"PASS": 0, "FAIL": 1}.get(out["result"], 2)


if __name__ == "__main__":
    sys.exit(main())
