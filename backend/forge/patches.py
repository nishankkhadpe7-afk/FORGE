import ast
import difflib
import subprocess
from pathlib import Path

from .python_layout import import_roots
from .runner import safe_path


def unified_patch(root: Path, changes: dict[str, str]) -> str:
    chunks = []
    for name, replacement in sorted(changes.items()):
        path = safe_path(root, name)
        exists = path.exists()
        original = path.read_bytes().decode("utf-8") if exists else ""
        replacement = replacement.replace("\r\n", "\n")
        newline = "\r\n" if "\r\n" in original else "\n"
        if replacement and not replacement.endswith("\n"):
            replacement += "\n"
        replacement = replacement.replace("\n", newline)
        for line in difflib.unified_diff(
            original.splitlines(keepends=True), replacement.splitlines(keepends=True),
            fromfile=f"a/{name}" if exists else "/dev/null", tofile=f"b/{name}",
        ):
            chunks.append(line if line.endswith("\n") else line + "\n\\ No newline at end of file\n")
    return "".join(chunks)


def apply_patch(location, patch, timeout=120):
    subprocess.run(["git", "apply", "--whitespace=nowarn", "-"], cwd=location,
                   input=patch.encode("utf-8"), capture_output=True, check=True, timeout=timeout)


def module_source(root, module):
    dotted = module.replace(".", "/")
    for prefix in import_roots(root):
        for suffix in (".py", "/__init__.py"):
            name = (Path(prefix) / (dotted + suffix)).as_posix()
            path = safe_path(root, name)
            if path.is_file():
                return name, path.read_text(encoding="utf-8")
    raise ValueError(f"Reference module does not resolve to a Python file: {module}")


def symbol_node(tree, name):
    parts = name.split(".")
    node = tree
    for part in parts:
        node = next((child for child in node.body
                     if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                     and child.name == part), None)
        if node is None:
            raise ValueError(f"Reference symbol definition was not found: {name}")
    return node
