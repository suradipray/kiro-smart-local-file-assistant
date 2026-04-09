import json
import requests

from models import TaskPlan
from tools.registry import ToolRegistry


class PlannerAgent:
    def __init__(self, tool_registry: ToolRegistry, ollama_url: str) -> None:
        self._registry = tool_registry
        self._ollama_url = ollama_url

    def _build_prompt(self, command: str, memory_context: list[dict]) -> str:
        tools = self._registry.list_tools()
        tool_descriptions = "\n".join(
            f"- {t['name']}: {json.dumps(t['schema'])}" for t in tools
        )

        recent = memory_context[-20:]
        memory_lines = json.dumps(recent, indent=2) if recent else "[]"

        return (
            "You are a file assistant planner. Given a user command, produce a JSON task plan.\n\n"
            "Available tools:\n"
            f"{tool_descriptions}\n\n"
            "Recent actions (memory context):\n"
            f"{memory_lines}\n\n"
            "IMPORTANT RULES:\n"
            "- To summarize a file, you MUST first read it with 'read_file', then pass the content to 'summarize_text'.\n"
            "- Always chain tools when needed: e.g. read_file -> summarize_text.\n"
            "- Use forward slashes or escaped backslashes in file paths.\n"
            "- Only use tool names from the available tools list above.\n\n"
            "Respond with ONLY valid JSON in this exact format:\n"
            '{"reasoning": "<plain English explanation>", "steps": [{"tool": "<tool_name>", "params": {<params>}}]}\n'
            'If the command cannot be fulfilled, include an "error" field and set "steps" to [].\n\n'
            f"User command: {command}"
        )

    def plan(self, command: str, memory_context: list[dict]) -> TaskPlan:
        prompt = self._build_prompt(command, memory_context)

        try:
            response = requests.post(
                f"{self._ollama_url}/api/generate",
                json={"model": "llama3.2:3b", "prompt": prompt, "stream": False},
                timeout=180,
            )
            response.raise_for_status()
            raw_text = response.json().get("response", "")
        except requests.exceptions.Timeout:
            return TaskPlan(reasoning="", steps=[], error="Ollama took too long to respond. The model may still be loading — please try again in a moment.")
        except Exception as exc:
            return TaskPlan(reasoning="", steps=[], error=f"Ollama request failed: {exc}")

        # Strip markdown code fences if present
        text = raw_text.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            # Remove opening fence (```json or ```)
            lines = lines[1:]
            # Remove closing fence
            if lines and lines[-1].strip().startswith("```"):
                lines = lines[:-1]
            text = "\n".join(lines).strip()

        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            # llama3.2 sometimes emits unescaped Windows backslashes; fix and retry
            import re
            fixed = re.sub(r'\\(?!["\\/bfnrtu])', r'\\\\', text)
            try:
                data = json.loads(fixed)
            except json.JSONDecodeError as exc:
                return TaskPlan(reasoning="", steps=[], error=f"Invalid JSON from Ollama: {exc}")

        if not isinstance(data, dict):
            return TaskPlan(reasoning="", steps=[], error="Response is not a JSON object")

        reasoning = data.get("reasoning")
        steps = data.get("steps")

        if reasoning is None or steps is None:
            return TaskPlan(
                reasoning="",
                steps=[],
                error="Response missing required fields: 'reasoning' and/or 'steps'",
            )

        if not isinstance(reasoning, str):
            return TaskPlan(reasoning="", steps=[], error="'reasoning' must be a string")

        if not isinstance(steps, list):
            return TaskPlan(reasoning="", steps=[], error="'steps' must be a list")

        # Validate all tool names exist in the registry
        registered = {t["name"] for t in self._registry.list_tools()}
        for step in steps:
            tool_name = step.get("tool") if isinstance(step, dict) else None
            if tool_name not in registered:
                return TaskPlan(
                    reasoning=reasoning,
                    steps=[],
                    error=f"Unknown tool name in plan: '{tool_name}'",
                )

        error = data.get("error") or None
        return TaskPlan(reasoning=reasoning, steps=steps, error=error)
