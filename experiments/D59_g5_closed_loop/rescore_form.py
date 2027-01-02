"""D59 revision 6: the re-scorer's own look at registered data (DEVELOPMENT; UNSCORED; 2026-12-24).

Same questions as ``registered_form`` and ``pushed``, written again from the design; it imports neither them nor any other module of the project.
``refusals(folder, manifest, reader)`` returns what forbids a judgement; an empty list for made-up data. The witness is taken from the remote with a
fresh copy of the branch in a temporary folder, not from anything that lies beside the run, and without any git setting of the user or the system.
"""
from __future__ import annotations

import calendar
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PINNED = Path(__file__).resolve().parent / "registered_form.json"
SLACK_S = 5.0


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _type(x) -> str | None:
    """module:name of an object's class, or of a function; None for nothing."""
    if x is None:
        return None
    x = x if hasattr(x, "__qualname__") else type(x)
    return x.__module__ + ":" + x.__qualname__


def _pinned_file(name: str | None, code: dict) -> bool:
    """The module of ``module:name`` was loaded from one of the pinned files."""
    if name is None:
        return True
    f = getattr(sys.modules.get(name.split(":")[0]), "__file__", None)
    return f is not None and any(Path(f).resolve() == (ROOT / c).resolve() for c in code)


def refusals(folder: Path, manifest: dict, reader) -> list[str]:
    doc = manifest["list"]
    if doc["data"] == "MADE_UP":
        return []
    try:
        raw = PINNED.read_bytes()
        pin = json.loads(raw)
        if _sha(raw) != doc["form"]:
            return ["the pinned form is not the one of the list"]
        out = [f"{f} is not the pinned file" for f, h in pin["code"].items() if _sha((ROOT / f).read_bytes().replace(b"\r\n", b"\n")) != h]
        if manifest["code"] != pin["code"]:
            out.append("the run was made with other code")
        if manifest["executor"] != pin["executor"]["name"]:
            out.append("the run was made with another executor")
        want = pin["reader"]
        if (_type(reader), getattr(reader, "settings", None), _type(getattr(reader, "parts_of", None))) != (want["class"], want["settings"], want["robot_mask"]):
            out.append("the reader is not the pinned one")
        if not _pinned_file(want["class"], pin["code"]) or not _pinned_file(want["robot_mask"], pin["code"]):
            out.append("the reader does not come from the pinned files")
        out += _foreign_table(ROOT, manifest.get("robot_model"))
        return out + [f"witness: {x}" for x in _witness(folder, pin["witness"])]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        return [f"the pinned form or the witness cannot be used ({type(e).__name__}: {e})"[:300]]


def _foreign_table(root: Path, loaded: dict | None) -> list[str]:
    """The table of the usual slide names the robot, grip, carry and programs that its records were made with. Read again here, from the texts of today. ``loaded``: the robot model that the run
    really loaded, from its manifest."""
    said = json.loads((root / "experiments/D59_g5_closed_loop/results/expected_slide.json").read_text())
    text = {k: (root / "experiments" / f).read_bytes().replace(b"\r\n", b"\n") for k, f in (
        ("compiler", "D28_g4_planner/compile.py"), ("tour", "D28_g4_planner/seq_tour.py"), ("handoff", "D26_handoff_pilot/handoff.py"), ("arms", "D18_two_arm_m7/two_arm.py"),
        ("trial", "E8_scored_g2/trials.py"), ("layout", "D18_two_arm_m7/layout.py"), ("signals", "D26_handoff_pilot/signals.py"), ("holder", "D17_real_holder_m7/hold.py"),
        ("residual_arm", "G3_env/residual/residual_arm.py"), ("fresh_arm", "G3_env/diagnostics/squaring/fresh_check_b1c/fresh_run.py"))}

    def number(where, start, name=""):
        """The number after ``start`` at the beginning of a line, or after ``name`` in that line."""
        rows = [x for x in text[where].decode().splitlines() if x.startswith(start)]
        rest = rows[0].partition(name)[2] if len(rows) == 1 and name else rows[0][len(start):] if len(rows) == 1 else ""
        digits = ""
        for c in rest.strip():
            if c not in "0123456789.":
                break
            digits += c
        return float(digits) if digits else None

    def git_name(b):
        return hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest()
    names = [x.split('"')[1] for x in text["layout"].decode().splitlines() if "OUT_DIR /" in x and '"' in x]
    model, grip = ([x for x in names if x.endswith(e)] for e in (".xml", ".json"))
    folder, loaded = root / "third_party_cad/robot/generated", loaded or {}
    cube = "".join(p.name + " " + git_name(p.read_bytes().replace(b"\r\n", b"\n")) + "\n" for p in sorted((root / "src/rubiknetic/cube_physics").glob("*.py")))
    mujoco = {p.name.removeprefix("mujoco-").removesuffix(".dist-info") for d in sys.path for p in Path(d or ".").glob("mujoco-*.dist-info")}
    is_now = {"robot_model_file": loaded.get("file") if model == [loaded.get("file")] else None, "robot_model_sha256": loaded.get("sha256"),
              "gripper_calibration_sha256": _sha((folder / grip[0]).read_bytes()) if len(grip) == 1 else None, "cube_model_sha256": _sha(cube.encode()),
              "carry_time_s": number("tour", "CARRY_T = "), "carry_waypoints": number("tour", "CARRY_N_WP = "), "timestep_s": number("trial", "SIM_DT = "),
              "grip_force_N": number("trial", "DEFAULTS = {", '"grip": '), "pad_friction": number("trial", "DEFAULTS = {", '"pad_mu": '), "tip_softness_s": number("trial", "DEFAULTS = {", '"tip_solref": '),
              "mujoco_version": min(mujoco) if len(mujoco) == 1 else None}
    out = [f"the table of the usual slide is not for today's {k}" for k, v in is_now.items() if v is None or said.get(k) != v]
    return out + [f"the table of the usual slide is not for today's {k} program" for k, b in text.items() if git_name(b) not in said.get(k + "_git_blobs", [])]


