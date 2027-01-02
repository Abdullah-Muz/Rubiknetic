"""D49: the G6 documents quote the code at HEAD (twelfth session; documents only; no simulation, no compile).

Every `file:line` citation in the current D49 documents (drafts v1 and v2, decision brief, one-pager, STATUS, README, the
real-executor integration note, the decision sheet, the S1 pilot plan and the 2026-12-22 G6 recommendations) must be registered in ``ANCHORS`` with a
token that appears on the cited line(s), so a code or document edit that moves a cited line fails here until the
citation is re-pinned. Also checked: every quoted ``NAME = value`` against the module-level value in the D49 code (or
the frozen G4 file it names), every backticked ``module.attr`` of a D49 module, every backticked file name, the G-id
list (brief = draft v1 §9.2 = decision sheet), README "§N (line L)" pointers, per-file test counts and the suite count
quoted in STATUS / the one-pager (both only when the whole D49 directory was collected), the pinned-file count of
draft v1 §2.1 and the dry-verdict field count.

Citations to files that are not on this branch (``main``'s ``docs/DECISION_LOG.md`` and the ``g4-freeze-prep``
candidate) are listed in ``EXTERNAL`` with the date they were checked by hand; v0 citations are not checked (v0 is
frozen as a file by ``test_d49_prereg_draft.py``)."""
from __future__ import annotations

import ast
import json
import re
from pathlib import Path

import pytest

import d49_readonly as RO
import g4_reason_mode as GRM

HERE = RO.HERE
REPO = RO.REPO
PKG = REPO / "src" / "rubiknetic" / "g6"
D48 = REPO / "experiments" / "D48_g6_groundwork" / "G6_GROUNDWORK_2026-12-18.md"

DOC_NAMES = ("PHASE_6_G6_PREREGISTRATION_DRAFT_v1.md", "PHASE_6_G6_PREREGISTRATION_DRAFT_v2.md",
             "G6_DECISION_BRIEF_DRAFT.md", "G6_FOR_THE_USER.md", "STATUS.md",
             "README.md", "REAL_EXECUTOR_INTEGRATION.md", "G6_DECISIONS_SHEET.md", "S1_PILOT_PLAN.md",
             "G6_RECOMMENDATIONS_2026-12-22.md")
DOCS =tuple(HERE / n for n in DOC_NAMES)
# documents that state the current list of open decisions (README is a dated session log and keeps old ranges)
CURRENT_LIST_DOCS = ("PHASE_6_G6_PREREGISTRATION_DRAFT_v1.md", "PHASE_6_G6_PREREGISTRATION_DRAFT_v2.md",
                     "G6_DECISION_BRIEF_DRAFT.md", "G6_FOR_THE_USER.md",
                     "STATUS.md", "G6_DECISIONS_SHEET.md", "S1_PILOT_PLAN.md")

# frozen G4 / repository files that D49 documents cite by bare name (read-only; never imported here)
FROZEN = {
    "seq_tour.py": REPO / "experiments" / "D28_g4_planner" / "seq_tour.py",
    "criteria.py": REPO / "experiments" / "E9_scored_g4" / "criteria.py",
    "run.py": REPO / "experiments" / "E9_scored_g4" / "run.py",
    "integrity.py": REPO / "experiments" / "E9_scored_g4" / "integrity.py",
    "compile.py": REPO / "experiments" / "D28_g4_planner" / "compile.py",
    "compile_batch.py": REPO / "experiments" / "D28_g4_planner" / "compile_batch.py",
    "solver.py": REPO / "src" / "rubiknetic" / "cube_solve" / "solver.py",
}
OTHER = {   # other repository documents cited by line (present on this branch)
    "D48": D48,
    "G6_PREREG_OUTLINE_DRAFT.md": HERE / "G6_PREREG_OUTLINE_DRAFT.md",
    "PHASE_6_G6_PLAN_DRAFT.md": REPO / "experiments" / "PHASE_6_G6_PLAN_DRAFT.md",
    "D30_g6_edge_value/README.md": REPO / "experiments" / "D30_g6_edge_value" / "README.md",
    "D28_g4_planner/README.md": REPO / "experiments" / "D28_g4_planner" / "README.md",
    "D42_carry_fixes/README.md": REPO / "experiments" / "D42_carry_fixes" / "README.md",
    "D46_c2c_check/README.md": REPO / "experiments" / "D46_c2c_check" / "README.md",
    "VALIDATION_PLAN.md": REPO / "docs" / "VALIDATION_PLAN.md",          # identical to main's (checked 2026-12-19)
    "DECISION_LOG.md@branch": REPO / "docs" / "DECISION_LOG.md",
}
ALIAS = {"README": "README.md", "README.md": "README.md", "v1": "v1", "D48": "D48",
         "G6_GROUNDWORK_2026-12-18.md": "D48", "v0": "v0"}

