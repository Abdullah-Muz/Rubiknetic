"""Older tests of the runner's file bookkeeping resume lists that carry no interruption rule. The runner refuses that now
(draft v3.1); these tests switch the refusal off. The tests of the rule itself run with the real settings."""
import sys

import pytest

RULE_TESTS = ("test_d49_interruptions", "test_d49_v31_rules", "test_d49_review_v31_code", "test_d49_go", "test_d49_review_go", "test_d49_review_go2",
              "test_review_go3", "test_review_go4", "test_d49_planned_code",
              "test_d49_review_planned_code", "test_d53_whole_path",
              "test_d53_review_last_check", "test_d53_registered_list", "test_d49_camera_run", "test_d49_camera_processes", "test_d53_review_camera_route")


@pytest.fixture(autouse=True)
def _older_resumes(request, monkeypatch):
    X = sys.modules.get("g6_exec")
    if X is not None and request.module.__name__ not in RULE_TESTS:
        monkeypatch.setattr(X, "RESUME_WITHOUT_RULE", True)
    yield
