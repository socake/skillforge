#!/usr/bin/env python3
"""Local, bounded policy state for smart-delegation. Python 3.9+, stdlib only.

No model calls, network, shell execution, provider setup, or business-file edits.
Validation is structural: the controller still owns evidence and authorization.
"""
from __future__ import annotations

import argparse
import copy
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import sys
import uuid

CORE_VERSION = "0.1.0"
SCHEMA_VERSION = 1
MAX_BYTES = 5_000_000
MAX_FEEDBACK = 500
MAX_RULES = 12
MAX_HISTORY = 250
TASK_TYPES = {"exploration", "logs", "implementation", "refactor", "tests", "frontend", "debugging", "architecture", "production"}
CATEGORIES = {"routing", "brief", "worker", "verification", "integration", "runtime", "skill", "unknown"}
CHECKS = {"acceptance_matrix", "negative_path", "boundary_case", "targeted_test", "diff_scope", "ui_interaction", "api_compatibility", "test_assertions"}
KINDS = {"require_check", "prefer_direct", "limit_parallelism", "limit_repairs"}
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}\Z")
SECRET = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\bsk-(?:ant-)?[A-Za-z0-9_-]{16,}|\bAKIA[0-9A-Z]{16}\b")


class StateError(Exception):
    """Expected input, state, or concurrency error."""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def new_id(prefix: str) -> str:
    return prefix + "-" + uuid.uuid4().hex[:16]


def text(value, name: str, limit: int = 600) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise StateError(f"{name}: expected nonempty string, at most {limit} characters")
    if SECRET.search(value):
        raise StateError(f"{name}: possible credential; redact before storing")
    return value.strip()


def identifier(value, name: str) -> str:
    value = text(value, name, 100)
    if not ID.fullmatch(value):
        raise StateError(f"{name}: use letters, digits, dot, underscore, or hyphen")
    return value


def strings(value, name: str, *, maximum: int = 20) -> list:
    if not isinstance(value, list) or len(value) > maximum:
        raise StateError(f"{name}: expected list of at most {maximum} strings")
    return [text(v, name) for v in value]


def fields(obj, required: set, optional: set = frozenset()) -> None:
    if not isinstance(obj, dict):
        raise StateError("Expected a JSON object")
    if required - obj.keys():
        raise StateError("Missing fields: " + ", ".join(sorted(required - obj.keys())))
    if obj.keys() - required - optional:
        raise StateError("Unknown fields: " + ", ".join(sorted(obj.keys() - required - optional)))


def load_json(path: Path):
    if path.is_symlink():
        raise StateError(f"Refusing symlink: {path}")
    if path.stat().st_size > MAX_BYTES:
        raise StateError("JSON input/state exceeds 5 MB; archive explicitly before proceeding")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise StateError(f"Invalid UTF-8 JSON at {path}: {exc}") from exc


def fresh_state() -> dict:
    return {"schema_version": SCHEMA_VERSION, "core_version": CORE_VERSION,
            "policy_revision": 0, "feedback": [], "rules": [], "history": []}


