"""Which programs and data files can the compiler reach, by name OR by path? Read from the source; nothing is imported or run (UNSCORED; G6_COMPILER_GUARD_2026-12-24.md, section 8).

The first short real start failed because ``E4_scored_m4/run.py`` loads ``E1_scored/run.py`` by its path and does not enter it among the modules, while the list had been made from the modules.

The walk begins at ``g6_compile_inside.py`` and goes on until nothing new appears:
  * a program that is loaded: its top-level code counts as run (without ``if __name__ == "__main__"``)
  * a function counts as run as soon as its bare NAME is used anywhere in code that counts as run, whatever object it is asked from. That is too much rather than too little
  * the paths in a top-level constant (``FROZEN = [...]``) count only when that constant is used in code that counts as run
  * in code that counts as run, every import is followed (all folders that the programs put on ``sys.path``), and every expression that gives the path of an existing file of the project is written down
  * a loader or a reading whose path cannot be worked out, a path that is put together at run time, a search for files (``glob`` and the like) and an unknown import are written down as open questions
What is not on the list of files must be explained by hand (``EXPLAINED``); a test compares. Not seen: names made at run time (``getattr`` with a computed name), and what C code opens."""
from __future__ import annotations

import ast
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
START, ENTRY = "experiments/D49_g6_offline/g6_compile_inside.py", "prepare"             # what the guard calls; the parts that it hands out are named in it
PROGRAM_PATH = ("experiments/D49_g6_offline", "experiments/D28_g4_planner", "experiments/D22_face_reach", "src")
PACKAGES = ("mujoco", "numpy", "scipy")
READS = ("open", "read_text", "read_bytes", "from_file", "from_xml_path", "loadtxt", "genfromtxt", "load_npz", "memmap")
MODEL = "third_party_cad"                      # the robot model: git does not follow it, so it need not be here
SEARCHES = ("glob", "rglob", "iterdir", "listdir", "scandir", "walk")


class _Unknown(Exception):
    pass


def value(n, env: dict):
    """A string or path that an expression gives, from constants, ``HERE``-like names and the usual path operations."""
    if isinstance(n, ast.Constant) and isinstance(n.value, (str, int)):
        return n.value
    if isinstance(n, ast.Name) and n.id in env:
        return env[n.id]
    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div):
        a, b = value(n.left, env), value(n.right, env)
        if isinstance(a, Path) and isinstance(b, (str, Path)):
            return a / b
    if isinstance(n, ast.Attribute):
        if n.attr in env.get("\0modules", {}).get(getattr(n.value, "id", None), {}):              # M4.D8: a name of another program
            return env["\0modules"][n.value.id][n.attr]
        try:
            a = value(n.value, env)
        except _Unknown:                                                      # M4.D8, where M4 was loaded by path: if every program that has this name gives it the same value, that one
            same = {str(e[n.attr]) for e in env.get("\0all", lambda: ())() if isinstance(e.get(n.attr), Path)}
            if len(same) != 1:
                raise
            return Path(same.pop())
        if isinstance(a, Path) and n.attr in ("parent", "parents"):
            return a.parent if n.attr == "parent" else list(a.parents)
    if isinstance(n, ast.Subscript):
        a, i = value(n.value, env), value(n.slice, env)
        if isinstance(a, list) and isinstance(i, int) and i < len(a):
            return a[i]
    if isinstance(n, ast.Call):
        f = n.func
        if isinstance(f, ast.Name) and f.id in ("Path", "str") and len(n.args) == 1:
            a = value(n.args[0], env)
            return Path(a) if f.id == "Path" else str(a)
        if isinstance(f, ast.Attribute) and f.attr in ("resolve", "absolute", "as_posix") and not n.args:
            return value(f.value, env)
        if isinstance(f, ast.Attribute) and f.attr == "joinpath":
            return value(f.value, env).joinpath(*(value(a, env) for a in n.args))
        if isinstance(f, ast.Attribute) and f.attr == "join" and ast.unparse(f.value).endswith("path"):
            return Path(value(n.args[0], env)).joinpath(*(value(a, env) for a in n.args[1:]))
    raise _Unknown


def _own(nodes):
    """All nodes below these, functions inside them included."""
    for n in nodes:
        yield from ast.walk(n)


PATH_CALLS = ("Path", "str", "resolve", "absolute", "as_posix", "joinpath", "join")


