"""D41 (UNSCORED, diagnostic): audit-only replay of one D10 pilot tour (experiments/E9_scored_g4/pilot_d10).

Re-runs one pilot trial exactly as the pilot's runner worker did and records extra audit data every simulation step
inside a window. Purpose: the replays proposed in experiments/D40_pilot_rca/a7d/REPORT.md ("Minimal falsifiable
checks" 2) and experiments/D40_pilot_rca/carry_s28149/REPORT.md (P3). Analysis: analyse.py.

How the pilot ran a trial (FACT, experiments/E9_scored_g4/run.py at e3fa63b): a spawned worker (one tour per process,
max_tasks_per_child=1) calls run_job -> SeqTourExecutor.reset_phase() -> SeqTourExecutor.run_tour(manifest_trial(j),
scored_seeds) -> seq_tour.scored_tour(seed, hold, plan_path=REPO/plan, fault, fault_op, scored_seeds). The pilot is a
smoke run, so scored_seeds is None (seed guard SEEDS_OK) and fault/fault_op are None. This script makes exactly that
call through the same SeqTourExecutor class (run.py imported as a module, nothing in it changed), in a fresh process.

Hooks (monkeypatches in this process only; no tracked file is modified):
  1. HO.Handoff.__init__ (experiments/D26_handoff_pilot/handoff.py) is wrapped: it runs the original __init__, then
     stores a reference to the new Handoff object (so the audit can read h.phase, h.mon, h.trace). Nothing else.
  2. TA.TwoArm.ctrl_step (experiments/D18_two_arm_m7/two_arm.py), the one function through which every control step
     of the tour reaches the simulator (TwoArm.step, Handoff.step and the setup all call it), is replaced by
         for _ in range(n): before(self); ORIGINAL(self, 1); after(self)
     ORIGINAL(self, n) is itself `for _ in range(n): <body>`, so the n = 1 loop runs the same body the same number of
     times in the same order.
     before(): reads d.time and h.phase; raises StopReplay (a BaseException, so no `except Exception` in the
       controller can swallow it) when the stop condition holds, i.e. BEFORE a step is taken: every step that runs
       is complete, and its Handoff bookkeeping (trace, monitor sample) is complete.
     after(): inside the window, reads mjData / mjModel fields (qpos, ctrl, actuator_force, sensordata, xpos, xmat,
       geom_xpos, geom_xmat, site_xmat, contact, and mj_contactForce, which reads efc_force into the script's own
       6-vector) and the Handoff/monitor attributes (phase, tare, calibration). It never writes mjData, ctrl, the model,
       any controller or monitor attribute, never calls mj_forward / mj_kinematics / any other function that
       recomputes mjData, and draws no random number (the tour's RNGs are numpy Generators owned by the monitor, arm
       and start draw; the audit touches none). Hence the trajectory cannot change; the bit-identity check below tests
       it against the pilot's own record.
Timing convention (as the pilot's trace): after mj_step, d.time and qpos/qvel are the integrated (new) state, while
xpos/xmat/contacts/efc forces/sensordata are those computed during the step from the pre-integration state.

Bit-identity check: the Handoff trace (every 10th Handoff step, 28 float64 columns) and the monitor's signal arrays
(200 Hz, with the monitor's F/T noise) produced by the replay are compared BITWISE (float64 bit patterns) with the
pilot's .trace.npz / .signals.npz over the replayed prefix; the first mismatch is printed.

Provenance checks done before the run: every .py module loaded from the repository is compared (git blob SHA-1 of the
working-tree bytes) with the pilot commit e3fa63b (table py_blobs_e3fa63b.tsv, written from `git ls-tree -r e3fa63b`);
the plan and every hashed artifact of the pilot manifest are compared by SHA-256; mujoco/numpy/scipy/python versions
are compared with the manifest's environment.

Usage (WSL, repository root /mnt/c/dev/Rubiknetic):
  OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=/mnt/c/dev/Rubiknetic/src \
    /home/fwdev/.venvs/rubiknetic/bin/python -B -u experiments/D41_rca_replay/replay.py --preset R1
Presets: R1, R2, R2c, R3, smoke (see PRESETS); or --tid sNNNNN with --window-phase/--window-time and
--stop-phase-end/--stop-time. Output: experiments/D41_rca_replay/out/<tag>/{audit.npz, summary.json}.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PILOT = REPO / "experiments" / "E9_scored_g4" / "pilot_d10"
REC_DIR = PILOT / "run" / "results" / "D10"
MANIFEST = PILOT / "run" / "results" / "MANIFEST.json"
TRIALS = PILOT / "trials.json"
BLOBS = HERE / "py_blobs_e3fa63b.tsv"
PILOT_COMMIT = "e3fa63b"

PRESETS = {
    # A7d false-positive stops (D40 a7d REPORT, check 2)
    "R1": {"tid": "s28148", "window_phase": "H3_7", "stop_phase_end": "H4_7"},
    "R2": {"tid": "s28150", "window_phase": "H3_5", "stop_phase_end": "H4_5"},
    "R2c": {"tid": "s28147", "window_phase": "H3_5", "stop_phase_end": "H4_5"},   # contrast: clean A-from-above release
    # carry loss (D40 carry_s28149 REPORT, P3): window from the end of op 13 (a_receive) = start of C1_park#3
    "R3": {"tid": "s28149", "window_phase": "C1_park#3", "stop_phase_end": "C2_carry#3"},
    # smoke: s28150, window from H3_1 (t 15.01 s) to t = 18.0 s: B's close is done, both arms grip, A's release and
    # pad separation (t_sep 17.55 s, A7d ok in the pilot) are inside; H4_1 runs to 19.69 s in the pilot
    "smoke": {"tid": "s28150", "window_phase": "H3_1", "stop_time": 18.0},
}
PROGRESS_S = 1.0

TRACE_COLS = (["t", "phase_idx", "support", "tipA0_N", "tipA1_N", "tipB0_N", "tipB1_N",
               "coreInA_x_mm", "coreInA_y_mm", "coreInA_z_mm", "coreInB_x_mm", "coreInB_y_mm", "coreInB_z_mm",
               "core_z_mm", "ftB_world_x", "ftB_world_y", "ftB_world_z", "qgA", "qgB",
               "baseA_x_mm", "baseA_y_mm", "baseA_z_mm", "bodyB_x_mm", "bodyB_y_mm", "bodyB_z_mm",
               "core_x_mm", "core_y_mm", "core_z2_mm"])

# geom classes in the contact table
G_OTHER, G_ARM_A, G_ARM_B, G_CUBIE, G_PAD_A, G_PAD_B = 0, 1, 2, 3, 4, 5


class StopReplay(BaseException):
    """Raised by the audit hook before a step, when the stop condition holds."""


def _proper_axis_perms() -> np.ndarray:
    import itertools
    out = []
    for p in itertools.permutations(range(3)):
        for s in itertools.product((1, -1), repeat=3):
            M = np.zeros((3, 3))
            for i in range(3):
                M[i, p[i]] = s[i]
            if np.linalg.det(M) > 0:
                out.append(M)
    return np.array(out)                                  # (24, 3, 3)


PERMS = _proper_axis_perms()


def lattice_rotvec(Rrel: np.ndarray) -> np.ndarray:
    """Residual rotation (rotation vector, rad, in the gripper frame) of each Rrel (n,3,3) from its nearest
    axis-aligned orientation (as experiments/D40_pilot_rca/a7d/grip_rot.py, but the exact log map)."""
    E = np.einsum("nij,pkj->npik", Rrel, PERMS)          # Rrel @ M.T for every M
    tr = np.trace(E, axis1=2, axis2=3)
    best = np.argmax(tr, axis=1)                          # largest trace = smallest angle
    Eb = E[np.arange(len(Rrel)), best]
    ang = np.arccos(np.clip((np.trace(Eb, axis1=1, axis2=2) - 1) / 2, -1, 1))
    w = np.stack([Eb[:, 2, 1] - Eb[:, 1, 2], Eb[:, 0, 2] - Eb[:, 2, 0], Eb[:, 1, 0] - Eb[:, 0, 1]], axis=1) / 2
    s = np.sin(ang)
    scale = np.where(s > 1e-12, ang / np.where(s > 1e-12, s, 1.0), 1.0)
    return w * scale[:, None]


def git_blob_sha1(path: Path) -> str:
    b = path.read_bytes()
    return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()


def git_blob_sha1_lf(path: Path) -> str:
    b = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def peak_rss_mb() -> float | None:
    try:
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    except (ImportError, OSError):
        return None


def mem_available_gb() -> float | None:
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) / 1024 ** 2
    except OSError:
        pass
    return None


# ---- the audit recorder -------------------------------------------------------------------------------------------
class Audit:
    def __init__(self, window_phase, window_time, stop_phase_end, stop_time):
        self.window_phase, self.window_time = window_phase, window_time
        self.stop_phase_end, self.stop_time = stop_phase_end, stop_time
        self.h = None                       # the tour's Handoff object (captured by the __init__ hook)
        self.arm = None
        self.overrides: list[str] = []
        self.active = False
        self.seen_stop_phase = False
        self.stop_reason = None
        self.n_ctrl_steps = 0               # every hooked control step (incl. the setup before t0)
        self.rows: list[np.ndarray] = []
        self.contacts: list[np.ndarray] = []
        self.layers: list[np.ndarray] = []
        self.phase_names: list[str] = []
        self.cols: list[tuple[str, int]] = []
        self.ready = False
        self.f6 = np.zeros(6)               # the audit's own buffer for mj_contactForce
        self.t_window_wall = 0.0
        self.t_audit_wall = 0.0
        self.window_t0 = None
        self.window_steps = 0
        self.next_progress = 0.0
        self.wall0 = time.perf_counter()

    # ---- set-up (read-only lookups on the model) ----
    def setup(self, arm) -> None:
        import mujoco
        m, h = arm.m, self.h
        self.mj = mujoco
        self.m = m
        self.tipsA, self.tipsB = list(arm.tipsA), list(arm.tipsB)
        self.pads = self.tipsA + self.tipsB
        self.cub_geoms = np.array(arm.ro.geom_ids)
        self.cub_bodies = np.array(arm.ro.body_ids)
        self.pitch = float(arm.ro.pitch)
        cls = np.zeros(m.ngeom, dtype=np.int8)
        cls[np.asarray(arm.gA_all, int)] = G_ARM_A
        cls[np.asarray(arm.gB_all, int)] = G_ARM_B
        cls[self.cub_geoms] = G_CUBIE
        cls[self.tipsA] = G_PAD_A
        cls[self.tipsB] = G_PAD_B
        self.gcls = cls
        self.pad_index = {g: j for j, g in enumerate(self.pads)}
        self.padidx = np.full(m.ngeom, -1, dtype=int)
        self.padidx[self.pads] = np.arange(4)
        self.cub_set = set(int(g) for g in self.cub_geoms)
        self.adr_tau = int(m.sensor_adr[m.sensor("B_ft_torque").id])
        if hasattr(m, "geom_aabb"):
            aabb = np.array(m.geom_aabb).reshape(m.ngeom, 6)
            self.aabb_c, self.aabb_h = aabb[:, :3].copy(), aabb[:, 3:].copy()
        else:                                                 # boxes only
            self.aabb_c, self.aabb_h = np.zeros((m.ngeom, 3)), np.array(m.geom_size).copy()
        bodies = [int(arm.core)] + [int(b) for b in self.cub_bodies]
        self.cube_mass = float(sum(m.body_mass[b] for b in bodies))
        self.gravity = [float(x) for x in m.opt.gravity]
        self.geom_names = [m.geom(i).name for i in range(m.ngeom)]
        self.geom_body = [int(m.geom_bodyid[i]) for i in range(m.ngeom)]
        self.body_names = [m.body(i).name for i in range(m.nbody)]
        self.cal = dict(h.mon.cal)
        c = []
        c += [("t", 1), ("ctrl_step", 1), ("h_k", 1), ("phase", 1)]
        c += [("qA", 7), ("ctrlA", 7), ("actfA", 7), ("qB", 7), ("ctrlB", 7), ("actfB", 7)]
        c += [("qgA", 1), ("ctrl_gA", 1), ("actf_gA", 1), ("qgB", 1), ("ctrl_gB", 1), ("actf_gB", 1)]
        c += [("apA_mm", 1), ("apB_mm", 1), ("padA_z", 1)]
        c += [("baseA_p", 3), ("baseA_R", 9), ("bodyB_p", 3), ("bodyB_R", 9), ("core_p", 3), ("core_R", 9)]
        c += [("pB_target", 3)]
        c += [("padpos_A0", 3), ("padpos_A1", 3), ("padpos_B0", 3), ("padpos_B1", 3)]
        for nm in ("A0", "A1", "B0", "B1"):          # per pad, summed over its pad-cubie contacts; forces ON the cube
            c += [(f"pad{nm}_n", 1), (f"pad{nm}_fn", 1), (f"pad{nm}_F", 3), (f"pad{nm}_Ft", 3), (f"pad{nm}_mindist", 1)]
        c += [("ftB_raw_f", 3), ("ftB_raw_tau", 3), ("ftB_world_f", 3), ("ftB_tared_z", 1), ("tare", 3)]
        c += [("core_rotvec_A", 3), ("core_rotvec_B", 3)]
        c += [("layer_yawA_deg", 3), ("layer_n", 3)]                  # layers -1, 0, +1 along A's approach axis
        c += [("layer_width_padaxis_mm", 3), ("layer_width_cubeaxis_mm", 3), ("padA_gap_mm", 1)]
        self.cols = c
        self.ready = True

    def col_slices(self) -> dict:
        out, i = {}, 0
        for nm, w in self.cols:
            out[nm] = [i, i + w]
            i += w
        return out

    # ---- per-step hooks ----
    def before(self, arm) -> None:
        h = self.h
        ph = h.phase if h is not None else "pre"
        t = float(arm.d.time)
        if t >= self.next_progress:                  # progress line (stdout only), every PROGRESS_S of sim time
            self.next_progress = (int(t / PROGRESS_S) + 1) * PROGRESS_S
            print(f"  t={t:7.2f} s  phase {ph:<12s} wall {time.perf_counter() - self.wall0:7.1f} s  audit rows "
                  f"{len(self.rows)}  audit {self.t_audit_wall:6.1f} s", flush=True)
        if self.stop_phase_end is not None:
            if ph == self.stop_phase_end:
                self.seen_stop_phase = True
            elif self.seen_stop_phase:
                self.stop_reason = f"end of phase {self.stop_phase_end}: next phase {ph!r} at t={t:.4f}"
                raise StopReplay(self.stop_reason)
        if self.stop_time is not None and t >= self.stop_time - 1e-12:
            self.stop_reason = f"stop time {self.stop_time} reached (t={t:.4f}, phase {ph!r})"
            raise StopReplay(self.stop_reason)
        if not self.active and h is not None and h.mon is not None:
            if (self.window_phase is not None and ph == self.window_phase) or \
                    (self.window_time is not None and t >= self.window_time):
                self.active = True
                self.window_t0 = t
                self._w0 = time.perf_counter()

    def after(self, arm) -> None:
        self.n_ctrl_steps += 1
        if not self.active:
            return
        w = time.perf_counter()
        if not self.ready:
            self.setup(arm)
        self.record(arm)
        self.window_steps += 1
        self.t_audit_wall += time.perf_counter() - w

    def record(self, arm) -> None:
        m, d, h, mj = self.m, arm.d, self.h, self.mj
        ph = h.phase
        if not self.phase_names or self.phase_names[-1] != ph:
            if ph not in self.phase_names:
                self.phase_names.append(ph)
        pidx = self.phase_names.index(ph)
        aA, aB = list(arm.aA), list(arm.aB)
        RA = d.xmat[arm.baseA].reshape(3, 3)
        RB = d.xmat[arm.bodyB].reshape(3, 3)
        Rc = d.xmat[arm.core].reshape(3, 3)
        pc = d.xpos[arm.core]
        cal = self.cal

        def ap(qadr):
            th = float(d.qpos[qadr])
            return 1e3 * (cal["calib_width_m"] + (th - cal["theta_at_calib_width_rad"]) * cal["d_opening_d_theta_m_per_rad"])

        # contacts: robot-involved (except same-arm) and cubie-vs-non-cubie; cubie-cubie excluded
        n = int(d.ncon)
        pad_n = np.zeros(4)
        pad_fn = np.zeros(4)
        pad_F = np.zeros((4, 3))
        pad_Ft = np.zeros((4, 3))
        pad_md = np.full(4, np.nan)
        if n:
            g1 = np.array(d.contact.geom1[:n])
            g2 = np.array(d.contact.geom2[:n])
            c1, c2 = self.gcls[g1], self.gcls[g2]
            side1 = np.where(np.isin(c1, (G_ARM_A, G_PAD_A)), 1, np.where(np.isin(c1, (G_ARM_B, G_PAD_B)), 2, 0))
            side2 = np.where(np.isin(c2, (G_ARM_A, G_PAD_A)), 1, np.where(np.isin(c2, (G_ARM_B, G_PAD_B)), 2, 0))
            robot = ((side1 > 0) | (side2 > 0)) & ~((side1 > 0) & (side1 == side2))
            cube_ext = (c1 == G_CUBIE) ^ (c2 == G_CUBIE)
            sel = np.flatnonzero(robot | cube_ext)
            t = float(d.time)
            k = int(sel.size)
            if k:
                frames = np.array(d.contact.frame[:n])[sel].reshape(-1, 3, 3)
                dists = np.array(d.contact.dist[:n])[sel]
                poss = np.array(d.contact.pos[:n])[sel]
                F6 = np.zeros((k, 6))
                for q, i in enumerate(sel):               # reads efc_force into the audit's own array
                    mj.mj_contactForce(m, d, int(i), F6[q])
                f_on_g2 = np.einsum("qji,qj->qi", frames, F6[:, :3])   # world force on geom2 (normal geom1 -> geom2)
                fn = F6[:, 0]
                ft = np.hypot(F6[:, 1], F6[:, 2])
                a, b = g1[sel], g2[sel]
                self.contacts.append(np.column_stack([np.full(k, self.window_steps, float), np.full(k, t), a, b,
                                                      dists, fn, ft, f_on_g2, poss]))
                # pad aggregates: force ON the cube
                pa, pb = self.padidx[a], self.padidx[b]
                ca, cb = self.gcls[a] == G_CUBIE, self.gcls[b] == G_CUBIE
                m1 = (pa >= 0) & cb                             # pad is geom1: cube (geom2) gets +f
                m2 = (pb >= 0) & ca                             # pad is geom2: cube (geom1) gets -f
                j = np.where(m1, pa, pb)
                sg = np.where(m1, 1.0, -1.0)
                keep = m1 | m2
                if keep.any():
                    j, sg = j[keep], sg[keep]
                    F = f_on_g2[keep] * sg[:, None]
                    nvec = frames[keep, 0, :] * (fn[keep] * sg)[:, None]
                    np.add.at(pad_n, j, 1.0)
                    np.add.at(pad_fn, j, fn[keep])
                    np.add.at(pad_F, j, F)
                    np.add.at(pad_Ft, j, F - nvec)
                    for jj in np.unique(j):
                        pad_md[jj] = float(dists[keep][j == jj].min())
        # B wrist F/T (noise-free sensor; tare = the monitor's own (noisy) H0 tare, read only)
        fraw = np.array(d.sensordata[h.ft_adr:h.ft_adr + 3])
        traw = np.array(d.sensordata[self.adr_tau:self.adr_tau + 3])
        Rs = d.site_xmat[h.ft_site].reshape(3, 3)
        fw = Rs @ fraw
        tare = np.array(h.mon.tare) if h.mon.tare is not None else np.full(3, np.nan)
        # cube orientation vs A's and B's gripper frames, per layer along A's approach axis (gripper z)
        Rcub = d.xmat[self.cub_bodies].reshape(-1, 3, 3)
        rvA = lattice_rotvec(np.einsum("ji,njk->nik", RA, np.concatenate([Rc[None], Rcub])))
        rvB = lattice_rotvec((RB.T @ Rc)[None])[0]
        zA, yA = RA[:, 2], RA[:, 1]
        gpos = d.geom_xpos[self.cub_geoms]
        layer = np.clip(np.rint(((gpos - pc) @ zA) / self.pitch), -1, 1).astype(int)
        yaw = np.full(3, np.nan)
        nl = np.zeros(3)
        wpad = np.full(3, np.nan)
        wcub = np.full(3, np.nan)
        GR = d.geom_xmat[self.cub_geoms].reshape(-1, 3, 3)
        cen = gpos + np.einsum("nij,nj->ni", GR, self.aabb_c[self.cub_geoms])
        hh = self.aabb_h[self.cub_geoms]
        jc = int(np.argmax(np.abs(Rc.T @ yA)))
        uc = Rc[:, jc] * np.sign(Rc[:, jc] @ yA)
        for u, out in ((yA, wpad), (uc, wcub)):
            e = (np.abs(np.einsum("nij,i->nj", GR, u)) * hh).sum(axis=1)   # half-extent along u
            s = cen @ u
            for li in (-1, 0, 1):
                mk = layer == li
                if mk.any():
                    out[li + 1] = float(((s[mk] + e[mk]).max() - (s[mk] - e[mk]).min()) * 1e3)
        for li in (-1, 0, 1):
            mk = layer == li
            nl[li + 1] = int(mk.sum())
            if mk.any():
                yaw[li + 1] = float(np.degrees(np.mean(rvA[1:][mk, 2])))
        # A pad gap along A's pad axis (pad geoms' extents)
        ivs = []
        for g in self.tipsA:
            Rg = d.geom_xmat[g].reshape(3, 3)
            cg = d.geom_xpos[g] + Rg @ self.aabb_c[g]
            eg = float(np.abs(Rg.T @ yA) @ self.aabb_h[g])
            ivs.append((cg @ yA - eg, cg @ yA + eg))
        gap = (max(ivs[0][0], ivs[1][0]) - min(ivs[0][1], ivs[1][1])) * 1e3
        row = [float(d.time), self.n_ctrl_steps, h.k, pidx,
               *d.qpos[arm.qA], *d.ctrl[aA], *d.actuator_force[aA],
               *d.qpos[arm.qB], *d.ctrl[aB], *d.actuator_force[aB],
               float(d.qpos[h.qgA]), float(d.ctrl[arm.gA]), float(d.actuator_force[arm.gA]),
               float(d.qpos[h.qgB]), float(d.ctrl[arm.gB]), float(d.actuator_force[arm.gB]),
               ap(h.qgA), ap(h.qgB), float(abs(RA[2, 1])),
               *d.xpos[arm.baseA], *RA.ravel(), *d.xpos[arm.bodyB], *RB.ravel(), *pc, *Rc.ravel(),
               *np.asarray(arm.p_d, float),
               *d.geom_xpos[self.tipsA[0]], *d.geom_xpos[self.tipsA[1]],
               *d.geom_xpos[self.tipsB[0]], *d.geom_xpos[self.tipsB[1]]]
        for j in range(4):
            row += [pad_n[j], pad_fn[j], *pad_F[j], *pad_Ft[j], pad_md[j]]
        row += [*fraw, *traw, *fw, float(fw[2] - tare[2]), *tare]
        row += [*rvA[0], *rvB, *yaw, *nl, *wpad, *wcub, gap]
        self.rows.append(np.array(row, dtype=np.float64))
        self.layers.append(layer.astype(np.int8))


AUD: Audit | None = None


def install_hooks(st) -> dict:
    """Monkeypatches (this process only). Returns the originals (for the report)."""
    HO, TA = st.HO, st.TA
    orig_init = HO.Handoff.__init__
    orig_cs = TA.TwoArm.ctrl_step

    def handoff_init_capture(self, arm, *a, **k):
        orig_init(self, arm, *a, **k)
        AUD.h, AUD.arm = self, arm                         # references only
        assert isinstance(arm, TA.TwoArm), type(arm)
        # a subclass override of ctrl_step must reach TwoArm.ctrl_step one step at a time (G3's RCAArm does:
        # `for _ in range(n): super().ctrl_step(1); <its own sampling>`); the step count is checked at the end
        # (hooked steps == AuditedSim steps)
        import inspect
        for c in type(arm).__mro__:
            if c is not TA.TwoArm and "ctrl_step" in vars(c):
                src = inspect.getsource(vars(c)["ctrl_step"])
                assert "super().ctrl_step(1)" in src, f"{c.__name__}.ctrl_step does not call super().ctrl_step(1)"
                AUD.overrides.append(f"{c.__module__}.{c.__name__}.ctrl_step (calls super().ctrl_step(1))")

    def ctrl_step_audit(self, n: int = 1) -> None:
        for _ in range(n):
            AUD.before(self)
            orig_cs(self, 1)
            AUD.after(self)

    HO.Handoff.__init__ = handoff_init_capture
    TA.TwoArm.ctrl_step = ctrl_step_audit
    return {"Handoff.__init__": f"{HO.__file__}", "TwoArm.ctrl_step": f"{TA.__file__}"}


# ---- provenance -----------------------------------------------------------------------------------------------------
def module_check() -> dict:
    """Every loaded module file under the repository vs the pilot commit's blob (git blob SHA-1 of the bytes)."""
    blobs = {}
    for line in BLOBS.read_text().splitlines():
        sha, path = line.split("\t", 1)
        blobs[path] = sha
    same, same_eol, diff, untracked = [], [], [], []
    for mod in list(sys.modules.values()):
        f = getattr(mod, "__file__", None)
        if not f:
            continue
        p = Path(f).resolve()
        try:
            rel = p.relative_to(REPO).as_posix()
        except ValueError:
            continue
        if rel.startswith("experiments/D41_rca_replay/"):
            continue
        if rel not in blobs:
            untracked.append(rel)
        elif git_blob_sha1(p) == blobs[rel]:
            same.append(rel)
        elif git_blob_sha1_lf(p) == blobs[rel]:   # checked out with CRLF (index LF, eol=lf, autocrlf): same source
            same_eol.append(rel)
        else:
            diff.append(rel)
    return {"identical_to_pilot_commit": sorted(set(same)), "identical_after_crlf_to_lf": sorted(set(same_eol)),
            "differs": sorted(set(diff)), "not_in_pilot_commit": sorted(set(untracked))}


