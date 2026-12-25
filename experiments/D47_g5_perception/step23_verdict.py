"""D47 step 23, R5 (DEVELOPMENT; UNSCORED), ESTIMATION SIDE: one fit of the 80 poses, one verdict of d5 (step22_d5.py as in 585c3edc). STEP23_R5_PROTOCOL.md. The guard of step 17 blocks labels, robot shapes, the design
calibration and MuJoCo. d3's own verdict is written beside it and decides nothing.
  python step23_verdict.py     writes out/step18_s1_R5_p0+1_nominal.json once; out/step23_ledger.jsonl keeps every start and verdict"""
from __future__ import annotations

import json
import os
import resource
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
NAME, LEDGER = "step18_s1_R5_p0+1_nominal.json", "step23_ledger.jsonl"
ARMS = "exact in the simulation"
NOTE = "The first poses shown again at the end are the same states of a simulation in which cameras stand still: this test of d5 had nothing to find here."


def ledger(out: Path) -> list[dict]:
    f = out / LEDGER
    return [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []


def note(out: Path, **x) -> None:
    with open(out / LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(x) + "\n")


def allowed(out: Path) -> None:
    if (out / NAME).exists() or any("verdict" in x for x in ledger(out)):
        raise SystemExit("R5 has its verdict; there is no second one, whatever the reason")


def main(out: Path = HERE / "out", poses: int = 40, again: int = 8) -> dict:
    """``poses`` (per part) and ``again`` differ only in the rehearsal, never with the real output folder."""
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
    allowed(out)
    code = CS.code_state()
    if real and not code["clean"]:
        raise SystemExit(f"no verdict with uncommitted code: {code['differs']}")
    t0 = time.time()
    note(out, start=True, commit=code["commit"])
    inp = PI.load("R5", [0, 1], "nominal", AC.R.GAIN, out, poses)
    late = PI.load("R5", [2], "nominal", AC.R.GAIN, out, again)
    facts = {**inp.pop("facts"), **late.pop("facts")}
    problems = {p: f["problems"][:5] for p, f in facts.items() if f["problems"]}
    if problems:
        note(out, no_valid_pictures=problems)
        raise SystemExit(f"NO VALID PICTURES, this is not a verdict: {problems}")
    if any(abs(a - b).max() > 1e-9 for x, y in zip(inp["grippers"][:again], late["grippers"]) for a, b in zip(x, y)):
        note(out, no_valid_pictures="the poses shown again are not the first ones")
        raise SystemExit("NO VALID PICTURES, this is not a verdict: the poses shown again are not the first ones")
    t1, cfg, design = time.time(), AC.config("d3"), CubeDesign(**S.SIZES)
    d3 = RF.calibrate(inp, design, S.COLOURS, cfg)
    t2 = time.time()
    r = D5.judge(inp, {"images": late["images"], "grippers": late["grippers"]}, d3, design, cfg.edges, ARMS)
    cams = r["cams"] or d3["cams"]                                        # d3 accepted, d5 refused: the cameras are still kept for the scoring
    d = {"made_by": "step23_verdict", "settings": "d5 of 585c3edc", "run": "R5", "parts": [0, 1], "level": "nominal", "code": code, "pictures_sha256": {p: f["sha256"] for p, f in facts.items()},
         "d5": {"status": r["status"], "reasons": r["reasons"], "values": r["values"], "note": NOTE},
         "status": d3["status"], "reasons": d3["reasons"], "cams": [c.to_dict() for c in cams] if cams else None, "diagnostics": d3["diagnostics"],      # these four are d3's; they decide nothing
         "seconds": {"load": round(t1 - t0), "fit": round(t2 - t1), "d5": round(time.time() - t2)}, "rss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024}
    tmp = (out / NAME).with_suffix(".tmp")
    tmp.write_text(json.dumps(S1.plain(d), allow_nan=False), encoding="utf-8")
    os.replace(tmp, out / NAME)
    note(out, verdict=r["status"])
    print("d5:", r["status"], r["reasons"], json.dumps(S1.plain(r["values"])))
    print("beside it, decides nothing: d3", d3["status"], d3["reasons"], "| seconds", d["seconds"], "| MB", d["rss_mb"])
    print("arms:", r["values"]["arms"], "|", NOTE)
    return d


if __name__ == "__main__":
    main()
