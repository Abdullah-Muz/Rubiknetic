"""Tests for tools/verify_g3.py (read-only, independent re-check of the G3 closure numbers).

Small fixtures for the pure functions (McNemar, Wilson, the P-155 rule, fail-reason parsing and re-derivation, record
classification, pairing), then the whole tool on a temporary copy of the committed inputs (about 10 MB): unchanged it
passes, a tampered record or document fails, missing inputs give exit 2, and the read-only git check sees an
uncommitted or untracked input. One run on the committed records themselves (about 1-10 s, under 50 MB). No
simulation, no MuJoCo import.
"""
from __future__ import annotations

import importlib.util
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
TOOLS = REPO / "tools"


def _load(name: str):
    if name in sys.modules:
        return sys.modules[name]
    if str(TOOLS) not in sys.path:
        sys.path.insert(0, str(TOOLS))
    spec = importlib.util.spec_from_file_location(name, TOOLS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def g3():
    _load("verify_g1")
    return _load("verify_g3")


def _have_records() -> bool:
    return (REPO / "experiments" / "G3_env" / "train" / "pilot2" / "eval_final" / "ep_50000.json").is_file()


# ---- pure functions ------------------------------------------------------------------------------------------------
def test_mcnemar_exact(g3):
    assert g3.mcnemar_exact(0, 0) == 1.0
    assert g3.mcnemar_exact(0, 2) == 0.5
    assert g3.mcnemar_exact(0, 12) == 2 / 2 ** 12
    assert g3.mcnemar_exact(0, 17) == 2 / 2 ** 17
    assert math.isclose(g3.mcnemar_exact(1, 12), 2 * 14 / 2 ** 13)
    assert g3.mcnemar_exact(5, 5) == 1.0 and g3.mcnemar_exact(3, 0) == g3.mcnemar_exact(0, 3)
    assert [g3.sig2(g3.mcnemar_exact(0, c)) for c in (6, 11, 13)] == [0.031, 9.8e-4, 2.4e-4]


def test_wilson(g3):
    assert tuple(round(x, 1) for x in g3.wilson(24, 33)) == (55.8, 84.9)
    assert tuple(round(x, 1) for x in g3.wilson(22, 33)) == (49.6, 80.2)
    lo, hi = g3.wilson(0, 10)
    assert lo == pytest.approx(0.0, abs=1e-9) and 0 < hi < 50
    assert g3.wilson(0, 0) == (0.0, 100.0)


@pytest.mark.parametrize("passes,fixed,broken,want", [
    (24, 2, 2, "Go"), (33, 5, 0, "Go"),
    (24, 2, 3, "One more try"),          # broken > fixed: not Go, but >= 21 and >= 1 fixed
    (23, 3, 0, "One more try"), (21, 1, 9, "One more try"),
    (20, 1, 0, "Stop"), (33, 0, 0, "Stop"), (22, 0, 2, "Stop"), (7, 0, 17, "Stop"),
])
def test_p155_rule(g3, passes, fixed, broken, want):
    assert g3.p155_verdict(passes, fixed, broken) == want


def test_parse_reasons(g3):
    p = g3.parse_reasons(["move 1 U: ok_drift, ok_core_rot", "move 3 U2: guard stop, core slip 1.20 mm",
                          "total core rotation 2.05 deg", "final state does not match the oracle", "2/3 moves recorded"])
    assert p["moves"] == {1: ["ok_drift", "ok_core_rot"], 3: ["guard stop", "core slip 1.20 mm"]}
    assert p["trial"] == {"total core rotation": 2.05, "oracle": True}
    assert p["other"] == ["2/3 moves recorded"] and p["bad_numbers"] == []
    bad = g3.parse_reasons(["total core rotation 1.95 deg", "move 1 U: core slip 0.90 mm",
                            "a cubie is misaligned by 4.00 deg at the end"])
    assert len(bad["bad_numbers"]) == 3                       # each is within its G2 limit, so it cannot be a failure


def test_read_g2_limits(g3):
    text = "TOTAL_SLIP_MM, TOTAL_ROT_DEG = 2.0, 2.0 # x\nMOVE_SLIP_MM = 1.0   # y\nRESIDUAL_END_MAX_DEG = 4.0\n"
    assert g3.read_g2_limits(text) == g3.G2_LIMITS
    assert g3.read_g2_limits(text.replace("4.0", "5.0"))["RESIDUAL_END_MAX_DEG"] == 5.0
    trials = REPO / g3.G2_TRIALS
    if trials.is_file():
        assert g3.read_g2_limits(trials.read_text(encoding="utf-8")) == g3.G2_LIMITS


# ---- record fixtures -----------------------------------------------------------------------------------------------
OK_FLAGS = ("ok_causal", "ok_oracle", "ok_turn_error", "ok_drift", "ok_core_rot")


def _pm(move, core_rot_ok=True, slip=0.2, jam=None):
    d = {"move": move, "core_slip_mm": slip, "jam_stop": jam, **{k: True for k in OK_FLAGS}}
    d["ok_core_rot"] = core_rot_ok
    d["ok_all"] = all(d[k] for k in OK_FLAGS)
    return d


def _hook(pm):
    h = {k: v for k, v in pm.items() if k.startswith("ok_")}
    h.update(move=pm["move"], guard_stop=pm["jam_stop"] is not None, core_slip_mm=pm["core_slip_mm"])
    h["g2_move_ok"] = h["ok_all"] and not h["guard_stop"] and pm["core_slip_mm"] <= 1.0
    return h


def _rec(seed=50000, moves="U U' U2", pms=None, rot_total=1.0, g2_pass=None, reasons=None, policy=True):
    pms = pms if pms is not None else [_pm(m) for m in moves.split()]
    if reasons is None:
        reasons = [f"move {i} {pm['move']}: ok_core_rot" for i, pm in enumerate(pms, 1) if not pm["ok_core_rot"]]
        if rot_total > 2.0:
            reasons.append(f"total core rotation {rot_total:.2f} deg")
    rec = {"seed": seed, "rewards": [0.1, -0.2], "actions": [[0.0] * 6] * 2, "terminated": True, "truncated": False,
           "episode_spec": {"seed": seed, "moves": moves}, "g2_per_move": pms, "move_flags": [_hook(p) for p in pms],
           "g2_trial": {"core_slip_total_mm": 0.5, "core_rot_total_deg": rot_total, "residual_end_deg": [0.5, 1.0]},
           "info": {"seed": seed, "moves": moves, "g2_pass": (not reasons) if g2_pass is None else g2_pass,
                    "fail_reasons": reasons, "final_matches_oracle": True}}
    if policy:
        rec["model"] = "/x/g3pilot2_sac/final_model.zip"
    else:
        rec["policy"] = "zero"
    return rec


SUFFIX = "g3pilot2_sac/final_model.zip"


def test_check_record_pass_fail_and_rederivation(g3):
    r = g3.check_record(_rec(), 50000, "a", SUFFIX)
    assert r["status"] == "scored" and r["problems"] == [] and r["pass_rule"] is True and r["rederived"]
    f = g3.check_record(_rec(pms=[_pm("U"), _pm("U'", core_rot_ok=False), _pm("U2")], rot_total=2.4), 50000, "a",
                        SUFFIX)
    assert f["problems"] == [] and f["pass_rule"] is False and f["move_flags"] == {"ok_core_rot"}


def test_check_record_catches_tampering(g3):
    pms = [_pm("U"), _pm("U'", core_rot_ok=False), _pm("U2")]
    # recorded pass although a move's flag fails
    r = g3.check_record(_rec(pms=pms, g2_pass=True, reasons=[]), 50000, "a", SUFFIX)
    assert any("recorded pass but the per-move" in p for p in r["problems"])
    # recorded reasons name another move
    r = g3.check_record(_rec(pms=pms, reasons=["move 1 U: ok_core_rot"]), 50000, "a", SUFFIX)
    assert any(p.startswith("per-move fail reasons") for p in r["problems"])
    # trial total above the limit but no reason recorded
    r = g3.check_record(_rec(rot_total=2.5, reasons=[]), 50000, "a", SUFFIX)
    assert any(p.startswith("trial fail reasons") for p in r["problems"])
    # g2_pass inconsistent with fail_reasons
    r = g3.check_record(_rec(pms=pms, g2_pass=True), 50000, "a", SUFFIX)
    assert any("fail reason(s)" in p for p in r["problems"])
    # hook flags differ from G2's
    rec = _rec()
    rec["move_flags"][0]["ok_drift"] = False
    r = g3.check_record(rec, 50000, "a", SUFFIX)
    assert any("hook flags differ" in p for p in r["problems"])
    # per-move slip above 1 mm must appear as a reason
    r = g3.check_record(_rec(pms=[_pm("U", slip=1.3), _pm("U'"), _pm("U2")], reasons=[]), 50000, "a", SUFFIX)
    assert any(p.startswith("per-move fail reasons") for p in r["problems"])
    # wrong seed, wrong model
    assert g3.check_record(_rec(seed=50001), 50000, "a", SUFFIX)["problems"]
    assert any("model" in p for p in g3.check_record(_rec(), 50000, "a", "other/final_model.zip")["problems"])


def test_check_record_void_and_p156_failures(g3):
    v = g3.check_record({"seed": 50004, "void_start": "50004: cube 3.03 mm from nominal at t0", "model": "/x/" + SUFFIX,
                         "episode_spec": {"seed": 50004}}, 50004, "a", SUFFIX)
    assert v["status"] == "void" and v["problems"] == []
    both = _rec()
    both["void_start"] = "x"
    assert g3.check_record(both, 50000, "a", SUFFIX)["status"] == "bad"
    for mutate, note in ((lambda r: r.update(truncated=True), "truncated"),
                         (lambda r: r["info"].update(void="flag_mismatch"), "void in episode"),
                         (lambda r: r.update(harness_flag_mismatch=[1]), "harness flag mismatch"),
                         (lambda r: r["rewards"].append(float("nan")), "non-finite"),
                         (lambda r: r["actions"].append([float("inf")] + [0.0] * 5), "non-finite")):
        rec = _rec()
        mutate(rec)
        r = g3.check_record(rec, 50000, "a", SUFFIX)
        assert r["recorded_pass"] is True and r["pass_rule"] is False, note       # P-156 (4): counts as a failure
        assert any(note in n for n in r["notes"])


def test_b0_record_without_per_move_flags(g3):
    rec = _rec(policy=False)
    for k in ("g2_per_move", "move_flags", "g2_trial", "actions"):
        rec.pop(k)
    rec["info"].update(g2_pass=False, fail_reasons=["total core rotation 2.09 deg"])
    r = g3.check_record(rec, 50000, g3.B0, None)
    assert r["problems"] == [] and not r["rederived"] and r["trial_only"] and r["pass_rule"] is False
    rec["policy"] = "sac"
    assert g3.check_record(rec, 50000, g3.B0, None)["problems"]


def test_pair_counts(g3):
    def st(p):
        return {"status": "scored", "pass_rule": p} if p is not None else {"status": "void", "pass_rule": None}
    b0 = {1: st(True), 2: st(True), 3: st(False), 4: st(False), 5: st(None), 6: st(True)}
    arm = {1: st(True), 2: st(False), 3: st(True), 4: st(False), 5: st(None), 6: st(False)}
    pr = g3.pair(b0, arm)
    assert (pr["pairs"], pr["a"], pr["b"], pr["c"], pr["d"]) == (5, 1, 1, 2, 1)
    assert pr["b_seeds"] == [3] and pr["c_seeds"] == [2, 6] and pr["p"] == 1.0


# ---- whole tool on copies of the committed inputs -------------------------------------------------------------------
@pytest.fixture(scope="module")
def inputs_copy(g3, tmp_path_factory):
    if not _have_records():
        pytest.skip("G3 records not present")
    root = tmp_path_factory.mktemp("g3copy")
    for p in g3.input_paths():
        (root / p).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / p, root / p)
    return root


