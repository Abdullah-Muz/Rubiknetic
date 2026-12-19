"""Probes for REVIEW_DRAFT_v1_INDEPENDENT.md (UNSCORED; fake executor only; no simulation; no pilot_r2 file read).

Each probe asserts the behaviour the pre-registration draft v1 promises or a reviewer would expect, and is marked
``xfail(strict=True)`` with the finding id, because the code at 3e8eb12 does not behave that way. When a finding is
fixed, its probe XPASSes (strict) and must be turned into an ordinary test or removed.
Run: pytest -q -p no:cacheprovider -o addopts="" experiments/D49_g6_offline/probes
"""
from __future__ import annotations

import copy
import json
import os
import shutil
import sys
from pathlib import Path

import pytest

D49 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(D49))

import g6_exec as X  # noqa: E402
import g6_fake_executor as F  # noqa: E402
import g6_integrity as GI  # noqa: E402
import g6_pipeline as PIPE  # noqa: E402
import g6_verdict as V  # noqa: E402

from rubiknetic.cube_logic import SOLVED, parse  # noqa: E402
from rubiknetic.g6.cube import cubie_record  # noqa: E402

R4 = X.R4
ENV = {"mujoco": "fake", "numpy": "fake", "scipy": "fake", "python": "fake", "cpu": "fake", "threads": {}}
CODE = {"experiments/D49_g6_offline/g6_exec.py": "0" * 64}
TWO = {"s28145": 28145, "s28147": 28147}            # s28145 replays a passing tour, s28147 a SAFE_STOP


def _git(*a):
    return ""


def _run(out, d, doc, **kw):
    doc2, info = X.load_g6_trials(doc, base=d)
    return X.execute(out, doc2, info, "abc123+smoke", ENV, "abc123", executor=F.FakeExecutor(kw.pop("src")),
                     code=CODE, log=lambda s: None, in_process=True, check_git=False, mem_available=lambda: 10.0,
                     find_workers=lambda o: [], load_retry_sleep_s=0.0, **kw)


def _verdict(out, d, doc, **kw):
    return X.run_verdict(out, trials=doc, plan_root=d, code=CODE, git=_git, **kw)


@pytest.fixture(scope="module")
def clean(tmp_path_factory):
    d = tmp_path_factory.mktemp("rv1")
    doc, src = F.d10_fixture_trials(d / "plans", TWO, 500000)
    out = d / "run"
    _run(out, d / "plans", doc, src=src)
    return d / "plans", doc, src, out


@pytest.fixture(scope="module")
def adapted():
    rec = json.loads((F.D10_RECORDS / "s28145.json").read_text(encoding="utf-8"))
    return V.adapt_g4_record(rec)


# ---------------------------------------------------------------------------------------------------------- IR-2
@pytest.mark.xfail(strict=True, reason="IR-2: a second run folder over the same registered list is judged in "
                                       "isolation; nothing records or refuses a repeat attempt (no best-of rule)")
def test_ir2_second_attempt_folder_is_not_detected(clean, tmp_path):
    plans, doc, src, out = clean
    out2 = tmp_path / "run_attempt2"
    _run(out2, plans, doc, src=src)
    v1, v2 = _verdict(out, plans, doc), _verdict(out2, plans, doc)
    assert v1["aggregate"]["status"] == "REPORTED"
    # expected: the verdict (or the runner) knows about earlier attempts over the registered block
    assert v2["aggregate"]["status"] != "REPORTED" or any("attempt" in str(p) for p in v2["integrity_problems"])


# ---------------------------------------------------------------------------------------------------------- IR-3
@pytest.mark.xfail(strict=True, reason="IR-3: k/N is pooled over every manifest trial; draft §5.4 / §6.1 promise "
                                       "k/N per stage, H1 per stage, stages never pooled")
def test_ir3_verdict_reports_per_stage(clean):
    plans, doc, src, out = clean
    agg = _verdict(out, plans, doc)["aggregate"]
    assert "per_stage" in agg or "stages" in agg