def validate_feedback(obj: dict) -> dict:
    fields(obj, {"task_id", "task_type", "category", "source", "user_explicit", "summary", "observations", "evidence_refs"}, {"metrics", "policy_revision"})
    obj = copy.deepcopy(obj)
    obj["task_id"] = identifier(obj["task_id"], "task_id")
    if obj["task_type"] not in TASK_TYPES or obj["category"] not in CATEGORIES:
        raise StateError("Unknown task_type or category")
    if obj["source"] not in {"user", "main-review"} or type(obj["user_explicit"]) is not bool:
        raise StateError("Invalid source or user_explicit")
    if obj["user_explicit"] and obj["source"] != "user":
        raise StateError("Only an actual user request can be user_explicit")
    obj["summary"] = text(obj["summary"], "summary")
    obj["observations"] = strings(obj["observations"], "observations")
    obj["evidence_refs"] = strings(obj["evidence_refs"], "evidence_refs")
    metrics = obj.get("metrics", {})
    fields(metrics, set(), {"accepted", "latency_seconds", "cost_usd", "repair_rounds"})
    accepted = metrics.get("accepted")
    if accepted is not None and type(accepted) is not bool:
        raise StateError("metrics.accepted must be true, false, or null")
    for key in ("latency_seconds", "cost_usd", "repair_rounds"):
        val = metrics.get(key)
        if val is not None:
            if type(val) not in (int, float) or not math.isfinite(val) or val < 0:
                raise StateError(f"metrics.{key} must be a nonnegative finite number or null")
            if key == "repair_rounds" and type(val) is not int:
                raise StateError("repair_rounds must be an integer")
    obj["metrics"] = {k: metrics.get(k) for k in ("accepted", "latency_seconds", "cost_usd", "repair_rounds")}
    revision = obj.get("policy_revision")
    if revision is not None and (type(revision) is not int or revision < 0):
        raise StateError("policy_revision must be the actual task policy revision or null")
    obj["policy_revision"] = revision
    return obj


def validate_rule(obj: dict) -> dict:
    fields(obj, {"task_type", "kind", "value", "reason", "feedback_ids", "static_review"})
    obj = copy.deepcopy(obj)
    if obj["task_type"] not in TASK_TYPES or obj["kind"] not in KINDS:
        raise StateError("Unknown task_type or rule kind; core changes need separate review")
    kind, value = obj["kind"], obj["value"]
    if kind == "require_check" and (not isinstance(value, str) or value not in CHECKS):
        raise StateError("Unknown check; arbitrary policy text is not accepted")
    if kind == "prefer_direct" and value is not True:
        raise StateError("prefer_direct only accepts true")
    if kind in {"limit_parallelism", "limit_repairs"}:
        allowed = {1, 2} if kind == "limit_parallelism" else {0, 1}
        if type(value) is not int or value not in allowed:
            raise StateError("Cannot increase baseline concurrency or repair budget")
    obj["reason"] = text(obj["reason"], "reason")
    refs = strings(obj["feedback_ids"], "feedback_ids", maximum=10)
    if not refs or len(set(refs)) != len(refs):
        raise StateError("Need distinct existing feedback_ids")
    obj["feedback_ids"] = [identifier(v, "feedback_id") for v in refs]
    review = obj["static_review"]
    fields(review, {"positive_case", "counterexample_case", "result"})
    for key in ("positive_case", "counterexample_case"):
        review[key] = text(review[key], key, 200)
    if review["result"] != "pass" or review["positive_case"] == review["counterexample_case"]:
        raise StateError("Need a completed positive and counterexample static review")
    return obj


