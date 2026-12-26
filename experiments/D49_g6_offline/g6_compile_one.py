"""Run A and B: does the guarded compiler make the same plan as the ordinary one? (UNSCORED; PROPOSAL; outcomes and limits: G6_COMPILE_ONE_PLAN_2026-12-26.md)

  python -B g6_compile_one.py --model CHECKOUT                        checks everything and starts nothing (dry run)
  python -B g6_compile_one.py --model CHECKOUT --rehearse             the same, and the way of the start with stand-ins for MuJoCo and the planner
  python -B g6_compile_one.py --model CHECKOUT --run --approval P-NNN [--plan 528164]     THE RUN: one plan, about a quarter of an hour. Needs the user's yes in row P-NNN on main

Exit code: 0 SAME, 41 DIFFERENT, 42 NOT FINISHED, 43 REFUSED (the try is not used), 44 PROGRAM ERROR.

The stored plan stays out of the guarded process: its file is not among the files handed in, and the input holds only the turns and the planner's steps, which the planner inside must find again itself.
Before the start the input is searched for every number of the stored operations. The stored operations are read for the comparison only after the answer has been written down."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import g6_compiler_start as CS  # noqa: E402
import g6_guard as GU  # noqa: E402

REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "src"))
STORED = "experiments/D28_g4_planner/results/compiled/pilot_r3/seq_{}.json"
START_FILE = "experiments/D49_g6_offline/g6_compile_one_inside.py"
RUN_A = 528164
PLANS = {  # SHA-256 as in the manifest of round 3
    528163: "f97911e562244eee9486464b469982bf210a9b2ae62b1f91e46a5953373cfb22",
    528164: "26505ce6a3ab5b1d4a8eb655b80091ebb44bcc101501552b4aa7b8c3d9c4ddda",
    528165: "df8dc97ae2f8e67373909a446789c7c922208018e276073de60dada696fdd960",
    528166: "644a6f70810c53fa298136d7ee0daf74cca55943ec18038d3d5bd382e158be6c",
    528167: "98876e45a3aad66bf29bafb6b179cf5f5520ca9deee179c3acb16a8a071d6e61",
    528168: "e915862a825cf9c6e97b81eb91021f44301af627352d617a69450748c77c99eb",
    528169: "1b0f98726dfb2b1e6027122edb8da7bcf84aedcd15775871132a39ea17cf7bb6",
    528170: "108c1ac54cb1d7a86ae3e01f81743727f67cf2e77ec2d58925cd99ac3e9122d0",
    528171: "f59d233c55448c42595a4498f0f8e084382179bebcf022a45b2174ae52cfb0ba",
    528172: "a59ac9dce280359afee1843e5cad9c35da34c23f9f381e4122de04ba63b6905a",
}
LIMITS, PAUSE = GU.Limits(3600, 1500), GU.Pause(below_mb=2500, again_mb=4000, stop_mb=1000, longest_s=3600)
WINDOWS_FREE_MB = 5000
SAME, DIFFERENT, NOT_FINISHED, REFUSED, PROGRAM_ERROR = 0, 41, 42, 43, 44
WORD = {SAME: "SAME", DIFFERENT: "DIFFERENT", NOT_FINISHED: "NOT FINISHED", REFUSED: "REFUSED", PROGRAM_ERROR: "PROGRAM ERROR"}
RESULTS, RAW = HERE / "results", HERE / "runs/compile_one"            # runs/ is not followed by git
META = ("moves", "allowed")


class Refused(RuntimeError):
    pass


# ---- the input: made from the stored plan, without its operations ------------------------------------------------------------------------------------------------------------
def planning_result(stored: dict) -> bytes:
    """What the camera route would hand to the compiler for these turns. No reading stands behind it; the hashes of the reading are those of a sentence that says so."""
    import g6_compile as GC
    from g6_camera_run import canon
    from rubiknetic.cube_logic import SOLVED, invert, parse
    from rubiknetic.cube_solve.facelets import cubie_to_facelets
    sol, steps = stored["meta"]["moves"], stored["steps"]
    nobody = hashlib.sha256(b"no reading: the turns are those of a stored plan of round 3").hexdigest()
    return canon({"schema": GC.READING_PLAN_SCHEMAS[0], "reading_sha256": nobody, "result": {
        "schema": GC.READING_PLAN_SCHEMAS[1], "g6_reading_sha256": nobody, "logged_reading_sha256": nobody, "action": "PLAN", "reason": "planned_from_reading", "used": "view1", "compiled": "NOT_COMPILED", "files": {},
        "read_state": "".join(cubie_to_facelets(SOLVED.apply_all(invert(parse(sol))))),
        "plan": {"start_grasp": GC.START_GRASP, "already_done": None, "cost": stored["plan_cost"], "steps": steps, "unrun_edges": stored["unrun_edges"], "turns": sol.split(), "edge_set": GC.EDGE_SET,
                 "counts": GC._plan_counts(steps), "hold": GC.PLAN_HOLD},
        "solver": {"status": "SOLVED", "solution": sol, "length": len(sol.split()), "steps": 0, "short_steps": 0, "long_steps": 0, "short_limit_reached": False, "direction": None, "short_limit": 1, "long_limit": 1}}})


def numbers(x):
    if isinstance(x, dict):
        for v in x.values():
            yield from numbers(v)
    elif isinstance(x, list):
        for v in x:
            yield from numbers(v)
    elif isinstance(x, float):
        yield x


def told(raw: bytes, stored: dict, files: dict) -> list[str]:
    """What the guarded process could copy from: nothing may be found."""
    out = [f"{n} is handed in" for n, (f, h) in files.items() if "compiled/" in n or h in PLANS.values()]
    mine = {x for x in numbers(stored["ops"]) if len(repr(abs(x)).replace(".", "").lstrip("0")) >= 8}                  # results of computing; short numbers such as 0.04 are constants of the compiler
    given = set(numbers(json.loads(raw)))
    if len(mine) < 500:
        out.append("the stored plan has too few numbers to search for")
    return out + [f"{len(mine & given)} numbers of the stored operations stand in the input"] * bool(mine & given)


# ---- the comparison ------------------------------------------------------------------------------------------------------------------------------------------------------------------
def differences(a, b, at: str = "") -> list[tuple]:
    """[(place, stored, made, size or None)]: size only where both are numbers of the same kind."""
    if isinstance(a, dict) and isinstance(b, dict):
        return [x for k in sorted({*a, *b}) for x in (differences(a[k], b[k], f"{at}.{k}") if k in a and k in b else [(f"{at}.{k}", "missing" if k not in a else "there", "missing" if k not in b else "there", None)])]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [x for i, (p, q) in enumerate(zip(a, b)) for x in differences(p, q, f"{at}[{i}]")]
    if json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True):
        return []
    return [(at, a, b, abs(a - b) if type(a) is type(b) is float else None)]


def compare(stored: dict, made: dict) -> dict:
    """{"same", "fields": {field: number of places that differ}, ...}. Every field of the stored plan but ``meta``, of which only the turns and the allowed edges count; no field may be new but ``g6``."""
    fields, places = {}, []
    for k in sorted({*stored, *made} - {"meta", "g6"}):
        d = differences(stored.get(k, "no such field"), made.get(k, "no such field"), k)
        fields[k] = len(d)
        places += d
    d = differences({k: stored["meta"].get(k) for k in META}, {k: (made.get("meta") or {}).get(k) for k in META}, "meta")
    fields["meta: " + ", ".join(META)], places = len(d), places + d
    sizes = [s for *_, s in places if s is not None]
    return {"same": not places, "values_compared": sum(1 for _ in _leaves({k: v for k, v in stored.items() if k != "meta"})) + len(META), "places_that_differ": {k: v for k, v in fields.items() if v}, "largest_difference": max(sizes, default=0.0),
            "decisions_differ": sum(s is None for *_, s in places), "first_places": [[p, a if not isinstance(a, (dict, list)) else "...", b if not isinstance(b, (dict, list)) else "...", s] for p, a, b, s in places[:12]]}


def _leaves(x):
    if isinstance(x, (dict, list)):
        for v in x.values() if isinstance(x, dict) else x:
            yield from _leaves(v)
    else:
        yield x


# ---- before the run --------------------------------------------------------------------------------------------------------------------------------------------------------------------
def git(*a) -> str:
    exe, root = ("git.exe", subprocess.run(["wslpath", "-w", str(REPO)], capture_output=True, text=True, check=True).stdout.strip()) if str(REPO).startswith("/mnt/") else ("git", str(REPO))
    return subprocess.run([exe, "--no-optional-locks", "-c", "safe.directory=*", "-C", root, *a], capture_output=True, check=True, timeout=60).stdout.decode("utf-8", "replace")


def code_problems() -> tuple[list[str], str]:
    """The code of a run is a commit that is on the server."""
    head = git("rev-parse", "HEAD").strip()
    p = ["files that git follows are changed"] if git("status", "--porcelain", "--untracked-files=no").strip() else []
    if not re.search(r"^\s*origin/", git("branch", "-r", "--contains", head), re.M):
        p.append("the commit is not on the server")
    return p + [f"{n} is not in git" for n in (START_FILE, "experiments/D49_g6_offline/g6_compile_one.py") if not git("ls-files", "--", n).strip()], head


def windows_free_mb() -> int | None:
    """WSL's own number does not know how much the rest of the machine has left."""
    try:
        t = subprocess.run(["/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe", "-NoProfile", "-NonInteractive", "-Command", "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory"],
                           capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL).stdout.strip()
        return int(t) // 1024
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def approval_problems(pid: str | None, seed: int) -> list[str]:
    """The user's yes must stand on main, in a row of its own that names this plan. Read only."""
    if not pid or not re.fullmatch(r"P-[0-9]+", pid):
        return ["--approval P-NNN is needed: the row on main with the user's yes to this plan"]
    rows = [x for x in git("show", "origin/main:docs/DECISION_LOG.md").splitlines() if x.startswith(f"| {pid} |")]
    if len(rows) != 1:
        return [f"{pid} stands {len(rows)} times on main"]
    last = rows[0].rstrip().rstrip("|").rpartition("|")[2]
    return ([] if "APPROVED (USER DECISION" in last and "NOT APPROVED" not in last else [f"{pid} is not a yes of the user"]) + ([] if f"seq_{seed}" in rows[0] else [f"{pid} does not name seq_{seed}"])


