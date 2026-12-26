"""Two long made-up plans: does a plan for a whole cube compile in the guard, how long does it take, are its gaps real? (UNSCORED; PROPOSAL; question, rule, outcomes and limits: G6_LONG_PLANS_2026-12-26.md)

  python -B g6_compile_long.py --model CHECKOUT                                 dry run for the next step: checks everything, starts nothing (code 45)
  python -B g6_compile_long.py --status                                         what is done
  python -B replay_g6_compile.py long --model CHECKOUT --approval P-NNN --sequence     THE RUN, in a window of its own: every step of SEQUENCE that has no answer yet
  ... --step compile-880021                                                     one step (the sequence starts each step so)
  python -B g6_compile_long.py --model CHECKOUT --kept compile-880021_TIME      judges a finished answer once more that was kept in runs/compile_long/; computes nothing again, no try

Codes: compile 0 COMPILED, 51 NO PLAN, 53 CHECKS DISAGREE; gaps 0 GAPS GOOD, 52 GAPS BAD, 54 NOT MEASURED; outside 0 SAME, 41 DIFFERENT; every step 42 NOT FINISHED, 43 REFUSED, 44 PROGRAM ERROR; 45 dry run or status.
The checks before a start, the window, the processor, the halting and the comparison are those of runs A and B (``g6_compile_one.py``, unchanged)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import g6_compile_one as ONE  # noqa: E402
import g6_run_b as B  # noqa: E402

CS, GU, REPO = ONE.CS, ONE.GU, ONE.REPO
SPEC = "experiments/D49_g6_offline/s0_dryrun/specs/spec_{}.json"
PLANS = {880021: "45cc969d0200f14cae47e4232e129711d8cb5fab06c510685e20c54a16850458", 880020: "c2d381ba45dd4ecc8c4817c086a76e36737d62b35badc8e1380ac8021b00ecf3"}      # as in s1_compile.sh
SEQUENCE = ("compile-880021", "compile-880020", "gaps-880021", "gaps-880020", "outside-880021")          # the question first; what was never tried with real parts comes after it
START_FILE = "experiments/D49_g6_offline/g6_compile_long_inside.py"
START_FILES = (START_FILE, ONE.START_FILE)
LIMITS, PAUSE, GAP_LIMITS = GU.Limits(6.5 * 3600, 1500), ONE.PAUSE, GU.Limits(1200, 1500)      # 400 tried steps at the slowest pace of round 3 (53.9 s) take 6.0 hours
GOOD, NO_PLAN, GAPS_BAD, DISAGREE, NOT_MEASURED, DIFFERENT, NOT_FINISHED, REFUSED, PROGRAM_ERROR, DRY = 0, 51, 52, 53, 54, ONE.DIFFERENT, ONE.NOT_FINISHED, ONE.REFUSED, ONE.PROGRAM_ERROR, ONE.DRY
WORDS = {"compile": "COMPILED", "gaps": "GAPS GOOD", "outside": "SAME"}
WORD = {NO_PLAN: "NO PLAN", GAPS_BAD: "GAPS BAD", DISAGREE: "CHECKS DISAGREE", NOT_MEASURED: "NOT MEASURED", DIFFERENT: "DIFFERENT", NOT_FINISHED: "NOT FINISHED", REFUSED: "REFUSED", PROGRAM_ERROR: "PROGRAM ERROR"}
ANSWERS = (GOOD, NO_PLAN)                                              # after these the sequence goes on
RESULTS, RAW = HERE / "results", HERE / "runs/compile_long"            # runs/ is not followed by git
NOBODY = hashlib.sha256(b"no reading: the turns are those of a made-up long development draw").hexdigest()


def parts(step: str) -> tuple[str, int]:
    kind, _, draw = step.partition("-")
    return kind, int(draw)


# ---- the input --------------------------------------------------------------------------------------------------------------------------------------------------------------------
def spec_of(draw: int) -> dict:
    raw = (REPO / SPEC.format(draw)).read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != PLANS[draw]:
        raise ONE.Refused(f"spec_{draw} is not the file fixed on 2026-12-24")
    return json.loads(raw)


def planning_result(spec: dict) -> bytes:
    """As for runs A and B; the hashes of the reading are those of a sentence that says that there was none."""
    from g6_camera_run import canon
    d = json.loads(ONE.planning_result(spec))
    d["reading_sha256"] = d["result"]["g6_reading_sha256"] = d["result"]["logged_reading_sha256"] = NOBODY
    return canon(d)


def ready(model: Path, draw: int) -> tuple:
    """(program, input, list, files, spec); ``Refused`` if anything does not fit. Starts nothing."""
    d = json.loads(CS.LIST.read_text(encoding="utf-8"))
    try:
        p = CS.program(d, model)
    except (OSError, ValueError, StopIteration) as e:
        raise ONE.Refused(str(e)) from None
    bad = CS.reach_problems(d)
    if bad:
        raise ONE.Refused("; ".join(bad[:3]))
    spec = spec_of(draw)
    raw = planning_result(spec)
    files = {**p.files, **{n: (str(REPO / n), GU.sha256(REPO / n)) for n in START_FILES}}
    bad = GU.input_problems("compile_plan", [raw]) + [f"{n} is handed in" for n in files if "compiled/" in n or "specs/" in n]
    if bad:
        raise ONE.Refused("; ".join(bad))
    return GU.Program("g6_compile_long_inside", files, p.program_path, p.packages, p.preload, disk=True), raw, d, files, spec


# ---- answers -------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def why_no_plan(made: dict) -> dict:
    """In the words of the page: limit, jump, no way."""
    fail, search = made["fail"], made.get("search") or {}
    kind = "jump" if fail.get("kind") == "continuity" else "limit" if (made.get("g6") or {}).get("search_limit_reached") else "no way"
    return {"reason": kind, "compiler_says": {k: fail[k] for k in ("step", "op", "kind", "why") if fail.get(k) is not None}, "operations_in_the_part_that_was_found": len(made.get("ops") or []), "of": len(made.get("steps") or []), "search": search}


def judge_compile(said: dict, made: dict, raw: bytes, spec: dict) -> int:
    import g6_compile as GC
    import gap_check as GAP
    said["search"], said["operations"] = made.get("search"), len(made.get("ops") or [])
    checked = GC.checked_outside(json.loads(json.dumps(made)), raw)
    if made["fail"] is not None:
        said["no_plan"] = why_no_plan(made)
        return NO_PLAN
    if checked["fail"] is not None:                                            # the compiler says complete, the static check says no: one of two programs of ours is wrong, or a setting is
        said["static_check_says"] = checked["fail"]
        return DISAGREE
    turns = [o["move"] for o in made["ops"] if o["op"] == "turn"]
    bad = GAP.whole(GAP.read_plan(json.dumps(made).encode())) + ([] if turns == spec["meta"]["moves"].split() else ["other turns than asked"]) + ([] if len(made["ops"]) == len(spec["steps"]) else ["not one operation for each step"])
    said["check_outside"], said["whole"] = checked["g6"]["status"], bad or True
    choices = [o["plan"]["branch"] for o in made["ops"] if "branch" in o["plan"]]
    said["choices"] = {"in_all": len(choices), "not_the_first": sum(map(bool, choices))}
    return GOOD if checked["g6"]["status"] == "COMPILED" and not bad else PROGRAM_ERROR


def judge_outside(said: dict, made: dict, inside: dict) -> int:
    c = said["comparison"] = ONE.compare(made, inside)
    return GOOD if c["same"] else DIFFERENT


def judge_gaps(said: dict, ours: dict) -> int:
    (name, r), = ours["plans"].items()
    said["gap_check"] = {"plan": name, "complete": ours.get("complete"), **{k: r.get(k) for k in ("state", "paths", "least", "touches", "near", "below", "not_measured")}}
    if r["state"] in ("TOUCHES", "NEAR"):
        return GAPS_BAD
    return GOOD if r["state"] in ("OK", "BELOW") and ours.get("complete") is True else NOT_MEASURED         # that says nothing about the plan (review 8a0f205d, N2)


# ---- one step, with its result file whatever happens ------------------------------------------------------------------------------------------------------------------------------------
def attempt(step: str, said: dict, out: Path, keep: Path, work, judge, clean) -> int:
    """``work(tell)`` -> (answer, figures); ``judge(said, answer)`` -> code. After the pattern of ``g6_compile_one.run``: a trace before the start, the answer written at once and again if the disk refuses it,
    signals that end it in good order, a result file in every case."""
    said = {"step": step, "begun": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **said}
    with open(out, "x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({**said, "result": "BEGUN, NO END"}, indent=1) + "\n")
    began, code, answer, made, seen, had_window, log = time.monotonic(), PROGRAM_ERROR, None, None, [0.0], ONE.window(), keep.with_suffix(".log")

    def tell(used, peak, halted):
        seen[0] = max(seen[0], peak)
        line = f"  {time.strftime('%H:%M:%S')}: {step}, {used / 60:.0f} min, at most {peak:.0f} MB{', halted: memory is short' if halted else ''}; {GU._available_mb()} MB available"
        try:
            log.parent.mkdir(parents=True, exist_ok=True)
            with open(log, "a", encoding="utf-8", newline="\n") as f:
                f.write(line + "\n")
        except OSError:
            pass
        ONE.say(line)
        if had_window and not ONE.window():
            raise ONE.Stopped("the window is gone")

    def stop(number, _frame):
        for s in ONE.ENDS:
            signal.signal(s, signal.SIG_IGN)
        raise ONE.Stopped(signal.Signals(number).name)
    before = {s: signal.signal(s, stop) for s in ONE.ENDS}
    try:
        answer, figures = work(tell)
        said.update(figures)
        made = json.dumps(answer, sort_keys=True)
        said["kept"] = {"file": keep.name, "sha256": hashlib.sha256(made.encode()).hexdigest()}
        ONE.write_down(keep, made)                                            # before any check of ours: hours of work
        ONE.write_down(out, json.dumps({**said, "result": "BEGUN, NO END"}, indent=1) + "\n")                          # with its checksum
        code = judge(said, answer)
    except GU.GuardFailed as e:
        code = NOT_FINISHED if e.kind in ("time", "memory") or re.search(r"barrier: SIG(KILL|TERM|HUP|INT|QUIT)\b", str(e)) else PROGRAM_ERROR
        said.update(kind=e.kind, text=clean(str(e)), error_output=clean(e.said).splitlines())
    except (ONE.Stopped, KeyboardInterrupt) as e:
        code = NOT_FINISHED
        said.update(kind="stopped", text=f"ended from outside: {e or 'Ctrl-C'}")
    except Exception as e:  # noqa: BLE001
        said.update(kind="program", text=clean(f"{type(e).__name__}: {e}")[:400])
    for s in ONE.ENDS:
        signal.signal(s, signal.SIG_IGN)
    if answer is not None:                                                    # a signal in the moment of writing must not lose a finished answer (review 8a0f205d, N3)
        made = made or json.dumps(answer, sort_keys=True)
        said["kept"] = {"file": keep.name, "sha256": hashlib.sha256(made.encode()).hexdigest()}
        if not ONE.kept_well(keep, said["kept"]["sha256"]):
            lost = ONE.write_down(keep, made, ONE.TRIES)
            said["kept"]["written"] = f"no ({lost})" if lost else "at a later try"
    said.setdefault("seconds", round(time.monotonic() - began, 1))
    if seen[0]:
        said.setdefault("peak_mb", round(seen[0]))
    said["result"], said["exit_code"] = WORDS[parts(step)[0]] if code == GOOD else WORD[code], code
    text = clean(json.dumps(said, indent=1))
    if ONE.write_down(out, text + "\n", ONE.TRIES):
        ONE.say("THE RESULT COULD NOT BE WRITTEN. It stands here only:")
    ONE.say(text)
    for s, h in before.items():
        signal.signal(s, h)
    return code


# ---- the work itself --------------------------------------------------------------------------------------------------------------------------------------------------------------------
def inside(program: GU.Program, raw: bytes):
    def work(tell):
        a = GU.call("compile_plan", [raw], program, LIMITS, pause=PAUSE, tell=tell)
        return a.reply, {"seconds": round(a.seconds, 1), "peak_mb": round(a.peak_mb), "halted_s": round(a.halted, 1), "halts": a.pauses}
    return work


def bind() -> None:
    B.ctypes.CDLL(None).prctl(1, signal.SIGKILL, 0, 0, 0)              # an ordinary process ends with this program, as the guarded one does


def child(argv: list, tell, limits: GU.Limits) -> dict:
    """An ordinary process of our own with the limits and the halting of the guarded one."""
    p = subprocess.Popen(argv, cwd=REPO, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, preexec_fn=bind, start_new_session=True,
                         env={"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"})
    # PATH as here: gap_check.py asks git.exe for the commit; without it, git of WSL needs minutes on a Windows disk
    clock, peak, minute, text = GU._Clock(), 0.0, 1, b""
    halt = GU._Halt(PAUSE, p.pid, clock)
    os.set_blocking(p.stdout.fileno(), False)
    try:
        while p.poll() is None:
            time.sleep(0.1)
            used = clock.used()
            halt.look(True)
            text = (text + (p.stdout.read() or b""))[-20_000:]
            peak = max(peak, GU._peak_mb(p.pid) or 0.0)
            if used > limits.seconds or GU._processor_s(p.pid) > limits.seconds:
                raise GU.GuardFailed("time", f"more than {limits.seconds:g} s, outside the guard")
            if peak > limits.megabytes:
                raise GU.GuardFailed("memory", f"more than {limits.megabytes} MB, outside the guard")
            if used + halt.seconds >= 60 * minute:
                minute += 1
                tell(used, peak, halt.on)
        text += p.stdout.read() or b""
    finally:
        if p.poll() is None:
            os.killpg(p.pid, signal.SIGKILL)                                   # it has a group of its own: what it started itself ends too
        p.wait()
        p.stdout.close()
    if -p.returncode in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT, signal.SIGKILL):
        raise ONE.Stopped(f"{signal.Signals(-p.returncode).name} to the ordinary process")
    if p.returncode < 0:                                                       # a crash is our error, not somebody's wish
        raise RuntimeError(f"the ordinary process crashed with signal {-p.returncode}")
    return {"code": p.returncode, "last_line": (text.decode("utf-8", "replace").strip().splitlines() or [""])[-1], "seconds": round(clock.used(), 1), "peak_mb": round(peak), "halted_s": round(halt.seconds, 1), "halts": halt.times}


FIGURES = ("seconds", "peak_mb", "halted_s", "halts")

# The ordinary way of round 3 (``g6_compile._compile_one_inner``); only the place of the robot model is another one, in memory.
ORDINARY = """import json, sys
from pathlib import Path
here, model, spec, keep = map(Path, sys.argv[1:5])
sys.path[:0] = [str(here), str(here.parents[1] / "src"), str(here.parent / "P2_robot_model")]
import g6_compile as G
import build_model as bm
bm.OUT_DIR = model / Path(bm.OUT_DIR).relative_to(here.parents[1])
s = json.loads(spec.read_text(encoding="utf-8"))
G._init(G.G4_R2["k"], list(G.G4_R2["exclude_ranks"]))
G._compile_one_inner(G.Task(0, s["meta"]["moves"], int(sys.argv[5]), str(keep), G.G4_R2["allowed_tag"], "long development plan, ordinary way"))
"""


def outside(model: Path, draw: int, folder: Path):
    def work(tell):
        r = child([sys.executable, "-B", "-c", ORDINARY, str(HERE), str(model), str(REPO / SPEC.format(draw)), str(folder), str(draw)], tell, LIMITS)
        f = folder / f"seq_{draw}.json"
        if r["code"] or not f.is_file():
            raise RuntimeError(r["last_line"] or "no plan file")
        return json.loads(f.read_text(encoding="utf-8")), {k: r[k] for k in FIGURES}
    return work


def gaps(model: Path, plan: Path, result: Path, folder: Path):
    def work(tell):
        folder.mkdir(parents=True, exist_ok=True)
        ours = folder / "gaps.json"
        r = child([sys.executable, "-B", str(HERE / "gap_check.py"), "--code", str(model), "--counted", "--known", str(result), "--out", str(ours), "--plans", str(plan)], tell, GAP_LIMITS)
        if not ours.is_file():
            raise RuntimeError(r["last_line"] or "gap_check.py gave no result")
        return json.loads(ours.read_text(encoding="utf-8")), {k: r[k] for k in FIGURES}
    return work


# ---- what is done, and what may begin ----------------------------------------------------------------------------------------------------------------------------------------------------
def results(step: str) -> list[dict]:
    out = []
    for f in sorted(RESULTS.glob(f"g6_long_{step}_*.json")):
        try:
            out.append({**json.loads(f.read_text(encoding="utf-8")), "file": f})
        except (OSError, ValueError):
            out.append({"result": "NOT READABLE", "file": f})
    return out


def todays(r: dict) -> bool:
    return r.get("inside_sha256") == GU.CHILD_SHA256 and r.get("list_sha256") == GU.sha256(CS.LIST)


def answer_of(step: str) -> dict | None:
    """The result that answers this step with today's guard and list, or None. One that was judged afterwards goes before the first one."""
    return next((r for r in reversed(results(step)) if r.get("exit_code") in (GOOD, NO_PLAN, GAPS_BAD, DISAGREE, DIFFERENT) and todays(r)), None)


