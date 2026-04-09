from dataclasses import dataclass, field


@dataclass
class TaskPlan:
    reasoning: str
    steps: list[dict]
    error: str | None = None


@dataclass
class LogEntry:
    timestamp: str
    tool: str
    params: dict
    outcome: str
    result: str


@dataclass
class StepResult:
    tool: str
    params: dict
    outcome: str
    result: str


@dataclass
class ExecutionSummary:
    steps: list[StepResult]
    total: int
    succeeded: int
    failed: int
