"""D53 T-2 (G-33 a): the G4 freeze pin, in throwaway WSL-git repositories (no MuJoCo; no checkout is touched)."""
from __future__ import annotations

import json
import shutil

import pytest

import d53_common as C
import d53_testutil as U
import g4_freeze_pin as CLI
from rubiknetic.g6 import g4_freeze as G4F

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git not on PATH")


@pytest.fixture
def repo(tmp_path):
    r = U.freeze_repo(tmp_path / "r")
    r["pin"] = G4F.make_pin(r["git"], r["freeze"], "P-900")
    r["log"] = (r["root"] / "docs" / "DECISION_LOG.md").read_text()
    return r


def _probs(r, log=True):
    return G4F.pin_problems(r["git"], r["pin"], r["log"] if log else None)


def test_frozen_paths_parse_matches_the_frozen_runner():
    import d49_readonly as RO
    src = (C.REPO / G4F.RUN_REL).read_text(encoding="utf-8")
    assert G4F.frozen_paths_from_source(src) == list(RO.g4_runner().FROZEN_PATHS)
    with pytest.raises(ValueError):
        G4F.frozen_paths_from_source("X = 1\n")


def test_pin_records_commit_paths_and_objects(repo):
    p = repo["pin"]
    assert p["commit"] == repo["freeze"] and p["decision"] == "P-900"
    assert p["frozen_paths"] == ["experiments/E9_scored_g4/run.py", "a/x.py", "pkg"]
    assert set(p["objects"]) == set(p["frozen_paths"]) and p["frozen_paths_sha256"] == G4F.paths_sha256(p["frozen_paths"])
    assert _probs(repo) == []


def test_non_frozen_change_is_accepted(repo):
    U.write(repo["root"], "other.txt", "changed\n")
    U.git(repo["root"], "commit", "-qam", "non-frozen change")
    assert _probs(repo) == []


def test_committed_frozen_change_is_refused(repo):
    U.write(repo["root"], "a/x.py", "X = 2\n")
    U.git(repo["root"], "commit", "-qam", "frozen change")
    assert any("changed since the freeze commit" in p and "a/x.py" in p for p in _probs(repo))


def test_uncommitted_change_and_stray_file_are_refused(repo):
    U.write(repo["root"], "pkg/m.py", "M = 2\n")
    assert any("uncommitted changes" in p for p in _probs(repo))
    U.git(repo["root"], "checkout", "--", "pkg/m.py")
    U.write(repo["root"], "pkg/stray.py", "S = 1\n")
    assert any("stray files" in p and "pkg/stray.py" in p for p in _probs(repo))


def test_frozen_path_list_change_at_head_is_refused(repo):
    U.write(repo["root"], G4F.RUN_REL, U.RUN_SRC.replace('    "pkg",\n', '    "pkg",\n    "other.txt",\n'))
    U.git(repo["root"], "commit", "-qam", "list grows")
    probs = _probs(repo)
    assert any("at HEAD differ from the pinned list" in p for p in probs)


def test_rewritten_pin_is_refused(repo):
    bad = json.loads(json.dumps(repo["pin"]))
    bad["objects"]["a/x.py"] = "0" * 40
    assert any("object ids differ" in p for p in G4F.pin_problems(repo["git"], bad, repo["log"]))
    bad = json.loads(json.dumps(repo["pin"]))
    bad["frozen_paths"] = bad["frozen_paths"][:2]
    assert any("frozen_paths_sha256 does not match" in p for p in G4F.pin_problems(repo["git"], bad, repo["log"]))
    for k, v in (("commit", "abc"), ("decision", "900"), ("schema", "x")):
        assert G4F.pin_problems(repo["git"], {**repo["pin"], k: v}, repo["log"])


def test_commit_not_ancestor_or_missing_is_refused(repo):
    root = repo["root"]
    U.git(root, "checkout", "-q", "--orphan", "other")
    U.git(root, "commit", "-q", "-m", "unrelated history")
    assert any("not an ancestor of HEAD" in p for p in _probs(repo, log=False))
    U.git(root, "checkout", "-q", "main")
    bad = {**repo["pin"], "commit": "1" * 40}
    assert any("does not exist" in p for p in G4F.pin_problems(repo["git"], bad))