# not on this branch: checked by hand (git show <ref>:<path>, read-only) on the date given
EXTERNAL = {
    "DECISION_LOG.md@main:267": "P-188 (main 3a52572, 2026-12-19)",
    "DECISION_LOG.md@main:280": "P-201 (main 3a52572, 2026-12-19)",
    "PREREG_REV3_CANDIDATE.md:854": "g4-freeze-prep branch, read-only (tenth session)",
    "PREREG_REV3_CANDIDATE.md:1086-1091": "g4-freeze-prep branch, read-only (tenth session)",
    "render_step9.py:69": "g5-perception-kickoff a0fad51 (seed audit, seventh session)",
}
# deliberately historical citations (they describe what an older text cited; the target has moved since)
HISTORICAL = {
    "stage_solve.py:90-96", "stage_solve.py:104-106",
    # drafts v1 and v2 are closed; they cite G4's files as they were before round 4 (commit 679dfc3c), and the decision log of their branch
    "DECISION_LOG.md@branch:267",
    "DECISION_LOG.md@branch:290-292",
    "DECISION_LOG.md@branch:292",
    "criteria.py:116",
    "seq_tour.py:121",
    "seq_tour.py:90",
}

# --------------------------------------------------------------------------------------------------- anchors
# key = canonical target:line[-line]; value = text that must appear on the cited line(s) (identifier tokens are
# matched as whole words, so `NO_RECORD_RULE` does not match `NO_RECORD_RULES`)
ANCHORS: dict[str, str] = {
    # D49 code
    "g6_compile.py:80": "CB_SHA256", "g6_compile.py:82": "G4_R2", "g6_compile.py:94": "S1_PASS_RULE",
    "g6_compile.py:169-173": "meta.moves",
    "g6_draws.py:44": "SKIP_REASONS", "g6_draws.py:44-48": "SKIP_STOP_FRACTION", "g6_draws.py:47": "MAX_R",
    "g6_draws.py:48": "SKIP_STOP_FRACTION", "g6_draws.py:149": "def skipped_draw_problems",
    "g6_exec.py:17": "dirty G4 frozen paths", "g6_exec.py:25-27": "compute_cap_h", "g6_exec.py:91": "G6_FROZEN",
    "g6_exec.py:92": "REAL_EXECUTION_ENABLED", "g6_exec.py:97": "RETRY_MAX_TOUR_IN_FORCE",
    "g6_exec.py:105": "RUN_STOP_REASONS", "g6_exec.py:106": "UNRESOLVED_R10", "g6_exec.py:106-108": "UNRESOLVED",
    "g6_exec.py:245-251": "def memory_threshold_gb", "g6_exec.py:291-347": "def run_job",
    "g6_exec.py:342": "over_per_solve_wall_cap", "g6_exec.py:474": "runner_seeds", "g6_exec.py:534-537": "SEED_GUARD_ENV",
    "g6_exec.py:701-753": "class SeqTourG6Executor",
    "g6_integrity.py:101": "MAX_STARTS", "g6_integrity.py:102": "SCORED_WORKERS", "g6_integrity.py:104": "CODE_FILES",
    "g6_integrity.py:104-108": "CODE_FILES", "g6_integrity.py:109": "G6_BLOCK_BOUND",
    "g6_integrity.py:114": "PATHS_DISAGREE_RULE", "g6_integrity.py:116": "H3_DISCONTINUITY_RULE",
    "g6_integrity.py:118": "STORED_PASS_RULE", "g6_integrity.py:121": "DECLARED_HOLD",
    "g6_integrity.py:137": "REPEAT_ATTEMPT_RULE", "g6_integrity.py:574": "def binding_problems",
    "g6_integrity.py:589-592": "RS-1", "g6_integrity.py:677": "def integrity",
    "g6_integrity.py:867": "def check_reproduced",
    "g6_reasons.py:34": "RULES", "g6_reasons.py:34-67": "RULES",
    "g6_rerun.py:88-98": "RERUN_MISMATCH_RULE", "g6_rerun.py:89": "RERUN_SUBSET_RULE", "g6_rerun.py:90": "RERUN_SEED",
    "g6_rerun.py:91": "RERUN_K_PER_STAGE", "g6_rerun.py:92": "STAGE_KEY", "g6_rerun.py:93": "MISSING_ORIGINAL_RULE",
    "g6_rerun.py:97": "RERUN_MISMATCH_RULE", "g6_rerun.py:98": "TOLERANCES", "g6_rerun.py:117-119": "HOST_FIELDS",
    "g6_rescore.py:89": "OUT_OF_SCOPE", "g6_rescore.py:1118": "def compare",
    "g6_runner.py:51": "DECLARED_HOLD", "g6_runner.py:63": "MEM_FLOOR_GB", "g6_exec.py:790": "G4_RESERVED_SEEDS",
    "g6_verdict.py:75": "def phase_ops", "g6_verdict.py:184": "def hidden_reset", "g6_verdict.py:393": "NO_RECORD_RULE",
    "g6_verdict.py:393-395": "NEVER_STARTED_AT_END_RULE", "g6_verdict.py:393-396": "NO_RECORD_REASON",
    "g6_verdict.py:395": "NEVER_STARTED_AT_END_RULE", "g6_verdict.py:431": "C-1", "g6_verdict.py:431-451": "C-1",
    "recolour.py:41": "REPORT_WORDING", "recolour.py:41-71": "REPORT_WORDING", "recolour.py:122": "def recolour_record",
    "stage_solve.py:79": "def policy_for_stage", "stage_solve.py:79-107": "def policy_for_stage",
    "stats.py:21": "def clopper_pearson", "stats.py:30": "def lower_bound", "stats.py:36": "def upper_bound",
    # D49 documents
    "README.md:74": "6/116", "README.md:94": "cannot detect a reset that", "README.md:223": "13/40",
    "README.md:229": "88-108 ops incl. t0, mean 100.2", "README.md:426-428": "2/6", "README.md:454": "46-55, mean 49.0",
    "README.md:455": "3.23-4.29 CPU-h", "README.md:457": "2.97-3.46 h quiet / 4.36-5.08 h",
    "README.md:458": "754-794 / 960-1,034 MiB", "README.md:459": "42-49 MB", "README.md:669": "### 19.4",
    "README.md:682-687": "R5", "README.md:729-768": "### 20.1", "README.md:770-802": "### 20.2",
    "README.md:804-814": "### 20.3", "README.md:290": "S2 (partial solve",
    # cited by G6_RECOMMENDATIONS_2026-12-22.md (twenty-second session)
    "C1_ONLY_PLANNING_STUDY.md:16": "c1-only planner is the current planner",
    "COST_AWARE_SOLVE_STUDY.md:84": "1.4-2 points", "S1_PILOT_PLAN.md:24": "seed inside `SEEDS_OK`",
    "S1_PILOT_PLAN.md:87": "N = 3 is fixed", "S1_PILOT_PLAN.md:106-108": "Do not continue",
    "S1_PILOT_PLAN.md:168": "| 3 | 1.70 / 1.44", "G6_DECISION_BRIEF_DRAFT.md:119-120": "re-use spent dev seeds 28100-28150",
    "G6_DECISION_BRIEF_DRAFT.md:278": "**Recommendation: b**",
    "v1:88-89": "6/116", "v1:131": "simulator-truth t0", "v1:246-247": "end at X^-1",
    "v1:319": "An INVALID run reports no rate",
    "v1:26-77": "## Change log v0 → v1", "v1:188-189": "seed parity",          # cited by draft v2 (history)
    "G6_PREREG_OUTLINE_DRAFT.md:143-145": "54.9 %",
    # D48 and other repository documents (present on this branch)
    "D48:35-36": "8.0 / 11.8 d", "D48:36": "26.7 / 39 d", "D48:38-39": "0.70 / 0.23 / 0.052 %",
    "D48:72": "Per-process cost of one full solve", "D48:78": "**6.4 h** quiet, **9.4 h** busy",
    "D48:79": "1.0-1.5 GB", "D48:80": "about 90 MB", "D48:81": "40-53 CPU-min",
    "D48:258": "is solved in at most L_s moves", "D48:290": "D-4",
    "PHASE_6_G6_PLAN_DRAFT.md:268-275": "602000-602049",
    "D28_g4_planner/README.md:83": "bit for bit", "D28_g4_planner/README.md:186": "bitwise equal",
    "D28_g4_planner/README.md:314-331": "Clean-path regression", "D30_g6_edge_value/README.md:73-74": "610000",
    "D42_carry_fixes/README.md:44-62": "bitwise prefix regression", "D46_c2c_check/README.md:8": "cmp_prefix.py",
    "VALIDATION_PLAN.md:94-102": "### G6", "VALIDATION_PLAN.md:96-100": "Legal scrambles",
    "VALIDATION_PLAN.md:97": "observes", "VALIDATION_PLAN.md:99": "independently verified full solve",
    "VALIDATION_PLAN.md:100": "target: 100 trials", "VALIDATION_PLAN.md:102": "**Pass:**",
    "VALIDATION_PLAN.md:117": "CONTACT_SLIP",
    "DECISION_LOG.md@branch:267": "P-188", "DECISION_LOG.md@branch:290-292": "G6 Full solve",
    "DECISION_LOG.md@branch:292": "G6 Full solve",
    # frozen G4 files (read-only)
    "seq_tour.py:93": "SEEDS_OK", "seq_tour.py:93-95": "RUNNER_ENV", "seq_tour.py:126": "RETRY_MAX_TOUR",
    "seq_tour.py:132": "START_STOP", "seq_tour.py:138": "CARRY_STOP", "seq_tour.py:284": "SEEDS_OK",
    "seq_tour.py:298-325": "rec = {", "seq_tour.py:312": "retry_max_tour", "seq_tour.py:504-521": "def run_phase",
    "seq_tour.py:661": "A2/I1 failed", "seq_tour.py:669": "A2/I1 failed", "seq_tour.py:672": "A7d: drop suspected",
    "seq_tour.py:1050": "CARRY_STOP", "seq_tour.py:1131-1237": "_trace", "seq_tour.py:1133-1169": "carry_logs",
    "seq_tour.py:1155-1157": "R2", "seq_tour.py:1157": "safe_stop", "seq_tour.py:1171": "safe_stop",
    "seq_tour.py:1192-1226": "turn_logs", "seq_tour.py:1236": "h.trace", "seq_tour.py:1252-1261": "def split_arrays",
    "seq_tour.py:1272-1290": "def scored_tour", "seq_tour.py:1280-1285": "SCORED_SEEDS",
    "seq_tour.py:1289": "run(seed, hold, plan_path)",
    "criteria.py:117": "RETRY_MAX_TOUR", "criteria.py:203": "CARRY_PHASES", "criteria.py:249": "FAILURE_REASON_TABLE",
    "criteria.py:249-270": "FAILURE_REASON_TABLE", "criteria.py:250": "SIM_NUMERICAL_ERROR",
    "criteria.py:264": "HANDOFF_FAILURE", "criteria.py:414": "harness_exception", "criteria.py:477": "void",
    "criteria.py:507": "def _ops_recorded", "criteria.py:566": "retry_max_tour", "criteria.py:854-881": "carry_logs",
    "criteria.py:1089": "unsupported_steps", "criteria.py:1946": "def failure_reason",
    "run.py:229": "MAX_STARTS", "run.py:474-532": "class SeqTourExecutor", "run.py:574-617": "def run_job",
    "run.py:569": "harness_exception", "run.py:764-790": "def write_trial_files",
    "compile.py:650": "MAX_EXPANSIONS", "compile.py:653-660": "def plan_for",
    "compile_batch.py:62-65": "random_scramble(L, seed)", "solver.py:357": "def solve",
}


