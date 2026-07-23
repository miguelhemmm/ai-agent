import json
from collections.abc import Callable

from functions.get_files_info import get_files_info, schema_get_files_info
from functions.get_file_content import get_file_content, schema_get_file_content
from functions.run_python_file import run_python_file, schema_run_python_file
from functions.write_file import write_file, schema_write_file

# Every tool schema the LLM is allowed to request.
available_functions = [
    schema_get_files_info,
    schema_get_file_content,
    schema_run_python_file,
    schema_write_file,
]

# Maps the name the LLM uses to the real Python function.
function_map: dict[str, Callable[..., str]] = {
    "get_files_info": get_files_info,
    "get_file_content": get_file_content,
    "run_python_file": run_python_file,
    "write_file": write_file,
}


def call_function(tool_call, verbose: bool = False) -> dict:
    # Name of the requested function and its args (JSON string -> dict).
    function_name = tool_call.function.name
    function_args = json.loads(tool_call.function.arguments or "{}")

    if verbose:
        print(f" - Calling function: {function_name}({function_args})")
    else:
        print(f" - Calling function: {function_name}")

    # Unknown function -> return an error tool message instead of crashing.
    if function_name not in function_map:
        return {
            "role": "tool",
            "tool_call_id": tool_call.id,
            "content": f"Error: Unknown function: {function_name}",
        }

    # Inject the sandbox root ourselves; the LLM never sets this.
    function_args["working_directory"] = "./calculator"

    # Call the real function with the args as keyword arguments.
    result = function_map[function_name](**function_args)

    # Send the string result back to the model, tied to this call's id.
    return {
        "role": "tool",
        "tool_call_id": tool_call.id,
        "content": result,
    }
