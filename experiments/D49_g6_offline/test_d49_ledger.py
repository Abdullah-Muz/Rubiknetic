"""D49 C11: SHA-256 ledger of record arrays (build / verify / check-records / CLI). The D10 arrays are only read."""
from __future__ import annotations

import json
import os

import pytest

import d49_readonly as RO
from rubiknetic.g6 import ledger as L

D10 = RO.REPO / "experiments" / "E9_scored_g4" / "pilot_d10" / "run" / "results" / "D10"


def _archive(tmp_path):
    a = tmp_path / "archive"
    (a / "sub").mkdir(parents=True)
    (a / "x.trace.npz").write_bytes(b"trace-bytes")
    (a / "sub" / "y.signals.npz").write_bytes(b"signal-bytes" * 1000)
    (a / "note.txt").write_text("not an array")
    return a


def test_build_and_verify_ok(tmp_path):
    a = _archive(tmp_path)
    led = L.build_ledger(a)
    assert set(led["files"]) == {"x.trace.npz", "sub/y.signals.npz"}
    assert led["n_files"] == 2 and led["total_bytes"] == 11 + 12000
    assert L.ledger_problems(json.loads(L.dumps(led))) == []
    r = L.verify(a, led)
    assert r["ok"] and r["n_ok"] == 2


def test_verify_detects_changes(tmp_path):
    a = _archive(tmp_path)
    led = L.build_ledger(a)
    (a / "x.trace.npz").write_bytes(b"trace-BYTES")                 # same size, different content
    r = L.verify(a, led)
    assert not r["ok"] and r["sha256_mismatch"] == ["x.trace.npz"]
    (a / "x.trace.npz").write_bytes(b"short")
    assert L.verify(a, led)["size_mismatch"] == ["x.trace.npz"]
    (a / "x.trace.npz").unlink()
    assert L.verify(a, led)["missing"] == ["x.trace.npz"]
    (a / "z.npz").write_bytes(b"new")
    assert "z.npz" in L.verify(a, led)["extra"]
    assert L.verify(tmp_path / "nope", led)["ok"] is False


def test_symlink_refused(tmp_path):
    a = _archive(tmp_path)
    try:
        os.symlink(a / "x.trace.npz", a / "link.npz")
    except OSError:
        pytest.skip("symlinks not available")
    with pytest.raises(ValueError):
        L.build_ledger(a)


def test_malformed_ledgers():
    assert L.ledger_problems([]) == ["ledger is not an object"]
    bad = {"ledger_version": 1, "algorithm": "sha256", "n_files": 1, "files": {"../x.npz": {"sha256": "0" * 64,
                                                                                          "bytes": 1}}}
    assert any("relative path" in p for p in L.ledger_problems(bad))
    bad2 = {"ledger_version": 1, "algorithm": "md5", "n_files": 2, "files": {"a.npz": {"sha256": "x"}}}
    assert len(L.ledger_problems(bad2)) == 3


def test_d10_record_hashes_match_ledger(tmp_path):
    """The D10 records' own array_files sha256 (written by the G4 runner) agree with a ledger built from the
    committed arrays: two independent hash sources, read-only."""
    led = L.build_ledger(D10)
    assert led["n_files"] == 12
    r = L.check_records(D10, led)
    assert r["ok"] and r["arrays_checked"] == 12 and r["records_without_arrays"] == []
    led["files"]["s28145.trace.npz"]["sha256"] = "0" * 64
    r = L.check_records(D10, led)
    assert not r["ok"] and len(r["problems"]) == 1


def test_cli(tmp_path, capsys):
    a = _archive(tmp_path)
    out = tmp_path / "LEDGER.json"
    assert L.main(["build", str(a), "--out", str(out), "--note", "test"]) == 0
    assert L.main(["build", str(a), "--out", str(out)]) == 2          # never overwrites a ledger
    assert L.main(["verify", str(a), "--ledger", str(out)]) == 0
    capsys.readouterr()
    assert L.main(["sha256sum", "--ledger", str(out)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 2 and all(len(x.split("  ")[0]) == 64 for x in lines)
    (a / "x.trace.npz").write_bytes(b"tampered!!!")
    assert L.main(["verify", str(a), "--ledger", str(out)]) == 1
    assert L.main(["verify", str(a), "--ledger", str(tmp_path / "missing.json")]) != 0
    assert L.main(["bogus"]) == 2