def unjudged(step: str) -> str | None:
    """Name of a finished answer that is kept, but has no word yet: the run was cut off, or a check of ours failed, after the work was done. It is judged, never made again."""
    for r in [] if answer_of(step) else reversed(results(step)):
        name = r["file"].stem.removeprefix("g6_long_").removesuffix("_judged")
        if r.get("exit_code") in (None, NOT_FINISHED, PROGRAM_ERROR) and todays(r) and ONE.kept_well(RAW / f"{name}.json", (r.get("kept") or {}).get("sha256")):
            return name
    return None


def tried_before(step: str, pid: str | None, again: bool) -> list[str]:
    """One try for each step and row; a try that was cut off from outside before an answer may begin again, three tries in all, if the row says so."""
    if unjudged(step):
        return [f"a finished answer is kept and has no word yet: --kept {unjudged(step)}; nothing is made again"]
    out, stops = [], 0
    for r in results(step):
        if r.get("exit_code") == REFUSED or r.get("approval", pid) != pid:
            continue
        if again and (r.get("result") == "BEGUN, NO END" or r.get("exit_code") == NOT_FINISHED and r.get("kind") == "stopped"):
            stops += 1
        else:
            out.append(f"a try with this approval was made already: {r['file'].name}")
    return out + ([f"cut off {stops} times already"] if stops >= ONE.MOST_STOPS else [])


