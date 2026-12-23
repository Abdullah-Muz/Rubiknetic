"""D58: ruling V8 (experiments/D58_pr3_rca/PR3_CRASH_EXCEPTION_BEFORE_READING.md, item 2), the one implementation.

WRITTEN 2026-12-23 AFTER PR3's START 2 WAS KILLED (00:57:19Z) AND BEFORE ANY PR3 RECORD WAS OPENED; revised the same day
after the independent review and its closure check (docs/REVIEW_V8_TOOLS_2026-12-23.md, ff1df8c8 and 7e685880), while
start 3 ran, still before any PR3 record was opened. PROPOSAL until the review closes. It loosens a rule after launch
(V2) for this one event only, as the user decided before any result was seen.

Used by this project's own reading layer only (tools/post_pr3_lib.py `reading`, and fill_brief.py's own reading, which
must agree with it); the committed D36 report is never changed and its FAIL of the kill-and-resume check is shown
beside the waiver in every output.

Exactly two items of the D36 kill-and-resume check (round2.py) may be waived, and only when ALL of these hold
(`assess`), read from the D36 report (sections b_kill_resume, h_round2) and the start logs folder LOGS:
  W1  the check's overall state is FAIL, the two items WAIVED are its only FAIL items and every other item is PASS;
  W2  exactly one further start, k = 3: the report's start logs and STARTS.txt starts are exactly 1, 2, 3, and LOGS
      holds exactly start1.log, start2.log, start3.log;
  W3  start 2 exited with 3 and exactly one INTERRUPTED line of start2.log names BrokenProcessPool;
  W4  start 1 exited with 3 (the planned stop), start 3 with 0, start 3 has no INTERRUPTED line, and each start log
      has exactly one "start<k> exit N" line of its own. INFERENCE (from V8 item 5, no second event): another exit of
      start 3, or none (it died), is a second event that V8 does not cover;
  W6  start 3 ran at the launch commit (LOGS/HEAD_at_launch.txt) and every start has a clean frozen tree (STARTS.txt
      frozen_porcelain, report section b; V8 item 1). Starts 1 and 2 are run_pilot.sh's own and may name a later
      commit with the frozen paths unchanged, as PR2's start 2 did (its runner checks the frozen paths);
  W7  the recorded tours stay as they are, in the runner's own ledger form (run.py apply_resume; PR2's committed
      LEDGER.txt): s28163 by start 2 with reconciled true (start 2 reconciled start 1's record), s28164 by start 2
      with reconciled false, s28165-s28172 by start 3 with reconciled false, each once;
  W5  every other item of the reading passes (the caller computes it); a failing tour fails PR3 whatever V8 says (V7);
  C   the cause file (experiments/D58_pr3_rca/PR3_V8_CAUSE.json, committed on g4-post-pr3-plan) reads "external
      confirmed" by `classify` and was written and committed before start 3 ended (`cause_state`).
Decisions: WAIVED (all hold: the reading may be PASS); CAUSE_NOT_CONFIRMED (W1-W7 hold, the cause reads
"unconfirmed" or the file is missing or unusable: UNDECIDABLE, never PASS); CAUSE_LATE (W1-W7 hold, external, but written
or committed at or after the end of start 3, committed before it was written, or changed since its commit: UNDECIDABLE,
never PASS); INTERNAL_V2 (the cause reads "internal": V2, FAIL); NOT_APPLICABLE (W1-W7 do not all hold: V2, FAIL).

The cause file holds what a person copied, never what a person judged: the raw kernel-log lines and their source. The
tool reads the process name, sizes and times from the raw lines itself (`classify`); a typed status, size or share is
refused (an unknown key). Written by `write-cause`, checked by `check-cause` (runbook list F step 2):
  {"ruling": "V8", "event": "PR3 start 2 killed 2026-12-23T00:57:19Z", "written_utc": "<set by write-cause>",
   "read_by": "<who read the log>", "ledger_lines_when_written": <line count of LEDGER.txt, set by write-cause> | null,
   "kernel_log": {"source": "<dmesg -T / /var/log/kern.log>", "command": "<the exact command>",
                  "clock_offset_s": <printed time minus UTC, in seconds>, "clock_basis": "<how it was found>",
                  "lines": ["<raw lines, as printed>"]},
   "notes": ["<free text, never judged>"]}
`classify` (the user's criteria, 2026-12-23, fixed before anyone read kern.log for the crash time): within WINDOW_S of
the crash, after the stated clock correction, a worker-size line is a "Killed process" line of a python with total-vm
900,000-1,500,000 kB and oom_score_adj 0 when printed (the rule in the exception file, 39721c3b) (PR3's tour worker measured VmSize 1,127,680 kB, oom_score_adj 0; the
other project's helpers about 128,788 kB, oom_score_adj 1000);
  internal           a worker-size line (as in external confirmed, total-vm 900,000-1,500,000 kB) with more than
                     INSIDE_MB (anon-rss plus its swapents from the logged process table; arithmetically it cannot occur,
                     since memory plus swap stays within total-vm), or a python crash line (segfault, traps:, general
                     protection) in the window whose process fits PR3's worker (same pid as a matching kill, or a table row
                     of a python with total-vm in range and oom_score_adj 0); any other python crash line is printed
                     and reads "unconfirmed" (closure check 2, B2). A larger python is "unconfirmed", as the rule is
                     written (39721c3b);
  external confirmed a worker-size line with total-vm at most 1,500,000 kB and at most INSIDE_MB (any smaller size: part
                     of the worker may have been in swap), no python crash line in the lines given (the reason names
                     the log searched: kern.log alone cannot show the absence of a CaptureCrash line), and other
                     processes held most of the memory: from the kernel's process table logged with that kill (rss
                     plus swapents), else from the main session's measurements before the crash (MEASURED, cited as
                     such); several such lines: the one nearest before 00:57:19Z is used and all are listed;
  unconfirmed        anything else, including kills of helper-size processes only ("only helper-size processes
                     killed").
Crash words count only in raw kernel lines, never in notes. Windows line ends are accepted everywhere.

  python -B v8.py check-cause FILE      prints the reading of FILE (exit 0 external confirmed, 1 unconfirmed,
                                        2 internal, 3 unusable); uses nothing from PR3
  python -B v8.py write-cause (--kern-log COPY_OF_KERN_LOG [--local-offset -05:00] | --lines RAW --clock-offset-s N
                              --clock-basis TEXT --source TEXT) --command TEXT --read-by WHO [--ledger LEDGER.txt]
                              [--note TEXT] --out FILE
                                        with --kern-log only the window's out-of-memory events (with their process
                                        tables) and crash lines are copied, the host name masked (extract_kern_log)
                                        writes FILE (never overwrites; never under pilot_r2/ or pilot_r3/; counts the
                                        ledger's lines without reading their content), then prints check-cause
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

WAIVED = ("one scripted resume only (no start k >= 3)", "start 2 ended with exit 0")
CAUSE_REL = "experiments/D58_pr3_rca/PR3_V8_CAUSE.json"       # committed on g4-post-pr3-plan as early as possible
GIT_REF = "g4-post-pr3-plan"
CRASH_UTC = "2026-12-23T00:57:19Z"
EVENT = "PR3 start 2 killed 2026-12-23T00:57:19Z"
WINDOW_S = 300                                                   # 5 minutes either side, after the clock correction
INSIDE_MB = 1536                                                 # only a size above 1.5 GB points inside
MEASURED = ("main session measurements before the crash (cited, not from the kernel log): at 00:49:04Z 422 "
            "polypanda_v43train helper processes with a summed RSS of 19,550 MB (shared pages counted repeatedly) and "
            "PR3's worker at 662 MB; at 00:52:10Z 561 helpers, 343 MB available, 2,578 MB of swap free")
MEASURED_MB = {"others": 19550, "pr3_worker": 662}
KEYS = {"ruling", "event", "written_utc", "read_by", "ledger_lines_when_written", "kernel_log", "notes"}
KL_KEYS = {"source", "command", "clock_offset_s", "clock_basis", "lines"}
# crash words; "CaptureCrash" added 2026-12-23 (review of the crash rules, finding 1: on this machine WSL reports a
# crash as "WSL (… - CaptureCrash): Capturing crash for pid: N, executable: !usr!bin!python3.12, signal: 11", with no
# segfault line). The process id there is WSL's, not the kernel's, so such a line never ties to a kill line and reads
# "unconfirmed" (printed). FACT (coordinator, d4d4fe76): the kern.log copy holds no CaptureCrash line, and the
# committed PR3_V8_CAUSE.json none (grep), so its reading is unchanged (check-cause run
# 2026-12-23: "external confirmed", pid 4980, 00:57:11Z, 623.7 MB).
CRASH_RE = re.compile(r"segfault|traps:|general protection|CaptureCrash", re.I)
KILL_RE = re.compile(r"Killed process (\d+) \(([^)]*)\)(?:.*?total-vm:\s*(\d+)\s*kB)?.*?anon-rss:\s*(\d+)\s*kB"
                     r"(?:.*?oom_score_adj:\s*(-?\d+))?")
IDENTITY = ("The kernel log shows that a python process of the worker's size was killed for lack of memory at the time "
            "of the crash. That it was PR3's worker is an inference from name, size and time. The process number cannot "
            "be matched, and other projects on this machine run python processes of the same size. The main session "
            "measured PR3's worker at 00:49:04Z: 622 MB of its own memory (FACT, cited).")
WORKER_VM_KB = (900_000, 1_500_000)     # PR3's tour worker: VmSize 1,127,680 kB, VmPeak 1,173,212 kB (04:25:54Z, FACT)
TIME_RE = r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ"
MONTHS = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
D36_FAIL_NOTE = ("the D36 report's own kill-and-resume check stays FAIL (round2.py, unchanged): "
                 "items waived by V8 only in this reading layer")


def _utc(s: str) -> dt.datetime:
    return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")


def _z(t: dt.datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def normalised(path) -> bytes | None:
    """The file's bytes without a byte-order mark and with LF line ends (git may commit CRLF as LF)."""
    try:
        b = Path(path).read_bytes()
    except (OSError, TypeError):
        return None
    return (b[3:] if b.startswith(b"\xef\xbb\xbf") else b).replace(b"\r\n", b"\n")


