"""Real gaps along every arm path of compiled plans, beside the planner's own limits (P-239). One command for G6's long plans and G4's scored plans (UNSCORED; PROPOSAL; 2026-12-24).

  python -B gap_check.py --code CHECKOUT --known FILE [FILE ...] --out NEW_FILE.json --plans PLAN.json [PLAN.json ...]

  ... --counted ...                                        for plans that will count: the list must also name the turns of every cube and the commit it was made at
  python -B gap_check.py --make-list LIST.json --plans PLAN.json [PLAN.json ...]          writes such a list; to be made in the same step as the plans, and committed at once

CHECKOUT: has the robot model and G4's files; only read. FILE: says which plan has which SHA-256: a run's MANIFEST.json, a trial list, a compile summary of g6_compile.py, a camera solve's START.json, or the
output of ``sha256sum`` made when the plans were compiled.

It measures nothing in a way of its own: the measuring program is D62's ``clearance_remeasure.py`` and the limits are those of its report, both byte for byte as at 228aa114 and compared with their hashes
before use. Static geometry only: positions and distances, any ``mj_step`` raises an error.

**A plan must be complete and genuine before its gaps count** (review 298c1b51, G1). Three questions, and a plan that fails one is not measured at all:
  1. is it whole? Its operations are those of its own steps, one for one; the steps hang together (holder, grasp, orientation of the cube, the face that is turned); its turns are the ones it names
  2. does it fit together? Joints, grasp points and names of grasps say the same thing three times. Forward kinematics compares them for everything that is flown (genuine plans: 0.011 mm at most)
  3. is it the one that is meant? Its SHA-256 is the one that ``--known`` names

Then one word for every plan, the worst first:
  TOUCHES        a path has a real gap of 0 or less
  NOT_MEASURED   not whole, not genuine, not known, or not completely measured; also: compiled with another model than the one measured with. **Never "ok".**
  NEAR           a real gap below 5 mm. The arms miss their path by 1 to 2 mm and more, so a contact is likely
  BELOW          a real gap below the planner's own limit: 15 mm transits (10 mm of an arm to itself), 10 mm carries, the stand included; see ``clearance_report.limit``
  OK             every path measured, nothing below a limit
Judged is the grip depth that is flown (``--hold c1``, one layer); what lies below a limit at the other depth only is listed, not judged. Paths that the compiler does not look at have the limit "no contact".

Exit code: 0 all ok, 11 below, 12 near, 13 touches, 14 not measured, 15 refused, 16 crashed. 1 and 2 are left to Python itself (a crash before the program runs, a wrong command line) and never mean a result.
The output names gaps, operations and parts, never a move. **What a result means for a plan is not decided here:** GAP_RULE_PROPOSAL_2026-12-24.md.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import re
import resource
import subprocess
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
D62 = HERE.parent / "D62_g4_repairs"
TOOLS = {"clearance_remeasure": "e1d1da4d42f648db79c2e1a443663565f2de9adbe40049441bd03d49c29b67fd", "clearance_report": "be5e8fde425b115af624cb0cacc67071f7c33c0697bcf37bf4f8cddd80b930e5"}
MIN_MB, MOST_MB = 5000, 1500
STORED_TOL_MM = 0.01                    # the compiler's own values, worked out again, against those in the plan (228aa114: 0.0005 mm at most)
NEAR_MM = 5.0
OK, BELOW, NEAR, TOUCHES, NOT_MEASURED = "OK", "BELOW", "NEAR", "TOUCHES", "NOT_MEASURED"
CODE = {OK: 0, BELOW: 11, NEAR: 12, TOUCHES: 13, NOT_MEASURED: 14}
WORST = (TOUCHES, NOT_MEASURED, NEAR, BELOW, OK)
REFUSED, CRASHED = 15, 16
TOL_MM, TOL_DEG, TOL_RAD, SAME = 0.05, 0.01, 0.05, 1e-9            # genuine plans (all 28 of D10, PR2, PR3): 0.011 mm, 0.0006 degrees, 0.0066 rad (the compiler allows 0.05), 0
START_GRASP, START_R = "COAX-p97:n-x:y+y", ((0, 0, 1), (1, 0, 0), (0, 1, 0))          # the planner's one start (planner.py, compile.py)
FACE = {"U": (0, 0, 1), "D": (0, 0, -1), "R": (1, 0, 0), "L": (-1, 0, 0), "F": (0, -1, 0), "B": (0, 1, 0)}          # in the cube's frame, as rubiknetic.cube_logic
QUARTERS = {"": 1, "2": 2, "'": 3}
SIDE = {"+x": (1, 0, 0), "+y": (0, 1, 0), "-y": (0, -1, 0)}
COARSE = "carry, only the compiler's 37 points"
DEPTHS = ("c1", "straddle")


def tool(name: str):
    """D62's program, unchanged, or an error."""
    f = D62 / f"{name}.py"
    if hashlib.sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != TOOLS[name]:
        raise RuntimeError(f"{f.name} is not the version of 228aa114")
    spec = importlib.util.spec_from_file_location(name, f)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---- is the plan whole and genuine? ------------------------------------------------------------------------------------------------------------------------
