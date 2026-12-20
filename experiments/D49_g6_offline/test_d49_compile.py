"""D49 S1 compile driver: equivalence with compile_batch's per-seed path (the MuJoCo compiler is ALWAYS a fake here).

No test in this file constructs the real ``compile.Compiler`` or imports MuJoCo; the real compile path of
``g6_compile.py`` is untested.
"""
from __future__ import annotations

import copy
import json
import os
import sys
import time
import types

import pytest

import d49_readonly as RO
import g6_compile as G
import g6_pipeline as P
from rubiknetic.cube_logic import parse, random_scramble, to_string
from rubiknetic.g6.stage_solve import policy_for_stage

R2_DIR = G.COMPILED_DIR / "pilot_r2"
D10_DIR = G.COMPILED_DIR / "pilot_d10"
R2_SUMMARY = G.D28 / "results" / "compile_pilot_r2_k8x568.json"
OFF = 880000
PILOT_R2_SKIP = ("loads experiments/E9_scored_g4/pilot_r2/check_plans.py (g6_compile.gate_compiled), which is not read while the G4 "
                 "round-2 pilot runs (P-203); set RUBIKNETIC_READ_PILOT_R2=1 once its report is final")


def _key(steps) -> str:
    return json.dumps(steps, default=float)


def _synthetic(steps) -> dict:
    """Compile output with the recorded layout (one op per step; FACT, D10/PR2 compiled plans)."""
    ops = []
    for s in steps:
        if s["kind"] == "turn":
            ops.append({"op": "turn", "move": s["move"], "plan": {}})
        elif s["kind"] == "handoff":
            ops.append({"op": "b_receive" if s["edge"][1] == "A" else "a_receive", "plan": {}})
        else:
            ops.append({"op": "carry", "plan": {}})
    return {"ops": ops, "fail": None, "search": {"expansions": len(ops), "dead_ends": 0}, "carry_stand_gate_mm": 10.0}


def fake_compile_module(results: dict | None = None) -> types.ModuleType:
    """Stand-in for D28 compile.py: records constructor and compile() arguments; returns recorded results (by steps)
    or a synthetic layout."""
    m = types.ModuleType("compile")
    m.calls = {"init": [], "compile": []}

    class Compiler:
        def __init__(self, *a, **k):
            m.calls["init"].append((a, k))

        def compile(self, steps):
            m.calls["compile"].append(json.loads(_key(steps)))
            k = _key(steps)
            return copy.deepcopy(results[k]) if results and k in results else _synthetic(steps)

    m.Compiler = Compiler
    return m