def sha256_or_none(path) -> str | None:
    b = normalised(path)
    return None if b is None else hashlib.sha256(b).hexdigest()


def _no_dupes(pairs):
    keys = [k for k, _ in pairs]
    d = sorted({k for k in keys if keys.count(k) > 1})
    if d:
        raise ValueError(f"repeated key(s) {d}")
    return dict(pairs)


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def load_cause(path) -> tuple[dict | None, str]:
    """(cause dict, '') if the file is usable, else (None, reason). Never raises."""
    if path is None:
        return None, "no cause file given"
    p = Path(path)
    if "pilot_r2" in p.parts or "pilot_r3" in p.parts:
        return None, f"{p} lies under pilot_r2/ or pilot_r3/"
    b = normalised(p) if p.is_file() else None
    if b is None:
        return None, f"no cause file ({p})"
    try:
        d = json.loads(b.decode("utf-8"), object_pairs_hook=_no_dupes)
    except (UnicodeDecodeError, ValueError) as e:
        return None, f"{p} is not usable JSON ({e})"
    if not isinstance(d, dict) or d.get("ruling") != "V8":
        return None, f"{p} is not a V8 cause file"
    kl = d.get("kernel_log")
    extra = sorted(set(d) - KEYS) + (sorted(f"kernel_log.{k}" for k in set(kl) - KL_KEYS) if isinstance(kl, dict)
                                     else [])
    if extra:
        return None, (f"{p}: unknown keys {extra} (a typed status, size, time or share is not accepted: the tool "
                      f"reads them from the raw kernel lines)")
    if d.get("event") != EVENT:
        return None, f"{p}: event {d.get('event')!r} is not {EVENT!r}"
    w = str(d.get("written_utc") or "")
    if not re.fullmatch(TIME_RE, w) or w < CRASH_UTC:
        return None, f"{p}: written_utc {d.get('written_utc')!r} is missing or before the crash ({CRASH_UTC})"
    if not str(d.get("read_by") or "").strip():
        return None, f"{p}: read_by (who read the kernel log) is missing"
    if not isinstance(kl, dict) or not _num(kl.get("clock_offset_s")) or not str(kl.get("clock_basis") or "").strip() \
            or not str(kl.get("source") or "").strip() or not isinstance(kl.get("lines"), list) \
            or not all(isinstance(x, str) for x in kl["lines"]):
        return None, f"{p}: kernel_log needs source, clock_offset_s (a number), clock_basis and lines (strings)"
    lc = d.get("ledger_lines_when_written")
    if lc is not None and not (isinstance(lc, int) and not isinstance(lc, bool) and lc >= 0):
        return None, f"{p}: ledger_lines_when_written {lc!r} is not a line count"
    return d, ""


