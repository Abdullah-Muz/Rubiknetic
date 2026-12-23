"""D49 backlog 1: seed / draw usage audit (synthetic trees; read-only checks of committed files)."""
from __future__ import annotations

import json
import os
import random
import re
import shutil
import subprocess

import pytest

import seed_audit as SA

REPO = SA.REPO
PILOT_R2_SKIP = ("reads experiments/E9_scored_g4/pilot_r2/trials.json, which is not read while the G4 round-2 pilot runs "
                 "(P-203); set RUBIKNETIC_READ_PILOT_R2=1 once its report is final")


def _tree(tmp_path):
    """A small synthetic checkout with every evidence kind, plus excluded folders holding sentinel numbers."""
    r = tmp_path / "repo"
    (r / "docs").mkdir(parents=True)
    (r / "docs" / "DECISION_LOG.md").write_text(
        "| ID | Decision |\n|---|---|\n| P-900 | **x** seeds 45100-45199 approved for y | **APPROVED** |\n"
        "| P-901 | dates only 2026-12-18 and a time 2026 | x |\n", encoding="utf-8")
    e = r / "experiments" / "X1" / "results"
    e.mkdir(parents=True)
    (e / "rest_s45150.json").write_text(json.dumps({"seed": 45150, "tid": "rest_s45150"}), encoding="utf-8")
    (e / "seq_745123.json").write_text(json.dumps({"meta": {"seed": 745123, "moves": "R U"}}), encoding="utf-8")
    (e / "trials.json").write_text(json.dumps({"config": {"seed_ranges": [[46000, 46009]]},
                                               "trials": [{"seed": 46001, "draw_seed": 546001, "tid": "s46001"}]},
                                              indent=1), encoding="utf-8")
    (e / "measure.json").write_text(json.dumps({"rows": [{"seed": 655000}, {"seed": 655001}]}), encoding="utf-8")
    (e / "hist.jsonl").write_text('{"trial_seed": 47001}\n{"trial_seed": 47002}\n', encoding="utf-8")
    (e / "LEDGER.txt").write_text('{"tid": "scr20inv_s48001", "start": 1}\n', encoding="utf-8")
    (e / "trace_48500_c1.npz").write_bytes(b"\x00\x01")
    (r / "experiments" / "X1" / "run.py").write_text(
        "DRAW_OFFSET = 500000  # draw seed = s + 500000\nfor s in range(49000, 49010):  # seed loop\n    pass\n"
        "x = 12345  # not a keyword line\n", encoding="utf-8")
    (r / "experiments" / "X1" / "README.md").write_text("Seeds 49500-49599 reserved for z; offset 930000.\n",
                                                        encoding="utf-8")
    # excluded: logs/ and the running pilot's run folder (sentinel 77777 / 777777 everywhere)
    for d in (r / "logs", r / "experiments" / "E9_scored_g4" / "pilot_r2" / "run" / "results",
              r / "experiments" / "X1" / "logs"):
        d.mkdir(parents=True)
        (d / "s77777.json").write_text(json.dumps({"seed": 77777, "draw_seed": 777777}), encoding="utf-8")
        (d / "notes.md").write_text("seed 77777 draw 777777\n", encoding="utf-8")
    (r / "experiments" / "E9_scored_g4" / "pilot_r2" / "trials.json").write_text(
        json.dumps({"trials": [{"seed": 28151, "draw_seed": 528151}]}), encoding="utf-8")
    own = r / "experiments" / "D49_g6_offline"
    own.mkdir(parents=True)
    (own / "OUTLINE.md").write_text("candidate seeds 62000-62999, draw = s + 700000\n", encoding="utf-8")
    return r


def test_walk_never_enters_excluded_folders(tmp_path):
    r = _tree(tmp_path)
    rels = [rel for rel, _ in SA.walk(r)]
    assert rels and not any("logs" in x.split("/") or "/pilot_r2/run" in x for x in rels)
    assert "experiments/E9_scored_g4/pilot_r2/trials.json" in rels          # PR2 counted from its trials.json
    inv = SA.inventory(r)
    assert not [h for h in inv["hits"] if h.lo in (77777, 777777)]
    res = SA.check_block(r, SA.Block(77000, 77999, 700000, 1000, 0), inv=inv)
    assert res["clean"] and not res["tree_hits"]


