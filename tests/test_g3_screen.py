"""Fast tests for the G3 start-seed screener (experiments/G3_env/screen/screen_starts.py; UNSCORED tooling, P-151).

No scene is built: record handling (resume, interrupted appends, retries, disagreement notes), the summary and the
ordered valid list a trainer reads, and (if gymnasium is installed) that the screener's episode spec is the
environment's own for the same seed.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "experiments" / "G3_env" / "screen"))
import screen_starts as SS  # noqa: E402


def rec(seed, status, block="pilot_train", reasons=None, code="c1", wall=120.0):
    return {"schema": 1, "seed": seed, "block": block, "status": status, "valid": status == "valid",
            "reasons": reasons if reasons is not None else ([] if status == "valid" else ["start: x"]),
            "code_sha256": code, "commit": "abc", "wall_s": wall}


def write(path, recs):
    for r in recs:
        SS.append_record(path, r)


def test_append_load_and_resume(tmp_path):
    p = tmp_path / "s.jsonl"
    write(p, [rec(200000, "valid"), rec(200001, "void", reasons=["start: cubie penetration 1.078 mm"]),
              rec(200002, "error", reasons=["harness: exception"])])
    recs, problems = SS.load_records(p)
    assert sorted(recs) == [200000, 200001, 200002] and not problems
    seeds = range(200000, 200005)
    assert SS.seeds_to_run(seeds, recs) == [200003, 200004]
    assert SS.seeds_to_run(seeds, recs, retry_errors=True) == [200002, 200003, 200004]


def test_interrupted_append_is_repaired_and_ignored(tmp_path):
    p = tmp_path / "s.jsonl"
    write(p, [rec(200000, "valid")])
    with open(p, "ab") as f:
        f.write(b'{"seed": 200001, "status": "va')            # a partial line (killed mid-write)
    assert SS.repair_tail(p) is True
    assert SS.repair_tail(p) is False
    write(p, [rec(200002, "void")])
    recs, problems = SS.load_records(p)
    assert sorted(recs) == [200000, 200002]
    assert len(problems) == 1 and "unparsable" in problems[0]
    assert SS.seeds_to_run(range(200000, 200003), recs) == [200001]


def test_retry_rules_and_disagreement(tmp_path):
    p = tmp_path / "s.jsonl"
    write(p, [rec(200000, "error"), rec(200000, "valid"),          # a retried error: replaced
              rec(200001, "void"), rec(200001, "error"),           # a later error never replaces a verdict
              rec(200002, "valid"), rec(200002, "void")])          # a re-screen that disagrees: flagged
    recs, problems = SS.load_records(p)
    assert recs[200000]["status"] == "valid"
    assert recs[200001]["status"] == "void"
    assert recs[200002]["status"] == "void"
    assert any("DISAGREES" in q for q in problems)


def test_malformed_lines_ignored(tmp_path):
    p = tmp_path / "s.jsonl"
    p.write_text(json.dumps({"seed": "x", "status": "valid"}) + "\n" + json.dumps({"seed": 1, "status": "?"}) + "\n")
    recs, problems = SS.load_records(p)
    assert recs == {} and len(problems) == 2


def test_summary_and_valid_list(tmp_path):
    p = tmp_path / "s.jsonl"
    write(p, [rec(200003, "valid"), rec(200000, "valid"),
              rec(200001, "void", reasons=["start: cubie penetration 1.078 mm"]),
              rec(200002, "void", reasons=["cube 3.03 mm from nominal at t0"]),
              rec(200005, "error", reasons=["harness: exception"]),
              rec(29900, "valid", block="dev")])
    recs, _ = SS.load_records(p)
    s = SS.summarize(recs, "pilot_train")
    assert (s["n"], s["valid"], s["void"], s["error"]) == (5, 2, 2, 1)
    assert s["void_rate"] == 0.5
    assert s["void_categories"] == {"cubie penetration": 1, "t0 offset": 1}
    assert s["missing_in_range"] == [200004]
    assert s["valid_seeds"] == [200000, 200003]                    # ascending, block only, errors excluded
    assert SS.load_valid_seeds(p, "pilot_train") == [200000, 200003]
    assert SS.load_valid_seeds(p, "dev") == [29900]
    valid = SS.load_valid_seeds(p, "pilot_train")
    assert [valid[i::2] for i in range(2)] == [[200000], [200003]]  # environment i of n takes valid[i::n]
    with pytest.raises(ValueError):
        SS.load_valid_seeds(p, "pilot")


def test_mixed_code_hash_refused(tmp_path):
    p = tmp_path / "s.jsonl"
    write(p, [rec(200000, "valid", code="c1"), rec(200001, "valid", code="c2")])
    with pytest.raises(ValueError):
        SS.load_valid_seeds(p, "pilot_train")
    assert SS.load_valid_seeds(p, "pilot_train", allow_mixed_code=True) == [200000, 200001]


def test_void_categories():
    assert SS.void_category(["start: cubie penetration 1.078 mm"]) == "cubie penetration"
    assert SS.void_category(["cube 3.04 mm from nominal at t0"]) == "t0 offset"
    assert SS.void_category(["start: robot_table = 2"]) == "contact"
    assert SS.void_category(["no stand-drop measurement"]) == "stand drop"


def test_start_clock():
    import time
    c = SS._StartClock(time.perf_counter())
    c.write("loading\n")
    assert c.t_start is None
    c.write('start {"stand": true}\n')
    assert c.t_start is not None and c.t_start >= 0.0


def test_spec_is_the_environments():
    """The screener runs G3Env.episode_spec(seed) unchanged; G3Env._spec_for adds nothing without extra_overrides."""
    pytest.importorskip("gymnasium")
    sys.path.insert(0, str(SS.ENV_DIR))
    import g3_env as E
    env = E.G3Env(mode="train", seed_block="pilot_train", seeds=[200000])
    for s in (29900, 29901, 200000, 200001):
        assert env._spec_for(s) == E.G3Env.episode_spec(s)
    env.close()
