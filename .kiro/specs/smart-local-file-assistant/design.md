# Design Document: Smart Local File Assistant

## Overview

The Smart Local File Assistant is a local-first agentic CLI application. The user types a natural language command; a Planner Agent converts it into a structured JSON Task_Plan; an Executor Agent runs each step using a registry of file-system and summarization tools; all actions are logged and a rolling window of recent actions is persisted as session memory.

The system is entirely offline: all LLM inference is served by Ollama running `qwen3:4b` on localhost. No external API calls are made.

```
User (CLI)
    │  natural language command
    ▼
Planner Agent  ──(Ollama qwen3:4b)──►  Task_Plan (JSON)
    │
    ▼
Executor Agent
    │  calls tools in order
    ▼
Tool Registry  ──►  list_files / read_file / write_file /
                    rename_file / move_file / summarize_text
    │
    ▼
Action_Log (JSONL)  +  Memory_Store (JSON)
```

---

## Architecture

### High-Level Flow

```mermaid
sequenceDiagram
    participant User
    participant CLI (main.py)
    participant PlannerAgent
    participant ExecutorAgent
    participant ToolRegistry
    participant Ollama
    participant FileSystem
    participant ActionLog
    participant MemoryStore

    User->>CLI (main.py): natural language command
    CLI (main.py)->>PlannerAgent: plan(command, memory_context)
    PlannerAgent->>Ollama: prompt (localhost only)
    Ollama-->>PlannerAgent: Task_Plan JSON
    PlannerAgent-->>CLI (main.py): Task_Plan
    CLI (main.py)->>ExecutorAgent: execute(Task_Plan)
    loop each step
        ExecutorAgent->>ToolRegistry: call tool(name, params)
        ToolRegistry->>FileSystem: fs operation
        FileSystem-->>ToolRegistry: result / error
        ToolRegistry-->>ExecutorAgent: result
        ExecutorAgent->>ActionLog: append log entry
    end
    ExecutorAgent-->>CLI (main.py): summary
    CLI (main.py)->>MemoryStore: persist last 20 entries
    CLI (main.py)->>User: display summary
```

### Component Responsibilities

| Component | Responsibility |
|---|---|
| `main.py` | CLI loop, session lifecycle, memory load/save |
| `agents/planner.py` | Prompt construction, Task_Plan parsing, tool name validation |
| `agents/executor.py` | Step-by-step execution, error isolation, summary generation |
| `tools/registry.py` | Tool registration, lookup, dispatch |
| `tools/file_tools.py` | list_files, read_file, write_file, rename_file, move_file |
| `tools/summarize.py` | summarize_text via Ollama HTTP API |
| `logging/action_log.py` | JSONL append, Memory_Store read/write |

---

## Components and Interfaces

### CLI (`main.py`)

```python
def main() -> None:
    """Entry point. Loads memory, runs REPL loop, saves memory on exit."""

def run_session(planner: PlannerAgent, executor: ExecutorAgent,
                memory: list[dict]) -> None:
    """REPL: read → validate → plan → execute → display → repeat."""
```

Input validation rules:
- Empty / whitespace-only input → re-prompt, do not forward to planner
- `exit` or `quit` (case-insensitive) → graceful shutdown

### PlannerAgent (`agents/planner.py`)

```python
class PlannerAgent:
    def __init__(self, tool_registry: ToolRegistry, ollama_url: str): ...

    def plan(self, command: str, memory_context: list[dict]) -> TaskPlan:
        """Sends prompt to Ollama, parses and validates JSON response."""
```

The prompt includes:
1. System instructions describing available tools (names + signatures from registry)
2. Recent memory context (last 20 actions)
3. The user's command

The agent validates that every `tool_name` in the returned plan exists in the registry; if not, it returns a plan with an `error` field.

### ExecutorAgent (`agents/executor.py`)

```python
class ExecutorAgent:
    def __init__(self, tool_registry: ToolRegistry, action_log: ActionLog): ...

    def execute(self, plan: TaskPlan) -> ExecutionSummary:
        """Runs each step; logs result or error; never raises."""
```

