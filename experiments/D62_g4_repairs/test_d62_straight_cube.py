"""D62: the straight-cube test, checked with stand-ins, and its saving with the PR2 program's own object types. No MuJoCo, nothing replayed. No test opens an output of a real start."""
import os
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import json  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402
from types import SimpleNamespace  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ["D62_DIAGNOSTIC_IMPORT_OK"] = "1"
import straight_cube_tests as SC  # noqa: E402
import straight_cube_rule as Rule  # noqa: E402

os.environ.pop("D62_DIAGNOSTIC_IMPORT_OK")
if not SC.X_FILE.is_file():
    pytest.skip("the worktree with D51's program is not here", allow_module_level=True)
X = SC.load_x()


def test_refuses_import_and_other_versions(tmp_path):
    r = subprocess.run([sys.executable, "-B", "-c", "import straight_cube_tests"], cwd=HERE, capture_output=True, text=True)
    assert r.returncode and "DIAGNOSTIC ONLY" in r.stderr
    (tmp_path / "x.py").write_text(SC.X_FILE.read_text() + "\n# changed\n")
    with pytest.raises(SystemExit):
        SC.load_x(tmp_path / "x.py")


@pytest.mark.parametrize("factor, left", [(1.0, 0.0), (2.0, -1.0), (0.0, 1.0), (0.5, 0.5), (1.5, -0.5)])
def test_edits_do_what_they_say(factor, left):
    rng = np.random.default_rng(5)
    for _ in range(50):
        RA = X.expm_rotvec(rng.normal(size=3))
        w = np.radians(rng.uniform(0.2, 1.7)) * (lambda v: v / np.linalg.norm(v))(rng.normal(size=3))
        q = X.mat_to_quat(RA @ X.expm_rotvec(w))
        spin = rng.normal(size=3)
        q2, spin2, info = SC.turned(X, factor)(q, spin, RA)
        after, _ = X.lattice_residual(RA.T @ X.quat_to_mat(q2))
        assert np.allclose(after, left * w, atol=1e-9) and np.allclose(info["residual_before_deg"], np.degrees(w), atol=1e-7)
        assert np.allclose(X.quat_to_mat(q2) @ spin2, X.quat_to_mat(q) @ spin, atol=1e-9)          # the cube's spin in the room stays


T = np.array([-1.2, 0.7, -0.3])
KEY = "s28156_t4"
REC = {"deg": float(np.linalg.norm(T)), "t": 10.0}
DOSE = {**Rule.DOSE, "control": 1.0, "zero": 1.0, "x6_px": 1.0}


def write(folder: Path, share=1.0, twist=None, crooked=None, moving=(), force=None, crash=(), identical=True, own=T, pen=0.6, push=None):
    """A made-up result folder in D51's format: the crooked cube makes ``share`` of the twist T."""
    X.set_target(KEY)
    same = {"trace_identical": identical, "signals_identical": identical}
    w0 = np.array([0.4, -0.85, 0.1])
    for v in ("control", *SC.TURNS[KEY][3]):
        if v in crash:
            continue
        d = folder / v
        d.mkdir(parents=True)
        rot = own if v == "control" else (twist or {}).get(v, (1 - share) * T + DOSE[v] * share * T + (0 if push is None else push))
        w = (crooked or {}).get(v, DOSE[v]) * w0
        (d / "summary.json").write_text(json.dumps({"role": v, "exception": None, "stop": "", "edit": None if v == "control" else {"max_cubie_robot_penetration_after_mm": pen},
                                                    "moves_after_fork": [{"move": {"core_rot_deg": float(np.linalg.norm(rot)), "nontarget_drift_deg": 0}}], "audited_sim_violations": [], "prefix_bit_identity": same,
                                                    "bit_identity": same, "modules": {"differs": []}, "children_exit": {}}))
        R0 = X.expm_rotvec(np.radians(w))
        before = X.expm_rotvec(np.radians([0.1 if v in moving else 0.0, 0, 0])) @ R0
        R1 = X.expm_rotvec(np.radians(rot)) @ R0
        np.savez(d / "rows.npz", phase_names=np.array([X.FORK_PHASE, X.STOP_PHASE_END]), phase=np.array([[0], [0], [0], [1]]), t=np.array([[9.0], [9.5], [10.0], [18.0]]), baseA_R=np.array([np.eye(3).ravel()] * 4),
                 core_R=np.array([before.ravel(), before.ravel(), R0.ravel(), R1.ravel()]))
        f = (force or {}).get(v, 39.8)
        np.savez(d / "grip.npz", t_place_in_A_mm=np.array([[9.9, 0, 0, 0], [10.0, 0.0 if v == "control" else 0.3, 0, 0], [10.5, 9, 9, 9]]), t_padforces_N=np.array([[9.9, f / 2, f / 2], [10.0, f / 2, f / 2], [10.5, 0, 0]]), edit_t=8.0)
    return folder