def approval_problems(pid: str | None) -> list[str]:
    """One row for the whole sequence; it must name both draws."""
    rows = ONE.rows_of(pid)
    if len(rows) != 1:
        return ["--approval P-NNN is needed: one row on main with the user's yes to these two long plans"]
    last = rows[0].rstrip().rstrip("|").rpartition("|")[2]
    return ([] if "APPROVED (USER DECISION" in last and "NOT APPROVED" not in last else [f"{pid} is not a yes of the user"]) + [f"{pid} does not name draw {n}" for n in PLANS if not re.search(rf"\b{n}\b", rows[0])]


def kept_plan(draw: int) -> tuple[Path, dict] | None:
    """(file, result) of the compile inside, if its plan is still there as it was."""
    r = answer_of(f"compile-{draw}")
    if r is None:
        return None
    f = RAW / r["kept"]["file"]
    return (f, r) if f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest() == r["kept"]["sha256"] else None


def step_problems(step: str) -> list[str]:
    kind, draw = parts(step)
    have = kept_plan(draw) if kind != "compile" else None
    if kind == "gaps":
        return [] if have and have[1]["exit_code"] == GOOD else [f"there is no compiled plan of {draw} to measure"]
    return [f"compile-{draw} has no kept answer to compare with"] if kind == "outside" and not have else []