Execution contract:
- Steps run in order
- A failing step is logged with its exception message, then skipped
- Remaining steps always run regardless of prior failures
- Returns `ExecutionSummary` with per-step outcomes

### Tool Registry (`tools/registry.py`)

```python
class ToolRegistry:
    def register(self, name: str, fn: Callable, schema: dict) -> None: ...
    def get(self, name: str) -> Callable: ...
    def list_tools(self) -> list[dict]: ...  # returns name + schema for prompt
```

Tools are registered at startup in `main.py`. Adding a new tool requires only a `registry.register(...)` call — no changes to agent code.

### File Tools (`tools/file_tools.py`)

All tools return a plain string (success message or error message). They never raise — errors are caught internally and returned as descriptive strings.

| Tool | Signature | Returns |
|---|---|---|
| `list_files` | `(directory: str) -> str` | newline-separated `name [file\|dir]` entries or error |
| `read_file` | `(file_path: str) -> str` | file text content or error |
| `write_file` | `(file_path: str, content: str) -> str` | confirmation with byte count or error |
| `rename_file` | `(old_path: str, new_path: str) -> str` | confirmation or error |
| `move_file` | `(source: str, destination: str) -> str` | confirmation or error |

### Summarization Tool (`tools/summarize.py`)

```python
def summarize_text(content: str) -> str:
    """Calls Ollama HTTP API on localhost. Returns summary or error string."""
```

- Empty `content` → returns error string immediately (no HTTP call)
- `requests.ConnectionError` / timeout → returns "Ollama service unavailable" error string
- Uses `http://localhost:11434/api/generate` with `model=qwen3:4b`

### Action Log (`logging/action_log.py`)

```python
class ActionLog:
    def append(self, entry: LogEntry) -> None:
        """Appends one JSON line to the log file."""

    def tail(self, n: int = 20) -> list[LogEntry]:
        """Returns the last n entries for memory persistence."""
```

---

## Data Models

### TaskPlan

```json
{
  "reasoning": "User wants to list files then read one of them.",
  "steps": [
    { "tool": "list_files", "params": { "directory": "/home/user/docs" } },
    { "tool": "read_file",  "params": { "file_path": "/home/user/docs/notes.txt" } }
  ],
  "error": null
}
```

- `reasoning` (str, required): plain-English explanation of the plan
- `steps` (list, required): ordered tool calls; empty list is valid when `error` is set
- `error` (str | null): present and non-null when the planner cannot fulfill the request

### LogEntry

```json
{
  "timestamp": "2024-01-15T10:23:45.123Z",
  "tool": "read_file",
  "params": { "file_path": "/home/user/docs/notes.txt" },
  "outcome": "success",
  "result": "File contents: ..."
}
```

Fields: `timestamp` (ISO-8601), `tool` (str), `params` (dict), `outcome` (`"success"` | `"error"`), `result` (str).

### MemoryStore

```json
{
  "entries": [ /* last 20 LogEntry objects */ ]
}
```

Stored at `~/.smart-file-assistant/memory.json`. Missing file → treated as `{"entries": []}`.

### ExecutionSummary

```python
@dataclass
class StepResult:
    tool: str
    params: dict
    outcome: str   # "success" | "error"
    result: str

@dataclass
class ExecutionSummary:
    steps: list[StepResult]
    total: int
    succeeded: int
    failed: int
```

---


## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Whitespace input is always rejected

*For any* string composed entirely of whitespace characters (including the empty string), the CLI input validator SHALL reject it and not forward it to the Planner Agent, leaving the system state unchanged.

**Validates: Requirements 1.2**

---

### Property 2: Task_Plan structural invariant

*For any* non-empty user command, the Task_Plan returned by the Planner Agent SHALL be valid JSON containing a non-null `reasoning` string field and a `steps` list field. If the command cannot be fulfilled, the plan SHALL additionally contain a non-null `error` field.

**Validates: Requirements 2.1, 2.2, 2.3**

---

### Property 3: Planner only references registered tools

*For any* Task_Plan produced by the Planner Agent, every `tool` name appearing in the `steps` list SHALL exist as a registered entry in the Tool Registry at the time of planning.

**Validates: Requirements 2.4**

---

### Property 4: Executor preserves step order

