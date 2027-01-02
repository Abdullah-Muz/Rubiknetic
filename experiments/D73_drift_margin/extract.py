"""D73: one table of every recorded turn in a tour: drift of the layers that should stay still, twist of the cube, and what came before (UNSCORED; records only; no MuJoCo).

  python -B extract.py --aim-records DIR [--root ROOT]      writes results/turns.json

DIR holds the raw records of the three aiming steps (experiments/D62_g4_repairs/out of the checkout in which they were flown). They are not in the repository; the table below is, with the
SHA-256 of every file it was made from. Everything else is committed. The scored plans are not read.

Fields of a turn
  set      D10, PR2, PR3, PR4: the four practice rounds; AIM3: the ten aiming tours; AIM12: aimed copies of 13 PR3 turns; HAND: copies of five PR2 turns whose cube was set by hand (diagnosis only); DEV: development tours
  cell     flown | without (the same turn of an aiming tour flown without the angle) | aimed (copy of a PR3 turn with the angle) | the name of the edit by hand
  drift    largest turning of a piece outside the turned layer about the turn's axis, seen from the cube's core, degrees (limit 1.0): "nontarget_drift_deg", two_arm.py
  twist    turning of the cube's core in arm A's hand, degrees (limit 2.0): "core_rot_deg"
  w        the same as a vector in arm A's hand; the third number is the part about the hand's approach axis, which is the axis of the turn ("roll"); only where the record holds the poses
  side     where arm B stands for the turn: +x (its own side), +y or -y; from the plan
  crooked_before, crooked_after   largest angle of any piece against its place in the cube just before and after the turn, degrees: "residual_max_deg" of the record's stages
  before   what arm A did last before the turn: a_receive (took the cube), carry, turn, start
  faulted  a planned fault or a guard stopped this turn
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROUNDS = {"D10": "pilot_d10", "PR2": "pilot_r2", "PR3": "pilot_r3", "PR4": "pilot_r4"}


def rotvec(R) -> np.ndarray:
    """Rotation vector in degrees of a small turn (below 90 degrees)."""
    R = np.asarray(R, float)
    v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / 2
    s = np.linalg.norm(v)
    return np.degrees(np.arctan2(s, (np.trace(R) - 1) / 2)) * v / s if s > 1e-12 else np.zeros(3)


def last_before(ops: list, tag: str):
    """What arm A did last before the turn with this tag ("t14": after handoff 14; "+" for a further turn after the same one)."""
    k, seen = 0, None
    want, extra = int(tag.strip("t+")), tag.count("+")
    for o in ops:
        kind = o.split(":")[0]
        if kind == "turn":
            if k == want:
                if extra == 0:
                    return seen or "start"
                extra -= 1
            seen = "turn"
        elif kind == "carry":
            seen = "carry"
        else:
            k += 1
            if kind == "a_receive":
                seen = "a_receive"
    return None


def turn(log: dict, poses: dict | None, tag: str) -> dict | None:
    m = log.get("move")
    if not isinstance(m, dict) or m.get("nontarget_drift_deg") is None:
        return None
    r = {"tag": tag, "face": log.get("face") or m["move"], "drift": m["nontarget_drift_deg"], "twist": m.get("core_rot_deg"), "slip_mm": m.get("core_slip_mm"), "turn_error": m.get("turn_error_deg"),
         "faulted": bool(log.get("fault")) or m.get("jam_stop") is not None}
    a, b = (poses or {}).get("TA_" + tag), (poses or {}).get("TURN_" + tag)
    if a and b:
        w = rotvec(np.array(b["A"]["R"]) @ np.array(a["A"]["R"]).T)
        assert abs(np.linalg.norm(w) - r["twist"]) < 0.02, (tag, np.linalg.norm(w), r["twist"])
        r["w"] = [round(float(x), 5) for x in w]
    return r


def around(rec: dict, tag: str) -> dict:
    """Largest crookedness of a piece in the cube before and after the turn."""
    st, name = rec.get("stages") or [], "turn" + tag.strip("t")
    for i, x in enumerate(st):
        if x.get("k") == name and i:
            return {"crooked_before": round(st[i - 1]["residual_max_deg"], 4), "crooked_after": round(x["residual_max_deg"], 4)}
    return {}


def sides(plan: dict) -> list:
    return [o["side"] for o in plan["ops"] if o["op"] == "turn"]


class Table:
    def __init__(self, root: Path):
        self.root, self.rows, self.files = root, [], {}

    def load(self, path: str, name: str | None = None) -> dict:
        b = Path(path).read_bytes()
        self.files[name or Path(path).resolve().relative_to(self.root.resolve()).as_posix()] = hashlib.sha256(b).hexdigest()
        return json.loads(b)

    def add(self, r: dict | None, **k) -> None:
        if r:
            self.rows.append({**k, **r})


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=HERE.parents[1])
    ap.add_argument("--aim-records", type=Path, required=True)
    a = ap.parse_args()
    T, E = Table(a.root), a.root / "experiments"
    for name, d in ROUNDS.items():
        for f in sorted(glob.glob(f"{E}/E9_scored_g4/{d}/run/results/{name}/s*.json")):
            r = T.load(f)
            rule = (r.get("aim") or {}) if name == "PR4" else {}
            assert name != "PR4" or rule, "PR4 records name their angles"
            where = sides(T.load(f"{E}/" + r['plan'].split('experiments/')[-1]))
            for n, (tag, log) in enumerate(r["turn_logs"].items()):
                T.add(turn(log, r.get("phase_end_core_pose"), tag), set=name, side=where[n], **around(r, tag), cell="flown", tour=Path(f).stem, hold=r["hold"], before=last_before(r["ops"], tag),
                      aimed=name == "PR4" and log["face"].endswith("2") and last_before(r["ops"], tag) == "a_receive")
    dev = [*glob.glob(f"{E}/D26_handoff_pilot/turn_*/*.json"), *glob.glob(f"{E}/D28_g4_planner/seq_dev/**/*.json", recursive=True)]
    seen = set()
    for f in sorted(dev):
        r = json.loads(Path(f).read_bytes())
        if not isinstance(r, dict) or not isinstance(r.get("turn_logs"), dict):
            continue
        for tag, log in r["turn_logs"].items():
            x = turn(log, None, tag if tag.startswith("t") else "t" + tag)
            key = x and (r["seed"], r["hold"], x["tag"], x["drift"], x["twist"])                       # the same seed gives the same turn to the last digit: counted once
            if x and key not in seen:
                seen.add(key)
                T.load(f)
                T.add(x, set="DEV", cell="flown", tour=f"{Path(f).parent.name}/{Path(f).stem}", hold=r["hold"], before=last_before(r["ops"], x["tag"]) if r.get("ops") else None, aimed=False)
    for f in sorted(glob.glob(f"{a.aim_records}/aim3/d??????/SEALED_tour.json")):
        name = Path(f).parent.name
        where = sides(T.load(f"{a.aim_records}/../aim3_plans/seq_{name[1:]}.json", f"aim3_plans/seq_{name[1:]}.json"))
        r = T.load(f, f"aim3/{name}/SEALED_tour.json")
        at = dict(zip(r["turn_logs"], where))
        for tag, log in r["turn_logs"].items():
            T.add(turn(log, r["phase_end_core_pose"], tag), set="AIM3", cell="flown", side=at[tag], **around(r, tag), tour=name, hold=r["hold"], before=last_before(r["ops"], tag), aimed=tag in r["aimed_at"])
        for g in sorted(glob.glob(f"{a.aim_records}/aim3/{name}/SEALED_*__without.json")):
            c = T.load(g, f"aim3/{name}/{Path(g).name}")
            T.add(turn(c["turn"], c["poses"], c["tag"]), set="AIM3", cell="without", side=at[c["tag"]], tour=name, hold="c1", before="a_receive", aimed=False)
    old = {(x["tour"], x["tag"]): x.get("side") for x in T.rows if x["set"] in ROUNDS}
    for g in sorted(glob.glob(f"{a.aim_records}/aim/step?_s?????/SEALED_*__aimed.json")):
        c = T.load(g, "/".join(Path(g).parts[-3:]))
        T.add(turn(c["turn"], c["poses"], c["tag"]), set="AIM12", cell="aimed", side=old[c["tour"], c["tag"]], tour=c["tour"], hold="c1", before="a_receive", aimed=True)
    for g in sorted(glob.glob(f"{E}/D51_pr2_rca/out/D62_*/*/summary.json")):
        c = T.load(g)
        where, cell = Path(g).parts[-3].removeprefix("D62_"), Path(g).parts[-2]
        m = c["moves_after_fork"][0]["move"]
        T.add(turn({"face": m["move"], "move": m}, None, where.split("_")[1]), set="HAND", cell=cell, side=old[tuple(where.split("_"))], tour=where.split("_")[0], hold="c1", before="a_receive", aimed=False)
    # where the cube lay when arm A had taken it from the stand (limit 3.0 mm; a start beyond it is void and fails its tour): every recorded start of G4's kind, each seed once
    starts = {}
    for f in sorted({*glob.glob(f"{E}/D26_handoff_pilot/**/*.json", recursive=True), *glob.glob(f"{E}/D28_g4_planner/seq_dev/**/*.json", recursive=True), *glob.glob(f"{E}/E9_scored_g4/pilot_*/run/results/*/s*.json"),
                     *glob.glob(f"{a.aim_records}/aim3/d??????/SEALED_tour.json")}):
        r = json.loads(Path(f).read_bytes())
        s = ((r.get("t0") or {}) if isinstance(r, dict) else {}).get("start") or {}
        if "core_offset_from_nominal_mm" in s:
            name = Path(f).parent.name if "aim3" in f else r["seed"]
            new = [round(s["core_offset_from_nominal_mm"], 4), bool(r.get("void"))]
            assert starts.setdefault(str(name), new) == new, ("the same seed gave another start", f)
    out = HERE / "results/turns.json"
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write('{"what": "D73, every recorded turn; fields: extract.py; UNSCORED",\n"files": ' + json.dumps(T.files, indent=0) + ',\n"starts, seed: [mm off, void]": ' + json.dumps(starts) + ',\n"turns": [\n' + ",\n".join(json.dumps(r) for r in T.rows) + "\n]}\n")
    print(len(T.rows), "turns from", len(T.files), "files;", os.path.getsize(out) // 1024, "KB")


if __name__ == "__main__":
    main()