def _only_named(n):
    """The nodes of a constant that merely name something. What is handed to a function, as in ``D11 = _load("d11", HERE / "d11.py")``, is used at once and is not among them."""
    yield n
    if not isinstance(n, ast.Call) or (n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, "id", "")) in PATH_CALLS:
        for c in ast.iter_child_nodes(n):
            yield from _only_named(c)


def _is_main(s) -> bool:
    return isinstance(s, ast.If) and "__name__" in ast.unparse(s.test)


class Program:
    """One file: its constants, its top-level code, its functions."""

    def __init__(self, f: Path, name: str):
        self.f, self.name, tree = f, name, ast.parse(f.read_text(encoding="utf-8"))
        self.env, self.top, self.functions, self.constants = {"__file__": f, "\0modules": {}}, [], {}, {}
        self._part(tree.body, "")
        self.tree = tree
        self.settle()

    def settle(self) -> None:
        for s in ast.walk(self.tree):                                              # constants, wherever they are set; the first one counts
            if isinstance(s, ast.Assign) and len(s.targets) == 1 and isinstance(s.targets[0], ast.Name) and s.targets[0].id not in self.env:
                try:
                    self.env[s.targets[0].id] = value(s.value, self.env)
                except (_Unknown, TypeError, ValueError, AttributeError, IndexError):
                    pass

    def _part(self, body, where):
        for s in body:
            if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self.functions.setdefault(s.name, []).append((where + s.name, s))
                self.top += [*s.decorator_list, *s.args.defaults, *(d for d in s.args.kw_defaults if d)]
            elif isinstance(s, ast.ClassDef):
                self.top += [*s.decorator_list, *s.bases]
                self.functions.setdefault(s.name, []).extend((f"{where}{s.name}.{m.name}", m) for m in s.body if isinstance(m, ast.FunctionDef) and m.name.startswith("__"))
                self._part(s.body, f"{where}{s.name}.")
            elif not _is_main(s):
                self.top.append(s)
                for t in s.targets if isinstance(s, ast.Assign) else [s.target] if isinstance(s, ast.AnnAssign) and s.value else []:
                    for n in ast.walk(t):
                        if isinstance(n, ast.Name):
                            self.constants.setdefault(n.id, []).append(s.value)