def artifact_check(plan_rel: str) -> dict:
    man = json.loads(MANIFEST.read_text())
    bad = [a for a, h in man["artifacts"].items() if sha256(REPO / a) != h]
    env = man["environment"]
    import platform
    import mujoco
    import scipy
    cur = {"mujoco": mujoco.__version__, "numpy": np.__version__, "scipy": scipy.__version__,
           "python": platform.python_version()}
    return {"artifacts_checked": len(man["artifacts"]), "artifacts_differ": bad,
            "plan_in_manifest": plan_rel in man["artifacts"],
            "env_pilot": {k: env.get(k) for k in cur}, "env_now": cur,
            "env_differs": [k for k in cur if str(env.get(k)) != cur[k]], "manifest_commit": man["commit"]}


# ---- bit-identity ---------------------------------------------------------------------------------------------------
def bits(a: np.ndarray) -> np.ndarray:
    a = np.ascontiguousarray(a, dtype=np.float64)
    return a.view(np.uint64)


def compare(h, phases_now: list, tid: str) -> dict:
    z = np.load(REC_DIR / f"{tid}.trace.npz")
    ref, ref_ph = z["tr"], [str(x) for x in z["phases"]]
    mine = np.array(h.trace, dtype=np.float64)
    out = {"precision": "bitwise (float64 bit patterns)", "trace_rows_replayed": int(len(mine)),
           "trace_rows_recorded": int(len(ref))}
    out["phase_names_match"] = phases_now == ref_ph[:len(phases_now)]
    first = None
    if len(mine) > len(ref):
        first = {"what": "trace", "row": int(len(ref)), "reason": "replay has more trace rows than the record"}
    elif len(mine):
        neq = bits(mine) != bits(ref[:len(mine)])
        bad = np.flatnonzero(neq.any(axis=1))
        if bad.size:
            r = int(bad[0])
            cols = np.flatnonzero(neq[r])
            first = {"what": "trace", "row": r, "t_replay": float(mine[r, 0]), "t_record": float(ref[r, 0]),
                     "columns": [TRACE_COLS[c] for c in cols],
                     "replay": [float(mine[r, c]) for c in cols], "record": [float(ref[r, c]) for c in cols]}
        out["trace_last_t"] = float(mine[-1, 0])
    out["trace_identical"] = first is None and len(mine) > 0
    # signals (monitor samples, with its noise draws)
    zs = np.load(REC_DIR / f"{tid}.signals.npz")
    sig = h.mon.export()
    n_keys, n_vals, sfirst = 0, 0, None
    for key, v in sig.items():
        v = np.asarray(v)
        if key not in zs.files:
            sfirst = sfirst or {"what": "signals", "key": key, "reason": "key not in the record"}
            continue
        r = np.asarray(zs[key])
        if key == "tare":
            ok = v.shape == r.shape and bool((bits(v) == bits(r)).all())
        else:
            ok = len(v) <= len(r) and bool((bits(v) == bits(r[:len(v)])).all())
        n_keys += 1
        n_vals += int(v.size)
        if not ok and sfirst is None:
            if key != "tare" and len(v) <= len(r):
                ne = (bits(v) != bits(r[:len(v)])).reshape(len(v), -1).any(axis=1)
                i = int(np.flatnonzero(ne)[0])
                sfirst = {"what": "signals", "key": key, "sample": i, "replay": np.asarray(v[i]).tolist(),
                          "record": np.asarray(r[i]).tolist()}
            else:
                sfirst = {"what": "signals", "key": key, "replay_shape": list(v.shape), "record_shape": list(r.shape)}
    out.update({"signal_keys_compared": n_keys, "signal_values_compared": n_vals,
                "signals_identical": sfirst is None and n_keys > 0, "first_mismatch": first or sfirst})
    return out