class Store:
    def __init__(self, project: Path):
        self.project = project.expanduser().resolve(strict=True)
        if not self.project.is_dir():
            raise StateError("Project must be an existing directory")
        self.directory = self.project / ".smart-delegation"
        self.path = self.directory / "state.json"
        self.lock = self.directory / ".lock"
        self.guard_paths()

    def guard_paths(self) -> None:
        for path in (self.directory, self.path, self.lock, self.directory / ".gitignore"):
            if path.is_symlink():
                raise StateError(f"Refusing symlink in state storage: {path}")
        if self.directory.exists() and not self.directory.is_dir():
            raise StateError(".smart-delegation is not a directory")

    def read(self) -> dict:
        self.guard_paths()
        if not self.path.exists():
            return fresh_state()
        obj = load_json(self.path)
        if not isinstance(obj, dict) or obj.get("schema_version") != SCHEMA_VERSION:
            raise StateError("Unsupported state schema; do not overwrite")
        if type(obj.get("policy_revision")) is not int or obj["policy_revision"] < 0:
            raise StateError("Invalid policy revision")
        for key in ("feedback", "rules", "history"):
            if not isinstance(obj.get(key), list):
                raise StateError(f"Invalid state field: {key}")
        # A malformed existing record must not be silently dropped on the next write.
        for f in obj["feedback"]:
            if not isinstance(f, dict) or not {"id", "created_at"}.issubset(f):
                raise StateError("Malformed persisted feedback")
            identifier(f["id"], "feedback id")
            validate_feedback({k: v for k, v in f.items() if k not in {"id", "created_at"}})
        for r in obj["rules"]:
            if not isinstance(r, dict) or not {"id", "created_at", "created_feedback_count", "live_status", "live_feedback_ids", "approval", "applied_revision"}.issubset(r):
                raise StateError("Malformed persisted rule")
            validate_rule({k: v for k, v in r.items() if k not in {"id", "created_at", "created_feedback_count", "live_status", "live_feedback_ids", "approval", "applied_revision"}})
        for h in obj["history"]:
            required = {"at", "action", "detail", "before_revision", "after_revision", "before_rules"}
            if not isinstance(h, dict) or not required.issubset(h):
                raise StateError("Malformed policy history; do not overwrite")
            if (type(h["before_revision"]) is not int or type(h["after_revision"]) is not int
                    or h["after_revision"] != h["before_revision"] + 1
                    or not isinstance(h["before_rules"], list)):
                raise StateError("Invalid policy snapshot")
            for historical_rule in h["before_rules"]:
                if not isinstance(historical_rule, dict) or "id" not in historical_rule:
                    raise StateError("Malformed rule in historical snapshot")
                metadata = {"id", "created_at", "created_feedback_count", "live_status", "live_feedback_ids", "approval", "applied_revision"}
                validate_rule({k: v for k, v in historical_rule.items() if k not in metadata})
        if (len(obj["history"]) != obj["policy_revision"]
                or any(h["before_revision"] != i for i, h in enumerate(obj["history"]))):
            raise StateError("Inconsistent policy history; preserve it for investigation")
        return obj

    @contextmanager
    def locked(self):
        self.guard_paths()
        self.directory.mkdir(mode=0o700, exist_ok=True)
        self.guard_paths()
        try:
            fd = os.open(self.lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError as exc:
            raise StateError("State is locked by another update; inspect before retrying. Never auto-delete a stale lock.") from exc
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(json.dumps({"pid": os.getpid(), "created_at": now()}))
            ignore = self.directory / ".gitignore"
            if not ignore.exists():
                with ignore.open("x", encoding="utf-8") as f:
                    f.write("# Local feedback and routing metadata; do not commit by default.\n*\n!.gitignore\n")
            yield
        finally:
            # Remove only the lock this invocation acquired, never someone else's stale lock.
            self.lock.unlink(missing_ok=True)

    def save(self, state: dict) -> None:
        self.guard_paths()
        data = json.dumps(state, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        if len(data.encode("utf-8")) > MAX_BYTES:
            raise StateError("State exceeds 5 MB; archive explicitly, do not drop history")
        tmp = self.directory / (".state-" + uuid.uuid4().hex + ".tmp")
        try:
            fd = os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.path)
        finally:
            tmp.unlink(missing_ok=True)

    def initialize(self) -> dict:
        with self.locked():
            state = self.read()
            if not self.path.exists():
                self.save(state)
            return {"initialized": True, "path": str(self.path), "policy_revision": state["policy_revision"]}

    def show(self) -> dict:
        state = self.read()
        history = [{k: v for k, v in h.items() if k != "before_rules"} for h in state["history"][-3:]]
        return {"initialized": self.path.exists(), "path": str(self.path),
                "core_version": CORE_VERSION, "policy_revision": state["policy_revision"],
                "feedback_count": len(state["feedback"]), "rules": state["rules"],
                "recent_feedback": state["feedback"][-3:], "recent_policy_changes": history}

    @staticmethod
    def expect(state: dict, expected: int) -> None:
        if state["policy_revision"] != expected:
            raise StateError(f"Revision conflict: expected r{expected}, found r{state['policy_revision']}; reread and reconcile")

    @staticmethod
    def policy_change(state: dict, new_rules: list, action: str, detail: str) -> None:
        if len(state["history"]) >= MAX_HISTORY:
            raise StateError("Policy history limit reached; archive explicitly before updating")
        old = state["policy_revision"]
        state["history"].append({"at": now(), "action": action, "detail": detail,
                                 "before_revision": old, "after_revision": old + 1,
                                 "before_rules": copy.deepcopy(state["rules"])})
        state["rules"] = new_rules
        state["policy_revision"] += 1

    def record(self, payload: dict) -> dict:
        feedback = validate_feedback(payload)
        with self.locked():
            state = self.read()
            if len(state["feedback"]) >= MAX_FEEDBACK:
                raise StateError("Feedback limit reached; propose an explicit archive, do not erase history")
            feedback.update({"id": new_id("fb"), "created_at": now()})
            state["feedback"].append(feedback)
            self.save(state)
            return {"feedback_id": feedback["id"], "policy_revision": state["policy_revision"], "recorded": True}

    def apply(self, payload: dict, expected: int, approval: str) -> dict:
        rule = validate_rule(payload)
        if approval not in {"auto", "confirmed"}:
            raise StateError("Invalid approval mode")
        with self.locked():
            state = self.read()
            self.expect(state, expected)
            if len(state["rules"]) >= MAX_RULES:
                raise StateError("12-rule limit; propose consolidation, do not append indefinitely")
            lookup = {f["id"]: f for f in state["feedback"]}
            if any(i not in lookup for i in rule["feedback_ids"]):
                raise StateError("Rule references missing feedback")
            evidence = [lookup[i] for i in rule["feedback_ids"]]
            if any(f["task_type"] != rule["task_type"] for f in evidence):
                raise StateError("Feedback and rule task_type must match; do not generalize automatically")
            if any(not f["evidence_refs"] for f in evidence):
                raise StateError("Rule requires evidence references, not just a complaint")
            if approval == "auto":
                explicit = any(f["source"] == "user" and f["user_explicit"] for f in evidence)
                repeated = any(len({f["task_id"] for f in evidence if f["category"] == c}) >= 2 for c in CATEGORIES - {"unknown", "runtime"})
                if not (explicit or repeated):
                    raise StateError("Auto update needs an explicit user improvement request or two independent same-category tasks")
                if not explicit and any(f["category"] in {"unknown", "runtime"} for f in evidence):
                    raise StateError("Unknown/runtime failures need investigation, not automatic prompt changes")
            signature = (rule["task_type"], rule["kind"], rule["value"])
            if any((r["task_type"], r["kind"], r["value"]) == signature for r in state["rules"]):
                raise StateError("Duplicate rule; retain the existing rule and record feedback only")
            if rule["kind"] in {"limit_parallelism", "limit_repairs"}:
                default = 2 if rule["kind"] == "limit_parallelism" else 1
                current = min([default] + [r["value"] for r in state["rules"] if r["task_type"] == rule["task_type"] and r["kind"] == rule["kind"]])
                if rule["value"] > current:
                    raise StateError("Cannot loosen an existing limit through bounded rule updates")
            rule.update({"id": new_id("rule"), "created_at": now(),
                         "created_feedback_count": len(state["feedback"]), "approval": approval,
                         "applied_revision": state["policy_revision"] + 1,
                         "live_status": "pending_live", "live_feedback_ids": []})
            self.policy_change(state, state["rules"] + [rule], "apply", rule["id"])
            self.save(state)
            return {"rule_id": rule["id"], "policy_revision": state["policy_revision"], "live_status": "pending_live"}

    def confirm(self, rule_id: str, feedback_id: str, expected: int) -> dict:
        with self.locked():
            state = self.read()
            self.expect(state, expected)
            rules = copy.deepcopy(state["rules"])
            rule = next((r for r in rules if r["id"] == rule_id), None)
            item = next(((idx, f) for idx, f in enumerate(state["feedback"]) if f["id"] == feedback_id), None)
            if rule is None or item is None:
                raise StateError("Unknown rule or feedback id")
            idx, feedback = item
            if idx < rule["created_feedback_count"] or feedback["task_type"] != rule["task_type"]:
                raise StateError("Confirmation requires a subsequent same-type task")
            sources = {f["task_id"] for f in state["feedback"] if f["id"] in rule["feedback_ids"]}
            if feedback["task_id"] in sources:
                raise StateError("Use a subsequent distinct task, not the original feedback task")
            revision = feedback.get("policy_revision")
            if revision is None or revision < rule["applied_revision"] or revision > state["policy_revision"]:
                raise StateError("Confirmation needs the actual task policy revision containing this rule")
            if revision == state["policy_revision"]:
                used_rules = state["rules"]
            else:
                snap = next((h for h in state["history"] if h["before_revision"] == revision), None)
                used_rules = snap["before_rules"] if snap else []
            if not any(r["id"] == rule_id for r in used_rules):
                raise StateError("The claimed task policy revision did not contain this rule")
            if feedback["metrics"].get("accepted") is not True or not feedback["evidence_refs"]:
                raise StateError("Confirmation requires accepted=true and real evidence references")
            if feedback_id in rule["live_feedback_ids"]:
                raise StateError("This confirmation is already recorded")
            rule["live_feedback_ids"].append(feedback_id)
            rule["live_status"] = "observed_pass"
            self.policy_change(state, rules, "confirm", rule_id + ":" + feedback_id)
            self.save(state)
            return {"rule_id": rule_id, "policy_revision": state["policy_revision"], "live_status": "observed_pass",
                    "note": "An observed accepted task is not statistical proof of improvement."}

    def rollback(self, expected: int, target=None) -> dict:
        with self.locked():
            state = self.read()
            self.expect(state, expected)
            if not state["history"]:
                raise StateError("No policy change to roll back")
            if target is None:
                target = state["history"][-1]["before_revision"]
            if type(target) is not int or target < 0 or target >= state["policy_revision"]:
                raise StateError("Target must be an earlier policy revision")
            snapshot = next((h for h in state["history"] if h["before_revision"] == target), None)
            if snapshot is None:
                raise StateError("Requested snapshot is unavailable; do not guess")
            self.policy_change(state, copy.deepcopy(snapshot["before_rules"]), "rollback", f"restore r{target}")
            self.save(state)
            return {"policy_revision": state["policy_revision"], "restored_from_revision": target,
                    "feedback_preserved": len(state["feedback"]), "business_files_changed": False}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True, help="Existing project/worktree root")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init")
    commands.add_parser("show")
    record = commands.add_parser("record")
    record.add_argument("--input", type=Path, required=True)
    apply = commands.add_parser("apply")
    apply.add_argument("--input", type=Path, required=True)
    apply.add_argument("--expected-revision", type=int, required=True)
    apply.add_argument("--approval", choices=("auto", "confirmed"), default="auto")
    confirm = commands.add_parser("confirm")
    confirm.add_argument("--rule-id", required=True)
    confirm.add_argument("--feedback-id", required=True)
    confirm.add_argument("--expected-revision", type=int, required=True)
    rollback = commands.add_parser("rollback")
    rollback.add_argument("--expected-revision", type=int, required=True)
    rollback.add_argument("--to-revision", type=int)
    args = parser.parse_args(argv)
    try:
        store = Store(args.project)
        if args.command == "init": result = store.initialize()
        elif args.command == "show": result = store.show()
        elif args.command == "record": result = store.record(load_json(args.input))
        elif args.command == "apply": result = store.apply(load_json(args.input), args.expected_revision, args.approval)
        elif args.command == "confirm": result = store.confirm(args.rule_id, args.feedback_id, args.expected_revision)
        else: result = store.rollback(args.expected_revision, args.to_revision)
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return 0
    except (StateError, OSError, ValueError, TypeError, KeyError) as exc:
        print(json.dumps({"error": str(exc), "updated": False}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