def line_time(x: str) -> dt.datetime | None:
    """The time printed at the start of a kernel-log line, as UTC if a zone is printed, else as printed (ISO 8601,
    `dmesg -T` '[Tue Dec 23 00:57:02 2026]', or syslog 'Dec 23 00:57:02')."""
    x = re.sub(r"^\d+[:-](?=\d{4}-|\w{3} |\[)", "", x.rstrip("\r"))       # a "NNN:" prefix of grep -n
    m = re.match(r"(\d{4}-\d\d-\d\d)[T ](\d\d:\d\d:\d\d)(?:[.,]\d+)?(Z|[+-]\d\d:?\d\d)?", x)
    if m:
        t = dt.datetime.fromisoformat(f"{m[1]}T{m[2]}")
        if m[3] and m[3] != "Z":
            sign = 1 if m[3][0] == "+" else -1
            t -= sign * dt.timedelta(hours=int(m[3][1:3]), minutes=int(m[3][-2:]))
        return t
    m = re.match(r"\[(?:\w{3} )?(\w{3}) +(\d+) (\d\d):(\d\d):(\d\d) (\d{4})\]", x)
    if m and m[1] in MONTHS:
        return dt.datetime(int(m[6]), MONTHS[m[1]], int(m[2]), int(m[3]), int(m[4]), int(m[5]))
    m = re.match(r"(\w{3}) +(\d+) (\d\d):(\d\d):(\d\d) ", x)
    if m and m[1] in MONTHS:
        return dt.datetime(int(CRASH_UTC[:4]), MONTHS[m[1]], int(m[2]), int(m[3]), int(m[4]), int(m[5]))
    return None


def searched(kl: dict) -> str:
    """Which log the crash-line search covered (closure check of the crash rules, item 3, 2026-12-23, written while
    PR3's start 3 ran, before any PR3 record was opened). `FACT` (0c645d44): WSL writes its CaptureCrash lines with
    the facility "user"; they are in dmesg and /var/log/syslog, never in /var/log/kern.log, so a search of kern.log
    alone does not show that there was no such line."""
    src = str(kl.get("source") or "")
    low = src.lower()
    out = f"no python crash line in the lines given (searched: {src})"
    if "kern.log" in low and "syslog" not in low and "dmesg" not in low:
        out += ("; kern.log never holds WSL's CaptureCrash lines (user messages: dmesg and /var/log/syslog only), so "
                "this does not show that there was none")
    return out


