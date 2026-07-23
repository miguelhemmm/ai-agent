import os

from config import MAX_CHARS
from functions.is_target_valid import is_target_valid


# Tool schema handed to the LLM (no `working_directory` -- we inject that).
schema_get_file_content = {
    "type": "function",
    "function": {
        "name": "get_file_content",
        "description": "Reads and returns the contents of a file relative to the working directory, truncated if very large",
        "parameters": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "Path to the file to read, relative to the working directory",
                },
            },
            "required": ["file_path"],
        },
    },
}


def get_file_content(working_directory: str, file_path: str) -> str:
    try:
        # Resolve path and check it stays inside the sandbox.
        target_file, valid = is_target_valid(working_directory, file_path)
        if not valid:
            # Requested path escapes the sandbox -- refuse it.
            return f'Error: Cannot read "{file_path}" as it is outside the permitted working directory'

        # Path is safe but must point at an actual regular file.
        if not os.path.isfile(target_file):
            return f'Error: File not found or is not a regular file: "{file_path}"'

        # Open and read at most MAX_CHARS characters to cap token usage.
        with open(target_file, "r") as f:
            content = f.read(MAX_CHARS)
            # If one more character exists, the file was longer than the limit.
            if f.read(1):
                content += f'[...File "{file_path}" truncated at {MAX_CHARS} characters]'

        return content
    except Exception as e:
        # Any stdlib error becomes a returned string, never a raised exception.
        return f"Error: {e}"