def test_name_patterns():
    got = {(h.kind, h.space, h.lo) for rel in ("a/seq_528151.json", "a/rest_s10402.json.gz", "a/trace_28128_c1.npz",
                                               "a/ep_50000.json", "a/s28146.trace.npz", "a/seed_29899.json",
                                               "a/scr20inv_s4401_tol0.5.json") for h in SA.name_hits(rel)}
    assert ("plan_filename", "draw", 528151) in got
    for v in (10402, 28128, 50000, 28146, 29899, 4401):
        assert ("record_filename", "seed", v) in got, v
    assert SA.name_hits("a/fig_2026.png") == []


def test_inventory_extracts_every_kind(tmp_path):
    r = _tree(tmp_path)
    hits = SA.inventory(r)["hits"]
    by = {(h.kind, h.space, h.lo, h.hi) for h in hits}
    assert ("json_record", "any", 45150, 45150) in by                        # ambiguous "seed" key
    assert ("json_record", "seed", 45150, 45150) in by                       # tid string
    assert ("plan_file", "draw", 745123, 745123) in by                       # meta.seed of a plan = its draw
    assert ("plan_filename", "draw", 745123, 745123) in by
    assert ("trial_list", "seed", 46000, 46009) in by                        # seed_ranges pair
    assert ("trial_list", "seed", 46001, 46001) in by and ("trial_list", "draw", 546001, 546001) in by
    assert ("json_record", "any", 655000, 655000) in by
    assert ("json_record", "seed", 47002, 47002) in by                       # jsonl trial_seed
    assert ("ledger", "seed", 48001, 48001) in by
    assert ("record_filename", "seed", 48500, 48500) in by
    assert ("code", "text", 49000, 49009) in by                              # range(a, b) -> a..b-1
    assert ("doc", "text", 49500, 49599) in by
    assert ("decision_log", "text", 45100, 45199) in by
    dl = [h for h in hits if h.kind == "decision_log"]
    assert dl and all(h.row == "P-900" for h in dl)                          # dates are not seeds
    offs = {h.lo for h in hits if h.space == "offset"}
    assert {500000, 930000} <= offs
    assert not [h for h in hits if h.lo == 12345]                            # no keyword on that line
    line = next(h for h in hits if h.kind == "trial_list" and h.lo == 46001 and h.space == "seed")
    assert line.line > 0


def test_classify_flags_unregistered_strong_evidence(tmp_path):
    r = _tree(tmp_path)
    cls = SA.classify(SA.inventory(r)["hits"])
    un = {(c["lo"], c["hi"]) for c in cls["unregistered_strong"]}
    assert any(lo <= 45150 <= hi for lo, hi in un) is False                  # 45150 lies in the G3 reserve row
    assert any(lo <= 46001 <= hi for lo, hi in un) is False                  # G3 reserve 40000-49999
    assert any(lo <= 745123 <= hi for lo, hi in un)                          # no registry row: must be read by hand
    assert any(lo <= 655000 <= hi for lo, hi in un)
    row = next(x for x in cls["rows"] if x["entry"]["lo"] == 28151 and x["entry"]["space"] == "seed")
    assert row["strong"] >= 1                                                # PR2 trials.json
    assert 500000 in cls["offsets"]
    md = SA.inventory_markdown(SA.inventory(r), cls)
    assert "UNREGISTERED" in md and "745123" in md


def test_range_regex_exact():
    rnd = random.Random(7)
    cases = [(34000, 34999), (734000, 739999), (1000, 1000), (999, 1001), (28151, 28199), (5, 123), (9990, 10010)]
    cases += [tuple(sorted((rnd.randint(1, 300000), rnd.randint(1, 300000)))) for _ in range(40)]
    for lo, hi in cases:
        rx = re.compile("^" + SA.range_regex(lo, hi) + "$")
        probe = set(range(max(0, lo - 50), lo + 50)) | set(range(max(0, hi - 50), hi + 50))
        probe |= {rnd.randint(lo, hi) for _ in range(200)} | {rnd.randint(0, 999999) for _ in range(200)}
        for v in probe:
            assert bool(rx.match(str(v))) == (lo <= v <= hi), (lo, hi, v)


