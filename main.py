"""CLI entry point for the Smart Local File Assistant."""

from dataclasses import asdict

from agents.executor import ExecutorAgent
from agents.planner import PlannerAgent
from logging.action_log import ActionLog, MemoryStore
from models import ExecutionSummary
from tools.file_tools import list_files, move_file, read_file, rename_file, write_file
from tools.registry import ToolRegistry
from tools.summarize import summarize_text

OLLAMA_URL = "http://localhost:11434"
LOG_PATH = "action_log.jsonl"
MEMORY_PATH = "~/.smart-file-assistant/memory.json"


def _build_registry() -> ToolRegistry:
    registry = ToolRegistry()
    registry.register("list_files", list_files, {"directory": "str"})
    registry.register("read_file", read_file, {"file_path": "str"})
    registry.register("write_file", write_file, {"file_path": "str", "content": "str"})
    registry.register("rename_file", rename_file, {"old_path": "str", "new_path": "str"})
    registry.register("move_file", move_file, {"source": "str", "destination": "str"})
    registry.register("summarize_text", summarize_text, {"content": "str"})
    return registry


def _display_summary(summary: ExecutionSummary) -> None:
    for step in summary.steps:
        if step.outcome == "success":
            print(step.result)
        else:
            print(f"Error: {step.result}")


def run_session(
    planner: PlannerAgent,
    executor: ExecutorAgent,
    memory: list[dict],
) -> None:
    """REPL: read → validate → plan → execute → display → repeat."""
    print("Smart Local File Assistant (type 'exit' or 'quit' to stop)\n")

    while True:
        try:
            command = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break

        if not command:
            print("Please enter a non-empty command.")
            continue

        if command.lower() in ("exit", "quit"):
            print("Goodbye.")
            break

        plan = planner.plan(command, memory)

        if plan.error:
            print(f"Planner error: {plan.error}")
            continue

        print(f"\nReasoning: {plan.reasoning}")
        print(f"Steps: {', '.join(s['tool'] for s in plan.steps)}\n")
        summary = executor.execute(plan)
        _display_summary(summary)


def main() -> None:
    """Entry point: loads memory, wires up components, runs session, saves memory."""
    memory_store = MemoryStore()
    memory = memory_store.load(MEMORY_PATH)

    registry = _build_registry()
    action_log = ActionLog(LOG_PATH)
    planner = PlannerAgent(registry, OLLAMA_URL)
    executor = ExecutorAgent(registry, action_log)

    try:
        run_session(planner, executor, memory)
    finally:
        entries = action_log.tail(20)
        memory_store.save(entries, MEMORY_PATH)


if __name__ == "__main__":
    main()