def _committed_r2():
    out = {}
    for f in sorted(R2_DIR.glob("seq_*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        out[d["meta"]["seed"]] = (f, d)
    return out


@pytest.fixture(scope="module")
def r2():
    d = _committed_r2()
    assert sorted(d) == list(range(528151, 528163))
    return d


@pytest.fixture(scope="module")
def r2_results(r2):
    return {_key(d["steps"]): {k: d[k] for k in ("ops", "fail", "search", "carry_stand_gate_mm")}
            for _, d in r2.values()}


@pytest.fixture()
def plan_spy(monkeypatch):
    """Spy on planner.plan (the module compile_batch imports as PL; shared by every copy loaded here)."""
    PLmod = G.load_compile_batch(fake_compile_module(), name="t_spy_cb").PL     # the shared ``planner`` module
    calls = []
    real = PLmod.plan

    def spy(B, G_, start, moves, allowed=None, **kw):
        calls.append({"B": B, "G": G_, "start": start, "moves": [str(m) for m in moves], "allowed": allowed,
                      "kw": kw})
        return real(B, G_, start, moves, allowed=allowed, **kw)

    monkeypatch.setattr(PLmod, "plan", spy)
    return calls


def _load_pair(results=None):
    """A reference compile_batch and the driver's compile_batch, each loaded read-only with its own fake compiler."""
    fr, fd = fake_compile_module(results), fake_compile_module(results)
    ref = G.load_compile_batch(fr, name=f"t_ref_cb_{time.monotonic_ns()}")
    drv = G.load_compile_batch(fd, name=f"t_drv_cb_{time.monotonic_ns()}")
    G.use_compile_batch(drv)
    ref._init(*G4)
    G._init(*G4)
    return ref, fr, drv, fd


G4 = (8, [5, 6, 8])          # compile_batch --k 8 --exclude-ranks 5,6,8 (``_ints`` gives this list)


# ------------------------------------------------------------------------------------------------------- pins
def test_compile_batch_is_the_round2_code():
    """The equivalence argument is about this exact frozen file (main da155ab)."""
    assert G.sha256_file(G.CB_PATH) == G.CB_SHA256
    assert "compile_batch" in str(G.CB_PATH) and G.G4_R2["exclude_ranks"] == [5, 6, 8]
    assert G.G4_R2["allowed_tag"] == "k8-x568-sg10"
    r2meta = json.loads(R2_SUMMARY.read_text(encoding="utf-8"))["meta"]       # the committed round-2 compile
    assert r2meta["k"] == G.G4_R2["k"] and r2meta["exclude_ranks"] == G.G4_R2["exclude_ranks"]
    assert r2meta["allowed_tag"] == G.G4_R2["allowed_tag"] and r2meta["note"] == G.R2_NOTE


def test_loading_compile_batch_writes_no_bytecode_and_restores_sys_modules():
    t0 = time.time() - 1.0
    before, mj = sys.modules.get("compile"), "mujoco" in sys.modules
    G.load_compile_batch(fake_compile_module(), name="t_bytecode_cb")
    assert sys.modules.get("compile") is before                 # the fake was only present during the load
    assert ("mujoco" in sys.modules) == mj                      # a fake-compiler load imports no MuJoCo
    for d in (G.D28 / "__pycache__", RO.REPO / "experiments" / "D22_face_reach" / "__pycache__"):
        if d.is_dir():
            assert not [p for p in d.iterdir() if p.stat().st_mtime > t0], f"bytecode written in {d}"


# ------------------------------------------------------------------------------------------------- E1, E2
def test_e1_allowed_set_is_compile_batchs():
    ref, fr, drv, fd = _load_pair()
    allow = drv.W["allow"]
    assert allow == ref.W["allow"] == ref.allowed_set(*G4) == P.Planner().allowed
    cov = json.loads(RO.COVERAGE_PATH.read_text(encoding="utf-8"))["greedy_order"]
    edge = lambda e: tuple(int(x) if x.isdigit() else x for x in e)          # noqa: E731
    for rank, (e, _) in enumerate(cov[:8], 1):
        assert (edge(e) in allow) == (rank in (1, 2, 3, 4, 7)), rank
    assert drv.W["RUN"] <= allow and len(allow) == len(drv.W["RUN"]) + 5


def test_e2_compiler_constructed_identically():
    ref, fr, drv, fd = _load_pair()
    assert fr.calls["init"] == fd.calls["init"] == [((), {})]                # CP.Compiler(): default 10 mm gate
    src = (G.D28 / "compile.py").read_text(encoding="utf-8")
    assert "def __init__(self, stand_gate_mm: float | None = CARRY_STAND_GATE_MM)" in src
    assert "CARRY_STAND_GATE_MM = 10.0" in src and "CONTINUITY_TOL = 0.2" in src and "MAX_EXPANSIONS = 400" in src


# --------------------------------------------------------------------------------------------- E3, E4, E5
def test_e3_parse_equals_random_scramble():
    for s in list(range(528151, 528163)) + list(range(533000, 533200)):
        mv = random_scramble(6, s)
        assert parse(" ".join(map(str, mv))) == mv
    for L in (10, 20, 30):
        for s in range(OFF + 950, OFF + 960):
            mv = random_scramble(L, s)
            assert parse(to_string(mv)) == mv and to_string(mv) == " ".join(map(str, mv))


def test_e3_e4_e5_same_calls_and_bytes_as_compile_batch(tmp_path, plan_spy):
    """For G4 seeds (the twelve round-2 draws and two scored-range draws), the driver makes exactly the planner and
    compiler calls compile_batch's per-seed path makes, returns the same record (except wall time 's') and writes a
    byte-identical plan file."""
    ref, fr, drv, fd = _load_pair()
    assert ref.PL is drv.PL
    tag, note = G.G4_R2["allowed_tag"], G.R2_NOTE
    for j, seed in enumerate(list(range(528151, 528163)) + [533000, 533017]):
        kr, kd = tmp_path / "ref", tmp_path / "drv"
        n0 = len(plan_spy)
        rr = ref._one_inner((j, 6, seed, str(kr), tag, note))
        rd = G.compile_one(G.Task(j, to_string(random_scramble(6, seed)), seed, str(kd), tag, note))
        a, b = plan_spy[n0], plan_spy[n0 + 1]
        assert a["moves"] == b["moves"] and a["allowed"] == b["allowed"] and a["kw"] == b["kw"] == {}
        assert a["B"] is ref.W["B"] and b["B"] is drv.W["B"] and a["start"] == b["start"]
        assert fr.calls["compile"][-1] == fd.calls["compile"][-1]
        rr.pop("s"), rd.pop("s")
        assert rr == rd
        assert (kr / f"seq_{seed}.json").read_bytes() == (kd / f"seq_{seed}.json").read_bytes()
    assert len(fr.calls["compile"]) == len(fd.calls["compile"]) == 14


def test_e5_byte_identical_to_committed_round2_plans(tmp_path, r2, r2_results):
    """With the fake compiler returning the recorded compile output of each committed PR2 plan, the driver re-creates
    every committed file results/compiled/pilot_r2/seq_5281xx.json byte for byte, and its records equal the committed
    compile summary's (except wall time). So the planner side (allowed set, steps, cost, unrun edges) and the file
    layout are exactly what the round-2 compile produced."""
    ref, fr, drv, fd = _load_pair(r2_results)
    summ = {r["j"]: r for r in json.loads(R2_SUMMARY.read_text(encoding="utf-8"))["records"]}
    for j, seed in enumerate(sorted(r2)):
        f, d = r2[seed]
        rec = G.compile_one(G.Task(j, d["meta"]["moves"], seed, str(tmp_path), G.G4_R2["allowed_tag"], G.R2_NOTE))
        assert G.plan_file(tmp_path, seed).read_bytes() == f.read_bytes(), seed
        want = dict(summ[j])
        assert want["moves"] == d["meta"]["moves"]
        want.pop("s"), rec.pop("s")
        assert json.loads(json.dumps(rec, default=float)) == want, seed


# ------------------------------------------------------------------------------------------- G6 specifics
@pytest.fixture(scope="module")
def g6_specs(tmp_path_factory):
    d = tmp_path_factory.mktemp("specs")
    out = []
    for s in (30, 31):
        spec = P.build_plan_spec(s, P.DrawRule("random_moves", OFF, 8), planner=P.Planner(),
                                 stage_policy=policy_for_stage("random_moves", 8))
        p = d / f"spec_{s}.json"
        p.write_text(json.dumps(spec), encoding="utf-8")
        out.append((p, spec))
    return out


def test_g6_spec_task_and_plan_file(tmp_path, g6_specs):
    ref, fr, drv, fd = _load_pair()
    p, spec = g6_specs[0]
    t = G.task_from_spec(spec, 0, str(tmp_path), spec_path=str(p), spec_sha256=G.sha256_file(p))
    assert t.moves == spec["g6"]["solution"] and t.seed == spec["g6"]["draw_seed"] and t.tag == "k8-x568-sg10"
    rec = G.compile_one(t)
    assert rec["fail"] is None
    out = json.loads(G.plan_file(tmp_path, t.seed).read_text(encoding="utf-8"))
    assert list(out) == ["meta", "plan_cost", "steps", "unrun_edges", "ops", "fail", "search", "carry_stand_gate_mm",
                         "g6"]
    assert out["meta"] == {"moves": t.moves, "allowed": "k8-x568-sg10", "seed": t.seed, "note": G.G6_NOTE}
    assert out["steps"] == spec["steps"]                       # the spec was planned with the same (round-2) set
    g = out["g6"]
    assert g["status"] == "COMPILED" and g["spec_sha256"] == G.sha256_file(p) and g["solution"] == t.moves
    assert g["compile_semantics"]["exclude_ranks"] == [5, 6, 8]
    assert P.compiled_turn_moves(out) == [str(m) for m in parse(t.moves)]
    # D3: never overwrites (recorded as a harness failure, like any exception in compile_batch._one)
    again = G.compile_one(t)
    assert again["fail"]["kind"] == "harness" and "FileExistsError" in again["fail"]["why"]
    bad = copy.deepcopy(spec)
    bad["meta"]["moves"] = "U"
    with pytest.raises(ValueError):
        G.task_from_spec(bad, 0, None)


@pytest.mark.skipif(os.environ.get("RUBIKNETIC_READ_PILOT_R2") != "1", reason=PILOT_R2_SKIP)
def test_gate_compiled_on_committed_plans(r2):
    qA0 = G.reference_qA0()
    for seed, (f, d) in r2.items():
        g = G.gate_compiled(d, d["meta"]["moves"], qA0)
        assert g["gates_failed"] == [], (seed, g["gates_failed"])
    _, d = r2[528151]
    g = G.gate_compiled(d, "U R", qA0)
    assert any(x.startswith("G1-G6") for x in g["gates_failed"]) and any("turn ops" in x for x in g["gates_failed"])
    d49 = json.loads((D10_DIR / "seq_528149.json").read_text(encoding="utf-8"))
    gf = G.gate_compiled(d49, d49["meta"]["moves"], qA0)["gates_failed"]
    assert any(x.startswith("G2 meta.allowed") for x in gf) and any(x.startswith("G4 wrap") for x in gf)
    rank8 = copy.deepcopy(r2[528152][1])
    cov = json.loads(RO.COVERAGE_PATH.read_text(encoding="utf-8"))["greedy_order"]
    rank8["steps"][0] = {**rank8["steps"][0], "edge": cov[7][0]}
    assert any(x.startswith("G3") for x in G.gate_compiled(rank8, rank8["meta"]["moves"], qA0)["gates_failed"])


def test_dry_run_plans_and_estimates(tmp_path, g6_specs, capsys):
    specs = ",".join(str(p) for p, _ in g6_specs)
    rc = G.main(["--specs", specs, "--keep", str(tmp_path / "keep"), "--out", str(tmp_path / "s.json"), "--dry-run"])
    assert rc == 0
    txt = capsys.readouterr().out
    assert "would compile 2 plans" in txt and "k8-x568-sg10" in txt and "[5, 6, 8]" in txt
    rep = G.dry_run([G.task_from_spec(s, j, str(tmp_path / "keep")) for j, (_, s) in enumerate(g6_specs)], 3,
                    [s for _, s in g6_specs])
    assert rep["problems"] == [] and all(r["spec_steps_equal"] for r in rep["plans"])
    assert rep["compile_batch_sha256"] == rep["compile_batch_sha256_expected"]
    for r, (_, s) in zip(rep["plans"], g6_specs):
        assert r["n_ops"] == len(s["steps"]) and r["turns"] == len(parse(s["g6"]["solution"]))
    assert not (tmp_path / "keep").exists() and not (tmp_path / "s.json").exists()   # nothing written
    # an existing plan file is a problem (exit 1)
    t0 = G.task_from_spec(g6_specs[0][1], 0, str(tmp_path / "keep"))
    G.plan_file(t0.keep, t0.seed).parent.mkdir(parents=True)
    G.plan_file(t0.keep, t0.seed).write_text("{}", encoding="utf-8")
    assert G.main(["--specs", specs, "--keep", str(tmp_path / "keep"), "--out", str(tmp_path / "s.json"),
                   "--dry-run"]) == 1


def test_estimate_matches_d48():
    """D48: about 40-53 CPU-min per ~98-op plan, one process per plan."""
    e = G.estimate([98], 3)
    assert e["cpu_min_per_plan"] == [[39.5, 52.6]] and e["wall_h"] == [0.66, 0.88]
    e4 = G.estimate([98] * 4, 3)
    assert e4["wall_h"] == [round(2 * 98 * 24.2 / 3600, 2), round(2 * 98 * 32.2 / 3600, 2)]
    assert e4["cpu_h_total"] == [round(4 * 98 * 24.2 / 3600, 2), round(4 * 98 * 32.2 / 3600, 2)]
    assert G.estimate([], 3)["plans"] == 0


def test_real_compile_refusals(tmp_path, g6_specs, monkeypatch):
    specs = ",".join(str(p) for p, _ in g6_specs)
    base = ["--specs", specs, "--keep", str(tmp_path / "k"), "--out", str(tmp_path / "s.json")]
    assert G.main(base) == 2                                          # no --confirm-compile
    monkeypatch.setattr(G, "other_g4_jobs", lambda: ["123: python seq_tour.py"])
    assert G.main(base + ["--confirm-compile"]) == 3                  # another G4 job runs
    (tmp_path / "s.json").write_text("{}", encoding="utf-8")
    assert G.main(base + ["--confirm-compile"]) == 2                  # never overwrites
    with pytest.raises(SystemExit):
        G.main(["--keep", "k", "--out", "o", "--dry-run"])            # neither --specs nor --moves
    with pytest.raises(SystemExit):
        G.main(["--moves", "U R", "--keep", "k", "--out", "o", "--dry-run"])     # --moves needs --seed


def test_other_g4_jobs_scan(tmp_path):
    for pid, cmd in (("101", b"python\0-B\0seq_tour.py\0--seed\0291"), ("102", b"bash\0-l"),
                     ("103", b"python\0experiments/E9_scored_g4/run.py\0smoke"), ("self", b"x")):
        (tmp_path / pid).mkdir()
        (tmp_path / pid / "cmdline").write_bytes(cmd)
    jobs = G.other_g4_jobs(tmp_path, self_pid=0)
    assert [j.split(":")[0] for j in sorted(jobs)] == ["101", "103"]
    assert G.other_g4_jobs(tmp_path / "missing") == [f"cannot scan {tmp_path / 'missing'} for running jobs (not a "
                                                     "directory); refusing rather than assuming none"]   # fail closed


class _SeqPool:
    """In-process stand-in for multiprocessing.Pool (same initializer / imap_unordered contract)."""

    def __init__(self, w, initializer, initargs):
        self.init, self.args = initializer, initargs

    def __enter__(self):
        self.init(*self.args)
        return self

    def __exit__(self, *a):
        return False

    def imap_unordered(self, fn, tasks):
        return map(fn, reversed(list(tasks)))


@pytest.mark.skipif(os.environ.get("RUBIKNETIC_READ_PILOT_R2") != "1", reason=PILOT_R2_SKIP)
def test_run_compile_loop_and_summary(tmp_path, r2, r2_results):
    """compile_batch.main's loop over supplied tasks, with a fake compiler returning PR2's recorded output: summary
    layout, records sorted by j, G6 gates pass on the recorded ops, nothing overwritten."""
    ref, fr, drv, fd = _load_pair(r2_results)
    seeds = [528153, 528157]
    tasks = [G.Task(j, r2[s][1]["meta"]["moves"], s, str(tmp_path / "k"), G.G4_R2["allowed_tag"], G.R2_NOTE)
             for j, s in enumerate(seeds)]
    out = tmp_path / "summary.json"
    assert G.run_compile(tasks, 2, out, [], G.R2_NOTE, pool_factory=_SeqPool) == 0
    s = json.loads(out.read_text(encoding="utf-8"))
    assert s["compiled_ok"] == 2 and s["fail_by_kind"] == {} and s["g6_gates_failed"] == []
    assert [r["j"] for r in s["records"]] == [0, 1] and s["meta"]["exclude_ranks"] == [5, 6, 8]
    assert s["meta"]["compile_batch_sha256"] == G.CB_SHA256
    for sd in seeds:
        assert G.plan_file(tmp_path / "k", sd).read_bytes() == r2[sd][0].read_bytes()
    with pytest.raises(FileExistsError):
        G.run_compile(tasks[:0], 1, out, [], None, pool_factory=_SeqPool)


def test_s1_reading_strict_default():
    """R15 / decision G-25 (open): strict default S1_PASS_RULE = "all": S1 reads PASS only if every plan compiled
    and passed the G6 gate; anything else is RCA."""
    ok = {"meta": {"n": 10}, "compiled_ok": 10, "g6_gates_failed": []}
    assert G.S1_PASS_RULE == "all"
    assert G.s1_reading(ok)["result"] == "PASS"
    assert G.s1_reading({**ok, "compiled_ok": 9})["result"] == "RCA"
    assert G.s1_reading({**ok, "g6_gates_failed": ["938003"]})["result"] == "RCA"
    assert G.s1_reading({**ok, "meta": {"n": 0}, "compiled_ok": 0})["result"] == "RCA"