def _no(x):
    raise ValueError(f"{x} is no number")


def _once(pairs):
    d = dict(pairs)
    if len(d) != len(pairs):
        raise ValueError("a name twice")
    return d


def read_plan(raw: bytes):
    return json.loads(raw, parse_constant=_no, object_pairs_hook=_once)


def _odd_numbers(x) -> bool:
    if isinstance(x, dict):
        return any(map(_odd_numbers, x.values()))
    return any(map(_odd_numbers, x)) if isinstance(x, list) else isinstance(x, float) and not math.isfinite(x)


def _times(R, v) -> tuple:
    return tuple(round(sum(a * b for a, b in zip(row, v))) for row in R)


def _near(a, b, tol=SAME) -> bool:
    """Two lists of numbers, or lists of lists, of the same form."""
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_near(x, y, tol) for x, y in zip(a, b))
    return isinstance(a, (int, float)) and isinstance(b, (int, float)) and abs(a - b) <= tol


def whole(p) -> list[str]:
    """Question 1: the plan's operations against its own steps, and the steps against each other. No MuJoCo."""
    if not isinstance(p, dict) or not isinstance(p.get("ops"), list) or not p["ops"] or not isinstance(p.get("steps"), list):
        return ["no operations, or no steps to compare them with"]
    if "fail" not in p or p["fail"] is not None:
        return ["the compiler did not say that it is complete (the field 'fail' must be there and empty)"]
    if _odd_numbers(p):
        return ["a value is no number"]
    ops, steps, why = p["ops"], p["steps"], []
    if len(ops) != len(steps):
        why.append(f"{len(ops)} operations for {len(steps)} steps")
    holder, grasp, R, turns, count = "A", START_GRASP, [list(r) for r in START_R], [], {"handoff": 0, "reorient": 0}
    for i, s in enumerate(steps):
        try:
            e, kind = [x if isinstance(x, int) else str(x) for x in s["edge"]], s["kind"]
            if kind == "turn":
                want, m = {"op": "turn", "move": s["move"], "side": s["face_dir"], "A_gid": e[1]}, s["move"]
                turns.append(m)
                if holder != "A" or grasp != e[1] or m[1:] not in QUARTERS or e[3] != QUARTERS[m[1:]]:
                    why.append(f"step {i}: a turn that does not follow from the step before")
                if _times(R, FACE[m[0]]) != SIDE[s["face_dir"]]:
                    why.append(f"step {i}: the named face does not point to {s['face_dir']}")
            elif kind == "handoff":
                count[kind] += 1
                _, a, ga, b, gb = e
                want = {"op": "b_receive", "A_gid": ga, "B_gid": gb} if (a, b) == ("A", "B") else {"op": "a_receive", "A_gid": gb, "B_gid": ga}
                if (a, ga) != (holder, grasp) or {a, b} != {"A", "B"}:
                    why.append(f"step {i}: a handoff that does not follow from the step before")
                holder, grasp = b, gb
            elif kind == "reorient":
                count[kind] += 1
                want = {"op": "carry", "A_gid": e[3]}
                if (holder, grasp) != ("A", e[2]) or e[1] != "A" or not _near(s["R_before"], R):
                    why.append(f"step {i}: a carry that does not follow from the step before")
                grasp, R = e[3], s["R_after"]
            else:
                why.append(f"step {i}: unknown kind {kind!r}")
                continue
            if i < len(ops):
                off = [k for k, v in want.items() if ops[i].get(k) != v]
                pl = ops[i]["plan"]
                if pl.get("fail") is not None or want["op"] != "b_receive" and not pl.get("chosen") or want["op"] == "b_receive" and pl.get("ok") is not True:
                    off.append("not compiled")
                names = {"turn": ("turn_grasp", e[2]), "b_receive": ("recv", e[-1]), "a_receive": ("to", e[-1]), "carry": ("to", e[-1])}[want["op"]]
                if pl.get(names[0]) != names[1]:
                    off.append(names[0])
                if off:
                    why.append(f"operation {i} is not that of step {i}: {off}")
        except (KeyError, TypeError, ValueError, IndexError, AttributeError) as x:
            why.append(f"step or operation {i} has not the form of a compiled plan ({type(x).__name__}: {x})")
    try:
        if " ".join(turns) != p["meta"]["moves"]:
            why.append("the turns of the steps are not those that the plan names")
        if [count["handoff"], count["reorient"]] != list(p["plan_cost"]):
            why.append("handoffs and carries are not those that the plan counts")
    except (KeyError, TypeError) as x:
        why.append(f"the plan does not name its turns or its cost ({type(x).__name__}: {x})")
    return why