def judge_for(step: str, raw: bytes, spec: dict):
    """The check that belongs to this step; the same after the work and for a kept answer."""
    kind, draw = parts(step)

    def compile_(said, made):
        code = judge_compile(said, made, raw, spec)
        if code == GOOD:                                                       # in this form gap_check.py takes the result for the list that names the plan
            said["plans"] = [{"file": said["kept"]["file"], "sha256": said["kept"]["sha256"], "moves": spec["meta"]["moves"]}]
        return code

    def outside_(said, made):
        return judge_outside(said, made, json.loads(kept_plan(draw)[0].read_text(encoding="utf-8")))
    return {"compile": compile_, "outside": outside_, "gaps": judge_gaps}[kind]


def judge_kept(name: str, model: Path) -> int:
    """A finished answer that is kept, looked at again. Its first result stays as it is; the word stands in a file beside it."""
    step = name.partition("_")[0]
    old, keep = RESULTS / f"g6_long_{name}.json", RAW / f"{name}.json"
    try:
        if step not in SEQUENCE:
            raise ONE.Refused(f"{name} is no step of this run")
        _, raw, d, files, spec = ready(model, parts(step)[1])
        begun = json.loads(old.read_text(encoding="utf-8"))
        if begun.get("input_sha256") != hashlib.sha256(raw).hexdigest() or begun.get("inside_sha256") != GU.CHILD_SHA256 or begun.get("list_sha256") != GU.sha256(CS.LIST):
            raise ONE.Refused("the kept answer was made from another input, or with another guard or list")
        if not ONE.kept_well(keep, (begun.get("kept") or {}).get("sha256")):
            raise ONE.Refused("the kept answer is torn, or not the one whose checksum was written down")
        if parts(step)[0] == "outside" and not kept_plan(parts(step)[1]):
            raise ONE.Refused("the plan from inside is not there to compare with")
    except (ONE.Refused, OSError, ValueError) as e:
        ONE.say(f"REFUSED: {e}")
        return REFUSED
    said = {**{k: v for k, v in begun.items() if k not in ("result", "exit_code", "kind", "text", "error_output")}, "judged_afterwards": True, "from": old.name, "kept": {"file": keep.name, "sha256": hashlib.sha256(keep.read_bytes()).hexdigest()}}
    try:
        code = judge_for(step, raw, spec)(said, json.loads(keep.read_text(encoding="utf-8")))
    except Exception as e:  # noqa: BLE001
        code = PROGRAM_ERROR
        said.update(kind="program", text=f"{type(e).__name__}: {e}"[:400])
    said["result"], said["exit_code"] = WORDS[parts(step)[0]] if code == GOOD else WORD[code], code
    text = CS.clean(json.dumps(said, indent=1), d, files, model)
    if ONE.write_down(old.with_name(f"{old.stem}_judged.json"), text + "\n", ONE.TRIES):
        ONE.say("THE RESULT COULD NOT BE WRITTEN. It stands here only:")
    ONE.say(text)
    return code