# ---------------------------------------------------------------------------------------------------------- IR-4
@pytest.mark.xfail(strict=True, reason="IR-4: a physical cube-state discontinuity (e.g. an unobserved layer slip) "
                                       "makes the whole run INVALID (H3_DISCONTINUITY_RULE), not a failed solve as "
                                       "in G4 §5.2 'state'")
def test_ir4_unobserved_slip_fails_the_solve_not_the_run(clean, tmp_path):
    plans, doc, src, out = clean
    shutil.copytree(out, tmp_path / "run")
    out = tmp_path / "run"
    tid = doc["trials"][0]["tid"]                                   # the passing s28145 replay
    p = out / "G6fake" / f"{tid}.json"
    rec = json.loads(p.read_text())
    obs = [((tl.get("move") or {}).get("observed_move")) for tl in rec["turn_logs"].values()]
    rec["final_observed_state"] = cubie_record(SOLVED.apply_all(parse(" ".join(obs) + " U")))  # slip after the tour
    data = json.dumps(rec).encode()                                 # keep key order (see IR-11)
    os.chmod(p, 0o644)
    p.write_bytes(data)
    lp = out / R4.LEDGER
    lines = R4.read_lines(lp)
    for x in lines:
        if x["tid"] == tid:
            x["sha256"] = R4._sha(data)
    os.chmod(lp, 0o644)
    lp.write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in lines))
    st, probs, _m, _r = GI.integrity(out, registered=doc, plan_root=plans, code=CODE, git=_git)
    assert any("discontinuity" in q for q in probs)                 # the slip is seen ...
    # ... the slip is the only change, yet it gives two run-level causes: the H3 discontinuity AND a recolouring
    # PATHS_DISAGREE described as an "oracle-model inconsistency" (geometric path != final_observed_state)
    assert all("discontinuity" in q or "PATHS_DISAGREE" in q for q in probs), probs
    assert any("PATHS_DISAGREE" in q for q in probs)
    assert st != "INVALID"                                          # ... expected: solve FAIL, run still scored


# ---------------------------------------------------------------------------------------------------------- IR-6
@pytest.mark.xfail(strict=True, reason="IR-6: the verdict re-runs the wall-clock-limited solver for uniform_state "
                                       "draws; a verdict-host time-out fails a solve the robots completed (R28)")
def test_ir6_verdict_does_not_depend_on_a_wall_clock_solver(adapted, monkeypatch):
    assert V.evaluate_solve(adapted)["pass"] is True

    def timeout(*a, **k):
        raise RuntimeError("could not derive a move sequence (solver time-out on a busy verdict host)")

    monkeypatch.setattr(PIPE, "make_scramble", timeout)
    assert V.evaluate_solve(copy.deepcopy(adapted))["pass"] is True


# ---------------------------------------------------------------------------------------------------------- IR-8
@pytest.mark.xfail(strict=True, reason="IR-8: an INCOMPLETE aggregate still carries a point estimate and exact "
                                       "interval over the trials that happen to have records")
def test_ir8_incomplete_run_reports_no_rate(tmp_path):
    d = tmp_path / "plans"
    doc, src = F.d10_fixture_trials(d, TWO, 500000)
    out = tmp_path / "run"
    with pytest.raises(X.Interrupted):
        _run(out, d, doc, src=src, stop_after=1)                    # trial 2 never begun; the run can resume
    agg = _verdict(out, d, doc)["aggregate"]
    assert agg["status"] == "INCOMPLETE"
    assert "solve_success" not in agg


# ---------------------------------------------------------------------------------------------------------- IR-11
@pytest.mark.xfail(strict=True, reason="IR-11: execution order is read from JSON object key order (phases, "
                                       "turn_logs); a key-sorted (canonical) copy of a passing record fails and is an "
                                       "H3 violation, while g6_rerun's canonical comparison is blind to key order")
def test_ir11_verdict_is_invariant_to_json_key_order(adapted):
    assert V.evaluate_solve(adapted)["pass"] is True
    canon = json.loads(json.dumps(adapted, sort_keys=True))
    assert GI.h3_problems(("e", "t"), canon) == []
    assert V.evaluate_solve(canon)["pass"] is True
