"""Deterministic state-tool tests. These do not test LLM quality or API wiring."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "skill_state.py"
spec = importlib.util.spec_from_file_location("skill_state", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def feedback(task="task-1", explicit=True, category="verification", task_type="implementation"):
    return {"task_id": task, "task_type": task_type, "category": category,
            "source": "user" if explicit else "main-review", "user_explicit": explicit,
            "summary": "Test fixture: add failure-path checking.",
            "observations": ["Test fixture, not a real model result."],
            "evidence_refs": ["test-fixture:negative-path"],
            "metrics": {"accepted": None, "latency_seconds": None, "cost_usd": None, "repair_rounds": None}}


def rule(refs, kind="require_check", value="negative_path", task_type="implementation"):
    return {"task_type": task_type, "kind": kind, "value": value,
            "reason": "Test fixture rule", "feedback_ids": refs,
            "static_review": {"positive_case": "R06", "counterexample_case": "R01", "result": "pass"}}


class StateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.project = Path(self.temp.name)
        self.store = mod.Store(self.project)

    def tearDown(self):
        self.temp.cleanup()

    def record(self, payload=None):
        return self.store.record(payload or feedback())["feedback_id"]

    def apply_one(self):
        return self.store.apply(rule([self.record()]), 0, "auto")

    def test_show_does_not_create_directory(self):
        self.assertFalse(self.store.show()["initialized"])
        self.assertFalse(self.store.directory.exists())

    def test_init_is_idempotent_and_private(self):
        self.store.initialize()
        before = self.store.path.read_bytes()
        self.store.initialize()
        self.assertEqual(before, self.store.path.read_bytes())
        self.assertIn("*", (self.store.directory / ".gitignore").read_text())
        self.assertEqual(self.store.path.stat().st_mode & 0o777, 0o600)

    def test_explicit_feedback_auto_apply(self):
        result = self.apply_one()
        self.assertEqual(result["policy_revision"], 1)
        self.assertEqual(result["live_status"], "pending_live")
        self.assertEqual(len(self.store.read()["rules"]), 1)

    def test_ambiguous_single_event_cannot_auto_apply(self):
        ref = self.record(feedback(explicit=False, category="unknown"))
        with self.assertRaises(mod.StateError):
            self.store.apply(rule([ref]), 0, "auto")
        self.assertEqual(self.store.read()["policy_revision"], 0)

    def test_repeated_independent_tasks_can_apply(self):
        a = self.record(feedback("a", explicit=False))
        b = self.record(feedback("b", explicit=False))
        self.assertEqual(self.store.apply(rule([a,b]), 0, "auto")["policy_revision"], 1)

    def test_repeated_same_task_is_not_independent(self):
        a = self.record(feedback("a", explicit=False))
        b = self.record(feedback("a", explicit=False))
        with self.assertRaises(mod.StateError):
            self.store.apply(rule([a,b]), 0, "auto")

    def test_runtime_failures_do_not_auto_rewrite_policy(self):
        a = self.record(feedback("a", explicit=False, category="runtime"))
        b = self.record(feedback("b", explicit=False, category="runtime"))
        with self.assertRaises(mod.StateError):
            self.store.apply(rule([a,b]), 0, "auto")

    def test_cross_task_type_generalization_rejected(self):
        ref = self.record()
        with self.assertRaises(mod.StateError):
            self.store.apply(rule([ref], task_type="frontend"), 0, "auto")

    def test_missing_evidence_rejected(self):
        f = feedback(); f["evidence_refs"] = []
        ref = self.record(f)
        with self.assertRaises(mod.StateError):
            self.store.apply(rule([ref]), 0, "auto")

    def test_missing_feedback_rejected(self):
        with self.assertRaises(mod.StateError):
            self.store.apply(rule(["fb-nonexistent"]), 0, "auto")

    def test_duplicate_rule_rejected(self):
        ref = self.record()
        self.store.apply(rule([ref]), 0, "auto")
        with self.assertRaises(mod.StateError):
            self.store.apply(rule([ref]), 1, "auto")

    def test_revision_conflict_preserves_state(self):
        ref = self.record()
        self.store.apply(rule([ref]), 0, "auto")
        before = self.store.path.read_bytes()
        with self.assertRaises(mod.StateError):
            self.store.apply(rule([ref], value="boundary_case"), 0, "auto")
        self.assertEqual(before, self.store.path.read_bytes())

    def test_large_concurrency_rejected(self):
        ref = self.record()
        with self.assertRaises(mod.StateError):
            self.store.apply(rule([ref], kind="limit_parallelism", value=10), 0, "auto")

    def test_bool_is_not_integer_budget(self):
        with self.assertRaises(mod.StateError):
            mod.validate_rule(rule(["fb-1"], kind="limit_parallelism", value=True))

    def test_cannot_loosen_existing_budget(self):
        ref = self.record()
        self.store.apply(rule([ref], kind="limit_parallelism", value=1), 0, "auto")
        with self.assertRaises(mod.StateError):
            self.store.apply(rule([ref], kind="limit_parallelism", value=2), 1, "auto")

    def test_arbitrary_permission_change_rejected(self):
        with self.assertRaises(mod.StateError):
            mod.validate_rule(rule(["fb-1"], kind="allow_all_tools", value=True))

    def test_secret_marker_rejected(self):
        f = feedback(); f["summary"] = "-----BEGIN RSA PRIVATE KEY-----"
        with self.assertRaises(mod.StateError):
            self.record(f)

    def test_unknown_fields_rejected(self):
        f = feedback(); f["shell_command"] = "echo should-not-run"
        with self.assertRaises(mod.StateError):
            self.record(f)

    def test_invalid_metrics_rejected(self):
        f = feedback(); f["metrics"]["cost_usd"] = float("nan")
        with self.assertRaises(mod.StateError):
            self.record(f)

    def test_confirm_requires_subsequent_accepted_evidence(self):
        ref = self.record()
        applied = self.store.apply(rule([ref]), 0, "auto")
        with self.assertRaises(mod.StateError):
            self.store.confirm(applied["rule_id"], ref, 1)
        f = feedback("task-2", explicit=False); f["metrics"]["accepted"] = True; f["policy_revision"] = 1
        live = self.record(f)
        result = self.store.confirm(applied["rule_id"], live, 1)
        self.assertEqual(result["live_status"], "observed_pass")
        self.assertEqual(result["policy_revision"], 2)

    def test_failed_live_task_cannot_confirm(self):
        applied = self.apply_one()
        f = feedback("task-2", explicit=False); f["metrics"]["accepted"] = False
        ref = self.record(f)
        with self.assertRaises(mod.StateError):
            self.store.confirm(applied["rule_id"], ref, 1)

    def test_rollback_keeps_feedback_and_business_files(self):
        business = self.project / "app.txt"; business.write_text("user changes")
        self.apply_one()
        result = self.store.rollback(1)
        self.assertEqual(result["policy_revision"], 2)
        state = self.store.read()
        self.assertEqual(state["rules"], [])
        self.assertEqual(len(state["feedback"]), 1)
        self.assertEqual(business.read_text(), "user changes")
        self.assertEqual(len(state["history"]), 2)

    def test_rollback_to_earlier_snapshot(self):
        ref = self.record()
        self.store.apply(rule([ref]), 0, "auto")
        self.store.apply(rule([ref], value="boundary_case"), 1, "auto")
        self.store.rollback(2, target=1)
        self.assertEqual(len(self.store.read()["rules"]), 1)
        self.assertEqual(self.store.read()["policy_revision"], 3)

    def test_future_rollback_rejected(self):
        self.apply_one()
        with self.assertRaises(mod.StateError):
            self.store.rollback(1, target=9)

    def test_corrupt_state_is_not_overwritten(self):
        self.store.initialize(); self.store.path.write_text("{broken")
        with self.assertRaises(mod.StateError):
            self.record()
        self.assertEqual(self.store.path.read_text(), "{broken")

    def test_unknown_schema_not_overwritten(self):
        self.store.initialize()
        state = self.store.read(); state["schema_version"] = 999
        self.store.path.write_text(json.dumps(state))
        with self.assertRaises(mod.StateError):
            self.store.initialize()
        self.assertEqual(json.loads(self.store.path.read_text())["schema_version"], 999)

    def test_lock_conflict_does_not_remove_existing_lock(self):
        self.store.initialize(); self.store.lock.write_text("another process")
        with self.assertRaises(mod.StateError):
            self.record()
        self.assertEqual(self.store.lock.read_text(), "another process")

    def test_symlink_state_directory_rejected(self):
        target = self.project / "elsewhere"; target.mkdir()
        self.store.directory.symlink_to(target, target_is_directory=True)
        with self.assertRaises(mod.StateError):
            mod.Store(self.project)
        self.assertEqual(list(target.iterdir()), [])

    def test_symlink_state_file_rejected(self):
        self.store.directory.mkdir()
        target = self.project / "untouched"; target.write_text("original")
        self.store.path.symlink_to(target)
        with self.assertRaises(mod.StateError):
            self.record()
        self.assertEqual(target.read_text(), "original")

    def test_no_temporary_files_after_save(self):
        self.apply_one()
        self.assertEqual(list(self.store.directory.glob("*.tmp")), [])
        self.assertFalse(self.store.lock.exists())


    def test_confirm_without_task_policy_revision_rejected(self):
        applied = self.apply_one()
        f = feedback("new-task", explicit=False); f["metrics"]["accepted"] = True
        ref = self.record(f)
        with self.assertRaises(mod.StateError):
            self.store.confirm(applied["rule_id"], ref, 1)

    def test_confirm_same_original_task_rejected(self):
        applied = self.apply_one()
        f = feedback("task-1", explicit=False)
        f["metrics"]["accepted"] = True; f["policy_revision"] = 1
        ref = self.record(f)
        with self.assertRaises(mod.StateError):
            self.store.confirm(applied["rule_id"], ref, 1)

    def test_history_corruption_not_overwritten(self):
        self.apply_one()
        state = self.store.read(); state["history"][0]["before_rules"] = ["broken"]
        self.store.path.write_text(json.dumps(state))
        original = self.store.path.read_bytes()
        with self.assertRaises(mod.StateError):
            self.store.rollback(1)
        self.assertEqual(original, self.store.path.read_bytes())

    def test_rule_limit_enforced(self):
        count = 0
        for task_type in ("implementation", "frontend"):
            ref = self.record(feedback(task=task_type, task_type=task_type))
            for check in sorted(mod.CHECKS):
                if count < 12:
                    self.store.apply(rule([ref], value=check, task_type=task_type), count, "auto")
                    count += 1
                else:
                    with self.assertRaises(mod.StateError):
                        self.store.apply(rule([ref], value=check, task_type=task_type), count, "auto")
                    self.assertEqual(len(self.store.read()["rules"]), 12)
                    return

    def test_state_survives_new_instance(self):
        self.apply_one()
        reloaded = mod.Store(self.project).show()
        self.assertEqual(reloaded["policy_revision"], 1)
        self.assertEqual(reloaded["rules"][0]["value"], "negative_path")

    def test_invalid_policy_revision_metric_rejected(self):
        f = feedback(); f["policy_revision"] = True
        with self.assertRaises(mod.StateError):
            self.record(f)


if __name__ == "__main__":
    unittest.main()