*For any* Task_Plan with N steps, the Executor Agent SHALL invoke tools in the exact sequence specified by the plan's `steps` list, with no reordering.

**Validates: Requirements 3.1**

---

### Property 5: Executor fault isolation — failed steps do not halt execution

*For any* Task_Plan where one or more steps raise an exception, the Executor Agent SHALL log each failure and continue executing all remaining steps. The number of attempted steps SHALL always equal the total number of steps in the plan.

**Validates: Requirements 3.3, 3.4**

---

### Property 6: Executor always produces a summary

*For any* Task_Plan (including plans with zero steps, all-failing steps, or all-succeeding steps), the Executor Agent SHALL return an `ExecutionSummary` where `total == len(plan.steps)` and `succeeded + failed == total`.

**Validates: Requirements 3.4**

---

### Property 7: list_files round-trip — directory contents are discoverable

*For any* directory containing a known set of files, calling `list_files(directory)` SHALL return a result that includes every file name present in that directory, each annotated with its correct type (`file` or `dir`).

**Validates: Requirements 4.1**

---

### Property 8: File tools return error strings for non-existent paths

*For any* path that does not exist on the file system, calling `list_files`, `read_file`, `rename_file` (as old_path), or `move_file` (as source) SHALL return a non-empty error string and SHALL NOT raise an exception or modify the file system.

**Validates: Requirements 4.2, 5.2, 7.2, 8.2**

---

### Property 9: write_file / read_file round-trip

*For any* valid file path with an existing parent directory and any string content, calling `write_file(path, content)` followed by `read_file(path)` SHALL return the original content unchanged.

**Validates: Requirements 5.1, 6.1**

---

### Property 10: rename_file round-trip

*For any* existing file at `old_path`, calling `rename_file(old_path, new_path)` SHALL result in `old_path` no longer existing and `new_path` existing with the same content as the original file.

**Validates: Requirements 7.1**

---

### Property 11: move_file round-trip

*For any* existing file at `source` and a valid destination directory, calling `move_file(source, destination)` SHALL result in `source` no longer existing and the file appearing at the destination path with identical content.

**Validates: Requirements 8.1**

---

### Property 12: summarize_text produces non-empty output for non-empty input

*For any* non-empty string passed to `summarize_text`, when the Ollama service is available, the returned summary SHALL be a non-empty string.

**Validates: Requirements 9.1**

---

### Property 13: read → summarize round-trip produces output

*For any* valid UTF-8 text file, calling `read_file(path)` to obtain content and then passing that content to `summarize_text(content)` SHALL produce a non-empty summary string (when Ollama is available).

**Validates: Requirements 9.4**

---

### Property 14: Action log append-only integrity

*For any* sequence of tool calls across one or more sessions, the log file SHALL contain all previously written entries plus new entries appended at the end. Every line in the log file SHALL be independently parseable as a valid JSON object containing `timestamp`, `tool`, `params`, `outcome`, and `result` fields.

**Validates: Requirements 10.1, 10.2, 10.3**

---

### Property 15: Memory_Store size invariant

*For any* session that produces N action log entries (N ≥ 0), the Memory_Store written at session end SHALL contain at most 20 entries, always holding the most recent entries.

**Validates: Requirements 11.1**

---

### Property 16: Memory_Store round-trip across sessions

*For any* set of actions performed in session S, the Memory_Store written at the end of S SHALL be loadable at the start of session S+1 and its entries SHALL be available to the Planner Agent as context.

**Validates: Requirements 11.2**

---

## Error Handling

### Tool-Level Errors

All tools follow a no-raise contract: every error condition is caught internally and returned as a descriptive string. The executor never needs to handle tool exceptions for expected error cases.

| Condition | Tool(s) | Response |
|---|---|---|
| Path does not exist | list_files, read_file, rename_file, move_file | `"Error: path '<path>' not found"` |
| Path is not a directory | list_files | `"Error: '<path>' is not a directory"` |
| Parent directory missing | write_file | `"Error: parent directory '<dir>' not found"` |
| Destination already exists | rename_file | `"Error: destination '<path>' already exists"` |
| Destination directory missing | move_file | `"Error: destination directory '<dir>' not found"` |
| Binary / non-UTF-8 file | read_file | `"Error: file '<path>' is not readable as text"` |
| Empty content | summarize_text | `"Error: no content to summarize"` |
| Ollama unreachable | summarize_text | `"Error: Ollama service could not be reached"` |

