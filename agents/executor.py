from datetime import datetime, timezone

from logging.action_log import ActionLog
from models import ExecutionSummary, LogEntry, StepResult, TaskPlan
from tools.registry import ToolRegistry


class ExecutorAgent:
    def __init__(self, tool_registry: ToolRegistry, action_log: ActionLog) -> None:
        self._registry = tool_registry
        self._log = action_log

    def execute(self, plan: TaskPlan) -> ExecutionSummary:
        """Runs each step; logs result or error; never raises."""
        results: list[StepResult] = []
        succeeded = 0
        failed = 0

        last_result: str = ""

        for step in plan.steps:
            tool_name = step.get("tool", "")
            params = step.get("params", {})

            # Allow chaining: if any param value is "$prev", replace with last step's result
            params = {k: (last_result if v == "$prev" else v) for k, v in params.items()}

            # Auto-chain: if summarize_text has no/empty content, use last step's result
            if tool_name == "summarize_text" and not params.get("content"):
                params["content"] = last_result

            timestamp = datetime.now(timezone.utc).isoformat()

            try:
                fn = self._registry.get(tool_name)
                result = fn(**params)
                outcome = "success"
                result_str = str(result)
                last_result = result_str
                succeeded += 1
            except Exception as exc:
                outcome = "error"
                result_str = str(exc)
                failed += 1

            self._log.append(
                LogEntry(
                    timestamp=timestamp,
                    tool=tool_name,
                    params=params,
                    outcome=outcome,
                    result=result_str,
                )
            )
            results.append(
                StepResult(tool=tool_name, params=params, outcome=outcome, result=result_str)
            )

        return ExecutionSummary(
            steps=results,
            total=len(results),
            succeeded=succeeded,
            failed=failed,
        )