def test_block_draws_and_check(tmp_path):
    b = SA.Block(34000, 34999, 700000, 1000, 5)
    assert b.draw_ranges()[0] == (734000, 734999) and b.draw_span() == (734000, 739999)
    assert b.contains_draw(737500) and not b.contains_draw(740000) and b.contains_seed(34999)
    r = _tree(tmp_path)
    inv = SA.inventory(r)
    hit = SA.check_block(r, SA.Block(45000, 45999, 700000, 1000, 5), inv=inv)
    assert not hit["clean"] and hit["registry"] and hit["tree_hits"]
    assert any(h["where"].endswith("rest_s45150.json:0") for h in hit["tree_hits"])      # file name
    ws = {h["where"].split(":")[0] for h in hit["tree_hits"]}
    assert "docs/DECISION_LOG.md" in ws
    draw = SA.check_block(r, SA.Block(45000, 45122, 700000, 1000, 0), inv=inv)            # draw 745123 not hit
    assert not any(h["value"] == 745123 for h in draw["tree_hits"])
    draw2 = SA.check_block(r, SA.Block(45100, 45200, 700000, 1000, 0), inv=inv)
    assert any(h["value"] == 745123 and h["which"] in ("draw", "name") for h in draw2["tree_hits"])
    own = SA.check_block(r, SA.Block(62000, 62999, 700000, 1000, 5), inv=inv)           # only the own proposal
    assert own["self_hits"] and not own["tree_hits"] and not own["registry"] and own["clean"]
    reg = SA.check_block(r, SA.Block(33000, 33099, 600000, 1000, 0), inv=inv)            # G4 scored block
    assert any(e["lo"] == 33000 for e in reg["registry"]) and not reg["clean"]
    cross = SA.check_block(r, SA.Block(61000, 61039, 549000, 1000, 0), inv=inv)          # draw image = 610000+
    assert any(e["lo"] == 610000 and e["hit_by"] == "block draws" for e in cross["registry"])


def test_free_blocks_avoid_registry_and_mentions(tmp_path):
    r = _tree(tmp_path)
    inv = SA.inventory(r)
    fb = SA.free_blocks(inv, (30000, 70000), 1000, 700000, 1000, 5, count=50)
    seeds = [tuple(x["seeds"]) for x in fb]
    assert seeds and (35000, 35999) in seeds
    assert (34000, 34999) not in seeds                     # SEED-1: G5 development 34700-34739 (registry row)
    for lo, hi in seeds:
        assert not SA.registry_rows(lo, hi)
        assert not (40000 <= lo <= 50999) and not (31000 <= lo <= 31999) and not (33000 <= lo <= 33999)
        for dlo, dhi in SA.Block(lo, hi, 700000, 1000, 5).draw_ranges():
            assert not SA.registry_rows(dlo, dhi)
    assert (62000, 62999) in seeds                                           # only the own (D49) outline mentions it
    assert (49000, 49999) not in seeds


def test_free_blocks_sees_long_intervals_behind_many_hits():
    """A long occupied interval (G3 training 100000-189999) must block a candidate even with thousands of shorter
    intervals sorted between its start and the candidate (regression: windowed lookback)."""
    hits = [SA.Hit(100001 + 3 * i, 100001 + 3 * i, "any", "json_record", "x.json", 1) for i in range(6000)]
    inv = {"hits": hits}
    assert SA.free_blocks(inv, (150000, 160999), 1000, 0, 1000, 0, count=5) == []
    got = SA.free_blocks(inv, (30000, 32999), 1000, 0, 1000, 0, count=5)
    assert [x["seeds"] for x in got] == [[32000, 32999]]                    # 30000s G2 used, 31000s B1c reserved