def _run(args, cwd=REPO):
    return subprocess.run([sys.executable, "-B", str(TOOLS / "verify_g3.py"), *args], capture_output=True, text=True,
                          timeout=600, cwd=cwd)


def test_missing_inputs_exit_2_and_no_write(g3, tmp_path, capsys):
    (tmp_path / "experiments").mkdir()
    before = g3.snapshot(tmp_path)
    r = _run(["--repo", str(tmp_path), "--skip-git-check"])
    assert r.returncode == 2 and "INPUTS MISSING" in r.stdout
    assert g3.snapshot(tmp_path) == before


def test_copy_passes_then_tampering_fails(g3, inputs_copy, tmp_path):
    work = tmp_path / "w"
    shutil.copytree(inputs_copy, work)
    r = _run(["--repo", str(work), "--skip-git-check"])
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-2000:]
    assert f"{len(g3.CLAIMS)} of {len(g3.CLAIMS)} documented numbers reproduced" in r.stdout
    assert "git check of the inputs: SKIPPED" in r.stdout and "G3 closure re-check: PASS" in r.stdout

    # a B0 pass turned into a failure (consistently): B0 23/33, pilot-2 final broken 1 -> documented numbers differ
    p = work / g3.G3_DIR / "b0_rate/results/ep_50007.json"
    rec = json.loads(p.read_text())
    assert rec["info"]["g2_pass"] is True
    rec["info"].update(g2_pass=False, fail_reasons=["total core rotation 2.50 deg"])
    p.write_text(json.dumps(rec))
    r = _run(["--repo", str(work), "--skip-git-check"])
    assert r.returncode == 1
    assert "[NO] B0 pass: recount 23, documented 24" in r.stdout
    assert "[NO] pilot2_final c: recount 1, documented 2" in r.stdout
    assert "G3 closure re-check: FAIL" in r.stdout