def one_step(step: str, model: Path, pid: str | None, start: bool, patient: bool = False) -> int:
    kind, draw = parts(step)
    try:
        program, raw, d, files, spec = ready(model, draw)
        clean = lambda t: CS.clean(t, d, files, model)  # noqa: E731
        why = [x for x in (ONE.at_work(),) if x and not start]
        probs, head = ONE.code_problems()
        why += probs + [f"{n} is not in git" for n in ("experiments/D49_g6_offline/g6_compile_long.py", START_FILE) if not ONE.git("ls-files", "--", n).strip()]
        why += tried_before(step, pid, any(ONE.AGAIN in x for x in ONE.rows_of(pid))) + approval_problems(pid) + step_problems(step)
        if start and not ONE.window():
            why.append("a run needs a window of its own (page, section 7)")
        passing, win, cpu, idle = ONE.what_passes(ONE.ASK_AGAIN_S if patient and not why else 0.0)                           # it waits only if nothing else is wrong
        why += passing
        if start and not why and kind == "compile":
            bad, _ = CS.rehearse(d, {n: v for n, v in files.items() if n not in START_FILES})
            why += [clean(x) for x in bad]
    except (ONE.Refused, OSError, subprocess.SubprocessError) as e:
        ONE.say(f"REFUSED: {e}")
        return REFUSED
    if not start:
        ONE.say(f"{step}: {len(files)} files are the pinned ones, the input has {len(raw)} bytes, {len(spec['steps'])} operations are planned; Windows has {win} MB free; commit {head[:8]}; processor {cpu} was idle for {idle:.0%}.\n"
                "DRY RUN: nothing was started. " + ("This step would be refused now:\n  " + "\n  ".join(why) if why else "This step could begin."))
        return DRY
    if why:
        ONE.say("REFUSED:\n  " + "\n  ".join(why))
        return REFUSED
    ONE.give_processor(cpu)
    name = f"{step}_{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}"
    out, keep, folder = RESULTS / f"g6_long_{name}.json", RAW / f"{name}.json", RAW / name
    said = {"what": "long made-up development plan; static geometry, no simulation step (UNSCORED)", "draw": draw, "turns": len(spec["meta"]["moves"].split()), "operations_planned": len(spec["steps"]), "commit": head, "approval": pid,
            "processor": cpu, "mujoco": d["mujoco"], "spec_sha256": PLANS[draw], "input_sha256": hashlib.sha256(raw).hexdigest(), "list_sha256": GU.sha256(CS.LIST), "guard_sha256": GU.sha256(Path(GU.__file__)), "inside_sha256": GU.CHILD_SHA256}
    judge = judge_for(step, raw, spec)
    if kind == "compile":
        return attempt(step, said, out, keep, inside(program, raw), judge, clean)
    plan, first = kept_plan(draw)
    said["plan_sha256"] = first["kept"]["sha256"]
    return attempt(step, said, out, keep, outside(model, draw, folder) if kind == "outside" else gaps(model, plan, first["file"], folder), judge, clean)


