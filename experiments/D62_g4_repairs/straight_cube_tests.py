"""D62 (UNSCORED; DIAGNOSTIC ONLY; prepared 2026-12-24, NOT RUN): how much of a large twist goes away when the cube lies straight in arm A's grip?

Second version, after review 0247a6b4. Runs D51's prepared program ``x_t18_variants.py`` UNCHANGED (its git blob is checked) on other turns and with more copies. Every edited run sets the
cube's state BY HAND: a counterfactual for diagnosis, never part of an evaluation or a scored path; D51's disclosure text goes into every output.

  python -B straight_cube_tests.py dry      [--turn K]        checks every input; MuJoCo is blocked; nothing is run or written
  python -B straight_cube_tests.py run      --turn K          ONE replay: up to the turn once, then the edited copies one after another, then the control
  python -B straight_cube_tests.py analyse                    reads what is there and applies straight_cube_rule.py

K: s28156_t4, s28160_t8, s28154_t4, s28154_t6 = ALL one-layer half turns of PR2 above 1.2 degrees; they give the reading. s28156_t2: a quarter turn, reported beside it.
   x4: PR2 s28151 t18, exactly as D51 prepared it and read by D51's own rule.

Copies made at the turn's start (``os.fork``, D51's way), 2.0 to 2.5 simulated seconds before arm B begins to grip. The cube gets x times its recorded crookedness:
  c5_sq (x = 0, D51's edit), half (0.5), minus_half (-0.5), mirror (-1); control = nothing changed, must repeat the record bit for bit
  only in s28156_t4: zero (the same edit with angle zero, finds program errors) and x6_px (the cube moved by 1e-9 m, D51's X6 edit; reported)

Import: D51's file refuses to be imported unless D51_X_DIAGNOSTIC_IMPORT_OK=1, a switch made for its own tests, so that no scored code can use it. This file is diagnostic
too, sets the switch for itself only, and refuses to be imported in the same way (D62_DIAGNOSTIC_IMPORT_OK=1, for its tests).
"""
from __future__ import annotations

import os
import sys

if __name__ != "__main__" and os.environ.get("D62_DIAGNOSTIC_IMPORT_OK") != "1":
    raise ImportError("straight_cube_tests.py is DIAGNOSTIC ONLY (it edits simulator state): run it as a script")

import argparse  # noqa: E402
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

RCA = Path("/mnt/c/dev/Rubiknetic_wt_pr2_rca")                       # branch g4-pr2-rca; outputs go to its experiments/D51_pr2_rca/out (not committed)
CODE = Path("/mnt/c/dev/Rubiknetic_wt_pr2_code")                     # detached checkout of the PR2 run commit
X_FILE = RCA / "experiments/D51_pr2_rca/x_t18_variants.py"
X_PRESS = 1.0                                                        # mm; before the turn the pads are already pressed 0.35 to 0.53 mm into the cube, so D51's 0.5 mm would void good edits
X_BLOB = "ac0a267c1a74243bd2225ea4dc6acc1b8f9a83e3"                  # the version on main (49cac47f) and on g4-pr2-rca
REPLAY_BLOB = "41d1312d516bdb0e0c1bd1c78e1229aac452088d"             # D41 replay.py at the PR2 commit

COPIES = ["c5_sq", "half", "minus_half", "mirror"]
HALF = ("s28156_t4", "s28160_t8", "s28154_t4", "s28154_t6")
QUARTER = "s28156_t2"
TURNS = {k: (*k.split("_"), f"D62_{k}", COPIES + (["zero", "x6_px"] if k == "s28156_t4" else [])) for k in (*HALF, QUARTER)}
TURNS["x4"] = ("s28151", "t18", "X4", ["x4_sq"])
FACTOR = {"half": 0.5, "minus_half": 1.5, "mirror": 2.0, "zero": 0.0}   # part of D51's straightening rotation; what stays is (1 - factor) times the crookedness
# fixed before any run, see C5_X4_READINGS_BEFORE_RUN.md; the reading itself is in straight_cube_rule.py
ZERO, AIM, SETTLED, LOST_N, ENOUGH = 0.05, 0.2, 0.02, 30.0, 3       # degrees, degrees, degrees, newtons, half turns


