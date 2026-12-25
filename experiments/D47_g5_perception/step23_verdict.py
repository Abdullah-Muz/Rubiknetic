"""D47 step 23, R5 (DEVELOPMENT; UNSCORED), ESTIMATION SIDE: one fit of the 80 poses, one verdict of d5 (step22_d5.py as in 585c3edc). STEP23_R5_PROTOCOL.md. The guard of step 17 blocks labels, robot shapes, the design
calibration and MuJoCo. d3's own verdict is written beside it and decides nothing.
  python step23_verdict.py           writes out/step18_s1_R5_p0+1_nominal.json once
  python step23_verdict.py moved     afterwards: the same 80 poses, but the first poses again with one camera moved on purpose (R5M); writes out/step23_moved_nominal.json once. It never touches the first file
out/step23_ledger.jsonl keeps every start and verdict"""
from __future__ import annotations

import json
import os
import resource
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
NAMES = {"R5": "step18_s1_R5_p0+1_nominal.json", "R5M": "step23_moved_nominal.json"}
LEDGER, ARMS = "step23_ledger.jsonl", "exact in the simulation"


def ledger(out: Path) -> list[dict]:
    f = out / LEDGER
    return [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []


def note(out: Path, **x) -> None:
    with open(out / LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(x) + "\n")


def allowed(out: Path, run: str = "R5") -> None:
    if (out / NAMES[run]).exists() or any("verdict" in x and x["run"] == run for x in ledger(out)):
        raise SystemExit(f"{run} has its verdict; there is no second one, whatever the reason")
    if run == "R5M" and not (out / NAMES["R5"]).exists():
        raise SystemExit("the moved camera comes after the verdict on R5")


def same_pictures(PI, out: Path, first: str, again: str, n: int) -> list[bool]:
    """For the ``n`` pictures shown again: is each the same as the first time, before the sensor noise? (4 cameras after each other)"""
    a, b = PI.stream(out / f"step18_{first}_images.npz"), PI.stream(out / f"step18_{again}_images.npz")
    return [bool((next(a) == next(b)).all()) for _ in range(n)]


def main(out: Path = HERE / "out", run: str = "R5", poses: int = 40, again: int = 8) -> dict:
    """``poses`` (per part) and ``again`` can differ only outside the real output folder."""
    import step17_estimate as S
    S.install_guard()
    import step18_rig_fit as RF
    import step18_s1_from_renders as S1
    import step19_accept as AC
    import step20_code_state as CS
    import step20_pictures as PI
    import step22_d5 as D5
    from rubiknetic.perception.cube_model import CubeDesign
    real = out.resolve() == HERE / "out"
    if real and (poses, again) != (40, D5.REPEAT):
        raise SystemExit("R5 has 80 poses and the first 8 again")
    allowed(out, run)
    code = CS.code_state()
    if real and not code["clean"]:
        raise SystemExit(f"no verdict with uncommitted code: {code['differs']}")

    def invalid(why) -> None:
        note(out, run=run, no_valid_pictures=why)
        raise SystemExit(f"NO VALID PICTURES, this is not a verdict: {why}")
    t0 = time.time()
    note(out, run=run, start=True, commit=code["commit"])
    name, part = ("R5", 2) if run == "R5" else ("R5M", 0)                 # where the poses shown again lie
    inp = PI.load("R5", [0, 1], "nominal", AC.R.GAIN, out, poses)
    late = PI.load(name, [part], "nominal", AC.R.GAIN, out, again)
    facts = {f"R5 p{p}": f for p, f in inp.pop("facts").items()} | {f"{name} p{p}": f for p, f in late.pop("facts").items()}
    problems = {p: f["problems"][:5] for p, f in facts.items() if f["problems"]}
    if problems:
        invalid(problems)
    if any(abs(a - b).max() > 1e-9 for x, y in zip(inp["grippers"][:again], late["grippers"]) for a, b in zip(x, y)):
        invalid("the poses shown again are not the first ones")
    same = same_pictures(PI, out, "R5_p0", f"{name}_p{part}", 4 * again)
    t1, cfg, design = time.time(), AC.config("d3"), CubeDesign(**S.SIZES)
    d3 = RF.calibrate(inp, design, S.COLOURS, cfg)
    t2 = time.time()
    r = D5.judge(inp, {"images": late["images"], "grippers": late["grippers"]}, d3, design, cfg.edges, ARMS)
    cams = r["cams"] or d3["cams"]                                        # d3 accepted, d5 refused: the cameras are still kept for the scoring
    d = {"made_by": "step23_verdict", "settings": "d5 of 585c3edc", "run": run, "parts": [0, 1], "level": "nominal", "code": code, "pictures_sha256": {p: f["sha256"] for p, f in facts.items()},
         "d5": {"status": r["status"], "reasons": r["reasons"], "values": r["values"], "limit_again_px": D5.D5().repeat_px},
         "pictures_shown_again": {"same_bit_for_bit": sum(same), "of": len(same), "same_per_camera": [sum(same[i::4]) for i in range(4)]},
         "status": d3["status"], "reasons": d3["reasons"], "cams": [c.to_dict() for c in cams] if cams else None, "diagnostics": d3["diagnostics"],      # these four are d3's; they decide nothing
         "seconds": {"load": round(t1 - t0), "fit": round(t2 - t1), "d5": round(time.time() - t2)}, "rss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024}
    d = S1.plain(d)
    if run == "R5M":                                                      # the same 80 poses, the same program: the calibration has to be the one of the first verdict
        first = json.loads((out / NAMES["R5"]).read_text(encoding="utf-8"))
        d["same_calibration_as_R5"] = all(json.loads(json.dumps(d[k])) == first[k] for k in ("cams", "status", "reasons", "diagnostics"))
    tmp = (out / NAMES[run]).with_suffix(".tmp")
    tmp.write_text(json.dumps(d, allow_nan=False), encoding="utf-8")
    os.replace(tmp, out / NAMES[run])
    note(out, run=run, verdict=r["status"])
    print(run, "d5:", r["status"], r["reasons"], json.dumps(d["d5"]["values"]))
    print("beside it, decides nothing: d3", d3["status"], d3["reasons"], "| seconds", d["seconds"], "| MB", d["rss_mb"])
    print("arms:", r["values"]["arms"], "| pictures shown again:", d["pictures_shown_again"])
    return d


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["moved"]):
        raise SystemExit("step23_verdict.py [moved]")
    main(run="R5M" if sys.argv[1:] == ["moved"] else "R5")