def fits(p: dict, M) -> list[str]:
    """Question 2: everything that is flown, by forward kinematics against the grasps that it names, and each posture against the one before. Asked only for a whole plan."""
    import numpy as np
    c, TT, RC, CP, why = M.c, M.TT, M.RC, M.CP, []
    roll = CP.LY.ROLL180

    def angle(A, B):
        return float(np.degrees(np.arccos(np.clip((np.trace(np.asarray(A).T @ np.asarray(B)) - 1) / 2, -1, 1))))

    def at(arm, q, p_, R_, what, i):
        """The joints ``q`` put the hand of ``arm`` there."""
        q = np.array(q, float)
        a, b = TT.fk(c.mA, c.dA, q) if arm == "A" else TT.fk(c.mB, c.dB, q)
        x, y = RC.to_base(arm, np.asarray(p_, float), np.asarray(R_, float), CP.L)
        off, turned = 1e3 * float(np.linalg.norm(a - x)), angle(b, y)
        if not (off <= TOL_MM and turned <= TOL_DEG):
            why.append(f"operation {i}: {what}: the joints are {off:.3f} mm and {turned:.3f} degrees away")

    def same(a, b, what, i, tol=SAME):
        if not _near(np.asarray(a, float).tolist(), np.asarray(b, float).tolist(), tol):
            why.append(f"operation {i}: {what} do not agree")

    def lines(arm, W, n, i):
        """A way is two straight lines of ``n`` points each, without turning the hand, with a free move between them; arm A may go through one point above the cube."""
        W = np.array(W, float)
        if W.ndim != 2 or W.shape[1] != 7 or len(W) not in ((2 * n, 2 * n + 1) if arm == "A" else (2 * n,)):
            why.append(f"operation {i}: the way has not {2 * n} points")
            return
        m, d = (c.mA, c.dA) if arm == "A" else (c.mB, c.dB)
        if len(W) == 2 * n + 1:
            at("A", W[n], [CP.L / 2, 0, CP.HC + CP.TP.OVER_Z], [[1, 0, 0], [0, -1, 0], [0, 0, -1]], "the point above the cube", i)
        for part in (W[:n], W[-n:]):
            K = [TT.fk(m, d, q) for q in part]
            X = np.array([k[0] for k in K])
            off = 1e3 * float(np.abs(X - np.linspace(X[0], X[-1], n)).max())
            if off > TOL_MM or max(angle(K[0][1], k[1]) for k in K) > TOL_DEG or abs(np.linalg.norm(X[-1] - X[0]) - TT.VIA) * 1e3 > TOL_MM:
                why.append(f"operation {i}: a point of the way lies {off:.3f} mm beside its line, or the line is not {1e3 * TT.VIA:.0f} mm long")
    n = next(len(v) for v in c.outs.values())
    q, nom = np.array(c.sol["A"]["q"], float), {"kind": "fk", "q": np.array(c.sol["A"]["q"], float).tolist()}
    for i, o in enumerate(p["ops"]):
        try:
            pl, ch = o["plan"], o["plan"].get("chosen")
            if o["op"] == "carry":
                s = p["steps"][i]
                Qc = np.array(s["R_after"], float) @ np.array(s["R_before"], float).T
                W, C = np.array(ch["waypoints"], float), c.G["C"]
                same(pl["Qc"], Qc, "turn of the cube and step", i, 1e-6), same(W[0], q, "beginning of the carry and arm A's posture", i)
                same(ch["q_end"], W[-1], "end of the carry and its last point", i), same(o["nomA"]["q"], W[-1], "end of the carry and arm A's nominal posture", i)
                p0, R0 = TT.fk(c.mA, c.dA, W[0])
                p1, R1 = TT.fk(c.mA, c.dA, W[-1])
                if angle(R1, Qc @ R0) > TOL_DEG:
                    why.append(f"operation {i}: the carry does not turn the cube as its step says")
                whole_ = angle(R1, R0)
                for j, w in enumerate(W):
                    a, b = TT.fk(c.mA, c.dA, w)
                    off, part = 1e3 * float(np.linalg.norm(b @ R0.T @ (C - p0) + a - C)), angle(b, R0)
                    if off > TOL_MM or abs(part - whole_ * j / (len(W) - 1)) > 0.05:
                        why.append(f"operation {i}: point {j} of the carry moves the cube's centre by {off:.3f} mm, or lies at {part:.2f} degrees")
                        break
                if len(W) != 37:
                    why.append(f"operation {i}: the carry has not 37 points")
                q, nom = W[-1], o["nomA"]
            elif o["op"] == "a_receive":
                g, pg, Rg = c.grasps[ch["gid"]], np.array(ch["p_grasp"], float), np.array(ch["R_grasp"], float)
                if o["A_gid"] not in (ch["gid"], CP._roll(ch["gid"])):
                    why.append(f"operation {i}: another grasp than the step's")
                same(pg, g["p"], "grasp point and grasp", i, 1e-6), same(Rg, g["R"], "direction and grasp", i, 1e-6)
                same(pl["qA_start"], q, "beginning and arm A's posture", i), same(ch["waypoints"][0], pl["qA_retreat"], "way and arm A's way back", i)
                same(ch["waypoints"][-1], ch["q_app"], "end of the way and place before the grasp", i, TOL_RAD)
                a, b = TT.fk(c.mA, c.dA, q)
                at("A", pl["qA_retreat"], a - RC.APPROACH * b[:, 2], b, "arm A's way back", i), at("A", ch["q_grasp"], pg, Rg, "arm A's grasp", i)
                at("A", ch["q_app"], pg - RC.APPROACH * Rg[:, 2], Rg, "place before arm A's grasp", i), lines("A", ch["waypoints"], n, i)
                for k, dep in TT.DEPTHS.items():
                    same(pl["qB"][k], c.b_conf(o["B_gid"], dep)["q"], "arm B's posture and its grasp", i, 1e-6)
                same(o["nomA"]["p"], pg, "arm A's nominal place and grasp point", i), same(o["nomA"]["R"], Rg, "arm A's nominal direction and grasp", i)
                q, nom = np.array(ch["q_grasp"], float), o["nomA"]
            else:
                if o["nomA"] != nom:
                    why.append(f"operation {i}: arm A's nominal place is not the one of the operation before")
                if o["op"] == "b_receive":
                    if not c.b_conf(o["B_gid"], TT.DEPTHS["c1"]) or o["pad_axis"] != o["B_gid"].rsplit(":", 1)[1][-1]:
                        why.append(f"operation {i}: arm B's grasp and its pads do not agree")
                elif o["side"] == "+x":
                    L = c.b_line(c.q_pre, c.p_pre, c.Rh, c.grasps[pl["turn_grasp"]]["p"] + (CP.TU.INSERTION_U - TT.DEPTHS["c1"]) * np.array([1.0, 0, 0]))
                    same(ch["q_grasp"], L[-1], "arm B's joints and its grasp", i, 1e-6)
                else:
                    g = c.grasps[ch["gid"]]
                    if pl["turn_grasp"] not in (ch["gid"], CP._roll(ch["gid"])):
                        why.append(f"operation {i}: another grasp than the step's")
                    pg = g["p"] + (CP.TU.INSERTION_U - CP.TN.DEPTH) * (-g["R"][:, 2])
                    same(ch["p_grasp"], pg, "grasp point and grasp", i, 1e-6), same(ch["R_grasp"], g["R"], "direction and grasp", i, 1e-6), same(pl["qA"], q, "arm A's posture", i)
                    at("B", ch["q_grasp"], pg, g["R"], "arm B's grasp", i), at("B", ch["q_app"], pg - RC.APPROACH * g["R"][:, 2], g["R"], "place before arm B's grasp", i)
                    same(ch["waypoints"][0], c.q_pre, "way and arm B's pre-grasp", i, 1e-6), same(ch["waypoints"][-1], ch["q_app"], "end of the way and place before the grasp", i, TOL_RAD)
                    lines("B", ch["waypoints"], n, i)
        except (KeyError, TypeError, ValueError, IndexError, AttributeError) as x:
            why.append(f"operation {i} has not the form of a compiled one ({type(x).__name__}: {x})")
        if len(why) > 20:
            break
    return why


