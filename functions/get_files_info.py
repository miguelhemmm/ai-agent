import os

from functions.is_target_valid import is_target_valid


# Tool schema handed to the LLM. Note: no `working_directory` -- we inject that
# ourselves, the model never sees or controls it.
schema_get_files_info = {
    "type": "function",
    "function": {
        "name": "get_files_info",
        "description": "Lists files in a specified directory relative to the working directory, providing file size and directory status",
        "parameters": {
            "type": "object",
            "properties": {
                "directory": {
                    "type": "string",
                    "description": "Directory path to list files from, relative to the working directory (default is the working directory itself)",
                },
            },
        },
    },
}


def get_files_info(working_directory: str, directory: str = ".") -> str:
    try:
        # Resolve path and check it stays inside the sandbox.
        target_dir, valid = is_target_valid(working_directory, directory)
        if not valid:
            # Requested path escapes the sandbox -- refuse it.
            return f'Error: Cannot list "{directory}" as it is outside the permitted working directory'

        # Path is safe but must actually be a directory to list.
        if not os.path.isdir(target_dir):
            return f'Error: "{directory}" is not a directory'

        # Build one "- name: file_size=N bytes, is_dir=B" line per entry.
        lines = []
        for name in os.listdir(target_dir):
            # Full path to the entry, needed for size/type lookups.
            entry_path = os.path.join(target_dir, name)
            # Size in bytes.
            file_size = os.path.getsize(entry_path)
            # Whether this entry is itself a directory.
            is_dir = os.path.isdir(entry_path)
            lines.append(f"- {name}: file_size={file_size} bytes, is_dir={is_dir}")

        # Join the lines into a single multi-line string.
        return "\n".join(lines)
    except Exception as e:
        # Any stdlib error becomes a returned string, never a raised exception.
        return f"Error: {e}"
