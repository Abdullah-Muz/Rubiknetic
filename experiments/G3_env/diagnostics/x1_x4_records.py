"""P-154 diagnostics X1 and X4 from EXISTING records only (UNSCORED; no simulation, no MuJoCo import).

Reads (read-only):
  ../b0_rate/results/ep_*.json                      B0 (zero residual) on pilot seeds 50000-50039
  ../train/pilot1/eval_sac30k/ep_*.json             SAC pilot 1, 30k checkpoint, deterministic, same seeds
  ../train/pilot1/eval_sac50k/ep_*.json             SAC pilot 1, 50k final model, deterministic, same seeds
  ../train/pilot1/episodes.csv                      one row per training episode (pre-fill = B0, train = stochastic SAC)

What the records hold (checked against the code that wrote them, 2026-11-29):
  * info.fail_reasons: G2's own `trials._seq_reasons` strings. Per move: "move k MOVE: <every failed ok_* key>[, guard
    stop][, core slip X mm]" for EVERY recorded move (not only the first failing one); then "final state does not match
    the oracle", and trial totals only when they exceed G2's limits ("total core rotation X deg" > 2, "total core slip"
    > 2 mm, "a cubie is misaligned by X deg at the end" > 4). "k/3 moves recorded": G2's loop stops after a move whose
    ok_oracle fails (two_arm.run).
  * rewards: one per decision (20 Hz, only inside the window P3..P6). The G2 per-move numbers (core_rot_deg,
    rollback_rot_deg, turn_error_deg, ...) and the actions are NOT in these records (g3_env.step forwards only pass,
    fail_reasons and the final qpos hash; eval_policy.py does not store actions or observations).
  * decisions per move (window length / 100 physics steps): 65 for U and U', 85 for U2; a guard stop shortens the
    window. Verified below on every record (sum over recorded moves == info.decisions, guard-stopped last move <=).

Reward decomposition used (g3_env.py, FACT from code): r_k = [shaping over the interval after a_k] - pen_a(a_k) -
ft penalty(next obs) [+ terminal +-5]. The step after the LAST decision of move m carries
    Phi(move m end, after the roll-back) - Phi(last decision of m, inside P6) + Phi(first decision of m+1) - pen_a
with Phi = P - 0.5*slip_mm - 0.25*core_rot_deg - 0.5*drift_deg (per move, from the move start) and
P = 1 - min(|phi* - phi| / |phi*|, 2). This "release step" covers the last <= 50 ms of P6, P7 (open, 0.3 s) and P8
(1 s roll-back). Phi(first decision of m+1) is the potential at the next move's window start (window step 0, before
contact); |pen_a| <= 0.02 per step. So the release-step reward is the potential change over the release to within a
few hundredths (INFERENCE; sign and size only, the components are not separable from the records).
For U2 moves the layer angle has a wrap artifact near -180 deg (table X1-E2), so U2 release-step values (and U2
in-window rewards near the end of the roll) do not measure a physical change.
The in-window sum (decisions of move m except its release step) = Phi(last decision) - Phi(first decision) - ft
penalties - pen_a; for the policies pen_a is unknown (actions not recorded), so it is reported for B0 only.

Usage (WSL, repo root):  ~/.venvs/rubiknetic/bin/python experiments/G3_env/diagnostics/x1_x4_records.py
Prints Markdown tables to stdout. Never writes anything.
"""
from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
G3 = HERE.parent
ARMS = {"B0": G3 / "b0_rate" / "results",
        "SAC30k": G3 / "train" / "pilot1" / "eval_sac30k",
        "SAC50k": G3 / "train" / "pilot1" / "eval_sac50k"}
TRAIN_CSV = G3 / "train" / "pilot1" / "episodes.csv"
N_DEC = {"U": 65, "U'": 65, "U2": 85}
STAR = {"U": 90.0, "U'": 90.0, "U2": 180.0}           # |phi*| (g3_env.PHI_STAR)
END = 5.0                                              # g3_env.WEIGHTS["end"]
# G2 check -> where it is measured (two_arm.TwoArm.move / run; FACT from code)
CHECK_PHASE = {
    "ok_core_rot": "move start -> after roll-back (all phases; per-move core rotation vs arm A > 2 deg)",
    "ok_rollback": "P8 only (r1 -> r2: any cubie rotates > 1 deg about the face axis, or the observed state changes)",
    "ok_turn_error": "at r1 = open command + 0.3 s (end of P7), from the move start",
    "ok_oracle": "at r1 (end of P7): inferred move == commanded and state == expected",
    "ok_drift": "at r1 (end of P7): non-target layer drift > 1 deg",
    "ok_causal": "grasp/roll: tip force must precede layer motion relative to the core",
    "guard stop": "P5 (roll): F/T or stall guard froze J7",
}
MOVE_RE = re.compile(r"^move (\d+) (U2|U'|U): (.*)$")
NUM_RE = re.compile(r"([-\d.]+) (deg|mm)")


