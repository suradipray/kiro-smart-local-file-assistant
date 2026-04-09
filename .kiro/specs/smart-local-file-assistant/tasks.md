# Implementation Plan: Smart Local File Assistant

## Overview

Implement a local-first agentic CLI application in Python. A PlannerAgent converts natural language commands into a JSON Task_Plan; an ExecutorAgent runs each step using a registry of file-system and summarization tools; all actions are logged and a rolling window of recent actions is persisted as session memory. All LLM inference uses Ollama (qwen3:4b) on localhost.

## Tasks

- [x] 1. Set up project structure and dependencies
  - Create directory layout: `agents/`, `tools/`, `logging/`, `tests/unit/`, `tests/property/`
  - Add `__init__.py` files to each package
  - Create `requirements.txt` with pinned dependencies: `crewai`, `requests`, `hypothesis`, `pytest`
  - _Requirements: 13.1, 13.2_

- [x] 2. Implement data models
  - [x] 2.1 Define core data models in a shared `models.py`
    - `TaskPlan` dataclass with `reasoning: str`, `steps: list[dict]`, `error: str | None`
    - `LogEntry` dataclass with `timestamp`, `tool`, `params`, `outcome`, `result`
    - `StepResult` and `ExecutionSummary` dataclasses
    - _Requirements: 2.1, 2.2, 3.4_

- [x] 3. Implement file tools (`tools/file_tools.py`)
  - [x] 3.1 Implement `list_files(directory: str) -> str`
    - Return newline-separated `name [file|dir]` entries for valid directories
    - Return error string for non-existent path or non-directory path; never raise
    - _Requirements: 4.1, 4.2, 4.3_

  - [ ]* 3.2 Write property test for `list_files` round-trip
    - **Property 7: list_files round-trip — directory contents are discoverable**
    - **Validates: Requirements 4.1**

  - [ ]* 3.3 Write property test for file tools returning error strings for non-existent paths
    - **Property 8: File tools return error strings for non-existent paths**
    - **Validates: Requirements 4.2, 5.2, 7.2, 8.2**

  - [x] 3.4 Implement `read_file(file_path: str) -> str`
    - Return full UTF-8 text content for valid files
    - Return error string for missing file or non-UTF-8 binary; never raise
    - _Requirements: 5.1, 5.2, 5.3_

  - [x] 3.5 Implement `write_file(file_path: str, content: str) -> str`
    - Write content to file (create if not exists), return confirmation with byte count
    - Return error string if parent directory does not exist; never raise
    - _Requirements: 6.1, 6.2, 6.3_

  - [ ]* 3.6 Write property test for write_file / read_file round-trip
    - **Property 9: write_file / read_file round-trip**
    - **Validates: Requirements 5.1, 6.1**

  - [x] 3.7 Implement `rename_file(old_path: str, new_path: str) -> str`
    - Rename file; return error string if source missing or destination exists; never raise
    - _Requirements: 7.1, 7.2, 7.3_

  - [ ]* 3.8 Write property test for rename_file round-trip
    - **Property 10: rename_file round-trip**
    - **Validates: Requirements 7.1**

  - [x] 3.9 Implement `move_file(source: str, destination: str) -> str`
    - Move file to destination; return error string if source or destination directory missing; never raise
    - _Requirements: 8.1, 8.2, 8.3_

  - [ ]* 3.10 Write property test for move_file round-trip
    - **Property 11: move_file round-trip**
    - **Validates: Requirements 8.1**

  - [ ]* 3.11 Write unit tests for all file tools
    - Cover all error conditions: binary file, rename to existing destination, move to missing dir, write with missing parent
    - _Requirements: 4.1–4.3, 5.1–5.3, 6.1–6.3, 7.1–7.3, 8.1–8.3_

- [x] 4. Implement summarization tool (`tools/summarize.py`)
  - [x] 4.1 Implement `summarize_text(content: str) -> str`
    - Return error string immediately for empty content (no HTTP call)
    - POST to `http://localhost:11434/api/generate` with `model=qwen3:4b`
    - Return error string on `ConnectionError` or timeout; never raise
    - _Requirements: 9.1, 9.2, 9.3_

  - [ ]* 4.2 Write property test for summarize_text with mocked Ollama
    - **Property 12: summarize_text produces non-empty output for non-empty input**
    - **Validates: Requirements 9.1**

  - [ ]* 4.3 Write property test for read → summarize round-trip
    - **Property 13: read → summarize round-trip produces output**
    - **Validates: Requirements 9.4**

  - [ ]* 4.4 Write unit tests for summarize_text
    - Test empty input, Ollama unavailable (mocked ConnectionError), successful response
    - _Requirements: 9.2, 9.3_

- [x] 5. Implement Tool Registry (`tools/registry.py`)
  - [x] 5.1 Implement `ToolRegistry` class with `register`, `get`, and `list_tools` methods
    - `register(name, fn, schema)` stores callable and schema
    - `get(name)` returns callable or raises `KeyError`
    - `list_tools()` returns list of `{name, schema}` dicts for prompt construction
    - _Requirements: 13.3_

  - [ ]* 5.2 Write unit tests for ToolRegistry
    - Test register, get existing, get missing, list_tools output
    - _Requirements: 13.3_