def _target_path(name: str) -> Path | None:
    if name == "README.md":
        return HERE / "README.md"
    if name == "v1":
        return HERE / "PHASE_6_G6_PREREGISTRATION_DRAFT_v1.md"
    if name in OTHER:
        return OTHER[name]
    if name in FROZEN:
        return FROZEN[name]
    for base in (HERE, PKG):
        if (base / name).is_file():
            return base / name
    return None


_CIT = re.compile(r"(?<![\w/.@-])(?:(?P<f>[\w./-]+\.(?:py|md|sh|json))|(?P<alias>README|v1|v0|D48))"
                  r":(?P<a>\d+)(?:\s*[-–]\s*(?P<b>\d+))?|`:(?P<ca>\d+)(?:-(?P<cb>\d+))?`")


def _canon_file(f: str, line: str, start: int) -> str:
    base = f.split("/")[-1]
    if f.endswith("DECISION_LOG.md"):
        before = line[max(0, start - 12):start]
        return "DECISION_LOG.md@main" if "`main`" in before or "main " in before else "DECISION_LOG.md@branch"
    if base == "README.md" and "/" in f:
        return "/".join(f.split("/")[-2:])
    if base in ALIAS:
        return ALIAS[base]
    return base


# the space form used by REAL_EXECUTOR_INTEGRATION.md: "seq_tour.py 90-92, 279, 1259-1264"
_SPACE = re.compile(r"(?<![\w/.@-])([\w./-]+\.py) (\d+(?:-\d+)?(?:, \d+(?:-\d+)?)*)(?![\w.%])")


