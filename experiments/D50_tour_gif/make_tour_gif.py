"""G4 tour GIFs (UNSCORED; rendering only): re-simulate one passing PR2 pilot tour (c1 hold) and film it.

Three stages, in two Python environments so that nothing is installed into the pinned project venv:

  1. record  (project venv, MuJoCo): runs `seq_tour.run(seed, hold, plan)` unchanged (default tour settings, magnets
     on). `trials.configure` switches the visual-only stickers and room off; the recorder switches them back on after
     it (no mass, no collision; P-112 found identical final qpos with and without). The capture wraps `mujoco.mj_step` (the call that
     `cube_physics/rig.py` makes) with a function that calls the original and then copies `d.qpos` every CAPTURE_S of
     simulated time; the current tour phase is read from the `handoff.Handoff` instance. Nothing is written to the
     simulation, so the physics is the same loop. After the run the magnets are uninstalled; poses, phase labels and
     the tour's own summary go to OUT (default /tmp/rubiknetic_tour_gif), the full tour record to OUT/record.
  2. frames  (project venv, MuJoCo, EGL): renders the saved poses offscreen (no simulation step) to PPM files:
     "wide" = the whole tour, one frame per WIDE_EVERY_S of simulated time; "close" = one handoff and one layer
     turn, one frame per CLOSE_EVERY_S.
  3. encode  (any Python with Pillow; no MuJoCo/numpy): captions, adaptive palette, GIFs into docs/media/.

Tour (changed 2026-12-20 for the c1-only round 3, P-208): PR2 s28158, c1 hold, the passing PR2 c1 tour with the most
handoffs and carries within 30 operations (30 ops: 18 handoffs, 6 carries, 6 turns; committed record
experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28158.json in the main tree, read-only). PR2 has ended (run state
COMPLETE, D36 pr2_pilot_final.md), so filming a completed PR2 tour touches no pending trial; the re-run is a new
simulation (it writes nothing under pilot_r2/) and is not a PR2 record. Refused: the unrun compile draws and later
fresh seeds 28161-28199 (round-3 seeds 28163-28172 among them) and every scored seed. The tour must pass for the GIF
to be published (checked in `encode`: state_matches_expected, no safe_stop, and the PR2 record's moves).

Usage (WSL, repository root; run `record` only when no other MuJoCo job is running):
  MUJOCO_GL=egl ~/.venvs/rubiknetic/bin/python -B experiments/D50_tour_gif/make_tour_gif.py record   # ~2.5-3.5 h
  MUJOCO_GL=egl ~/.venvs/rubiknetic/bin/python -B experiments/D50_tour_gif/make_tour_gif.py frames   # ~15-25 min
  ~/.venvs/drake/bin/python -B experiments/D50_tour_gif/make_tour_gif.py encode                      # Pillow only
  Quick check of the capture (start sequence and the first handoff only, a few minutes):
  MUJOCO_GL=egl ~/.venvs/rubiknetic/bin/python -B experiments/D50_tour_gif/make_tour_gif.py record --stop-after 1 \
      --out /tmp/rubiknetic_tour_gif_test
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OUT = Path(os.environ.get("RUBIKNETIC_TOUR_GIF_TMP", "/tmp/rubiknetic_tour_gif"))
SEED, HOLD = 28158, "c1"         # PR2 c1 tour that passed (6 moves, 30 ops, 18 handoffs, 6 carries; P-208 c1 scope)
PLAN = REPO / "experiments" / "D28_g4_planner" / "results" / "compiled" / "pilot_r2" / "seq_528158.json"
PLAN_SHA256 = "541c24c6f8b076482c90c3f6a80379e16b07157dd5fbf1c020f461b029f771a0"   # = PR2 record plan_sha256
EXPECTED_MOVES = "R' L D2 L' U R'"   # PR2 record s28158 `moves` (a string, as seq_tour.run returns it)
CAPTURE_S = 0.07                 # pose copy every 0.07 s of simulated time
WIDE_EVERY_S = 1.12              # wide: one frame per 1.12 s simulated, shown 70 ms -> 16x speed
CLOSE_EVERY_S = 0.14             # close-up: one frame per 0.14 s simulated, shown 70 ms -> 2x speed
FRAME_MS = 70
W, H = 480, 360
WC, HC = 400, 300
WIDE_CAM = {"lookat": (0.5, 0.0, 0.36), "distance": 1.35, "azimuth": 100.0, "elevation": -22.0}
CLOSE_CAM = {"lookat": (0.5, 0.0, 0.32), "distance": 0.34, "azimuth": 130.0, "elevation": -32.0}
BLOCKED_SEEDS = range(28161, 28200)   # unrun PR2 compile draws and later fresh seeds (round 3: 28163-28172)


def label(phase: str, turn_move: str | None) -> str:
    """Plain caption for a tour phase (seq_tour/handoff phase names)."""
    p = phase.split("_")[0]
    if phase.startswith("TURN"):
        return f"Arm B turns a layer by finger contact ({turn_move})" if turn_move else "Arm B turns a layer"
    if p in ("TP", "TA"):
        return f"Arm B approaches the layer to turn ({turn_move})" if turn_move else "Arm B approaches the layer"
    if p == "TR":
        return "Arm B releases the layer and retreats"
    if p in ("C1", "C2", "C3"):
        return "Carry: the cube is re-oriented between grasps"
    if p in ("H1", "H2", "H3", "H4", "H5", "H6", "H0", "HOLD"):
        return "Handoff: arm A passes the cube to arm B"
    if p in ("R1", "R2", "R3", "R4", "R5", "R6", "BACK"):
        return "Handoff back: arm B returns the cube to arm A"
    if p == "pre":
        return "Start: the cube settles; arm A takes it"
    return "Arms reposition for the next step"


def plan_check() -> None:
    """The plan file is the one PR2 ran (SHA-256 of the committed PR2 record); no MuJoCo needed."""
    import hashlib
    assert SEED not in BLOCKED_SEEDS, SEED
    assert PLAN.is_file(), f"plan missing: {PLAN} (committed in the main tree; check out a branch that has it)"
    got = hashlib.sha256(PLAN.read_bytes()).hexdigest()
    assert got == PLAN_SHA256, (str(PLAN), got)


def record(stop_after: int, out: Path) -> None:
    plan_check()
    import mujoco
    import numpy as np
    sys.path.insert(0, str(REPO / "experiments" / "D28_g4_planner"))
    import seq_tour as ST
    HO = ST.HO

    st = {"h": None}
    caps = {}                                          # per MjData: the tour's data is the one stepped most
    orig_step = mujoco.mj_step
    orig_init = HO.Handoff.__init__

    def init_capture(self, *a, **k):
        orig_init(self, *a, **k)
        st["h"] = self

    def step_capture(m, d, *a, **k):
        orig_step(m, d, *a, **k)                       # the simulation step itself, unchanged
        c = caps.setdefault(id(d), {"m": m, "d": d, "q": [], "t": [], "ph": [], "next_t": 0.0, "steps": 0})
        c["steps"] += 1
        if d.time >= c["next_t"] - 1e-9:
            c["next_t"] = d.time + CAPTURE_S
            c["q"].append(d.qpos.copy())
            c["t"].append(float(d.time))
            h = st["h"]
            c["ph"].append((getattr(h, "phase", None) or "pre") if h is not None else "pre")

    orig_conf = ST.TR.configure

    def conf_visual(*a, **k):                          # trials.configure switches the visual-only stickers and
        orig_conf(*a, **k)                             # room off; switch them back on for the film (no mass, no
        ST.TR.TA.STICKERS = ST.TR.TA.ENV = True        # collision: identical final qpos with and without, P-112)

    ST.TR.configure = conf_visual
    HO.Handoff.__init__ = init_capture
    mujoco.mj_step = step_capture
    t = time.perf_counter()
    try:
        rec = ST.run(SEED, HOLD, str(PLAN), stop_after)
    finally:
        mujoco.mj_step = orig_step
        HO.Handoff.__init__ = orig_init
        ST.TR.configure = orig_conf
        ST.TR.MagnetSystem.uninstall()
    rec["wall_s"] = time.perf_counter() - t
    (out / "record").mkdir(parents=True, exist_ok=True)
    main_c = max(caps.values(), key=lambda c: c["steps"])
    others = [(c["steps"], c["m"].nq) for c in caps.values() if c is not main_c]
    poses, times, phases = main_c["q"], main_c["t"], main_c["ph"]
    mujoco.mj_saveModel(main_c["m"], str(out / "model.mjb"), None)   # the exact model that was stepped
    np.save(out / "qpos.npy", np.array(poses))
    turn_ops = [o.split(":", 1)[1] for o in rec.get("ops", []) if o.startswith("turn:")]
    (out / "labels.json").write_text(json.dumps({"t": times, "phase": phases, "turn_moves": turn_ops}))
    keys = ("ops_completed", "handoffs_completed", "safe_stop", "state_matches_expected", "harness_error", "wall_s")
    info = {"seed": SEED, "hold": HOLD, "plan": str(PLAN.relative_to(REPO)), "moves": rec.get("moves"),
            "stop_after": stop_after, "n_poses": len(poses), "sim_time_s": times[-1] if times else 0.0,
            "n_ops": len(rec.get("ops", [])), "other_stepped_data": others, **{k: rec.get(k) for k in keys}}
    (out / "tour_info.json").write_text(json.dumps(info, indent=1, default=float))
    try:                                               # the tour's own record files, after the poses are safe
        ST.write_outputs(out / "record", f"{SEED}_{HOLD}", rec, ST.split_arrays(rec))
    except Exception as e:  # noqa: BLE001
        print("record files not written:", type(e).__name__, e)
    print("RECORD_DONE", json.dumps(info, default=float)[:1500])


def frames(out: Path) -> None:
    import mujoco
    import numpy as np
    os.environ.setdefault("MUJOCO_GL", "egl")
    m = mujoco.MjModel.from_binary_path(str(out / "model.mjb"))   # saved by `record`: the model that was stepped
    qs = np.load(out / "qpos.npy")
    lab = json.loads((out / "labels.json").read_text())
    assert qs.shape[1] == m.nq, (qs.shape, m.nq)
    ts, ph = lab["t"], lab["phase"]
    # caption: k-th distinct TURN-family tag -> k-th turn move
    turn_of, tags = [], []
    for p in ph:
        tag = p.split("_", 1)[1] if p.split("_")[0] in ("TP", "TA", "TURN", "TR") and "_" in p else None
        if tag is not None and tag not in tags:
            tags.append(tag)
        mv = lab["turn_moves"][tags.index(tag)] if tag is not None and tags.index(tag) < len(lab["turn_moves"]) \
            else None
        turn_of.append(mv)
    wide_idx = [i for i in range(len(ts)) if i % max(1, round(WIDE_EVERY_S / CAPTURE_S)) == 0]
    # close-up: the first full handoff (H1..H6 of the first handoff) and the first TURN, 2x speed
    step = max(1, round(CLOSE_EVERY_S / CAPTURE_S))
    first_h = [i for i, p in enumerate(ph) if p.split("_")[0] in ("H1", "H2", "H3", "H4", "H5", "H6")]
    first_t = [i for i, p in enumerate(ph) if p.startswith("TURN")]

    def first_block(idx):
        if not idx:
            return []
        blk = [idx[0]]
        for i in idx[1:]:
            if i - blk[-1] > 3:
                break
            blk.append(i)
        return blk
    hb, tb = first_block(first_h), first_block(first_t)
    close_idx = (hb[::step] if hb else []) + (tb[::step] if tb else [])

    def render(sub, idx, w, h, cam_cfg):
        d = out / sub
        d.mkdir(parents=True, exist_ok=True)
        for f in d.glob("*.ppm"):
            f.unlink()
        m.vis.global_.offwidth, m.vis.global_.offheight = max(w, 640), max(h, 480)
        ren = mujoco.Renderer(m, h, w)
        dd = mujoco.MjData(m)
        cam = mujoco.MjvCamera()
        cam.type = mujoco.mjtCamera.mjCAMERA_FREE
        cam.lookat[:] = cam_cfg["lookat"]
        cam.distance, cam.azimuth, cam.elevation = cam_cfg["distance"], cam_cfg["azimuth"], cam_cfg["elevation"]
        labels = []
        for n, i in enumerate(idx):
            dd.qpos[:] = qs[i]
            mujoco.mj_forward(m, dd)
            ren.update_scene(dd, camera=cam)
            img = ren.render()
            with open(d / f"{n:04d}.ppm", "wb") as fh:
                fh.write(f"P6 {w} {h} 255\n".encode() + np.ascontiguousarray(img).tobytes())
            labels.append({"t": round(ts[i], 2), "label": label(ph[i], turn_of[i])})
        ren.close()
        (d / "labels.json").write_text(json.dumps(labels, indent=0))
        (d / "camera.json").write_text(json.dumps(cam_cfg))
        print(f"{sub}: {len(idx)} frames")

    render("wide", wide_idx, W, H, WIDE_CAM)
    if close_idx:
        render("close", close_idx, WC, HC, CLOSE_CAM)
    print(f"frames written to {out}")


def encode(out: Path) -> None:
    from PIL import Image, ImageDraw, ImageFont
    info = json.loads((out / "tour_info.json").read_text())
    ok = info.get("state_matches_expected") is True and not info.get("safe_stop") and not info.get("harness_error")
    full = info.get("stop_after", 10 ** 6) >= 10 ** 6
    if full and info.get("moves") != EXPECTED_MOVES:
        print(f"re-run moves {info.get('moves')} != PR2 record moves {EXPECTED_MOVES}")
        ok = False
    dest = HERE / "test_gifs" if not (ok and full) else REPO / "docs" / "media"
    if dest != REPO / "docs" / "media":
        print(f"tour not a full passing tour (ok={ok}, full={full}): GIFs go to {dest}, not docs/media")
    dest.mkdir(parents=True, exist_ok=True)

    def font(size):
        try:
            return ImageFont.load_default(size=size)
        except TypeError:
            return ImageFont.load_default()

    def caption(img, top, bottom, size):
        im = img.convert("RGB")
        dr = ImageDraw.Draw(im)
        f = font(size)
        for text, y in ((top, 4), (bottom, im.height - size - 8)):
            x0, y0, x1, y1 = dr.textbbox((6, y), text, font=f)
            dr.rectangle((x0 - 3, y0 - 2, x1 + 3, y1 + 2), fill=(255, 255, 255))
            dr.text((6, y), text, fill=(20, 20, 20), font=f)
        return im

    def build(sub, name, top, size, hold_start=3, hold_end=10):
        d = out / sub
        if not (d / "labels.json").exists():
            return
        labels = json.loads((d / "labels.json").read_text())
        fr = [caption(Image.open(d / f"{i:04d}.ppm"), top, f"t = {lab['t']:.1f} s   {lab['label']}", size)
              for i, lab in enumerate(labels)]
        fr = [fr[0]] * hold_start + fr + [fr[-1]] * hold_end
        pal = [f.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in fr]
        p = dest / name
        pal[0].save(p, save_all=True, append_images=pal[1:], duration=FRAME_MS, loop=0, optimize=True, disposal=1)
        print(f"{p}: {len(pal)} frames, {len(pal) * FRAME_MS / 1000:.1f} s, {p.stat().st_size / 1e6:.2f} MB")

    moves = info.get("moves") or ""                    # seq_tour.run gives a string ("R' L D2 L' U R'")
    moves = moves if isinstance(moves, str) else " ".join(moves)
    build("wide", "g4_tour_two_arms.gif",
          f"Rubiknetic (MuJoCo simulation): G4 pilot tour (unscored), moves {moves}, 16x speed", 12)
    build("close", "g4_handoff_and_turn_closeup.gif", "Handoff, then a layer turn (close-up, 2x speed)", 12)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("record", "frames", "encode"))
    ap.add_argument("--stop-after", type=int, default=10 ** 6, help="record: stop before handoff K+1 (test runs)")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    out = Path(a.out)
    if a.stage == "record":
        record(a.stop_after, out)
    elif a.stage == "frames":
        frames(out)
    else:
        encode(out)


if __name__ == "__main__":
    main()
