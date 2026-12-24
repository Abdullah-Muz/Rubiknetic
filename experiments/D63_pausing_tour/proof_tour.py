"""D63: the one real proof tour (RUN_CARD_PROOF_TOUR.md): a stored G4 tour again, with a pause before EVERY operation, compared bit for bit (PROPOSAL; UNSCORED; NEVER RUN; 2026-12-24).

  python -B proof_tour.py --record S28163.json --plan SEQ.json                 looks at the stored files only. No MuJoCo, no tour (default)
  python -B proof_tour.py --record ... --plan ... --out NEW_DIR --go           the tour, about 2.3 hours. Refused as long as ``pausing_source.ENABLED`` is False

At each pause the operation that stands in the stored plan is given back. Nothing else is done there, so this shows that the program with pauses is the program without them; that the real work of a pause
(pictures, reader, compiler, in their own processes) touches nothing either is a second tour.
Ends with 0: identical; 1: not identical, or not finished; 2: refused.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

if __name__ == "__main__" and "--go" not in sys.argv:
    sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pause as P  # noqa: E402
import pausing_source as S  # noqa: E402
import same_tour as ST  # noqa: E402

# mjSTATE_INTEGRATION and the derived arrays that controllers read. ASSUMPTION: written without MuJoCo at hand; a name that does not exist stops the tour at the first pause, before the first operation
DATA = ("time", "qpos", "qvel", "act", "qacc_warmstart", "ctrl", "qfrc_applied", "xfrc_applied", "eq_active", "mocap_pos", "mocap_quat", "userdata", "plugin_state",
        "xpos", "xquat", "xmat", "xipos", "site_xpos", "site_xmat", "sensordata", "actuator_force", "actuator_length", "qfrc_passive", "qfrc_bias", "qacc", "cvel", "ncon")


def state_of(arm, h) -> dict:
    d = arm.d
    c = {f"data.contact.{k}": np.array(getattr(d.contact, k)) for k in ("geom1", "geom2", "dist", "pos", "frame")}
    return {**P.physics_state(d, DATA), **c, **P.controller_state(arm, h)}


class ProofPause(P.Pause):
    """Gives the stored operations one by one, each followed by the next pause. Bare operations and a pause while arm B holds the cube are accepted HERE ONLY; each pause says so in the record."""

    def __init__(self, ops: list, state_of, globals_of, seconds: float = 60):
        super().__init__(self._next, state_of, globals_of, seconds=seconds, toy_plans=True)
        self.left = list(ops)

    def _next(self, _moment) -> list:
        if not self.left:
            return []                                        # the last pause: nothing follows
        op = self.left.pop(0)
        return [op, {**P.pause_op(np.zeros(7)), "nomA": op["nomA"]}]

    def resume(self, ops, i, rec, arm, h, check=lambda whole, fault: None, kinds=None):
        self._loose = True
        got = super().resume(ops, i, rec, arm, h, check, kinds)
        self.log[-1]["proof"] = True
        self.log[-1].pop("plan", None)                       # one operation of the stored plan; its hash stays
        return got


def stored(record: Path, plan: Path) -> tuple[dict, dict, dict]:
    """(record, arrays, plan) of the old tour, or ValueError with what is wrong."""
    rec, raw = json.loads(record.read_bytes()), plan.read_bytes()
    p, arrays = json.loads(raw), {}
    for name, f in rec["array_files"].items():
        b = (record.parent / f["file"]).read_bytes()
        if hashlib.sha256(b).hexdigest() != f["sha256"]:
            raise ValueError(f"{f['file']} is not the file of the record")
        with np.load(record.parent / f["file"]) as z:
            arrays[name] = {k: z[k] for k in z.files}
    problems = {"another plan": hashlib.sha256(raw).hexdigest() != rec["plan_sha256"], "not a finished c1 tour without fault or retry": rec["hold"] != "c1" or rec["safe_stop"] is not None
                or rec["fault"] is not None or rec["void"] or rec["ops_completed"] != len(p["ops"]), "it begins with a carry (two audit numbers would differ, DESIGN.md section 2)": p["ops"][0]["op"] == "carry"}
    if any(problems.values()):
        raise ValueError("; ".join(k for k, v in problems.items() if v))
    return rec, arrays, p


def tour(rec: dict, plan: dict, out: Path) -> tuple[dict, dict]:
    """The new tour. Needs MuJoCo."""
    sys.path.insert(0, str(HERE.parent / "D26_handoff_pilot"))
    import handoff as HO
    import mujoco
    mod = S.load(HO)
    mod.PAUSE = ProofPause(plan["ops"], state_of, lambda: {"callback": id(mujoco.get_mjcb_passive()), "K_P": HO.TA.K_P, "OPEN_MIDTURN": HO.TA.OPEN_MIDTURN, "phases": list(HO.PHASES)})
    first = {**plan, "ops": [{**P.pause_op(np.zeros(7)), "nomA": plan["ops"][0]["nomA"]}]}
    f = out / "plan_with_a_pause.json"
    f.write_text(json.dumps(first), encoding="utf-8")
    try:
        new = mod.run(int(rec["seed"]), rec["hold"], str(f))
    finally:
        HO.TR.MagnetSystem.uninstall()
    arrays = mod.split_arrays(new)
    mod.write_outputs(out, "proof", new, arrays)
    return new, arrays


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", type=Path, required=True)
    ap.add_argument("--plan", type=Path, required=True)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--go", action="store_true")
    a = ap.parse_args()
    try:
        rec, arrays, plan = stored(a.record, a.plan)
    except (OSError, KeyError, ValueError) as e:
        print("REFUSED:", e)
        return 2
    kinds = [o["op"] for o in plan["ops"]]
    print(json.dumps({"tour": rec["trial_id"], "hours_then": round(rec["wall_s"] / 3600, 2), "operations": len(kinds), "pauses": len(kinds) + 1, "kinds": {k: kinds.count(k) for k in sorted(set(kinds))},
                      "sideways_turns": sum(o["op"] == "turn" and o["side"] != "+x" for o in plan["ops"]), "enabled": S.ENABLED, "source": S.program(S.pausing(S.original()))["sha256"][:12]}))
    if not a.go:
        return 0
    if not S.ENABLED or a.out is None or a.out.exists():
        print("REFUSED: switched off (pausing_source.ENABLED)" if not S.ENABLED else "REFUSED: --out must be a new folder")
        return 2
    a.out.mkdir(parents=True)
    new, got = tour(rec, plan, a.out)
    d = ST.differences(rec, arrays, new, got)
    done = new.get("safe_stop") is None and new.get("ops_completed") == len(kinds)
    (a.out / "comparison.json").write_text(json.dumps({"identical": not d and done, "finished": done, "safe_stop": new.get("safe_stop"), "differences": d}, indent=1), encoding="utf-8")
    print("IDENTICAL" if not d and done else "NOT IDENTICAL", d[:10], new.get("safe_stop"))
    return 0 if not d and done else 1


if __name__ == "__main__":
    sys.exit(main())
