import json
import os
import pytest
from pathlib import Path

from models import LogEntry
from logging.action_log import ActionLog, MemoryStore

SAMPLE_ENTRY = LogEntry(
    timestamp="2024-01-15T10:00:00.000Z",
    tool="read_file",
    params={"file_path": "/tmp/test.txt"},
    outcome="success",
    result="hello world",
)


class TestActionLog:
    def test_append_creates_file(self, tmp_path):
        log_path = str(tmp_path / "test.jsonl")
        log = ActionLog(log_path)
        log.append(SAMPLE_ENTRY)
        assert os.path.exists(log_path)

    def test_append_writes_valid_json_line(self, tmp_path):
        log_path = str(tmp_path / "test.jsonl")
        log = ActionLog(log_path)
        log.append(SAMPLE_ENTRY)
        with open(log_path) as f:
            line = f.readline().strip()
        data = json.loads(line)
        assert data["tool"] == "read_file"
        assert data["outcome"] == "success"

    def test_append_does_not_overwrite(self, tmp_path):
        log_path = str(tmp_path / "test.jsonl")
        log = ActionLog(log_path)
        log.append(SAMPLE_ENTRY)
        entry2 = LogEntry(
            timestamp="2024-01-15T11:00:00.000Z",
            tool="write_file",
            params={"file_path": "/tmp/out.txt", "content": "hi"},
            outcome="success",
            result="wrote 2 bytes",
        )
        log.append(entry2)
        with open(log_path) as f:
            lines = f.readlines()
        assert len(lines) == 2
        assert json.loads(lines[0])["tool"] == "read_file"
        assert json.loads(lines[1])["tool"] == "write_file"

    def test_tail_returns_last_n(self, tmp_path):
        log_path = str(tmp_path / "test.jsonl")
        log = ActionLog(log_path)
        for i in range(5):
            entry = LogEntry(
                timestamp=f"2024-01-15T10:0{i}:00.000Z",
                tool=f"tool_{i}",
                params={},
                outcome="success",
                result=f"result_{i}",
            )
            log.append(entry)
        result = log.tail(3)
        assert len(result) == 3
        assert result[-1].tool == "tool_4"
        assert result[0].tool == "tool_2"

    def test_tail_returns_empty_if_file_missing(self, tmp_path):
        log = ActionLog(str(tmp_path / "nonexistent.jsonl"))
        assert log.tail() == []

    def test_tail_default_n_is_20(self, tmp_path):
        log_path = str(tmp_path / "test.jsonl")
        log = ActionLog(log_path)
        for i in range(25):
            entry = LogEntry(
                timestamp=f"2024-01-15T10:{i:02d}:00.000Z",
                tool=f"tool_{i}",
                params={},
                outcome="success",
                result=f"result_{i}",
            )
            log.append(entry)
        result = log.tail()
        assert len(result) == 20
        assert result[-1].tool == "tool_24"


class TestMemoryStore:
    def test_load_returns_empty_if_missing(self, tmp_path):
        store = MemoryStore()
        result = store.load(str(tmp_path / "nonexistent.json"))
        assert result == []

    def test_save_and_load_round_trip(self, tmp_path):
        store = MemoryStore()
        path = str(tmp_path / "memory.json")
        entries = [SAMPLE_ENTRY]
        store.save(entries, path)
        loaded = store.load(path)
        assert len(loaded) == 1
        assert loaded[0]["tool"] == "read_file"

    def test_save_keeps_last_20(self, tmp_path):
        store = MemoryStore()
        path = str(tmp_path / "memory.json")
        entries = [
            LogEntry(
                timestamp=f"2024-01-15T10:{i:02d}:00.000Z",
                tool=f"tool_{i}",
                params={},
                outcome="success",
                result=f"result_{i}",
            )
            for i in range(25)
        ]
        store.save(entries, path)
        loaded = store.load(path)
        assert len(loaded) == 20
        assert loaded[-1]["tool"] == "tool_24"

    def test_save_creates_parent_dirs(self, tmp_path):
        store = MemoryStore()
        path = str(tmp_path / "nested" / "dir" / "memory.json")
        store.save([SAMPLE_ENTRY], path)
        assert os.path.exists(path)

    def test_save_uses_entries_key(self, tmp_path):
        store = MemoryStore()
        path = str(tmp_path / "memory.json")
        store.save([SAMPLE_ENTRY], path)
        with open(path) as f:
            data = json.load(f)
        assert "entries" in data
        assert isinstance(data["entries"], list)
