"""D53 T-5: the registry rows for 52000-52099 (patch 0004, applied 2026-12-22 under P-215, G-7) and the check wrapper,
on synthetic trees only (the real-tree run is recorded in results/; it is not part of this suite). No file of pilot_r2
is read."""
from __future__ import annotations

import pytest

import d53_common as C
import seed_audit as SA
import t5_registry_check as T5

PATCH = C.HERE / "patches" / "0004_seed_registry_g6_dev_block.patch"


def _rows_in_patch() -> tuple:
    """The Entry rows the patch adds, evaluated from its added lines."""
    added = [ln[1:] for ln in PATCH.read_text(encoding="utf-8").splitlines()
             if ln.startswith("+") and not ln.startswith("+++") and "Entry(" in ln]
    ns = {"Entry": SA.Entry}
    exec("ROWS = (\n" + "\n".join(added) + "\n)", ns)                       # noqa: S102  (our own patch text)
    return ns["ROWS"]


def _span(e) -> tuple:
    return (e.lo, e.hi, e.space, e.status, e.block)


def test_patch_rows_equal_the_proposed_rows():
    """The applied rows are the patch's rows (spans, space, status, block tag); only use / source were brought to
    P-215's wording (the patch file keeps its 2026-12-20 text as history)."""
    assert [_span(e) for e in _rows_in_patch()] == [_span(e) for e in T5.PROPOSED_ROWS]
    assert all("P-215" in e.source and "D53 T-5" in e.source and "P-215" in e.use for e in T5.PROPOSED_ROWS)
    assert not any("until the G-7" in e.use for e in T5.PROPOSED_ROWS)
    seeds = [e for e in T5.PROPOSED_ROWS if e.space == "seed"]
    draws = [e for e in T5.PROPOSED_ROWS if e.space == "draw"]
    assert [(e.lo, e.hi) for e in seeds] == [C.DEV_SUB_BLOCK]
    assert [(e.lo, e.hi) for e in draws] == [r for r in T5.BLOCK.draw_ranges()]
    assert all(e.status == "reserved" and e.use and e.source for e in T5.PROPOSED_ROWS)


def test_proposed_rows_touch_no_existing_row():
    """Registry level (the full token scan is the recorded run): the sub-block's seeds and draw images overlap no
    existing row of either space; with the rows added, the only rows it touches are its own."""
    assert T5.registry_hits(T5.registry_without_rows()) == []
    hits = T5.registry_hits(T5.registry_without_rows() + T5.PROPOSED_ROWS)
    assert hits and all("D53 T-5" in h["source"] for h in hits)
    for e in T5.PROPOSED_ROWS:
        others = [x for x in T5.registry_without_rows() if x.lo <= e.hi and e.lo <= x.hi]
        assert others == [], (e, others)


def test_split_own_moves_d53_hits_and_recomputes_clean():
    res = {"registry": [], "tree_hits": [{"where": "experiments/D53_g6_s1_tools/x.py:3", "value": 52001}],
           "name_hits_other_roots": [], "inventory_overlap": [],
           "branches": {"hits": [{"where": "g6-s1-tools:experiments/D53_g6_s1_tools/README.md:9", "value": 52000}],
                        "name_hits": [], "missing_required": []}}
    out = T5.split_own(res)
    assert out["clean"] is True and len(out["d53_own_hits"]) == 2
    res["tree_hits"].append({"where": "experiments/OTHER/y.py:1", "value": 52005})
    assert T5.split_own(res)["clean"] is False
    res = T5.split_own({**res, "tree_hits": [], "branches": None})
    assert res["clean"] is False                                     # no branch scan: never clean (SEED-1)


def test_run_check_on_a_synthetic_tree_excludes_pilot_r2(tmp_path, monkeypatch):
    root = tmp_path / "t"
    (root / "experiments/D53_g6_s1_tools").mkdir(parents=True)
    (root / "experiments/D53_g6_s1_tools/a.md").write_text("trial seed 52001 of the block\n")
    (root / "experiments/E9_scored_g4/pilot_r2").mkdir(parents=True)
    (root / "experiments/E9_scored_g4/pilot_r2/trials.json").write_text('{"seed": 52002}\n')
    (root / "experiments/X").mkdir(parents=True)
    (root / "experiments/X/b.md").write_text("the draw seed 753007 here\n")
    opened = []
    real = SA._read_text
    monkeypatch.setattr(SA, "_read_text", lambda p, m: (opened.append(str(p)), real(p, m))[1])
    res = T5.run_check(root, None)
    assert not any("pilot_r2" in p for p in opened)                  # never opened
    assert [h["value"] for h in res["tree_hits"]] == [753007]
    assert {h["where"] for h in res["d53_own_hits"]} == {"experiments/D53_g6_s1_tools/a.md:1"}   # token + inventory
    assert res["clean"] is False and res["after_registration"]["only_proposed_rows"] is True
    assert SA.FORBIDDEN_REL == ("experiments/E9_scored_g4/pilot_r2/run",)    # restored


def test_patched_registry_holds_the_rows():
    """Patch 0004 applied (P-215, G-7): the registry holds exactly the T-5 rows, status reserved as P-215 states, and
    that status approves nothing: the S1 trial-list builder refuses the seeds without a decision-log row of their own (D53-L5; review of 2026-12-24)."""
    import s1_trial_list as TL
    assert tuple(e for e in SA.REGISTRY if "D53 T-5" in e.source) == T5.PROPOSED_ROWS
    assert all(e.status == "reserved" for e in T5.PROPOSED_ROWS)
    assert TL.registry_problems([52000, 52002]) == []                   # held for G6 ...
    (p,) = TL.seed_decision_problems([52000, 52002], None, [])
    assert "'reserved' in the seed table is no approval" in p            # ... and not approved


def test_proposed_rows_carry_one_g6_block_tag(monkeypatch):
    """D49 F-1 (bfd7a36): with the rows registered (here monkeypatched, not applied), the block's own draws are not
    collisions for its own trial seeds; every other seed still collides."""
    import g6_pipeline as P
    assert T5.BLOCK_TAG.startswith(SA.G6_BLOCK_PREFIX)
    assert {e.block for e in T5.PROPOSED_ROWS} == {T5.BLOCK_TAG}
    assert all(e.block == T5.BLOCK_TAG for e in _rows_in_patch())
    assert SA.own_block_tags(52000) == {T5.BLOCK_TAG}                # registered on this branch (P-215, G-7)
    monkeypatch.setattr(SA, "REGISTRY", T5.registry_without_rows())
    assert SA.own_block_tags(52000) == set()                         # and only through these rows
    monkeypatch.setattr(SA, "REGISTRY", T5.registry_without_rows() + T5.PROPOSED_ROWS)
    assert SA.own_block_tags(52000) == {T5.BLOCK_TAG} and SA.own_block_tags(52099) == {T5.BLOCK_TAG}
    assert P.draw_collisions([752000, 757099], trial_seed=52000) == []
    assert P.draw_collisions([752000], trial_seed=38000) and P.draw_collisions([752000])