### Agent-Level Errors

- **Planner**: If the Ollama response is not valid JSON or is missing required fields, the planner returns a `TaskPlan` with `error` set and an empty `steps` list. The executor receives this and returns a summary with zero steps.
- **Executor**: Any unexpected exception from a tool call (beyond the no-raise contract) is caught, logged with `outcome: "error"`, and execution continues.

### Session-Level Errors

- **Memory_Store missing**: Treated as empty memory; no error raised.
- **Log file missing**: Created fresh on first write.
- **Ollama not running at startup**: No pre-flight check; errors surface when the first summarize or plan call is made.

---

## Testing Strategy

### Dual Testing Approach

Both unit tests and property-based tests are required. They are complementary:
- Unit tests cover specific examples, integration points, and edge cases
- Property tests verify universal correctness across randomized inputs

### Property-Based Testing

**Library**: `hypothesis` (Python)

Each property-based test runs a minimum of 100 iterations. Every test is tagged with a comment referencing its design property.

Tag format: `# Feature: smart-local-file-assistant, Property <N>: <property_text>`

| Design Property | Test Description |
|---|---|
| Property 1 | Generate whitespace strings; assert CLI validator rejects all |
| Property 2 | Generate random commands; assert planner output is valid JSON with required fields |
| Property 3 | Generate random commands; assert all step tool names exist in registry |
| Property 4 | Generate Task_Plans with random step counts; assert execution order matches plan order |
| Property 5 | Inject random failing steps; assert all steps attempted and failures logged |
| Property 6 | Generate Task_Plans; assert summary totals are consistent |
| Property 7 | Create temp dirs with random file sets; assert list_files returns all entries |
| Property 8 | Generate non-existent paths; assert all relevant tools return error strings |
| Property 9 | Generate random file content strings; assert write→read round-trip |
| Property 10 | Generate random file names; assert rename→existence check round-trip |
| Property 11 | Generate random source files; assert move→existence check round-trip |
| Property 12 | Generate random non-empty strings; assert summarize_text returns non-empty (mocked Ollama) |
| Property 13 | Generate random text files; assert read→summarize returns non-empty (mocked Ollama) |
| Property 14 | Generate random sequences of tool calls; assert log lines are all valid JSON with required fields |
| Property 15 | Generate sessions with N > 20 actions; assert Memory_Store has ≤ 20 entries |
| Property 16 | Generate action sequences; assert memory saved then loaded equals original entries |

### Unit Tests

Unit tests focus on:
- Specific examples: `exit`/`quit` termination (Req 1.3), missing Memory_Store initializes empty (Req 11.3), Ollama unavailable returns correct error string (Req 9.3)
- Edge cases: binary file read attempt, rename to existing destination, move to missing destination directory, write_file with missing parent
- Integration: full CLI loop with mocked planner and executor, planner prompt construction includes memory context

### Test Structure

```
tests/
  unit/
    test_cli.py          # input validation, exit/quit, session lifecycle
    test_planner.py      # prompt construction, JSON parsing, error field
    test_executor.py     # step ordering, fault isolation, summary generation
    test_file_tools.py   # all tool error conditions and happy paths
    test_summarize.py    # empty input, Ollama unavailable
    test_action_log.py   # append, JSONL format, memory persistence
  property/
    test_props_cli.py         # Properties 1
    test_props_planner.py     # Properties 2, 3
    test_props_executor.py    # Properties 4, 5, 6
    test_props_file_tools.py  # Properties 7, 8, 9, 10, 11
    test_props_summarize.py   # Properties 12, 13
    test_props_logging.py     # Properties 14, 15, 16
```

### Mocking Strategy

- Ollama HTTP calls are mocked using `unittest.mock.patch` or `responses` library in all unit and property tests
- File system operations in property tests use `tmp_path` (pytest fixture) to avoid side effects
- The Tool Registry is instantiated fresh per test to avoid state leakage