class Walk:
    def __init__(self, repo: Path = REPO, start: str = START, path=PROGRAM_PATH, entry: str = ENTRY):
        self.repo, self.folders = Path(repo), [Path(repo) / p for p in path]
        self.programs, self.used, self.done, self.why, self.files, self.later = {}, {entry}, set(), {}, {}, []
        self.data, self.model, self.open, self.library = {}, {}, {}, set()
        self.load(self.repo / start, ("the guard", "the beginning"))
        while self.step():
            pass

    def there(self, f: Path) -> bool:
        if f not in self.files:
            self.files[f] = f.is_file()
        return self.files[f]

    # ---- programs
    def rel(self, f: Path) -> str:
        return Path(f).relative_to(self.repo).as_posix()

    def load(self, f: Path, why: tuple) -> None:
        n = self.rel(f)
        self.why.setdefault(n, set()).add(why)
        if n not in self.programs:
            p = self.programs[n] = Program(f, n)
            p.env["\0all"] = lambda: [q.env for q in self.programs.values()]

    def find(self, module: str) -> list[Path]:
        """The files of a dotted module in the folders of ``sys.path``; its packages first."""
        out, parts = [], module.split(".")
        for d in self.folders:
            if len(parts) == 1 and self.there(d / f"{parts[0]}.py"):
                return [d / f"{parts[0]}.py"]
            if self.there(d / parts[0] / "__init__.py"):
                here = d
                for p in parts:
                    if self.there(here / p / "__init__.py"):
                        here, out = here / p, [*out, here / p / "__init__.py"]
                    else:
                        out += [here / f"{p}.py"] if self.there(here / f"{p}.py") else []
                        break
                return out
        return []

    def module(self, name: str, p: Program, where: str, names=()) -> None:
        found = self.find(name)
        for n in names:                                                       # from package import module
            found += [f for f in self.find(f"{name}.{n}") if f not in found]
        if found:
            self.open.pop((p.name, where, f"import {name}"), None)
        for f in found:
            self.load(f, (p.name, where))
        if not found:
            top = name.partition(".")[0]
            if top in sys.stdlib_module_names or top in PACKAGES:
                self.library.add(name)
            else:                                                             # its folder may be put on the path by a program that comes later
                self.later.append((name, p, where, names))
                self.open[(p.name, where, f"import {name}")] = "no such file on the paths"

    # ---- one round
    def step(self) -> bool:
        before = len(self.done), len(self.programs), len(self.used), len(self.folders)
        for p in list(self.programs.values()):
            self.unit(p, "top level", p.top)
            for name in [n for n in p.constants if n in self.used and (p.name, "constant", n) not in self.done]:
                self.done.add((p.name, "constant", name))
                for n in _own(p.constants[name]):
                    self.path(n, p, f"constant {name}")
            for name in [n for n in p.functions if n in self.used]:
                for where, f in p.functions[name]:
                    self.unit(p, where, f.body)
        if len(self.folders) != before[3]:
            again, self.later = self.later, []
            for x in again:
                self.module(*x)
        return before != (len(self.done), len(self.programs), len(self.used), len(self.folders))

    def unit(self, p: Program, where: str, body: list) -> None:
        if (p.name, where) in self.done:
            return
        self.done.add((p.name, where))
        params = {a.arg for _, f in p.functions.get(where.rpartition(".")[2], []) for a in (*f.args.args, *f.args.kwonlyargs)}
        fixed = {id(n) for v in p.constants.values() for e in v for n in _only_named(e)} if where == "top level" else set()
        for n in _own(body):
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
                self.used.add(n.id)
            elif isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Load):
                self.used.add(n.attr)
            elif isinstance(n, ast.Import):
                for a in n.names:
                    self.module(a.name, p, where)
                    self.alias(p, a.asname or a.name, self.find(a.name))
            elif isinstance(n, ast.ImportFrom):
                name = n.module or ""
                if n.level:
                    home = p.f.parent if n.level == 1 else p.f.parents[n.level - 1]
                    base = ".".join(home.relative_to(max((d for d in self.folders if home.is_relative_to(d) and not self.there(d / "__init__.py")), key=lambda d: len(d.parts))).parts)
                    name = f"{base}.{name}".strip(".")
                self.module(name, p, where, [a.name for a in n.names])
                self.used |= {a.name for a in n.names}
            if isinstance(n, ast.Call):
                self.call(n, p, where, params)
            if isinstance(n, ast.expr) and id(n) not in fixed:
                self.path(n, p, where)

    def alias(self, p: Program, name: str, files: list) -> None:
        if files:
            q = self.programs.get(self.rel(files[-1]))
            if q:
                p.env["\0modules"][name] = {k: v for k, v in q.env.items() if k[0] != "\0"}
                p.settle()

    def call(self, n: ast.Call, p: Program, where: str, params: set) -> None:
        name = n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, "id", "")
        if name in ("insert", "append") and ast.unparse(n.func).startswith("sys.path"):
            try:
                d = Path(value(n.args[-1], p.env))
                if d not in self.folders and d.is_dir():
                    self.folders.insert(0, d)
            except _Unknown:
                self.open[(p.name, where, ast.unparse(n))] = "a folder that is not known"
        elif name in ("spec_from_file_location", "run_path", "SourceFileLoader", "import_module", "__import__", "run_module", "exec", "eval"):
            a = n.args[1] if name in ("spec_from_file_location", "SourceFileLoader") and len(n.args) > 1 else n.args[0]
            try:
                v = value(a, p.env)
            except (_Unknown, TypeError):
                v = None
            if v is None and not ({x.id for x in ast.walk(a) if isinstance(x, ast.Name)} & params):        # a parameter: the callers' paths are found where they are written
                self.open[(p.name, where, ast.unparse(n)[:120])] = "a loader whose program is not known"
            elif isinstance(v, str) and name in ("import_module", "__import__", "run_module"):
                self.module(v, p, where)
        elif (name in READS or name == "load" and ast.unparse(n.func).startswith("np.")) and (isinstance(n.func, ast.Attribute) or n.args):
            a = n.args[0] if n.args and name not in ("read_text", "read_bytes") else n.func.value if isinstance(n.func, ast.Attribute) else None
            try:
                value(a, p.env)
            except (_Unknown, TypeError, ValueError, AttributeError, IndexError):
                self.open[(p.name, where, ast.unparse(n)[:120])] = "a reading whose file is not known"
        elif name in SEARCHES and isinstance(n.func, ast.Attribute):
            self.open[(p.name, where, ast.unparse(n)[:120])] = "a search for files"

    def path(self, n, p: Program, where: str) -> None:
        if not isinstance(n, (ast.BinOp, ast.Call, ast.Name, ast.Constant, ast.Attribute)) or not isinstance(getattr(n, "ctx", ast.Load()), ast.Load):
            return
        try:
            v = value(n, p.env)
        except (_Unknown, TypeError, ValueError, AttributeError, IndexError):
            if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div):
                try:
                    if isinstance(value(n.left, p.env), Path):
                        self.open[(p.name, where, ast.unparse(n)[:120])] = "a path that is put together at run time"
                except (_Unknown, TypeError, ValueError, AttributeError, IndexError):
                    pass
            return
        if isinstance(v, str) and not (v.startswith(("experiments/", "src/")) or v.startswith(str(self.repo))):
            return
        if not isinstance(v, (str, Path)):
            return
        f = self.repo / v
        if f.is_relative_to(self.repo / MODEL) and f.suffix:
            self.model.setdefault(self.rel(f), set()).add((p.name, where))
        elif f.is_relative_to(self.repo) and f != p.f and self.there(f):
            if f.suffix == ".py":
                self.load(f, (p.name, where))
            else:
                self.data.setdefault(self.rel(f), set()).add((p.name, where))