def test_the_share_is_found(tmp_path):
    for share in (0.0, 0.3, 0.5, 0.7, 1.0):
        r = SC.read_turn(X, KEY, write(tmp_path / str(share), share), REC)
        assert r["counts"] and not r["left_out"], r
        assert abs(r["fit"]["share"] - share) < 1e-6 and abs(r["fit"]["push_share"] - (1 - share)) < 1e-6 and r["fit"]["ss"] < 1e-10


def test_what_does_not_count(tmp_path):
    def turn(name, **k):
        return SC.read_turn(X, KEY, write(tmp_path / name, **k), REC)
    assert "did not repeat" in turn("a", identical=False)["why"] and "did not repeat" in turn("b", own=T * 1.0001)["why"]
    assert "program error" in turn("c", twist={"zero": 1.1 * T})["why"] and SC.read_turn(X, KEY, tmp_path / "none", REC)["why"] == "not run"
    for name, k, copy, why in [("d", {"crash": ("half",)}, "half", "crashed"), ("e", {"moving": ("mirror",)}, "mirror", "still moving"), ("f", {"crooked": {"minus_half": 0.0}}, "minus_half", "did not stay"),
                               ("g", {"force": {"half": 5.0}}, "half", "lost its grip")]:
        r = turn(name, **k)
        assert r["counts"] and why in r["left_out"][copy] and abs(r["fit"]["share"] - 1) < 1e-6, (name, r)
    assert not turn("h", crash=("c5_sq",))["counts"] and not turn("i", crash=("half", "mirror"))["counts"] and not turn("j", pen=1.4)["counts"]
    assert abs(r["shifted_mm"]["c5_sq"] - 0.3) < 1e-9
    r = turn("l", crash=("zero",))
    assert r["counts"] and "missing" in r["note"]
    r = turn("k", moving=("control", "mirror"))                       # the control moves as well: not the edit's doing
    assert not r["left_out"]


def made_up(shares, sigma=0.0, seed=1, push=0.0):
    rng, fits = np.random.default_rng(seed), []
    for s in shares:
        t = rng.normal(size=3)
        t *= 1.5 / np.linalg.norm(t)
        side = np.cross(t, rng.normal(size=3))
        side *= push * 1.5 / np.linalg.norm(side)
        fits.append(Rule.fit(t, {n: (1 - s) * t + side + x * s * t + sigma * rng.normal(size=3) for n, x in Rule.DOSE.items()}))
    return fits


def test_letters_by_what_the_share_would_do_to_the_scored_risk():
    for share, letter in [(-0.1, "B"), (0.0, "B"), (0.05, "B"), (0.125, "C"), (0.2, "A"), (0.3, "A"), (0.5, "A"), (1.0, "A")]:
        r = Rule.together(made_up([share] * 4, 0.01))
        assert r["reading"] == letter and abs(r["share"] - share) < 0.02, r
    assert Rule.together(made_up([0.1] * 4, 0.05))["reading"] == "C" and Rule.together(made_up([0.0] * 4, 0.4))["range_95"][1] > 0.10


