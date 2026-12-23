"""After the scored run: does every sealed note of tools/scored_ledger_beacon.sh match a beginning of the final files?
(PROPOSAL; not a frozen path.) Written 2026-12-23 while PR3's start 3 ran, before any PR3 record was opened, after the
closure check of the crash-rule review (question 4: seal the beacon's notes, publish the secret after the run).

STARTS.txt and LEDGER.txt are append-only, so every earlier state of each is its first i whole lines. For each note
"UTC SEAL" of the beacon file (GitHub's copy, branch g4-scored-evidence) this tries every pair (i, j) of beginnings
of the final STARTS.txt and LEDGER.txt and reports the pair whose seal SHA-256("SECRET UTC STATE") equals SEAL. A note
that matches no pair, or a pair with fewer lines than an earlier note's, shows that a line was removed or changed (or
that a file was changed in place while the beacon read it; see the beacon's header): it is reported, not explained.
Reads the two files, the beacon file and the secret only; no record is opened. Writes nothing.

  python -B tools/check_ledger_beacon.py --results experiments/E9_scored_g4/results \
      --beacon <evidence worktree>/scored_run/LEDGER_BEACON.txt --secret /mnt/c/dev/g4_scored_evidence/BEACON_SECRET
Exit codes: 0 every note matches, in order; 1 a note matches nothing or goes back; 2 unusable input.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

NOTE_RE = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ) ([0-9a-f]{64})$")


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def prefixes(path: Path, name: str) -> list[str]:
    """The state text of the first i whole lines, for i = 0 .. the number of whole lines."""
    raw = path.read_bytes() if path.is_file() else b""
    lines = raw.splitlines(keepends=True)
    if lines and not lines[-1].endswith(b"\n"):
        lines = lines[:-1]
    out, acc = [f"{name} 0 -"], b""
    for i, x in enumerate(lines, 1):
        acc += x
        out.append(f"{name} {i} {_sha(acc)}")
    return out


def check(results: Path, beacon: Path, secret: str) -> tuple[int, list[dict], dict]:
    if not re.fullmatch(r"[0-9a-f]{64}", secret):
        raise ValueError("the secret is not one 64-digit hex number")
    ps, pl = prefixes(results / "STARTS.txt", "STARTS.txt"), prefixes(results / "LEDGER.txt", "LEDGER.txt")
    notes = beacon.read_text(encoding="utf-8").splitlines()
    rc, out, last = 0, [], (0, 0)
    for n, x in enumerate(notes, 1):
        m = NOTE_RE.match(x)
        if not m:
            raise ValueError(f"beacon line {n} is not 'UTC SEAL'")
        hit = next(((i, j) for i, s in enumerate(ps) for j, l in enumerate(pl)
                    if _sha(f"{secret} {m[1]} {s} {l}".encode()) == m[2]), None)
        r = {"line": n, "utc": m[1], "starts_lines": None if hit is None else hit[0],
             "ledger_lines": None if hit is None else hit[1]}
        if hit is None:
            r["status"], rc = "MATCHES NO BEGINNING of the final files", 1
        elif hit[0] < last[0] or hit[1] < last[1]:
            r["status"], rc = f"GOES BACK from {last}", 1
        else:
            r["status"], last = "OK", hit
        out.append(r)
    return rc, out, {"starts_lines": len(ps) - 1, "ledger_lines": len(pl) - 1}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--results", required=True)
    ap.add_argument("--beacon", required=True, help="LEDGER_BEACON.txt as pushed (branch g4-scored-evidence)")
    ap.add_argument("--secret", required=True, help="the beacon's SECRET_FILE, published after the run")
    a = ap.parse_args(argv)
    try:
        secret = Path(a.secret).read_text(encoding="utf-8").splitlines()[0].strip()
        rc, out, final = check(Path(a.results), Path(a.beacon), secret)
    except (OSError, ValueError, IndexError) as e:
        print(f"UNUSABLE: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    for r in out:
        print(f"{r['utc']}: STARTS {r['starts_lines']} LEDGER {r['ledger_lines']}: {r['status']}")
    print(f"final: STARTS.txt {final['starts_lines']} lines, LEDGER.txt {final['ledger_lines']} lines; "
          f"{len(out)} note(s); " + ("every note matches, in order" if rc == 0 else "NOT consistent: see above"))
    return rc


if __name__ == "__main__":
    sys.exit(main())
