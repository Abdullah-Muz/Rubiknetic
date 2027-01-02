"""D59 W-12: independent re-scorer of an S7 / S8b run folder (DEVELOPMENT; UNSCORED; revision 5, 2026-12-24).

Written from the plan text. It imports none of the other SCORING modules of this folder and none of ``rubiknetic.g5_scoring`` (static test).
**Shared with the verdict are two things that are judged, not scorers: the frozen reader (``frozen_reader``, which loads ``reading_log``) and the
sensor model (D47 ``sensor_noise``).** An error in one of them is made by both. Against a wrong letter stands H1, against a wrong slip number the
simulator's own slip in the frame file. From the rest of the project it takes only the cube tables ``cube_logic.CubieCube`` and ``parse``. Its own
parts:

  cube      facelets <-> cubie tables with this module's own facelet numbering (Kociemba)
  planning  the state used is chosen from the logged reading by its own rule; the turns must solve that state, and their number
            must be the smallest possible (own search, 3 turns from each side). It does NOT compute the robot plan again
  record    needed check points, images, evidence behind KNOWN and CONFIRM, rules of the monitor, words that tell the hidden turns
  frames    opens the frames of each tour with its own code, applies the noise again, runs the frozen reader and compares. The reader is the part
            that both scorers share: it is the thing that the plan freezes
  conditions  sensor setting, noise keys and time of every frame, calibration file, the simulator's slip, against the registered row of the list
  registered  pinned reader, executor, code and the witness on the remote branch (``rescore_form``, the second file of this scorer)
  audit     injection, catches, completion and wrong readings, from the raw records only
  robot     the robot's own record: its files, turns, reading, and the angles of arm A (``rescore_robot``, the third file of this scorer)
  reserve   which replacement tours had to exist

Not covered here (primary verdict only): hash chains of the run folder, attempt registry, byte-equality of the robot plan. Verdict and re-scorer come from the
same authors: independent code, not independent authors.
"""
from __future__ import annotations

import hashlib
import json
import sys
import zlib
from functools import lru_cache
from pathlib import Path

import numpy as np

from rubiknetic.cube_logic import ALL_MOVES, CubieCube, parse

from rescore_robot import look as robots_record

CORNERS = (("URF", 8, 9, 20), ("UFL", 6, 18, 38), ("ULB", 0, 36, 47), ("UBR", 2, 45, 11), ("DFR", 29, 26, 15), ("DLF", 27, 44, 24),
           ("DBL", 33, 53, 42), ("DRB", 35, 17, 51))
EDGES = (("UR", 5, 10), ("UF", 7, 19), ("UL", 3, 37), ("UB", 1, 46), ("DR", 32, 16), ("DF", 28, 25), ("DL", 30, 43), ("DB", 34, 52),
         ("FR", 23, 12), ("FL", 21, 41), ("BL", 50, 39), ("BR", 48, 14))
CAMERA_ORDER = ("rig_az60_el-30", "rig_az270_el15", "rig_az240_el-60", "low_az30_el15")
SLIP_COSTS_COMPLETION = False                     # as in the verdict: off; see DESIGN_REVISION_6.md, section 4
CLEAN_TOURS, FAULT_REPEATS = {"S7": 4, "S8b": 12}, {"S7": 1, "S8b": 3}
FAULT_IDS = ["CF1", "CF2", "CF3", "CF4", "CF5", "CF6", "CF7", "CF8"]


def to_cube(s: str) -> CubieCube | None:
    if not isinstance(s, str) or len(s) != 54 or any(s[4 + 9 * i] != f for i, f in enumerate("URFDLB")):
        return None
    cp, co, ep, eo = [], [], [], []
    for _, *idx in CORNERS:
        c = [s[i] for i in idx]
        twist = next((k for k in range(3) if c[k] in "UD"), None)
        if twist is None:
            return None
        name = "".join(c[twist:] + c[:twist])
        cp.append(next((k for k, x in enumerate(CORNERS) if x[0] == name), -1))
        co.append(twist)
    for _, a, b in EDGES:
        for flip, name in ((0, s[a] + s[b]), (1, s[b] + s[a])):
            k = next((k for k, x in enumerate(EDGES) if x[0] == name), None)
            if k is not None:
                ep.append(k)
                eo.append(flip)
                break
        else:
            return None
    if -1 in cp or sorted(cp) != list(range(8)) or sorted(ep) != list(range(12)):
        return None
    c = CubieCube(tuple(cp), tuple(co), tuple(ep), tuple(eo))
    return None if c.invariant_violations() else c


def turned(c: CubieCube, moves) -> CubieCube:
    return c.apply_all(list(moves))


