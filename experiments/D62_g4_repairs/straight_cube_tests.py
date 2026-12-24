"""D62 (UNSCORED; DIAGNOSTIC ONLY; prepared 2026-12-24, NOT RUN): does a half turn twist the cube less when the cube lies straight in arm A's grip?

Runs D51's prepared program ``x_t18_variants.py`` UNCHANGED (its git blob is checked), with two more turns and two counter-checks. Every edited run sets the cube's
state BY HAND. That is a counterfactual for diagnosis, never part of an evaluation or a scored path; D51's disclosure text goes into every output.

  python -B straight_cube_tests.py dry      [--turn K]        checks every input; MuJoCo is blocked; nothing is run or written
  python -B straight_cube_tests.py run      --turn K          ONE replay: up to the turn once, then the edited copies one after another, then the control
  python -B straight_cube_tests.py analyse                    reads what is there and applies C5_X4_READINGS_BEFORE_RUN.md

K:  t2 (PR2 s28156 t2), t4 (PR2 s28156 t4), t8 (PR2 s28152 t8): large twist and a clearly crooked cube.   small (PR2 s28152 t4): crooked cube, small twist, counter-check.
    reserve (PR2 s28156 t10): only if one of the three does not count.   x4 (PR2 s28151 t18): exactly as D51 prepared it.   This is NOT D51's C5 (s28154 t4), which is left out.

Copies made at the turn's start (``os.fork``, D51's way), 2.0 to 2.5 simulated seconds before arm B begins to grip:
  c5_sq / x4_sq   the cube set straight in arm A's grip (D51's edit)
  mirror          the same crookedness the other way round: the same kind of edit, twice as large, that does NOT straighten
  zero            the same edit with angle zero: the program's own effect
  x6_px           the cube moved by 1e-9 m (D51's X6 edit): how much does the value jump by itself?
  control         nothing changed; must repeat the record bit for bit
Beside D51's outputs every copy stores the pad forces since the edit (grip.npz; only copied from the trace the replay keeps anyway).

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

COPIES = ["c5_sq", "mirror", "zero", "x6_px"]
TURNS = {"t2": ("s28156", "t2", "D62_s28156_t2", COPIES), "t4": ("s28156", "t4", "D62_s28156_t4", COPIES), "t8": ("s28152", "t8", "D62_s28152_t8", COPIES),
         "small": ("s28152", "t4", "D62_s28152_t4", COPIES), "reserve": ("s28156", "t10", "D62_s28156_t10", COPIES), "x4": ("s28151", "t18", "X4", ["x4_sq"])}
LARGE = ("t2", "t4", "t8")
# fixed before any run, see C5_X4_READINGS_BEFORE_RUN.md; the limits of the readings A, B, C are in straight_cube_rule.py
JUMP, ZERO, STRAIGHT, GRIP_N, RISE = 0.3, 0.05, 0.2, 1.0, 0.5       # degrees, degrees, degrees, newtons, degrees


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
    """D51's ``squared_core`` with ``factor`` times the rotation: 2 makes the crookedness w into -w, 0 leaves it."""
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
    words = {"mirror": (2.0, "crookedness of the core in A's frame reversed (rigid rotation about the core origin)"), "zero": (0.0, "the same edit with angle zero")}

    def apply_edit(v, arm, R):
        if v not in words:
            return original(v, arm, R)
        factor, text = words[v]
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
            np.savez_compressed(out / X.State.role / "grip.npz", t_padforces_N=tr[tr[:, 0] > X.State.fork_t - 1.0][:, [0, 3, 4]], edit_t=X.State.fork_t)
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