COMMIT = re.compile(r"([0-9a-f]{40})(\+smoke)?")          # a manifest writes "+smoke"; "+changed" (g6_compile.py: the checkout had changes) is no commit


def origin(files: list) -> list[dict]:
    """[{"file", "sha256", "commit" or None}] of the lists themselves, for the output: afterwards somebody must be able to say which version was used (second look, G6)."""
    out = []
    for f in files:
        raw = Path(f).read_bytes()
        try:
            d = json.loads(raw)
        except ValueError:
            d = {}
        c = (d.get("commit") or (d.get("meta") if isinstance(d.get("meta"), dict) else {}).get("commit")) if isinstance(d, dict) else None
        m = COMMIT.fullmatch(str(c))
        out.append({"file": str(f), "sha256": hashlib.sha256(raw).hexdigest(), "commit": m.group(1) if m else None})
    return out


MODEL = "third_party_cad/robot/generated/xarm7_g2_1305+"      # .xml, _gripper_calibration.json; git does not follow it, so no commit names it
MUST = tuple(f"experiments/{f}.py" for f in ("D17_real_holder_m7/hold", "D17_real_holder_m7/turn", "D18_two_arm_m7/layout", "D18_two_arm_m7/two_arm", "D22_face_reach/graph", "D22_face_reach/reach",
                                              "D26_handoff_pilot/tour_plan", "D26_handoff_pilot/transit", "D26_handoff_pilot/turn_plan", "D28_g4_planner/compile", "D28_g4_planner/planner",
                                              "D33_edge_precheck/precheck", "P2_robot_model/build_model")) + ("src/rubiknetic/cube_physics/m1_model.py",)       # all geometry programs of results/g6_compiler_files_2026-12-25.json (a test compares)


def text_sha(f: Path) -> str:
    return hashlib.sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def versions(repo: Path) -> dict:
    """{"mujoco": version, "robot_model_sha256": one hash over the robot model, its calibration and every mesh it names}; None for what is not there. MuJoCo is not loaded for it."""
    import importlib.metadata as md
    try:
        mj = md.version("mujoco")
    except md.PackageNotFoundError:
        mj = None
    try:
        xml, more = Path(repo) / f"{MODEL}.xml", Path(repo) / f"{MODEL}_gripper_calibration.json"
        text = xml.read_text(encoding="utf-8")
        folder = xml.parent / (re.search(r'meshdir="([^"]+)"', text) or [0, "."])[1]
        files = [xml, more, *(folder / m for m in sorted(set(re.findall(r'<mesh[^>]*file="([^"]+)"', text))))]
        model = hashlib.sha256("".join(hashlib.sha256(f.read_bytes()).hexdigest() for f in files).encode()).hexdigest()
    except OSError:
        model = None
    return {"mujoco": mj, "robot_model_sha256": model}