def test_inconsistent_pilot2_record_and_changed_document_fail(g3, inputs_copy, tmp_path):
    work = tmp_path / "w"
    shutil.copytree(inputs_copy, work)
    p = work / g3.G3_DIR / "train/pilot2/eval_final/ep_50001.json"     # a failure (move 1 ok_core_rot false)
    rec = json.loads(p.read_text())
    rec["info"].update(g2_pass=True, fail_reasons=[])
    p.write_text(json.dumps(rec))
    log = work / g3.DOC_LOG
    log.write_text(log.read_text(encoding="utf-8").replace(">= 21/33 AND >= 1 B0 failure fixed",
                                                           ">= 20/33 AND >= 1 B0 failure fixed"), encoding="utf-8")
    r = _run(["--repo", str(work), "--skip-git-check"])
    assert r.returncode == 1
    assert "50001: recorded pass but the per-move / trial flags fail" in r.stdout
    assert "document anchors: 21 of 22 quotes found" in r.stdout


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c",
                           "commit.gpgsign=false", "-c", "core.autocrlf=false", "-C", str(cwd), *args],
                          capture_output=True, text=True, check=True).stdout.strip()


@pytest.mark.skipif(shutil.which("git") is None, reason="git not installed")
def test_git_check_on_a_throwaway_repository(g3, inputs_copy, tmp_path):
    work = tmp_path / "w"
    shutil.copytree(inputs_copy, work)
    _git(work, "init", "-q")
    _git(work, "add", ".")
    _git(work, "commit", "-q", "-m", "records")
    res = g3.git_check(work)
    assert res["error"] is None and res["untracked_or_dirty"] == [] and res["not_tracked"] == []
    assert len(res["provenance"]) == len(g3.ARMS) and all(v for v in res["provenance"].values())
    index = work / ".git" / "index"
    st0 = index.stat()
    r = _run(["--repo", str(work)])
    assert r.returncode == 0 and "uncommitted or untracked 0" in r.stdout, r.stdout[-2000:]
    assert (st0.st_mtime_ns, st0.st_size) == (index.stat().st_mtime_ns, index.stat().st_size)

    f = work / g3.G3_DIR / "train/pilot2/eval_final/summary.json"
    f.write_text(f.read_text() + "\n")                                       # uncommitted change to an input
    _git(work, "rm", "-q", "--cached", (g3.G3_DIR / "b0_rate/results/ep_50000.json").as_posix())   # untracked input
    res = g3.git_check(work)
    assert any("eval_final/summary.json" in x for x in res["untracked_or_dirty"])
    assert (g3.G3_DIR / "b0_rate/results/ep_50000.json").as_posix() in res["not_tracked"]
    r = _run(["--repo", str(work)])
    assert r.returncode == 1 and "inputs differ from the committed records" in r.stdout

    assert g3.git_check(tmp_path)["error"]                                   # not a repository


# ---- the committed records themselves -------------------------------------------------------------------------------
@pytest.mark.skipif(not _have_records(), reason="G3 records not present")
def test_real_g3_recheck_writes_nothing(g3):
    g3dir = REPO / g3.G3_DIR
    before = g3.snapshot(g3dir)
    r = _run(["--skip-git-check"])                 # git may not work here (e.g. a Windows worktree read from WSL)
    assert g3.snapshot(g3dir) == before
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-2000:]
    assert f"{len(g3.CLAIMS)} of {len(g3.CLAIMS)} documented numbers reproduced" in r.stdout
    assert "P-155 verdict for the judged model (pilot2_final, P-156 (4)): Stop; documented (P-158): Stop -> " \
           "reproduced" in r.stdout
