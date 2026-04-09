# Smart Local File Assistant

A local-first agentic CLI that accepts natural language commands and performs file system operations and text summarization — entirely offline using Ollama.

## Tech Stack

- **Python 3.12**
- **Ollama** — local LLM runtime
  - `llama3.2:3b` — planning
  - `llama3.2:3b` — summarization
- **requests** — HTTP calls to Ollama
- **hypothesis + pytest** — property-based and unit testing

## Project Structure

```
main.py                  # CLI entry point
agents/
  planner.py             # Converts natural language → JSON task plan
  executor.py            # Runs each step, logs results
tools/
  file_tools.py          # list, read, write, rename, move
  summarize.py           # summarize_text via Ollama
  registry.py            # Tool registration and lookup
logging/
  action_log.py          # JSONL action log + session memory
models.py                # Shared dataclasses
tests/
  unit/                  # Unit tests
  property/              # Hypothesis property tests
```

## Code Flow

```
User input (CLI)
  → PlannerAgent        calls Ollama to produce a JSON task plan
  → ExecutorAgent       runs each step in order using the ToolRegistry
  → Tools               perform file ops or summarization
  → ActionLog           appends every result to action_log.jsonl
  → MemoryStore         persists last 20 actions to ~/.smart-file-assistant/memory.json
```

The planner receives recent memory as context on each request. The executor auto-chains tool outputs — e.g. `read_file` output is automatically passed to `summarize_text`.

## Setup

```bash
# Pull models
ollama pull llama3.2:3b
ollama serve

# Install dependencies
py -3 -m pip install -r requirements.txt

# Run
py -3 main.py
```

## Example Prompts

```
> list files in C:/Users/you/Documents
> read the file C:/Users/you/notes.txt
> write "hello world" to C:/Users/you/test.txt
> rename C:/Users/you/test.txt to C:/Users/you/renamed.txt
> move C:/Users/you/renamed.txt to C:/Users/you/archive
> summarize the file C:/Users/you/notes.txt
```

Type `exit` or `quit` to stop.

## Running Tests

```bash
py -3 -m pytest tests/ -v
```