def blob(path: Path) -> str:
    b = Path(path).read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()


def load_x(path: Path = X_FILE):
    if blob(path) != X_BLOB:
        raise SystemExit(f"REFUSED: {path} is not the reviewed version {X_BLOB[:8]}")
    before = os.environ.get("D51_X_DIAGNOSTIC_IMPORT_OK")
    os.environ["D51_X_DIAGNOSTIC_IMPORT_OK"] = "1"
    try:
        spec = importlib.util.spec_from_file_location("d51_x_variants", path)
        X = importlib.util.module_from_spec(spec)
        sys.modules["d51_x_variants"] = X
        spec.loader.exec_module(X)
    finally:
        if before is None:
            os.environ.pop("D51_X_DIAGNOSTIC_IMPORT_OK", None)
        else:
            os.environ["D51_X_DIAGNOSTIC_IMPORT_OK"] = before
    extend(X)
    return X


def turned(X, factor: float):
    """D51's ``squared_core`` with ``factor`` times the rotation: 2 makes the crookedness w into -w, 0 leaves it: (1 - factor) w stays."""
    def edit(q_core, angvel_local, R_A):
        Rc = X.quat_to_mat(q_core)
        w, _ = X.lattice_residual(R_A.T @ Rc)
        Rw = R_A @ X.expm_rotvec(-factor * w) @ R_A.T
        q = X.mat_to_quat(Rw @ Rc)
        av = X.quat_to_mat(q).T @ (Rc @ np.asarray(angvel_local, float))
        after, _ = X.lattice_residual(R_A.T @ X.quat_to_mat(q))
        return q, av, {"residual_before_deg": np.degrees(w).tolist(), "residual_after_deg": np.degrees(after).tolist(), "edit_rotation_world_deg": np.degrees(X.rotvec(Rw)).tolist()}
    return edit


def extend(X) -> None:
    for key, (tid, turn, folder, variants) in TURNS.items():
        X.TARGET[key], X.FOLDER[key], X.VARIANTS[key] = (tid, turn), folder, list(variants)
    original, finish = X.apply_edit, X.finish

    def apply_edit(v, arm, R):
        if v not in FACTOR:
            return original(v, arm, R)
        factor = FACTOR[v]
        text = f"crookedness of the core in A's frame set to {1 - factor:g} times itself (rigid rotation about the core origin)"
        keep, X.squared_core = X.squared_core, turned(X, factor)
        try:
            log = original("c5_sq", arm, R)
        finally:
            X.squared_core = keep
        log["variant"], log["edit"], log["disclosure"] = v, text, X.DISCLOSURE.format(v=v)
        arm.sim.violations[-1] = f"{log['disclosure']} [{text}, t={log['t']:.4f}]"
        return log

    def finish_and_grip(R, st, out, *rest):
        rc = finish(R, st, out, *rest)
        h = R.AUD.h
        if h is not None and X.State.fork_t is not None:
            tr = np.array(h.trace, dtype=float)
            np.savez_compressed(out / X.State.role / "grip.npz", t_padforces_N=tr[tr[:, 0] > X.State.fork_t - 1.0][:, [0, 3, 4]],
                                t_place_in_A_mm=tr[tr[:, 0] > X.State.fork_t - 1.0][:, [0, 7, 8, 9]], edit_t=X.State.fork_t)
        return rc
    X.apply_edit, X.finish = apply_edit, finish_and_grip


