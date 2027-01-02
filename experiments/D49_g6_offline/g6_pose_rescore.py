"""Recomputes the cube state of a G6 tour from the logged piece poses and compares it with the record's state labels
(UNSCORED; PROPOSAL; NOT IN FORCE; answers review finding N2 of the draft v2).

Imports the standard library and numpy only (static test): no executor, oracle, scorer or ``rubiknetic`` code. The state
is derived by its own path: each piece's home cell is read from its body NAME, each of its stickers is carried to the
face it points to now, and corner / edge coordinates are read from the resulting 54 stickers. The only thing shared with
the project's oracle is the record format (cp, co, ep, eo in Kociemba slot order) and the two tolerances.

Status per record: AGREES; DIFFERS (a label is not what the poses show); NOT_CHECKABLE (incomplete or malformed log);
ABSENT (no pose log); NO_TOUR (void start or harness exception: a failed trial anyway). What it cannot see: a pose log
and a record rewritten together consistently, and an error in the simulator's own poses.

Rule (draft v3.1, V3-2), only for lists whose config says ``pose_log: true``: DIFFERS, NOT_CHECKABLE and ABSENT make the
solve NOT solved in both scorers (failure id ``5.1 pose-log``), and the run can still become final. DIFFERS also makes the
combined verdict RERUN_REQUIRED, because the record's labels and the logged poses contradict each other.

Usage: python experiments/D49_g6_offline/g6_pose_rescore.py --out RUN_FOLDER     (exit 0: every tour AGREES, else 4)
       ... --out RUN_WITH_LOG --neutral RUN_WITHOUT_LOG    (exit 0: every shared tour is bit-identical apart from the log)
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import sys
from pathlib import Path

import numpy as np

PREFIX = "cubepose_"
KEYS = ("t", "core_p", "core_R", "piece_p", "piece_R", "qpos", "names", "pitch", "errors", "core_name", "ball_adr",
        "state_sha256")
FAILURE_ID = "5.1 pose-log"                     # both scorers: a solve without a complete, agreeing log is not solved
QPOS_TOL_DEG = 1.0                              # piece rotation from its ball joint in qpos against xmat (PROPOSAL)
POS_TOL_PITCH, ANGLE_TOL_DEG = 0.15, 15.0       # copies of cube_logic.observe's tolerances (a test compares them)
CORE_TRACE_TOL_MM, CORE_TRACE_DT_S = 1.0, 0.0051   # core position in the log against the trace row within 5 ms (PROPOSAL)
NORMAL = {"U": (0, 0, 1), "R": (1, 0, 0), "F": (0, -1, 0), "D": (0, 0, -1), "L": (-1, 0, 0), "B": (0, 1, 0)}
FACE_OF = {v: k for k, v in NORMAL.items()}
CORNERS = ("URF", "UFL", "ULB", "UBR", "DFR", "DLF", "DBL", "DRB")
EDGES = ("UR", "UF", "UL", "UB", "DR", "DF", "DL", "DB", "FR", "FL", "BL", "BR")
SIGN = {"n": -1, "0": 0, "p": 1}
SOLVED = {"cp": list(range(8)), "co": [0] * 8, "ep": list(range(12)), "eo": [0] * 12}


def _rotations() -> np.ndarray:
    out = []
    for perm in itertools.permutations(range(3)):
        for s in itertools.product((1, -1), repeat=3):
            r = np.zeros((3, 3))
            for i, j in enumerate(perm):
                r[i, j] = s[i]
            if np.linalg.det(r) > 0:
                out.append(r)
    return np.array(out)


ROT24 = _rotations()


def home_of(name: str) -> tuple:
    if not (name.startswith("cubie_") and len(name) == 9 and set(name[6:]) <= set(SIGN)):
        raise ValueError(f"not a piece name: {name!r}")
    return tuple(SIGN[c] for c in name[6:])


def derive_state(core_p, core_R, piece_p, piece_R, names, pitch) -> tuple[dict | None, dict]:
    """({"cp", "co", "ep", "eo"} or None, {"max_pos_pitch", "max_angle_deg", "problems"}) of one reading."""
    homes, probs, shown = [home_of(str(n)) for n in names], [], {}
    if len(set(homes)) != 26 or (0, 0, 0) in homes:
        raise ValueError("the piece names are not the 26 cells")
    rel = (np.asarray(piece_p) - np.asarray(core_p)) @ np.asarray(core_R) / float(pitch)
    cell = np.rint(rel).astype(int)
    pos_err, ang_err = float(np.linalg.norm(rel - cell, axis=1).max()), 0.0
    for i, h in enumerate(homes):
        r = np.asarray(core_R).T @ np.asarray(piece_R)[i]
        tr = np.einsum("kij,ij->k", ROT24, r)                    # trace(Q^T r): largest = nearest cube rotation
        q = ROT24[int(np.argmax(tr))]
        ang_err = max(ang_err, float(np.degrees(np.arccos(np.clip((tr.max() - 1) / 2, -1, 1)))))
        for f, n in NORMAL.items():
            if np.dot(h, n) == 1:                                # one sticker of this piece
                key = (tuple(int(x) for x in cell[i]), FACE_OF[tuple(int(x) for x in np.rint(q @ np.array(n)))])
                if key in shown:
                    probs.append(f"two stickers at {key}")
                shown[key] = f
    if not pos_err <= POS_TOL_PITCH:
        probs.append(f"position error {pos_err:.3f} pitch")
    if not ang_err <= ANGLE_TOL_DEG:
        probs.append(f"angle error {ang_err:.2f} deg")
    info = {"max_pos_pitch": pos_err, "max_angle_deg": ang_err, "problems": probs}
    if probs:
        return None, info

    def at(slot):                                                # the letters shown at a slot, in the slot's face order
        c = tuple(int(x) for x in np.sum([NORMAL[f] for f in slot], axis=0))
        return "".join(shown.get((c, f), "?") for f in slot)
    st = {"cp": [], "co": [], "ep": [], "eo": []}
    for slots, perm, ori in ((CORNERS, "cp", "co"), (EDGES, "ep", "eo")):
        for s in slots:
            got = at(s)
            hit = [(j, k) for j, home in enumerate(slots) for k in range(len(home))
                   if got[k:] + got[:k] == home]
            if len(hit) != 1:
                probs.append(f"slot {s} shows {got!r}: no such piece")
                continue
            st[perm].append(hit[0][0])
            st[ori].append(hit[0][1])
    probs += [f"centre {f} shows {at(f)!r}" for f in NORMAL if at(f) != f]
    if not probs and (sorted(st["cp"]) != list(range(8)) or sorted(st["ep"]) != list(range(12))):
        probs.append("a piece appears twice")
    return (None if probs else st), info


def _qpos_angle(a: dict, i: int) -> float:
    """Largest angle (deg) between a corner or edge piece's rotation in the core frame and its ball joint in qpos."""
    worst = 0.0
    for j, adr in enumerate(a["ball_adr"].tolist()):
        if adr < 0:
            continue                                       # centres turn on hinges; not needed for the state
        w, x, y, z = a["qpos"][i, adr:adr + 4] / np.linalg.norm(a["qpos"][i, adr:adr + 4])
        q = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                      [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                      [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])
        c = (np.trace(q.T @ a["core_R"][i].T @ a["piece_R"][i, j]) - 1) / 2
        worst = max(worst, float(np.degrees(np.arccos(np.clip(c, -1, 1)))))
    return worst


