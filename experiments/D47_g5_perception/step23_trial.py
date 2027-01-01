"""D47 step 23, R5 (DEVELOPMENT; UNSCORED): the trial state of R1 rendered once more (4 pictures, run T5). STEP23_R5_PROTOCOL.md section 5. Same state, same cameras, same light: the pictures have to be the
stored ones, bit for bit. If they are not, the second rule of step 20 decides about the new ones, once. Nothing is fitted or scored.
  python step23_trial.py       writes out/step23_trial.json, and out/step23_trial_ok.json if it passed"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import step20_code_state as CS  # noqa: E402
import step20_trial_check as TC  # noqa: E402


def compare(new: dict, old: dict) -> bool:
    """Manifests: the same four pictures?"""
    return new["renders"] == old["renders"] == 4 and new["images_sha256"] == old["images_sha256"]


def trial(home: Path) -> dict:
    out = home / "out"
    new, old = (json.loads((home / f"step18_{r}_p0_manifest.json").read_text(encoding="utf-8")) for r in ("T5", "T"))
    r = {"same_pictures": compare(new, old), "images_sha256": new["images_sha256"], "mujoco_version": new["mujoco_version"], "commit": CS.code_state()["commit"]}
    if r["same_pictures"]:
        return {**r, "ok": True, "by": "bit for bit the stored trial, which passed the second rule on 2026-12-24"}
    f = out / "step23_trial_pictures"                                    # the check of step 20 reads the names of the first trial
    shutil.rmtree(f, ignore_errors=True)
    f.mkdir()
    for x in ("images.npz", "robot_labels.npz"):
        shutil.copy(out / f"step18_T5_p0_{x}", f / f"step18_T_p0_{x}")
    for x in ("inputs.json", "labels.json"):                              # the loader compares the name of the run inside the file
        d = json.loads((out / f"step18_T5_p0_{x}").read_text(encoding="utf-8"))
        (f / f"step18_T_p0_{x}").write_text(json.dumps({**d, "run": "T"}), encoding="utf-8")
    c = TC.check(f)
    return {**r, "ok": c["ok"] is True, "by": "second rule on new pictures that differ from the stored ones", "second_rule": c}


def main() -> int:
    f = HERE / "out/step23_trial.json"
    if f.exists():
        raise SystemExit("the trial of R5 was judged already; it is judged once")
    r = trial(HERE)
    text = json.dumps(r, allow_nan=False)
    f.write_text(text, encoding="utf-8")
    if r["ok"]:
        (HERE / "out/step23_trial_ok.json").write_text(text, encoding="utf-8")
    print(json.dumps({k: v for k, v in r.items() if k != "second_rule"}, indent=1))
    print("TRIAL OK" if r["ok"] else "TRIAL FAILED - STOP, no further trial")
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
