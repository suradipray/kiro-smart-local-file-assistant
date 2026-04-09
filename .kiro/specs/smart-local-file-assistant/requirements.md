# Requirements Document

## Introduction

The Smart Local File Assistant is a local-first agentic AI application that accepts natural language instructions from a user and performs file system operations and content summarization. The system uses CrewAI for multi-agent orchestration and Ollama (qwen3:4b) as the local LLM backend. No external paid APIs are used. A Planner Agent interprets user intent and produces a structured task plan; an Executor Agent carries out each task using a set of MCP-style file tools. All actions are logged for auditability.

## Glossary

- **System**: The Smart Local File Assistant application as a whole
- **Planner_Agent**: The CrewAI agent responsible for interpreting user input and producing a structured task plan
- **Executor_Agent**: The CrewAI agent responsible for executing tasks using file tools
- **Tool**: An MCP-style callable function that performs a discrete file system or text operation
- **Task_Plan**: A JSON-formatted sequence of tool calls and parameters produced by the Planner_Agent
- **Ollama**: The local LLM runtime used to serve the qwen3:4b model
- **CLI**: The command-line interface through which the user submits natural language commands
- **Action_Log**: A persistent record of all tool invocations and their outcomes
- **Memory_Store**: A JSON file that persists the last N actions across sessions

---

## Requirements

### Requirement 1: Natural Language Command Intake

**User Story:** As a user, I want to type a natural language command into the CLI, so that I can instruct the assistant without learning a custom syntax.

#### Acceptance Criteria

1. THE CLI SHALL accept a free-text string from the user as the primary input method.
2. WHEN the user submits an empty string, THE CLI SHALL prompt the user to enter a non-empty command and not forward the input to the Planner_Agent.
3. WHEN the user types `exit` or `quit`, THE CLI SHALL terminate the session gracefully.

---

### Requirement 2: Intent Planning

**User Story:** As a developer, I want the Planner Agent to convert natural language into a structured task plan, so that the Executor Agent receives unambiguous instructions.

#### Acceptance Criteria

1. WHEN a non-empty user command is received, THE Planner_Agent SHALL produce a Task_Plan in valid JSON format containing an ordered list of tool calls with their parameters.
2. THE Planner_Agent SHALL include a `reasoning` field in the Task_Plan that explains the chosen sequence of actions in plain English.
3. IF the Planner_Agent cannot map the user command to any available Tool, THEN THE Planner_Agent SHALL return a Task_Plan with an `error` field describing why the command cannot be fulfilled.
4. THE Planner_Agent SHALL use only tool names that are defined in the Tool Registry at runtime.

---

### Requirement 3: Task Execution

**User Story:** As a user, I want the Executor Agent to carry out the planned tasks, so that the file operations are actually performed on my machine.

#### Acceptance Criteria

1. WHEN a valid Task_Plan is received, THE Executor_Agent SHALL execute each tool call in the order specified by the Task_Plan.
2. WHEN a tool call completes successfully, THE Executor_Agent SHALL record the tool name, parameters, and result in the Action_Log.
3. IF a tool call raises an exception, THEN THE Executor_Agent SHALL log the error, skip the failing step, and continue executing remaining steps in the Task_Plan.
4. WHEN all steps in a Task_Plan have been attempted, THE Executor_Agent SHALL return a summary of results to the CLI for display to the user.

---

### Requirement 4: File Listing Tool

**User Story:** As a user, I want to list files in a directory, so that I can see what files are available before acting on them.

#### Acceptance Criteria

1. WHEN `list_files(directory)` is called with a valid directory path, THE Tool SHALL return a list of file names and their types (file or directory) within that directory.
2. WHEN `list_files(directory)` is called with a path that does not exist, THE Tool SHALL return an error message stating the directory was not found.
3. WHEN `list_files(directory)` is called with a path that is not a directory, THE Tool SHALL return an error message stating the path is not a directory.

---

### Requirement 5: File Reading Tool

**User Story:** As a user, I want to read the contents of a file, so that I can inspect or summarize it.

#### Acceptance Criteria

1. WHEN `read_file(file_path)` is called with a valid file path, THE Tool SHALL return the full text content of the file as a string.
2. WHEN `read_file(file_path)` is called with a path that does not exist, THE Tool SHALL return an error message stating the file was not found.
3. WHEN `read_file(file_path)` is called on a binary file that cannot be decoded as UTF-8, THE Tool SHALL return an error message stating the file is not readable as text.

---

### Requirement 6: File Writing Tool