- [x] 6. Checkpoint — Ensure all tool and registry tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 7. Implement Action Log and Memory Store (`logging/action_log.py`)
  - [x] 7.1 Implement `ActionLog` class
    - `append(entry: LogEntry)` writes one JSON line to the log file (append mode)
    - `tail(n=20)` reads last N lines and parses them as `LogEntry` objects
    - Create log file on first write; never overwrite existing entries
    - _Requirements: 10.1, 10.2, 10.3_

  - [ ]* 7.2 Write property test for action log append-only integrity
    - **Property 14: Action log append-only integrity**
    - **Validates: Requirements 10.1, 10.2, 10.3**

  - [x] 7.3 Implement `MemoryStore` class
    - `load(path)` reads `~/.smart-file-assistant/memory.json`; returns empty list if file missing
    - `save(entries, path)` writes last 20 entries to the JSON file
    - _Requirements: 11.1, 11.2, 11.3_

  - [ ]* 7.4 Write property test for Memory_Store size invariant
    - **Property 15: Memory_Store size invariant**
    - **Validates: Requirements 11.1**

  - [ ]* 7.5 Write property test for Memory_Store round-trip across sessions
    - **Property 16: Memory_Store round-trip across sessions**
    - **Validates: Requirements 11.2**

  - [ ]* 7.6 Write unit tests for ActionLog and MemoryStore
    - Test JSONL format, append behavior, missing memory file initializes empty
    - _Requirements: 10.1–10.3, 11.1–11.3_

- [x] 8. Implement PlannerAgent (`agents/planner.py`)
  - [x] 8.1 Implement `PlannerAgent` class
    - Constructor accepts `ToolRegistry` and `ollama_url`
    - `plan(command, memory_context)` builds prompt with tool list + memory context + command
    - POSTs to Ollama, parses JSON response into `TaskPlan`
    - Validates all step tool names against registry; sets `error` field if any are unknown or JSON is invalid
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 12.1, 12.2, 12.3_

  - [ ]* 8.2 Write property test for Task_Plan structural invariant
    - **Property 2: Task_Plan structural invariant**
    - **Validates: Requirements 2.1, 2.2, 2.3**

  - [ ]* 8.3 Write property test for planner only references registered tools
    - **Property 3: Planner only references registered tools**
    - **Validates: Requirements 2.4**

  - [ ]* 8.4 Write unit tests for PlannerAgent
    - Test prompt includes memory context, invalid JSON from Ollama sets error field, unknown tool name sets error field
    - _Requirements: 2.1–2.4_

- [x] 9. Implement ExecutorAgent (`agents/executor.py`)
  - [x] 9.1 Implement `ExecutorAgent` class
    - Constructor accepts `ToolRegistry` and `ActionLog`
    - `execute(plan)` iterates steps in order, calls `registry.get(tool)(**params)`
    - Logs each step result (success or error) via `ActionLog.append`
    - Catches any exception from a tool call, logs it, and continues to next step
    - Returns `ExecutionSummary` with per-step outcomes and totals
    - _Requirements: 3.1, 3.2, 3.3, 3.4_

  - [ ]* 9.2 Write property test for executor preserves step order
    - **Property 4: Executor preserves step order**
    - **Validates: Requirements 3.1**

  - [ ]* 9.3 Write property test for executor fault isolation
    - **Property 5: Executor fault isolation — failed steps do not halt execution**
    - **Validates: Requirements 3.3, 3.4**

  - [ ]* 9.4 Write property test for executor always produces a summary
    - **Property 6: Executor always produces a summary**
    - **Validates: Requirements 3.4**

  - [ ]* 9.5 Write unit tests for ExecutorAgent
    - Test step ordering, fault isolation with mixed success/failure steps, summary totals
    - _Requirements: 3.1–3.4_

- [x] 10. Checkpoint — Ensure all agent and logging tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 11. Implement CLI entry point (`main.py`)
  - [x] 11.1 Implement `main()` and `run_session()` functions
    - `main()` loads `MemoryStore`, instantiates `ToolRegistry` (registers all 6 tools), `PlannerAgent`, `ExecutorAgent`, `ActionLog`, then calls `run_session`; saves memory on exit
    - `run_session()` REPL: read input → validate (reject empty/whitespace, handle exit/quit) → plan → execute → display summary → repeat
    - _Requirements: 1.1, 1.2, 1.3, 11.2, 11.3_

  - [ ]* 11.2 Write property test for whitespace input rejection
    - **Property 1: Whitespace input is always rejected**
    - **Validates: Requirements 1.2**

  - [ ]* 11.3 Write unit tests for CLI
    - Test `exit`/`quit` terminates session, empty string re-prompts, full loop with mocked planner and executor
    - _Requirements: 1.1, 1.2, 1.3_

- [x] 12. Wire everything together and validate end-to-end
  - [x] 12.1 Register all tools in `main.py` at startup
    - Call `registry.register(...)` for `list_files`, `read_file`, `write_file`, `rename_file`, `move_file`, `summarize_text`
    - Confirm adding a new tool requires only a `register` call with no agent code changes
    - _Requirements: 13.3_

  - [ ]* 12.2 Write integration tests for full CLI loop
    - Mock `PlannerAgent` and `ExecutorAgent`; verify memory is loaded at start and saved at end
    - _Requirements: 11.1, 11.2_

- [x] 13. Final checkpoint — Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for a faster MVP
- All tools follow the no-raise contract: errors are returned as strings, never raised
- Ollama is assumed to be running at `http://localhost:11434`; no pre-flight check is performed
- Property tests use `hypothesis` with `tmp_path` fixtures; Ollama calls are always mocked
- Each property test references its design property number in a comment: `# Feature: smart-local-file-assistant, Property <N>: <property_text>`