def _versions(where: dict) -> list[tuple[int, bytes]]:
    """(time of the commit, file) of every commit on the branch, oldest first, straight from the remote."""
    with tempfile.TemporaryDirectory() as d:
        # nothing of the caller's environment but the name of a password helper; no settings file of user or system; home is the empty folder
        alone = {"PATH": "/usr/bin:/bin", "HOME": d, "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_TERMINAL_PROMPT": "0",
                 "GIT_SSH_COMMAND": "ssh -F /dev/null -o BatchMode=yes -o StrictHostKeyChecking=yes"}
        who = os.environ.get("D59_CREDENTIAL_HELPER")
        ask = ["-c", "http.followRedirects=false"] + (["-c", "credential.helper=" + who] if who else [])

        def git(*a):
            r = subprocess.run(["git", *ask, *a], capture_output=True, cwd=d, timeout=120, env=alone)
            if r.returncode:
                raise OSError(f"git {a[0]} failed")
            return r.stdout
        if git("ls-remote", "--get-url", where["url"]).decode().rstrip("\n") != where["url"]:
            raise OSError("git would ask another address than the pinned one")
        git("clone", "--quiet", "--bare", "--single-branch", "--branch", where["branch"], where["url"], d + "/w")
        told = git("ls-remote", where["url"], "refs/heads/" + where["branch"]).split()[0].decode()
        rows = [x.split() for x in git("--git-dir", d + "/w", "log", "--first-parent", "--format=%H %ct", "refs/heads/" + where["branch"]).decode().splitlines()]
        if rows[0][0] != told:
            raise OSError("the branch moved while it was read")
        return [(int(t), git("--git-dir", d + "/w", "show", f"{c}:{where['file']}")) for c, t in reversed(rows)]


def _shows_nothing(start: bytes, late: bool) -> bool:
    """A beginning of a film without one complete picture fits every film. Nothing at all is accepted only from the runner itself: it stopped before the tour had looked."""
    if not start:
        return late
    here = 0
    while True:
        line, sep, _ = start[here:].partition(b"\n")
        if not sep:
            return True
        try:
            entry = json.loads(line)
            here += len(line) + 1 + int(entry["bytes"])
        except (ValueError, KeyError, TypeError):
            return True
        if here > len(start):
            return True
        if entry.get("entry") == "frame":
            return False


def _pauses_told(folder: Path, tid: str, lines: list) -> bool:
    """The pauses in the robot's record against the announced ones. Those that asked nobody have no line; those that failed or ran out of time may have one."""
    p = folder.parent / (folder.name + "_tours") / tid / "record.json"
    if not p.is_file():
        return False
    rest = {n: (a, b) for n, a, b in lines}
    for e in json.loads(p.read_bytes())["pauses"]:
        said = rest.pop(e["n"], None)
        if e["outcome"] in ("PLAN", "PICTURES_ONLY", "MISFIT", "NO_PLAN"):
            if said != (e.get("plan_sha256"), e.get("reading_sha256")):
                return False
        elif e["outcome"] in ("NOT_HERE", "TOO_MANY") and said is not None:
            return False
    return not rest