def tried_before(seed: int, pid: str | None) -> list[str]:
    """One try for each plan and row. A result without an end is a try too: the run was stopped."""
    out = []
    for f in sorted(RESULTS.glob(f"g6_compile_one_{seed}_*.json")):
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            r = {}
        if r.get("exit_code") != REFUSED and (r.get("approval") == pid or "approval" not in r):
            out.append(f"a try with this approval was made already: {f.name}")
    return out


def run_a_problems(seed: int) -> list[str]:
    """The nine others wait for run A."""
    if seed == RUN_A:
        return []
    for f in RESULTS.glob(f"g6_compile_one_{RUN_A}_*.json"):
        r = json.loads(f.read_text(encoding="utf-8"))
        if r.get("exit_code") == SAME and r.get("inside_sha256") == GU.CHILD_SHA256 and r.get("list_sha256") == GU.sha256(CS.LIST):
            return []
    return [f"run A (seq_{RUN_A}) is not SAME with today's guard and list"]


def ready(model: Path, seed: int) -> tuple[GU.Program, bytes, dict, dict]:
    """(program, input, list, all files); ``Refused`` if anything does not fit. Starts nothing."""
    d = json.loads(CS.LIST.read_text(encoding="utf-8"))
    try:
        p = CS.program(d, model)
    except (OSError, ValueError, StopIteration) as e:
        raise Refused(str(e)) from None
    bad = CS.reach_problems(d)
    if bad:
        raise Refused("; ".join(bad[:3]))
    f = model / STORED.format(seed)
    if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest() != PLANS[seed]:
        raise Refused(f"the stored plan seq_{seed} is missing or not that of round 3")
    stored = json.loads(f.read_bytes())
    files = {**p.files, START_FILE: (str(REPO / START_FILE), GU.sha256(REPO / START_FILE))}
    p = GU.Program("g6_compile_one_inside", files, p.program_path, p.packages, p.preload, disk=True)
    raw = planning_result(stored)
    bad = told(raw, stored, files) + GU.input_problems("compile_plan", [raw])
    if bad:
        raise Refused("; ".join(bad))
    return p, raw, d, files