def made_with(code: Path) -> dict:
    """What measured (review 27331c66, G2): this program, MuJoCo, the robot model, and every program file that was loaded from ``code``, with its commit."""
    code, loaded = Path(code).resolve(), set()
    for m in list(sys.modules.values()):
        f = getattr(m, "__file__", None)
        if f and Path(f).resolve().is_relative_to(code):
            loaded.add(Path(f).resolve())
    try:
        commit = commit_of(code)
    except ValueError as e:
        commit = f"none: {e}"
    return {"gap_check_sha256": text_sha(__file__), "code_commit": commit, "code_files_sha256": {f.relative_to(code).as_posix(): text_sha(f) for f in sorted(loaded)}, **versions(code)}


def made_with_problems(made, summary: dict, repo: Path) -> list[str]:
    """Is it the program of today, and are robot model and MuJoCo those that compiled the plans? The commit of ``--code`` must be one that exists without changes; it may be a later one than that of the plans,
    because what matters is compared file by file."""
    if not isinstance(made, dict) or not {"gap_check_sha256", "code_commit", "code_files_sha256", "mujoco", "robot_model_sha256"} <= set(made):
        return ["it does not say with which program, robot model and MuJoCo it was measured"]
    want, p = (summary.get("meta") or {}).get("compiled_with") or {}, []
    if made["gap_check_sha256"] != text_sha(__file__):
        p.append("made with another gap_check.py")
    if not COMMIT.fullmatch(str(made["code_commit"])):
        p.append(f"the measured code has no commit ({made['code_commit']})")
    for k in ("mujoco", "robot_model_sha256"):
        if not want.get(k) or made[k] != want[k]:
            p.append(f"{k}: the plans were compiled with {want.get(k)}, measured with {made[k]}")
    files = made["code_files_sha256"]
    p += [f"{f} is not among the files it was measured with" for f in MUST if f not in files]
    p += [f"measured with another {f}" for f, h in files.items() if not (Path(repo) / f).is_file() or text_sha(Path(repo) / f) != h]
    return p


def commit_of(folder: Path) -> str:
    """The commit of the checkout that holds ``folder``; ``ValueError`` without git or with changed files that git follows."""
    where = Path(folder).resolve()
    for exe in ("git.exe", "git") if str(where).startswith("/mnt/") else ("git",):          # FACT: on a Windows disk git of WSL needs minutes for "status", git.exe a moment
        try:
            root = str(where) if exe == "git" else subprocess.run(["wslpath", "-w", str(where)], capture_output=True, text=True, check=True).stdout.strip()
            commit, changed = (subprocess.run([exe, "--no-optional-locks", "-c", "safe.directory=*", "-C", root, *a], capture_output=True, text=True, check=True).stdout.strip()
                               for a in (("rev-parse", "HEAD"), ("status", "--porcelain", "--untracked-files=no")))
        except (OSError, subprocess.CalledProcessError):
            continue
        if changed:
            raise ValueError("files that git follows are changed: the plans belong to no commit")
        return commit
    raise ValueError("git does not say at which commit the plans were made")


def not_tied(name: str, known: dict, lists: list) -> list[str]:
    """For plans that count: what the list lacks. ``name``: as in ``known``."""
    k = known.get(name)
    if k is None:
        return []                                                              # ``meant`` says so
    at = next(x["commit"] for x in lists if x["file"] == k["from"])
    return ([] if k["moves"] else ["the list does not name the turns of this cube"]) + ([] if at else ["the list does not name the commit it was made at"])


def make_list(plans: list, out: Path) -> dict:
    """{"commit", "plans": [{"file", "sha256", "moves"}]}. The commit is asked for where the plans lie; without git, or with changed files there that git follows, there is no list."""
    commit = commit_of(plans[0].resolve().parent)
    rows = [{"file": f.name, "sha256": hashlib.sha256(f.read_bytes()).hexdigest(), "moves": read_plan(f.read_bytes())["meta"]["moves"]} for f in plans]
    d = {"what": "compiled plans with their SHA-256 and turns, made with gap_check.py --make-list", "commit": commit, "plans": rows}
    with open(out, "x", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(d, indent=1) + "\n")
    return d


