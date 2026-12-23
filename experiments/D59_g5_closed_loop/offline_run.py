"""D59 W-11: runner of the offline planning test (SCORING side; DEVELOPMENT; UNSCORED; 2026-12-22). No MuJoCo, no renders.

A run folder, made by ``prepare``:

  scoring/list.json, scoring/labels.json     never given to the planning process
  readings/<id>.json                         the logged readings
Added by ``run``:
  passes/main, passes/repeat, passes/damaged_labels, passes/exchanged     planning results, one process each
  work/                                      input copies of the two controls
  RUN.json                                   SHA-256 of every input and output, exit code of every process

An attempt is declared first (``declare``; D52's hash-chained registry, plan section 7.3). ``run`` refuses an undeclared folder, and the verdict
refuses a second attempt over the same list.

``damaged_labels``: the same readings next to a label file in which every label is changed. ``exchanged``: every KNOWN reading
is replaced by the reading of the next KNOWN state with another cube state (only the id is kept).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

from rubiknetic.g5_scoring import attempts as A

import offline_list as OL
import reading_log as RL

HERE = Path(__file__).resolve().parent
WORKER = HERE / "plan_worker.py"
PASSES = ("main", "repeat", "damaged_labels", "exchanged")
RUN_SCHEMA = "d59-g5-offline-run-v2"
REGISTRY = HERE / "results/G5_OFFLINE_ATTEMPTS.jsonl"             # the only one allowed for registered data
CODE = ("plan_worker.py", "camera_planner.py", "planner_adapter.py", "reading_log.py", "offline_list.py", "offline_run.py",
        "offline_verdict.py", "../../src/rubiknetic/g5_scoring/attempts.py")


def write_new(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "xb") as f:
        f.write(data)


def prepare(run: Path, lst: dict, labels: dict, readings: list[dict], frames: bytes | None = None) -> None:
    """``frames``: the frame file (``frame_store``) of the simulation side, one check per state in list order."""
    run = Path(run)
    if run.exists() and any(run.iterdir()):
        raise FileExistsError(run)
    write_new(run / "scoring/list.json", RL.canonical(lst))
    write_new(run / "scoring/labels.json", RL.canonical(labels))
    if frames is not None:
        write_new(run / "scoring/states.frames", frames)
    for r in readings:
        write_new(run / "readings" / f"{r['id']}.json", RL.canonical(r))


def list_sha(run_dir: Path) -> str:
    return RL.sha256((Path(run_dir) / "scoring/list.json").read_bytes())


def declare(run_dir: Path, registry: Path = REGISTRY, note: str = "") -> dict:
    """Before the run, once per folder. Registered data may be declared once per list; more than one attempt over a list is INVALID."""
    kind = json.loads((Path(run_dir) / "scoring/list.json").read_bytes())["data"]
    return A.declare_attempt(registry, list_sha(run_dir), "scored" if kind == OL.REGISTERED else "smoke", "S6", Path(run_dir),
                             time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), note)


def read_folder(d: Path) -> dict[str, bytes]:
    return {p.name: p.read_bytes() for p in sorted(Path(d).glob("*")) if p.is_file()} if Path(d).is_dir() else {}


def exchange_map(raw: dict[str, bytes]) -> dict[str, str]:
    """{file: file whose reading it gets}. KNOWN readings only; the other one always has a different state."""
    states = {}
    for name, b in raw.items():
        try:
            c = RL.choose(RL.parse(b))
        except RL.ReadingError:
            continue
        if c.state is not None:
            states[name] = c.state
    names = sorted(states)
    out = {}
    for i, n in enumerate(names):
        for k in range(1, len(names)):
            m = names[(i + k) % len(names)]
            if states[m] != states[n]:
                out[n] = m
                break
    return out


def exchanged(raw: dict[str, bytes]) -> dict[str, bytes]:
    out = {}
    for n, m in exchange_map(raw).items():
        out[n] = RL.canonical({**RL.parse(raw[m]), "id": n[:-5]})
    return out


def damage(labels: dict) -> dict:
    """Every label replaced by the label of the next state with another cube state."""
    ids = sorted(labels["labels"])
    lab = labels["labels"]
    return {**labels, "labels": {i: next((lab[j] for j in ids[k + 1:] + ids[:k] if lab[j] != lab[i]), "?" * 54)
                                 for k, i in enumerate(ids)}}


def code_sha256() -> dict:
    return {f: RL.sha256((HERE / f).read_bytes().replace(b"\r\n", b"\n")) for f in CODE if (HERE / f).exists()}


def start_worker(readings: Path, out: Path, worker: Path = WORKER) -> int:
    out.mkdir(parents=True)
    env = {k: os.environ[k] for k in ("PATH", "HOME", "LANG", "SYSTEMROOT") if k in os.environ}
    env.update({"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "PYTHONHASHSEED": "0"})
    p = subprocess.run([sys.executable, "-B", str(worker), "--readings", str(readings), "--out", str(out)], env=env,
                       cwd=str(out), stdin=subprocess.DEVNULL, capture_output=True, text=True)
    if p.returncode:
        sys.stderr.write(p.stderr[-2000:])
    return p.returncode


def run(run_dir: Path, worker: Path = WORKER, registry: Path = REGISTRY) -> dict:
    run_dir, bad = Path(run_dir), []
    mine = A.declaration_for(A.read_registry(registry, bad), list_sha(run_dir), run_dir)
    if bad or A.heads_problems(registry) or len(mine) != 1:
        raise PermissionError(f"declare this attempt first, once ({len(mine)} declaration(s) of this list and folder in {registry})")
    if (run_dir / "RUN.json").exists() or (run_dir / "passes").exists():
        raise FileExistsError("this folder has already been run")
    raw = read_folder(run_dir / "readings")
    code = {}
    code["main"] = start_worker(run_dir / "readings", run_dir / "passes/main", worker)
    code["repeat"] = start_worker(run_dir / "readings", run_dir / "passes/repeat", worker)
    w = run_dir / "work/damaged_labels"
    write_new(w / "scoring/labels.json", RL.canonical(damage(json.loads((run_dir / "scoring/labels.json").read_bytes()))))
    for n, b in raw.items():
        write_new(w / "readings" / n, b)
    code["damaged_labels"] = start_worker(w / "readings", run_dir / "passes/damaged_labels", worker)
    w = run_dir / "work/exchanged"
    (w / "readings").mkdir(parents=True)
    for n, b in exchanged(raw).items():
        write_new(w / "readings" / n, b)
    code["exchanged"] = start_worker(w / "readings", run_dir / "passes/exchanged", worker)
    info = {"schema": RUN_SCHEMA, "registry": str(Path(registry).resolve()), "attempt_id": mine[0]["attempt_id"],
            "registry_anchor": A.registry_anchor(registry, mine[0]["attempt_id"]), "exit_codes": code, "code": code_sha256(),
            "scoring": {n: RL.sha256(b) for n, b in read_folder(run_dir / "scoring").items()},
            "readings": {n: RL.sha256(b) for n, b in raw.items()},
            "passes": {p: {n: RL.sha256(b) for n, b in read_folder(run_dir / "passes" / p).items()} for p in PASSES}}
    write_new(run_dir / "RUN.json", RL.canonical(info))
    return info


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("declare", "run"):
        sys.exit("usage: offline_run.py declare|run FOLDER")
    print(json.dumps(declare(Path(sys.argv[2])) if sys.argv[1] == "declare" else run(Path(sys.argv[2]))["exit_codes"]))