def classify(d: dict) -> dict:
    """The cause, read from the raw lines (see the module text): {status, reason, kills, victim, shares, ...}."""
    kl = d["kernel_log"]
    off = dt.timedelta(seconds=kl["clock_offset_s"])
    crash = _utc(CRASH_UTC)
    kills, crashes, table, cols, untimed, rows_seen = [], [], None, None, [], {}
    for x in (str(y).rstrip("\r\n") for y in kl["lines"]):
        t = line_time(x)
        tu = None if t is None else t - off
        near = tu is not None and abs((tu - crash).total_seconds()) <= WINDOW_S
        h = re.search(r"\[\s*pid\s*\]\s+(.*)$", x)
        if h:                                                  # the process table printed before a kill
            cols, table = h[1].split(), {}
            continue
        r = re.search(r"\[\s*(\d+)\]\s+(.*)$", x)
        if r and cols and table is not None and len(r[2].split()) == len(cols):
            table[r[1]] = dict(zip(cols, r[2].split()))
            rows_seen[r[1]] = table[r[1]]
            continue
        k = KILL_RE.search(x)
        if (k or CRASH_RE.search(x)) and t is None:              # review B1: e.g. a line number in front
            untimed.append(x)
        if k:
            row = (table or {}).get(k[1])
            swap_kb = 4 * int(row["swapents"]) if row and str(row.get("swapents", "")).isdigit() else None
            vm, adj = (int(k[3]) if k[3] else None), (int(k[5]) if k[5] is not None else None)
            kills.append({"pid": k[1], "name": k[2], "total_vm_kb": vm, "anon_rss_kb": int(k[4]),
                          "oom_score_adj": adj, "swap_kb": swap_kb,
                          "size_mb": round((int(k[4]) + (swap_kb or 0)) / 1024, 1), "time_utc": tu and _z(tu),
                          "near": near, "line": x, "table": dict(table or {}),
                          "matches": (near and "python" in k[2].lower() and vm is not None
                                      and WORKER_VM_KB[0] <= vm <= WORKER_VM_KB[1] and adj in (None, 0))})
            table, cols = None, None
        elif CRASH_RE.search(x) and "python" in x.lower() and near:
            crashes.append(x)
    out = {"window": f"{_z(crash - dt.timedelta(seconds=WINDOW_S))} .. {_z(crash + dt.timedelta(seconds=WINDOW_S))}",
           "clock_offset_s": kl["clock_offset_s"],
           "kills": [{k: v for k, v in x.items() if k != "table"} for x in kills],
           "python_crash_lines": crashes, "victim": None, "shares": None}
    near = [x for x in kills if x["near"]]
    big = [x for x in near if x["matches"] and x["size_mb"] > INSIDE_MB]     # rule: "such a line with more than 1.5 GB"
    py = [x for x in near if x["matches"] and x["size_mb"] <= INSIDE_MB]
    out["matching_kills"] = [{k: v for k, v in x.items() if k != "table"} for x in big + py]
    if untimed:
        out.update(status="unconfirmed", reason=(f"{len(untimed)} kill or crash line(s) without a readable time at the "
                                                 f"start (copy the lines as printed, without line numbers): "
                                                 f"{untimed[0][:120]}"))
        return out
    # review B2: a crash line reads "internal" only if its process fits PR3's worker (name python, total-vm in range,
    # oom_score_adj 0 in a logged process table, or a matching kill of the same pid); otherwise it is printed and the
    # cause stays unconfirmed (the rule's "external confirmed" needs no python crash line)
    def fits(pid):
        r = rows_seen.get(pid)
        if any(x["pid"] == pid for x in big + py):
            return True
        return bool(r) and "python" in r.get("name", "").lower() and str(r.get("total_vm", "")).isdigit() and \
            WORKER_VM_KB[0] <= 4 * int(r["total_vm"]) <= WORKER_VM_KB[1] and r.get("oom_score_adj", "0") == "0"
    tied = [c for c in crashes if any(fits(m) for m in re.findall(r"\[(\d+)\]|pid[ =:]+(\d+)", c) for m in m if m)]
    if big or tied:
        out.update(status="internal", reason=(
            f"a python process of {big[0]['size_mb']} MB (> {INSIDE_MB} MB) was killed at {big[0]['time_utc']}"
            if big else f"a python crash line of a process of PR3's worker size stands at that time: {tied[0][:160]}"))
        return out
    if crashes:
        out.update(status="unconfirmed", reason=(
            f"{len(crashes)} python crash line(s) in the window, not tied to a process of PR3's worker size (printed, "
            f"not decisive; the rule's 'external confirmed' needs none): {crashes[0][:160]}"
            + (f"; matching kill(s): {[x['pid'] + ' ' + x['time_utc'] for x in py]}" if py else "")))
        return out
    if not py:
        seen = [f"{x['name']} total-vm {x['total_vm_kb']} kB oom_score_adj {x['oom_score_adj']} at {x['time_utc']}"
                for x in near]
        why = ("no process killed for lack of memory" if not near else
               "only helper-size processes killed" if not any(
                   "python" in x["name"].lower() and (x["total_vm_kb"] or 0) >= WORKER_VM_KB[0] for x in near) else
               "no python kill of PR3's worker size")
        out.update(status="unconfirmed", reason=(
            f"{why} within {WINDOW_S} s of {CRASH_UTC} after the clock correction ({kl['clock_offset_s']} s): no "
            f"'Killed process' line of a python with total-vm {WORKER_VM_KB[0]}-{WORKER_VM_KB[1]} kB and "
            f"oom_score_adj 0 (PR3's worker); kills in the window: {seen or 'none'}"))
        return out
    before = [x for x in py if _utc(x["time_utc"]) <= crash]      # several: the one nearest before the crash
    v = (max(before, key=lambda x: x["time_utc"]) if before else
         min(py, key=lambda x: abs((_utc(x["time_utc"]) - crash).total_seconds())))
    out["victim"] = {k: v[k] for k in ("pid", "name", "total_vm_kb", "anon_rss_kb", "oom_score_adj", "swap_kb",
                                       "size_mb", "time_utc", "line")}
    tab = v["table"]
    rows = [r for r in tab.values() if str(r.get("rss", "")).isdigit() and str(r.get("swapents", "")).isdigit()]
    if rows and v["pid"] in tab:
        tot = sum(4 * (int(r["rss"]) + int(r["swapents"])) for r in rows) / 1024
        vr = tab[v["pid"]]
        vic = 4 * (int(vr["rss"]) + int(vr["swapents"])) / 1024
        anon = "rss_anon" if str(vr.get("rss_anon", "")).isdigit() else "rss"
        own = {p: 4 * (int(r[anon]) + int(r["swapents"])) / 1024 for p, r in tab.items()
               if "python" in r.get("name", "").lower() and str(r.get(anon, "")).isdigit()
               and str(r.get("swapents", "")).isdigit()}
        nxt = max((m for p, m in own.items() if p != v["pid"]), default=None)
        out["shares"] = {"source": "the kernel's process table logged with that kill (rss + swapents)",
                         "total_mb": round(tot, 1), "victim_mb": round(vic, 1),
                         "victim_own_mb": round(own.get(v["pid"], 0), 1), "own_basis": f"{anon} + swapents",
                         "next_largest_python_mb": None if nxt is None else round(nxt, 1),
                         "victim_pct": round(100 * vic / tot, 1) if tot else None,
                         "others_pct": round(100 * (tot - vic) / tot, 1) if tot else None}
        if not tot or (tot - vic) <= tot / 2:
            out.update(status="unconfirmed", reason=f"the process table does not show other processes holding most of "
                                                    f"the memory ({out['shares']})")
            return out
    else:
        out["shares"] = {"source": MEASURED, "others_mb": MEASURED_MB["others"],
                         "pr3_worker_mb": MEASURED_MB["pr3_worker"]}
    out.update(status="external confirmed", reason=(
        f"python process {v['name']} (pid {v['pid']} in the kernel's numbering, total-vm {v['total_vm_kb']} kB, "
        f"oom_score_adj {v['oom_score_adj']}) killed for lack of memory at "
        f"{v['time_utc']} with {v['size_mb']} MB (anon-rss" + (" + swap" if v["swap_kb"] is not None else
                                                              "; swap not logged") +
        f"); {searched(kl)}; other processes held most of the memory ({out['shares']['source']})"
        + (f"; {len(py)} matching lines, the one nearest before the crash used" if len(py) > 1 else "")
        + ". " + IDENTITY + (f" In the kernel's table the victim has {out['shares']['victim_own_mb']} MB of its own "
                             f"({out['shares']['own_basis']}); the next largest python process has "
                             f"{out['shares']['next_largest_python_mb']} MB." if "victim_own_mb" in out["shares"] else
                             " No process table was logged with that kill, so the doubt is larger.")))
    return out