def citations(path: Path):
    """Yield (doc line number, canonical target, spec) for every line citation, resolving `:N` continuations to the
    last file cited in the same paragraph."""
    last = None
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            last = None
        for m in _SPACE.finditer(line):
            for part in m.group(2).split(", "):
                yield i, _canon_file(m.group(1), line, m.start()), part
        for m in _CIT.finditer(line):
            if m.group("ca"):
                if last is None:
                    continue
                tgt, a, b = last, m.group("ca"), m.group("cb")
            else:
                tgt = _canon_file(m.group("f"), line, m.start()) if m.group("f") else ALIAS[m.group("alias")]
                last = tgt
                a, b = m.group("a"), m.group("b")
            yield i, tgt, f"{a}-{b}" if b else a


def _all_citations():
    out = []
    for d in DOCS:
        if d.is_file():
            out += [(d.name, i, t, s) for i, t, s in citations(d)]
    return out


def _token_in(lines: list[str], token: str) -> bool:
    text = "\n".join(lines)
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", token):
        return re.search(rf"(?<![A-Za-z0-9_]){re.escape(token)}(?![A-Za-z0-9_])", text) is not None
    return token in text or re.sub(r"\s+", " ", token) in re.sub(r"\s+", " ", text)


def citation_problems(docs, anchors: dict, criteria_mode: str | None = None,
                      criteria_path: Path | None = None) -> tuple[list[str], list[str]]:
    """criteria.py citations name lines of the PRE file (G4 Appendix A mapping before P-202 (2)); under the mapped
    criteria they are translated by the explicit g4_reason_mode table (an unlisted moved line is reported broken).
    ``criteria_path``: read that criteria.py instead of the worktree's (the patched copy, test_d49_g4_reason_mapping)."""
    mode = GRM.in_use() if criteria_mode is None else criteria_mode
    unregistered, broken = [], []
    for d in docs:
        if not d.is_file():
            continue
        for i, tgt, spec in citations(d):
            key = f"{tgt}:{spec}"
            if tgt == "v0" or key in EXTERNAL or key in HISTORICAL:
                continue
            if key not in anchors:
                unregistered.append(f"{d.name}:{i} {key}")
                continue
            p = criteria_path if tgt == "criteria.py" and criteria_path is not None else _target_path(tgt)
            lines = p.read_text(encoding="utf-8").splitlines() if p is not None and p.is_file() else []
            a, _, b = spec.partition("-")
            lo, hi = int(a), int(b or a)
            if tgt == "criteria.py":
                try:
                    lo, hi = GRM.criteria_line(lo, mode), GRM.criteria_line(hi, mode)
                except KeyError:
                    broken.append(f"{d.name}:{i} {key}: no line under the {mode} mapping (re-pin)")
                    continue
            if not (1 <= lo <= hi <= len(lines)) or not _token_in(lines[lo - 1:hi], anchors[key]):
                broken.append(f"{d.name}:{i} {key} expects {anchors[key]!r}")
    return unregistered, broken