def test_share_and_straight_copy_disagree():
    """Review f2a0d70d, N2: the twist follows the SIZE of the crookedness. The line finds no share, but the straight cube does not twist: never "no reason for P"."""
    def by_size(m, sigma=0.02):
        rng, fits = np.random.default_rng(3), []
        for _ in range(4):
            t = rng.normal(size=3)
            t *= 1.5 / np.linalg.norm(t)
            fits.append(Rule.fit(t, {n: ((1 - m) + abs(x) * m) * t + sigma * rng.normal(size=3) for n, x in Rule.DOSE.items()}))
        return Rule.together(fits)
    r = by_size(1.0)
    assert r["share"] < -0.3 and r["fall_of_the_straight_copies"] > 0.95 and r["reading"] == "C" and "disagree" in r["in_words"]
    assert "disagree" in by_size(0.3)["in_words"]
    r = Rule.together(made_up([1.0] * 4, 0.01, push=1.0))               # the other way round: the crooked part goes, but as much twist stays in another direction
    assert r["reading"] == "C" and "disagree" in r["in_words"]


def test_risk_against_the_review_and_the_records():
    for share, ray, wei in [(0, 38, 58), (0.10, 26, 46), (0.15, 21, 40), (0.20, 16, 34), (0.30, 9, 23), (0.50, 2, 7), (0.70, 2, 3)]:
        r = Rule.risk(share)
        assert abs(100 * r["Rayleigh"] - ray) <= 0.6 and abs(100 * r["Weibull"] - wei) <= 0.6, (share, r)
    c = json.loads((HERE / "results/choose_turns_v3_2026-12-24.json").read_bytes())["constants"]
    assert c == {"TURNS": Rule.TURNS, "MEAN_SQUARE": Rule.MEAN_SQUARE, "WEIBULL": {k: list(v) for k, v in Rule.WEIBULL.items()}}


def test_range_holds_the_truth_and_edited_copies_only():
    hit = sum(r["range_95"][0] <= 0.5 <= r["range_95"][1] for r in (Rule.together(made_up([0.5] * 4, 0.3, seed=i)) for i in range(400)))
    assert 0.92 * 400 <= hit <= 0.98 * 400
    t = np.array([1.5, 0, 0])
    f = Rule.fit(t, {n: np.array([0.4 + 0.5 * x, 0, 0]) for n, x in Rule.DOSE.items()})       # the recorded turn has 0.6 more than push and crooked part explain
    assert abs(f["share"] - 1 / 3) < 1e-9 and abs(f["left_over"] - 0.4) < 1e-9


def test_only_half_turns_give_the_reading():
    def rows(half, quarter, out=()):
        fits = dict(zip((*SC.HALF, SC.QUARTER), made_up([*half, quarter], 0.01)))
        return {k: {"counts": k not in out, "why": "x", "fit": f} for k, f in fits.items()}
    r = SC.reading(rows([0.0] * 4, 1.0))
    assert r["reading"] == "B" and r["quarter_turn_beside"]["reading"] == "A"
    assert SC.reading(rows([0.9] * 4, 0.0))["reading"] == "A" and SC.reading(rows([0.9] * 4, 0.0, out=SC.HALF[:1]))["turns"] == 3
    assert SC.reading(rows([0.9] * 4, 0.9, out=SC.HALF[:2]))["reading"].startswith("none: only 2")
    r = rows([0.9] * 4, 0.9, out=("s28160_t8",))
    r["s28160_t8"]["why"] = "not run"
    assert SC.reading(r)["waiting"] == ["s28160_t8"]


def test_outcome_of_a_job(tmp_path):
    ok, bad = {"trace_identical": True, "signals_identical": True}, {"trace_identical": False, "signals_identical": True}
    (tmp_path / "control").mkdir()
    assert SC.outcome(2, tmp_path) == 2
    for same, children, rc in [(ok, {"mirror": 1}, 0), (ok, {"mirror": -9}, 4), (bad, {}, 1)]:
        (tmp_path / "control" / "summary.json").write_text(json.dumps({"exception": None, "prefix_bit_identity": same, "bit_identity": same, "modules": {"differs": []}, "children_exit": children}))
        assert SC.outcome(1, tmp_path) == rc


# ---- saving, with the object types that the PR2 program really gives ---------------------------------------------------------------------------------------
PR2 = X.PR2_RESULTS / "PR2"