# ---- the sequence --------------------------------------------------------------------------------------------------------------------------------------------------------------------------
COMMAND = [sys.executable, "-B", str(HERE / "g6_compile_long.py")]


def nothing_to_do(step: str) -> bool:
    """No gaps without a plan."""
    kind, draw = parts(step)
    r = answer_of(f"compile-{draw}") if kind == "gaps" else None
    return r is not None and r["exit_code"] == NO_PLAN


def status() -> str:
    lines = []
    for s in SEQUENCE:
        r = answer_of(s) or (results(s) or [{}])[-1]
        what = "no plan, nothing to measure" if nothing_to_do(s) else r.get("result", "not begun") + (f": {r['no_plan']['reason']}" if "no_plan" in r else "")
        lines.append(f"  {s:<16} {what}" + (f", {r['seconds'] / 60:.0f} min, {r.get('peak_mb', '?')} MB" if "seconds" in r else ""))
    return "\n".join(lines)


def start_step(argv: list) -> int:
    """As ``g6_run_b.one``: a signal to this program is handed on, and the end of the step is waited for."""
    p, asked = subprocess.Popen(argv, preexec_fn=B.end_with_me), []

    def stop(number, _frame):
        asked.append(number)
        p.send_signal(signal.SIGTERM)
    before = {s: signal.signal(s, stop) for s in ONE.ENDS}
    try:
        code = p.wait()
    finally:
        for s, h in before.items():
            signal.signal(s, h)
    return NOT_FINISHED if code < 0 or asked and code in ANSWERS else code