def test_every_line_citation_is_registered_and_holds():
    unregistered, broken = citation_problems(DOCS, ANCHORS)
    assert not unregistered, "register these citations in ANCHORS:\n" + "\n".join(unregistered)
    assert not broken, "re-pin these citations (the cited line moved or changed):\n" + "\n".join(broken)


def test_checker_catches_moved_and_unregistered_citations(tmp_path):
    doc = tmp_path / "doc.md"
    doc.write_text("Old pin: `g6_exec.py:90` G6_FROZEN; then (`:91`); new: `g6_draws.py:47` MAX_R.\n", encoding="utf-8")
    unregistered, broken = citation_problems([doc], {"g6_exec.py:90": "G6_FROZEN", "g6_draws.py:47": "MAX_R"})
    assert unregistered == ["doc.md:1 g6_exec.py:91"]          # the `:91` continuation resolves to g6_exec.py
    assert broken == ["doc.md:1 g6_exec.py:90 expects 'G6_FROZEN'"]


def test_no_stale_anchor_entries():
    used = {f"{t}:{s}" for _, _, t, s in _all_citations()}
    assert sorted(set(ANCHORS) - used) == []


def test_readme_section_line_pointers():
    """`README §19.1 (line 622)` and `README §19.6 line 689`: the line must be that section's heading."""
    readme = (HERE / "README.md").read_text(encoding="utf-8").splitlines()
    pat = re.compile(r"README §(\d+(?:\.\d+)?)[^§\n]{0,30}?\(?line (\d+)\)?")
    seen = 0
    for d in DOCS:
        if not d.is_file():
            continue
        for i, line in enumerate(d.read_text(encoding="utf-8").splitlines(), 1):
            for m in pat.finditer(line):
                sec, n = m.group(1), int(m.group(2))
                head = readme[n - 1]
                assert head.startswith("#") and re.match(rf"#+ {re.escape(sec)}[ .]", head), (d.name, i, sec, n, head)
                seen += 1
    assert seen >= 5


