"""D47 steps 18-20 (DEVELOPMENT; UNSCORED): stage S1 on the renders of R1 or R2, ESTIMATION SIDE. Not run yet: the renders do not exist.
Reads pictures and inputs only (the step-17 guard blocks labels, robot shapes, the design calibration and MuJoCo). Settings d3 of step 19,
unchanged. Decision tree: STEP20_R1_PROTOCOL.md section 2.

  python step18_s1_from_renders.py R1 0 [nominal|none]       set A
  python step18_s1_from_renders.py R1 0+1 [nominal|none]     sets A and B together; only after A was refused (nominal)
  python step18_s1_from_renders.py R1b 0+1+2+3 nominal       second try with 160 poses, all together, once (STEP21_R1B_PROTOCOL.md)
  python step18_s1_from_renders.py R2 P [nominal|none]

Writes out/step18_s1_<R>_p<P>_<level>.json once. **A fit with a verdict is never made again** (STEP20 section 9.1); out/step18_s1_ledger.jsonl keeps every
start and verdict, so that a missing result file does not open the way again. render_step18.py accepts the file with
--calibration if it is a CALIBRATED result of R1 at the nominal sensor."""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def result_path(out: Path, run: str, parts: list[int], level: str) -> Path:
    return out / f"step18_s1_{run}_p{'+'.join(map(str, parts))}_{level}.json"


def ledger(out: Path) -> list[dict]:
    f = out / "step18_s1_ledger.jsonl"
    return [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []


def note(out: Path, **x) -> None:
    with open(out / "step18_s1_ledger.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(x) + "\n")


def allowed(out: Path, run: str, parts: list[int], level: str) -> None:
    """The decision tree of the protocol. Raises SystemExit."""
    if level not in ("nominal", "none") or run not in ("R1", "R1b", "R2") or (run == "R1b" and level != "nominal"):
        raise SystemExit("R1 or R2, nominal or none; R1b nominal only")
    if parts not in ([[0], [0, 1]] if run == "R1" else [[0, 1, 2, 3]] if run == "R1b" else [[0], [1], [2]]):
        raise SystemExit("R1b is fitted once with all 160 poses" if run == "R1b" else "set A alone, or sets A and B together; set B is never fitted alone")
    if result_path(out, run, parts, level).exists() or any(
            "verdict" in x and (x["run"], x["parts"], x["level"]) == (run, parts, level) for x in ledger(out)):
        raise SystemExit("this fit was made already; it is made once, whatever the reason for a second one")
    if parts == [0, 1]:
        first = result_path(out, run, [0], "nominal")
        if not first.exists() or json.loads(first.read_text(encoding="utf-8"))["status"] != "NOT_CALIBRATED":
            raise SystemExit("sets A and B are fitted together only after set A was refused at the nominal sensor")


def plain(x):
    """JSON without NaN: a number that does not exist becomes null."""
    if isinstance(x, dict):
        return {k: plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    return None if isinstance(x, float) and not math.isfinite(x) else x


def main(argv=None, out: Path = HERE / "out") -> dict:
    argv = sys.argv[1:] if argv is None else argv
    import step17_estimate as S
    S.install_guard()
    import step18_rig_fit as RF
    import step19_accept as AC
    import step20_code_state as CS
    import step20_pictures as PI
    from rubiknetic.perception.cube_model import CubeDesign
    run, parts, level = argv[0], [int(p) for p in argv[1].split("+")], (argv[2] if len(argv) > 2 else "nominal")
    allowed(out, run, parts, level)
    code = CS.code_state()
    if not code["clean"] and out.resolve() == HERE / "out":
        raise SystemExit(f"no fit with uncommitted code: {code['differs']}")
    fit = dict(run=run, parts=parts, level=level)
    note(out, start=True, **fit, commit=code["commit"])
    inp = PI.load(run, parts, level, AC.R.GAIN, out)
    facts = inp.pop("facts")
    problems = {p: f["problems"][:5] for p, f in facts.items() if f["problems"]}
    if problems:
        note(out, no_valid_pictures=problems, **fit)
        raise SystemExit(f"NO VALID PICTURES, this is not a verdict: {problems}")
    r = RF.calibrate(inp, CubeDesign(**S.SIZES), S.COLOURS, AC.config("d3"))
    d = {"made_by": "step18_rig_fit", "settings": "d3", "run": run, "parts": parts, "level": level, "code": code,
         "pictures_sha256": {p: f["sha256"] for p, f in facts.items()}, "status": r["status"], "reasons": r["reasons"],
         "cams": [c.to_dict() for c in r["cams"]] if r["cams"] else None, "diagnostics": r["diagnostics"]}
    path = result_path(out, run, parts, level)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(plain(d)), encoding="utf-8")
    os.replace(tmp, path)
    note(out, verdict=r["status"], **fit)
    short = ("rejected_cams", "target", "image_share", "image_shift_px", "pose_shift_mm")
    print(r["status"], r["reasons"], {k: v for k, v in r["diagnostics"].items() if k not in short})
    if level == "nominal" and run == "R1" and r["status"] != "CALIBRATED":
        print("set A refused: commit this file, render set B, then fit R1 0+1" if parts == [0] else "refused: this is the final verdict")
    return d


if __name__ == "__main__":
    main()
