"""D53 T-3: the S1 Part-2 compile launcher (s1p2_compile.sh) and its pins file (s1p2_preflight.py), DRY / FAKE mode
only: a throwaway git checkout (fake run.py, G4 freeze pin, decision log), copies of three S0 specs as stand-ins
(the real Part-2 specs do not exist: their scrambles stay unseen until the G-7 row), a /proc stand-in and a fake
compile command. No MuJoCo, no compile; the real path of the launcher has never run."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys

import pytest

import d53_common as C
import d53_testutil as U
import s1p2_preflight as PF
from rubiknetic.g6 import g4_freeze as G4F

LAUNCHER = C.HERE / "s1p2_compile.sh"
S0_SPECS = sorted((C.D49 / "s0_dryrun" / "specs").glob("spec_9380*.json"))[:3]

pytestmark = pytest.mark.skipif(not sys.platform.startswith("linux") or shutil.which("git") is None,
                                reason="the launcher needs bash, git and /proc (WSL)")

FAKE_COMPILE = r'''
import json, sys
from pathlib import Path
a = sys.argv[1:]
cfg = json.loads(Path(__file__).with_name("fake_compile.json").read_text())
with open(cfg["arglog"], "a") as fh:
    fh.write(json.dumps({"argv": a}) + "\n")
if "--dry-run" in a:
    if cfg.get("dry_fail"):
        print("[dry-run] PROBLEM seed 938001: not plannable")
        sys.exit(1)
    print("[dry-run] would compile 3 plans, 150 ops (fake)")
    sys.exit(0)
assert "--confirm-compile" in a
out = Path(a[a.index("--out") + 1])
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps({"compiled_ok": 3}))
print("COMPILED_OK 3 / 3 (fake)", flush=True)
sys.exit(int(cfg.get("rc", 0)))
'''


@pytest.fixture
def env(tmp_path):
    specs = tmp_path / "p2" / "specs"
    specs.mkdir(parents=True)
    for f in S0_SPECS:
        shutil.copyfile(f, specs / f.name)
    pins = tmp_path / "p2" / "pins.json"
    pins.write_text(json.dumps(PF.make_pins(sorted(specs.glob("*.json")), pins), indent=1))
    sha = C.sha256_file(pins)
    rows = (f"| P-960 | **G6: S1 Part-2 compile approved; pins {sha}** (test row) | **APPROVED (USER DECISION 2027-01-01)** |\n"
            f"| P-961 | **G6: S1 Part-2 compile approved** (no pins hash) | **APPROVED (USER DECISION 2027-01-01)** |\n"
            f"| P-962 | **G4: something, pins {sha}** | **APPROVED (USER DECISION 2027-01-01)** |\n")
    r = U.freeze_repo(tmp_path / "repo", rows)
    pin = G4F.make_pin(r["git"], r["freeze"], "P-900")
    U.write(r["root"], "experiments/D53_g6_s1_tools/G4_FREEZE_PIN.json", json.dumps(pin, indent=1))
    U.git(r["root"], "add", "-A")
    U.git(r["root"], "commit", "-q", "-m", "pin")
    proc = tmp_path / "proc"
    (proc / "4242").mkdir(parents=True)
    (proc / "4242" / "cmdline").write_bytes(b"python\0train_policy.py\0")
    fake = tmp_path / "fake_compile.py"
    fake.write_text(FAKE_COMPILE)
    p = {"root": r["root"], "proc": proc, "tmp": tmp_path, "fake": fake, "arglog": tmp_path / "args.jsonl",
         "pins": pins, "specs": specs, "sha": sha}
    _cfg(p)
    e = {"S1P2_COMPILE_CMD": f"{sys.executable} {fake}", "S1P2_REPO": str(r["root"]), "S1P2_PROC": str(proc),
         "S1P2_PY": sys.executable}
    return e, p


def _cfg(p, rc=0, dry_fail=False):
    p["fake"].with_name("fake_compile.json").write_text(json.dumps({"arglog": str(p["arglog"]), "rc": rc,
                                                                     "dry_fail": dry_fail}))


def _launch(args, extra, drop=()):
    e = {k: v for k, v in __import__("os").environ.items() if not k.startswith("S1P2_")}
    e.update(extra)
    for k in drop:
        e.pop(k, None)
    return subprocess.run(["bash", str(LAUNCHER), *args], capture_output=True, text=True, env=e, timeout=300)


def _args(p, mode="--dry-run", approval="P-960"):
    return ["--approval", approval, "--pins", str(p["pins"]), mode, str(p["tmp"] / "out")]


def _calls(p):
    return [json.loads(x)["argv"] for x in p["arglog"].read_text().splitlines()] if p["arglog"].exists() else []


def _refused(r, p, needle):
    assert r.returncode == 2, (r.returncode, r.stdout, r.stderr)
    assert "s1p2_compile REFUSED" in r.stderr and needle in r.stderr, r.stderr
    assert not (p["tmp"] / "out").exists()
    assert not any("--confirm-compile" in c for c in _calls(p))


def test_dry_run_passes_and_writes_nothing(env):
    e, p = env
    r = _launch(_args(p), e)
    assert r.returncode == 0, r.stderr
    assert "S1P2 DRY RUN passed R1-R8" in r.stdout and p["sha"] in r.stdout
    assert "TEST MODE: R7 block / rule check skipped" in r.stdout                    # D53-L7: said, never silent
    calls = _calls(p)
    assert len(calls) == 1 and "--dry-run" in calls[0] and "--confirm-compile" not in calls[0]
    specs = calls[0][calls[0].index("--specs") + 1].split(",")
    assert [s.rsplit("/", 1)[1] for s in specs] == [f.name for f in S0_SPECS]
    assert calls[0][calls[0].index("--workers") + 1] == "3"
    assert not (p["tmp"] / "out").exists()


def test_confirm_with_fake_compile(env):
    e, p = env
    _refused(_launch(_args(p, "--confirm-compile"), e), p, "needs S1P2_TEST_CONFIRM=1")      # D53-L7
    r = _launch(_args(p, "--confirm-compile"), {**e, "S1P2_TEST_CONFIRM": "1"})
    assert r.returncode == 0, r.stderr
    assert "TEST MODE: R7 block / rule check skipped" in r.stdout
    calls = _calls(p)
    assert len(calls) == 2 and "--confirm-compile" in calls[1]
    out = (p["tmp"] / "out").resolve()
    assert calls[1][calls[1].index("--out") + 1] == str(out / "compile_summary.json")
    log = (out / "s1p2_compile.log").read_text()
    assert f"pins={p['pins']} sha256={p['sha']}" in log and "approval=P-960" in log
    assert "G4 freeze pin OK" in log and log.count("S1P2_COMPILE spec ") == 3 and "COMPILED_OK 3 / 3" in log
    assert "TEST MODE: R7 block / rule check skipped" in log


@pytest.mark.parametrize("args,needle", [
    (["--approval", "P-960", "--pins", "PINS", "OUT"], "exactly one of"),
    (["--approval", "P-960", "--pins", "PINS", "--dry-run", "--confirm-compile", "OUT"], "exactly one of"),
    (["--approval", "P-960", "--dry-run", "OUT"], "no --pins"),
    (["--approval", "P-960", "--pins", "NOFILE", "--dry-run", "OUT"], "not found"),
    (["--pins", "PINS", "--dry-run", "OUT"], "no --approval"),
    (["--approval", "960", "--pins", "PINS", "--dry-run", "OUT"], "not a decision-log id"),
    (["--approval", "P-999", "--pins", "PINS", "--dry-run", "OUT"], "is not a row"),
    (["--approval", "P-961", "--pins", "PINS", "--dry-run", "OUT"], "does not quote the pins file SHA-256"),
    (["--approval", "P-962", "--pins", "PINS", "--dry-run", "OUT"], "does not mention G6"),
])
def test_argument_and_approval_refusals(env, args, needle):
    e, p = env
    sub = {"PINS": str(p["pins"]), "OUT": str(p["tmp"] / "out"), "NOFILE": str(p["tmp"] / "none.json")}
    _refused(_launch([sub.get(a, a) for a in args], e), p, needle)


def test_refuses_without_a_g4_pin_or_after_a_frozen_change(env):
    e, p = env
    root = p["root"]
    U.write(root, "a/x.py", "X = 5\n")
    U.git(root, "commit", "-qam", "frozen change after the freeze")
    _refused(_launch(_args(p), e), p, "G4 freeze pin check failed")
    U.git(root, "rm", "-q", "experiments/D53_g6_s1_tools/G4_FREEZE_PIN.json")
    U.git(root, "commit", "-qm", "no pin")
    _refused(_launch(_args(p), e), p, "no G4 freeze pin")


def test_refuses_while_another_job_runs(env):
    e, p = env
    (p["proc"] / "777").mkdir()
    (p["proc"] / "777" / "cmdline").write_bytes(b"python\0experiments/D49_g6_offline/g6_exec.py\0smoke\0")
    _refused(_launch(_args(p), e), p, "another G4 / MuJoCo / G6 job is running")


def test_refuses_on_a_dirty_checkout_and_a_non_empty_outdir(env):
    e, p = env
    (p["tmp"] / "out").mkdir()
    (p["tmp"] / "out" / "x").write_text("x")
    r = _launch(_args(p), e)
    assert r.returncode == 2 and "is not an empty" in r.stderr
    shutil.rmtree(p["tmp"] / "out")
    U.write(p["root"], "stray.txt", "x\n")
    _refused(_launch(_args(p), e), p, "the checkout is not clean")


def test_refuses_a_changed_spec_and_a_failing_dry_run(env):
    e, p = env
    _cfg(p, dry_fail=True)
    _refused(_launch(_args(p), e), p, "g6_compile.py --dry-run reported a problem")
    _cfg(p)
    f = sorted(p["specs"].glob("*.json"))[1]
    f.write_text(f.read_text() + " ")
    _refused(_launch(_args(p), e), p, "pinned specs fail the preflight")


def test_test_overrides_without_the_fake_command_are_refused(env):
    e, p = env
    _refused(_launch(_args(p), e, drop=("S1P2_COMPILE_CMD",)), p, "test-only override")
    _refused(_launch(_args(p), {"S1P2_TEST_CONFIRM": "1", "S1P2_PY": e["S1P2_PY"]}), p, "test-only override")


def test_uncommitted_approval_row_is_not_read(env):
    """D53-M1 for R2: the row is read from the committed HEAD only (an uncommitted row is not an approval; the clean-
    checkout check R5 would refuse later anyway)."""
    e, p = env
    with open(p["root"] / "docs" / "DECISION_LOG.md", "a", encoding="utf-8") as fh:
        fh.write(f"| P-963 | **G6: S1 Part-2 compile approved; pins {p['sha']}** | **APPROVED (USER DECISION 2027-01-01)** |\n")
    _refused(_launch(_args(p, approval="P-963"), e), p, "is not a row of the committed")


# ----------------------------------------------------------------------------------------------------- the pins file
def _synthetic_dev_spec(path, seed=52000, r=0, **over):
    """A SYNTHETIC plan-spec stand-in: the fields the preflight reads. No scramble is computed for a dev draw."""
    g = {"trial_seed": seed, "r": r, "status": "PLANNED_NOT_COMPILED", "solution": "R U",
         "draw_rule": {"kind": "random_moves", "offset": 700000, "length": 10, "step": 1000},
         "draw_seed": seed + 700000 + 1000 * r, "scramble": "SYNTHETIC (not computed)"}
    g.update(over)
    path.write_text(json.dumps({"meta": {"moves": g["solution"]}, "g6": g}))
    return path


def test_preflight_real_mode_accepts_the_block_and_refuses_others(tmp_path):
    a = _synthetic_dev_spec(tmp_path / "a.json", 52000)
    b = _synthetic_dev_spec(tmp_path / "b.json", 52001, r=1)
    pins = tmp_path / "pins.json"
    pins.write_text(json.dumps(PF.make_pins([a, b], pins)))
    probs, paths = PF.check_pins(pins)
    assert probs == [] and [p.rsplit("/", 1)[1] for p in paths] == ["a.json", "b.json"]
    s0 = tmp_path / "s0pins.json"
    s0.write_text(json.dumps(PF.make_pins(S0_SPECS, s0)))
    probs, _ = PF.check_pins(s0)
    assert any("not a seed that the draft names" in x for x in probs)
    assert PF.check_pins(s0, any_block=True)[0] == []
    for name, over in (("c", {"trial_seed": 52103}), ("c2", {"trial_seed": 52005}), ("c3", {"trial_seed": 52200}), ("c4", {"trial_seed": 52003}), ("d", {"draw_seed": 752001}), ("e", {"status": "COMPILED"}),
                       ("f", {"r": 6, "draw_seed": 758000})):
        spec = _synthetic_dev_spec(tmp_path / f"{name}.json", **over) if "trial_seed" not in over else \
            _synthetic_dev_spec(tmp_path / f"{name}.json", over["trial_seed"], draw_seed=over["trial_seed"] + 700000)
        pp = tmp_path / f"{name}_pins.json"
        pp.write_text(json.dumps(PF.make_pins([spec], pp)))
        assert PF.check_pins(pp)[0], name
    dup = tmp_path / "dup.json"
    dup.write_text(json.dumps(PF.make_pins([a, a], dup)))
    assert any("duplicate" in x for x in PF.check_pins(dup)[0])


def test_preflight_cli_make_prints_the_sha(tmp_path, capsys):
    a = _synthetic_dev_spec(tmp_path / "a.json")
    out = tmp_path / "pins.json"
    assert PF.main(["make", "--specs", str(a), "--out", str(out)]) == 0
    assert C.sha256_file(out) in capsys.readouterr().out
    assert PF.main(["make", "--specs", str(a), "--out", str(out)]) == 2
    assert PF.main(["check", "--pins", str(out)]) == 0