# --------------------------------------------------------------------------------------------------- constants
def _module_defs(path: Path) -> dict:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out = {}
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            out[n.name] = None
        elif isinstance(n, ast.Assign):
            for t in n.targets:
                for e in (t.elts if isinstance(t, ast.Tuple) else [t]):
                    if isinstance(e, ast.Name):
                        out[e.id] = n.value if not isinstance(t, ast.Tuple) else None
        elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name):
            out[n.target.id] = n.value
    return out


def _d49_modules() -> dict[str, dict]:
    mods = {}
    for f in sorted(HERE.glob("*.py")) + sorted(PKG.glob("*.py")):
        if not f.name.startswith("test_"):
            mods[f.stem] = _module_defs(f)
    return mods


MODS = _d49_modules()
FROZEN_MODS = {Path(k).stem: _module_defs(p) for k, p in FROZEN.items()}
NOT_CODE_NAMES = {"OMP_NUM_THREADS", "RUBIKNETIC_SLOW", "PYTHONPATH", "RUBIKNETIC_READ_PILOT_R2"}   # environment variables
_UNSET = object()


def _literal(v):
    try:
        return ast.literal_eval(v)
    except Exception:
        return _UNSET


def _values(name: str, mods: dict) -> list:
    return [_literal(d[name]) for d in mods.values() if name in d and d[name] is not None]


_CONST = re.compile(r"`?(?<![A-Za-z0-9_.])([A-Z][A-Z0-9_]{2,})`?\s*=\s*`?(\"[^\"]*\"|-?\d+(?:\.\d+)?|True|False|None|\(\)|\{\})"
                    r"(\s*%)?")


def constant_problems(docs) -> tuple[list[str], int]:
    bad, checked = [], 0
    for d in docs:
        if not d.is_file():
            continue
        for i, line in enumerate(d.read_text(encoding="utf-8").splitlines(), 1):
            for m in _CONST.finditer(line):
                name, raw, pct = m.group(1), m.group(2), m.group(3)
                if name in NOT_CODE_NAMES:
                    continue
                q = ast.literal_eval(raw)
                if pct:
                    q = q / 100
                vals = _values(name, MODS) or _values(name, FROZEN_MODS)
                if name in ("LOAD_ATTEMPTS", "RUNNER_ENV"):          # g6_exec copies them from G4 run.py
                    vals = _values(name, {"run": FROZEN_MODS["run"]})
                if not vals:
                    bad.append(f"{d.name}:{i} {name}: not a module-level constant of the D49 code or a frozen G4 file")
                    continue
                options = _values(name + "S", MODS)                 # a named option of an open decision
                if q not in vals and not any(isinstance(o, tuple) and q in o for o in options):
                    bad.append(f"{d.name}:{i} {name} = {raw}: code has {vals}")
                checked += 1
    return bad, checked


def test_quoted_constants_match_the_code():
    bad, checked = constant_problems(DOCS)
    assert not bad, "\n".join(bad)
    assert checked >= 20


def test_constant_checker_catches_drift(tmp_path):
    doc = tmp_path / "doc.md"
    doc.write_text("`MAX_R = 6`; `SKIP_STOP_FRACTION` = 5 %; `PATHS_DISAGREE_RULE = \"fail_solve\"` (an option); "
                   "`S1_PASS_RULE = \"8of10\"`; `NOT_A_CONSTANT_X = 1`\n", encoding="utf-8")
    bad, checked = constant_problems([doc])
    assert checked == 4
    assert [b.split(" ", 1)[1].split(" ")[0] for b in bad] == ["MAX_R", "S1_PASS_RULE", "NOT_A_CONSTANT_X:"]


def test_backticked_module_attributes_exist():
    pat = re.compile(r"`(?:rubiknetic\.g6\.)?([a-z_][a-z0-9_]*)\.([A-Za-z_][A-Za-z0-9_]*)`")
    bad = []
    for d in DOCS:
        if not d.is_file():
            continue
        for i, line in enumerate(d.read_text(encoding="utf-8").splitlines(), 1):
            for m in pat.finditer(line):
                mod, attr = m.groups()
                if attr in ("py", "sh", "md", "json", "jsonl", "txt", "log", "exe"):
                    continue
                if mod in MODS and attr not in MODS[mod]:
                    bad.append(f"{d.name}:{i} {mod}.{attr}")
                if mod in FROZEN_MODS and attr not in FROZEN_MODS[mod]:
                    bad.append(f"{d.name}:{i} {mod}.{attr} (frozen file)")
    assert not bad, "\n".join(bad)


RUNTIME_NAMES = {"ARRAY_LEDGER.json", "BEGUN.txt", "fake_compile.json", "summary.json", "trials.json", "tour.log",
                 "probe.log", "compile_dryrun_cli.txt", "trials_uncompiled.json", "STARTS.jsonl", "MANIFEST.json",
                 "LEDGER.jsonl", "G6_RUN_ATTEMPTS.jsonl", "verdict.json", "trials_s1.json"}
