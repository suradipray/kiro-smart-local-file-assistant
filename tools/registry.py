from typing import Callable


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, dict] = {}

    def register(self, name: str, fn: Callable, schema: dict) -> None:
        """Store the callable and schema by name."""
        self._tools[name] = {"fn": fn, "schema": schema}

    def get(self, name: str) -> Callable:
        """Return the callable for the given name, or raise KeyError if not found."""
        return self._tools[name]["fn"]

    def list_tools(self) -> list[dict]:
        """Return a list of {"name": ..., "schema": ...} dicts for prompt construction."""
        return [{"name": name, "schema": entry["schema"]} for name, entry in self._tools.items()]