# ---- dry: every input, without MuJoCo -----------------------------------------------------------------------------------------------------------------
def dry(keys) -> int:
    sys.modules["mujoco"] = None
    X = load_x()
    bad = []
    records, manifest = X.PR2_RESULTS / "PR2", X.PR2_RESULTS / "MANIFEST.json"
    man = json.loads(manifest.read_bytes())
    head = (CODE / ".git").read_text().split("gitdir: ")[1].strip().replace("C:/", "/mnt/c/")
    if Path(head, "HEAD").read_text().strip() != X.PR2_COMMIT:
        bad.append("the code checkout is not at the PR2 commit")
    if blob(CODE / "experiments/D41_rca_replay/replay.py") != REPLAY_BLOB:
        bad.append("D41 replay.py differs")
    n = 0
    for line in (X.HERE / "py_blobs_2276c24.tsv").read_text().splitlines():
        sha, path = line.split("\t", 1)
        n += 1
        if not (CODE / path).is_file() or blob(CODE / path) != sha:
            bad.append(f"code differs from the PR2 commit: {path}")
    differ = [a for a, h in man["artifacts"].items() if not (CODE / a).is_file() or hashlib.sha256((CODE / a).read_bytes()).hexdigest() != h]
    bad += [f"input differs from PR2's manifest: {a}" for a in differ]
    import scipy
    now = {"numpy": np.__version__, "scipy": scipy.__version__, "python": ".".join(map(str, sys.version_info[:3]))}
    try:
        from importlib.metadata import version
        now["mujoco"] = version("mujoco")                           # the installed version, without importing it
    except Exception as e:  # noqa: BLE001
        bad.append(f"mujoco version unknown: {e}")
    bad += [f"{k} is {v}, PR2 had {man['environment'].get(k)}" for k, v in now.items() if str(man["environment"].get(k)) != v]
    print(f"code files compared: {n}; inputs compared with the manifest: {len(man['artifacts'])}; versions {now}")
    trials = {t["tid"]: t for t in json.loads((CODE / "experiments/E9_scored_g4/pilot_r2/trials.json").read_bytes())["trials"]}
    for key in keys:
        tid, turn, folder, variants = TURNS[key]
        X.set_target(key)
        bad += X.preflight(CODE, records, manifest, X.HERE / "out" / folder)
        rec = json.loads((records / f"{tid}.json").read_bytes())
        pe, log = rec["phase_end_core_pose"], rec["turn_logs"][turn]
        names = list(pe)
        t0, t1 = pe[names[names.index(X.FORK_PHASE) - 1]]["t"], pe[X.STOP_PHASE_END]["t"]
        if hashlib.sha256((CODE / trials[tid]["plan"]).read_bytes()).hexdigest() != rec["plan_sha256"]:
            bad.append(f"{tid}: plan differs from the record's")
        for f in (".trace.npz", ".signals.npz"):
            if not (records / f"{tid}{f}").is_file():
                bad.append(f"{tid}{f} missing")
        done = (X.HERE / "out" / folder / "control" / "summary.json").is_file()
        print(f"{key}: {tid} {turn} {log['face']} {log.get('side', '+x')} {rec['hold']}, record {log['move']['core_rot_deg']:.6f} deg, copies made at {t0:.1f} s, end {t1:.1f} s, copies {variants}, output there: {done}")
    print("DRY RUN: " + ("all inputs ready" if not bad else "NOT READY:\n  " + "\n  ".join(bad)))
    return 1 if bad else 0


# ---- analyse ---------------------------------------------------------------------------------------------------------------------------------------------
def grip(folder: Path, before_turn_t: float) -> float | None:
    """Mean force of both pads of arm A together over the last 0.2 s before arm B's part begins."""
    if not (folder / "grip.npz").is_file():
        return None
    with np.load(folder / "grip.npz") as z:
        a = z["t_padforces_N"]
    a = a[(a[:, 0] > before_turn_t - 0.2) & (a[:, 0] <= before_turn_t)]
    return float(a[:, 1:].sum(1).mean()) if len(a) else None


