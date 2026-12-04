import ast

from pydantic import BaseModel, Field

from ..fake_llm import EXISTING_SYMBOL
from ..llm import fake_mode, generate_json
from .prompts import propose_prompt


class Candidate(BaseModel):
    title: str
    category: str
    target_module: str
    symbol: str = Field(pattern=r"^[A-Za-z_]\w*$")
    reason: str


class Proposals(BaseModel):
    candidates: list[Candidate] = Field(min_length=3, max_length=5)


def propose(graph, all_files, excerpts, *, task_id=None):
    result = generate_json("creator", propose_prompt(graph, excerpts), Proposals, task_id=task_id)
    existing = set()
    for source in all_files.values():
        try:
            for node in ast.walk(ast.parse(source)):
                if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                    existing.add(node.name)
                elif isinstance(node, ast.Name):
                    existing.add(node.id)
        except SyntaxError:
            continue
    seen = set()
    candidates = []
    for candidate in result.candidates:
        fixture = fake_mode() and candidate.symbol == EXISTING_SYMBOL
        if (fixture or candidate.symbol not in existing) and candidate.symbol not in seen:
            candidates.append(candidate)
            seen.add(candidate.symbol)
    return candidates
