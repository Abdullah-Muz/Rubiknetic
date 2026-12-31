"""Takes the place of ``mujoco`` and of D28's ``planner.py`` in the rehearsal of the compiler's start (UNSCORED; g6_compiler_rehearsal.py). It can be imported, asked for any name and called; it does nothing."""


class Anything:
    def __init__(self, *_a, **_k):
        pass

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return Anything()

    def __call__(self, *_a, **_k):
        return Anything()


class MjSpec(Anything):
    def compile(self):
        return Anything()


def __getattr__(name):
    if name.startswith("__"):
        raise AttributeError(name)
    return type(name, (Anything,), {}) if name[:1].isupper() else Anything()