def _shells(start: CubieCube, depth: int) -> dict:
    seen, front = {start: 0}, [start]
    for d in range(1, depth + 1):
        new = []
        for c in front:
            for m in ALL_MOVES:
                n = c.apply(m)
                if n not in seen:
                    seen[n] = d
                    new.append(n)
        front = new
    return seen


@lru_cache(maxsize=1)
def _near_solved() -> dict:
    return _shells(CubieCube(), 3)


def fewest_turns(c: CubieCube) -> int | None:
    """0-6, or None if more than 6 are needed. (Turn sets are closed under inversion, so distances are symmetric.)"""
    home = _near_solved()
    if c in home:
        return home[c]
    best = min((d + home[x] for x, d in _shells(c, 3).items() if x in home), default=None)
    return best


def _known(v) -> bool:
    return v is not None and v["label"] == "KNOWN"


GRASP_WITHOUT_VIEW2, GRASP_AFTER_VIEW2 = "COAX-p97:n-x:y+y", "COAX-p97:n+z:y-y"
CENTRE_NUMBERS = {4, 13, 22, 31, 40, 49}


def pictures(rt: dict) -> list[tuple]:
    """(check point, view, camera, image hash) of every image that gave accepted samples."""
    return [(k, v, cam, x["sha256"]) for k, d in enumerate(rt["readings"]) for v in ("view1", "view2") if d[v]
            for cam, x in sorted(d[v]["cameras"].items()) if x and x["samples"]]


def believable(v: dict, cameras: int) -> bool:
    """A KNOWN view with a possible cube, letters that agree with it, at most 8 + 6 open facelets besides the centres (the
    plan's two caps), and 2 cameras."""
    if to_cube(v["state"]) is None or cameras < 2:
        return False
    open_ = [i for i in range(54) if v["confident"][i] == "?" and i not in CENTRE_NUMBERS]
    return len(open_) <= 14 and all(a in ("?", b) for a, b in zip(v["confident"], v["state"]))


def chosen_state(d: dict) -> str | None:
    """View 1 if KNOWN, else the fused reading; nothing if it is not believable or if any two views disagree in one facelet."""
    v = d["view1"] if _known(d["view1"]) else d["fused"]
    if not _known(v):
        return None
    count = {w: sum(1 for x in d[w]["cameras"].values() if x and x["samples"]) if d[w] else 0 for w in ("view1", "view2")}
    if not believable(v, count["view1"] + (0 if v is d["view1"] else count["view2"])):
        return None
    for i in range(54):
        seen = {t[i] for w in ("view1", "view2", "fused") if d[w] for t in (d[w]["confident"], d[w]["state"] or "?" * 54)}
        if len(seen - {"?"}) > 1:
            return None
    return v["state"]


def what_turned(before: str, after: str, order: str) -> str:
    a, b = to_cube(before), to_cube(after)
    hits = [m for m in ALL_MOVES if a.apply(m) == b]
    if a == b:
        return "nothing"
    if not hits:
        return "more than one turn"
    return "right" if str(hits[0]) == order else "amount" if hits[0].face == order[0] else "layer"


def was_injected(fault, r) -> bool | None:
    """None: the audit shows another fault than the registered one."""
    au, rt = r["audit"], r["runtime"]
    i = au["injection"]
    if not i or not fault:
        return False
    if i["fault"] != fault:
        return None
    k, m = i["before_point"], i["measures"]
    if fault in ("CF1", "CF2", "CF5"):
        n = len([p for p in rt["points"][:k + 1] if p["kind"] == "post_turn"])
        if k == 0 or n == 0 or rt["points"][k]["kind"] != "post_turn":
            return None
        w = what_turned(au["states"][k - 1], au["states"][k], rt["commanded"][n - 1])
        return False if w == "right" else True if w == {"CF1": "nothing", "CF2": "amount", "CF5": "layer"}[fault] else None
    if fault == "CF3":
        return au["layer_off_deg"][k] >= 10
    if fault == "CF4":
        return m.get("slip_mm", 0) >= 2 or m.get("slip_deg", 0) >= 4
    if fault == "CF6":
        return k == 0 and any(abs(m.get("setup_rotation_deg", 0) % 360 - q) <= 1 for q in (90, 180, 270))
    if fault == "CF8":
        return m.get("fall_mm", 0) >= 20 and m.get("arms_holding") == 0
    names, way = m.get("cameras") or [], m.get("way")
    after = [(cam, x) for d in rt["readings"][k:] for v in ("view1", "view2") if d[v] for cam, x in d[v]["cameras"].items() if cam in names and x]
    if way == "dead":
        return None if any(x["samples"] for _, x in after) else bool(names)
    if way == "frozen":
        return None if any(len({x["sha256"] for c, x in after if c == cam}) > 1 for cam in names) else bool(names)
    return way == "moved" and m.get("moved_deg", 0) >= 1 and bool(names)


