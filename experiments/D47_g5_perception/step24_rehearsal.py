"""D47 step 24 (DEVELOPMENT; UNSCORED): the whole chain of the trial with several camera setups, before any render. The program that watches (step24_run.Runner), the verdict and the score are the real ones; only the pictures
come from elsewhere:
  rig 0: the pictures of R5                            known answer: accepted and good, every number as in R5
  rig 1: R5, but the poses shown again from R5M        known answer: REFUSED and bad (the camera moved on purpose), every number as in R5M. R5's own rehearsal had no refusal in it
  rig 2: drawn by stand-ins for MuJoCo (ray casting) through the real render step, cameras moved, poses of a seed outside the trial; no known answer, none is expected
R5's pictures are spent; the known answers are in committed files. The first start is cut off in the middle of rig 0's verdict, the second one goes on.

  python step24_rehearsal.py start FOLDER      first start; ends by itself after the cut (about 1 minute)
  python step24_rehearsal.py go FOLDER         goes on to the end (about 15 minutes; needs a free machine). May be repeated after a stop
  python step24_rehearsal.py check FOLDER      compares with the known answers, writes results_step24_rehearsal.json, deletes FOLDER
FOLDER is named g5_r6_rehearsal and lies outside the experiment folder."""
from __future__ import annotations

import json
import os
import shutil
import signal
import sys
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import step20_code_state as CS  # noqa: E402
import step24_plan as PL  # noqa: E402
import step24_run as RN  # noqa: E402

O, RESULT, SEED, CUT_S = HERE / "out", HERE / "results_step24_rehearsal.json", 34739, 25
SOURCE = {0: ("R5_p0", "R5_p1", "R5_p2"), 1: ("R5_p0", "R5_p1", "R5M_p0")}


def trial(home: Path) -> PL.Trial:
    return PL.Trial("REHEARSAL", (SEED,) * 3, home / "poses.json", home / "out", home / "summary.json", max_hours=2.0)


def parts(t: PL.Trial, n: int) -> list[dict]:
    """For R5's pictures its own noise, so that the answers are known to the last digit."""
    import step24_verdict as V
    p = V.parts_of(t, n)
    if n in SOURCE:
        noise = [(47, 18, 30, 5, 0), (47, 18, 30, 5, 1), (47, 18, 30, 5, 2) if n == 0 else (47, 18, 30, 12, 0)]
        p = [{**x, "noise": z, "pattern": (47, 18, 31, 5, 0)} for x, z in zip(p, noise)]
    return p


def pictures(t: PL.Trial, n: int, part: int) -> None:
    home = t.rig(n)
    if n not in SOURCE:
        import step20_rehearsal as RH
        import step24_render as RD
        sys.modules.update(RH.stand_ins(False))
        RD.P.refusals = lambda: []                                       # a rehearsal does not wait for memory or other runs
        RD.render(t, n, part)
        return
    src = f"step18_{SOURCE[n][part]}"
    for x in ("images.npz", "robot_labels.npz", "render_log.txt"):
        shutil.copy(O / f"{src}_{x}", home / f"{PL.stem(part)}_{x}")
    shutil.copy(HERE / f"{src}_manifest.json", home / f"{PL.stem(part)}_manifest.json")
    for x in ("labels.json", "inputs.json"):                             # inputs last, as the render code does
        d = json.loads((O / f"{src}_{x}").read_text(encoding="utf-8"))
        (home / f"{PL.stem(part)}_{x}").write_text(json.dumps({**d, "run": PL.RUN, "part": part}), encoding="utf-8")


def child(home: Path, n: int, step: str, cut: bool) -> None:
    t = trial(home)
    if cut:
        signal.signal(signal.SIGALRM, lambda *_: os.kill(os.getpid(), signal.SIGKILL))                    # as the memory protection would end it
        signal.alarm(CUT_S)
    if step.startswith("pictures"):
        pictures(t, n, int(step[-1]))
    elif step == "verdict":
        import step24_verdict as V
        V.as_step(lambda: V.verdict(t.rig(n), parts(t, n), t.rig(n) / PL.VERDICT))
    else:
        import step24_score as SC
        SC.V.write_once(t.rig(n) / PL.SCORE, SC.score(t.rig(n), [PL.stem(p) for p in range(len(PL.PARTS))], t.rig(n) / PL.VERDICT, may_move=n == 1))


def go(home: Path, cut: bool) -> int:
    import step24_score as SC
    t, code = trial(home), CS._git("rev-parse", "HEAD").strip()

    def command(_, n: int, step: str) -> list[str]:
        return [sys.executable, "-B", str(HERE / "step24_rehearsal.py"), "_child", str(home), str(n), step, *(["cut"] if cut and (n, step) == (0, "verdict") else [])]
    try:
        r = RN.Runner(t, code, command, commit=RN.head).run(SC.summary)
        print("finished:", r["outcome"], r["outcomes"])
        return 0
    except RN.Stop as e:
        print("stopped with", e.code, ":", e)
        return 0 if cut and e.code == RN.LATER else 1