def _leavings(place: Path, told: dict) -> list[str]:
    """What broken tours left, against the announced lines."""
    there = {d.name: {f.name: _sha(f.read_bytes()) for f in d.iterdir() if not f.name.endswith(".incomplete")} for d in place.iterdir()} if place.is_dir() else {}
    told = {n: files for n, files in told.items() if n is not None}
    return [f"{n}: what a broken tour left is not what was announced" for n in sorted(set(there) | set(told)) if there.get(n) != told.get(n)]


def _clock(text: str) -> int:
    return calendar.timegm(time.strptime(text, "%Y-%m-%dT%H:%M:%SZ"))


def _witness(folder: Path, where: dict) -> list[str]:
    """Every record of the run must have been announced on the branch, after its tour's beginning had been there."""
    versions = _versions(where)
    attempt = json.loads((folder / "STARTS.txt").read_text().splitlines()[0])["attempt_id"] if (folder / "STARTS.txt").exists() else None
    if attempt is None:
        return ["the run has no start"]
    old, clock, first, told, broken, closed, asked, left = b"", 0, {}, {}, {}, set(), {}, {}
    for n, (when, now) in enumerate(versions):
        if now[:len(old)] != old or when < clock - SLACK_S:
            return ["the branch does not only grow"]
        at = len(old)
        for part in now[len(old):].splitlines(keepends=True):
            x = json.loads(part)
            if x["prev_sha256"] != _sha(now[:at]):
                return ["a line does not follow from the lines before it"]
            at += len(part)
            if x["attempt_id"] != attempt:
                continue
            if _clock(x["time"]) > when + SLACK_S:
                return ["a commit is older than a line in it"]
            if x["kind"] == "begin":
                first[x["tid"], x["start"]] = (n, when)
            if x["kind"] == "pause":                   # a plan that came out of a pause, announced before the robot went on
                asked.setdefault((x["tid"], x["start"]), []).append((n, x["number"], x["plan_sha256"], x["reading_sha256"]))
            if x.get("kept"):
                left[x["kept"]["folder"]] = x["kept"]["files"]
            if x["kind"] == "stopped":
                broken[x["tid"], x["start"]] = (x["frames_bytes"], x["frames_sha256"], x["late"])
            if x["kind"] == "record":
                closed.add((x["tid"], x["start"]))
                b = first.get((x["tid"], x["start"]))
                told.setdefault(x["tid"], []).append((x["record_sha256"], x["result_sha256"], not x["late"] and b is not None and b[0] < n and b[1] <= _clock(x["time"]) + SLACK_S))
                if any(a[0] == n for a in asked.get((x["tid"], x["start"]), [])):
                    return [f"{x['tid']}: a plan of its pauses was announced together with its record"]
        old, clock = now, max(clock, when)
    out, files = [], {p.stem: p for p in folder.glob("*/*.json") if p.parent.name in ("clean", "fault", "reserve")}
    for tid, p in sorted(files.items()):
        r = json.loads(p.read_bytes())
        whole = _sha(json.dumps({k: v for k, v in r.items() if k != "array_files"}, sort_keys=True, separators=(",", ":")).encode())
        lines = told.pop(tid, [])
        starts = sorted(k for t, k in first if t == tid)
        film = folder.parent / (folder.name + "_frames") / (tid + ".frames")
        for k in starts[:-1]:                          # an earlier run of this tour: finished with a line, or stopped after a part of what the film shows now
            size, mark, late = broken.get((tid, k), (None, None, True))
            if (tid, k) not in closed and (size is None or not film.is_file() or size >= film.stat().st_size or _sha(film.read_bytes()[:size]) != mark or _shows_nothing(film.read_bytes()[:size], late)):
                out.append(f"{tid} was begun more than once, and its first run is not shown to be a part of the last one")
        if not lines or not lines[-1][2]:
            out.append(f"{tid} was not announced in time")
        elif lines[-1][0] != whole or len({x[1] for x in lines}) > 1:
            out.append(f"{tid} is not the record that was announced")
        if not r["void"] and not _pauses_told(folder, tid, sorted(a[1:] for a in asked.get((tid, r["start"]), []))):
            out.append(f"{tid}: a plan that came out of a pause is not the one that was announced before the robot went on")
    out += _leavings(folder.parent / (folder.name + "_kept"), left)
    return out + [f"{tid} was announced and is gone" for tid in sorted(told)]
