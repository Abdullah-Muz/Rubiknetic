"""Review of D61's repairs: D61's wrapper together with G6's own code and the REAL solver of choice K, read from G6's worktree (nothing is copied).
DEVELOPMENT; UNSCORED; made-up readings, a MADE-UP compiler, MuJoCo blocked.   python -B review_g6_fit.py G6_WORKTREE  -> JSON"""
import json
import re
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

from pathlib import Path  # noqa: E402

HERE, G6 = Path(__file__).resolve().parent, Path(sys.argv[1])
sys.path.insert(0, str(HERE))
import g6_wrapper as W  # noqa: E402
import long_planner as LP  # noqa: E402
import made_up as M  # noqa: E402
import reading_log as RL  # noqa: E402

planner = LP.LongPlanner()                       # first: it insists on the module ``graph`` of its own tree
import rubiknetic  # noqa: E402

rubiknetic.__path__.append(str(G6 / "src/rubiknetic"))
sys.path.append(str(G6 / "experiments/D49_g6_offline"))
import g6_camera_run as CR  # noqa: E402
import g6_camera_start as CS  # noqa: E402
import g6_compile as G  # noqa: E402
import g6_rescore as RS  # noqa: E402
from test_d49_compile import fake_compile_module  # noqa: E402

from rubiknetic.g6.reading_solver import solve_reading  # noqa: E402

LIMITS = (10_000_000, 12_000_000)                # proposed for choice K, not registered


def record(d, **change):
    return CR.canon({"schema": CR.READING_SCHEMA, "pictures": ["ab" * 32], "fields": RL.choose(d).gate.record_fields(), "raw": d, **change})


def stored(raw, result):
    return json.loads(CR.canon({"schema": CR.PLAN_SCHEMA, "reading_sha256": CR.sha(raw), "result": result}))


def ask(raw, result):
    try:
        G.read_reading_plan(CR.canon(stored(raw, result)))
        return "accepted"
    except G.ReadingPlanRefused as e:
        return f"refused: {e}"


G._CB["mod"] = G.load_compile_batch(fake_compile_module(), name="d61_review_cb")
G.gate_compiled = lambda plan, moves, qA0=None: {"gates_failed": []}                   # the static gate needs real postures
G._init(G.G4_R2["k"], list(G.G4_R2["exclude_ranks"]))
out = {"solves": [], "g6_asked_about": {}}
for turns, seed in ((4, 886004), (9, 886009), (14, 886014), (20, 886000)):
    raw = record(M.reading(M.state_of(M.case(turns, seed)[0])))
    res = W.ReadingToPlan(solve_reading, *LIMITS, planner).plan_from_reading(raw)
    plan = {**G.compile_from_reading(CR.canon(stored(raw, res))), "made_from": {}}
    out["solves"].append([turns, res["action"], res["solver"]["length"], plan["fail"], CR.outcome(json.loads(raw), stored(raw, res), plan)[0]])
out["keys_that_differ"] = sorted(set(res) ^ G.RESULT_KEYS | set(res["solver"]) ^ G.SOLVER_KEYS | set(res["plan"]) ^ G.PLAN_KEYS)
for name, change in {"as it is": lambda r: None, "a draw seed in the solver's record": lambda r: r["solver"].update(draw_seed=752200),
                     "scramble as the solver's direction": lambda r: r["solver"].update(direction="R U2 F"), "scramble as its status": lambda r: r["solver"].update(status="R U2 F"),
                     "seed as the used view": lambda r: r.update(used="752200"), "other file hashes": lambda r: r["files"].update(dict.fromkeys(r["files"], "0" * 64)),
                     "wrong cost and counts": lambda r: r["plan"].update(cost=[1, 1], counts={"turn": 1}), "read state of another cube": lambda r: r.update(read_state="U" * 54)}.items():
    r = json.loads(json.dumps(res))
    change(r)
    out["g6_asked_about"][name] = ask(raw, r)
src = "".join((HERE / f).read_text(encoding="utf-8") for f in ("g6_wrapper.py", "long_planner.py"))
said = {re.split(r"[:{]", x)[0].replace("solution_longer_than_", "solution_longer_than_20_turns") for x in re.findall(r'(?:stop\(f?|return None, f?)"([^"]+)"', src)}
out["reasons"] = {r: CS.PLANNER_STOPS.get(r) for r in sorted(said)}
out["both_g6_tables_equal"] = RS._STOPS == CS.PLANNER_STOPS
print(json.dumps(out, indent=1))
