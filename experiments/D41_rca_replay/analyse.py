"""D41 (UNSCORED, diagnostic): falsifiable checks on a replay.py output folder (out/<tag>/{summary.json, audit.npz}).

Read-only (numpy/json; no simulation). Writes out/<tag>/analysis.json and prints the key lines.

A7d checks (D40 a7d REPORT, "Minimal falsifiable checks" 2), for a replay that stops at the end of H4_k:
  - dip(t) = W_ref - Fz_B(t): Fz_B = B's noise-free wrist force, world z, minus the monitor's own H0 tare (the
    quantity A7d averages, without the 0.1 N sensor noise); W_ref = the same signal once A's pads carry 0 N
    (median over the last 0.1 s of H4 with no A pad contact), else cube mass x g.
  - A_tz(t) = vertical (world z) TANGENTIAL force of A's pads on the cube (sum over A's two pads and all their
    pad-cubie contacts; + = upward on the cube).
  - explained = sum(A_tz) / sum(dip) over the dip episode (H4 steps before A's last pad contact with dip > 0.2 N);
    also at the Fz minimum, over the A7d window [t_sep, t_sep + 0.15 s) and a least-squares slope.
    FALSIFIED (friction-drag mechanism) if explained < 0.80.
  - contact persistence: A's last pad-cubie contact (any force; and both pads > 0.5 N, the support rule) vs the
    separation point (apA > 57.0 mm, 58.5 mm if A's pad axis is vertical), apA at contact end.
  - widening: per-layer cube width across A's pad axis minus the width along the cube axis nearest to it (0 when
    the layer is not yawed/tilted relative to A's pads), per-layer yaw about A's approach axis, A's pad gap.
    The second falsifier ("A's contact persists past 57.0 mm without any widening") is evaluated as: contact
    persists past the separation point AND the gripped layer's widening at t_sep < 0.05 mm.
Carry checks (D40 carry_s28149 REPORT, P3), for a replay whose window covers C2_carry#N:
  - A's joint commands at the carry start (command step per joint), J3 command and position trajectory, J3 travel.
  - A gripper speed (finite differences of A's gripper-base position), support loss (A pads < 0.5 N).
  - first A-B (arm-arm) contact: time, bodies, penetration depth, force; all body pairs with their first time.
  - first cube contact with anything other than a pad or a cubie after the support loss (e.g. the floor).

Usage (WSL): python -B experiments/D41_rca_replay/analyse.py <tag> [<tag> ...]   (tags: folders under out/)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
REC_DIR = REPO / "experiments" / "E9_scored_g4" / "pilot_d10" / "run" / "results" / "D10"
G_OTHER, G_ARM_A, G_ARM_B, G_CUBIE, G_PAD_A, G_PAD_B = 0, 1, 2, 3, 4, 5
SUPPORT_N = 0.5                     # handoff.py SUPPORT_N
A7D_WIN_S, A7D_MIN_N = 0.15, 0.11   # seq_tour.py
EXPLAIN_MIN = 0.80                  # D40 a7d REPORT: falsified if < 80 %
WIDEN_MIN_MM = 0.05


def load(tag: str):
    out = HERE / "out" / tag
    S = json.loads((out / "summary.json").read_text())
    Z = np.load(out / "audit.npz")
    rows = Z["rows"]
    cols = S["columns"]

    def c(name, j=None):
        a, b = cols[name]
        x = rows[:, a:b]
        return x[:, 0] if (b - a == 1) else (x if j is None else x[:, j])
    return out, S, Z, rows, c


def f(x, nd=4):
    return None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), nd)


def generic(S, Z, rows, c) -> dict:
    t = c("t")
    ph = c("phase").astype(int)
    names = S["phase_names"]
    con = Z["contacts"]
    g = Z["gcls"]
    out = {"rows": int(len(rows)), "t_first": f(t[0]) if len(t) else None, "t_last": f(t[-1]) if len(t) else None,
           "phases": {names[i]: [f(t[ph == i][0]), f(t[ph == i][-1])] for i in sorted(set(ph.tolist()))},
           "contact_rows": int(len(con)),
           "nan_fraction_by_column": {k: f(np.isnan(rows[:, a:b]).mean(), 3) for k, (a, b) in S["columns"].items()
                                      if np.isnan(rows[:, a:b]).any()}}
    if len(con):
        k1, k2 = g[con[:, 2].astype(int)], g[con[:, 3].astype(int)]
        pairs = {}
        for a, b in zip(k1, k2):
            key = "-".join(sorted([str(int(a)), str(int(b))]))
            pairs[key] = pairs.get(key, 0) + 1
        out["contact_rows_by_class_pair"] = pairs
        out["class_legend"] = S["geom_classes"]
    return out


# ---- A7d ------------------------------------------------------------------------------------------------------------
def a7d(tag: str, S, Z, rows, c, k: int) -> dict:
    t = c("t")
    ph = c("phase").astype(int)
    names = S["phase_names"]
    H3, H4 = f"H3_{k}", f"H4_{k}"
    if H4 not in names:
        return {"error": f"{H4} not in the window"}
    m4 = ph == names.index(H4)
    m3 = ph == names.index(H3) if H3 in names else np.zeros_like(m4)
    rec = json.loads((REC_DIR / f"{S['trial']['tid']}.json").read_text())
    log = next((x for x in rec.get("A7d_log", []) if x.get("k") == k and x.get("t_sep") is not None), None)
    apA, padz = c("apA_mm"), c("padA_z")
    fz = c("ftB_tared_z")
    fnA = np.stack([c("padA0_fn"), c("padA1_fn")], axis=1)
    tzA = c("padA0_Ft", 2) + c("padA1_Ft", 2)
    zA_total = c("padA0_F", 2) + c("padA1_F", 2)
    zB_total = c("padB0_F", 2) + c("padB1_F", 2)
    i4 = np.flatnonzero(m4)
    pz0 = float(padz[i4[0]])
    sep = 58.5 if pz0 > 0.7 else 57.0
    over = i4[apA[i4] > sep]
    t_sep_audit = float(t[over[0]]) if over.size else None
    t_sep = log["t_sep"] if log else t_sep_audit
    anyA = fnA.sum(axis=1) > 0
    supA = (fnA[:, 0] > SUPPORT_N) & (fnA[:, 1] > SUPPORT_N)
    last_any = i4[anyA[i4]]
    last_sup = i4[supA[i4]]
    i_end_any = int(last_any[-1]) if last_any.size else None
    i_end_sup = int(last_sup[-1]) if last_sup.size else None
    W = S["cube_mass_kg"] * abs(S["gravity"][2])
    after = i4[(t[i4] > (t[i_end_any] if i_end_any is not None else -1)) & (t[i4] >= t[i4[-1]] - 0.1)]
    W_ref = float(np.median(fz[after])) if after.size >= 20 else W
    dip = W_ref - fz
    ep = i4[(t[i4] <= (t[i_end_any] if i_end_any is not None else t[i4[-1]])) & (dip[i4] > 0.2)]
    res = {"k": k, "phase": H4, "padA_z": f(pz0), "sep_mm": sep, "t_sep_record": log["t_sep"] if log else None,
           "mean_N_record": log.get("mean_N") if log else None, "result_record": log.get("result") if log else None,
           "t_sep_audit_stepwise": f(t_sep_audit), "cube_weight_N": f(W), "W_ref_N": f(W_ref),
           "W_ref_source": "B-only tail of H4" if after.size >= 20 else "cube mass x g"}
    if ep.size:
        expl = float(tzA[ep].sum() / dip[ep].sum())
        slope = float((tzA[ep] * dip[ep]).sum() / (tzA[ep] ** 2).sum()) if (tzA[ep] ** 2).sum() > 0 else None
        pred = (slope or 0) * tzA[ep]
        r2 = float(1 - ((dip[ep] - pred) ** 2).sum() / ((dip[ep] - dip[ep].mean()) ** 2).sum()) if ep.size > 2 else None
        imin = int(ep[np.argmin(fz[ep])])
        res.update({"dip_episode": [f(t[ep[0]]), f(t[ep[-1]]), int(ep.size)],
                    "explained_sum_ratio": f(expl), "explained_total_Az_sum_ratio": f(zA_total[ep].sum() / dip[ep].sum()),
                    "slope_dip_on_A_tz": f(slope), "r2": f(r2),
                    "at_Fz_min": {"t": f(t[imin]), "Fz_tared_N": f(fz[imin]), "dip_N": f(dip[imin]),
                                  "A_tz_N": f(tzA[imin]), "ratio": f(tzA[imin] / dip[imin])}})
    else:
        expl = None
        res["dip_episode"] = None
    if t_sep is not None:
        w = i4[(t[i4] >= t_sep - 1e-9) & (t[i4] < t_sep + A7D_WIN_S - 1e-9)]
        if w.size:
            res["A7d_window"] = {"steps": int(w.size), "mean_Fz_tared_noisefree_N": f(fz[w].mean()),
                                 "mean_dip_N": f(dip[w].mean()), "mean_A_tz_N": f(tzA[w].mean()),
                                 "ratio": f(tzA[w].mean() / dip[w].mean()) if abs(dip[w].mean()) > 1e-9 else None,
                                 "A_normal_N_at_t_sep": [f(x) for x in fnA[w[0]]],
                                 "apA_at_t_sep_mm": f(apA[w[0]])}
    # force balance on the cube (z): A pads + B pads + other cube contacts - weight  (= m a_z, small)
    con = Z["contacts"]
    other_z = np.zeros(len(rows))
    if len(con):
        g = Z["gcls"]
        k1, k2 = g[con[:, 2].astype(int)], g[con[:, 3].astype(int)]
        oth = ((k1 == G_CUBIE) & ~np.isin(k2, (G_PAD_A, G_PAD_B))) | ((k2 == G_CUBIE) & ~np.isin(k1, (G_PAD_A, G_PAD_B)))
        for r in con[oth]:
            sgn = 1.0 if g[int(r[3])] == G_CUBIE else -1.0
            other_z[int(r[0])] += sgn * r[9]
    bal = zA_total + zB_total + other_z - W
    res["force_balance_z_N"] = {"rms": f(np.sqrt((bal[i4] ** 2).mean())), "max_abs": f(np.abs(bal[i4]).max()),
                                "Bpads_up_on_cube_vs_FzB_corr": f(np.corrcoef(zB_total[i4], fz[i4])[0, 1])}
    # contact persistence
    res["contact"] = {
        "A_last_contact_t": f(t[i_end_any]) if i_end_any is not None else None,
        "A_last_contact_after_t_sep_s": f(t[i_end_any] - t_sep) if (i_end_any is not None and t_sep) else None,
        "apA_at_last_contact_mm": f(apA[i_end_any]) if i_end_any is not None else None,
        "A_last_support_t": f(t[i_end_sup]) if i_end_sup is not None else None,
        "apA_at_last_support_mm": f(apA[i_end_sup]) if i_end_sup is not None else None,
        "persists_past_sep": bool(i_end_any is not None and apA[i_end_any] > sep)}
    # widening / yaw
    wpad, wcub = c("layer_width_padaxis_mm"), c("layer_width_cubeaxis_mm")
    yaw, gap = c("layer_yawA_deg"), c("padA_gap_mm")
    rvA = c("core_rotvec_A")
    gripped = None
    if "cubie_geoms" in S and len(con):
        cg = {gid: i for i, gid in enumerate(S["cubie_geoms"])}
        L = Z["layers"]
        pads_A = set(S["pad_geoms"]["A"])
        j0 = int(np.flatnonzero(m4)[0]) if t_sep is None else int(i4[np.argmin(np.abs(t[i4] - t_sep))])
        sel = con[(con[:, 0] == j0) & (np.isin(con[:, 2], list(pads_A)) | np.isin(con[:, 3], list(pads_A)))]
        lay = []
        for r in sel:
            cub = int(r[3]) if int(r[3]) in cg else int(r[2])
            if cub in cg:
                lay.append(int(L[j0, cg[cub]]))
        if lay:
            gripped = sorted(set(lay))

    def snap(i):
        return {"t": f(t[i]), "core_yaw_deg": f(np.degrees(rvA[i, 2]), 3),
                "core_rotvec_deg": [f(np.degrees(x), 3) for x in rvA[i]],
                "layer_yaw_deg[-1,0,+1]": [f(x, 3) for x in yaw[i]],
                "layer_widening_mm[-1,0,+1]": [f(x, 3) for x in (wpad[i] - wcub[i])],
                "layer_width_padaxis_mm": [f(x, 3) for x in wpad[i]],
                "padA_gap_mm": f(gap[i], 3), "apA_mm": f(apA[i], 3), "A_normal_N": [f(x) for x in fnA[i]]}
    snaps = {}
    if m3.any():
        i3 = np.flatnonzero(m3)
        snaps["H3_start"], snaps["H3_end"] = snap(int(i3[0])), snap(int(i3[-1]))
    if t_sep is not None:
        snaps["t_sep"] = snap(int(i4[np.argmin(np.abs(t[i4] - t_sep))]))
    if i_end_any is not None:
        snaps["A_last_contact"] = snap(i_end_any)
    res["snapshots"] = snaps
    res["gripped_layers_at_t_sep"] = gripped
    widen = None
    if "t_sep" in snaps:
        ws = [x for x in snaps["t_sep"]["layer_widening_mm[-1,0,+1]"] if x is not None]
        if gripped:
            ws = [snaps["t_sep"]["layer_widening_mm[-1,0,+1]"][li + 1] for li in gripped]
        widen = max(ws) if ws else None
    res["widening_at_t_sep_mm"] = widen
    v1 = None if expl is None else ("FALSIFIED" if expl < EXPLAIN_MIN else "NOT FALSIFIED")
    v2 = None
    if widen is not None:
        v2 = "FALSIFIED" if (res["contact"]["persists_past_sep"] and widen < WIDEN_MIN_MM) else "NOT FALSIFIED"
    res["verdicts"] = {f"A tangential z explains >= {int(EXPLAIN_MIN * 100)} % of the dip": v1,
                       "contact past sep point explained by widening": v2}
    return res


# ---- carry -----------------------------------------------------------------------------------------------------------
def carry(tag: str, S, Z, rows, c, phase: str) -> dict:
    t = c("t")
    ph = c("phase").astype(int)
    names = S["phase_names"]
    if phase not in names:
        return {"error": f"{phase} not in the window"}
    mC = ph == names.index(phase)
    iC = np.flatnonzero(mC)
    i0 = int(iC[0])
    qA, cA = c("qA"), c("ctrlA")
    res = {"phase": phase, "t_start": f(t[i0]), "t_end_in_window": f(t[iC[-1]])}
    if i0 > 0:
        res["command_step_at_start_rad"] = [f(x) for x in (cA[i0] - cA[i0 - 1])]
    dC = np.abs(np.diff(cA[iC], axis=0))
    res["max_command_step_per_ctrl_step_rad"] = [f(x, 5) for x in dC.max(axis=0)]
    res["J3"] = {"cmd_start": f(cA[i0, 2]), "q_start": f(qA[i0, 2]), "cmd_min": f(cA[iC, 2].min()),
                 "cmd_max": f(cA[iC, 2].max()), "q_min": f(qA[iC, 2].min()), "q_max": f(qA[iC, 2].max()),
                 "q_travel_rad": f(np.abs(np.diff(qA[iC, 2])).sum()),
                 "cmd_travel_rad": f(np.abs(np.diff(cA[iC, 2])).sum())}
    # J3 command / position samples every 10 ms for the first 1.5 s
    sub = iC[(t[iC] <= t[i0] + 1.5)][::20]
    res["J3_trajectory_first_1.5s"] = [[f(t[i]), f(cA[i, 2]), f(qA[i, 2])] for i in sub]
    q0 = qA[i0, 2]
    cross = iC[np.abs(qA[iC, 2] - q0) > np.pi]
    res["J3"]["t_q_moved_more_than_pi"] = f(t[cross[0]]) if cross.size else None
    pA = c("baseA_p")
    v = np.linalg.norm(np.diff(pA, axis=0), axis=1) / np.maximum(np.diff(t), 1e-9)
    vC = v[iC[iC < len(v)]]
    j = int(np.argmax(vC))
    res["A_speed"] = {"peak_m_s": f(vC[j]), "t_peak": f(t[iC[j]]),
                      "first_t_over_0.5m_s": f(t[iC[np.flatnonzero(vC > 0.5)[0]]]) if (vC > 0.5).any() else None,
                      "path_mm": f(np.linalg.norm(np.diff(pA[iC], axis=0), axis=1).sum() * 1e3, 1)}
    fnA = np.stack([c("padA0_fn"), c("padA1_fn")], axis=1)
    lost = iC[~((fnA[iC, 0] > SUPPORT_N) & (fnA[iC, 1] > SUPPORT_N))]
    t_lost = float(t[lost[0]]) if lost.size else None
    rec = json.loads((REC_DIR / f"{S['trial']['tid']}.json").read_text())
    res["support"] = {"first_A_unsupported_t": f(t_lost), "record_first_unsupported_t": rec.get("first_unsupported_t")}
    con = Z["contacts"]
    g = Z["gcls"]
    gb, bn, gn = Z["geom_body"], Z["body_names"], Z["geom_names"]
    side = np.zeros(len(g), int)
    side[np.isin(g, (G_ARM_A, G_PAD_A))] = 1
    side[np.isin(g, (G_ARM_B, G_PAD_B))] = 2
    if len(con):
        a, b = con[:, 2].astype(int), con[:, 3].astype(int)
        ab = ((side[a] == 1) & (side[b] == 2)) | ((side[a] == 2) & (side[b] == 1))
        sel = np.flatnonzero(ab)
        if sel.size:
            first = con[sel[0]]
            pairs = {}
            for r in con[sel]:
                key = " | ".join(sorted([str(bn[gb[int(r[2])]]), str(bn[gb[int(r[3])]])]))
                p = pairs.setdefault(key, {"first_t": f(r[1]), "n": 0, "max_pen_mm": 0.0, "max_fn_N": 0.0})
                p["n"] += 1
                p["max_pen_mm"] = max(p["max_pen_mm"], f(-r[4] * 1e3, 3))
                p["max_fn_N"] = max(p["max_fn_N"], f(r[5], 2))
            res["arm_arm"] = {"first_t": f(first[1]),
                              "first_geoms": [str(gn[int(first[2])]), str(gn[int(first[3])])],
                              "first_bodies": [str(bn[gb[int(first[2])]]), str(bn[gb[int(first[3])]])],
                              "rows": int(sel.size), "max_pen_mm": f(-con[sel, 4].min() * 1e3, 3),
                              "max_fn_N": f(con[sel, 5].max(), 2),
                              "pairs": dict(sorted(pairs.items(), key=lambda kv: kv[1]["first_t"]))}
        else:
            res["arm_arm"] = None
        cw = np.flatnonzero(((g[a] == G_CUBIE) & ~np.isin(g[b], (G_PAD_A, G_PAD_B, G_CUBIE))) |
                            ((g[b] == G_CUBIE) & ~np.isin(g[a], (G_PAD_A, G_PAD_B, G_CUBIE))))
        if t_lost is not None:
            cw = cw[con[cw, 1] >= t_lost]
        if cw.size:
            r = con[cw[0]]
            res["cube_first_nonpad_contact_after_loss"] = {"t": f(r[1]), "geoms": [str(gn[int(r[2])]), str(gn[int(r[3])])],
                                                           "pos_mm": [f(x * 1e3, 1) for x in r[10:13]]}
    fw = c("ftB_world_f")
    res["B_ft_max_change_N"] = f(np.linalg.norm(fw[iC] - fw[i0], axis=1).max(), 2)
    return res


def main(tags) -> None:
    for tag in tags:
        out, S, Z, rows, c = load(tag)
        res = {"tag": tag, "trial": S["trial"]["tid"], "stop": S["stop"], "bit_identity": S.get("bit_identity"),
               "generic": generic(S, Z, rows, c)}
        names = S["phase_names"]
        ks = sorted({int(n.split("_")[1]) for n in names if n.startswith("H4_") and n.split("_")[1].isdigit()})
        if ks:
            res["a7d"] = {str(k): a7d(tag, S, Z, rows, c, k) for k in ks}
        carries = [n for n in names if n.startswith("C2_carry")]
        if carries:
            res["carry"] = {n: carry(tag, S, Z, rows, c, n) for n in carries}
        (out / "analysis.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
        bi = S.get("bit_identity", {})
        print(f"== {tag} ({S['trial']['tid']}): stop {S['stop']}")
        print(f"   bit identity: trace {bi.get('trace_identical')}, signals {bi.get('signals_identical')}; "
              f"rows {res['generic']['rows']} t {res['generic']['t_first']}..{res['generic']['t_last']}")
        for k, r in res.get("a7d", {}).items():
            if "error" in r:
                print(f"   A7d k={k}: {r['error']}")
                continue
            print(f"   A7d k={k}: explained {r.get('explained_sum_ratio')} (slope {r.get('slope_dip_on_A_tz')}, "
                  f"R2 {r.get('r2')}); window {r.get('A7d_window')}")
            print(f"     contact {r['contact']}; widening@t_sep {r['widening_at_t_sep_mm']} mm "
                  f"(layers {r['gripped_layers_at_t_sep']}); verdicts {r['verdicts']}")
        for n, r in res.get("carry", {}).items():
            if "error" in r:
                print(f"   {n}: {r['error']}")
                continue
            print(f"   {n}: cmd step at start {r.get('command_step_at_start_rad')}; J3 {r['J3']}")
            print(f"     A speed {r['A_speed']}; support {r['support']}; arm-arm "
                  f"{None if not r.get('arm_arm') else {k: r['arm_arm'][k] for k in ('first_t', 'first_bodies', 'max_pen_mm', 'max_fn_N')}}")
        print(f"   -> {out / 'analysis.json'}")


if __name__ == "__main__":
    main(sys.argv[1:] or ["smoke"])