def test_decision_row_must_be_a_g4_sign_off_quoting_the_full_commit(repo):
    p, c = repo["pin"], repo["pin"]["commit"]

    def probs(row):
        return G4F.pin_problems(repo["git"], p, row)
    assert any("is not a row" in x for x in probs("| P-1 | G4 |\n"))
    assert any("not a G4 sign-off row" in x for x in probs(f"| P-900 | G6 freeze commit {c} |"))
    assert any("not a G4 sign-off row" in x for x in probs(f"| P-900 | G4 NOT signed off; freeze commit {c} |"))
    assert any("not a G4 sign-off row" in x for x in probs(f"| P-900 | G4 pilot at {c}; freeze commit {c} |"))
    assert any("does not quote the freeze commit" in x for x in probs("| P-900 | G4 signed off; freeze commit abc |"))
    assert any("in full" in x for x in probs(f"| P-900 | G4 signed off; freeze commit {c[:10]} |"))
    assert any("in full" in x for x in probs(f"| P-900 | G4 signed off at {c} |"))          # no 'freeze commit'
    assert probs(f"| P-900 | G4 signed off; freeze commit {c} |") and probs(U.signoff_row("P-900", c).replace(c, f"`{c}`"))      # near the agreed text is not enough
    good = U.signoff_row("P-900", c)
    assert probs(good) == [] and probs(good + f"\n| P-901 | **G4 sign-off record: the fields of docs/VALIDATION_PLAN.md for row P-900.** open items: none | **RECORDED** |") == []
    late = good + "\n| P-901 | **P-900 is superseded** | x |"                             # another row never takes it back; it is a warning
    assert probs(late) == [] and len(G4F.signoff_warnings(late)) == 1 and G4F.signoff_warnings(good + "\n| P-902 | a row about something else | x |") == []
    assert probs(good.replace("| **G4", "| WITHDRAWN **G4"))                               # its own row does
    assert any("no longer the last" in x for x in probs(good + "\n" + U.signoff_row("P-901", "1" * 40)))      # a newer freeze needs a newer pin


def test_ignored_pycache_is_information_only(repo):
    """L3: only a __pycache__ entry is exempt (Python loads it only for its existing source)."""
    root = repo["root"]
    U.write(root, ".gitignore", "__pycache__/\n*.pyc\n")
    U.git(root, "add", ".gitignore")
    U.git(root, "commit", "-qm", "ignore bytecode")
    (root / "pkg" / "__pycache__").mkdir()
    (root / "pkg" / "__pycache__" / "m.cpython-312.pyc").write_bytes(b"\x00" * 16)
    assert _probs(repo) == []
    (root / "pkg" / "n.pyc").write_bytes(b"\x00" * 16)                         # sourceless, in a frozen folder
    assert any("stray files" in x and "pkg/n.pyc" in x for x in _probs(repo))


def test_import_folder_check(repo):
    """L3 (related): importable files in the adapter's import folder that are not frozen and are new, ignored or
    changed since the freeze are refused; data files and __pycache__ are not."""
    root, c = repo["root"], repo["freeze"]
    frozen = repo["pin"]["frozen_paths"]
    assert G4F.import_dir_problems(repo["git"], c, "pkg", frozen) == []
    U.write(root, "pkg/results/out.json", "{}\n")
    U.write(root, "pkg/__pycache__/m.cpython-312.pyc", "x")
    assert G4F.import_dir_problems(repo["git"], c, "pkg", frozen) == []
    U.write(root, "pkg/shadow.py", "S = 1\n")
    assert any("pkg/shadow.py" in x for x in G4F.import_dir_problems(repo["git"], c, "pkg", frozen))
    U.git(root, "add", "pkg/shadow.py")
    U.git(root, "commit", "-qm", "tracked but not frozen, after the freeze")
    assert any("pkg/shadow.py" in x for x in G4F.import_dir_problems(repo["git"], c, "pkg", frozen))
    assert G4F.import_dir_problems(repo["git"], c, "pkg", frozen + ["pkg/shadow.py"]) == []


