"""Independent check of a finished registered list (UNSCORED; approves no run). Standard library and numpy only: no code of the builder, the runner or any
other file of this project is used. Every number below is copied by hand from the draft named beside it (v3 = draft v3.1, v2 = draft v2).

  g6_list_check.py --stage S --list S.json --go-result FILE
  g6_list_check.py --stage R --list R.json --stage-s-list S.json --go-result FILE
Exit 0: nothing found; 1: problems, one per line.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

DRAFT = {
    "S": {"solves": 10, "cap_h": 71, "kind": "random_moves", "length": 10},      # v3 §4.1 (V3-9), §6.2 (V3-5); v2 §3.1
    "R": {"solves": 30, "cap_h": 418, "kind": "uniform_state", "length": None},  # v3 §4.1 (V3-9), §6.2 (V3-5)
}
SEEDS = (52200, 52999)                                  # v2 §3.4
DRAW = 700000                                           # v2 §3.3, r = 0
HOLD, WORKERS, MEMORY_GB, RETRIES = "c1", 1, 6, 3       # v3 §4.2; v2 §6.3; v3 §6.3; v2 §8
PLANNER_DATA = {                                        # own copy; the files the plans were made with
    "experiments/D22_face_reach/results/reach.json": "dbb0487d56293899778700a963515e0a15bd6591f927ac128ffe783cd8efdcb2",
    "experiments/D22_face_reach/results/graph.json": "444b7c53b46f11bdd38562b902496decd11086d8fd470b47480a88e400492e28",
    "experiments/D28_g4_planner/results/coverage_coax_L6.json": "65149d0ba7a2594be9cb33ca546addc025dfa440087be6dfc9ebd3e4e7c18bed"}
AFTER_READING = ("solution", "plan_spec", "plan_spec_sha256", "plan", "plan_sha256")        # v3 §3.2: no solution and no plan
HASHED = ("mode", "config", "skipped_draws", "compile_summaries")
TRIAL = ("exp", "tid", "seed", "hold", "scored", "draw_rule", "draw_seed", "r", "scramble", "solution", "plan_spec", "plan_spec_sha256", "plan", "plan_sha256")

# one quarter turn of each face on corners URF UFL ULB UBR DFR DLF DBL DRB and edges UR UF UL UB DR DF DL DB FR FL BL BR
TURNS = {
    "U": ([3, 0, 1, 2, 4, 5, 6, 7], [0] * 8, [3, 0, 1, 2, 4, 5, 6, 7, 8, 9, 10, 11], [0] * 12),
    "R": ([4, 1, 2, 0, 7, 5, 6, 3], [2, 0, 0, 1, 1, 0, 0, 2], [8, 1, 2, 3, 11, 5, 6, 7, 4, 9, 10, 0], [0] * 12),
    "F": ([1, 5, 2, 3, 0, 4, 6, 7], [1, 2, 0, 0, 2, 1, 0, 0], [0, 9, 2, 3, 4, 8, 6, 7, 1, 5, 10, 11], [0, 1, 0, 0, 0, 1, 0, 0, 1, 1, 0, 0]),
    "D": ([0, 1, 2, 3, 5, 6, 7, 4], [0] * 8, [0, 1, 2, 3, 5, 6, 7, 4, 8, 9, 10, 11], [0] * 12),
    "L": ([0, 2, 6, 3, 4, 1, 5, 7], [0, 1, 2, 0, 0, 2, 1, 0], [0, 1, 10, 3, 4, 5, 9, 7, 8, 2, 6, 11], [0] * 12),
    "B": ([0, 1, 3, 7, 4, 5, 2, 6], [0, 0, 1, 2, 0, 0, 2, 1], [0, 1, 2, 11, 4, 5, 6, 10, 8, 9, 3, 7], [0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 1])}
HOME = (list(range(8)), [0] * 8, list(range(12)), [0] * 12)


def turn(c: tuple, moves: str) -> tuple:
    for m in moves.split():
        for _ in range({"": 1, "2": 2, "'": 3}[m[1:]]):
            cp, co, ep, eo = TURNS[m[0]]
            c = ([c[0][i] for i in cp], [(c[1][i] + t) % 3 for i, t in zip(cp, co)], [c[2][i] for i in ep], [(c[3][i] + f) % 2 for i, f in zip(ep, eo)])
    return c


def draw_moves(seed: int) -> str:
    """The ten-move scramble of a draw (v2 §3.3), written again."""
    import numpy as np
    g, out, axis = np.random.default_rng(seed), [], {"U": 0, "D": 0, "R": 1, "L": 1, "F": 2, "B": 2}
    while len(out) < 10:
        f = "URFDLB"[int(g.integers(6))]
        last = [m[0] for m in out[-2:]]
        if last and last[-1] == f or len(last) == 2 and last[0] == f and axis[last[1]] == axis[f]:
            continue
        out.append(f + ("", "2", "'")[int(g.integers(1, 4)) - 1])
    return " ".join(out)


def draw_state(seed: int) -> tuple:
    """The random state of a draw, written again: both permutations, equal parity, then the free twists and flips."""
    import numpy as np
    g = np.random.default_rng(seed)
    cp, ep = [int(x) for x in g.permutation(8)], [int(x) for x in g.permutation(12)]
    odd = lambda p: sum(a > b for i, a in enumerate(p) for b in p[i + 1:]) % 2  # noqa: E731
    if odd(cp) != odd(ep):
        ep[-2:] = ep[:-3:-1]
    co, eo = [int(x) for x in g.integers(0, 3, size=7)], [int(x) for x in g.integers(0, 2, size=11)]
    return cp, co + [-sum(co) % 3], ep, eo + [sum(eo) % 2]


def list_sha256(d: dict) -> str:
    """The SHA-256 that the freeze pins, computed again."""
    body = {k: d.get(k) for k in HASHED} | {k: d[k] for k in ("block", "stage_s_registered_list_sha256", "planner_data_sha256", "gaps") if k in d}
    body["trials"] = [{k: t.get(k) for k in TRIAL} for t in d["trials"]]
    if "start_source" in d:
        body["start_source"] = d["start_source"]             # the route
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def check(d: dict, stage: str, go_bytes: bytes | None, s: dict | None = None) -> list[str]:
    want, p = DRAFT[stage], []

    def need(ok, text):
        if not ok:
            p.append(text)
    need(d.get("mode") == "scored" and "missing" not in d and "<<" not in json.dumps(d), "not a finished registered list (a preview, or a value is missing)")
    if p:
        return p
    cfg, trials, camera = d["config"], d["trials"], d.get("start_source") == "camera"
    need(isinstance(d.get("block"), str) and d["block"], "no block named")
    need(len(trials) == want["solves"], f"{len(trials)} solves, the draft says {want['solves']}")
    need(cfg.get("compute_cap_h") == want["cap_h"], f"cap {cfg.get('compute_cap_h')} h, the draft says {want['cap_h']} h")
    need(cfg.get("workers") == WORKERS, f"workers {cfg.get('workers')}, the draft says {WORKERS}")
    need(cfg.get("interruption_rule") == "v3.1", "no interruption rule v3.1 (v3 §5.4)")
    need(cfg.get("pose_log") is True, "the pose log is not on (v3 §4.3)")
    need(cfg.get("void_policy") == "fail", "void starts must fail (v2 §7.2)")
    need(cfg.get("retry_max_tour") == RETRIES, f"retry budget {cfg.get('retry_max_tour')}, the G4 value is {RETRIES}")
    need(cfg.get("min_free_mem_gb") == MEMORY_GB, f"memory {cfg.get('min_free_mem_gb')} GB, the draft says {MEMORY_GB} GB")
    need(isinstance(cfg.get("per_solve_wall_cap_h"), (int, float)) and cfg["per_solve_wall_cap_h"] > 0, "no time after which a solve is marked")
    seeds = [t["seed"] for t in trials]
    need(seeds == list(range(seeds[0], seeds[0] + len(seeds))), "the seeds are not consecutive")
    need(SEEDS[0] <= min(seeds) and max(seeds) <= SEEDS[1], f"a seed is outside {SEEDS[0]}-{SEEDS[1]}")
    need(len({t["tid"] for t in trials}) == len(trials), "a name is used twice")
    need(d.get("skipped_draws") == [], "redraws are listed; a list of this builder has none")
    rule = {"kind": want["kind"], "offset": DRAW, "length": want["length"], "step": 1000}
    for t in trials:
        n = t["tid"]
        need(set(t) == set(TRIAL) and t["scored"] is True and t["hold"] == HOLD, f"{n}: fields, scored flag or hold are not those of the draft")
        need(t["draw_rule"] == rule and t["r"] == 0 and t["draw_seed"] == t["seed"] + DRAW, f"{n}: draw rule or draw are not those of the draft")
        x = t["scramble"]["cubie"]
        x = (list(x["cp"]), list(x["co"]), list(x["ep"]), list(x["eo"]))
        if stage == "S":
            need(t["scramble"]["moves"] == draw_moves(t["draw_seed"]), f"{n}: the scramble is not the one of its draw")
        else:
            need(x == draw_state(t["draw_seed"]), f"{n}: the state is not the one of its draw")
        need(turn(HOME, t["scramble"]["moves"]) == x, f"{n}: scramble moves and cube state disagree")
        need(x != HOME, f"{n}: the scramble is a solved cube; there is nothing to solve")
        if camera:
            need(all(t[k] is None for k in AFTER_READING), f"{n}: holds a solution or a plan, although a camera reads the start")
        else:
            need(all(t[k] for k in AFTER_READING) and turn(x, t["solution"] or "") == HOME, f"{n}: no plan, or its solution does not solve the scramble")
    need(bool(d.get("compile_summaries")) is not camera, "compile summaries do not fit the route")
    g = d.get("gaps")
    need(g is None if camera else isinstance(g, dict) and set(g) == {"file", "sha256", "words"} and len(str(g["sha256"])) == 64 and set(g["words"]) == {t["tid"] for t in d["trials"]}
         and set(g["words"].values()) <= {"OK", "BELOW"}, "the list does not name the measured gaps of its plans, or not all are fit to fly")
    need(d.get("planner_data_sha256") == (None if camera else PLANNER_DATA), "the planner's data files are not named, or not the pinned ones")
    try:
        go = json.loads(go_bytes)
        need(hashlib.sha256(go_bytes).hexdigest() == cfg.get("go_result_sha256"), "the go result is not the one the list names")
        need(go["decision"] == "go" or stage == "S", "the go rule did not say go: no stage R")
        need(all(cfg.get(k) == v for k, v in go["system"]["settings"].items()), "the settings are not those of the preparation solves")
        need(go["system"]["hold"] == HOLD, "the preparation solves used another hold")
    except (TypeError, ValueError, KeyError):
        p.append("the go result cannot be read")
    if stage == "S":
        need("stage_s_registered_list_sha256" not in d, "a list of stage S names no stage S list")
    elif s is None:
        p.append("the list of stage S is needed to check stage R")
    else:
        need(d.get("stage_s_registered_list_sha256") == list_sha256(s), "the SHA-256 of the stage S list is wrong")
        need(d["block"] == s.get("block"), "S and R are not of one block")
        need((s.get("start_source") == "camera") is camera, "S and R do not use the same route")
        other = [t["seed"] for t in s["trials"]]
        need(max(other) + 1 == min(seeds) or max(seeds) + 1 == min(other), "the seeds of S and R are not disjoint and contiguous")
        need(not {t["tid"] for t in trials} & {t["tid"] for t in s["trials"]}, "S and R share a name")
    return p


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--stage", choices=("S", "R"), required=True)
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--go-result", type=Path, required=True)
    ap.add_argument("--stage-s-list", type=Path)
    a = ap.parse_args(argv)
    d = json.loads(a.list.read_text(encoding="utf-8"))
    p = check(d, a.stage, a.go_result.read_bytes(), json.loads(a.stage_s_list.read_text(encoding="utf-8")) if a.stage_s_list else None)
    if p:
        print(f"{len(p)} problem(s):\n  " + "\n  ".join(p))
        return 1
    c = d["config"]
    print(f"nothing found. {len(d['trials'])} solves, registered-list SHA-256 {list_sha256(d)}\nValues the draft leaves open, to be compared with the user's row: route "
          f"{d.get('start_source', 'paper')}, block {d['block']}, first seed {d['trials'][0]['seed']}, first name {d['trials'][0]['tid']}, mark "
          f"{c['per_solve_wall_cap_h']} h, disk {c['min_free_disk_gb']} GB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
