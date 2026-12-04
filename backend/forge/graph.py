import ast
from pathlib import Path

import networkx as nx

from .models import Edge, Node, RepoGraph


IGNORED = {".git", ".venv", "__pycache__", ".pytest_cache", "build", "dist"}
DEFINITIONS = (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)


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
    for path in python_files(root):
        relative = path.relative_to(root)
        parts = list(relative.with_suffix("").parts)
        if parts[0] == "src":
            parts.pop(0)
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