def test_git_failure_fails_closed(repo, tmp_path):
    (tmp_path / "empty").mkdir()
    probs = G4F.pin_problems(G4F.git_runner(tmp_path / "empty"), repo["pin"])
    assert probs and ("cannot verify" in probs[0] or "does not exist" in probs[0])


def test_manifest_entry_and_resume(repo):
    e = G4F.manifest_entry(repo["pin"])
    assert set(e) == set(G4F.ENTRY_FIELDS) and G4F.resume_problems(e, repo["pin"]) == []
    assert G4F.resume_problems({**e, "commit": "x"}, repo["pin"]) and G4F.resume_problems(None, repo["pin"])


def test_cli_record_then_check(repo, tmp_path, capsys):
    root, pin = repo["root"], tmp_path / "pin.json"
    assert CLI.main(["--repo", str(root), "record", "--commit", repo["freeze"][:10], "--decision", "P-900",
                     "--out", str(pin)]) == 0
    assert json.loads(pin.read_text())["commit"] == repo["freeze"]
    assert CLI.main(["--repo", str(root), "record", "--commit", repo["freeze"], "--decision", "P-900",
                     "--out", str(pin)]) == 2                                  # never overwritten
    assert CLI.main(["--repo", str(root), "check", "--pin", str(pin)]) == 0
    U.write(root, "a/x.py", "X = 3\n")
    assert CLI.main(["--repo", str(root), "check", "--pin", str(pin)]) == 2
    assert "uncommitted" in capsys.readouterr().err
    assert CLI.main(["--repo", str(root), "check", "--pin", str(tmp_path / "none.json")]) == 2


def test_cli_record_refuses_a_row_without_the_commit(tmp_path):
    r = U.freeze_repo(tmp_path / "r2")
    log = r["root"] / "docs" / "DECISION_LOG.md"
    log.write_text(log.read_text().replace(r["freeze"], "deadbeef" * 5))
    U.git(r["root"], "commit", "-qam", "row without the commit")
    assert CLI.main(["--repo", str(r["root"]), "record", "--commit", r["freeze"], "--decision", "P-900",
                     "--out", str(tmp_path / "p.json")]) == 2
    assert not (tmp_path / "p.json").exists()


def test_no_pin_file_exists_in_the_tools_folder():
    """G4 is not signed off: the real pin is never written by this lane."""
    assert not CLI.PIN_FILE.exists()


def test_the_launcher_and_python_read_odd_characters_alike():
    """Wide and other spaces, the old long s, a vertical tab: the second row counts for both or for neither (review F6)."""
    import os
    import re
    import subprocess
    sh = (C.D49 / "s1_compile.sh").read_text(encoding="utf-8")
    rule = re.search(r"^AGREED=.*?^signoff_of\(\) \{.*?^\}$", sh, re.M | re.S).group(0)
    good = ("| P-900 | **G4 signed off; freeze commit " + "a" * 40 + ".** G4 SIGNED OFF: PASS in simulation (c1 one-layer receives only, narrowed after PR2), "
            "with the limitations of the G4 report | **APPROVED (USER DECISION 2027-01-01)** |")
    seen = []
    for odd in ("G4 signed off", "G4\tsigned off", "G4 signed off", "G4 signed off", "　G4 signed off", "G4 ſigned off", "G4\x0bsigned off", "G4\x0csigned off", "G٤ signed off"):
        text = good + f"\n| P-901 | **{odd} again** |\n"
        python = not G4F.signoff_problems(text, "G4", "P-900", "a" * 40)
        for lang in ("C", "C.UTF-8"):
            r = subprocess.run(["bash"], input=f"{rule}\nT=$(cat <<'END_X'\n{text}END_X\n)\nsignoff_of <<< \"$T\" > /dev/null 2>&1 && echo 1 || echo 0".encode(),
                               capture_output=True, timeout=30, env={**os.environ, "LC_ALL": lang})
            assert (r.stdout.strip() == b"1") == python, (odd, lang)
        seen.append(python)
    assert seen[:2] == [False, False] and True in seen