def solves(x: dict, p: dict) -> bool:
    """X then P is the solved cube (P = X^-1): own cubie product."""
    cp, ep = [x["cp"][i] for i in p["cp"]], [x["ep"][i] for i in p["ep"]]
    co = [(x["co"][i] + o) % 3 for i, o in zip(p["cp"], p["co"])]
    eo = [(x["eo"][i] + o) % 2 for i, o in zip(p["ep"], p["eo"])]
    return {"cp": cp, "co": co, "ep": ep, "eo": eo} == SOLVED


def check_record(rec: dict, trace: dict) -> dict:
    """``trace``: the decoded arrays of the record's trace file."""
    out = {"status": None, "problems": [], "n_readings": None, "max_pos_pitch": None, "max_angle_deg": None,
           "final_state": None, "colour_solved": None, "n_trace_comparisons": 0, "max_qpos_deg": None}
    p = out["problems"]

    def end(status):
        out["status"] = status
        return out
    if rec.get("void") or rec.get("harness_exception"):
        return end("NO_TOUR")
    if not any(k.startswith(PREFIX) for k in trace):
        return end("ABSENT")
    miss = [k for k in KEYS if PREFIX + k not in trace]
    if miss:
        p.append(f"pose log lacks {miss}")
        return end("NOT_CHECKABLE")
    a = {k: np.asarray(trace[PREFIX + k]) for k in KEYS}
    n = out["n_readings"] = len(a["t"])
    shapes = {"core_p": (n, 3), "core_R": (n, 3, 3), "piece_p": (n, 26, 3), "piece_R": (n, 26, 3, 3), "names": (26,), "ball_adr": (26,), "state_sha256": (n,)}
    p += [f"{k} has shape {a[k].shape}, not {s}" for k, s in shapes.items() if a[k].shape != s]
    p += [f"recorder error: {e}" for e in a["errors"].tolist()]
    if not p:
        p += [f"{k} holds a value that is not finite" for k in ("t", "core_p", "core_R", "piece_p", "piece_R")
              if not np.isfinite(a[k]).all()]
        if n and (np.diff(a["t"]) < 0).any():
            p.append("reading times go backwards")
        if str(a["core_name"]) != "core":
            p.append(f"the reference body is {str(a['core_name'])!r}, not 'core'")
        ball = a["ball_adr"][np.array([len([c for c in str(x)[6:] if c != "0"]) >= 2 for x in a["names"]])]
        if len(ball) != 20 or (ball < 0).any() or a["qpos"].ndim != 2 or (ball + 4 > a["qpos"].shape[1]).any():
            p.append("qpos does not hold the ball joints of the 20 corner and edge pieces")
        if not float(a["pitch"]) > 0:
            p.append("no pitch")
    turns = rec.get("turn_logs") if isinstance(rec.get("turn_logs"), dict) else {}
    order = ((rec.get("g6") or {}).get("execution_order") or {}).get("turn_logs") or list(turns)
    if sorted(order) != sorted(turns):
        p.append("execution order does not list the recorded turns")
    extra = n - (2 + 3 * len(turns))             # start, end, and before / after / after the roll-back of every turn
    if extra not in (0, 1):                      # 1: the arm's constructor reads the cube once before t0
        p.append(f"{n} readings for {len(turns)} turns (2 + 3 per turn, or one more, expected)")
    if p:
        return end("NOT_CHECKABLE")
    states, infos = [], []
    for i in range(n):
        try:
            s, info = derive_state(a["core_p"][i], a["core_R"][i], a["piece_p"][i], a["piece_R"][i], a["names"], a["pitch"])
        except ValueError as e:
            p.append(str(e))
            return end("NOT_CHECKABLE")
        states.append(s)
        infos.append(info)
    out["max_pos_pitch"] = max(x["max_pos_pitch"] for x in infos)
    out["max_angle_deg"] = max(x["max_angle_deg"] for x in infos)

    out["max_qpos_deg"] = max(_qpos_angle(a, i) for i in range(n))
    if not out["max_qpos_deg"] <= QPOS_TOL_DEG:            # stale or foreign poses: a second path to the same state
        p.append(f"poses and qpos differ by {out['max_qpos_deg']:.2f} deg")

    def same(label, got, want):
        if got != want:
            p.append(f"{label}: the poses show {got}, the record says {want}")
    if extra:
        same("reading before t0", states[0], rec.get("t0_observed_state"))
    states, times = states[extra:], a["t"][extra:]
    same("t0", states[0], rec.get("t0_observed_state"))
    prev = states[0]
    for j, tag in enumerate(order):
        before, after, back = states[1 + 3 * j: 4 + 3 * j]
        mv = (turns[tag] or {}).get("move") or {}
        if before != prev:
            p.append(f"{tag}: the cube changed between two turns (or before the first)")
        same(f"{tag} after the turn", after, mv.get("observed_state"))
        if (after is not None and after == back) != bool(mv.get("rollback_state_unchanged")):
            p.append(f"{tag}: rollback_state_unchanged = {mv.get('rollback_state_unchanged')} is not what the poses show")
        prev = back
    same("end", states[-1], rec.get("final_observed_state"))
    if states[-1] != prev:
        p.append("the cube changed after the last turn")
    tr = np.asarray(trace["tr"]) if "tr" in trace else np.zeros((0, 0))
    if tr.ndim != 2 or tr.shape[1] != 28 or not len(tr):   # last three columns: core position, mm (D26 handoff trace)
        p.append("the trace has not the 28 columns expected: the log cannot be tied to this tour")
        return end("NOT_CHECKABLE")
    for t, c in zip(times, a["core_p"][extra:]):
        k = int(np.argmin(np.abs(tr[:, 0] - t)))
        if abs(tr[k, 0] - t) <= CORE_TRACE_DT_S:
            out["n_trace_comparisons"] += 1
            if np.linalg.norm(tr[k, 25:28] - c * 1e3) > CORE_TRACE_TOL_MM:
                p.append(f"core position at t = {t:.3f} s differs from the trace: the log is not from this tour")
    if not out["n_trace_comparisons"]:
        p.append("no reading has a trace row within 5 ms: the log cannot be tied to this tour")
        return end("NOT_CHECKABLE")
    out["final_state"] = states[-1]
    x = (((rec.get("g6") or {}).get("scramble") or {}).get("cubie"))
    if x is not None and states[-1] is not None:
        out["colour_solved"] = solves(x, states[-1])
    return end("DIFFERS" if p else "AGREES")