def place(folder: Path, before_turn_t: float) -> np.ndarray | None:
    """Where the cube's centre sits in arm A's grip (mm) at the last stored moment before the turn."""
    with np.load(folder / "grip.npz") as z:
        a = z["t_place_in_A_mm"]
    a = a[a[:, 0] <= before_turn_t]
    return a[-1, 1:] if len(a) else None


def creep(folder: Path, X) -> float:
    """How far (degrees) the cube still turned in arm A's grip during the last 0.5 s before the turn."""
    with np.load(folder / "rows.npz") as z:
        names = [str(n) for n in z["phase_names"]]
        i = np.flatnonzero(z["phase"][:, 0].astype(int) == names.index(X.FORK_PHASE))
        t, A, cube = z["t"][i, 0], z["baseA_R"][i], z["core_R"][i]
    j = int(np.searchsorted(t, t[-1] - 0.5))
    a, b = (A[k].reshape(3, 3).T @ cube[k].reshape(3, 3) for k in (j, -1))
    return float(np.degrees(np.linalg.norm(X.rotvec(b @ a.T))))


def read_turn(X, key: str, folder: Path | None = None, record: dict | None = None) -> dict:
    """One turn: ``counts`` with its fit, or the reason why it does not count. A copy that fails is left out and named; the turn counts with the straight copy and two others."""
    tid, turn, name, copies = TURNS[key]
    X.set_target(key)
    folder = folder or X.HERE / "out" / name
    out = {"turn": f"{tid} {turn}", "counts": False}
    if not (folder / "control" / "summary.json").is_file():
        return {**out, "why": "not run"}
    if record is None:
        rec = json.loads((X.PR2_RESULTS / "PR2" / f"{tid}.json").read_bytes())
        record = {"deg": rec["turn_logs"][turn]["move"]["core_rot_deg"], "t": rec["phase_end_core_pose"][X.FORK_PHASE]["t"]}
    control, S = X.role_metrics(folder / "control")
    if not repeated(S) or control["exception"] or control.get("core_rot_deg") is None or abs(control["core_rot_deg"] - record["deg"]) > X.V1C_TOL_DEG:
        return {**out, "why": "the unchanged turn did not repeat the record"}
    crooked, still = np.array(control["r0_TA_end_deg"]), creep(folder / "control", X)
    out.update(record_deg=record["deg"], twist={"control": control["turn_rotvec_A_deg"]}, left_out={}, pad_force_N={"control": grip(folder / "control", record["t"])}, shifted_mm={}, creep_deg={"control": still})
    for v in copies:
        why = None
        if not (folder / v / "summary.json").is_file():
            out["left_out"][v] = "crashed"
            continue
        r = X.role_metrics(folder / v)[0]
        if r["exception"] or not r.get("Vm_ok") or r["violations_other_than_disclosed_edit"]:
            out["left_out"][v] = "broken"
            continue
        f, c = grip(folder / v, record["t"]), creep(folder / v, X)
        out["pad_force_N"][v], out["creep_deg"][v], out["twist"][v] = f, c, r["turn_rotvec_A_deg"]
        home, now = place(folder / "control", record["t"]), place(folder / v, record["t"])
        out["shifted_mm"][v] = None if home is None or now is None else float(np.linalg.norm(now - home))       # reported only: no limit was set
        aim = {"zero": 1.0, "x6_px": 1.0}.get(v, 1 - FACTOR.get(v, 1.0)) * crooked
        if f is None or f < LOST_N:
            why = "arm A lost its grip"
        elif (r["edit"] or {}).get("max_cubie_robot_penetration_after_mm", 0.0 if v == "x6_px" else np.inf) > X_PRESS:
            why = "the edit pressed the cube too far into the pads"
        elif np.linalg.norm(np.array(r["r0_TA_end_deg"]) - aim) > AIM:
            why = "the cube did not stay as crooked as it was set"
        elif c > still + SETTLED:
            why = "the cube was still moving when the turn began"
        if why:
            out["left_out"][v] = why
    if "zero" in copies and "zero" in out["left_out"]:
        out["note"] = "the check for program errors (zero copy) is missing"
    if "zero" in copies and "zero" not in out["left_out"] and np.linalg.norm(np.subtract(out["twist"]["zero"], out["twist"]["control"])) > ZERO:
        return {**out, "why": "the edit with angle zero changes the twist: program error"}
    good = {v: out["twist"][v] for v in COPIES if v not in out["left_out"]}
    if "c5_sq" not in good or len(good) < 3:
        return {**out, "why": "the straight copy and two others are needed"}
    from straight_cube_rule import fit
    return {**out, "counts": True, "fit": fit(out["twist"]["control"], good)}