def check(home: Path) -> dict:
    import step24_verdict as V
    t = trial(home)
    read = lambda f: json.loads(Path(f).read_text(encoding="utf-8"))  # noqa: E731
    v, s = ([read(t.rig(n) / x) for n in range(3)] for x in (PL.VERDICT, PL.SCORE))
    j, total = RN.Journal(t.folder / "journal.jsonl"), read(t.summary)
    r5, r5m, a, b = read(HERE / "results_step23_r5_score.json"), read(HERE / "results_step23_r5_moved.json"), read(O / "step18_s1_R5_p0+1_nominal.json"), read(O / "step23_moved_nominal.json")
    known = [k for k in s[0]["values"] if k in r5["values"]]
    done = [(x["rig"], x["step"]) for x in j.of("done")]
    return {"rig 0: accepted and good, as R5": s[0]["outcome"] == "PASS" and v[0]["values"] == a["d5"]["values"] and v[0]["cams"] == a["cams"] and v[0]["diagnostics"] == a["diagnostics"],
            "rig 0: every measured value as in R5": len(known) >= 10 and all(s[0]["values"][k] == r5["values"][k] for k in known),
            "rig 1: REFUSED because of the moved camera, as R5M": v[1]["status"] == "NOT_CALIBRATED" and v[1]["values"] == b["d5"]["values"] and v[1]["reasons"] == b["d5"]["reasons"] and v[1]["cams"] is None,
            "rig 1: refused and bad, cube as in R5M": s[1]["outcome"] == "FAIL" and s[1]["good"] is False and s[1]["values"]["cube_120_mm"] == r5m["cube_120_mm_against_the_moved_cameras"],
            "the calibration of rig 1 is recognised as that of rig 0": V.same_calibration(v[0], v[1]) is True, "and that of rig 2 is not": V.same_calibration(v[0], v[2]) is not True,
            "rig 2: drawn with moved cameras, one verdict, one score": any(any(x) for x in s[2]["camera_moves_deg_deg_rel"]) and s[2]["outcome"] in ("PASS", "FAIL", "FAIL, SERIOUS", "NO READING") and max(s[2]["cameras_moved_during_the_rig_mm"]) == 0,
            "rig 2: the poses shown again are the same pictures": v[2]["pictures_shown_again"]["same_bit_for_bit"] == 32,
            "the first start was cut in rig 0's verdict and the second went on": len(j.of("start")) >= 2 and [(x["rig"], x["step"], x["why"][:14]) for x in j.of("stopped")][:1] == [(0, "verdict", "signal SIGKILL")] and not j.of("failed"),
            "the camera moved on purpose is noticed by the scoring too": s[1]["cameras_moved_during_the_rig_mm"] == r5m["moved_mm_per_camera"] and list(total["poses_shown_again_were_other_pictures"]) == ["1"],
            "no step was done twice": len(done) == len(set(done)) == 15, "the whole trial has an outcome": total["outcome"] in ("MIXED", "NOT THIS WAY", "SERIOUS", "NOT FINISHED") and total["outcomes"][:2] == ["PASS", "FAIL"],
            "the end is noted": len(j.of("end")) == 1}


def main() -> int:
    what, home = sys.argv[1], Path(sys.argv[2]).resolve()
    if home.name != "g5_r6_rehearsal" or HERE in home.parents:
        raise SystemExit("a folder named g5_r6_rehearsal outside the experiment folder")
    if what == "_child":
        child(home, int(sys.argv[3]), sys.argv[4], sys.argv[5:] == ["cut"])
        return 0
    if what == "start":
        home.mkdir(parents=True)
        x = json.loads((HERE / "results_step24_rehearsal_poses.json").read_text(encoding="utf-8"))
        (home / "poses.json").write_text(json.dumps({**x, "rigs": x["rigs"] * 3}), encoding="utf-8")
        return go(home, True)
    if what == "go":
        return 0 if RN.Journal(trial(home).folder / "journal.jsonl", look=True).of("end") else go(home, False)
    if what != "check":
        raise SystemExit("start, go or check")
    tests, t = {k: bool(v) for k, v in check(home).items()}, trial(home)
    total = json.loads(t.summary.read_text(encoding="utf-8"))
    code = CS.code_state()
    if not code["clean"] or total["codes"] != [code["commit"]]:
        raise SystemExit("a rehearsal counts only with one committed code from start to check")
    RESULT.write_text(json.dumps({"status": "REHEARSAL (D47 step 24): no render; R5's spent pictures and stand-ins", "ok": all(tests.values()), "tests": tests, "commit": code["commit"], "seconds_per_rig": total["seconds_per_rig"],
                                  "minutes_in_all": total["minutes_in_all"], "rss_mb_of_the_verdicts": [json.loads((t.rig(n) / PL.VERDICT).read_text())["rss_mb"] for n in range(3)]}, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(tests, indent=1), "OK" if all(tests.values()) else "FAILED")
    if all(tests.values()):
        shutil.rmtree(home)
    return 0 if all(tests.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