def check_run(out: Path) -> dict:
    """Every record of a run folder; the trace file must be the one the record lists (SHA-256)."""
    res = {}
    for rp in sorted(Path(out).glob("*/*.json")):
        try:
            rec = json.loads(rp.read_text(encoding="utf-8"))
        except ValueError:
            rec = None
        if not isinstance(rec, dict):
            res[f"{rp.parent.name}/{rp.stem}"] = {"status": "NOT_CHECKABLE", "problems": ["record unreadable"]}
            continue
        f = (rec.get("array_files") or {}).get("trace") or {}
        ap = rp.parent / str(f.get("file"))
        key = f"{rp.parent.name}/{rp.stem}"
        if not f or not ap.is_file():
            res[key] = check_record(rec, {})
            continue
        if hashlib.sha256(ap.read_bytes()).hexdigest() != f.get("sha256"):
            res[key] = {"status": "NOT_CHECKABLE", "problems": ["trace file SHA-256 differs from the record"]}
            continue
        try:
            with np.load(ap, allow_pickle=False) as z:
                res[key] = check_record(rec, {k: z[k] for k in z.files if k.startswith(PREFIX) or k == "tr"})
        except MemoryError:
            raise                                          # says nothing about the file
        except Exception as e:  # noqa: BLE001  (malformed or damaged, whatever numpy makes of it: never a pass)
            res[key] = {"status": "NOT_CHECKABLE", "problems": [f"malformed log or record ({type(e).__name__}: {e})"]}
    return {"label": "UNSCORED: cube state recomputed from logged piece poses", "records": res,
            "all_agree": bool(res) and all(v["status"] == "AGREES" for v in res.values())}


