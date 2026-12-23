"""D58: ruling V8 (experiments/D58_pr3_rca/PR3_CRASH_EXCEPTION_BEFORE_READING.md, item 2), the one implementation.

WRITTEN 2026-12-23 AFTER PR3's START 2 WAS KILLED (00:57:19Z) AND BEFORE ANY PR3 RECORD WAS OPENED; revised the same day
after the independent review (docs/REVIEW_V8_TOOLS_2026-12-23.md, ff1df8c8), while start 3 ran, still before any PR3
record was opened. PROPOSAL until the review's closure check. It loosens a rule after launch (V2) for this one event
only, as the user decided before any result was seen.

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
      has exactly one "start<k> exit N" line of its own (review L3). INFERENCE (from V8 item 5, no second event):
      another exit of start 3, or none (it died), is a second event that V8 does not cover;
  W6  every start ran at the launch commit (LOGS/HEAD_at_launch.txt) with a clean frozen tree (STARTS.txt
      frozen_porcelain, report section b; V8 item 1; review M1);
  W7  the two recorded tours stay as they are: the ledger has s28163 from start 1, s28164 from start 2 and s28165-s28172
      from start 3, each once (V8 item 1; review M2);
  W5  every other item of the reading passes (the caller computes it: COMPLETE, smoke verdict PASS, every tour passes,
      counts, D8 PASS, nothing that makes the reading UNDECIDABLE); a failing tour fails PR3 whatever V8 says (V7);
  C   the cause file CAUSE (experiments/D58_pr3_rca/PR3_V8_CAUSE.json, committed on g4-post-pr3-plan) is usable,
      consistent and settled before the result could be known (`cause_state`).
Decisions:
  WAIVED               all hold: the reading may be PASS;
  CAUSE_NOT_CONFIRMED  W1-W7 hold; the cause is "unconfirmed", the file is missing, unusable or its fields contradict
                       "external confirmed": UNDECIDABLE "V8: cause not confirmed", never PASS (an interpretation of
                       item 4, softer than V2's FAIL; the row says so);
  CAUSE_LATE           W1-W7 hold, the cause says "external confirmed", but it was written or committed at or after the
                       end of start 3 (the start3.log time), or the file differs from the committed one: UNDECIDABLE
                       "V8: cause settled after start 3 ended", never PASS;
  INTERNAL_V2          W1-W7 hold, the cause is "internal": V8 lapses (item 4), V2 applies, FAIL;
  NOT_APPLICABLE       W1-W7 do not all hold: V2 applies as before, FAIL (and with a failing tour, V7).

Cause file (JSON, UTF-8, each key once; criteria in docs/G4_AFTER_PR3_RUNBOOK.md list F step 2):
  {"ruling": "V8", "event": "PR3 start 2 killed 2026-12-23T00:57:19Z",
   "status": "external confirmed" | "unconfirmed" | "internal",
   "written_utc": "<YYYY-MM-DDTHH:MM:SSZ, after the crash, before start 3 ends>", "read_by": "<who read the log>",
   "kernel_log": {"source": "/var/log/kern.log", "covers_crash_time": true, "clock_offset_min": <kernel minus UTC>,
                  "lines": ["<raw lines, as printed>"], "oom_kills_found": <n>, "oom_kills_counted": 9},
   "victim": {"name": "<process name>", "anon_rss_kb": <n>, "time_utc": "<corrected to UTC>",
              "matched_by": "<name, size, time; never the pid: the kernel log uses another pid namespace>"} | null,
   "python_crash_line": "<raw segfault / trap line of a python at that time>" | null,
   "project_share_pct": <this project's share of memory+swap, about 7>, "other_projects_share_pct": <n>,
   "evidence": ["<free text>", ...]}
"external confirmed" needs: the log covers the crash time and has lines; a victim whose name contains "python", with
VICTIM_KB anonymous memory (a normal tour, about 0.5-0.8 GB) killed in CRASH_WINDOW; no python crash line and no
segfault/trap/general-protection text anywhere; at least one of the counted kills found; other projects held most of
the memory (other_projects_share_pct > 50) and this project's share is stated. "internal" is taken as it is (V2).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import subprocess
from pathlib import Path

WAIVED = ("one scripted resume only (no start k >= 3)", "start 2 ended with exit 0")
CAUSE_REL = "experiments/D58_pr3_rca/PR3_V8_CAUSE.json"       # committed on g4-post-pr3-plan before start 3 ends
GIT_REF = "g4-post-pr3-plan"
STATUSES = ("external confirmed", "unconfirmed", "internal")
CRASH_UTC = "2026-12-23T00:57:19Z"
EVENT_WORDS = ("PR3", "start 2", CRASH_UTC)
CRASH_WINDOW = ("2026-12-23T00:47:19Z", "2026-12-23T00:58:19Z")   # the kill precedes the BrokenProcessPool line
VICTIM_KB = (450 * 1024, 900 * 1024)                              # "about 0.5-0.8 GB": a normal tour worker
CRASH_WORDS = ("segfault", "traps:", "general protection", "SIGSEGV", "SIGABRT")
TIME_RE = r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ"
D36_FAIL_NOTE = ("the D36 report's own kill-and-resume check stays FAIL (round2.py, unchanged): "
                 "items waived by V8 only in this reading layer")


def sha256_or_none(path) -> str | None:
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except (OSError, TypeError):
        return None


def _no_dupes(pairs):
    keys = [k for k, _ in pairs]
    d = sorted({k for k in keys if keys.count(k) > 1})
    if d:
        raise ValueError(f"repeated key(s) {d}")
    return dict(pairs)


def load_cause(path) -> tuple[dict | None, str]:
    """(cause dict, '') if the file is usable, else (None, reason). Never raises."""
    if path is None:
        return None, "no cause file given"
    p = Path(path)
    if "pilot_r2" in p.parts or "pilot_r3" in p.parts:
        return None, f"{p} lies under pilot_r2/ or pilot_r3/"
    if not p.is_file():
        return None, f"no cause file ({p})"
    try:                                                   # utf-8-sig: a PowerShell 5.1 byte-order mark is accepted
        d = json.loads(p.read_text(encoding="utf-8-sig"), object_pairs_hook=_no_dupes)
    except (OSError, ValueError) as e:
        return None, f"{p} is not usable JSON ({e})"
    if not isinstance(d, dict) or d.get("ruling") != "V8":
        return None, f"{p} is not a V8 cause file (ruling {d.get('ruling') if isinstance(d, dict) else None!r})"
    if d.get("status") not in STATUSES:
        return None, f"{p}: status {d.get('status')!r} is not one of {list(STATUSES)}"
    ev = str(d.get("event") or "")
    if not all(w in ev for w in EVENT_WORDS) or "PR2" in ev:
        return None, f"{p}: event {ev!r} does not name exactly this crash ({list(EVENT_WORDS)}, not PR2)"
    w = str(d.get("written_utc") or "")
    if not re.fullmatch(TIME_RE, w) or w < CRASH_UTC:
        return None, f"{p}: written_utc {d.get('written_utc')!r} is missing or before the crash ({CRASH_UTC})"
    if not str(d.get("read_by") or "").strip():
        return None, f"{p}: read_by (who read the kernel log) is missing"
    return d, ""


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def external_problems(d: dict) -> list[str]:
    """Why the fields do not support "external confirmed" (empty: they do). Free text is not judged, except crash
    words, which contradict an external cause wherever they stand."""
    bad = []
    kl = d.get("kernel_log") if isinstance(d.get("kernel_log"), dict) else {}
    lines = kl.get("lines") if isinstance(kl.get("lines"), list) else []
    if kl.get("covers_crash_time") is not True or not lines or not all(isinstance(x, str) and x.strip() for x in lines):
        bad.append("the kernel log lines covering the crash time are not given")
    if not _num(kl.get("clock_offset_min")):
        bad.append("kernel_log.clock_offset_min is not a number")
    nf, nc = kl.get("oom_kills_found"), kl.get("oom_kills_counted")
    if not (isinstance(nf, int) and isinstance(nc, int) and 1 <= nf <= nc):
        bad.append(f"oom kills found {nf!r} of counted {nc!r}: none found")
    v = d.get("victim") if isinstance(d.get("victim"), dict) else None
    if v is None:
        bad.append("no victim named (the log must show the PR3 worker killed for lack of memory)")
    else:
        if "python" not in str(v.get("name", "")).lower():
            bad.append(f"victim name {v.get('name')!r} is not a python process")
        kb = v.get("anon_rss_kb")
        if not (isinstance(kb, int) and VICTIM_KB[0] <= kb <= VICTIM_KB[1]):
            bad.append(f"victim anon_rss_kb {kb!r} is not a normal tour worker ({VICTIM_KB[0]}-{VICTIM_KB[1]} kB); "
                       f"several GB would be internal")
        t = str(v.get("time_utc") or "")
        if not (re.fullmatch(TIME_RE, t) and CRASH_WINDOW[0] <= t <= CRASH_WINDOW[1]):
            bad.append(f"victim time {t!r} is outside {CRASH_WINDOW}")
        if not str(v.get("matched_by") or "").strip():
            bad.append("victim.matched_by is missing")
    if d.get("python_crash_line"):
        bad.append("a python crash line is given (internal)")
    text = " ".join([*map(str, lines), *map(str, d.get("evidence") or []), str(d.get("python_crash_line") or "")])
    hits = [w for w in CRASH_WORDS if w.lower() in text.lower()]
    if hits:
        bad.append(f"the evidence contains {hits} (a crash, not an external kill)")
    for k in ("project_share_pct", "other_projects_share_pct"):
        if not _num(d.get(k)):
            bad.append(f"{k} is not a number")
    if _num(d.get("other_projects_share_pct")) and d["other_projects_share_pct"] <= 50:
        bad.append("other projects did not hold most of the memory")
    return bad


def git_commit_utc(path, repo, ref: str = GIT_REF) -> tuple[str | None, str]:
    """(UTC time of the last commit of REF that changed CAUSE_REL, '') if PATH holds exactly the bytes committed there,
    else (None, reason). Read-only git on REPO (the main repository, whose refs include this branch; a worktree made
    by Windows git cannot be read from WSL, so the worktree itself is not asked)."""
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
    try:
        if Path(path).read_bytes() != blob.stdout:
            return None, f"{path} differs from the committed {ref}:{CAUSE_REL}"
    except OSError as e:
        return None, f"{path} cannot be read ({e})"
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
    """status, problems, times and the file's SHA-256 (see the module text)."""
    d, why = load_cause(cause_path)
    out = {"status": None if d is None else d["status"], "problem": why or None,
           "sha256": sha256_or_none(cause_path) if cause_path else None, "written_utc": None, "commit_utc": None,
           "start3_end_utc": start_end_utc(logs) if logs is not None else None, "late": None, "external_problems": []}
    if d is None:
        return out
    out["written_utc"] = d["written_utc"]
    if d["status"] == "external confirmed":
        out["external_problems"] = external_problems(d)
        cu, cwhy = git_commit_utc(cause_path, git_repo)
        out["commit_utc"] = cu
        end = out["start3_end_utc"]
        if cu is None:
            out["late"] = f"the cause file is not committed unchanged ({cwhy})"
        elif end is None:
            out["late"] = "the end time of start 3 (start3.log) is unknown"
        elif not (d["written_utc"] < end and cu < end):
            out["late"] = (f"written {d['written_utc']}, committed {cu}, start 3 ended {end}: the cause must be settled "
                           f"before the result can be known")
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
            bad.append(f"W4: exit lines per start log {n}, not exactly one each (review L3)")
        lc = _launch_commit(logs)
        if lc is None:
            bad.append("W6: no single launch commit in HEAD_at_launch.txt")
        for s in starts:
            if lc is not None and not _same_commit(s.get("head"), lc):
                bad.append(f"W6: start {s.get('k')} ran at {s.get('head')!r}, not the launch commit {lc}")
            if s.get("frozen_tree") != "clean":
                bad.append(f"W6: start {s.get('k')} frozen tree {s.get('frozen_tree')!r}, not clean "
                           f"({s.get('frozen_dirty_paths')})")
    want = {"PR3/s28163": 1, "PR3/s28164": 2, **{f"PR3/s{s}": 3 for s in range(28165, 28173)}}
    got = {}
    for x in b.get("ledger") or []:
        if isinstance(x, dict):
            got.setdefault(x.get("key"), []).append(x.get("start"))
    if got != {k: [v] for k, v in want.items()}:
        diff = sorted((k for k in set(want) | set(got) if got.get(k) != [want.get(k)]), key=str)
        bad.append("W7: the ledger is not s28163 by start 1, s28164 by start 2 and the rest by start 3, once each: "
                   f"{[(k, got.get(k)) for k in diff][:4]}")
    return bad