# Places in listed programs that name a file which is NOT on the list, and why the compiler does not get there. Every one was read. (program, function or constant): reason
_E, _D13, _BM = "experiments/{}/run.py".format, "experiments/D13_rest_slip_mechanism/d13_run.py", "experiments/P2_robot_model/build_model.py"
_NAMES = "a list of file names; at import the lists are only joined. Used to ask git for changes before a scored run, and for its records"
_RUN = "part of a scored run of an earlier gate (its trials, magnets and checks); the compiler builds no magnets and runs no trial"
_MAKES = "makes the robot model from its sources; only that program's own command line calls it. The compiler opens the finished model"
EXPLAINED = {
    (_E("E4_scored_m4"), "constant M4_FROZEN_PATHS"): _NAMES, (_E("E5_scored_m5"), "constant M5_FROZEN_PATHS"): _NAMES, (_E("E7_scored_m7"), "constant M7_FROZEN_PATHS"): _NAMES,
    ("src/rubiknetic/cube_physics/scored.py", "constant FROZEN_PATHS"): _NAMES,
    (_E("E4_scored_m4"), "v3_record_for"): _RUN, (_E("E4_scored_m4"), "magnet_availability"): _RUN, (_E("E4_scored_m4"), "table_path"): _RUN, (_E("E4_scored_m4"), "_sha256"): _RUN,
    (_E("E5_scored_m5"), "constant PAIR_CHECK"): _RUN, (_E("E5_scored_m5"), "v3_matches"): _RUN, (_E("E5_scored_m5"), "v3_rule"): _RUN,
    (_D13, "run_job"): _RUN, (_D13, "result_path"): _RUN, (_D13, "capture_path"): _RUN, ("src/rubiknetic/cube_physics/magnets.py", "near_field_tables"): _RUN,
    ("experiments/D8_alignment/d8_1b_stage1.py", "constant OUT"): "a folder for its own results; the name is put together at import, nothing is opened",
    (_BM, "build"): _MAKES, (_BM, "_build_tree"): _MAKES, (_BM, "_check_efforts_against_yaml"): _MAKES,
    ("experiments/D49_g6_offline/g6_compile.py", "sha256_file"): "asked for compile_batch.py only, which is on the list",
    ("experiments/D22_face_reach/graph.py", "load"): "gets the path of reach.json from the planner; on the list",
    ("experiments/D18_two_arm_m7/layout.py", "calib"): "the gripper's calibration; on the list as a private file",
    ("experiments/D17_real_holder_m7/hold.py", "robot_spec"): "the robot model; on the list as private files, its meshes included"}
NOT_NEEDED = {"src/rubiknetic/cube_solve/solver.py": "nobody asks for it inside; it is on the list since the first stand-in tests and does no harm"}


def differences(listed: set, walk: Walk, explained: dict | None = None) -> dict:
    """{"missing": files that a listed program reaches and that are neither listed nor explained, "open": questions in listed programs without an explanation, "unused": explanations nobody needs,
    "not reached": listed files that the walk does not find}"""
    explained, used = EXPLAINED if explained is None else explained, set()

    def clear(places) -> list:
        left = []
        for p in places:
            if p in explained:
                used.add(p)
            elif p[0] in listed:                                              # a place in a program that is not listed itself is reached only through a place that is asked here
                left.append(p)
        return left
    missing = {f: left for f, places in {**walk.why, **walk.data}.items() if f not in listed and (left := clear(places))}
    questions = {k: v for k, v in walk.open.items() if clear([k[:2]])}
    return {"missing": missing, "open": questions, "unused": sorted(set(explained) - used), "not reached": sorted(listed - set(walk.programs) - set(walk.data))}