# ---------------------------------------------------------------------------------------------------- loading
def parse_reasons(reasons: list[str]) -> dict:
    per_move: dict[int, list[str]] = defaultdict(list)
    out = {"recorded": 3, "final_oracle": False, "total_rot": None, "total_slip": None, "cubie_mis": None,
           "other": []}
    for s in reasons:
        m = MOVE_RE.match(s)
        if m:
            per_move[int(m.group(1))] = [c.strip() for c in m.group(3).split(",")]
        elif s.endswith("moves recorded"):
            out["recorded"] = int(s.split("/")[0])
        elif s == "final state does not match the oracle":
            out["final_oracle"] = True
        elif s.startswith("total core rotation"):
            out["total_rot"] = float(NUM_RE.search(s).group(1))
        elif s.startswith("total core slip"):
            out["total_slip"] = float(NUM_RE.search(s).group(1))
        elif s.startswith("a cubie is misaligned"):
            out["cubie_mis"] = float(NUM_RE.search(s).group(1))
        else:
            out["other"].append(s)
    out["per_move"] = dict(per_move)
    return out


def load_arm(d: Path) -> dict[int, dict]:
    eps = {}
    for f in sorted(d.glob("ep_*.json")):
        r = json.loads(f.read_text())
        if "void_start" in r or "g2_pass" not in r.get("info", {}):
            continue
        info = r["info"]
        moves = info["moves"].split()
        pr = parse_reasons(info["fail_reasons"])
        rw = np.asarray(r["rewards"], float)
        assert len(rw) == info["decisions"]
        n_rec = pr["recorded"]
        # move boundaries in decision index
        bounds, k = [], 0
        for i in range(n_rec):
            n = N_DEC[moves[i]]
            if i == n_rec - 1:                      # last executed move: whatever remains (a guard stop shortens it)
                n = len(rw) - k
                assert 0 < n <= N_DEC[moves[i]], (r["seed"], moves, n)
            bounds.append((k, k + n))
            k += n
        assert k == len(rw), (r["seed"], k, len(rw))
        rel, win = [], []
        for i, (a, b) in enumerate(bounds):
            x = rw[b - 1] - ((END if info["g2_pass"] else -END) if i == n_rec - 1 else 0.0)
            rel.append(float(x))
            win.append(float(rw[a:b - 1].sum()))
        eps[r["seed"]] = {"seed": r["seed"], "moves": moves, "mis": info["mis_bound_deg"], "pass": info["g2_pass"],
                          "reasons": info["fail_reasons"], "pr": pr, "n_rec": n_rec, "bounds": bounds,
                          "release": rel, "window": win, "rewards": rw, "decisions": info["decisions"],
                          "critic_first": r.get("critic_first")}
    return eps


def first_fail(e: dict):
    """(move index 1..3 or None, label). None = no per-move failure (only trial-level / final-state reasons)."""
    pm = e["pr"]["per_move"]
    if pm:
        k = min(pm)
        return k, pm[k]
    return None, []


def lab(checks: list[str]) -> str:
    return "+".join(c.replace("ok_", "") for c in checks)


# ---------------------------------------------------------------------------------------------------- helpers
def md(header: list[str], rows: list[list]) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    for r in rows:
        out.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(out)


def f3(x):
    return "" if x is None else f"{x:+.3f}"


def auc(pos: np.ndarray, neg: np.ndarray) -> tuple[float, float]:
    """AUC that `pos` scores higher than `neg` (Mann-Whitney U / (n1 n2)) and the two-sided exact/asymptotic p."""
    if len(pos) == 0 or len(neg) == 0:
        return float("nan"), float("nan")
    u = stats.mannwhitneyu(pos, neg, alternative="two-sided")
    return float(u.statistic / (len(pos) * len(neg))), float(u.pvalue)


def logit_fit(X: np.ndarray, y: np.ndarray, ridge: float = 1e-3, iters: int = 100):
    """Logistic regression by Newton-IRLS with a tiny ridge (not on the intercept); returns beta, Wald SE."""
    X1 = np.column_stack([np.ones(len(X)), X])
    b = np.zeros(X1.shape[1])
    R = ridge * np.eye(X1.shape[1])
    R[0, 0] = 0.0
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X1 @ b))
        W = p * (1 - p)
        H = X1.T @ (X1 * W[:, None]) + R
        g = X1.T @ (y - p) - R @ b
        step = np.linalg.solve(H, g)
        b += step
        if np.max(np.abs(step)) < 1e-10:
            break
    p = 1 / (1 + np.exp(-X1 @ b))
    H = X1.T @ (X1 * (p * (1 - p))[:, None]) + R
    se = np.sqrt(np.diag(np.linalg.inv(H)))
    return b, se