# ---- the run ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def run(p: GU.Program, raw: bytes, d: dict, seed: int, model: Path, about: dict, out: Path, keep: Path) -> int:
    clean = lambda t: CS.clean(t, d, p.files, model)  # noqa: E731
    said = {"what": f"plan seq_{seed} of round 3 compiled in the guarded process and compared with the stored one; no simulation step (UNSCORED)", "begun": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **about,
            "stored_plan_sha256": PLANS[seed], "input_sha256": hashlib.sha256(raw).hexdigest(), "mujoco": d["mujoco"], "list_sha256": GU.sha256(CS.LIST), "guard_sha256": GU.sha256(Path(GU.__file__)), "inside_sha256": GU.CHILD_SHA256,
            "limits": {"seconds": LIMITS.seconds, "megabytes": LIMITS.megabytes, "halted_below_mb": PAUSE.below_mb}}
    with open(out, "x", encoding="utf-8", newline="\n") as f:                 # before the start: a run that is stopped leaves the trace of its try
        f.write(json.dumps({**said, "result": "BEGUN, NO END"}, indent=1) + "\n")
    began, code, answer, seen = time.monotonic(), PROGRAM_ERROR, None, [0.0]

    def tell(used, peak, halted):
        seen[0] = max(seen[0], peak)
        print(f"  {used / 60:.0f} min, at most {peak:.0f} MB{', halted: memory is short' if halted else ''}", flush=True)
    try:
        answer = GU.call("compile_plan", [raw], p, LIMITS, pause=PAUSE, tell=tell)
        said.update(seconds=round(answer.seconds, 1), halted_s=round(answer.halted, 1), halts=answer.pauses, peak_mb=round(answer.peak_mb))
        keep.parent.mkdir(parents=True, exist_ok=True)
        keep.write_text(json.dumps(answer.reply, sort_keys=True), encoding="utf-8")                                       # as it came, for looking at a difference; git does not follow this folder
        said["made_plan_sha256"] = hashlib.sha256(keep.read_bytes()).hexdigest()
        stored = json.loads((model / STORED.format(seed)).read_bytes())       # only now
        c = said["comparison"] = compare(stored, answer.reply)
        import g6_compile as GC
        checked = GC.checked_outside(json.loads(json.dumps(answer.reply)), raw)
        said["check_outside"] = checked["g6"]["status"] if checked["fail"] is None else {"status": checked["g6"]["status"], "fail": clean(json.dumps(checked["fail"]))[:400]}
        code = DIFFERENT if not c["same"] else SAME if said["check_outside"] == "COMPILED" else PROGRAM_ERROR
    except GU.GuardFailed as e:
        code = NOT_FINISHED if e.kind in ("time", "memory") or "ended from outside" in str(e) else PROGRAM_ERROR
        said.update(kind=e.kind, text=clean(str(e)), error_output=clean(e.said).splitlines(), seconds_in_all=round(time.monotonic() - began, 1), peak_mb_at_least=round(seen[0]))
    except Exception as e:  # noqa: BLE001  (an error in the comparison is not a difference)
        said.update(kind="comparison", text=clean(f"{type(e).__name__}: {e}")[:400])
    said["result"], said["exit_code"] = WORD[code], code
    text = json.dumps(said, indent=1)
    if clean(text) != text:                                                   # the places that differ may hold a name
        said["comparison"].pop("first_places", None)
        text = clean(json.dumps(said, indent=1))
    out.write_text(text + "\n", encoding="utf-8", newline="\n")
    print(text)
    print("written to", out.name)
    return code


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", type=Path, required=True, help="the checkout with the robot model and round 3's plans; only read")
    ap.add_argument("--plan", type=int, choices=sorted(PLANS), default=RUN_A)
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--rehearse", action="store_true")
    ap.add_argument("--approval", metavar="P-NNN")
    a = ap.parse_args(argv)
    model = a.model.resolve()
    try:
        p, raw, d, files = ready(model, a.plan)
        print(f"seq_{a.plan}: {len(files)} files are the pinned ones; the input ({len(raw)} bytes) holds no number of the stored operations")
        if a.rehearse or a.run:
            bad, _ = CS.rehearse(d, {n: v for n, v in files.items() if n != START_FILE})
            if bad:
                raise Refused("; ".join(CS.clean(x, d, files, model) for x in bad))
            print("rehearsal with stand-ins: nothing is missing")
        why = [x for x in (CS.busy(),) if x]
        win = windows_free_mb()
        why += [] if win is not None and win >= WINDOWS_FREE_MB else [f"Windows has {win} MB free, {WINDOWS_FREE_MB} are needed"]
        probs, head = code_problems()
        why += probs + tried_before(a.plan, a.approval) + run_a_problems(a.plan) + approval_problems(a.approval, a.plan)
    except (Refused, OSError, subprocess.SubprocessError) as e:
        print("REFUSED:", e)
        return REFUSED
    if not a.run:
        print(f"Windows has {win} MB free; commit {head[:8]}. DRY RUN: nothing was started. " + ("A run would be refused now:\n  " + "\n  ".join(why) if why else "A run could begin."))
        return SAME
    if why:
        print("REFUSED:\n  " + "\n  ".join(why))
        return REFUSED
    name = f"{a.plan}_{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.json"
    print(f"begins; at most {LIMITS.seconds / 60:.0f} minutes; the ordinary compile took 15 to 28 minutes", flush=True)
    return run(p, raw, d, a.plan, model, {"commit": head, "approval": a.approval}, RESULTS / f"g6_compile_one_{name}", RAW / name)


if __name__ == "__main__":
    sys.exit(main())
