from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Symbol(BaseModel):
    kind: Literal["function", "method", "class", "route"]
    module: str = Field(min_length=1)
    name: str = Field(min_length=1)
    signature: str = Field(min_length=1)
    raises: list[str] = Field(default_factory=list)
    doc: str = ""


class Interface(BaseModel):
    symbols: list[Symbol] = Field(min_length=1)


class Requirement(BaseModel):
    id: str = Field(pattern=r"^R[0-9]+$")
    behavior: str = Field(min_length=1)
    acceptance: str = Field(min_length=1)


class Constraints(BaseModel):
    allowed_paths: list[str] = Field(min_length=1)
    protected_paths: list[str] = Field(default_factory=list)
    no_new_dependencies: bool = True


class Ambiguity(BaseModel):
    id: str
    question: str
    resolved: bool
    resolution: str = ""


class TaskSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: str
    title: str = Field(min_length=5)
    origin: Literal["synthetic", "historical"]
    category: str
    base_commit: str
    summary: str = Field(min_length=1)
    interface: Interface
    requirements: list[Requirement] = Field(min_length=3)
    constraints: Constraints
    ambiguity_flags: list[Ambiguity]
    target_modules: list[str] = Field(default_factory=list)
    required_capabilities: list[str] = Field(default_factory=list)
    edge_cases: list[str] = Field(default_factory=list)