def git_commit_utc(path, repo, ref: str = GIT_REF) -> tuple[str | None, str]:
    """(UTC time of the last commit of REF that changed CAUSE_REL, '') if PATH holds the committed content (line ends
    aside), else (None, reason). Read-only git on REPO (the main repository, whose refs include this branch)."""
    if repo is None:
        return None, "no repository given to read the cause file's commit from"
    g = ["git", "--no-optional-locks", "-c", "safe.directory=*", "-C", str(repo)]
    try:
        blob = subprocess.run(g + ["show", f"{ref}:{CAUSE_REL}"], capture_output=True, timeout=60)
        lg = subprocess.run(g + ["log", "-1", "--format=%cI", ref, "--", CAUSE_REL], capture_output=True, text=True,
                            timeout=60)
    except (OSError, subprocess.SubprocessError) as e:
        return None, f"git could not be run ({e})"
    if blob.returncode != 0 or lg.returncode != 0 or not lg.stdout.strip():
        return None, f"{ref}:{CAUSE_REL} is not committed in {repo}"
    c = blob.stdout
    if normalised(path) != (c[3:] if c.startswith(b"\xef\xbb\xbf") else c).replace(b"\r\n", b"\n"):
        return None, f"{path} differs from the committed {ref}:{CAUSE_REL}"
    t = dt.datetime.fromisoformat(lg.stdout.strip()).astimezone(dt.timezone.utc)
    return t.strftime("%Y-%m-%dT%H:%M:%SZ"), ""