def test_plain_knows_every_type_and_keeps_every_number():
    class Odd:
        def __repr__(self):
            raise RuntimeError("no text")
    obs = SC.real_observation()
    assert type(obs).__name__ == "Observation" and obs.valid and obs.cube.positions.shape == (26, 3) and obs.state is not None
    with pytest.raises(TypeError):                                      # the failure of 2026-12-24
        json.dumps({"move": {"obs": obs}}, default=float)
    ring = []
    ring.append(ring)
    big = np.arange(SC.LONG + 1.0)
    x = {"obs": obs, "no obs": type(obs)(False, None, None, 0.3, 20.0, ["position error"]), "none": None, "f": np.float64(0.1), "f32": np.float32(0.5), "i": np.int64(7), "b": np.bool_(True), "nan": float("nan"),
         "a": np.arange(6).reshape(2, 3), "big": big, "objects": np.array([None, obs], dtype=object), "set": {3, 1}, "tuple": (1, np.int8(2)), np.int64(5): "a number as key", (1, 2): "a tuple as key", None: 1,
         "path": Path("/x"), "bytes": b"ab", "type": int, "function": len, "odd": Odd(), "ring": ring, "date": np.datetime64("2026-12-24"), "complex": 1j}
    y = json.loads(SC.dumps(x, indent=1, default=float))
    assert y["obs"]["type"] == "Observation" and y["obs"]["max_angle_error_deg"] == obs.max_angle_error_deg and y["obs"]["cube"]["positions"] == obs.cube.positions.tolist() and y["obs"]["state"]["cp"] == list(range(8))
    assert y["no obs"]["cube"] is None and (y["f"], y["i"], y["b"], y["a"]) == (0.1, 7, True, [[0, 1, 2], [3, 4, 5]]) and y["nan"] != y["nan"] and y["big"]["array"] == [SC.LONG + 1] and y["5"] == "a number as key"
    assert y["ring"] == ["<seen above>"] and y["odd"] == {"type": "Odd"} and y["set"] == [1, 3] and y["objects"][1]["type"] == "Observation"
    rng = np.random.default_rng(1)
    v = {"a": rng.normal(size=500).tolist(), "b": [np.float64(z) for z in rng.normal(size=500)]}
    assert SC.dumps(v, indent=1) == json.dumps(v, indent=1, default=float)            # what D51 could save looks the same to the last letter


def test_every_turn_of_pr2_can_be_saved_with_its_observation():
    n = 0
    for f in sorted(PR2.glob("s*.json")):
        for log in json.loads(f.read_bytes())["turn_logs"].values():
            move = {**log["move"], "obs": SC.real_observation()}
            back = json.loads(SC.dumps({"moves_after_fork": [{"t_end": np.float64(1.0), "move": move}]}, indent=1, default=float))["moves_after_fork"][0]["move"]
            assert {k: v for k, v in back.items() if k != "obs"} == {k: v for k, v in log["move"].items()} and back["obs"]["valid"] is True
            n += 1
    assert n > 40


@pytest.mark.parametrize("key", [k for k in SC.TURNS if k != "x4"])
def test_the_rehearsal_passes_and_would_have_found_the_failure(tmp_path, key, monkeypatch):
    assert SC.rehearse(X, key, tmp_path / "a") == [] and not (tmp_path / "a").exists() and X.State.role == "parent" and X.State.moves == []
    monkeypatch.setattr(X, "json", json)                                # D51's own way
    got = SC.rehearse(X, key, tmp_path / "b")
    assert len(got) == 1 and "not 'Observation'" in got[0] and not (tmp_path / "b").exists(), got          # word for word the error of the first start


class Stop(BaseException):
    pass