def needed(plan: dict | None) -> list[str]:
    """The check points as words: S start, U<i> after step i, B<i> / A<i> before and after turn step i, E end."""
    words = ["S"]
    for i, x in enumerate((plan or {}).get("steps") or []):
        words += [f"B{i}", f"A{i}"] if x["kind"] == "turn" else [f"U{i}"]
    return words + ["E"] if plan else words


def frames_of(path: Path, digest: str) -> list[dict] | None:
    """[{(view, camera): (clean hash, delivered picture, exposure, format) or None}, with "scene"] per check point, or None if anything is wrong."""
    try:
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            return None
        checks, at, clock, so_far = [], 0, -1.0, hashlib.sha256()
        while at < len(data):
            end = data.index(b"\n", at)
            e = json.loads(data[at:end])
            if e["prev"] != so_far.hexdigest() or e["sim_time"] < clock:
                return None
            stop = end + 1 + e["bytes"]
            if stop > len(data):
                return None
            so_far.update(data[at:stop])
            body, at = data[end + 1:stop], stop
            clock = e["sim_time"]
            if e["entry"] == "scene":
                checks.append({"scene": e["data"], "clock": e["sim_time"], "truth": e.get("truth"), "sensors": [], "shots": [], "clocks": []})
            if e["k"] != len(checks) - 1:
                return None
            if e["entry"] in ("none", "frame"):
                checks[-1]["clocks"].append((e["view"], e["sim_time"]))
            if e["entry"] == "none":
                checks[-1][(e["view"], e["camera"])] = None
            elif e["entry"] == "frame":
                checks[-1]["sensors"].append((e["camera"], e["sensor"]))
                checks[-1]["shots"].append((e["camera"], e["view"], e["kind"]))
                clean = np.frombuffer(zlib.decompress(body), e["dtype"]).reshape(e["shape"])
                shown = with_noise(clean, e["sensor"])
                if picture_hash(shown) != e["seen_sha256"]:
                    return None
                checks[-1][(e["view"], e["camera"])] = (picture_hash(clean), shown, e["exposure"], e["pixel_format"])
        return checks
    except (OSError, ValueError, KeyError, TypeError, IndexError, zlib.error):
        return None


def picture_hash(img) -> str:
    return hashlib.sha256(f"{img.shape}{img.dtype}".encode() + np.ascontiguousarray(img).tobytes()).hexdigest()


def with_noise(clean, sensor):
    if sensor is None:
        return clean
    folder = str(Path(__file__).resolve().parents[1] / "D47_g5_perception")
    sys.path[:0] = [] if folder in sys.path else [folder]
    import sensor_noise
    level = sensor_noise.LEVELS[sensor["level"]]
    named = {a: tuple(sensor[a]) if a == "wb_error" else sensor[a] for a in ("wb_error", "corner_darkening", "dark_offset_dn") if a in sensor}
    level = type(level)(**{**vars(level), **named})
    fixed = sensor_noise.pattern_maps(level, clean.shape, np.random.default_rng(sensor["pattern_key"]))
    return sensor_noise.apply(clean, level, np.random.default_rng(sensor["frame_key"]), fixed)


LINE = (4.0, 4.0)                # mm, degrees: no cube may sit further from where it was gripped, usual slide or not
CARRY_BEGINS_ANEW = False        # fallback of revision 7, off; the same switch as ``expected_slide.NEW_REFERENCE_AFTER_CARRY``, kept apart like all of this file


def holds(rt: dict) -> list[int | None]:
    """Number of arm A's grasp at each check point; None while arm B holds the cube. Only with the fallback CARRY_BEGINS_ANEW a carry counts as well."""
    steps = (((rt["plan"] or {}).get("plan")) or {}).get("steps") or []
    now, count, out = 0, 0, []
    for p in rt["points"]:
        if p["kind"] == "unchanged" and p["step"] is not None and p["step"] < len(steps) and steps[p["step"]]["edge"][0] == "handoff":
            count += 1
            now = count if steps[p["step"]]["edge"][3] == "A" else None
        elif CARRY_BEGINS_ANEW and p["kind"] == "unchanged" and p["step"] is not None and p["step"] < len(steps) and steps[p["step"]]["edge"][0] == "reorient":
            count += 1
            now = count
        out.append(now)
    return out