OTHER_BRANCH_FILES = {"inject.py", "run_stage0.sh", "render_step9.py", "PREREG_REV3_CANDIDATE.md",
                      "G4_REASON_MAPPING_PROPOSAL.md",   # g4-postpilot-prep de3e15f (P-202 (2)), read only
                      "G4_ROUND3_PROPOSAL_DRAFT.md",     # g4-pr2-rca d028661 (round-3 proposal rev 2), read only
                      "real_start.py", "d53_common.py", "seq_tour_adapter.py", "g4_freeze.py"}   # g6-s1-tools (D53)


def test_backticked_file_names_exist():
    pat = re.compile(r"`([A-Za-z0-9_./<>*-]+\.(?:py|sh|md|json|jsonl|txt))`")
    import os
    names: set[str] = set()
    for top, depth in ((REPO / "experiments", 3), (REPO / "src", 4), (REPO / "docs", 1), (REPO, 0)):
        base_n = len(top.parts)
        for root, dirs, files in os.walk(top):
            # never list the pilot's run folders (pilot_r2/run, pilot_r2/logs), large result trees or git data
            dirs[:] = [x for x in dirs if x not in ("pilot_r2", "run", "logs", ".git", "compiled", "__pycache__")]
            if len(Path(root).parts) - base_n >= depth:
                dirs[:] = []
            names.update(files)
    bad = []
    for d in DOCS:
        if not d.is_file():
            continue
        for i, line in enumerate(d.read_text(encoding="utf-8").splitlines(), 1):
            for m in pat.finditer(line):
                f = m.group(1)
                base = f.split("/")[-1]
                if any(c in f for c in "<>*") or "xx" in base or re.search(r"\d+-\d+\.json$", base):
                    continue                                       # a pattern, not a file
                if base in RUNTIME_NAMES or base in OTHER_BRANCH_FILES or (REPO / f).exists() or base in names \
                        or any((e / f).is_file() for e in (REPO / "experiments").iterdir() if e.is_dir()):
                    continue
                bad.append(f"{d.name}:{i} {f}")
    assert not bad, "\n".join(bad)


# --------------------------------------------------------------------------------------------------- G-ids
def _brief_ids() -> list[int]:
    text = (HERE / "G6_DECISION_BRIEF_DRAFT.md").read_text(encoding="utf-8")
    sec = text.split("## 2. Full list", 1)[1].split("\n## ", 1)[0]
    return [int(g) for g in re.findall(r"^\| G-(\d+) \|", sec, flags=re.M)]


def test_g_id_list_is_one_list():
    ids = _brief_ids()
    n = len(ids)
    assert ids == list(range(1, n + 1))
    for d in DOCS:
        if not d.is_file():
            continue
        text = d.read_text(encoding="utf-8")
        used = {int(g) for g in re.findall(r"(?<![\w-])G-(\d+)(?![\d])", text)}
        assert used <= set(range(1, n + 1)), (d.name, sorted(used - set(range(1, n + 1))))
        if d.name in CURRENT_LIST_DOCS:
            for m in re.finditer(r"G-1 ?\.\. ?G-(\d+)", text):
                assert int(m.group(1)) == n, (d.name, m.group(0))
    for draft in ("PHASE_6_G6_PREREGISTRATION_DRAFT_v1.md", "PHASE_6_G6_PREREGISTRATION_DRAFT_v2.md"):
        text = (HERE / draft).read_text(encoding="utf-8")
        sec = text.split("### 9.2 Open decisions", 1)[1].split("\n## ", 1)[0]
        assert [int(g) for g in re.findall(r"^\| G-(\d+) \|", sec, flags=re.M)] == ids, draft
    sheet = HERE / "G6_DECISIONS_SHEET.md"
    if sheet.is_file():
        rows = [int(g) for g in re.findall(r"^\| (?:\*\*)?G-(\d+)", sheet.read_text(encoding="utf-8"), flags=re.M)]
        assert sorted(set(rows)) == ids                             # every decision (G-11 split by stage)


# --------------------------------------------------------------------------------------------------- counts
def _collected(request) -> dict[str, int] | None:
    """Per-file counts of the tests collected in this session, or None if not every D49 test file was collected."""
    counts: dict[str, int] = {}
    for item in request.session.items:
        p = Path(str(item.fspath))
        counts[p.name] = counts.get(p.name, 0) + 1
    files = {p.name for p in HERE.glob("test_d49_*.py")} | {p.name for p in (HERE / "probes").glob("test_*.py")}
    return counts if files <= set(counts) else None


