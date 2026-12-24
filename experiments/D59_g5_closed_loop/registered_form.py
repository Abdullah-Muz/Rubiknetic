"""D59 revision 5: the registered form (review finding N8; DEVELOPMENT; UNSCORED; 2026-12-24).

``registered_form.json`` names everything that a registered run and its scorers must use, and the registered list names the SHA-256 of that file
(field ``form``). Runner, verdict and re-scorer compare what they are given with it; the re-scorer has its own code (``rescore_form``).

  witness    {url, branch, file} of the remote branch that must show the witness after every tour
  reader     {class: "module:Class", settings: name of the table in reader_settings.json, robot_mask: "module:function" or null}
  planner    "module:Class"
  executor   {class, name}
  code       {file: SHA-256}: every file of ``loop_runner.code_sha256()``, and the files of reader, mask, planner and executor

A class is compared by module and name, exactly: a subclass is another class. That the module is the pinned file follows from ``code``.
"""
from __future__ import annotations

import hashlib
import inspect
import json
from pathlib import Path

import expected_slide as X

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
FORM = HERE / "registered_form.json"
KEYS = {"schema", "note", "witness", "reader", "planner", "executor", "code"}
SCHEMA = "d59-g5-registered-form-v1"


def file_sha256(p: Path) -> str:
    """As ``planner_adapter.file_sha256``: line ends do not count."""
    return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def load(doc: dict) -> tuple[dict, list[str]]:
    """(form, problems). The form counts only if its hash stands in the list."""
    try:
        raw = FORM.read_bytes()
        f = json.loads(raw)
    except (OSError, ValueError):
        return {}, ["the registered form cannot be read"]
    if set(f) != KEYS or f["schema"] != SCHEMA:
        return {}, ["the registered form has other fields"]
    empty = sorted(k for k, v in f.items() if v is None)
    if empty:
        return {}, [f"the registered form is not pinned yet: {', '.join(empty)}"]
    if hashlib.sha256(raw).hexdigest() != doc.get("form"):
        return {}, ["the registered form is not the one that the list names"]
    if set(f["witness"]) != {"url", "branch", "file"} or set(f["reader"]) != {"class", "settings", "robot_mask"} or set(f["executor"]) != {"class", "name"}:
        return {}, ["the registered form has other fields"]
    return f, []


def name_of(x) -> str:
    x = x if inspect.isclass(x) or inspect.isroutine(x) else type(x)
    return f"{x.__module__}:{x.__qualname__}"


def in_code(x, form: dict) -> bool:
    """The file that defines ``x`` is one of the pinned ones."""
    try:
        x = x if inspect.isclass(x) or inspect.isroutine(x) else type(x)
        return Path(inspect.getsourcefile(x)).resolve().relative_to(REPO).as_posix() in form["code"]
    except (TypeError, ValueError):
        return False


def one(what: str, x, want: str | None, form: dict) -> list[str]:
    if x is None and want is None:
        return []
    if x is None or want is None or name_of(x) != want or not in_code(x, form):
        return [f"registered data: the {what} is {'none' if x is None else name_of(x)}, not {want} from the pinned files"]
    return []


def slide_problems(robot: dict | None) -> list[str]:
    """The table of the usual slide must be one for the robot, grip, carry and programs of today (review U1). ``robot``: the model that the executor really loads (V4), from the executor at the
    start, from the manifest afterwards."""
    if robot is None:
        return ["registered data: the executor does not say which robot model it loads"]
    try:
        return [f"registered data: {x}" for x in X.problems(json.loads(X.TABLE.read_text()), X.settings_now(robot=robot))]
    except (OSError, ValueError) as e:
        return [f"registered data: the table of the usual slide cannot be read ({type(e).__name__})"]


def code_problems(form: dict, needed: dict) -> list[str]:
    """``needed``: ``loop_runner.code_sha256()``. Every pinned file is hashed again, here and now."""
    out = [f"registered data: {f} is not in the pinned code list" for f in sorted(set(needed) - set(form["code"]))]
    return out + [f"registered data: {f} is not the pinned file" for f, h in sorted(form["code"].items()) if not (REPO / f).is_file() or file_sha256(REPO / f) != h]


def reader_problems(form: dict, reader) -> list[str]:
    out = one("reader", reader, form["reader"]["class"], form)
    if not out and getattr(reader, "settings", None) != form["reader"]["settings"]:
        out = [f"registered data: the reader's settings are {getattr(reader, 'settings', None)}, not {form['reader']['settings']}"]
    return out + one("robot mask", getattr(reader, "parts_of", None), form["reader"]["robot_mask"], form)


def executor_problems(form: dict, executor) -> list[str]:
    return one("executor", executor, form["executor"]["class"], form) + (
        [] if getattr(executor, "name", None) == form["executor"]["name"] else [f"registered data: the executor calls itself {getattr(executor, 'name', None)!r}"])
