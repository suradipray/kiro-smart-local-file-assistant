import json
import os
from dataclasses import asdict
from pathlib import Path

from models import LogEntry

DEFAULT_MEMORY_PATH = "~/.smart-file-assistant/memory.json"


class ActionLog:
    def __init__(self, log_path: str):
        self.log_path = log_path

    def append(self, entry: LogEntry) -> None:
        """Appends one JSON line to the log file. Creates file if it doesn't exist."""
        try:
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(asdict(entry)) + "\n")
        except Exception:
            pass

    def tail(self, n: int = 20) -> list[LogEntry]:
        """Returns the last n entries from the log file. Returns empty list if file missing."""
        try:
            with open(self.log_path, "r", encoding="utf-8") as f:
                lines = [line.strip() for line in f if line.strip()]
            last_lines = lines[-n:] if len(lines) > n else lines
            entries = []
            for line in last_lines:
                try:
                    data = json.loads(line)
                    entries.append(LogEntry(**data))
                except Exception:
                    pass
            return entries
        except FileNotFoundError:
            return []
        except Exception:
            return []


class MemoryStore:
    def load(self, path: str = DEFAULT_MEMORY_PATH) -> list[dict]:
        """Loads memory entries from the JSON file. Returns empty list if file missing."""
        try:
            expanded = os.path.expanduser(path)
            with open(expanded, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data.get("entries", [])
        except FileNotFoundError:
            return []
        except Exception:
            return []

    def save(self, entries: list[LogEntry], path: str = DEFAULT_MEMORY_PATH) -> None:
        """Writes the last 20 entries to the JSON file. Creates parent dirs if needed."""
        try:
            expanded = os.path.expanduser(path)
            Path(expanded).parent.mkdir(parents=True, exist_ok=True)
            last_20 = entries[-20:] if len(entries) > 20 else entries
            data = {"entries": [asdict(e) for e in last_20]}
            with open(expanded, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass
