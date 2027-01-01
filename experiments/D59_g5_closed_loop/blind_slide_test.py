"""D59: the blind test of the table of the usual slide. Rule and counting: BLIND_TEST_SLIDE.md, fixed before any of these tours exists. No MuJoCo; records are only read.

  PYTHONPATH=src python -B blind_slide_test.py --records RUN/results/NAME --repo REPOSITORY

RUN: G4's scored run and no other (MODE, BLOCK, SEEDS below; its MANIFEST.json and LEDGER.txt lie beside NAME). REPOSITORY: any checkout that knows the commit of that run; nothing is taken from its working files.
Robot, versions and commit come from the run's own manifest, programs and plans from git at that commit (review V6). Prints JSON; the table is not changed.
Ends with 0: PASS, 3: FAIL, 2: everything else (INCOMPLETE, REFUSED, NOT A BLIND TEST, ERROR). 1 is what Python itself gives for a crash and means nothing here.

Order of the look (repaired on 2026-12-31, twice; reading 3e966970):
  1. is it the run that was named? Otherwise NOT A BLIND TEST, before any record is opened
  2. for all ten tours: record against the run's ledger, plan against record and manifest (checksum, operations, meta data). If something does not belong together: REFUSED, before the first carry is read
  3. the carries. A named tour without a usable record (missing, void start, crash, a carry that the plan has and the record has not) is named under "not_usable"; no other tour takes its place, and the test is
     INCOMPLETE, unless what can be read already gives FAIL
  4. the next ten only if the first ten are all usable and hold too few carries; then 2 and 3 for them, and a REFUSED says what had been seen before it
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

RESULTS = Path(__file__).resolve().parent / "results"
DECIDES = (RESULTS / "slide_table_renewed.json", "f5ffb4ffcc63829acbddd8a3f1c500c8050ae9e9027f729d5bb06518c3adde0e")          # the renewed table and its SHA-256 (line ends as in git): this one decides (P-308, way 1)
BESIDE = (RESULTS / "slide_table_2026-12-24.json", "5edc63992afc0afdbd5fb47173f38439c469331835ee106c4f06d948ec92e236")          # the numbers of 2026-12-24 with today's tour program named: tested on the same tours, reported, decides nothing
TOURS, CARRIES = 10, 40
MOST_MM, MOST_DEG, MOST_UNKNOWN = 0.5, 0.5, 0.05
MODE, BLOCK, SEEDS = "scored", "G4-1", tuple(range(33000, 33020))        # G4's clean block. G4's seed search lists such numbers in .py and .md files for reading by hand; in a JSON file they would make it fail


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


def another_run(manifest: dict, block: str) -> list[str]:
    """Why this is not the run that was named; [] if it is."""
    seeds = sorted(x["seed"] for x in manifest["trials"] if x["exp"] == BLOCK)
    out = [f"the run is {manifest.get('mode')!r}, not {MODE!r}"] if manifest.get("mode") != MODE else []
    out += [f"the folder is {block}, not {BLOCK}"] if block != BLOCK else []
    out += [f"block {BLOCK} does not hold the tours {SEEDS[0]} to {SEEDS[-1]}"] if seeds != list(SEEDS) else []
    return out + [f"{x['tid']}: hold {x['hold']}, fault {x['fault']}" for x in manifest["trials"] if x["exp"] == BLOCK and (x["hold"] != "c1" or x["fault"] is not None or x["tid"] != f"s{x['seed']}")]


def named_tours(manifest: dict) -> list[dict]:
    return sorted((x for x in manifest["trials"] if x["exp"] == BLOCK), key=lambda x: x["seed"])


def not_usable(rec, raw: bytes, trial: dict, table: dict, manifest: dict) -> list[str]:
    """Why the record of a named tour cannot be counted; [] if it can. A tour that the robot stopped is usable up to its stop."""
    if not isinstance(rec, dict):
        return ["the record is no record"]
    if "harness_exception" in rec:
        return ["the tour program ended with an error (harness_exception)"]
    if rec.get("void") or rec.get("void_start"):
        return ["void start: the tour never began"]
    out = [f"trial_id {rec.get('trial_id')}"] if rec.get("trial_id") != trial["tid"] else []
    out += [f"no field {k}" for k in ("hold", "ops", "plan_meta", "plan_sha256") if k not in rec]
    out += [] if isinstance(rec.get("phase_end_core_pose"), dict) and rec["phase_end_core_pose"] else ["no poses at the ends of the phases (phase_end_core_pose)"]
    return out + [x for x in not_counted(rec, raw, table, manifest) if not (x == "hold None" and "hold" not in rec)]


def evidence(folder: Path, part: list[dict], read, ledger: dict) -> list[tuple]:
    """[(trial, bytes of the record or None, record or None, plan)] of these tours. What does not belong together raises Refused; no pose is looked at here."""
    out, wrong = [], []
    for trial in part:
        tid, plan_raw = trial["tid"], read(trial["plan"])
        sha = hashlib.sha256(plan_raw).hexdigest()
        if sha != trial["plan_sha256"]:
            wrong.append(f"{tid}: the plan {trial['plan']} has the checksum {sha[:12]}, not that of the manifest")
            continue
        plan, raw, rec = json.loads(plan_raw), None, None
        try:
            raw = (folder / f"{tid}.json").read_bytes()
            if hashlib.sha256(raw).hexdigest() != ledger.get(tid):
                wrong.append(f"{tid}: the record is not the one in the run's ledger")
            rec = json.loads(raw)
        except FileNotFoundError:
            pass
        except ValueError:
            rec = None
        if isinstance(rec, dict):
            want = {"plan_sha256": sha, "plan_meta": plan["meta"], "ops": [o["op"] + (":" + o["move"] if o["op"] == "turn" else "") for o in plan["ops"]]}         # ops as seq_tour.py writes them
            wrong += [f"{tid}: {k} of the record is not that of the plan" for k, x in want.items() if k in rec and rec[k] != x]
        out.append((trial, raw, rec, plan))
    if wrong:
        raise Refused("; ".join(wrong))
    return out


def carries_of(rec: dict, plan: dict) -> list[dict]:
    import carry_slide_study as C
    return C.slides({rec["trial_id"]: C.looks(rec, plan)})


def missing_carries(rec: dict, found: int) -> str | None:
    """Every carry of the plan must have been found; of a tour that stopped, every one before the stop."""
    s = rec.get("safe_stop")
    planned = rec["ops"].count("carry")
    want = planned if not s else rec["ops"][:s["op"]].count("carry")
    return None if (found == planned if not s else want <= found <= planned) else f"{found} carries found, {want} expected"


def aimed(rec: dict) -> list[bool]:
    """For every carry of the tour, in order: did arm A receive this grasp with its hand turned by an angle? ``aim.py`` counts the receives of both arms from 1."""
    angles, ops = (rec.get("aim") or {}).get("angles_deg") or {}, rec["ops"]
    return [any(angles.get(str(sum(x.endswith("_receive") for x in ops[:i]))) or []) for i, o in enumerate(ops) if o == "carry"]


def apart(rows: list[dict], table: X.Table) -> dict:
    """Only a report, decides nothing: how far the carries lie beside the table, those after an aimed receive apart from the others (point B of the choice, P-308)."""
    def of(want):
        off = [[float(np.linalg.norm(r[f] - table.rows[r["kind"]][i])) for i, f in enumerate(("mm", "deg"))] for r in rows if r.get("aimed") is want and not r.get("lost") and r["kind"] in table.rows]
        return {"carries": len(off), "most_mm_deg": [round(max(x), 2) for x in zip(*off)]}
    return {"after_an_aimed_receive": of(True), "others": of(False)}


def look(folder: Path, manifest: dict, table: dict, rows_of: X.Table, read, ledger: dict) -> dict:
    """The one look at the run."""
    why = another_run(manifest, folder.name)
    named = named_tours(manifest)
    known = [x["tid"] for x in named if x["tid"] in table["records_sha256"]]
    why += [f"these tours made the table: {known}"] if known else []
    if why:
        return {"result": "NOT A BLIND TEST", "why": why}
    rows, bad, looked, count, out = [], {}, [], {}, {}
    for part in (named[:TOURS], named[TOURS:2 * TOURS]):
        try:
            there = evidence(folder, part, read, ledger)
        except Refused as e:
            return {"result": "REFUSED", "why": [str(e)], "seen_before": {**out, "named": looked, "found_and_planned": count} if looked else None}
        for trial, raw, rec, plan in there:
            tid = trial["tid"]
            looked.append(tid)
            if raw is None or rec is None:
                bad[tid] = ["no record" if raw is None else "the record cannot be read"]
                continue
            why = not_usable(rec, raw, trial, table, manifest)
            own = isinstance(rec, dict) and rec.get("trial_id") == tid and rec.get("manifest_commit") == manifest["commit"]
            stop, got = stopped_carry(rec) if own else None, []                # asked first: a lost cube counts even if no pose can be read
            if not why:
                try:
                    got = carries_of(rec, plan)
                    got = [{**r, "aimed": a} for r, a in zip(got, aimed(rec))] + got[len(aimed(rec)):]
                    gap = missing_carries(rec, len(got))
                    why = [gap] if gap else []
                    count[tid] = [len(got), rec["ops"].count("carry")]
                except Exception as e:  # noqa: BLE001  (whatever it is: never a reason to leave the tour out, nor to lose what was seen in the others)
                    why = [f"the carries cannot be read: {type(e).__name__}: {e}"]
            rows += got + ([stop] if stop and not any(r["lost"] for r in got) else [])
            if why:
                bad[tid] = why
        out = {**judge(rows, len(looked) - len(bad), rows_of), "apart": apart(rows, rows_of)}
        if bad and out["result"] != "FAIL":
            out["result"] = "INCOMPLETE"
        if bad or out["result"] == "FAIL" or len(rows) >= CARRIES:
            break
    return {**out, "named": looked, "not_usable": bad, "found_and_planned": count}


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
    off += [(float("nan"), float("nan"), r["tour"], r["phase"]) for r in whole if r["kind"] not in table.rows and not (np.isfinite(r["mm"]).all() and np.isfinite(r["deg"]).all())]          # no number: beside the line, whatever its kind
    out = {"tours": tours, "carries": len(rows), "cube_lost_in": lost, "unknown_share": round(unknown, 3), "most_mm": round(max((x[0] for x in off), default=0.0), 2), "most_deg": round(max((x[1] for x in off), default=0.0), 2),
           "beside_the_line": [(t, p, round(a, 2), round(b, 2)) for a, b, t, p in off if not (a <= MOST_MM and b <= MOST_DEG)]}                    # a value that is no number is beside the line
    out["result"] = "FAIL" if lost or out["beside_the_line"] else "INCOMPLETE" if tours < TOURS or len(rows) < CARRIES else "FAIL" if unknown > MOST_UNKNOWN else "PASS"
    return out


def ledger_of(results: Path) -> dict:
    """{tour: SHA-256 of its record}, as run.py wrote it (the last line of a tour counts)."""
    return {x["tid"]: x["sha256"] for x in map(json.loads, filter(str.strip, (results / "LEDGER.txt").read_text(encoding="utf-8").splitlines())) if x["exp"] == BLOCK}


def test_of(records: Path, repo: Path, table: tuple) -> dict:
    raw = table[0].read_bytes().replace(b"\r\n", b"\n")
    man_raw = (records.parent / "MANIFEST.json").read_bytes()
    t, man = json.loads(raw), json.loads(man_raw)
    which = {"run_commit": man["commit"], "manifest_sha256": hashlib.sha256(man_raw).hexdigest(), "table_sha256": hashlib.sha256(raw).hexdigest()}
    why = another_run(man, records.name) + ([] if which["table_sha256"] == table[1] else ["this is not the table that was frozen for the test"])
    why = why or X.problems(t, settings_of_run(man, repo))
    if why:
        return {"result": "NOT A BLIND TEST", "why": why, **which}

    def read(path: str) -> bytes:
        got = subprocess.run(["git", "--no-replace-objects", "-C", str(repo), "show", f"{man['commit'].split('+')[0]}:{path}"], capture_output=True)
        if got.returncode:
            raise Refused(f"the plan {path} is not in git at the run's commit {man['commit'][:12]}")
        return got.stdout
    return {**look(records, man, t, X.Table(t["kinds"]), read, ledger_of(records.parent)), **which}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", type=Path, required=True)
    ap.add_argument("--repo", type=Path, required=True)
    a = ap.parse_args()
    try:
        out = test_of(a.records.resolve(), a.repo, DECIDES)
    except Exception as e:  # noqa: BLE001  (an error of the tool must never look like a result)
        out = {"result": "ERROR", "why": [f"{type(e).__name__}: {e}"]}
    if out["result"] in ("PASS", "FAIL", "INCOMPLETE"):                            # only then were the carries looked at anyway; otherwise the old table would open them, and a repair afterwards would not be blind (T1)
        try:
            out["old_table_decides_nothing"] = test_of(a.records.resolve(), a.repo, BESIDE)
        except Exception as e:  # noqa: BLE001
            out["old_table_decides_nothing"] = {"result": "ERROR", "why": [f"{type(e).__name__}: {e}"]}
    print(json.dumps(out, indent=1))
    return {"PASS": 0, "FAIL": 3}.get(out["result"], 2)


if __name__ == "__main__":
    sys.exit(main())
