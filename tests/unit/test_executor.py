import pytest

from agents.executor import ExecutorAgent
from logging.action_log import ActionLog
from models import LogEntry, TaskPlan
from tools.registry import ToolRegistry


# --- helpers ---

def _make_registry(*tools):
    """Build a ToolRegistry with (name, fn) pairs."""
    reg = ToolRegistry()
    for name, fn in tools:
        reg.register(name, fn, schema={})
    return reg


class _CapturingLog(ActionLog):
    """ActionLog that stores entries in memory instead of writing to disk."""

    def __init__(self):
        super().__init__(log_path="/dev/null")
        self.entries: list[LogEntry] = []

    def append(self, entry: LogEntry) -> None:
        self.entries.append(entry)


# --- tests ---

def test_execute_single_success():
    reg = _make_registry(("echo", lambda text: f"echoed: {text}"))
    log = _CapturingLog()
    agent = ExecutorAgent(reg, log)

    plan = TaskPlan(reasoning="test", steps=[{"tool": "echo", "params": {"text": "hi"}}])
    summary = agent.execute(plan)

    assert summary.total == 1
    assert summary.succeeded == 1
    assert summary.failed == 0
    assert summary.steps[0].outcome == "success"
    assert "echoed: hi" in summary.steps[0].result


def test_execute_logs_each_step():
    reg = _make_registry(("noop", lambda: None))
    log = _CapturingLog()
    agent = ExecutorAgent(reg, log)

    plan = TaskPlan(reasoning="", steps=[{"tool": "noop", "params": {}}] * 3)
    agent.execute(plan)

    assert len(log.entries) == 3


def test_execute_catches_tool_exception_and_continues():
    def boom():
        raise RuntimeError("kaboom")

    reg = _make_registry(("boom", boom), ("ok", lambda: "fine"))
    log = _CapturingLog()
    agent = ExecutorAgent(reg, log)

    plan = TaskPlan(
        reasoning="",
        steps=[
            {"tool": "boom", "params": {}},
            {"tool": "ok", "params": {}},
        ],
    )
    summary = agent.execute(plan)

    assert summary.total == 2
    assert summary.failed == 1
    assert summary.succeeded == 1
    assert summary.steps[0].outcome == "error"
    assert "kaboom" in summary.steps[0].result
    assert summary.steps[1].outcome == "success"


def test_execute_unknown_tool_counts_as_failure():
    reg = ToolRegistry()  # empty
    log = _CapturingLog()
    agent = ExecutorAgent(reg, log)

    plan = TaskPlan(reasoning="", steps=[{"tool": "missing", "params": {}}])
    summary = agent.execute(plan)

    assert summary.failed == 1
    assert summary.steps[0].outcome == "error"


def test_execute_empty_plan_returns_zero_totals():
    reg = ToolRegistry()
    log = _CapturingLog()
    agent = ExecutorAgent(reg, log)

    summary = agent.execute(TaskPlan(reasoning="", steps=[]))

    assert summary.total == 0
    assert summary.succeeded == 0
    assert summary.failed == 0
    assert summary.steps == []


def test_log_entry_fields_populated():
    reg = _make_registry(("add", lambda a, b: a + b))
    log = _CapturingLog()
    agent = ExecutorAgent(reg, log)

    plan = TaskPlan(reasoning="", steps=[{"tool": "add", "params": {"a": 1, "b": 2}}])
    agent.execute(plan)

    entry = log.entries[0]
    assert entry.tool == "add"
    assert entry.params == {"a": 1, "b": 2}
    assert entry.outcome == "success"
    assert entry.timestamp  # non-empty