@pytest.fixture
def d51(tmp_path, monkeypatch):
    """D51's whole ``run`` with real ``os.fork``, real saving and real object types; only simulator, D41 and the tour are stand-ins. ``start(key, bad)``: ``bad[role]`` is called in that role before saving."""
    home = tmp_path / "d51"
    (home / "out").mkdir(parents=True)
    (home / "py_blobs_2276c24.tsv").write_text("")
    repo = tmp_path / "repo"
    (repo / "experiments/E9_scored_g4").mkdir(parents=True)
    (repo / "experiments/E9_scored_g4/run.py").write_text("SeqTourExecutor = None\n")
    (repo / "plan.json").write_text("{}")
    monkeypatch.setattr(X, "HERE", home)
    monkeypatch.setattr(X.State, "children", SC.Children(X, lambda: home / "out" / X.FOLDER[X.State.variant_set]))
    for k, v in {"role": "parent", "forked": False, "fork_t": None, "prefix": None, "edit": None, "moves": []}.items():
        monkeypatch.setattr(X.State, k, v)

    def start(key, bad=None):
        bad = bad or {}
        tid, turn = SC.TURNS[key][:2]
        rec = json.loads((PR2 / f"{tid}.json").read_bytes())
        X.set_target(key)
        pe = rec["phase_end_core_pose"]
        keep = {k: getattr(X.State, k) for k in ("variant_set", "forked", "fork_t", "prefix", "moves")}
        R, _, _ = SC.stand_in(X, key, rec["turn_logs"][turn]["move"], pe[X.FORK_PHASE]["t"], pe[X.STOP_PHASE_END]["t"])
        full, move = R.AUD, X.State.moves[0]["move"]
        for k, v in keep.items():
            setattr(X.State, k, v)

        class Audit:
            def __init__(self, *_a):
                self.__dict__.update(vars(full))
                self.h.phase = X.FORK_PHASE
                self.arm.d = SimpleNamespace(time=np.float64(pe[X.FORK_PHASE]["t"] - 2.2))

            def before(self, arm):
                pass

        class TwoArm:
            d = SimpleNamespace(time=np.float64(pe[X.STOP_PHASE_END]["t"]))

            def move(self, mv):
                return dict(move)
        st = SimpleNamespace(HO=SimpleNamespace(PHASES=["H0"]), TA=SimpleNamespace(TwoArm=TwoArm))

        class EX:
            reset_phase = teardown = staticmethod(lambda: None)
            _mod = staticmethod(lambda: st)

            @staticmethod
            def run_tour(trial, _):
                R.Audit.before(R.AUD, R.AUD.arm)                          # D51 forks here
                TwoArm().move("F2")
                bad.get(X.State.role, lambda: None)()
                raise Stop("end of phase")
        import hashlib
        rec_dir = tmp_path / "records"
        rec_dir.mkdir(exist_ok=True)
        (rec_dir / f"{tid}.json").write_text(json.dumps({"plan_sha256": hashlib.sha256(b"{}").hexdigest()}))
        (tmp_path / "trials.json").write_text(json.dumps({"trials": [{**{k: None for k in ("exp", "seed", "hold", "sequence", "fault", "fault_op", "draw_seed", "r")}, "tid": tid, "plan": "plan.json", "scored": False}]}))
        R.__dict__.update(Audit=Audit, StopReplay=Stop, REPO=repo, TRIALS=tmp_path / "trials.json", REC_DIR=rec_dir, mem_available_gb=lambda: 9.0, sha256=lambda p: hashlib.sha256(p.read_bytes()).hexdigest(),
                          install_hooks=lambda st: {"TwoArm.ctrl_step": "x"}, artifact_check=lambda plan: {"artifacts_differ": []})
        (repo / "experiments/E9_scored_g4/run.py").write_text("import sys\nSeqTourExecutor = sys.modules['d62_test_ex'].EX\n")
        monkeypatch.setitem(sys.modules, "d62_test_ex", SimpleNamespace(EX=EX))
        monkeypatch.setattr(X, "load_d41", lambda *a: R)
        monkeypatch.setattr(X, "preflight", lambda *a: [])
        monkeypatch.setattr(X, "apply_edit", lambda v, arm, R: {"variant": v, "t": np.float64(1.0), "max_cubie_robot_penetration_after_mm": np.float64(0.4)})
        pid = os.fork()                                                 # the whole job in a process of its own, as in reality
        if pid == 0:
            rc = 99
            try:
                rc = SC.outcome(X.run(SimpleNamespace(variant=key, code=str(repo), records=str(rec_dir), manifest="m", out=str(home / "out"), min_free_gb=5.0)), home / "out" / SC.TURNS[key][2])
            except BaseException:  # noqa: BLE001
                import traceback
                traceback.print_exc()
            finally:
                sys.stdout.flush()
                os._exit(rc)
        return os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]), home / "out" / SC.TURNS[key][2]
    return start


