"""STAND-IN for the dry run of D-3: run.py's own main() with an executor that hands out made-up fault records (fault_records.py). No simulation; a throwaway clone only.
DRY_SCRIPT names a JSON file: {"<start>:<seed>": "killed" | "vanished" | "twist" | "no_stop" | "exception" | "touching"}."""
import json
import mmap
import os
import random
import signal
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
E9 = HERE.parents[1]
sys.path[:0] = [str(HERE), str(E9)]
import fault_records as F  # noqa: E402
import run as R  # noqa: E402

BASE = {28135: "s28173", 28137: "s28174", 28139: "s28175", 28141: "s28176", 28143: "s28177"}


class Exec:
    started = False

    @staticmethod
    def reset_phase():
        Exec.started = False

    @staticmethod
    def simulation_started():
        return Exec.started

    @staticmethod
    def teardown():
        pass

    @staticmethod
    def artifact_paths():
        return []

    @staticmethod
    def run_tour(trial, scored_seeds):
        Exec.started = True
        k = len((E9 / "fault_smoke_d3/run/results/STARTS.txt").read_text().splitlines())
        what = json.loads(Path(os.environ["DRY_SCRIPT"]).read_bytes()).get(f"{k}:{trial['seed']}")
        if what in ("killed", "vanished"):
            Exec.odd = mmap.mmap(-1, random.randrange(20_000_000, 60_000_000) * 4096, mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS | 0x4000)      # 0x4000 is MAP_NORESERVE; 80 to 240 GB of addresses, no memory: starts.py knows a kill by the size, and another Python that ends meanwhile must not have the same
            time.sleep(1.0)
            if what == "killed":
                kb = next(int(x.split()[1]) for x in Path("/proc/self/status").read_text().splitlines() if x.startswith("VmSize:"))
                name = Path("/proc/self/stat").read_text().rsplit(")", 1)[0].split("(", 1)[1]
                with open(os.environ["PR4_KERNEL"], "a") as f:
                    f.write(f"[9.{k}] Out of memory: Killed process {os.getpid() + 540000} ({name}) total-vm:{kb}kB, anon-rss:1kB\n")
            os.kill(os.getpid(), signal.SIGKILL)
        if what == "exception":
            raise ValueError("made up")
        plan = json.loads((F.REPO / trial["plan"]).read_bytes())
        rec, arrays = F.of_pr4(BASE[trial["seed"]])
        rec = F.relabel(rec, plan)
        if what != "no_stop":
            rec, arrays = F.make(rec, arrays, trial["fault"], "A11" if what == "touching" else "A07")
        else:
            rec["fault"] = {"id": trial["fault"], "op": trial["fault_op"], "op_kind": F.KIND[trial["fault"]]}
        if what == "twist":
            F.twist(rec)
        rec.update(seed=trial["seed"], plan=trial["plan"])
        return rec, arrays


if __name__ == "__main__":
    R.execute.__kwdefaults__["executor"] = Exec
    R.artifacts.__defaults__ = (Exec, None)
    print("STAND-IN: no simulation", flush=True)
    R.main(sys.argv[1:])