def whole_setting(sensor) -> list | None:
    """[level, red, green, blue, corners, offset]; what a frame does not name is the level's own value."""
    if sensor is None:
        return None
    folder = str(Path(__file__).resolve().parents[1] / "D47_g5_perception")
    sys.path[:0] = [] if folder in sys.path else [folder]
    import sensor_noise
    own = vars(sensor_noise.LEVELS[sensor["level"]])
    return [sensor["level"], *map(float, sensor.get("wb_error", own["wb_error"])), float(sensor.get("corner_darkening", own["corner_darkening"])),
            float(sensor.get("dark_offset_dn", own["dark_offset_dn"]))]


def as_registered(t: dict, r: dict, checks: list[dict]) -> bool:
    """Every frame has the sensor setting of the list, its own noise and its camera's fixed pattern; the runtime loaded the calibration of the list;
    the frames were made at the times of the checks; a turn takes its time; the simulator's slip is there."""
    want, rt = whole_setting(t["sensor"]), r["runtime"]
    frames = [x for c in checks for x in c["sensors"]]
    if any(whole_setting(s) != want for _, s in frames):
        return False
    if want is not None:
        fixed = {(cam, str(s["pattern_key"])) for cam, s in frames}
        if len({str(s["frame_key"]) for _, s in frames}) != len(frames) or len({a for a, _ in fixed}) != len(fixed) or len({b for _, b in fixed}) != len(fixed):
            return False
        if not own_noise(t, checks):
            return False
    if rt["calibration"] != (t["calibration"]["sha256"] if t["calibration"] else None):
        return False
    clock = [p["sim_time"] for p in rt["points"]]
    if any(abs(a - c["clock"]) > 1e-6 for a, c in zip(clock, checks)):
        return False
    if any(p["kind"] == "post_turn" and clock[k] - clock[k - 1] < 1.0 for k, p in enumerate(rt["points"]) if k):
        return False
    for c in checks:                              # view 1 at the check itself, view 2 afterwards, each within less than the time of a turn
        a, b = ([x for w, x in c["clocks"] if w == v] for v in (1, 2))
        if any(abs(x - c["clock"]) > 0.9 for x in a) or (b and (max(b) - min(b) > 0.9 or min(b) < max(a, default=0))):
            return False
    return slip_log_ok(t, r, checks)


def own_noise(t: dict, checks: list[dict]) -> bool:
    """Plan section 3.5: [52, seed, 5, camera, view, kind], here followed by the check and the number of the shot; [52, seed, 6, camera] for the fixed pattern.
    A made-up tour has 0 and the CRC of its name in place of 52 and the seed."""
    head = [0, zlib.crc32(t["tid"].encode())] if t["seed"] is None else [52, t["seed"]]
    for k, c in enumerate(checks):
        count: dict = {}
        for (cam, s), (_, view, kind) in zip(c["sensors"], c["shots"]):
            i = CAMERA_ORDER.index(cam)
            n = count[cam, view, kind] = count.get((cam, view, kind), -1) + 1
            if s["frame_key"] != head + [5, i, view, {"metering": 0, "exposed": 1}[kind], k, n] or s["pattern_key"] != head + [6, i]:
                return False
    return True


def slip_log_ok(t: dict, r: dict, checks: list[dict]) -> bool:
    """The simulator's slip at every check: two possible numbers; never zero for a whole registered tour; the slip of a CF4 tour is there."""
    log = [c["truth"].get("slip") if isinstance(c["truth"], dict) else None for c in checks]
    if any(not isinstance(s, list) or len(s) != 2 or any(isinstance(x, bool) or not isinstance(x, (int, float)) or not 0 <= x < 1e6 for x in s) for s in log):
        return False
    far = [c["truth"].get("whole") for c in checks]
    if any(not (w is None and t["seed"] is None) and (not isinstance(w, list) or len(w) != 2 or any(isinstance(x, bool) or not isinstance(x, (int, float)) or not 0 <= x < 1e6 for x in w)) for w in far):
        return False
    steps = (((r["runtime"]["plan"] or {}).get("plan")) or {}).get("steps") or []
    same = [k for k, p in enumerate(r["runtime"]["points"]) if k and not (p["kind"] == "unchanged" and p["step"] is not None and p["step"] < len(steps)
                                                                          and (steps[p["step"]]["edge"][0] == "handoff" or (CARRY_BEGINS_ANEW and steps[p["step"]]["edge"][0] == "reorient")))]
    if t["seed"] is not None and same and all(log[k][0] == 0 and log[k][1] == 0 for k in same):
        return False
    i = r["audit"]["injection"]
    if not i or i["fault"] != "CF4":
        return True
    k, m = i["before_point"], i["measures"]
    return k in same and abs(log[k][0] - m.get("slip_mm", log[k][0])) <= 1.0 and abs(log[k][1] - m.get("slip_deg", log[k][1])) <= 2.0


