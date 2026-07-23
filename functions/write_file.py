import os

from functions.is_target_valid import is_target_valid


# Tool schema handed to the LLM (no `working_directory` -- we inject that).
schema_write_file = {
    "type": "function",
    "function": {
        "name": "write_file",
        "description": "Writes or overwrites a file relative to the working directory with the provided content",
        "parameters": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "Path to the file to write, relative to the working directory",
                },
                "content": {
                    "type": "string",
                    "description": "The content to write into the file",
                },
            },
            "required": ["file_path", "content"],
        },
    },
}


def write_file(working_directory: str, file_path: str, content: str) -> str:
    try:
        # Resolve path and check it stays inside the sandbox.
        target_file, valid = is_target_valid(working_directory, file_path)
        if not valid:
            # Requested path escapes the sandbox -- refuse it.
            return f'Error: Cannot write to "{file_path}" as it is outside the permitted working directory'

        # Can't overwrite a directory with file contents.
        if os.path.isdir(target_file):
            return f'Error: Cannot write to "{file_path}" as it is a directory'

        # Make sure every parent directory exists; no-op if already there.
        os.makedirs(os.path.dirname(target_file), exist_ok=True)

        # Open in write mode ("w") and overwrite with the new content.
        with open(target_file, "w") as f:
            f.write(content)

        # Success string so the LLM knows the write actually happened.
        return f'Successfully wrote to "{file_path}" ({len(content)} characters written)'
    except Exception as e:
        # Any stdlib error becomes a returned string, never a raised exception.
        return f"Error: {e}"