@pytest.mark.parametrize("key", ["s28156_t2", "s28156_t4"])
def test_a_whole_job_with_real_forks_is_saved_and_complete(d51, key):
    rc, out = d51(key)
    assert rc == 0 and sorted(p.name for p in out.iterdir()) == sorted([*SC.TURNS[key][3], "control"])
    assert SC.complete(X, key, out) == [], SC.complete(X, key, out)
    S = json.loads((out / "control/summary.json").read_text())
    assert S["children_exit"] == dict.fromkeys(SC.TURNS[key][3], 0) and S["moves_after_fork"][0]["move"]["obs"]["type"] == "Observation"


def test_a_copy_that_cannot_be_saved_ends_the_job_before_the_next_copy(d51):
    def full_disk():
        def no(*_a, **_k):
            raise OSError(28, "No space left on device")
        X.np = SimpleNamespace(**{**vars(np), "savez_compressed": no})
    rc, out = d51("s28156_t2", {"half": full_disk})
    assert rc == SC.NOT_SAVED and sorted(p.name for p in out.iterdir()) == ["c5_sq", "half"]          # neither minus_half nor mirror nor the unchanged turn were simulated
    rc, out = d51("s28156_t4", {"control": full_disk})
    assert rc == SC.NOT_SAVED


def test_a_copy_whose_simulation_crashes_costs_only_that_copy(d51):
    def crash():
        raise ValueError("the simulator stopped")
    rc, out = d51("s28156_t2", {"mirror": crash})
    assert rc == 0 and SC.complete(X, "s28156_t2", out) == [] and "ValueError" in json.loads((out / "mirror/summary.json").read_text())["exception"]