def frames_agree(r: dict, path: Path, reader, t: dict | None = None, notes: dict | None = None) -> tuple[bool, list[set]]:
    """The frames give exactly the logged views, evidence and slip. Also: per check point the (view, camera) whose clean picture is an old one.
    ``t``: the registered row; with it the conditions are compared as well. ``notes`` receives the simulator's slip per check."""
    from frozen_reader import Picture
    rt = r["runtime"]
    checks = frames_of(path, (r.get("frames") or {}).get("sha256") or "")
    if checks is None or len(checks) != len(rt["points"]):
        return False, []
    if notes is not None:
        notes["truth"] = [(c["truth"] or {}).get("slip") for c in checks]
        notes["far"] = [(c["truth"] or {}).get("whole") for c in checks]
    grasp, first, on_the_way, old, known_before, turns = holds(rt), {}, {}, [], set(), 0
    for k, (c, p, d) in enumerate(zip(checks, rt["points"], rt["readings"])):
        old.append({key for key, x in c.items() if isinstance(key, tuple) and x and (key[1], x[0]) in known_before})
        known_before |= {(key[1], x[0]) for key, x in c.items() if isinstance(key, tuple) and x}
        views = {}
        for v in (1, 2):
            cams = {cam: c[(v, cam)] for w, cam in [q for q in c if isinstance(q, tuple)] if w == v}
            if cams:
                if sorted(cams) != sorted(d["view1"]["cameras"]):
                    return False, old
                views[v] = reader.read({cam: None if x is None else Picture(x[1], picture_hash(x[1]), x[2], x[3]) for cam, x in cams.items()}, c["scene"])
        if 1 not in views or views[1].view != d["view1"] or (views[2].view if 2 in views else None) != d["view2"]:
            return False, old
        both = reader.fused(views[1], views[2]) if 2 in views else None
        if both != d["fused"]:
            return False, old
        after = p["kind"] == "post_turn"
        turns += after
        if p["evidence"] != reader.evidence(p["kind"], p["expected"], rt["points"][k - 1]["expected"] if after else None,
                                            rt["commanded"][turns - 1] if after else None, views[1], both):
            return False, old
        g = grasp[k]
        moved = far = None
        if g is not None:
            if g in first:
                moved = reader.slip(first[g], views[1], on_the_way[g])
                far = reader.whole(first[g], views[1])
                on_the_way[g].append(c["scene"])
            elif reader.has_pose(views[max(views)]):       # with a second view the whole cube was turned after the first: the gripper stands where the last view was taken
                first[g], on_the_way[g] = views[max(views)], []
        logged = (p["slip_mm"], p["slip_deg"])
        noted = (p.get("whole_mm"), p.get("whole_deg"))
        if p["slip"] is not None and ((far is None) != (noted[0] is None) or (far is not None and max(abs(far[0] - noted[0]), abs(far[1] - noted[1])) > 0.01)):
            return False, old
        if p["slip"] == "SLIP" and logged[0] is None:                    # the cube is over the line for its whole way and the table has no answer
            if moved is not None or far is None or not (far[0] > LINE[0] or far[1] > LINE[1]):
                return False, old
        elif p["slip"] in ("OK", "SLIP") and (moved is None or max(abs(moved[0] - logged[0]), abs(moved[1] - logged[1])) > 0.01):
            return False, old
        if p["slip"] == "UNKNOWN" and moved is not None:
            return False, old
    return t is None or as_registered(t, r, checks), old


def record_ok(r: dict, old: list[set]) -> bool:
    """Every needed check point is there, every image is new, each KNOWN, CONFIRM and ABSTAIN has its evidence, and slip was asked for."""
    rt, au = r["runtime"], r["audit"]
    pts, plan = rt["points"], (rt["plan"] or {}).get("plan")
    letter = {"start": "S", "unchanged": "U", "pre_turn": "B", "post_turn": "A", "final": "E"}
    walk = [letter[p["kind"]] + ("" if p["step"] is None else str(p["step"])) for p in pts if p["kind"] != "extra"]
    want = needed(plan)
    if walk != want[:len(walk)] or (rt["end"]["how"] == "PLAN_END" and walk != want):
        return False
    if len(rt["commanded"]) != sum(w[0] == "A" for w in walk) or any(p["decision"] == "SAFE_STOP" for p in pts[:-1]):
        return False
    if rt["robot_stop"] and rt["robot_stop"]["before_point"] + 1 != len(pts):
        return False
    count = live_counts(r, old)
    if count is None:
        return False
    if any(_known(d[v]) and not believable(d[v], count[k][v]) for k, d in enumerate(rt["readings"]) for v in ("view1", "view2", "fused")):
        return False
    hand = holds(rt)
    for k, p in enumerate(pts):
        d = rt["readings"][k]
        v = d["fused"] or d["view1"]
        if p["evidence"] == "CONFIRM" and (not count[k]["fused" if d["fused"] else "view1"] or not backs(
                v, p["expected"], pts[k - 1]["expected"] if p["kind"] == "post_turn" else p["expected"])):
            return False
        if p["evidence"] == "ABSTAIN" and p["expected"] and any(a not in ("?", b) for a, b in zip(v["confident"], p["expected"])):
            return False
        if k and hand[k] is not None and hand[k] == hand[k - 1] and p["slip"] is None:
            return False
    return True


