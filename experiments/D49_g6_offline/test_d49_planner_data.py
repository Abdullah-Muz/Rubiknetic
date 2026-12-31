"""The planner's three data files are pinned for lists compiled beforehand too: in the compile summary, the list, the manifest, at the start and in both checks.
Runs with the FAKE executor (no simulation); a changed file is always a copy in a temporary folder."""
from __future__ import annotations

import json
import shutil

import pytest

import g6_compile as G
import g6_draws as GD
import g6_exec as X
import g6_fake_executor as F
import g6_go as GO
import g6_integrity as GI
import g6_rescore as RS
from test_d49_integrity import CODE, DEV, ENV, clean_git

FIELD = GD.PLANNER_DATA_FIELD


@pytest.fixture
def data(tmp_path, monkeypatch):
    """A copy of the three files; the program looks there."""
    root = tmp_path / "data"
    for f in GD.PLANNER_DATA:
        (root / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(GI.REPO / f, root / f)
    monkeypatch.setattr(GD, "DATA_ROOT", root)
    monkeypatch.setattr(RS, "_DATA_ROOT", root)
    return root


def change(root, f):
    (root / f).write_bytes((root / f).read_bytes() + b" ")


def start(tmp_path, doc, src, info, name="run"):
    out = tmp_path / name
    X.execute(out, doc, info, "abc123+smoke", ENV, "abc123", executor=F.FakeExecutor(src), code=CODE, log=lambda s: None, in_process=True, check_git=False,
              mem_available=lambda: 10.0, find_workers=lambda o: [], load_retry_sleep_s=0.0)
    return out


def both(tmp_path, doc, out):
    first = GI.integrity(out, registered=doc, plan_root=tmp_path / "plans", code=CODE, git=clean_git)
    return first[0], first[1], RS.rescore(out, doc, plan_root=tmp_path / "plans")["status"], RS.rescore(out, doc, plan_root=tmp_path / "plans")["problems"]


def test_the_values_are_those_of_the_files_and_both_checks_hold_the_same():
    assert len(GD.PLANNER_DATA) == 3 and GD.planner_data_now() == GD.PLANNER_DATA == RS._DATA and GD.planner_data_problems() == []
    assert set(GD.PLANNER_DATA) <= set(GI.pinned_code_files()) & set(GO.solve_files()) & set(GI.code_hashes())


@pytest.mark.parametrize("f", sorted(GD.PLANNER_DATA))
def test_a_file_changed_after_compiling_stops_the_start_and_a_finished_run_is_invalid(tmp_path, data, f):
    doc, src = F.d10_fixture_trials(tmp_path / "plans", DEV, 500000)
    doc, info = X.load_g6_trials(doc, base=tmp_path / "plans")
    out = start(tmp_path, doc, src, info)
    assert json.loads((out / "MANIFEST.json").read_text())[FIELD] == GD.PLANNER_DATA
    st, probs, st2, probs2 = both(tmp_path, doc, out)
    assert (st, probs, st2, probs2) == (None, [], "REPORTED", [])
    change(data, f)
    with pytest.raises(X.Refusal, match="data file of the planner"):
        start(tmp_path, doc, src, info, "second")
    assert not (tmp_path / "second").exists()
    st, probs, st2, probs2 = both(tmp_path, doc, out)
    assert st == st2 == "INVALID" and any(f in p for p in probs) and any(f in p for p in probs2)
    (data / f).unlink()
    assert both(tmp_path, doc, out)[0] == both(tmp_path, doc, out)[2] == "INVALID"


def test_a_list_or_a_summary_without_the_values_or_with_others_is_refused(tmp_path):
    doc, src = F.d10_fixture_trials(tmp_path / "plans", DEV, 500000)
    good, info = X.load_g6_trials(doc, base=tmp_path / "plans")
    out = start(tmp_path, good, src, info)
    for value in (None, {}, {**GD.PLANNER_DATA, "experiments/D22_face_reach/results/graph.json": "0" * 64}):
        bad = {**good, FIELD: value}
        with pytest.raises(X.Refusal, match=FIELD):
            start(tmp_path, bad, src, info, "second")
        st, _, st2, _ = both(tmp_path, bad, out)
        assert st == st2 == "INVALID" and GI.registered_list_sha256(bad) != GI.registered_list_sha256(good)
        p = tmp_path / "plans" / doc["compile_summaries"][0]["path"]                    # the summary itself, with a list that names its new hash
        s = json.loads(p.read_text())
        s["meta"][FIELD] = value
        p2 = p.with_name("other.json")
        p2.write_text(json.dumps(s))
        with pytest.raises(X.Refusal, match="not compiled with the pinned data files"):
            X.load_g6_trials({**doc, "compile_summaries": [{"path": p2.name, "sha256": GD._sha(p2.read_bytes())}]}, base=tmp_path / "plans")


def test_a_camera_list_needs_no_values_but_the_right_files(data):
    assert GD.planner_data_problems({"start_source": "camera"}) == [] == RS._planner_data({"start_source": "camera"}, {"start_source": "camera"})
    change(data, "experiments/D22_face_reach/results/reach.json")
    assert GD.planner_data_problems({"start_source": "camera"}) and RS._planner_data({"start_source": "camera"}, {"start_source": "camera"})


def test_nothing_is_compiled_with_another_file(tmp_path, data, monkeypatch, capsys):
    monkeypatch.setattr(G, "_tasks_from_args", lambda a: ([], [], []))
    monkeypatch.setattr(G, "other_g4_jobs", lambda: [])
    monkeypatch.setattr(G, "run_compile", lambda *a: 77)
    args = ["--specs", "x.json", "--keep", str(tmp_path / "k"), "--out", str(tmp_path / "s.json"), "--confirm-compile"]
    assert G.main(args) == 77
    change(data, "experiments/D28_g4_planner/results/coverage_coax_L6.json")
    assert G.main(args) == 2 and "coverage_coax_L6" in capsys.readouterr().err