def start_end_utc(logs, k: int = 3) -> str | None:
    """The time start k ended: the modification time of start<k>.log (its exit line is its last write)."""
    try:
        m = (Path(logs) / f"start{k}.log").stat().st_mtime
    except (OSError, TypeError):
        return None
    return dt.datetime.fromtimestamp(m, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def cause_state(cause_path, logs, git_repo=None) -> dict:
    """The cause's reading, times and SHA-256 (line ends aside)."""
    d, why = load_cause(cause_path)
    out = {"status": None, "reason": why or None, "sha256": sha256_or_none(cause_path) if cause_path else None,
           "written_utc": None, "commit_utc": None, "ledger_lines_when_written": None,
           "start3_end_utc": start_end_utc(logs) if logs is not None else None, "late": None, "classification": None}
    if d is None:
        return out
    c = classify(d)
    out.update(status=c["status"], reason=c["reason"], classification=c, written_utc=d["written_utc"],
               ledger_lines_when_written=d.get("ledger_lines_when_written"))
    if c["status"] == "external confirmed":
        cu, cwhy = git_commit_utc(cause_path, git_repo)
        out["commit_utc"] = cu
        end = out["start3_end_utc"]
        if cu is None:
            out["late"] = f"the cause file is not committed unchanged ({cwhy})"
        elif end is None:
            out["late"] = "the end time of start 3 (start3.log) is unknown"
        elif cu < d["written_utc"]:
            out["late"] = f"committed {cu}, before it was written {d['written_utc']}: a commit date set by hand"
        elif not (d["written_utc"] < end and cu < end):
            out["late"] = (f"written {d['written_utc']}, committed {cu}, start 3 ended {end}: the cause must be settled "
                           f"before start 3 ends")
    return out


def _file(files, name):
    return next((f for f in files if isinstance(f, dict) and f.get("file") == name), None)


def _launch_commit(logs) -> str | None:
    try:
        heads = {x.split()[1] for x in (Path(logs) / "HEAD_at_launch.txt").read_text(encoding="utf-8").splitlines()
                 if len(x.split()) == 2 and x.split()[0] == "head"}
    except OSError:
        return None
    return heads.pop() if len(heads) == 1 else None


def _same_commit(a, b) -> bool:
    a, b = str(a or ""), str(b or "")
    return len(a) >= 7 and len(b) >= 7 and (a.startswith(b) or b.startswith(a))


def _exit_counts(logs) -> dict:
    out = {}
    for k in (1, 2, 3):
        try:
            lines = (Path(logs) / f"start{k}.log").read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            out[k] = None
            continue
        out[k] = sum(1 for x in lines if re.fullmatch(rf"start{k} exit -?\d+\s*", x.strip()))
    return out


LEDGER_WANT = {"PR3/s28163": (2, True), "PR3/s28164": (2, False),
               **{f"PR3/s{s}": (3, False) for s in range(28165, 28173)}}


def pattern(report: dict, logs=None) -> list[str]:
    """W1-W4, W6, W7 from the report and LOGS; returns the conditions that do NOT hold (empty: the pattern holds)."""
    bad = []
    kr = ((report.get("h_round2") or {}).get("kill_resume_check") or {})
    checks = [c for c in kr.get("checks") or [] if isinstance(c, dict)]
    if kr.get("overall") != "FAIL":
        bad.append(f"W1: the kill-and-resume check is {kr.get('overall')!r}, not FAIL")
    fails = sorted(c.get("check") for c in checks if c.get("state") == "FAIL")
    if fails != sorted(WAIVED):
        bad.append(f"W1: the FAIL items are {fails}, not exactly the two waived items")
    other = [f"{c.get('check')}: {c.get('state')}" for c in checks if c.get("check") not in WAIVED
             and c.get("state") != "PASS"]
    if other:
        bad.append(f"W1: other kill-and-resume items are not PASS: {other}")
    b = report.get("b_kill_resume") or {}
    files = (b.get("logs") or {}).get("files") or []
    names = [f.get("file") for f in files if isinstance(f, dict)]
    if sorted(names) != ["start1.log", "start2.log", "start3.log"]:
        bad.append(f"W2: the start logs are {names}, not exactly start1.log, start2.log, start3.log")
    starts = [s for s in b.get("starts") or [] if isinstance(s, dict)]
    ks = sorted(s.get("k") for s in starts)
    if ks != [1, 2, 3]:
        bad.append(f"W2: STARTS.txt has the starts {ks}, not exactly 1, 2, 3")
    f1, f2, f3 = (_file(files, f"start{k}.log") for k in (1, 2, 3))
    if not f2 or f2.get("exit") != 3:
        bad.append(f"W3: start 2 exit {f2.get('exit') if f2 else None!r}, not 3")
    bpp = sum("BrokenProcessPool" in str(x) for x in (f2 or {}).get("interrupted") or [])
    if bpp != 1:
        bad.append(f"W3: {bpp} INTERRUPTED lines of start2.log name BrokenProcessPool, not exactly 1")
    if not f1 or f1.get("exit") != 3:
        bad.append(f"W4: start 1 exit {f1.get('exit') if f1 else None!r}, not 3 (the planned stop)")
    if f3 is not None and f3.get("exit") is None:
        bad.append("W4: start 3 has no exit line (it died without one, a second event): V8 does not cover this; back "
                   "to the user")
    elif not f3 or f3.get("exit") != 0:
        bad.append(f"W4: start 3 exit {f3.get('exit') if f3 else None!r}, not 0 (a second event)")
    if f3 and (f3.get("interrupted") or []):
        bad.append(f"W4: start 3 has INTERRUPTED lines {f3['interrupted'][:2]} (a second event)")
    if logs is None:
        bad.append("W2: no start logs folder given (the logs are checked as well as the report)")
    else:
        on_disk = sorted(p.name for p in Path(logs).glob("start*.log"))
        if on_disk != ["start1.log", "start2.log", "start3.log"]:
            bad.append(f"W2: {logs} holds {on_disk}, not exactly start1.log, start2.log, start3.log")
        n = _exit_counts(logs)
        if any(v != 1 for v in n.values()):
            bad.append(f"W4: exit lines per start log {n}, not exactly one each")
        lc = _launch_commit(logs)
        s3 = next((s for s in starts if s.get("k") == 3), None)
        if lc is None:
            bad.append("W6: no single launch commit in HEAD_at_launch.txt")
        elif s3 is not None and not _same_commit(s3.get("head"), lc):
            bad.append(f"W6: start 3 ran at {s3.get('head')!r}, not the launch commit {lc}")
    for s in starts:
        if s.get("frozen_tree") != "clean":
            bad.append(f"W6: start {s.get('k')} frozen tree {s.get('frozen_tree')!r}, not clean "
                       f"({s.get('frozen_dirty_paths')})")
    got = {}
    for x in b.get("ledger") or []:
        if isinstance(x, dict):
            got.setdefault(x.get("key"), []).append((x.get("start"), x.get("reconciled")))
    if got != {k: [v] for k, v in LEDGER_WANT.items()}:
        diff = sorted((k for k in set(LEDGER_WANT) | set(got) if got.get(k) != [LEDGER_WANT.get(k)]), key=str)
        bad.append("W7: the ledger is not s28163 (start 2, reconciled), s28164 (start 2) and s28165-s28172 (start 3), "
                   f"once each: {[(k, got.get(k)) for k in diff][:4]}")
    return bad


def assess(report: dict, cause_path, others_pass: bool, logs=None, git_repo=None) -> dict:
    """The V8 decision for a COMPLETE run whose kill-and-resume check is FAIL (see the module text)."""
    bad = pattern(report, logs)
    if not others_pass:
        bad.append("W5: another item of the reading does not pass (a failing tour fails PR3 whatever V8 says, V7)")
    cs = cause_state(cause_path, logs, git_repo)
    when = (f"cause file written {cs['written_utc']}, committed {cs['commit_utc']}, when the ledger had "
            f"{cs['ledger_lines_when_written']} line(s) (count only); start 3 ended {cs['start3_end_utc']}")
    out = {"ruling": "V8 (PR3_CRASH_EXCEPTION_BEFORE_READING.md item 2)", "waivable_items": list(WAIVED),
           "pattern_fails": bad, "cause_file": None if cause_path is None else str(cause_path),
           "cause_sha256": cs["sha256"], "cause_status": cs["status"], "cause_reason": cs["reason"],
           "cause_classification": cs["classification"], "cause_written_utc": cs["written_utc"],
           "cause_commit_utc": cs["commit_utc"], "ledger_lines_when_written": cs["ledger_lines_when_written"],
           "start3_end_utc": cs["start3_end_utc"], "cause_late": cs["late"], "others_pass": others_pass,
           "d36_kill_resume_overall": ((report.get("h_round2") or {}).get("kill_resume_check") or {}).get("overall"),
           "d36_note": D36_FAIL_NOTE}
    if bad:
        out.update(decision="NOT_APPLICABLE", waived=[],
                   text="V8 does not apply (" + "; ".join(bad) + "); V2: the kill-and-resume FAIL stands")
    elif cs["status"] == "internal":
        out.update(decision="INTERNAL_V2", waived=[],
                   text=f"V8 lapses: the cause reads internal ({cs['reason']}; V8 item 4); V2 applies, the "
                        f"kill-and-resume FAIL stands")
    elif cs["status"] != "external confirmed":
        out.update(decision="CAUSE_NOT_CONFIRMED", waived=[],
                   text=f"V8: cause not confirmed ({cs['reason'] or cs['status']}); never PASS")
    elif cs["late"]:
        out.update(decision="CAUSE_LATE", waived=[],
                   text=f"V8: cause settled after start 3 ended, or not committed ({cs['late']}); never PASS")
    else:
        out.update(decision="WAIVED", waived=list(WAIVED),
                   text="V8: the two items " + "; ".join(f"'{w}'" for w in WAIVED) + " are waived (cause read "
                        f"external from the raw kernel lines: {cs['reason']}; {when}); every other item passes. "
                        + D36_FAIL_NOTE)
    return out


# ---- the operator's commands (runbook list F step 2) -----------------------------------------------------------------
def check_cause(path) -> tuple[int, str]:
    d, why = load_cause(path)
    if d is None:
        return 3, f"unusable: {why}"
    c = classify(d)
    lines = [f"window (UTC, after the clock correction {c['clock_offset_s']} s): {c['window']}"]
    lines += [f"kill read: {k['name']} pid {k['pid']} at {k['time_utc']} total-vm {k['total_vm_kb']} kB anon-rss "
              f"{k['anon_rss_kb']} kB swap {k['swap_kb']} kB oom_score_adj {k['oom_score_adj']} -> {k['size_mb']} MB"
              f"{' (in the window)' if k['near'] else ''}{' (matches the rule)' if k['matches'] else ''}"
              for k in c["kills"]]
    lines += [f"python crash line in the window: {x[:160]}" for x in c["python_crash_lines"]]
    if c["shares"]:
        lines.append(f"shares: {c['shares']}")
    lines.append(f"{c['status']}: {c['reason']}")
    return {"external confirmed": 0, "unconfirmed": 1, "internal": 2}[c["status"]], "\n".join(lines)


def _offset_s(s: str) -> int:
    m = re.fullmatch(r"([+-])(\d\d):?(\d\d)", s or "")
    if not m:
        raise ValueError(f"--local-offset {s!r} is not like -05:00")
    return (1 if m[1] == "+" else -1) * (int(m[2]) * 3600 + int(m[3]) * 60)


def extract_kern_log(path, local_offset: str | None) -> tuple[list[str], int, str]:
    """From a copy of /var/log/kern.log: only the out-of-memory events whose "Killed process" line falls in the window
    (each from its "invoked oom-killer" line, with its process table, to that line) and the crash-word lines in the
    window, with the host name masked; nothing else is copied (the repository is public). The syslog prefix gives the
    time: an ISO 8601 prefix with its zone (Ubuntu's default) needs no correction; the classic prefix ('Dec 22
    19:57:02', local time) needs --local-offset (-05:00 here). Returns (lines, clock_offset_s, clock_basis)."""
    raw = Path(path).read_bytes().decode("utf-8", "replace").replace("\r\n", "\n").split("\n")
    iso = [x for x in raw if re.match(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:[.,]\d+)?(?:Z|[+-]\d\d:?\d\d) ", x)]
    if iso:
        off, basis = 0, "syslog ISO 8601 prefix with its zone (UTC after conversion; no correction)"
    elif local_offset:
        off = _offset_s(local_offset)
        basis = f"syslog classic prefix in local time, UTC{local_offset} (printed time minus UTC = {off} s)"
    else:
        raise ValueError("the classic syslog prefix carries no zone: give --local-offset (e.g. -05:00)")
    crash = _utc(CRASH_UTC)

    def near(x):
        tt = line_time(x)
        return tt is not None and abs((tt - dt.timedelta(seconds=off) - crash).total_seconds()) <= WINDOW_S

    def mask(x):
        return re.sub(r"^(\S+ |\w{3} +\d+ \d\d:\d\d:\d\d )(\S+)( kernel:)", r"\1<host>\3", x)
    keep, block = [], None
    for x in raw:
        if "invoked oom-killer" in x:
            block = [x]
            continue
        if block is not None:
            block.append(x)
            if KILL_RE.search(x):
                if near(x):
                    keep += block
                block = None
            continue
        if near(x) and (CRASH_RE.search(x) or KILL_RE.search(x)):
            keep.append(x)
    return [mask(x) for x in keep if x.strip()], off, basis


def write_cause(a) -> int:
    out = Path(a.out)
    if "pilot_r2" in out.parts or "pilot_r3" in out.parts:
        print(f"REFUSED: {out} lies under pilot_r2/ or pilot_r3/", file=sys.stderr)
        return 2
    if out.exists():
        print(f"REFUSED: {out} exists (never overwritten; a correction is a new commit of an edited file)",
              file=sys.stderr)
        return 2
    if a.kern_log:
        try:
            raw, off, basis = extract_kern_log(a.kern_log, a.local_offset)
        except ValueError as e:
            print(f"REFUSED: {e}", file=sys.stderr)
            return 2
        source = a.source or ("a copy of /var/log/kern.log: only the window's out-of-memory events with their process "
                              "tables and crash lines, host name masked")
    else:
        if a.clock_offset_s is None or not a.clock_basis:
            print("REFUSED: --lines needs --clock-offset-s and --clock-basis", file=sys.stderr)
            return 2
        raw = Path(a.lines).read_bytes().decode("utf-8", "replace").replace("\r\n", "\n").split("\n")
        off, basis, source = a.clock_offset_s, a.clock_basis, a.source
    n = None
    if a.ledger:                                        # the line count only; no line is parsed or shown
        n = sum(1 for x in Path(a.ledger).read_bytes().split(b"\n") if x.strip())
    d = {"ruling": "V8", "event": EVENT,
         "written_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "read_by": a.read_by,
         "ledger_lines_when_written": n,
         "kernel_log": {"source": source, "command": a.command, "clock_offset_s": off,
                        "clock_basis": basis, "lines": [x for x in raw if x.strip()]},
         "notes": list(a.note or [])}
    out.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"written {out}")
    rc, text = check_cause(out)
    print(text)
    return rc


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "check-cause":
        rc, text = check_cause(argv[1])
        print(text)
        return rc
    if argv and argv[0] == "write-cause":
        ap = argparse.ArgumentParser(prog="v8.py write-cause")
        src = ap.add_mutually_exclusive_group(required=True)
        src.add_argument("--lines")
        src.add_argument("--kern-log")
        for k in ("--command", "--read-by", "--out"):
            ap.add_argument(k, required=True)
        ap.add_argument("--source")
        ap.add_argument("--clock-basis")
        ap.add_argument("--clock-offset-s", type=float)
        ap.add_argument("--local-offset")
        ap.add_argument("--ledger")
        ap.add_argument("--note", action="append")
        rest, i = [], 1                                  # "--local-offset -05:00": the value starts with "-"
        while i < len(argv):
            if argv[i] in ("--local-offset", "--clock-offset-s") and i + 1 < len(argv):
                rest.append(f"{argv[i]}={argv[i + 1]}")
                i += 2
            else:
                rest.append(argv[i])
                i += 1
        return write_cause(ap.parse_args(rest))
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