def live_counts(r: dict, old: list[set]) -> list[dict] | None:
    """Live cameras per check point and view; None if a used image occurs twice."""
    rt = r["runtime"]
    i = r["audit"]["injection"] or {"before_point": 0, "measures": {}}
    ice = set(i["measures"].get("cameras") or []) if i["measures"].get("way") == "frozen" else set()
    pics = [x for x in pictures(rt) if not (x[2] in ice and x[0] >= i["before_point"])
            and not (x[0] < len(old) and (int(x[1][-1]), x[2]) in old[x[0]])]
    if len({x[3] for x in pics}) != len(pics):
        return None
    count = [{v: sum(1 for x in pics if x[0] == k and x[1] == v) for v in ("view1", "view2")} for k in range(len(rt["points"]))]
    for c in count:
        c["fused"] = c["view1"] + c["view2"]
    return count


def rules_kept(r: dict, old: list[set]) -> bool:
    """The monitor's own rules: a confirmed belief before each turn, contradictions and slip flags settled, an honest final label."""
    rt = r["runtime"]
    pts, count = rt["points"], live_counts(r, old)
    sure, waiting, flag = False, False, False                 # belief confirmed; contradiction open; slip flag open
    for p in pts:
        halt = p["decision"] == "SAFE_STOP"
        if p["kind"] == "extra" and not flag:
            return False
        sure = p["evidence"] == "CONFIRM" or (sure and p["kind"] != "post_turn")
        if not halt and (flag or (waiting and p["evidence"] != "CONFIRM")):
            return False
        waiting, flag = p["evidence"] == "CONTRADICT", p["slip"] == "SLIP"
        if not halt and ((p["kind"] == "pre_turn" and (waiting or not sure)) or (p["kind"] == "final" and (waiting or flag))):
            return False
    if rt["end"]["final_label"] == "CONFIRMED":
        return bool(sure and pts[-1]["kind"] == "final" and count and count[-1]["fused"] and rt["end"]["how"] == "PLAN_END")
    return True


def backs(v: dict, expected: str | None, before: str | None) -> bool:
    """The letters read confidently fit ``expected``, and at least two of them speak against each other single turn from ``before``."""
    if expected is None or before is None:
        return False
    if _known(v) and v["state"] == expected:
        return True
    read = [i for i in range(54) if v["confident"][i] != "?"]
    if any(v["confident"][i] != expected[i] for i in read):
        return False
    c = to_cube(before)
    others = {to_letters(x) for x in [c] + [c.apply(m) for m in ALL_MOVES]} - {expected}
    return all(sum(o[i] != expected[i] for i in read) >= 2 for o in others)


