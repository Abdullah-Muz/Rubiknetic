"""No-model guard for the PR3 kit dry run (REHEARSAL ONLY): after `import mujoco`, building a model or a renderer
raises and is logged to $PR3_GUARD_LOG, so no MuJoCo model is built and nothing is simulated or rendered."""
import importlib.abc
import importlib.machinery
import os
import sys

_BLOCK = (("MjModel", "from_xml_path"), ("MjModel", "from_xml_string"), ("MjModel", "from_binary_path"),
          ("MjSpec", "compile"), ("Renderer", "__init__"))


def _blocked(name):
    def f(*a, **k):
        try:
            with open(os.environ.get("PR3_GUARD_LOG", "/dev/null"), "a") as fh:
                fh.write(f"blocked {name} pid {os.getpid()} argv {sys.argv[:3]}\n")
        except OSError:
            pass
        raise RuntimeError(f"PR3 dry-run guard: {name} blocked (no MuJoCo model is built in a dry run)")
    return f


class _Finder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path, target=None):
        if fullname != "mujoco":
            return None
        sys.meta_path.remove(self)
        try:
            spec = importlib.util.find_spec("mujoco")
        finally:
            sys.meta_path.insert(0, self)
        if spec is None or spec.loader is None:
            return spec
        orig = spec.loader.exec_module

        def exec_module(module):
            orig(module)
            for cls, attr in _BLOCK:
                c = getattr(module, cls, None)
                if c is not None:
                    try:
                        setattr(c, attr, staticmethod(_blocked(f"mujoco.{cls}.{attr}")) if attr != "__init__"
                                else _blocked(f"mujoco.{cls}"))
                    except (TypeError, AttributeError):
                        setattr(module, cls, _blocked(f"mujoco.{cls}"))
        spec.loader.exec_module = exec_module
        return spec


import importlib.util  # noqa: E402
sys.meta_path.insert(0, _Finder())