def repeated(S: dict) -> bool:
    pre, bits = S.get("prefix_bit_identity") or {}, S.get("bit_identity") or {}
    return bool(pre.get("trace_identical") and pre.get("signals_identical") and bits.get("trace_identical") and bits.get("signals_identical") and not (S.get("modules") or {}).get("differs"))


def reading(rows: dict) -> dict:
    """The reading comes from the half turns only; the quarter turn stands beside it and changes nothing."""
    from straight_cube_rule import together
    q = {"quarter_turn_beside": together([rows[QUARTER]["fit"]]) if rows[QUARTER]["counts"] else rows[QUARTER]["why"]}
    waiting = [k for k in HALF if rows[k].get("why") == "not run"]
    if waiting:
        return {"reading": "none yet: not all half turns have run", "waiting": waiting, **q}
    error = [k for k in (*HALF, QUARTER) if "program error" in rows[k].get("why", "")]
    if error:
        return {"reading": "none: program error", "turns": error, **q}
    good = [rows[k]["fit"] for k in HALF if rows[k]["counts"]]
    if len(good) < ENOUGH:
        return {"reading": f"none: only {len(good)} half turns count", **q}
    notes = [f"{k}: {rows[k]['note']}" for k in HALF if rows[k].get("note")]
    return {**together(good), **({"notes": notes} if notes else {}), **q}


def analyse() -> int:
    sys.modules["mujoco"] = None
    X = load_x()
    rows = {k: read_turn(X, k) for k in (*HALF, QUARTER)}
    print(json.dumps({"DIAGNOSTIC_STATE_EDIT": True, "turns": rows, "half_turns_together": reading(rows)}, indent=1, default=lambda x: x.tolist() if hasattr(x, "tolist") else str(x)))
    return 0


def outcome(rc: int, folder: Path) -> int:
    """0: done. 1: the unchanged turn failed. 4: the unchanged turn is good, but a copy was killed from outside (a signal, e.g. no memory): worth one more try.
    A copy that crashed by itself would crash again, because the simulator repeats itself; the job is done and the reading leaves that copy out."""
    f = folder / "control" / "summary.json"
    if rc == 0 or not f.is_file():
        return rc
    S = json.loads(f.read_text())
    if not repeated(S) or S["exception"]:
        return 1
    return 4 if any(c < 0 for c in (S.get("children_exit") or {}).values()) else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=("dry", "run", "analyse"))
    ap.add_argument("--turn", choices=sorted(TURNS))
    a = ap.parse_args()
    if a.what == "dry":
        return dry([a.turn] if a.turn else list(TURNS))
    if a.what == "analyse":
        return analyse()
    if a.turn is None:
        ap.error("run needs --turn")
    X = load_x()
    folder = X.HERE / "out" / TURNS[a.turn][2]
    (folder / "control" / "summary.json").unlink(missing_ok=True)     # only this test's own output of an earlier, unfinished try
    for v in TURNS[a.turn][3]:
        (folder / v / "summary.json").unlink(missing_ok=True)
    rc = X.run(argparse.Namespace(variant=a.turn, code=str(CODE), records=str(X.PR2_RESULTS / "PR2"), manifest=str(X.PR2_RESULTS / "MANIFEST.json"), out=str(X.HERE / "out"),
                                    min_free_gb=5.0))
    return outcome(rc, folder)


if __name__ == "__main__":
    sys.exit(main())
