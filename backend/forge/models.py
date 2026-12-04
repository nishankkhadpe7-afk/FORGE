from typing import Literal

from pydantic import BaseModel


class Baseline(BaseModel):
    tests_total: int
    tests_passed: int
    tests_failed: int
    duration_s: float


class Stats(BaseModel):
    files: int
    functions: int
    classes: int


class Repo(BaseModel):
    id: str
    name: str
    source: str
    base_commit: str | None
    language: str
    status: Literal["ingesting", "ready", "baseline_failed", "error"]
    baseline: Baseline | None
    stats: Stats | None
    created_at: str


class Node(BaseModel):
    id: str
    label: str
    kind: Literal["module", "class", "function"]
    file: str
    centrality: float = 0


class Edge(BaseModel):
    source: str
    target: str
    kind: Literal["imports", "calls", "contains"]


class RepoGraph(BaseModel):
    nodes: list[Node]
    edges: list[Edge]
