"""STAND-IN for the dry run of practice round 4: run.py's own main() with an executor that makes up records in the right form (round 3's stand-in, with the new entries). No simulation; a throwaway clone only.
DRY_SCRIPT names a JSON file: {"<start>:<seed>": "killed" | "foreign" | "vanished" | "core_rot"}. killed: the worker gets SIGKILL and the kernel's line about it is written to PR4_KERNEL; foreign: the line names another process; vanished: no line."""
import importlib.util
import json
import os
import signal
import sys
import time
from pathlib import Path

E9 = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(E9), str(E9 / "pilot_r3/dryrun"), str(E9.parent / "D28_g4_planner")]
import aim  # noqa: E402
import run as R  # noqa: E402
import standin  # noqa: E402


class Exec(standin.StandInExec):
    @staticmethod
    def run_tour(trial, scored_seeds):
        script = json.loads(Path(os.environ["DRY_SCRIPT"]).read_bytes())
        k = len((E9 / "pilot_r4/run/results/STARTS.txt").read_text().splitlines())
        what = script.get(f"{k}:{trial['seed']}")
        if what in ("killed", "foreign", "vanished"):
            time.sleep(1.0)                                              # the launcher notes the processes every 0.2 s here
            if what != "vanished":
                with open(os.environ["PR4_KERNEL"], "a") as f:
                    f.write(f"[9.{k}] Out of memory: Killed process {os.getpid() if what == 'killed' else 1} (python)\n")
            os.kill(os.getpid(), signal.SIGKILL)
        rec, arrays = standin.StandInExec.run_tour(trial, scored_seeds)
        rec["aim"] = aim.angles(json.loads((standin.REPO / trial["plan"]).read_bytes())["ops"])[1]
        rec["online_rules"].update(aim=aim.NUMBERS_SHA256, A7d_fingers=True)
        return (standin.make_failing(rec, what) if what else rec), arrays


if __name__ == "__main__":
    R.execute.__kwdefaults__["executor"] = Exec
    R.artifacts.__defaults__ = (Exec, None)
    print("STAND-IN: no simulation", flush=True)
    R.main(sys.argv[1:])
