"""Test aid of revision 5: a made-up run in the registered FORM, with a pinned form, a remote branch in a temporary folder, and an executor and readers that the
form names. Development seeds. Nothing here is a registered list, and nothing passes the form of the repository itself, which is not filled."""
from __future__ import annotations

import hashlib
import json
import subprocess

import loop_combined as LC
import loop_runner as R
import loop_trials as LT
import loop_verdict as V
import offline_list as OL
import pushed as P
import registered_form as RF
import rescore_form as SF
import standin_executor as SE
import test_d59_revision4 as T
from rubiknetic.g5_scoring import attempts as A

HERE = "experiments/D59_g5_closed_loop/tests/"


class Readers(T.BlockReaders):
    settings, parts_of = "CFG14", None


class Executor(SE.PausingExecutor):
    """As the made-up executor with a robot's tour beside it (in this process), but the simulator's slip is never exactly zero, as in a real simulation."""
    reader_name = "registered_aid:Readers"
    name = "made-up executor that the test form names"
    robot_model = __file__                                    # stands for the robot file that a real executor loads (revision 10)
    truth = staticmethod(lambda tid, k, slip: [slip[0] + 1e-4 * (k + 1), slip[1] + 1e-4])

    def __init__(self, planner, **kw):
        super().__init__(planner, **{"processes": False, **kw})

    def run_tour(self, t, hidden):
        self.tid = t["tid"]
        return super().run_tour(t, hidden)

    def open_frames(self, store):
        real = store.new_check
        store.new_check = lambda time, data, truth=None: real(time, data, {**truth, "slip": self.truth(self.tid, store.k + 1, truth["slip"])})
        super().open_frames(store)


class World:
    def __init__(self, tmp, planner, monkeypatch, *, form=None):
        self.tmp, self.planner, self.patch = tmp, planner, monkeypatch
        self.url = tmp / "remote.git"
        subprocess.run(["git", "init", "--quiet", "--bare", str(self.url)], check=True)
        self.form = {"schema": RF.SCHEMA, "note": "test", "witness": {"url": str(self.url), "branch": "g5-witness", "file": "witness.jsonl"},
                     "reader": {"class": "registered_aid:Readers", "settings": "CFG14", "robot_mask": None}, "planner": "camera_planner:PlanFromReading",
                     "executor": {"class": "registered_aid:Executor", "name": Executor.name},
                     "code": {**R.code_sha256(), HERE + "registered_aid.py": RF.file_sha256(RF.REPO / HERE / "registered_aid.py")}, **(form or {})}
        p = tmp / "form.json"
        p.write_text(json.dumps(self.form))
        monkeypatch.setattr(RF, "FORM", p), monkeypatch.setattr(SF, "PINNED", p)
        monkeypatch.setattr(R, "tree_status", lambda: []), monkeypatch.setattr(R, "free_gb", lambda: 64.0)
        monkeypatch.setattr(P, "WAIT_S", 0.0)
        monkeypatch.setattr(RF, "slide_problems", lambda robot: [] if robot else ["no robot named"]), monkeypatch.setattr(SF, "_foreign_table", lambda root, loaded: [] if loaded else ["no robot named"])      # tested in test_d59_revision9.py
        named = T.files(tmp / "s1")
        doc = LT.build("S7", OL.MADE_UP, OL.written_sequences(12), {t["tid"]: {"sensor": T.NOMINAL, "calibration": named["base"]} for t in LT.rows("S7")})
        firsts = SE.plans(tmp / "plans", doc["trials"])
        doc.update(data=OL.REGISTERED, form=hashlib.sha256(p.read_bytes()).hexdigest())
        for n, t in enumerate(doc["trials"]):
            t["seed"] = 886310 + n
            t["first_plan"] = firsts[t["tid"]]
        self.doc, self.out, self.reg = doc, tmp / "run", tmp / "registry.jsonl"
        self.iso = tmp / "isolation.json"
        self.iso.write_text(json.dumps({"commit": "c", "tests": {k: True for k in V.ISOLATION_TESTS}}))
        A.declare_attempt(self.reg, LT.sha256(doc), "smoke", "S7", self.out, "t")

    def executor(self, **kw):
        return Executor(self.planner, eyes=T.BlockEyes(), readers=Readers(), **kw)

    def run(self, ex=None, **kw):
        kw = {"calibrations": self.tmp / "s1", "plans": self.tmp / "plans", "isolation": self.iso, **kw}
        return R.execute(self.out, self.doc, ex or self.executor(), self.reg, commit="c", **kw)

    def judge(self, **kw):
        return LC.combined(self.out, self.doc, self.reg, **{"planner": self.planner, "reader": Readers(), "isolation": self.iso, **kw})