def known_plans(files: list) -> dict:
    """{name of the plan file, or folder/name: {"sha256", "moves" or None, "from"}} from every list that names plans with their hashes. Two different hashes for one name: an error."""
    out: dict = {}

    def add(name, sha, moves, src):
        if not re.fullmatch(r"[0-9a-f]{64}", str(sha)):
            raise ValueError(f"{src}: no SHA-256 for {name}")
        old = out.get(name)
        if old and old["sha256"] != sha:
            raise ValueError(f"{name} has two different SHA-256 in {old['from']} and {src}")
        if old and old["moves"] and moves and old["moves"] != moves:
            raise ValueError(f"{name} is for two different cubes in {old['from']} and {src}")
        named[0] += 1
        out[name] = {"sha256": sha, "moves": moves or (old or {}).get("moves"), "from": old["from"] if old and old["moves"] and not moves else str(src)}
    for f in files:
        f, text = Path(f), Path(f).read_text(encoding="utf-8")
        named = [0]
        try:
            d = json.loads(text)
        except ValueError:
            for line in text.splitlines():                                     # sha256sum
                m = re.fullmatch(r"([0-9a-f]{64}) [ *](.+)", line.strip())
                if not m:
                    raise ValueError(f"{f}: neither a list that is known here nor the output of sha256sum") from None
                add(Path(m.group(2)).name, m.group(1), None, f)
            d = {}
        if isinstance(d, dict):
            for t in d.get("plans") if isinstance(d.get("plans"), list) else []:         # --make-list
                add(Path(t["file"]).name, t["sha256"], t["moves"], f)
            for t in d.get("trials") or []:
                if isinstance(t, dict) and t.get("plan") and t.get("plan_sha256"):
                    add(Path(t["plan"]).name, t["plan_sha256"], t.get("sequence") or t.get("solution"), f)
            for name, sha in (d.get("artifacts") or {}).items():
                if "/compiled/" in name:
                    add(Path(name).name, sha, None, f)
            for name, sha in (d.get("plan_files_sha256") or {}).items():       # g6_compile.py
                add(Path(name).name, sha, next((r.get("moves") for r in d.get("records") or [] if name == f"seq_{r.get('seed')}.json"), None), f)
            if d.get("plan_sha256") and "ticket" in d:                         # the start of a camera solve; its plan lies beside it
                add(f"{f.resolve().parent.name}/plan.json", d["plan_sha256"], d.get("solution"), f)
        if not named[0]:
            raise ValueError(f"{f} names no plan with its SHA-256")
    return out


def meant(f: Path, raw: bytes, p, known: dict) -> list[str]:
    """Question 3."""
    k = known.get(f"{f.resolve().parent.name}/{f.name}") or known.get(f.name)
    if k is None:
        return ["nobody names this plan: its SHA-256 is in none of the lists given with --known"]
    out = [] if hashlib.sha256(raw).hexdigest() == k["sha256"] else [f"another file than the one in {Path(k['from']).name}: the SHA-256 differs"]
    meta = p.get("meta") if isinstance(p, dict) else None
    if k["moves"] and (meta if isinstance(meta, dict) else {}).get("moves") != k["moves"]:
        out.append(f"made for another cube than the one in {Path(k['from']).name}")
    return out


# ---- judging: no MuJoCo ------------------------------------------------------------------------------------------------------------------------------------
def expected(op: dict) -> list[tuple]:
    """(path, depth) of every row that the measuring program must give for this operation."""
    if op["op"] == "a_receive":
        return [(p, k) for k in DEPTHS for p in ("transit", "A leaves its old grasp", "A goes to its new grasp")]
    if op["op"] == "carry":
        return [(p, k) for k in DEPTHS for p in ("carry", COARSE)]
    if op["op"] == "b_receive":
        return [("B's line to its grasp", k) for k in DEPTHS]
    way = ("B's line to the turn",) if op["side"] == "+x" else ("B leaves its pre-grasp", "B's way to the turn", "B goes in", "B's last 40 mm to the turn")
    return [(p, None) for p in (*way, "turn")]


def in_plan(op: dict, path: str, depth) -> dict | None:
    """The compiler's values that the measuring program copies into this row, taken from the plan itself (review 27331c66, G3)."""
    p, ch = op.get("plan") or {}, (op.get("plan") or {}).get("chosen") or {}
    if op["op"] == "a_receive":
        return ch["per_class_min"] if path == "transit" else None
    if op["op"] == "carry":
        return {**ch["per_class"], "robot_stand": ch.get("stand_clear_no_hull_m")}
    if op["op"] == "b_receive":
        return p["line_min"][depth]
    if path == "turn":
        most = 180 if op["move"].endswith("2") else 90
        return {"sweep": min(v for a, v in p["turn_check"]["sweep_min_clear_m"].items() if abs(int(a)) <= most)}
    return p["approach_line_min"] if path == "B's line to the turn" else {"clear_m": ch["clear_m"]} if path == "B's way to the turn" else None


def of_another_plan(ops: list, rows: list) -> list[str]:
    out = []
    for r in rows:
        if r.get("no_ik"):
            continue
        try:
            op = ops[r["op"]]
            same = r["op"] >= 0 and r["kind"] == op["op"] and r.get("side") == op.get("side") and r.get("stored") == in_plan(op, r["path"], r.get("hold"))
        except (KeyError, IndexError, TypeError, ValueError):
            same = False
        if not same:
            out.append(f"operation {r['op']}, {r['path']}: the row does not belong to this plan")
    return out


def stored_differences(rows: list, block: tuple) -> list[float]:
    """Millimetres between the compiler's values worked out again and those that the plan holds; as in ``clearance_report.main``."""
    out, both = [], {}
    for r in rows:
        if r["path"] in ("transit", COARSE, "carry"):        # stored as the smaller value of both depths. The stand's value comes from the compiler's fine sweep, the others from its 37 points
            both.setdefault((r["op"], r["path"]), []).append(r)
        else:
            out += [abs(r["believed_mm"][c] - 1e3 * r["stored"][c]) for c in block if (r.get("stored") or {}).get(c) is not None]
    for (_, path), L in both.items():                        # the measuring program ends at 60 mm
        out += [abs(min(x["believed_mm"][c] for x in L) - min(1e3 * L[0]["stored"][c], 60.0)) for c in (("robot_stand",) if path == "carry" else block)]
    return out