def unproven_attempts(out: Path) -> list[str]:
    """Begun solves of a run under the interruption rule that have neither a record nor an evidence file (names only)."""
    out, tries = Path(out), {}
    try:
        man = json.loads((out / "MANIFEST.json").read_text(encoding="utf-8"))
        if (man.get("config") or {}).get("interruption_rule") != "v3.1":
            return []
        for raw in (out / "BEGUN.txt").read_text(encoding="utf-8").splitlines():
            x = json.loads(raw)
            tries[(x["exp"], x["tid"])] = tries.get((x["exp"], x["tid"]), 0) + 1
    except (OSError, ValueError, KeyError, AttributeError):
        return []
    side = out.with_name(out.name + "_interruptions")
    return [f"{k[1]} attempt {n}" for k, m in tries.items() for n in range(1, m + 1)
            if not (n == m and (out / k[0] / f"{k[1]}.json").is_file())
            and not (side / f"{k[0]}__{k[1]}__attempt{n}.json").is_file()]


def required(doc) -> bool:
    cfg = doc.get("config") if isinstance(doc, dict) else None
    return isinstance(cfg, dict) and cfg.get("pose_log") is True


def run_failures(out: Path, doc) -> dict:
    """{(exp, tid): text} of the solves that count as not solved because of their pose log; {} if the list does not
    ask for one. Void starts and crashed tours are failures already."""
    if not required(doc):
        return {}
    bad = {}
    for key, v in check_run(out)["records"].items():
        if v["status"] in ("DIFFERS", "NOT_CHECKABLE", "ABSENT"):
            bad[tuple(key.split("/", 1))] = f"pose log {v['status']}: " + ("; ".join(v["problems"][:3]) or "no log stored")
    return bad


