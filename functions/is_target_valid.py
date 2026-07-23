import os


def is_target_valid(working_directory: str, path: str = ".") -> tuple[str, bool]:
    """Resolve `path` inside `working_directory` and check it stays in the sandbox.

    Returns (target, valid): the normalized absolute target path, and True only
    if it is inside (or equal to) the working directory.
    """
    # Absolute path of the working directory (the sandbox root we allow).
    abs_path = os.path.abspath(working_directory)
    # Join working dir + requested path, then normpath to resolve ".." etc.
    target = os.path.normpath(os.path.join(abs_path, path))
    # True only if target is inside (or equal to) the working directory.
    valid = os.path.commonpath([abs_path, target]) == abs_path
    return target, valid