# ---- main -----------------------------------------------------------------------------------------------------------
def main(argv=None) -> int:
    global AUD
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--preset", choices=sorted(PRESETS))
    ap.add_argument("--tid")
    ap.add_argument("--window-phase")
    ap.add_argument("--window-time", type=float)
    ap.add_argument("--stop-phase-end", help="stop before the first step after this phase has ended")
    ap.add_argument("--stop-time", type=float, help="stop before the first step at sim time >= this (s)")
    ap.add_argument("--tag", help="output folder name (default: preset or tid)")
    ap.add_argument("--out", default=str(HERE / "out"))
    ap.add_argument("--min-free-gb", type=float, default=2.0)
    a = ap.parse_args(argv)
    cfg = dict(PRESETS[a.preset]) if a.preset else {}
    for k in ("tid", "window_phase", "window_time", "stop_phase_end", "stop_time"):
        v = getattr(a, k)
        if v is not None:
            cfg[k] = v
    if "tid" not in cfg or ("stop_phase_end" not in cfg and "stop_time" not in cfg):
        ap.error("need --preset, or --tid with --stop-phase-end/--stop-time")
    if cfg.get("window_phase") is None and cfg.get("window_time") is None:
        ap.error("need a window start (--window-phase or --window-time)")
    tag = a.tag or a.preset or cfg["tid"]
    out = Path(a.out) / tag
    free = mem_available_gb()
    if free is not None and free < a.min_free_gb:
        print(f"REFUSED: MemAvailable {free:.1f} GB < {a.min_free_gb} GB")
        return 2
    out.mkdir(parents=True, exist_ok=True)

    trials = {t["tid"]: t for t in json.loads(TRIALS.read_text())["trials"]}
    t = trials[cfg["tid"]]
    rec_ref = json.loads((REC_DIR / f"{cfg['tid']}.json").read_text())
    trial = {k: t[k] for k in ("exp", "tid", "seed", "hold", "sequence", "plan", "fault", "fault_op", "scored",
                               "draw_seed", "r")}                  # run.py manifest_trial: TRIAL_FIELDS + plan_sha256
    trial["plan_sha256"] = rec_ref["plan_sha256"]
    assert trial["fault"] is None and trial["fault_op"] is None and not trial["scored"], trial
    assert sha256(REPO / trial["plan"]) == rec_ref["plan_sha256"], "plan differs from the pilot's"
    print(f"D41 replay {tag}: {trial['tid']} seed {trial['seed']} hold {trial['hold']} plan {trial['plan']}")
    print(f"  window {cfg.get('window_phase') or cfg.get('window_time')}  stop "
          f"{'end of ' + cfg['stop_phase_end'] if cfg.get('stop_phase_end') else 't=' + str(cfg.get('stop_time'))}"
          f"  MemAvailable {free if free is None else round(free, 1)} GB", flush=True)

    # the pilot's runner adapter, unchanged (experiments/E9_scored_g4/run.py), imported as a module
    spec = importlib.util.spec_from_file_location("e9_run", REPO / "experiments" / "E9_scored_g4" / "run.py")
    e9 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(e9)
    EX = e9.SeqTourExecutor
    AUD = Audit(cfg.get("window_phase"), cfg.get("window_time"), cfg.get("stop_phase_end"), cfg.get("stop_time"))
    EX.reset_phase()                                  # imports seq_tour as the worker did (run_job's first call)
    st = EX._mod()
    hooks = install_hooks(st)
    prov = artifact_check(trial["plan"])
    import rubiknetic
    prov["rubiknetic_file"] = rubiknetic.__file__

    t0 = time.perf_counter()
    stop, exc = None, None
    try:
        EX.run_tour(trial, None)                      # = st.scored_tour(seed, hold, REPO/plan, None, None, None)
        stop = "tour ended before the stop condition"
    except StopReplay as e:
        stop = str(e)
    except Exception as e:  # noqa: BLE001
        import traceback
        exc = traceback.format_exc()
        stop = f"exception: {type(e).__name__}: {e}"
    finally:
        EX.teardown()
    wall = time.perf_counter() - t0
    h = AUD.h
    mods = module_check()
    res = {"tag": tag, "trial": trial, "config": cfg, "stop": stop, "exception": exc,
           "sim_time_end_s": float(h.d.time) if h is not None else None,
           "wall_s": wall, "wall_in_window_s": (time.perf_counter() - AUD._w0) if AUD.active else 0.0,
           "audit_hook_wall_s": AUD.t_audit_wall, "window_t0": AUD.window_t0, "window_steps": AUD.window_steps,
           "ctrl_steps_hooked": AUD.n_ctrl_steps, "peak_rss_mb": peak_rss_mb(), "mem_available_gb_start": free,
           "hooks": hooks, "ctrl_step_overrides": AUD.overrides,
           "audited_sim_steps": int(AUD.arm.sim.steps) if AUD.arm is not None else None,
           "every_sim_step_hooked": (AUD.arm is not None and int(AUD.arm.sim.steps) == AUD.n_ctrl_steps),
           # AuditedSim's own integrity check (raises on any write to qpos/qvel/ctrl/... outside mj_step)
           "audited_sim_violations": list(getattr(AUD.arm.sim, "violations", []) or []) if AUD.arm else None,
           "provenance": prov, "modules": {k: (v if k != "identical_to_pilot_commit" else len(v))
                                                           for k, v in mods.items()},
           "modules_identical_list": mods["identical_to_pilot_commit"]}
    if h is not None and h.mon is not None:
        res["bit_identity"] = compare(h, [str(x) for x in st.HO.PHASES], trial["tid"])
    if AUD.ready:
        res.update({"columns": AUD.col_slices(), "phase_names": AUD.phase_names, "cube_mass_kg": AUD.cube_mass,
                    "gravity": AUD.gravity, "pitch_m": AUD.pitch, "contacts_rows": int(sum(len(x) for x in AUD.contacts)),
                    "pad_geoms": {"A": AUD.tipsA, "B": AUD.tipsB},
                    "cubie_geoms": [int(g) for g in AUD.cub_geoms],          # column order of `layers`
                    "contact_columns": ["window_step", "t", "geom1", "geom2", "dist_m", "fn_N", "ft_N",
                                        "Fx_on_geom2", "Fy_on_geom2", "Fz_on_geom2", "px", "py", "pz"],
                    "geom_classes": {"other": G_OTHER, "armA": G_ARM_A, "armB": G_ARM_B, "cubie": G_CUBIE,
                                     "padA": G_PAD_A, "padB": G_PAD_B},
                    "layer_note": "layer index = round(((cubie geom centre - core) . z_A) / pitch), z_A = A's "
                                  "approach axis (gripper frame column 2); yaw = z component (about z_A) of each "
                                  "cubie's residual rotation from the nearest axis-aligned orientation in A's "
                                  "gripper frame, averaged per layer; widths from the cubie geoms' AABBs along A's "
                                  "pad axis (column 1) and along the cube axis nearest to it"})
        rows = np.array(AUD.rows) if AUD.rows else np.zeros((0, 0))
        con = np.concatenate(AUD.contacts) if AUD.contacts else np.zeros((0, 13))
        np.savez_compressed(out / "audit.npz", rows=rows, contacts=con, layers=np.array(AUD.layers),
                            gcls=AUD.gcls, geom_names=np.array(AUD.geom_names), geom_body=np.array(AUD.geom_body),
                            body_names=np.array(AUD.body_names), phase_names=np.array(AUD.phase_names),
                            replay_trace=np.array(h.trace, dtype=np.float64),
                            trace_phases=np.array([str(x) for x in st.HO.PHASES]))
        res["audit_npz_bytes"] = (out / "audit.npz").stat().st_size
    res["peak_rss_mb"] = peak_rss_mb()
    (out / "summary.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
    bi = res.get("bit_identity", {})
    print(f"STOP: {stop}")
    print(f"BIT_IDENTITY: trace {bi.get('trace_identical')} ({bi.get('trace_rows_replayed')} rows to t="
          f"{bi.get('trace_last_t')}), signals {bi.get('signals_identical')} ({bi.get('signal_values_compared')} "
          f"values), phase names {bi.get('phase_names_match')}; first mismatch: {bi.get('first_mismatch')}")
    print(f"MODULES: {res['modules']['identical_to_pilot_commit']} identical to {PILOT_COMMIT}, identical after "
          f"CRLF->LF {res['modules']['identical_after_crlf_to_lf']}, differs "
          f"{res['modules']['differs']}, not in {PILOT_COMMIT}: {res['modules']['not_in_pilot_commit']}")
    print(f"PROVENANCE: artifacts differ {prov['artifacts_differ']}, env differs {prov['env_differs']}")
    print(f"HOOK: {AUD.n_ctrl_steps} control steps hooked, AuditedSim steps {res['audited_sim_steps']}, every sim "
          f"step hooked {res['every_sim_step_hooked']}; ctrl_step overrides {AUD.overrides}")
    print(f"AUDIT: {AUD.window_steps} steps from t={AUD.window_t0}, {sum(len(x) for x in AUD.contacts)} contact rows, "
          f"{res.get('audit_npz_bytes')} bytes -> {out}")
    print(f"COST: wall {wall:.1f} s (window {res['wall_in_window_s']:.1f} s, audit hook {AUD.t_audit_wall:.1f} s), "
          f"sim to t={res['sim_time_end_s']}, peak RSS {res['peak_rss_mb']:.0f} MB")
    if exc:
        print(exc)
    ok = bi.get("trace_identical") and bi.get("signals_identical") and not mods["differs"] and exc is None
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