def with_pose(result: dict, text: str | None) -> dict:
    """A primary per-solve result (g6_verdict.evaluate_solve) with the pose-log failure added (``text`` None: as is)."""
    if not text:
        return result
    return {**result, "pass": False, "failures": list(result["failures"]) + [f"[{FAILURE_ID}] {text}"],
            "reason_g4_table": result.get("reason_g4_table") or "OTHER"}


def neutral(out_on: Path, out_off: Path) -> dict:
    """Is a tour with the pose log bit-identical to the same tour without it? Every other trace and signal array."""
    res = {}
    for rp in sorted(Path(out_off).glob("*/*.json")):
        other, probs = Path(out_on) / rp.parent.name / rp.name, []
        if not other.is_file():
            continue
        for name in ("trace", "signals"):
            data = []
            for r in (other, rp):
                f = r.parent / f"{r.stem}.{name}.npz"
                if not f.is_file():
                    probs.append(f"{f.name} missing")
                    continue
                with np.load(f, allow_pickle=False) as z:
                    data.append({k: (z[k].dtype.str, z[k].shape, z[k].tobytes()) for k in z.files})
            if len(data) == 2:
                if any(k.startswith(PREFIX) for k in data[1]) or (name == "trace" and not any(
                        k.startswith(PREFIX) for k in data[0])):
                    probs.append("not one run with the log and one without it")
                on = {k: v for k, v in data[0].items() if not k.startswith(PREFIX)}
                probs += [f"{name}: {k} differs" for k in sorted(set(on) | set(data[1])) if on.get(k) != data[1].get(k)]
        res[f"{rp.parent.name}/{rp.stem}"] = probs
    return {"label": "UNSCORED: tours with and without the pose log", "tours": res,
            "identical": bool(res) and not any(res.values())}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--neutral", type=Path, default=None)
    a = ap.parse_args(argv)
    for d in (a.out, a.neutral):                      # review B6: an interrupted run without evidence is not opened
        if d is not None and unproven_attempts(d):
            print(f"REFUSED: records of {d} not opened, evidence needed for {unproven_attempts(d)}", file=sys.stderr)
            return 2
    v = check_run(a.out) if a.neutral is None else neutral(a.out, a.neutral)
    print(json.dumps(v, indent=1))
    return 0 if v.get("all_agree", v.get("identical")) else 4


if __name__ == "__main__":
    sys.exit(main())