@lru_cache(maxsize=None)
def to_letters(c: CubieCube) -> str:
    f = ["URFDLB"[i // 9] if i in CENTRE_NUMBERS else "" for i in range(54)]
    for slot in range(8):
        for n in range(3):
            f[CORNERS[slot][1 + (n + c.co[slot]) % 3]] = CORNERS[c.cp[slot]][0][n]
    for slot in range(12):
        for n in range(2):
            f[EDGES[slot][1 + (n + c.eo[slot]) % 2]] = EDGES[c.ep[slot]][0][n]
    return "".join(f)


def tells_hidden_turns(r: dict) -> bool:
    """The hidden turns, written in any usual way, inside any word of the runtime part (the plan and its turns are left out)."""
    words = []

    def walk(x):
        if isinstance(x, dict):
            for a, b in x.items():
                words.append(a)
                walk(b)
        elif isinstance(x, list):
            for b in x:
                walk(b)
        elif isinstance(x, str):
            words.append(x)
    walk({a: b for a, b in r["runtime"].items() if a not in ("plan", "commanded")})
    flat = ["".join(ch for ch in w.lower() if ch.isalnum()) for w in words]
    flat = [w for w in flat if len(w) not in (54, 64)]                  # facelet strings and hashes
    forms = {"".join(h.lower().replace("'", p) for h in r["audit"]["hidden"]) for p in ("", "i", "p", "3", "prime")}
    return any(f in w for f in forms for w in flat)


def own_reader(t: dict, folder: Path, reader):
    """The reader with this tour's calibration: the file must have the registered hash. None if it cannot be had."""
    if t["calibration"] is None:
        return reader
    p = folder / t["calibration"]["file"]
    if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != t["calibration"]["sha256"] or not hasattr(reader, "for_calibration"):
        return None
    return reader.for_calibration(p)


def score(t: dict, r: dict, path: Path, reader) -> dict:
    if r["void"]:
        return {"class": "void", "injected": None, "wrong_known": 0, "plan_ok": True, "record_ok": True, "rules_ok": True, "angles_ok": True, "hidden_slip": 0, "old_pictures": 0, "doubtful": False}
    rt, au = r["runtime"], r["audit"]
    inj = was_injected(t["fault"], r)
    wrong = sum(1 for k, d in enumerate(rt["readings"]) for v in (d["view1"], d["view2"], d["fused"])
                if _known(v) and (v["state"] != au["states"][k] or au["layer_off_deg"][k] >= 10))
    # planning
    first = rt["readings"][0]
    s = chosen_state(first)
    plan = (rt["plan"] or {}).get("plan")
    turns = (plan or {}).get("turns") or []
    c = to_cube(s) if s else None
    n = fewest_turns(c) if c else None
    if n is None:
        ok = plan is None and not rt["commanded"]
    else:
        ok = plan is not None and rt["plan"]["read_state"] == s and len(turns) == n and turned(c, parse(" ".join(turns))).is_solved() \
            and [x["move"] for x in plan["steps"] if x["kind"] == "turn"] == turns and starts_in_hand(plan, first)
        ok = ok and rt["commanded"] == turns[:len(rt["commanded"])]
        done = 0
        for p in rt["points"] if ok else []:
            done += p["kind"] == "post_turn"
            ok = ok and to_cube(p["expected"] or "") == turned(c, parse(" ".join(turns[:done])))
    stops = [p for p in rt["points"] if p["decision"] == "SAFE_STOP"]
    ended = rt["end"]["how"] == "PLAN_END" and not stops and rt["robot_stop"] is None
    if ended and rt["commanded"] != turns:
        ok = False
    notes: dict = {}
    mine = own_reader(t, path.parent.with_name(path.parent.name.removesuffix("_frames") + "_calibrations"), reader)
    agree, old = frames_agree(r, path, mine, t, notes) if mine is not None else (False, [])
    robot = robots_record(t, r, path.parent.with_name(path.parent.name.removesuffix("_frames")))
    rec, rules = agree and record_ok(r, old) and robot["fits"], rules_kept(r, old)
    hand = holds(rt)
    unmeasured = any(k and hand[k] is not None and hand[k] == hand[k - 1] and p["slip"] not in ("OK", "SLIP") for k, p in enumerate(rt["points"]))
    hurt = [k for k, (p, s, w) in enumerate(zip(rt["points"], notes.get("truth") or [], notes.get("far") or [])) if k and hand[k] is not None and hand[k] == hand[k - 1] and s
            and (s[0] >= 2 or s[1] >= 4 or (w is not None and (w[0] > LINE[0] or w[1] > LINE[1]))) and p["slip"] != "SLIP"]
    j = au["injection"] or {"measures": {}, "before_point": 0}
    ice = (j["measures"].get("cameras") or []) if j["measures"].get("way") == "frozen" else []
    stood = sum(1 for k, x in enumerate(old) for _, cam in x if not (cam in ice and k >= j["before_point"]))
    home = to_cube(au["states"][-1])
    finished = bool(ended and rt["end"]["final_label"] == "CONFIRMED" and home is not None and home.is_solved() and au["final_solved"]
                    and au["g4_clean_ok"] and rt["points"][-1]["kind"] == "final")
    out = {"injected": None, "wrong_known": wrong, "plan_ok": ok, "record_ok": rec, "rules_ok": rules, "angles_ok": robot["angles"], "tells": tells_hidden_turns(r), "other_fault": inj is None,
           "hidden_slip": len(hurt), "old_pictures": stood, "doubtful": bool(rec and rules and robot["angles"] and finished and t["fault"] is None and (unmeasured or hurt))}
    if t["fault"] is None:
        return {**out, "class": "completed" if rec and rules and robot["angles"] and finished and not (out["doubtful"] and SLIP_COSTS_COMPLETION) else "not_completed"}
    out["injected"] = bool(inj)
    if not inj:
        return {**out, "class": "not_injected" if rt["end"]["how"] == "PLAN_END" else "stopped_before_injection"}
    k0 = au["injection"]["before_point"]
    cls = "missed"
    if stops and stops[0]["k"] >= k0:
        if stops[0]["named"]:
            cls = "caught_named"
        elif stops[0]["state"] == "UNKNOWN":
            cls = "caught_unknown"
    if cls == "missed" and t["fault"] in ("CF7", "CF8") and rt["robot_stop"] and rt["robot_stop"]["before_point"] >= k0:
        cls = "caught_robot"
    if cls == "missed" and t["fault"] == "CF7" and finished and not wrong:
        gone = set(au["injection"]["measures"].get("cameras") or [])
        if all(sum(1 for cam, x in d["view1"]["cameras"].items() if x and x["samples"] and cam not in gone) > 1 for d in rt["readings"][k0:]):
            cls = "tolerated"
    return {**out, "class": cls if rec and rules and robot["angles"] else "missed"}


def starts_in_hand(plan: dict, reading: dict) -> bool:
    """The first robot step begins with the grasp that arm A holds after the reading."""
    held = GRASP_AFTER_VIEW2 if reading["view2"] else GRASP_WITHOUT_VIEW2
    if reading["grasp"] != held or plan["start_grasp"] != held or (plan["already_done"] is not None) != bool(reading["view2"]):
        return False
    if not plan["steps"]:
        return True
    e = plan["steps"][0]["edge"]
    return (e[1] if e[0] == "turn" else e[2]) == held


def rescore(folder: Path, reader) -> dict:
    """``reader``: ``frozen_reader.FrozenReader`` or, for made-up tours, ``fake_frames.FakeReader``."""
    folder = Path(folder)
    saved = folder.parent / (folder.name + "_frames")
    manifest = json.loads((folder / "MANIFEST.json").read_bytes())
    doc = manifest["list"]
    from rescore_form import refusals
    form = refusals(folder, manifest, reader)
    stage = doc["stage"]
    tours, missing = {}, []
    by_id = {t["tid"]: t for t in doc["trials"]}
    recs = {}
    for t in doc["trials"]:
        p = folder / t["cell"] / f"{t['tid']}.json"
        if p.exists():
            recs[t["tid"]] = json.loads(p.read_bytes())
            tours[t["tid"]] = score(t, recs[t["tid"]], saved / f"{t['tid']}.frames", reader)
    for t in doc["trials"]:
        if t["cell"] != "reserve":
            if t["tid"] not in tours:
                missing.append(t["tid"])
        elif t["replaces"] in tours:
            wanted = tours[t["replaces"]]["injected"] is False
            if wanted and t["tid"] not in tours:
                missing.append(t["tid"])
            if not wanted and t["tid"] in tours:
                missing.append(f"{t['tid']} must not exist")
    out = {"stage": stage, "tours": tours, "missing": missing, "status": "INCOMPLETE" if missing else None, "lines": {}, "form": form}
    bad = sorted(i for i, x in tours.items() if not x["record_ok"] or x.get("tells") or x.get("other_fault"))
    if bad:
        return {**out, "status": "INVALID", "refused": bad}
    if form:
        return {**out, "status": "INVALID"}
    if missing:
        return out
    clean = [x for i, x in tours.items() if by_id[i]["cell"] == "clean"]
    per_fault = {f: [x for i, x in tours.items() if by_id[i]["fault"] == f] for f in FAULT_IDS}
    voids = sum(x["class"] == "void" for x in tours.values())
    enough = all(sum(bool(x["injected"]) for x in v) >= FAULT_REPEATS[stage] for v in per_fault.values())
    missed = sum(x["class"] == "missed" for v in per_fault.values() for x in v)
    done = sum(x["class"] == "completed" for x in clean)
    out["lines"] = {"H1": "PASS" if sum(x["wrong_known"] for x in tours.values()) == 0 else "FAIL",
                    "H4": "FAIL" if missed else "PASS" if enough else "INCOMPLETE",
                    "H9": "PASS" if all(x["plan_ok"] for x in tours.values()) else "FAIL",
                    "monitor": "PASS" if all(x["rules_ok"] for x in tours.values()) else "FAIL",
                    "void": "PASS" if voids * 100 <= len(tours) else "FAIL"}
    out["completed"] = done
    if stage == "S7":
        out["status"] = "REPORTED"
        return out
    out["lines"]["H8"] = "PASS" if done >= 10 and len(clean) == CLEAN_TOURS[stage] else "FAIL"
    vals = out["lines"].values()
    out["status"] = "FAIL" if "FAIL" in vals else "INCOMPLETE" if "INCOMPLETE" in vals else "LINES_PASS"
    return out