def loo_auc(X: np.ndarray, y: np.ndarray) -> float:
    """Leave-one-out predicted probabilities -> AUC (pass = 1 scores higher)."""
    pr = np.zeros(len(y))
    for i in range(len(y)):
        m = np.ones(len(y), bool)
        m[i] = False
        b, _ = logit_fit(X[m], y[m])
        pr[i] = 1 / (1 + np.exp(-(b[0] + X[i] @ b[1:])))
    return auc(pr[y == 1], pr[y == 0])[0]


# ---------------------------------------------------------------------------------------------------- X1
def x1(data: dict[str, dict[int, dict]]) -> None:
    seeds = sorted(set.intersection(*(set(d) for d in data.values())))
    print("## X1-A. Consistency checks of the record layout (FACT)\n")
    for arm, eps in data.items():
        n = len(eps)
        guard = sum(1 for e in eps.values() for c in e["pr"]["per_move"].values() if "guard stop" in c)
        short = sum(1 for e in eps.values() if e["bounds"][-1][1] - e["bounds"][-1][0] < N_DEC[e["moves"][e["n_rec"] - 1]])
        other = sum(len(e["pr"]["other"]) for e in eps.values())
        print(f"- {arm}: {n} scored episodes; decision count == sum of 65 (U, U') / 85 (U2) per recorded move for all; "
              f"{short} episode(s) with a shortened last window, {guard} guard stop(s); unparsed reasons: {other}.")
    print(f"- Seeds scored in all three arms: {len(seeds)} ({seeds[0]}-{seeds[-1]}).\n")

    print("## X1-B. First failing move per episode, per arm (FACT, from G2's fail_reasons)\n")
    print("'first' = lowest move index with any failed per-move check; 'trial-level only' = no per-move failure, "
          "only a trial total / final-state reason. Checks listed are all failed checks AT that move "
          "(G2 does not record their order in time).\n")
    for arm, eps in data.items():
        fails = [e for e in eps.values() if not e["pass"]]
        c_pos = Counter()
        c_lab = Counter()
        for e in fails:
            k, ch = first_fail(e)
            if k is None:
                c_pos["trial-level only"] += 1
                c_lab["(trial-level: " + ", ".join(r for r in e["reasons"]) + ")"] += 1
            else:
                c_pos[f"move {k} {e['moves'][k - 1]}"] += 1
                c_lab[f"move {k} {e['moves'][k - 1]}: {lab(ch)}"] += 1
        print(f"### {arm}: {len(eps) - len(fails)}/{len(eps)} pass, {len(fails)} fail\n")
        print(md(["first failing move (position, type)", "episodes"], sorted(c_pos.items(), key=lambda t: -t[1])))
        print()
        print(md(["first failing move: failed checks", "episodes"], sorted(c_lab.items(), key=lambda t: -t[1])))
        print()

    print("## X1-C. Move-level failure rates by move type and position (FACT)\n")
    print("Every RECORDED move counts (a move after an ok_oracle failure is not executed). A move 'fails' if any "
          "per-move check fails. 'rollback' = ok_rollback false; 'core_rot' = ok_core_rot false; "
          "'oracle/turn' = ok_oracle or ok_turn_error false.\n")
    for arm, eps in data.items():
        rows = []
        for key, sel in [("U", lambda i, mv: mv == "U"), ("U'", lambda i, mv: mv == "U'"),
                         ("U2", lambda i, mv: mv == "U2"), ("U or U'", lambda i, mv: mv != "U2"),
                         ("position 1", lambda i, mv: i == 1), ("position 2", lambda i, mv: i == 2),
                         ("position 3", lambda i, mv: i == 3),
                         ("U2 at position 1", lambda i, mv: i == 1 and mv == "U2"),
                         ("U2 at position 2-3", lambda i, mv: i > 1 and mv == "U2")]:
            n = anyf = rb = cr = ot = dr = gd = 0
            for e in eps.values():
                for i in range(1, e["n_rec"] + 1):
                    mv = e["moves"][i - 1]
                    if not sel(i, mv):
                        continue
                    ch = e["pr"]["per_move"].get(i, [])
                    n += 1
                    anyf += bool(ch)
                    rb += "ok_rollback" in ch
                    cr += "ok_core_rot" in ch
                    ot += ("ok_oracle" in ch or "ok_turn_error" in ch)
                    dr += "ok_drift" in ch
                    gd += "guard stop" in ch
            rows.append([key, n, anyf, rb, cr, ot, dr, gd])
        print(f"### {arm}\n")
        print(md(["moves", "n recorded", "any fail", "rollback", "core_rot", "oracle/turn", "drift", "guard"], rows))
        print()

    print("## X1-D. Paired per seed (FACT)\n")
    print("Release-step reward = reward of the step after the last P6 decision of each move (terminal +-5 removed): "
          "the shaping-potential change over end of P6 + P7 + P8 (see the module docstring). For U and U' moves B0 "
          "values are near 0 and a layer roll-back of theta deg lowers it by about theta/90. For U2 moves the value "
          "is dominated by the layer-angle wrap artifact of X1-E2 (multiples of -0.25) and does NOT measure the "
          "roll-back. Values per move 1/2/3; a move after an ok_oracle failure is not executed.\n")
    rows = []
    for s in seeds:
        b0, s3, s5 = data["B0"][s], data["SAC30k"][s], data["SAC50k"][s]

        def ff(e):
            k, ch = first_fail(e)
            if e["pass"]:
                return "PASS"
            if k is None:
                return "trial-level: " + "; ".join(e["reasons"])
            return f"m{k} {e['moves'][k - 1]}: {lab(ch)}"

        def rl(e):
            return " / ".join(f"{x:+.2f}" for x in e["release"])
        rows.append([s, " ".join(b0["moves"]), f"{b0['mis']:.2f}", ff(b0), ff(s3), ff(s5), rl(b0), rl(s3), rl(s5)])
    print(md(["seed", "moves", "m (deg)", "B0", "SAC30k", "SAC50k", "B0 release r", "30k release r", "50k release r"],
             rows))
    print()
    for pol in ("SAC30k", "SAC50k"):
        broken = [s for s in seeds if data["B0"][s]["pass"] and not data[pol][s]["pass"]]
        fixed = [s for s in seeds if not data["B0"][s]["pass"] and data[pol][s]["pass"]]
        c = Counter()
        c_type = Counter()
        for s in broken:
            k, ch = first_fail(data[pol][s])
            key = "trial-level only" if k is None else ("rollback" if "ok_rollback" in ch else lab(ch))
            c[key] += 1
            c_type["trial-level" if k is None else f"move {k} {data[pol][s]['moves'][k - 1]}"] += 1
        same_fail = sum(1 for s in seeds if not data["B0"][s]["pass"] and not data[pol][s]["pass"])
        print(f"- {pol}: B0-pass seeds broken {len(broken)} {broken}; B0 failures fixed {len(fixed)}; both fail "
              f"{same_fail}.")
        print(f"  - broken seeds, first failing check: {dict(c)}")
        print(f"  - broken seeds, first failing move: {dict(c_type)}")
    print()

    print("## X1-E. Release-step reward by move outcome (FACT values; reading = INFERENCE)\n")
    rows = []
    for arm, eps in data.items():
        groups = defaultdict(list)
        for e in eps.values():
            for i in range(1, e["n_rec"] + 1):
                ch = e["pr"]["per_move"].get(i, [])
                mv = e["moves"][i - 1]
                g = "rollback" if "ok_rollback" in ch else ("other fail" if ch else "clean")
                groups[(g, "U2" if mv == "U2" else "U/U'")].append(e["release"][i - 1])
        for (g, t), v in sorted(groups.items()):
            v = np.asarray(v)
            rows.append([arm, g, t, len(v), f"{np.median(v):+.3f}", f"{v.min():+.3f}", f"{v.max():+.3f}"])
    print(md(["arm", "move outcome", "type", "n", "median", "min", "max"], rows))
    print()

    print("## X1-E2. U2 layer-angle wrap: B0 release-step rewards of U2 moves are multiples of -0.25 (FACT values)\n")
    print("residual_arm.privileged_observation: layer_angle_deg = np.mean(rotation_about_deg(...)) over the 8 layer "
          "cubies; rotation_about_deg returns per-cubie atan2 angles in (-180, 180] (readout.py:48-59). Near the U2 "
          "target (-180 deg) a cubie that passes -180 reads about +180, which moves the MEAN by 360/8 = 45 deg; "
          "g3_env._unwrap only corrects jumps > 180 deg of the mean. For U2, P = 1 - |-180 - phi|/180, so each such "
          "cubie changes P by 0.25 (FACT from code). G2's own checks wrap the per-cubie ERROR before averaging "
          "(two_arm.py:828) and are not affected.\n")
    rows = []
    for arm, eps in data.items():
        v = np.array([x for e in eps.values() for i, x in enumerate(e["release"]) if e["moves"][i] == "U2"])
        k = np.round(-v / 0.25)
        near = np.abs(v + 0.25 * k) < 0.05
        rows.append([arm, len(v), int(near.sum())] + [int(np.sum(near & (k == j))) for j in range(5)])
    print(md(["arm", "U2 moves", "within 0.05 of -0.25 k", "k=0", "k=1", "k=2", "k=3", "k=4"], rows))
    print()
    rows = []
    for arm, eps in data.items():
        cnt = Counter()
        late = 0
        for e in eps.values():
            for i, (a, b) in enumerate(e["bounds"]):
                t = "U2" if e["moves"][i] == "U2" else "U/U'"
                w = e["rewards"][a:b - 1]
                big = np.flatnonzero(np.abs(w) > 0.15)
                cnt[t] += len(big)
                if t == "U2":
                    late += int(np.sum(big >= 76))
        rows.append([arm, cnt["U2"], late, cnt["U/U'"]])
    print(md(["arm", "in-window |r| > 0.15, U2 moves", "of which at j >= 76", "in-window |r| > 0.15, U/U' moves"], rows))
    print()
    b0u2 = [(e["seed"], i + 1, e["release"][i]) for e in data["B0"].values() for i in range(e["n_rec"])
            if e["moves"][i] == "U2"]
    clean = [x for s, i, x in b0u2 if i not in data["B0"][s]["pr"]["per_move"]]
    print(f"- B0: {len(clean)} U2 moves pass every G2 per-move check (ok_rollback: <= 1 deg in P8); their release-step "
          f"reward has median {np.median(clean):+.3f} (min {min(clean):+.3f}). A physical roll-back cannot explain "
          f"this; the 45-deg wrap of single cubies can (INFERENCE, strong: the values are quantised at 0.25).")
    print("- Consequence for the shaping (INFERENCE): a clean U2 finish that ends at or just past -180 deg is "
          "charged 0 to -1.0 at the release step, while a layer that ends SHORT of -180 (under-rotated, or rolled "
          "back by theta deg in P8) is charged only about theta/180 (0.07-0.24 for 12-43 deg). The same mean angle "
          "feeds the critic inputs phi_frac and remaining_frac.\n")
    # primary vs downstream roll-backs
    rows = []
    for arm, eps in data.items():
        prim = Counter()
        down = Counter()
        for e in eps.values():
            seen_bad = False
            for i in range(1, e["n_rec"] + 1):
                ch = e["pr"]["per_move"].get(i, [])
                if "ok_rollback" in ch:
                    key = f"{e['moves'][i - 1]} @ move {i}"
                    (down if seen_bad else prim)[key] += 1
                if "ok_rollback" in ch or "ok_oracle" in ch:
                    seen_bad = True
        rows.append([arm, sum(prim.values()), dict(prim), sum(down.values()), dict(down)])
    print(md(["arm", "primary roll-backs (no earlier roll-back / oracle failure)", "by move", "downstream",
              "by move"], rows))
    print()

    print("## X1-G. Where inside the window large shaping drops happen (INFERENCE from per-decision rewards)\n")
    print("Phases by decision index j (window step 100 j; P3 close j 0-32, P4 hold j 33-38, P5 roll j 39-58 (U, U') "
          "or 39-78 (U2), P6 hold to the last decision). A 'drop' is an in-window reward < -0.1 (|pen_a| <= 0.02, "
          "ft penalty <= 0.05, so a drop is a potential loss: layer progress, slip, core rotation or drift). U2 steps "
          "j >= 73 are excluded (the wrap above can produce +-0.25 k there). Guard-stopped moves excluded.\n")

    def phase(j, mv):
        if j <= 32:
            return "P3"
        if j <= 38:
            return "P4"
        if j <= (58 if mv != "U2" else 78):
            return "P5"
        return "P6"
    rows = []
    for arm, eps in data.items():
        tab = defaultdict(Counter)
        nmov = Counter()
        for e in eps.values():
            for i, (a, b) in enumerate(e["bounds"]):
                mv = e["moves"][i]
                ch = e["pr"]["per_move"].get(i + 1, [])
                if "guard stop" in ch or (b - a) != N_DEC[mv]:
                    continue
                g = ("core_rot" if "ok_core_rot" in ch else ("rollback" if "ok_rollback" in ch else
                     ("other" if ch else "clean")))
                key = (g, "U2" if mv == "U2" else "U/U'")
                nmov[key] += 1
                w = e["rewards"][a:b - 1]
                for j, x in enumerate(w):
                    if x < -0.1 and not (mv == "U2" and j >= 73):
                        tab[key][f"{phase(j, mv)} j={j}" if phase(j, mv) == "P5" and j <= 41 else phase(j, mv)] += 1
        for key in sorted(nmov):
            rows.append([arm, key[0], key[1], nmov[key], sum(tab[key].values()),
                         ", ".join(f"{k}: {v}" for k, v in sorted(tab[key].items()))])
    print(md(["arm", "move outcome", "type", "moves", "drops", "drops by phase (P5 j=39-41 = first 0.15 s of the roll)"],
             rows))
    print()

    print("## X1-F. Early-P3 reward (first 10 decisions of move 1: gripper closing, before contact)\n")
    print("For B0 this is shaping noise only. For the policies the difference to B0 on the same seed is mostly the "
          "action penalty pen_a = 0.01|a|^2/6 + 0.01|a-a_prev|^2/24 (INFERENCE: before contact the residual barely "
          "moves the cube), so |a|^2 <= 600 * pen_a.\n")
    rows = []
    for arm, eps in data.items():
        v = np.array([e["rewards"][:10].mean() for e in eps.values()])
        rows.append([arm, len(v), f"{v.mean():+.5f}", f"{v.min():+.5f}", f"{v.max():+.5f}"])
    print(md(["arm", "episodes", "mean reward/step", "min", "max"], rows))
    b0m = np.array([data["B0"][s]["rewards"][:10].mean() for s in seeds])
    for pol in ("SAC30k", "SAC50k"):
        d = b0m - np.array([data[pol][s]["rewards"][:10].mean() for s in seeds])
        print(f"\n- {pol}: B0 minus policy, per step, mean {d.mean():.5f} (range {d.min():.5f}..{d.max():.5f}) -> "
              f"implied |a|^2 <= {600 * d.mean():.2f} of a maximum 6 (if pen_a is the whole difference).")
    print()