def judge(ops: list, rows: list, hold: str, report) -> dict:
    """``rows``: as the measuring program gives them, each with the number of its operation."""
    why, below, near, touches, other, least = [], [], [], [], [], None
    for i, op in enumerate(ops):
        have = [(r["path"], r.get("hold")) for r in rows if r["op"] == i]
        why += [f"operation {i} ({op['op']}): {p}{f', {k}' if k else ''} is missing" for p, k in expected(op) if (p, k) not in have]
        if len(have) != len(set(have)):
            why.append(f"operation {i}: a path twice")
    why += of_another_plan(ops, rows)[:3]
    good = []
    for r in rows:
        if r.get("no_ik"):
            why.append(f"operation {r['op']}: {r['path']}: no joints found")
        elif any(not isinstance(v, (int, float)) or not math.isfinite(v) for which in ("believed_mm", "real_mm") for v in (r[which].get(c) for c in (*report.BLOCK, "robot_stand"))):
            why.append(f"operation {r['op']}: {r['path']}: a value is no number")
        else:
            good.append(r)
    for r in good:
        if r["path"] == COARSE:
            continue
        flown = r.get("hold") in (None, hold)
        for c in (*report.BLOCK, *(("robot_stand",) if r["path"] == "carry" else ())):
            v, lim = r["real_mm"][c], report.limit(r["path"], c)
            x = {"operation": r["op"], "path": r["path"], "depth": r.get("hold"), "class": c, "real_mm": v, "believed_mm": r["believed_mm"][c], "limit_mm": lim, "parts": ((r.get("where") or {}).get(c) or {}).get("parts")}
            if flown and (least is None or v < least["real_mm"]):
                least = x
            if v <= 0 or v < max(lim, NEAR_MM):
                (other if not flown else touches if v <= 0 else near if v < NEAR_MM else below).append(x)
    try:
        d = stored_differences(good, report.BLOCK)
        if not d:
            why.append("nothing to compare with the compiler's own values")
        elif max(d) > STORED_TOL_MM:
            why.append(f"another model than the plan was compiled with: the compiler's own values differ by up to {max(d):.3f} mm")
    except (KeyError, TypeError) as e:
        d = []
        why.append(f"the plan does not hold the compiler's values ({type(e).__name__}: {e})")
    state = TOUCHES if touches else NOT_MEASURED if why else NEAR if near else BELOW if below else OK
    return {"state": state, "touches": touches, "not_measured": why, "near": near, "below": below, "other_depth": other, "least": least, "paths": sum(r["path"] != COARSE for r in good),
            "compared_with_the_plan": {"values": len(d), "largest_difference_mm": round(max(d), 6) if d else None}}


def test_problems(t: dict) -> list[str]:
    """The check of the check (``Measure.test``), against what 228aa114 found and what the shapes give by hand."""
    p, real = [], lambda k: t[k]["real"]  # noqa: E731
    try:
        if abs(real("pads of both arms on one face, 25 mm deep: 56.8 - 30 - 25 mm") - 1.95) > 0.02 or abs(real("the same, 30 mm deep: in each other") + 3.05) > 0.02:
            p.append("two pads do not have the gap that their sizes give")
        a, b = t["arm to table, from the mesh points and asked directly"]
        if abs(a - b) > 0.05:
            p.append("arm to table: the mesh's own points say something else")
        if any(abs(a - b) > 0.001 for a, b in t["with and without leaving pairs out by their spheres"].values()):
            p.append("leaving pairs out by their spheres changes a gap")
        n = t["random postures, class by class: collisions"]
        if n["only the contact list"] or not n["both see it"]:
            p.append("a collision that MuJoCo reports is not seen by the direct question")
    except (KeyError, TypeError, ValueError) as e:
        p.append(f"the check of the check is not complete ({type(e).__name__}: {e})")
    return p


def table(plans: dict) -> str:
    out = [f"{'plan':<28} {'result':<13} {'paths':>5} {'places':>6} {'least mm':>8}  where"]
    for name, r in plans.items():
        m = r.get("least") or {}
        out.append(f"{name[:28]:<28} {r['state']:<13} {r.get('paths', 0):>5} {sum(len(r.get(k, [])) for k in ('touches', 'near', 'below')):>6} {m.get('real_mm', float('nan')):>8.1f}  " + (
            f"operation {m['operation']}, {m['path']}, {m['class']}, {' - '.join(m['parts'] or [])}" if m else ""))
        out += [f"    {word}: operation {x['operation']}, {x['path']}, {x['class']}: real {x['real_mm']:.1f}, the compiler thought {x['believed_mm']:.1f}, limit {x['limit_mm']:g} ({' - '.join(x['parts'] or [])})"
                for word, L in (("TOUCHES", r.get("touches", [])), ("NEAR", r.get("near", [])), ("below", r.get("below", [])), ("other depth, not judged", r.get("other_depth", []))) for x in L]
        out += [f"    not measured: {w}" for w in r.get("not_measured", [])[:5]]
    return "\n".join(out)