**User Story:** As a user, I want to write content to a file, so that I can create or overwrite files as part of an automated workflow.

#### Acceptance Criteria

1. WHEN `write_file(file_path, content)` is called with a valid path and string content, THE Tool SHALL write the content to the specified file, creating the file if it does not exist.
2. WHEN `write_file(file_path, content)` is called and the parent directory does not exist, THE Tool SHALL return an error message stating the parent directory was not found.
3. WHEN `write_file(file_path, content)` completes successfully, THE Tool SHALL return a confirmation message including the number of bytes written.

---

### Requirement 7: File Rename Tool

**User Story:** As a user, I want to rename a file, so that I can reorganize files without moving them to a different directory.

#### Acceptance Criteria

1. WHEN `rename_file(old_path, new_path)` is called and `old_path` exists, THE Tool SHALL rename the file to `new_path` within the same directory.
2. WHEN `rename_file(old_path, new_path)` is called and `old_path` does not exist, THE Tool SHALL return an error message stating the source file was not found.
3. WHEN `rename_file(old_path, new_path)` is called and `new_path` already exists, THE Tool SHALL return an error message stating the destination already exists and not overwrite the existing file.

---

### Requirement 8: File Move Tool

**User Story:** As a user, I want to move a file to a different directory, so that I can reorganize my file system.

#### Acceptance Criteria

1. WHEN `move_file(source, destination)` is called and `source` exists, THE Tool SHALL move the file to `destination`.
2. WHEN `move_file(source, destination)` is called and `source` does not exist, THE Tool SHALL return an error message stating the source file was not found.
3. WHEN `move_file(source, destination)` is called and the destination directory does not exist, THE Tool SHALL return an error message stating the destination directory was not found.

---

### Requirement 9: Text Summarization Tool

**User Story:** As a user, I want to summarize the contents of a text file, so that I can quickly understand what a file contains without reading it in full.

#### Acceptance Criteria

1. WHEN `summarize_text(content)` is called with a non-empty string, THE Tool SHALL invoke the Ollama qwen3:4b model locally and return a concise summary of the content.
2. WHEN `summarize_text(content)` is called with an empty string, THE Tool SHALL return an error message stating there is no content to summarize.
3. WHEN the Ollama service is unavailable, THE Tool SHALL return an error message stating the local LLM service could not be reached.
4. FOR ALL valid text inputs, calling `summarize_text` on the output of `read_file` SHALL produce a non-empty summary string (round-trip property: read → summarize produces output).

---

### Requirement 10: Action Logging

**User Story:** As a developer, I want all tool invocations to be logged, so that I can audit what the assistant did during a session.

#### Acceptance Criteria

1. THE System SHALL write a log entry to a persistent log file for every tool call, including: timestamp, tool name, parameters, and outcome.
2. WHEN the System starts, THE System SHALL append to an existing log file if one exists, rather than overwriting it.
3. THE Action_Log SHALL use a structured format (JSON Lines) so that log entries can be parsed programmatically.

---

### Requirement 11: Session Memory

**User Story:** As a user, I want the assistant to remember the last actions taken, so that I can refer back to recent operations in follow-up commands.

#### Acceptance Criteria

1. THE System SHALL persist the last 20 Action_Log entries to a Memory_Store JSON file after each session ends.
2. WHEN the System starts a new session, THE System SHALL load the Memory_Store and make its contents available to the Planner_Agent as context.
3. IF the Memory_Store file does not exist, THEN THE System SHALL initialize an empty Memory_Store without raising an error.

---

### Requirement 12: Local-Only Execution

**User Story:** As a privacy-conscious user, I want all processing to happen on my local machine, so that my file contents are never sent to external services.

#### Acceptance Criteria

1. THE System SHALL use only the locally running Ollama service for all LLM inference; no calls to external APIs SHALL be made.
2. THE System SHALL use the qwen3:4b model served by Ollama for both planning and summarization tasks.
3. WHERE a network request is required, THE System SHALL restrict all outbound connections to localhost.

---

### Requirement 13: Modular Project Structure

**User Story:** As a developer, I want the codebase to be organized into clear modules, so that I can extend or maintain individual components independently.

#### Acceptance Criteria

1. THE System SHALL organize source code into at minimum three top-level modules: `agents/`, `tools/`, and a root-level `main.py` entry point.
2. THE System SHALL provide a `requirements.txt` file listing all Python package dependencies with pinned or minimum version constraints.
3. WHEN a new Tool is added to the `tools/` module, THE System SHALL require no changes to the `agents/` module other than registering the new tool in the Tool Registry.