# ---------------------------------------------------------------------------------------------------- X4
def x4(data: dict[str, dict[int, dict]]) -> None:
    print("## X4-A. When is the episode outcome already decided? (FACT)\n")
    print("A failed per-move check makes the G2 verdict 'fail' irrevocably. 'Decided at move k' = first failing "
          "move k; the decisions of the later moves are taken in an already-lost episode, yet the critic's inputs "
          "(per-move quantities restarting each move, no move index, no earlier-move flags) look like a live one.\n")
    rows = []
    pooled = Counter()
    for arm, eps in data.items():
        tot = lost = 0
        dec_at = Counter()
        for e in eps.values():
            tot += e["decisions"]
            k, _ = first_fail(e)
            if e["pass"]:
                dec_at["pass"] += 1
            elif k is None:
                dec_at["only at the end (trial-level)"] += 1
            else:
                dec_at[f"move {k}"] += 1
                lost += sum(b - a for (a, b) in e["bounds"][k:])
        rows.append([arm, len(eps), dec_at["pass"], dec_at["move 1"], dec_at["move 2"], dec_at["move 3"],
                     dec_at["only at the end (trial-level)"], tot, lost, f"{100 * lost / tot:.1f} %"])
        pooled["tot"] += tot
        pooled["lost"] += lost
    print(md(["arm", "episodes", "pass", "fail decided at move 1", "at move 2", "at move 3", "only at the end",
              "decisions", "decisions after the fail was decided", "share"], rows))
    print()

    print("## X4-B. P(episode fails | the moves before k were clean), by move index (FACT counts)\n")
    print("This is the outcome a critic would have to predict at the start of move k. If it changes with k, the value "
          "depends on the move index, which the critic does not see.\n")
    rows = []
    for arm, eps in data.items():
        for k in (1, 2, 3):
            alive = [e for e in eps.values() if e["n_rec"] >= k and all(i not in e["pr"]["per_move"] for i in range(1, k))]
            nf = sum(not e["pass"] for e in alive)
            lo, hi = stats.binomtest(nf, len(alive)).proportion_ci(method="wilson") if alive else (np.nan, np.nan)
            nfk = sum(1 for e in alive if k in e["pr"]["per_move"])
            rows.append([arm, k, len(alive), nf, f"{100 * nf / max(len(alive), 1):.0f} % [{100 * lo:.0f}, {100 * hi:.0f}]",
                         nfk])
    print(md(["arm", "move k", "episodes clean before k", "of which fail", "P(fail), Wilson 95 %",
              "fail first at move k"], rows))
    print()

    print("## X4-C. Trial-level totals: failures that no single move shows (FACT)\n")
    rows = []
    for arm, eps in data.items():
        for e in eps.values():
            pr = e["pr"]
            if not e["pass"] and (pr["total_rot"] is not None or pr["cubie_mis"] is not None):
                k, ch = first_fail(e)
                rows.append([arm, e["seed"], " ".join(e["moves"]),
                             "none" if k is None else f"m{k}: {lab(ch)}",
                             "" if pr["total_rot"] is None else pr["total_rot"],
                             "" if pr["cubie_mis"] is None else pr["cubie_mis"],
                             "yes" if pr["final_oracle"] else ""])
    print(md(["arm", "seed", "moves", "first per-move failure", "total core rot (deg, if > 2)",
              "cubie misaligned (deg, if > 4)", "final state wrong"], rows))
    print()
    print("- Numeric per-move core rotation, core slip, turn error and roll-back angle are NOT in the records; the "
          "total core rotation is printed only when it exceeds 2 deg (censored). A direct test of 'cumulative core "
          "rotation after move 2 predicts the final fail' is therefore not possible from these records.\n")

    print("## X4-D. B0: a per-move shaping-potential proxy vs the start features the critic sees (INFERENCE)\n")
    print("C_k = sum of B0 rewards over move k including its release step (B0: no action penalty) = Phi(end of k) - "
          "Phi(first decision of k) + Phi(first decision of k+1) - ft penalties, with Phi = P - 0.5 slip_mm - 0.25 "
          "core_rot_deg - 0.5 drift_deg per move. It mixes layer progress, slip, core rotation and drift (not "
          "separable). Cumulative C_1 + C_2 is a critic-missing episode-level quantity; t0 offset and the "
          "misalignment bound are in the critic input (critic_first[19], [20]). AUC = probability a passing "
          "episode scores higher than a failing one; p = Mann-Whitney two-sided.\n")
    eps = data["B0"]
    y = np.array([e["pass"] for e in eps.values()], int)

    def C(e, k):
        a, b = e["bounds"][k - 1]
        x = e["rewards"][a:b].sum()
        if k == e["n_rec"]:
            x -= END if e["pass"] else -END
        return x
    def Cstar(e, k):
        """Artifact-free part of C_k: in-window steps only, U2 steps j >= 73 dropped; U/U' release step kept."""
        a, b = e["bounds"][k - 1]
        mv = e["moves"][k - 1]
        x = e["rewards"][a:b - 1]
        if mv == "U2":
            return x[:73].sum()
        return x.sum() + e["release"][k - 1]
    feats = {
        "C*_1 (move 1, U2 wrap steps removed)": np.array([Cstar(e, 1) for e in eps.values()]),
        "C*_1 + C*_2 (after move 2, U2 wrap steps removed)": np.array([Cstar(e, 1) + Cstar(e, 2) for e in eps.values()]),
        "min_k C*_k": np.array([min(Cstar(e, k) for k in (1, 2, 3)) for e in eps.values()]),
        "C_1 (move 1)": np.array([C(e, 1) for e in eps.values()]),
        "C_1 + C_2 (after move 2)": np.array([C(e, 1) + C(e, 2) for e in eps.values()]),
        "C_2 (move 2 alone)": np.array([C(e, 2) for e in eps.values()]),
        "C_1 + C_2 + C_3 (episode, = return -+ 5)": np.array([sum(C(e, k) for k in (1, 2, 3)) for e in eps.values()]),
        "min_k C_k": np.array([min(C(e, k) for k in (1, 2, 3)) for e in eps.values()]),
        "-(t0 offset) [critic sees]": -np.array([e["critic_first"][19] * 3.0 for e in eps.values()]),
        "-(misalignment bound m) [critic sees]": -np.array([e["mis"] for e in eps.values()]),
        "-(number of U2 moves) [current move type only]": -np.array([e["moves"].count("U2") for e in eps.values()]),
    }
    rows = []
    for name, v in feats.items():
        a, p = auc(v[y == 1], v[y == 0])
        rows.append([name, f"{a:.2f}", f"{p:.3f}", f"{np.median(v[y == 1]):+.3f}", f"{np.median(v[y == 0]):+.3f}"])
    print(md(["feature (higher = predicted pass)", "AUC", "p", "median, pass (n=%d)" % y.sum(),
              "median, fail (n=%d)" % (len(y) - y.sum())], rows))
    print()
    rows = []
    for name, cols in [("t0 offset + m (critic sees)", ["-(t0 offset) [critic sees]", "-(misalignment bound m) [critic sees]"]),
                       ("C_1 + C_2 (critic-missing)", ["C_1 + C_2 (after move 2)"]),
                       ("C*_1 + C*_2 (critic-missing, wrap-free)", ["C*_1 + C*_2 (after move 2, U2 wrap steps removed)"]),
                       ("t0 offset + m + C*_1 + C*_2", ["-(t0 offset) [critic sees]",
                                                       "-(misalignment bound m) [critic sees]",
                                                       "C*_1 + C*_2 (after move 2, U2 wrap steps removed)"])]:
        X = np.column_stack([feats[c] for c in cols])
        X = (X - X.mean(0)) / X.std(0)
        b, se = logit_fit(X, y.astype(float))
        rows.append([name, ", ".join(f"{bb:+.2f} ({s:.2f})" for bb, s in zip(b[1:], se[1:])), f"{loo_auc(X, y):.2f}"])
    print(md(["logistic model, B0, n=33 (standardised features)", "coef (Wald SE)", "leave-one-out AUC"], rows))
    print()

    print("## X4-E. Training log (episodes.csv): pass vs. sequence composition and m (FACT counts; fits INFERENCE)\n")
    rows_csv = list(csv.DictReader(TRAIN_CSV.open()))
    rows_csv = [r for r in rows_csv if not r.get("void")]
    out = []
    for phase in ("prefill", "train"):
        rr = [r for r in rows_csv if r["phase"] == phase]
        for key, f in [("all", lambda mv: True), ("0 U2", lambda mv: mv.count("U2") == 0),
                       ("1 U2", lambda mv: mv.count("U2") == 1), ("2-3 U2", lambda mv: mv.count("U2") >= 2),
                       ("move 1 = U2", lambda mv: mv[0] == "U2"), ("move 1 != U2", lambda mv: mv[0] != "U2")]:
            sel = [r for r in rr if f(r["moves"].split())]
            k = sum(r["g2_pass"] == "True" for r in sel)
            if sel:
                lo, hi = stats.binomtest(k, len(sel)).proportion_ci(method="wilson")
                out.append([phase, key, len(sel), k, f"{100 * k / len(sel):.0f} % [{100 * lo:.0f}, {100 * hi:.0f}]"])
    print(md(["phase", "sequences", "n", "pass", "pass rate, Wilson 95 %"], out))
    print()
    rows = []
    for phase in ("prefill", "train"):
        rr = [r for r in rows_csv if r["phase"] == phase]
        yy = np.array([r["g2_pass"] == "True" for r in rr], float)
        X = np.column_stack([[float(r["mis_bound_deg"]) for r in rr],
                             [r["moves"].split().count("U2") for r in rr],
                             [float(r["timesteps"]) / 1e4 for r in rr]])
        if phase == "prefill":
            X = X[:, :2]
        Xs = (X - X.mean(0)) / X.std(0)
        b, se = logit_fit(Xs, yy)
        names = ["m", "n U2", "timesteps"][:X.shape[1]]
        rows.append([phase, len(yy), ", ".join(f"{n} {bb:+.2f} ({s:.2f})" for n, bb, s in zip(names, b[1:], se[1:])),
                     f"{loo_auc(Xs, yy.astype(int)):.2f}"])
    print(md(["phase", "n", "logistic coef on standardised features (Wald SE); + = more passes", "LOO AUC"], rows))
    print()
    # the same sequence split in the pilot evaluations
    out = []
    for arm, eps in data.items():
        for key, f in [("move 1 = U2", lambda mv: mv[0] == "U2"), ("move 1 != U2", lambda mv: mv[0] != "U2"),
                       ("0-1 U2", lambda mv: mv.count("U2") <= 1), ("2-3 U2", lambda mv: mv.count("U2") >= 2)]:
            sel = [e for e in eps.values() if f(e["moves"])]
            k = sum(e["pass"] for e in sel)
            out.append([arm, key, len(sel), k])
    print(md(["arm (pilot seeds)", "sequences", "n", "pass"], out))
    print()
    for pol in ("SAC30k", "SAC50k"):
        t = np.zeros((2, 2), int)
        for s, e in data[pol].items():
            if data["B0"][s]["pass"]:
                t[int(e["moves"][0] == "U2"), int(e["pass"])] += 1
        p = stats.fisher_exact(t).pvalue
        print(f"- {pol}, B0-pass seeds only: move 1 = U2: {t[1, 1]}/{t[1].sum()} still pass; move 1 != U2: "
              f"{t[0, 1]}/{t[0].sum()} still pass; Fisher exact p = {p:.3f}.")
    print()


def main() -> None:
    data = {arm: load_arm(d) for arm, d in ARMS.items()}
    print("# X1 / X4 tables (generated by x1_x4_records.py; UNSCORED pilot records)\n")
    x1(data)
    x4(data)


if __name__ == "__main__":
    main()