def worst(plans: dict) -> str:
    states = {r["state"] for r in plans.values()}
    return next(s for s in WORST if s in states) if states else NOT_MEASURED


# ---- measuring ---------------------------------------------------------------------------------------------------------------------------------------------
def measure_plan(M, p: dict) -> list:
    """As ``clearance_remeasure.measure`` goes through one plan."""
    import numpy as np
    rows, q = [], np.array(M.c.sol["A"]["q"], float)
    for i, o in enumerate(p["ops"]):
        got, q = M.op(o, q)
        rows += [{"op": i, "kind": o["op"], "side": o.get("side"), **r} for r in got]      # no move: whoever checks scored plans sees gaps only
    return json.loads(json.dumps(rows))


def available_mb() -> int:
    return int(re.search(r"^MemAvailable:\s*([0-9]+)", Path("/proc/meminfo").read_text(), re.M).group(1)) // 1024


def check(files: list, known: dict, hold: str, M, report, test: list[str], out: Path, head: dict, lists: list | None = None) -> dict:
    """``M``: the measuring object, or None if ``test`` says that it cannot be trusted. The file is written again after every plan."""
    plans: dict = {}
    for f in files:
        t0, r, rows = time.monotonic(), None, []
        name = f.stem if f.stem not in plans else str(f)
        key = f"{f.resolve().parent.name}/{f.name}"
        tied = not_tied(key if key in known else f.name, known, lists) if lists is not None else []
        raw = b""
        try:
            raw = f.read_bytes()
            p = read_plan(raw)
            why = test or meant(f, raw, p, known) + tied + whole(p) or fits(p, M)
            if not why:
                rows = measure_plan(M, p)
                r = judge(p["ops"], rows, hold, report)
        except Exception as e:  # noqa: BLE001  (whatever goes wrong: this plan was not measured)
            why = [f"{type(e).__name__}: {e}"[:300]]
        r = r or {"state": NOT_MEASURED, "not_measured": why}
        plans[name] = {"file": str(f), "sha256": hashlib.sha256(raw).hexdigest() if raw else None, **r, "seconds": round(time.monotonic() - t0, 1), "rows": rows}
        out.write_text(json.dumps({**head, "result": worst(plans), "complete": len(plans) == len(files), "peak_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024), "plans": plans}) + "\n",
                       encoding="utf-8", newline="\n")
        print(f"{name}: {r['state']} ({plans[name]['seconds']} s)", flush=True)
    return plans


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--plans", nargs="+", type=Path, required=True)
    ap.add_argument("--known", nargs="+", type=Path)
    ap.add_argument("--code", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--counted", action="store_true", help="the plans will count: their list must name turns and commit")
    ap.add_argument("--make-list", type=Path, metavar="LIST.json")
    ap.add_argument("--hold", choices=DEPTHS, default="c1")
    a = ap.parse_args(argv)
    if a.make_list:
        try:
            d = make_list(a.plans, a.make_list)
        except (OSError, ValueError, KeyError, TypeError) as e:
            print("REFUSED:", e)
            return REFUSED
        print(f"{len(d['plans'])} plans listed at commit {d['commit']}. Commit {a.make_list} now.")
        return 0
    if not (a.known and a.code and a.out):
        ap.error("--known, --code and --out are needed")
    try:
        measuring, report, known = tool("clearance_remeasure"), tool("clearance_report"), known_plans(a.known)
        lists = origin(a.known)
    except (OSError, RuntimeError, ValueError) as e:
        print("REFUSED:", e)
        return REFUSED
    bad = f"{a.out} exists already" if a.out.exists() else f"the folder of {a.out} is not there" if not a.out.parent.is_dir() else f"less than {MIN_MB} MB available" if available_mb() < MIN_MB else None
    if bad:
        print("REFUSED:", bad)
        return REFUSED
    try:
        M = measuring.Measure(a.code)
        test = M.test()
        why = [f"check of the check: {x}" for x in test_problems(test)]
    except Exception as e:  # noqa: BLE001
        M, test, why = None, {}, [f"the measuring program does not run: {type(e).__name__}: {e}"[:300]]
    head = {"what": "real gaps of compiled plans; static geometry, no step (UNSCORED)", "tools": TOOLS, "code": str(a.code), "hold": a.hold, "counted": a.counted, "made_with": made_with(a.code) if M else None, "known": lists, "check_of_the_check": test}
    plans = check(a.plans, known, a.hold, M, report, why, a.out, head, lists if a.counted else None)
    print(table(plans))
    s, mb = worst(plans), resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    print(f"{s}: {sum(r['state'] == OK for r in plans.values())} of {len(plans)} plans ok; peak memory {mb:.0f} MB" + (f" (more than {MOST_MB})" if mb > MOST_MB else ""))
    return CODE[s]


def run(argv=None) -> int:
    """A crash has a code of its own: it must never look like a result (review G2)."""
    try:
        return main(argv)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        print("CRASHED: no result")
        return CRASHED


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.exit(run())
