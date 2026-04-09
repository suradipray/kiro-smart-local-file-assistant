"""File system tools for the Smart Local File Assistant.

All functions follow a no-raise contract: errors are caught internally
and returned as descriptive strings.
"""

import os
import shutil


def list_files(directory: str) -> str:
    """Return newline-separated 'name [file|dir]' entries for a directory.

    Returns an error string if the path does not exist or is not a directory.
    """
    if not os.path.exists(directory):
        return f"Error: path '{directory}' not found"
    if not os.path.isdir(directory):
        return f"Error: '{directory}' is not a directory"
    try:
        entries = []
        for name in os.listdir(directory):
            full = os.path.join(directory, name)
            kind = "dir" if os.path.isdir(full) else "file"
            entries.append(f"{name} [{kind}]")
        return "\n".join(entries)
    except OSError as exc:
        return f"Error: could not list '{directory}': {exc}"


def read_file(file_path: str) -> str:
    """Return the full UTF-8 text content of a file.

    Returns an error string if the file does not exist or is not UTF-8 text.
    """
    if not os.path.exists(file_path):
        return f"Error: path '{file_path}' not found"
    try:
        with open(file_path, "r", encoding="utf-8") as fh:
            return fh.read()
    except UnicodeDecodeError:
        return f"Error: file '{file_path}' is not readable as text"
    except OSError as exc:
        return f"Error: could not read '{file_path}': {exc}"


def write_file(file_path: str, content: str) -> str:
    """Write content to a file, creating it if it does not exist.

    Returns a confirmation with byte count on success, or an error string
    if the parent directory does not exist.
    """
    parent = os.path.dirname(os.path.abspath(file_path))
    if not os.path.exists(parent):
        return f"Error: parent directory '{parent}' not found"
    try:
        encoded = content.encode("utf-8")
        with open(file_path, "w", encoding="utf-8") as fh:
            fh.write(content)
        return f"Written {len(encoded)} bytes to '{file_path}'"
    except OSError as exc:
        return f"Error: could not write '{file_path}': {exc}"


def rename_file(old_path: str, new_path: str) -> str:
    """Rename a file from old_path to new_path.

    Returns an error string if the source does not exist or the destination
    already exists.
    """
    if not os.path.exists(old_path):
        return f"Error: path '{old_path}' not found"
    if os.path.exists(new_path):
        return f"Error: destination '{new_path}' already exists"
    try:
        os.rename(old_path, new_path)
        return f"Renamed '{old_path}' to '{new_path}'"
    except OSError as exc:
        return f"Error: could not rename '{old_path}': {exc}"


def move_file(source: str, destination: str) -> str:
    """Move a file from source to destination.

    destination may be a directory (file is placed inside it) or a full path.
    Returns an error string if the source does not exist or the destination
    directory does not exist.
    """
    if not os.path.exists(source):
        return f"Error: path '{source}' not found"

    # Determine the destination directory to validate
    if os.path.isdir(destination):
        dest_dir = destination
    else:
        dest_dir = os.path.dirname(os.path.abspath(destination))

    if not os.path.exists(dest_dir):
        return f"Error: destination directory '{dest_dir}' not found"

    try:
        shutil.move(source, destination)
        return f"Moved '{source}' to '{destination}'"
    except OSError as exc:
        return f"Error: could not move '{source}': {exc}"