def test_the_check_of_the_files_finds_each_gap_and_prints_no_value(d51, capfd):
    _, out = d51("s28156_t2")
    capfd.readouterr()
    whole = {p: p.read_bytes() for p in out.glob("*/*")}
    for name in ("summary.json", "rows.npz", "grip.npz"):
        p = out / "half" / name
        for damage in (lambda p: p.unlink(), lambda p: p.write_bytes(whole[p][: len(whole[p]) // 2])):
            damage(p)
            got = SC.complete(X, "s28156_t2", out)
            assert got and all(x.startswith("half: ") for x in got) and not any(c.isdigit() for x in got for c in x.replace("s28156_t2", "")), got
            p.write_bytes(whole[p])
    p = out / "control/summary.json"
    S = json.loads(p.read_text())
    S["moves_after_fork"] = []
    p.write_text(json.dumps(S))
    assert SC.complete(X, "s28156_t2", out) == ["control: the turn's own result"]
    p.write_bytes(whole[p])
    assert SC.complete(X, "s28156_t2", out) == [] and capfd.readouterr().out == ""


def test_the_reading_at_the_end_can_be_written(tmp_path, monkeypatch, capsys):
    one = {k: SC.read_turn(X, KEY, write(tmp_path / k, share, push=np.random.default_rng(i).normal(size=3) * 0.005), REC) for i, (k, share) in enumerate(zip((*SC.HALF, SC.QUARTER), (0.5, 0.4, 0.6, 0.5, 0.9)))}
    monkeypatch.setattr(SC, "load_x", lambda: X)
    monkeypatch.setattr(SC, "read_turn", lambda X, k: one[k])
    assert SC.analyse() == 0
    out = json.loads(capsys.readouterr().out)
    assert set(out["turns"]) == {*SC.HALF, SC.QUARTER} and out["half_turns_together"]["turns"] == 4 and out["half_turns_together"]["reading"] in "ABC"


def test_what_an_interrupted_try_left_is_renamed_and_not_read(tmp_path):
    f = tmp_path / "D62_x"
    assert SC.aside(f) is None
    (f / "half").mkdir(parents=True)
    (f / "half/rows.npz").write_bytes(b"not looked at")
    new = SC.aside(f)
    assert not f.exists() and new.name.startswith("D62_x__interrupted_") and (new / "half/rows.npz").read_bytes() == b"not looked at"


# ---- the launcher, with a made-up /proc and a stand-in for Python ------------------------------------------------------------------------------------
@pytest.fixture
def bench(tmp_path):
    fake = tmp_path / "python"
    fake.write_text(f'#!/bin/bash\necho "$*" >> {tmp_path}/calls\ncase "$*" in *run*--turn\\ ${{FAIL:-none}}*) exit ${{STUB_RC:-1}};; *check*--turn\\ ${{BAD:-none}}*) exit 1;; esac\nexit 0\n')
    fake.chmod(0o755)
    (tmp_path / "proc").mkdir()
    page = (HERE / "C5_X4_READINGS_BEFORE_RUN.md").read_text(encoding="utf-8")
    ROW = next(line for line in page.splitlines() if line.startswith("| P-NNN |"))
    good = ROW.replace("P-NNN", "P-901").replace("<user's words>", "made up").replace("<yyyy-mm-dd>", "2026-12-25")
    log = [good, ROW.replace("P-NNN", "P-902"), good.replace("P-901", "P-903").replace("made up", "this is not approved"), good.replace("P-901", "P-904").replace("APPROVED (USER", "REJECTED (USER"),
           good.replace("P-901", "P-905").replace("USER DECISION 2026-12-25", "USER STANDING APPROVAL, P-214"), good.replace("P-901", "P-906").replace("traight-cube test", "traight cube test"),
           good.replace("P-901", "P-907"), good.replace("P-901", "P-907"), "| P-900 | **C5 and X4 may run** | **APPROVED (USER DECISION 2026-12-25)** |"]
    (tmp_path / "log.md").write_text("\n".join(log) + "\n", encoding="utf-8")

    def process(pid, cmd, cwd, maps=""):
        d = tmp_path / "proc" / str(pid)
        d.mkdir()
        (d / "cmdline").write_text(cmd.replace(" ", "\0"))
        (d / "maps").write_text(maps)
        (d / "status").write_text("PPid:\t1\n")
        (d / "cwd").symlink_to(cwd)

    def start(*args, mb=9000, **env):
        r = subprocess.run(["bash", str(HERE / "run_straight_cube_tests.sh"), *args], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60,
                           env={**os.environ, "SC_PY": str(fake), "SC_LOGS": str(tmp_path / "logs"), "SC_PROC": str(tmp_path / "proc"), "SC_DECISIONS": str(tmp_path / "log.md"), "SC_FREE": f"echo Mem: 1 1 1 1 1 {mb}", **env})
        calls = (tmp_path / "calls").read_text().splitlines() if (tmp_path / "calls").exists() else []
        (tmp_path / "calls").unlink(missing_ok=True)
        return SimpleNamespace(rc=r.returncode, out=r.stdout + r.stderr, runs=[c.split("--turn ")[1] for c in calls if " run " in c], calls=calls)
    return SimpleNamespace(process=process, start=start)


GO = ("--straight", "--approval", "P-901")
ORDER = ["s28156_t2", "s28156_t4", "s28160_t8", "s28154_t4", "s28154_t6"]          # the quarter turn first, as a trial of the whole way


def test_launcher_needs_the_right_row(bench):
    assert bench.start().rc == 2 and bench.start("--with-c5").rc == 2
    for wrong in (["--straight"], ["--straight", "--approval"], ["--straight", "--approval", "P-900"], ["--straight", "--approval", "P-90"], ["--straight", "--approval", "yes"],
                  *(["--straight", "--approval", f"P-{n}"] for n in range(902, 909))):
        r = bench.start(*wrong)
        assert r.rc == 2 and r.calls == [], (wrong, r.out)
    assert "found" in bench.start("--dry-run", *GO).out and "NOT CHECKED" in bench.start("--dry-run").out


def test_launcher_order_and_resume(bench):
    r = bench.start(*GO, FAIL="s28154_t4")
    assert r.rc == 1 and r.runs == ORDER[:4], r.out
    assert [c.split("--turn ")[1] for c in r.calls if " check " in c] == ORDER[:3] and not any(c.endswith("analyse") for c in r.calls)      # each finished turn is checked, nothing is read before the end
    r = bench.start(*GO, "--x4")
    assert r.rc == 0 and r.runs == [*ORDER[3:], "x4"] and r.calls[-1].endswith("analyse") and sum(c.endswith("analyse") for c in r.calls) == 1, r.out


def test_a_copy_that_cannot_be_saved_or_read_stops_the_launcher(bench, tmp_path):
    r = bench.start(*GO, FAIL="s28156_t2", STUB_RC="7")
    assert r.rc == 7 and r.runs == ORDER[:1] and "could not be saved" in r.out and not (tmp_path / "logs/s28156_t2.ok").exists(), r.out
    r = bench.start(*GO, BAD="s28156_t2")
    assert r.rc == 7 and r.runs == ORDER[:1] and "not complete" in r.out and not (tmp_path / "logs/s28156_t2.ok").exists(), r.out
    logs = sorted(p.name for p in (tmp_path / "logs").iterdir() if p.name.startswith("s28156_t2"))
    assert len(logs) == 2 and logs[1].startswith("s28156_t2.log__interrupted_") and "moved aside unread" in r.out      # the first log was kept, under another name
    assert bench.start(*GO).rc == 0


def test_a_row_for_one_run_is_not_taken_twice(bench):
    """The real decision log: P-231 is accepted as it stands, P-219 no more."""
    real = "/mnt/c/dev/Rubiknetic/docs/DECISION_LOG.md"
    if not Path(real).is_file() or "| P-231 |" not in Path(real).read_text(encoding="utf-8"):
        pytest.skip("the main tree's log is not here")
    r = bench.start("--straight", "--approval", "P-231", SC_DECISIONS=real)
    assert r.rc == 0 and "approval row P-231: found" in r.out and r.runs == ORDER, r.out
    r = bench.start("--straight", "--approval", "P-219", SC_DECISIONS=real)
    assert r.rc == 2 and "was for one run" in r.out and r.calls == [], r.out


def test_a_killed_copy_gets_one_more_try_and_blocks_nothing(bench):
    r = bench.start(*GO, FAIL="s28160_t8", STUB_RC="4")
    assert r.rc == 4 and r.runs == ORDER and "ONE MORE TRY" in r.out and not any(c.endswith("analyse") for c in r.calls), r.out
    r = bench.start(*GO, FAIL="s28160_t8", STUB_RC="4")
    assert r.rc == 0 and r.runs == ["s28160_t8"] and "ONE MORE TRY" not in r.out, r.out
    assert bench.start(*GO).runs == []


def test_launcher_refuses_our_runs_only(bench):
    bench.process(50, "/home/u/projects/other/.venv/bin/python scripts/train.py", "/tmp", "libmujoco.so")
    bench.process(49, "/home/u/.venvs/rubiknetic/bin/python -B -m pytest test_x.py", "/tmp")            # a unit test without MuJoCo does not block
    r = bench.start("--dry-run")
    assert r.rc == 0 and "other project, ignored" in r.out and "READY" in r.out and r.runs == [], r.out
    assert bench.start(*GO, mb=4000).rc == 2
    bench.process(51, "/home/u/.venvs/rubiknetic/bin/python run.py", "/tmp")
    r = bench.start(*GO)
    assert r.rc == 2 and "OURS 51" in r.out and r.runs == [], r.out


@pytest.mark.parametrize("cmd, maps", [("python -c x", "libmujoco.so"), ("bash tools/after_pilot_queue.sh", ""), ("python -B x_t18_variants.py run", "")])
def test_launcher_knows_every_kind_of_run(bench, tmp_path, cmd, maps):
    cwd = tmp_path / "Rubiknetic_wt"
    cwd.mkdir()
    bench.process(60, cmd, cwd, maps)
    r = bench.start(*GO)
    assert r.rc == 2 and "OURS 60" in r.out