def test_per_file_test_counts_in_status(request):
    counts = _collected(request)
    if counts is None:
        pytest.skip("only meaningful when the whole D49 directory is collected")
    text = re.sub(r"\s+", " ", (HERE / "STATUS.md").read_text(encoding="utf-8"))
    quoted = re.findall(r"(\d+) (?:unit )?tests? in `(test_[\w]+\.py)`", text)
    assert len(quoted) >= 8
    for n, f in quoted:
        assert counts.get(f) == int(n), (f, n, counts.get(f))


PILOT_R2_SKIPPED = 3   # test_d49_seed_audit (1) and test_d49_compile (2): they read experiments/E9_scored_g4/pilot_r2


def test_suite_count_quoted_consistently(request):
    status = re.sub(r"\s+", " ", (HERE / "STATUS.md").read_text(encoding="utf-8"))
    m = re.search(r"\*\*(\d+) passed, (\d+) skipped, (\d+) xfailed\*\*", status)
    assert m
    passed, skipped, xfailed = map(int, m.groups())
    one = re.sub(r"\s+", " ", (HERE / "G6_FOR_THE_USER.md").read_text(encoding="utf-8"))
    assert f"{passed} tests pass" in one
    # since 2026-12-20 the skips are the opt-in slow test plus PILOT_R2_SKIPPED tests that read pilot_r2 files
    # (skipped unless RUBIKNETIC_READ_PILOT_R2=1; STATUS quotes the default run)
    m2 = re.search(r"\*\*\d+ passed, \d+ skipped, \d+ xfailed\*\*[^.]*?(\d+) (?:of them )?(?:tests? )?that reads? "
                   r"`?pilot_r2`? files", status)
    assert m2 and int(m2.group(1)) == PILOT_R2_SKIPPED
    assert f"{skipped - PILOT_R2_SKIPPED} opt-in slow test skipped" in one and f"{xfailed} review probe" in one
    assert f"{PILOT_R2_SKIPPED} tests that read pilot_r2 files skipped" in one
    counts = _collected(request)
    if counts is not None:
        assert sum(counts.values()) == passed + skipped + xfailed


@pytest.mark.parametrize("draft", ["PHASE_6_G6_PREREGISTRATION_DRAFT_v1.md", "PHASE_6_G6_PREREGISTRATION_DRAFT_v2.md"])
def test_pinned_file_count_and_list_in_v1(draft):
    from g6_integrity import CODE_FILES
    v1 = re.sub(r"\s+", " ", (HERE / draft).read_text(encoding="utf-8"))
    sec = v1.split("### 2.1 Files pinned at the freeze", 1)[1].split("**Not pinned", 1)[0]
    d49 = [f for f in CODE_FILES if f.startswith("experiments/")]
    pkg = [f for f in CODE_FILES if f.startswith("src/")]
    assert f"{len(d49)} D49 files" in sec and f"{len(pkg)} package files" in sec
    listed = set(re.findall(r"`(?:src/rubiknetic/g6/)?([\w]+\.py)`", sec))
    assert listed == {f.split("/")[-1] for f in CODE_FILES}


def test_dry_verdict_field_count_quoted():
    rep = json.loads((HERE / "results" / "d10_dry_verdict_2026-12-19.json").read_text(encoding="utf-8"))
    n = rep["fields_compared"]
    for name in ("STATUS.md", "PHASE_6_G6_PREREGISTRATION_DRAFT_v1.md", "PHASE_6_G6_PREREGISTRATION_DRAFT_v2.md"):
        text = re.sub(r"\s+", " ", (HERE / name).read_text(encoding="utf-8"))
        pairs = re.findall(r"(\d+) fields compared|agree on (\d+) fields", text)
        quoted = {int(a or b) for a, b in pairs}
        assert quoted == {n}, (name, quoted, n)


def test_rule_b_needs_both_g27_rules_count_as_failure():
    """Review REVIEW_G24_IVB.md F2: G-24 (iv) b re-runs another trial only because the skipped one stays a failure in
    k/N, which holds only while both G-27 rules are "count_as_failure"; g6_rerun refuses b otherwise, and draft v2
    says so."""
    import g6_rerun as RR
    import g6_verdict as V
    assert V.NO_RECORD_RULE == "count_as_failure" and V.NEVER_STARTED_AT_END_RULE == "count_as_failure"
    assert RR.g27_problems() == []
    v2 = re.sub(r"\s+", " ", (HERE / "PHASE_6_G6_PREREGISTRATION_DRAFT_v2.md").read_text(encoding="utf-8"))
    assert "refused unless both G-27 rules count a trial without a record as a failure" in v2
