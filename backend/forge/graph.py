import ast
from os import walk
from pathlib import Path

import networkx as nx

from .models import Edge, Node, RepoGraph
from .python_layout import import_roots


IGNORED = {".git", ".venv", "__pycache__", ".pytest_cache", "build", "dist"}
DEFINITIONS = (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
JS_EXTENSIONS = {".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts"}


def source_file_graph(root: Path, extensions: set[str]) -> RepoGraph:
    """Inventory source and test files without executing repository code."""
    files = []
    ignored = IGNORED | {"node_modules", "coverage", ".next"}
    for directory, subdirs, names in walk(root):
        subdirs[:] = [name for name in subdirs if name not in ignored]
        for name in names:
            path = Path(directory) / name
            if path.suffix in extensions and not path.is_symlink():
                files.append(path.relative_to(root).as_posix())
    return RepoGraph(
        nodes=[Node(id=file, label=Path(file).name, kind="module", file=file) for file in sorted(files)],
        edges=[],
    )


def python_files(root: Path) -> list[Path]:
    return sorted(
        path for path in root.rglob("*.py")
        if not IGNORED.intersection(path.relative_to(root).parts) and not path.is_symlink()
    )


def build_graph(root: Path) -> RepoGraph:
    nodes = {}
    edges = set()
    modules = {}

    def visit(tree, parent, file):
        for child in ast.iter_child_nodes(tree):
            if isinstance(child, DEFINITIONS):
                child_id = f"{parent}.{child.name}"
                kind = "class" if isinstance(child, ast.ClassDef) else "function"
                nodes[child_id] = Node(id=child_id, label=child.name, kind=kind, file=file)
                edges.add((parent, child_id, "contains"))
                visit(child, child_id, file)
            elif isinstance(child, ast.Call) and isinstance(child.func, ast.Name):
                calls.append((parent, child.func.id))
                visit(child, parent, file)
            else:
                visit(child, parent, file)

    calls = []
    source_roots = sorted((Path(path) for path in import_roots(root)), key=lambda path: len(path.parts),
                          reverse=True)
    for path in python_files(root):
        relative = path.relative_to(root)
        source_root = next(prefix for prefix in source_roots if relative.is_relative_to(prefix))
        parts = list(relative.relative_to(source_root).with_suffix("").parts)
        if parts[-1] == "__init__" and len(parts) > 1:
            parts.pop()
        module = ".".join(parts)
        file = relative.as_posix()
        nodes[module] = Node(id=module, label=module, kind="module", file=file)
        try:
            tree = ast.parse(path.read_bytes(), filename=file)
        except SyntaxError:
            continue
        modules[module] = tree
        visit(tree, module, file)

    for module, tree in modules.items():
        for statement in ast.walk(tree):
            targets = []
            if isinstance(statement, ast.Import):
                targets = [alias.name for alias in statement.names]
            if isinstance(statement, ast.ImportFrom):
                package = module.split(".")
                if not nodes[module].file.endswith("/__init__.py"):
                    package.pop()
                prefix = package[:len(package) - statement.level + 1] if statement.level else []
                target = ".".join(prefix + ([statement.module] if statement.module else []))
                targets = [target, *(f"{target}.{alias.name}" for alias in statement.names)]
            edges.update((module, target, "imports") for target in targets if target in modules and target != module)
    for caller, name in calls:
        scopes = caller.split(".")
        while scopes:
            target = ".".join([*scopes, name])
            if target in nodes and nodes[target].kind in {"function", "class"}:
                edges.add((caller, target, "calls"))
                break
            scopes.pop()

    graph = nx.DiGraph()
    graph.add_nodes_from(nodes)
    graph.add_edges_from((source, target) for source, target, _ in edges)
    for node_id, score in nx.pagerank(graph).items():
        nodes[node_id].centrality = float(score)
    return RepoGraph(
        nodes=list(nodes.values()),
        edges=[Edge(source=source, target=target, kind=kind) for source, target, kind in sorted(edges)],
    )
