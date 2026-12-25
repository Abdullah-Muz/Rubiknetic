"""D47 step 24 (DEVELOPMENT; UNSCORED): pictures of one part of one rig, in a process of its own. The drawing is step18_render._render, unchanged, as R5 used it, with its run "R2": every camera moved a little, the
movement drawn from the seed of the rig. This file only tells it where to read and write. Refuses unless PR3 is closed, no other run of this project is alive and 6 GB are available.
  python step24_render.py R6 RIG PART       started by step24_run.py, never by hand
Exit 3: not now (memory, another run)."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import render_step18 as RS  # noqa: E402
import step18_render_plan as P  # noqa: E402
import step20_code_state as CS  # noqa: E402
import step24_plan as PL  # noqa: E402

NOT_NOW = 3


def render(trial: PL.Trial, n: int, part: int) -> None:
    home, items = trial.rig(n), PL.items(trial, n, part)
    if len(items) != PL.PARTS[part] or sum(len(x["frames"]) for x in items) > P.MAX_PER_PROCESS:
        raise SystemExit("this part has the wrong size")
    if (home / f"{PL.stem(part)}_inputs.json").exists():
        raise SystemExit("this part exists already")
    why = P.refusals()
    if why:
        print("NOT NOW:", "; ".join(why))
        raise SystemExit(NOT_NOW)
    home.mkdir(parents=True, exist_ok=True)
    (home / "results_step19_reach.json").write_text(json.dumps(PL.reach_file(trial, n)), encoding="utf-8")
    log = P.RenderLog(home / f"{PL.stem(part)}_render_log.txt")
    RS.HERE = home                                                       # its two paths: the joint angles above, and the manifest
    try:
        code = CS.code_state()
        log.write(commit=code["commit"], clean=code["clean"])
        if not code["clean"]:
            raise SystemExit(f"no render with uncommitted code: {code['differs']}")
        RS._render(PL.RUN, part, items, home / PL.stem(part), None, log)
    except BaseException as e:
        log.write(stopped=f"{type(e).__name__}: {e}"[:300])
        raise
    log.write(finished=log.n)


if __name__ == "__main__":
    os.environ.setdefault("MUJOCO_GL", "egl")
    try:
        render(PL.TRIALS[sys.argv[1]], int(sys.argv[2]), int(sys.argv[3]))
    except SystemExit as e:
        if isinstance(e.code, str) and e.code.startswith("STOPPED before") and ("GB available" in e.code or "runner" in e.code):
            print("NOT NOW:", e.code)
            raise SystemExit(NOT_NOW) from None
        raise