def sequence(model: Path, pid: str | None) -> int:
    ONE.say(status())
    bad = approval_problems(pid)                                               # at once, not after hours
    if bad:
        ONE.say("REFUSED:\n  " + "\n  ".join(bad))
        return REFUSED
    begun = False
    for s in SEQUENCE:
        have = answer_of(s)
        if nothing_to_do(s) or have is not None and have["exit_code"] in ANSWERS:
            continue
        ONE.say(f"\n=== {s}")
        code = have["exit_code"] if have is not None else start_step([*COMMAND, "--model", str(model), *(["--kept", unjudged(s)] if unjudged(s) else ["--step", s, "--approval", pid, *["--patient"] * begun])])
        begun = True                                                           # the first one is refused at once: somebody sits at the window
        if code not in ANSWERS or answer_of(s) is None:
            ONE.say(f"\nSTOPPED at {s}: {WORD.get(code, f'code {code}') if code not in ANSWERS else 'no result file'}. No further step is begun.\n{status()}")
            return PROGRAM_ERROR if code in ANSWERS else code
    ONE.say(f"\nEVERY STEP HAS ITS ANSWER\n{status()}")
    return GOOD


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", type=Path, help="the checkout with the robot model; only read")
    ap.add_argument("--approval", metavar="P-NNN")
    ap.add_argument("--patient", action="store_true", help="from the sequence: asks again for some minutes for what passes by itself")
    do = ap.add_mutually_exclusive_group()
    do.add_argument("--sequence", action="store_true")
    do.add_argument("--step", choices=SEQUENCE)
    do.add_argument("--status", action="store_true")
    do.add_argument("--kept", metavar="STEP_TIME", help="name of a kept answer in runs/compile_long/, without .json")
    a = ap.parse_args(argv)
    if a.status:
        ONE.say(status() + f"\n  {ONE.at_work() or 'no window of these programs is at work'}")
        return DRY
    if a.model is None:
        ap.error("--model is needed")
    model = a.model.resolve()
    if a.kept or a.sequence or a.step:
        try:
            with ONE.only_one("sequence" if a.sequence else "step"):
                code = judge_kept(a.kept.removesuffix(".json"), model) if a.kept else sequence(model, a.approval) if a.sequence else one_step(a.step, model, a.approval, True, a.patient)
                alone = a.sequence or ONE.holder("sequence") is None
        except ONE.Refused as e:                                               # before anything was written
            ONE.say(f"REFUSED: {e}")
            code, alone = REFUSED, a.sequence or ONE.holder("sequence") != os.getppid()
        if code not in ((GOOD,) if a.sequence else ANSWERS) and alone:         # in a sequence the sequence says it, once
            ONE.say(ONE.REPORT)
        return code
    return one_step(next((s for s in SEQUENCE if answer_of(s) is None and not nothing_to_do(s)), SEQUENCE[0]), model, a.approval, False)


if __name__ == "__main__":
    sys.exit(main())