def read_turn(X, key: str, folder: Path | None = None, record: dict | None = None) -> dict:
    """One turn: ``counts`` and the values, or the reason why it does not count."""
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
    pre, bits = S.get("prefix_bit_identity") or {}, S.get("bit_identity") or {}
    runs = {v: X.role_metrics(folder / v)[0] for v in copies if (folder / v / "summary.json").is_file()}
    everyone = {"control": control, **runs}
    out.update(record_deg=record["deg"], twist_deg={v: r.get("core_rot_deg") for v, r in everyone.items()}, crooked_before_the_turn_deg={v: r.get("r0_TA_end_norm_deg") for v, r in everyone.items()},
               pad_force_before_the_turn_N={v: grip(folder / v, record["t"]) for v in everyone})
    if not (pre.get("trace_identical") and pre.get("signals_identical") and bits.get("trace_identical") and bits.get("signals_identical") and not S["modules"].get("differs")
            and not control["exception"] and control.get("core_rot_deg") is not None and abs(control["core_rot_deg"] - record["deg"]) <= X.V1C_TOL_DEG):
        return {**out, "why": "the unchanged turn did not repeat the record"}
    for v in copies:
        r = runs.get(v)
        if r is None or r["exception"] or not r.get("Vm_ok") or r["violations_other_than_disclosed_edit"]:
            return {**out, "why": f"copy {v} is missing or broken"}
    sq = runs[copies[0]]
    if np.linalg.norm(sq["edit"].get("residual_after_edit_deg", [np.inf])) > X.E1_MAX_DEG or any((runs[v]["edit"] or {}).get("max_cubie_robot_penetration_after_mm", np.inf) >
                                                                                                 (X.E2_MAX_MM if key == "x4" else X_PRESS) for v in copies if v != "x6_px"):
        return {**out, "why": "the edit itself failed"}
    if sq["r0_TA_end_norm_deg"] > (X.E3_MAX_DEG if key == "x4" else STRAIGHT):
        return {**out, "why": "the grip turned the straight cube again before the turn"}
    if key == "x4":
        return {**out, "counts": True}
    if runs["mirror"]["r0_TA_end_norm_deg"] < 0.5 * control["r0_TA_end_norm_deg"]:
        return {**out, "why": "the mirrored cube did not stay crooked"}
    own = control["core_rot_deg"]
    if abs(runs["zero"]["core_rot_deg"] - own) > ZERO:
        return {**out, "why": "the edit with angle zero changes the value: the test measures the edit"}
    if abs(runs["x6_px"]["core_rot_deg"] - own) > JUMP:
        return {**out, "why": "the value jumps by itself"}
    f = out["pad_force_before_the_turn_N"]
    if any(f[v] is None or f["control"] is None or abs(f[v] - f["control"]) > GRIP_N for v in ("c5_sq", "mirror")):
        return {**out, "why": "the edit changed arm A's grip force: the test measures the edit"}
    return {**out, "counts": True}


def together(rows: dict, rule) -> str:
    """The reading over the three large turns; ``reserve`` stands in for at most one that does not count."""
    good = [k for k in LARGE if rows[k]["counts"]]
    if len(good) == 2 and rows["reserve"]["counts"]:
        good.append("reserve")
    if len(good) < 3:
        return "undecided: fewer than three turns count" + ("; run the reserve turn" if len(good) == 2 and rows["reserve"].get("why") == "not run" and all(rows[k].get("why") != "not run" for k in LARGE) else "")
    value = rule(*(float(np.mean([rows[k]["twist_deg"][v] for k in good])) for v in ("c5_sq", "mirror")))
    s = rows["small"]
    if not s["counts"]:
        return f"{value}, without the counter-check ({s.get('why')})"
    if value == "A" and s["twist_deg"]["c5_sq"] - s["twist_deg"]["control"] > RISE:
        return "C: large turns fall, but the small one rises: straightening mixes the values"
    return value


def analyse() -> int:
    X = load_x()
    sys.modules["mujoco"] = None
    from straight_cube_rule import reading
    rows = {k: read_turn(X, k) for k in TURNS}
    print(json.dumps({"DIAGNOSTIC_STATE_EDIT": True, "turns": rows, "together": together(rows, reading)}, indent=1, default=float))
    return 0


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
    return X.run(argparse.Namespace(variant=a.turn, code=str(CODE), records=str(X.PR2_RESULTS / "PR2"), manifest=str(X.PR2_RESULTS / "MANIFEST.json"), out=str(X.HERE / "out"),
                                    min_free_gb=5.0))


if __name__ == "__main__":
    sys.exit(main())