def assess(report: dict, cause_path, others_pass: bool, logs=None, git_repo=None) -> dict:
    """The V8 decision for a COMPLETE run whose kill-and-resume check is FAIL (see the module text)."""
    bad = pattern(report, logs)
    if not others_pass:
        bad.append("W5: another item of the reading does not pass (a failing tour fails PR3 whatever V8 says, V7)")
    cs = cause_state(cause_path, logs, git_repo)
    out = {"ruling": "V8 (PR3_CRASH_EXCEPTION_BEFORE_READING.md item 2)", "waivable_items": list(WAIVED),
           "pattern_fails": bad, "cause_file": None if cause_path is None else str(cause_path),
           "cause_sha256": cs["sha256"], "cause_status": cs["status"], "cause_problem": cs["problem"],
           "cause_external_problems": cs["external_problems"], "cause_written_utc": cs["written_utc"],
           "cause_commit_utc": cs["commit_utc"], "start3_end_utc": cs["start3_end_utc"], "cause_late": cs["late"],
           "others_pass": others_pass,
           "d36_kill_resume_overall": ((report.get("h_round2") or {}).get("kill_resume_check") or {}).get("overall"),
           "d36_note": D36_FAIL_NOTE}
    if bad:
        out.update(decision="NOT_APPLICABLE", waived=[],
                   text="V8 does not apply (" + "; ".join(bad) + "); V2: the kill-and-resume FAIL stands")
    elif cs["status"] == "internal":
        out.update(decision="INTERNAL_V2", waived=[],
                   text="V8 lapses: the cause file names an internal cause (V8 item 4); V2 applies, the "
                        "kill-and-resume FAIL stands")
    elif cs["status"] != "external confirmed" or cs["external_problems"]:
        why = cs["problem"] or ("status 'unconfirmed'" if cs["status"] == "unconfirmed" else
                                "the fields do not support 'external confirmed': " + "; ".join(cs["external_problems"]))
        out.update(decision="CAUSE_NOT_CONFIRMED", waived=[], text=f"V8: cause not confirmed ({why}); never PASS")
    elif cs["late"]:
        out.update(decision="CAUSE_LATE", waived=[],
                   text=f"V8: cause settled after start 3 ended, or not committed ({cs['late']}); never PASS")
    else:
        out.update(decision="WAIVED", waived=list(WAIVED),
                   text="V8: the two items " + "; ".join(f"'{w}'" for w in WAIVED) + " are waived (cause external, "
                        f"confirmed from the kernel log, written {cs['written_utc']}, committed {cs['commit_utc']}, "
                        f"before start 3 ended {cs['start3_end_utc']}); every other item passes. " + D36_FAIL_NOTE)
    return out