@pytest.mark.skipif(shutil.which("git") is None, reason="git not on PATH")
def test_branch_scan_reads_every_branch_once_and_skips_exclusions(tmp_path):
    r = tmp_path / "g"
    r.mkdir()

    def git(*a):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=r, check=True,
                       capture_output=True)

    git("init", "-q", "-b", "main")
    (r / "a.md").write_text("seed 34005 used here\n", encoding="utf-8")
    (r / "logs").mkdir()
    (r / "logs" / "x.txt").write_text("34006\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "a")
    git("checkout", "-q", "-b", "other")
    (r / "seq_734007.json").write_text("{}", encoding="utf-8")
    (r / "b.json").write_text('{"draw_seed": 735008}', encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "b")
    res = SA.branch_scan(r, SA.Block(34000, 34999, 700000, 1000, 5), "git")
    assert sorted(res["branches"]) == ["main", "other"]
    vals = {h["value"] for h in res["hits"]}
    assert vals == {34005, 735008}                                           # 34006 is under logs/: never read
    a = next(h for h in res["hits"] if h["value"] == 34005)
    assert a["also"] == 1                                                    # same blob on both branches, read once
    assert {h["value"] for h in res["name_hits"]} == {734007}


# --------------------------------------------------------------------------------------- committed-file consistency
def test_registry_is_well_formed():
    for e in SA.REGISTRY:
        assert e.lo <= e.hi and e.space in ("seed", "draw") and e.status in ("used", "approved-unused", "reserved")
        assert e.use and e.source


@pytest.mark.skipif(os.environ.get("RUBIKNETIC_READ_PILOT_R2") != "1", reason=PILOT_R2_SKIP)
def test_registry_matches_committed_constants():
    """PR2 trials (committed trials.json; the run folder is never opened), the seq_tour guard, the G4 scored block
    and the G4 draw offset, all read as text."""
    t = json.loads((REPO / "experiments/E9_scored_g4/pilot_r2/trials.json").read_text(encoding="utf-8"))
    seeds = [x["seed"] for x in t["trials"]]
    assert seeds == list(range(28151, 28161))
    for s in seeds:
        assert any(e.status == "used" and e.lo <= s <= e.hi for e in SA.registry_rows(s, s, "seed"))
        d = s + 500000
        assert any(e.status == "used" and e.lo <= d <= e.hi for e in SA.registry_rows(d, d, "draw"))
    src = (REPO / "experiments/D28_g4_planner/seq_tour.py").read_text(encoding="utf-8")
    assert re.search(r"SEEDS_OK = \(\(29875, 29899\), \(28100, 28199\)\)", src)
    crit = (REPO / "experiments/E9_scored_g4/criteria.py").read_text(encoding="utf-8")
    assert "SCORED_SEED_RANGE = (33000, 33999)" in crit and "DRAW_OFFSET = 500000" in crit
    g4 = [e for e in SA.REGISTRY if e.lo == 33000 and e.space == "seed"]
    assert g4 and g4[0].status == "approved-unused" and g4[0].hi == 33999
    for s in range(28163, 28200):                    # round 3 28163-28172 (P-208), G4 reserve 28173-28199; not used
        assert not any(e.status == "used" for e in SA.registry_rows(s, s, "seed"))
        assert any(e.status == ("approved-unused" if s <= 28172 else "reserved") for e in SA.registry_rows(s, s, "seed"))


def test_g4_block_rows_follow_round3_proposal_rev2():
    """G4 round-3 proposal rev 2 on P-208: 28151-28199 stays G4's (PR2 28151-28162, round 3 28163-28172, G4 reserve
    28173-28199); G6 uses none of it, and g6_exec refuses it under every guard mode (G4_RESERVED_SEEDS)."""
    import g6_exec as X
    lo, hi = X.G4_RESERVED_SEEDS
    assert (lo, hi) == (28151, 28199)
    for s in range(lo, hi + 1):
        rows = SA.registry_rows(s, s, "seed")
        assert rows and all("G6" not in e.use or "G6 uses none" in e.use for e in rows), s
        assert SA.registry_rows(s + 500000, s + 500000, "draw"), s
    want = {(28163, 28172): "approved-unused", (28173, 28199): "reserved"}
    for (a, b), st in want.items():
        assert [e.status for e in SA.REGISTRY if (e.lo, e.hi, e.space) == (a, b, "seed")] == [st]
        assert [e.status for e in SA.REGISTRY if (e.lo, e.hi, e.space) == (a + 500000, b + 500000, "draw")] == [st]
    assert not any(e.space == "seed" and e.lo <= hi and lo <= e.hi and "for the PR2 pilot only" in e.use
                   for e in SA.REGISTRY)


def test_pipeline_used_list_is_the_registry_and_contains_the_old_list():
    import g6_pipeline as P
    old = ((10000, 10999), (17000, 17999), (29800, 29809), (178000, 178999), (528100, 528199), (529875, 529899),
           (530320, 530339), (533000, 538999), (600000, 602999), (610000, 610039), (620000, 620039),
           (699000, 699004), (729700, 729779), (829700, 829779), (880000, 880999), (900000, 900399))
    assert len(P.KNOWN_USED_DRAW_RANGES) == len(SA.REGISTRY)
    for lo, hi in old:
        for v in range(lo, hi + 1, max(1, (hi - lo) // 50)):
            assert P.draw_collisions([v]), v
        assert P.draw_collisions([hi])
    assert P.draw_collisions([34000]) == [] and P.draw_collisions([28150]) and P.draw_collisions([33000])


def test_block_tokens_skip_hex_substrings_but_keep_record_names():
    b = SA.Block(34000, 34999, 700000, 1000, 5)
    text = ('"sha256": "f3f962cf69a600a970f2d4b633ca34904c16a89b"\n'          # hex substring: not a token
            '"tid": "rest_s34005", "draw_seed": 734006, x = 34007.\n'      # record name, draw, sentence end
            'value 0.34008 and 34009.5 and s34010 and seq_735011.json\n')    # decimals are not tokens
    got = {(ln, v, w) for ln, v, w, _ in SA._block_tokens(text, b)}
    assert got == {(2, 34005, "seed"), (2, 734006, "draw"), (2, 34007, "seed"), (3, 34010, "seed"),
                   (3, 735011, "draw")}


# ------------------------------------------------------------------------------------------- SEED-1 (2026-12-19)
def test_registry_has_the_g5_development_block():
    """SEED-1: G5 development used 34700-34739 (g5-perception-kickoff a0fad51; random_scramble(25, seed))."""
    rows = SA.registry_rows(34700, 34739)
    assert any(e.space == "seed" and e.status == "used" and "G5" in e.use for e in rows)
    assert any(e.space == "draw" and e.status == "used" and "G5" in e.use for e in rows)
    assert "g5-perception-kickoff" in SA.REQUIRED_BRANCHES


def _two_branch_repo(tmp_path, remote_only_text=None):
    r = tmp_path / "g"
    r.mkdir()

    def git(*a):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=r, check=True,
                       capture_output=True)

    git("init", "-q", "-b", "main")
    (r / "a.md").write_text("nothing here\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "a")
    git("checkout", "-q", "-b", "g5-perception-kickoff")
    (r / "plan.py").write_text("SEED_BLOCK = tuple(range(52700, 52740))   # seed block\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "g5")
    git("checkout", "-q", "main")
    if remote_only_text:
        git("checkout", "-q", "-b", "tmp")
        (r / "r.md").write_text(remote_only_text, encoding="utf-8")
        git("add", "-A")
        git("commit", "-q", "-m", "r")
        git("update-ref", "refs/remotes/origin/elsewhere", "tmp")
        git("checkout", "-q", "main")
        git("branch", "-q", "-D", "tmp")
    return r


@pytest.mark.skipif(shutil.which("git") is None, reason="git not on PATH")
def test_check_needs_the_required_branches_and_reads_remote_refs(tmp_path, monkeypatch):
    r = _two_branch_repo(tmp_path, remote_only_text="draw seed 753005 used\n")
    res = SA.branch_scan(r, SA.Block(52000, 52999, 700000, 1000, 5), "git")
    assert "origin/elsewhere" in res["branches"] and res["missing_required"] == []
    assert {h["value"] for h in res["hits"]} >= {52700, 753005}
    monkeypatch.setattr(SA, "REQUIRED_BRANCHES", ("g5-perception-kickoff", "no-such-branch"))
    c = SA.check_block(r, SA.Block(60000, 60999, 700000, 1000, 5), git="git", require_branches=True)
    assert c["branches"]["missing_required"] == ["no-such-branch"] and not c["clean"]


def test_check_without_branch_scan_is_never_clean_when_required(tmp_path):
    r = tmp_path / "t"
    r.mkdir()
    c = SA.check_block(r, SA.Block(60000, 60999, 700000, 1000, 5), require_branches=True)
    assert c["branches_scanned"] is False and not c["clean"]


@pytest.mark.skipif(shutil.which("git") is None, reason="git not on PATH")
def test_free_blocks_see_seed_blocks_on_other_branches(tmp_path, monkeypatch):
    """SEED-1 root cause: `free` read only this checkout; a block used on another branch looked free. (The G6
    development rows of D53 T-5 are taken out of the registry here: the test is about branch hits only.)"""
    monkeypatch.setattr(SA, "REGISTRY", tuple(e for e in SA.REGISTRY if not e.block.startswith(SA.G6_BLOCK_PREFIX)))
    r = _two_branch_repo(tmp_path)
    inv = {"hits": []}
    assert {"seeds": [52000, 52999], "draws": [752000, 757999]} in SA.free_blocks(inv, (52000, 52999), 1000, 700000)
    inv = {"hits": SA.branch_inventory(r, "git")}
    assert any(h.lo == 52700 and h.hi == 52739 and "g5-perception-kickoff" in h.text for h in inv["hits"])
    assert SA.free_blocks(inv, (52000, 52999), 1000, 700000) == []
