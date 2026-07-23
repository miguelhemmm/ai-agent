import os
import subprocess

from functions.is_target_valid import is_target_valid


# Tool schema handed to the LLM (no `working_directory` -- we inject that).
schema_run_python_file = {
    "type": "function",
    "function": {
        "name": "run_python_file",
        "description": "Executes a Python file relative to the working directory with optional CLI arguments, returning its output",
        "parameters": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "Path to the Python file to execute, relative to the working directory",
                },
                "args": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional command-line arguments to pass to the Python file",
                },
            },
            "required": ["file_path"],
        },
    },
}


def run_python_file(
    working_directory: str, file_path: str, args: list[str] | None = None
) -> str:
    try:
        # Resolve path and check it stays inside the sandbox.
        target_file, valid = is_target_valid(working_directory, file_path)
        if not valid:
            # Requested path escapes the sandbox -- refuse it.
            return f'Error: Cannot execute "{file_path}" as it is outside the permitted working directory'

        # Must be an existing regular file (not a directory, not missing).
        if not os.path.isfile(target_file):
            return f'Error: "{file_path}" does not exist or is not a regular file'

        # Only run Python files.
        if not target_file.endswith(".py"):
            return f'Error: "{file_path}" is not a Python file'

        # Build the command: python <file> [args...].
        command = ["python", target_file]
        if args:
            command.extend(args)

        # Run it: cwd pinned to the sandbox, output captured as text, 30s cap.
        completed = subprocess.run(
            command,
            cwd=os.path.abspath(working_directory),
            capture_output=True,
            text=True,
            timeout=30,
        )

        # Assemble the output string from the CompletedProcess.
        parts = []
        if completed.returncode != 0:
            parts.append(f"Process exited with code {completed.returncode}")
        if not completed.stdout and not completed.stderr:
            parts.append("No output produced")
        if completed.stdout:
            parts.append(f"STDOUT:\n{completed.stdout}")
        if completed.stderr:
            parts.append(f"STDERR:\n{completed.stderr}")

        return "\n".join(parts)
    except Exception as e:
        # Any error (including a timeout) becomes a returned string.
        return f"Error: executing Python file: {e}"
