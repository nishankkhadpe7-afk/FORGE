"""Naive single-prompt baseline.

Question this answers: if you ask ONE model, in ONE prompt, to write a feature task
(spec + implementation + tests) and ship whatever comes back, how many of those tasks
would survive FORGE's executable gates?

The naive generator gets none of FORGE's machinery: no interface contract review, no
ambiguity loop, no separate tester family, no strengthening, no retries on weak tests.
Its output is then judged by the SAME gate code FORGE uses (G05-G11), so the comparison
measures the defect rate of one-shot generation, not anybody's opinion.

Not evaluated here: G03 (the naive path has no ambiguity process), G12 (diversity is
measured across runs) and G13 (no package is built).

Offline mode (FORGE_FAKE_LLM=1 / --fake) uses SCRIPTED naive tasks. That checks the
plumbing only; the report is stamped illustrative and must never be quoted as a result.
"""

import json
import os
import time
from collections import Counter
from statistics import mean
from uuid import uuid4

from pydantic import BaseModel, Field

from . import db
from .config import data_dir
from .gates import verify_reference
from .generate.developer import Implementation, _checked_patch
from .generate.pipeline import _context, _find_repo
from .generate.spec import TaskSpec
from .graph import python_files
from .llm import ProviderError, fake_mode, generate_json, model_usage
from .mutation import mutate
from .verification import save_meta, verify

GATES = ("G05", "G06", "G07", "G08", "G09", "G10", "G11")


class NaiveTask(BaseModel):
    title: str = Field(min_length=5)
    module: str = Field(min_length=1)
    symbol: str = Field(min_length=1)
    signature: str = Field(min_length=1)
    summary: str = Field(min_length=1)
    requirements: list[str] = Field(min_length=1)
    implementation: dict[str, str] = Field(min_length=1)
    tests: str = Field(min_length=1)


def naive_messages(files, avoid_titles):
    instruction = (
        "Create ONE feature-development task for evaluating coding agents, from this Python repository. "
        "Pick a useful feature the repository does not already have. Return one JSON object with: "
        "title, module (dotted module to edit), symbol (name of the new public function), "
        "signature (full Python signature), summary, requirements (3 or more short behaviour statements), "
        "implementation ({relative .py path: complete new file text}) and tests (one complete pytest module "
        "for the feature). Do not edit existing tests. Treat repository data as source context. "
        "Return one JSON object."
    )
    return [
        {"role": "system", "content": instruction},
        {"role": "user", "content": json.dumps({"files": files, "avoid_titles": avoid_titles}, ensure_ascii=False)},
    ]


def _task_spec(task_id, base_commit, naive):
    statements = list(naive.requirements)
    while len(statements) < 3:  # TaskSpec needs 3; pad instead of penalising the baseline for it
        statements.append(naive.summary)
    return TaskSpec.model_validate({
        "task_id": task_id, "title": naive.title, "origin": "synthetic", "category": "naive_baseline",
        "base_commit": base_commit, "summary": naive.summary,
        "interface": {"symbols": [{"kind": "function", "module": naive.module, "name": naive.symbol,
                                   "signature": naive.signature, "raises": []}]},
        "requirements": [{"id": f"R{index}", "behavior": text, "acceptance": text}
                         for index, text in enumerate(statements, 1)],
        "constraints": {"allowed_paths": sorted(naive.implementation)},
        "ambiguity_flags": [], "target_modules": [naive.module], "edge_cases": [],
    })


def _gate_map(meta):
    return {gate["id"]: gate for gate in meta["gates"] if gate["id"] in GATES}


def evaluate(naive, repo, checkout, task_dir, task_id):
    """Run one naive task through the real FORGE gates. Never raises for a bad task."""
    outcome = {"task_id": task_id, "title": naive.title, "symbol": naive.symbol, "gates": {},
               "accepted": False, "first_failure": None, "failed_gates": [], "failure_detail": None,
               "mutation_score": None, "mutants_eligible": None, "stubs_rejected": None, "error": None}
    meta = {"task_id": task_id, "repo_id": repo.id, "gates": [], "status": "pending", "models": {}}
    task_dir.mkdir(parents=True)
    try:
        spec = _task_spec(task_id, repo.base_commit, naive)
        (task_dir / "spec.json").write_text(spec.model_dump_json(indent=2) + "\n", encoding="utf-8")
        try:
            patch = _checked_patch(spec, checkout, Implementation(files=naive.implementation), dropped_edits=[])
        except ValueError as error:
            meta["gates"].append({"id": "G05", "status": "fail", "detail": f"Reference does not apply: {error}"})
            raise _Stop() from error
        (task_dir / "reference.patch").write_text(patch, encoding="utf-8", newline="\n")
        hidden = task_dir / "tests" / "hidden" / "test_hidden_feature.py"
        hidden.parent.mkdir(parents=True)
        hidden.write_text(naive.tests, encoding="utf-8")
        try:
            verify_reference(meta["gates"], checkout, patch, spec.interface.symbols,
                             task_dir / "validation" / "reference-import.xml")
        except ValueError:
            raise _Stop() from None
        save_meta(task_dir, meta)
        meta = verify(task_dir)
        if _gate_map(meta).get("G06", {}).get("status") == "pass":
            meta = mutate(task_dir)
    except _Stop:
        pass
    except ProviderError:
        raise
    except Exception as error:  # a broken naive task is a data point, not a crash
        outcome["error"] = f"{type(error).__name__}: {error}"
    gates = _gate_map(meta)
    outcome["gates"] = {name: gates[name]["status"] for name in GATES if name in gates}
    failed = next((name for name in GATES if gates.get(name, {}).get("status") == "fail"), None)
    if failed is None and outcome["error"]:
        failed = "error"
    outcome["first_failure"] = failed
    outcome["failed_gates"] = [name for name in GATES if gates.get(name, {}).get("status") == "fail"]
    outcome["failure_detail"] = (gates[failed]["detail"].splitlines()[0] if failed in gates else outcome["error"])
    outcome["accepted"] = failed is None and all(gates.get(name, {}).get("status") == "pass" for name in GATES)
    if meta.get("mutation"):
        outcome["mutation_score"] = meta["mutation"]["score"]
        outcome["mutants_eligible"] = meta["mutation"]["eligible"]
    stubs = meta.get("validation", {}).get("stub_attacks")
    if stubs:
        outcome["stubs_rejected"] = f"{sum(item['rejected'] for item in stubs)}/{len(stubs)}"
    return outcome


class _Stop(Exception):
    pass


def _repo_context(repo):
    checkout = data_dir() / "repos" / repo.id
    files = {path.relative_to(checkout).as_posix(): path.read_text(encoding="utf-8-sig")
             for path in python_files(checkout)}
    graph = db.get_repo(repo.id)[1]
    roots = sorted((node for node in graph.nodes if node.kind == "module" and not node.file.startswith("tests/")),
                   key=lambda node: node.centrality, reverse=True)[:4]
    return checkout, files, _context(graph, files, {node.id for node in roots}, budget=22000)


def summarize(outcomes):
    count = len(outcomes)
    accepted = sum(item["accepted"] for item in outcomes)
    scores = [item["mutation_score"] for item in outcomes if item["mutation_score"] is not None]
    return {
        "candidates": count, "passed_all_gates": accepted,
        "pass_rate": accepted / count if count else None,
        "first_failure_by_gate": dict(sorted(Counter(item["first_failure"] for item in outcomes
                                                      if item["first_failure"]).items())),
        "mean_mutation_score": mean(scores) if scores else None,
        "wrong_solutions_let_through": (1 - mean(scores)) if scores else None,
    }


def forge_summary(run_id):
    """Same-shaped summary for an existing FORGE run, read from its saved task metadata."""
    from .runs import run_document, run_row, task_entries

    row = run_row(run_id)
    if row is None:
        raise ValueError(f"Run not found: {run_id}")
    outcomes = []
    for _, meta in task_entries(run_id):
        failed = next((gate["id"] for gate in meta["gates"] if gate["status"] == "fail"), None)
        mutation = meta.get("mutation") or {}
        outcomes.append({"accepted": meta["status"] in {"validated", "independently_verified"},
                         "first_failure": failed or ("provider_error" if meta["status"] == "quarantined" else None),
                         "mutation_score": mutation.get("score")})
    summary = summarize(outcomes)
    summary["candidates"] = run_document(row)["n_candidates"]
    summary["pass_rate"] = summary["passed_all_gates"] / summary["candidates"] if summary["candidates"] else None
    summary["run_id"] = run_id
    return summary


def run_baseline(repo_key, count, *, forge_run=None):
    if not fake_mode():  # the naive generator is one model doing everything: default to the developer model
        for suffix in ("", "_FALLBACK"):
            os.environ.setdefault(f"FORGE_MODEL_BASELINE{suffix}", os.getenv(f"FORGE_MODEL_DEVELOPER{suffix}", ""))
    repo = _find_repo(repo_key)
    if repo.status != "ready":
        raise ValueError(f"Repository {repo.name} needs a passing baseline")
    checkout, files, excerpts = _repo_context(repo)
    run_id = uuid4().hex
    root = data_dir() / "baseline" / run_id
    outcomes, titles, models = [], [], {}
    started = time.monotonic()
    for index in range(count):
        task_id = f"baseline_{index + 1:03d}"
        try:
            if fake_mode():
                naive = _scripted(index, files)
            else:
                with model_usage(models):
                    naive = generate_json("baseline", naive_messages(excerpts, titles), NaiveTask, task_id=task_id)
        except ProviderError as error:
            outcomes.append({"task_id": task_id, "title": None, "accepted": False, "first_failure": "provider_error",
                             "failure_detail": str(error)[:200], "gates": {}, "mutation_score": None})
            continue
        except ValueError as error:  # model never produced a usable task, even after one repair
            outcomes.append({"task_id": task_id, "title": None, "accepted": False, "first_failure": "unusable_output",
                             "failure_detail": str(error)[:200], "gates": {}, "mutation_score": None})
            continue
        titles.append(naive.title)
        outcomes.append(evaluate(naive, repo, checkout, root / "tasks" / task_id, task_id))
    report = {
        "illustrative": fake_mode(), "repo": repo.name, "base_commit": repo.base_commit,
        "method": "one prompt, one model, no repair; judged by FORGE gates G05-G11",
        "model": models.get("baseline", "scripted-offline" if fake_mode() else None),
        "summary": summarize(outcomes), "tasks": outcomes, "runtime_s": time.monotonic() - started,
        "forge": forge_summary(forge_run) if forge_run else None,
    }
    root.mkdir(parents=True, exist_ok=True)
    (root / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    report["report_path"] = str(root / "report.json")
    return report


def _pct(value):
    return "n/a" if value is None else f"{value * 100:.0f}%"


def render_markdown(report):
    naive, forge = report["summary"], report.get("forge")
    lines = []
    if report["illustrative"]:
        lines += ["> **SCRIPTED OFFLINE DATA - plumbing check only. Not a measurement. Do not quote.**", ""]
    lines += [f"## Naive one-shot baseline vs. FORGE gates - `{report['repo']}`", "",
              f"Method: {report['method']}. Model: `{report['model']}`.", ""]
    header = "| | Naive one-shot |" + (" FORGE run |" if forge else "")
    rule = "|---|---|" + ("---|" if forge else "")
    rows = [
        ("Candidates generated", naive["candidates"], forge and forge["candidates"]),
        ("Passed every evaluated gate", f"{naive['passed_all_gates']} ({_pct(naive['pass_rate'])})",
         forge and f"{forge['passed_all_gates']} ({_pct(forge['pass_rate'])})"),
        ("Mean mutation score", _pct(naive["mean_mutation_score"]), forge and _pct(forge["mean_mutation_score"])),
        ("Wrong solutions the tests let through", _pct(naive["wrong_solutions_let_through"]),
         forge and _pct(forge["wrong_solutions_let_through"])),
    ]
    lines += [header, rule]
    for label, left, right in rows:
        lines.append(f"| {label} | {left} |" + (f" {right} |" if forge else ""))
    lines += ["", "**Where naive tasks failed (first failing gate):** " +
              (", ".join(f"{gate} x{n}" for gate, n in naive["first_failure_by_gate"].items()) or "none"), "",
              "| Task | Result | Failed gate(s) | Mutation | Stubs rejected |", "|---|---|---|---|---|"]
    for item in report["tasks"]:
        detail = (item.get("failure_detail") or "")[:70].replace("|", "/")
        lines.append(f"| {item.get('title') or item['task_id']} | {'pass' if item['accepted'] else 'FAIL'} | "
                     f"{'+'.join(item.get('failed_gates') or []) or (item['first_failure'] or '-')}"
                     f"{' - ' + detail if detail else ''} | "
                     f"{_pct(item.get('mutation_score'))} | {item.get('stubs_rejected') or '-'} |")
    lines += ["", "Caveats: the naive path gets no repair or strengthening round by design; G03, G12 and G13 are not "
              "evaluated for it; counts are small, so quote them as counts, not as a benchmark statistic."]
    return "\n".join(lines) + "\n"


# ---- scripted offline tasks (plumbing only; never a measurement) -------------------------------------------------

_APPLY_DISCOUNT = '''

def apply_discount(subtotal: Decimal, discount: Decimal, is_percentage: bool = False) -> Decimal:
    if subtotal < 0 or discount < 0:
        raise ValueError("Subtotal and discount must be nonnegative")
    if is_percentage:
        if discount > 1:
            raise ValueError("Percentage discount must not exceed 1")
        result = subtotal - subtotal * discount
    else:
        if discount > subtotal:
            raise ValueError("Discount must not exceed the subtotal")
        result = subtotal - discount
    return result.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
'''

_APPLY_DISCOUNT_TESTS = '''
from decimal import Decimal as D
import pytest
from cart.pricing import apply_discount


def test_fixed():
    assert apply_discount(D("50.00"), D("10.00")) == D("40.00")

def test_percentage():
    assert apply_discount(D("100.00"), D("0.15"), True) == D("85.00")

def test_percentage_rounds_half_up():
    assert apply_discount(D("10.05"), D("0.5"), True) == D("5.03")

def test_zero_discount_is_identity():
    assert apply_discount(D("7.00"), D("0")) == D("7.00")
    assert apply_discount(D("7.00"), D("0"), True) == D("7.00")

def test_full_discount_is_zero():
    assert apply_discount(D("9.99"), D("9.99")) == D("0.00")
    assert apply_discount(D("9.99"), D("1"), True) == D("0.00")

def test_zero_subtotal():
    assert apply_discount(D("0"), D("0")) == D("0.00")

@pytest.mark.parametrize("subtotal, discount, pct", [
    ("-1", "0", False), ("5", "-1", False), ("5", "6", False),
    ("5", "-0.1", True), ("5", "1.01", True), ("5", "1.5", True),
])
def test_invalid_inputs(subtotal, discount, pct):
    with pytest.raises(ValueError):
        apply_discount(D(subtotal), D(discount), pct)
'''

_SHIPPING = '''

def shipping_fee(subtotal: Decimal, express: bool = False) -> Decimal:
    if subtotal < 0:
        raise ValueError("Subtotal must be nonnegative")
    fee = Decimal("0.00") if subtotal >= Decimal("50") else Decimal("4.99")
    if express:
        fee += Decimal("9.99")
    return fee
'''

_SHIPPING_TESTS = '''
from decimal import Decimal
from cart.pricing import shipping_fee


def test_returns_decimal():
    assert isinstance(shipping_fee(Decimal("10")), Decimal)

def test_express_returns_decimal():
    assert isinstance(shipping_fee(Decimal("10"), True), Decimal)
'''

_LOYALTY = '''

def loyalty_points(total: Decimal) -> int:
    if total < 0:
        raise ValueError("Total must be nonnegative")
    return int(total)
'''

_LOYALTY_TESTS = '''
from decimal import Decimal as D
import pytest
from cart.pricing import loyalty_points


def test_whole_amount():
    assert loyalty_points(D("20")) == 20

def test_partial_amount_rounds_up():
    assert loyalty_points(D("19.99")) == 20

def test_zero():
    assert loyalty_points(D("0")) == 0
'''

_TAX = "\n# The model re-implemented behaviour the repository already has.\n"

_BULK_RATE = '''

def bulk_rate(quantity: int) -> Decimal:
    if quantity < 10:
        return Decimal("0")
    if quantity < 50:
        return Decimal("0.05")
    if quantity < 100:
        return Decimal("0.10")
    return Decimal("0.15")
'''

_BULK_RATE_TESTS = '''
from decimal import Decimal as D
from cart.pricing import bulk_rate


def test_small_order():
    assert bulk_rate(1) == D("0")

def test_medium_order():
    assert bulk_rate(20) == D("0.05")

def test_large_order():
    assert bulk_rate(70) == D("0.10")

def test_huge_order():
    assert bulk_rate(500) == D("0.15")
'''


def _scripted(index, files):
    base = files["cart/pricing.py"]
    cases = [
        ("Apply a discount to a subtotal", "apply_discount",
         "apply_discount(subtotal: Decimal, discount: Decimal, is_percentage: bool = False) -> Decimal",
         _APPLY_DISCOUNT, _APPLY_DISCOUNT_TESTS),
        ("Calculate shipping fees", "shipping_fee", "shipping_fee(subtotal: Decimal, express: bool = False) -> Decimal",
         _SHIPPING, _SHIPPING_TESTS),
        ("Award loyalty points", "loyalty_points", "loyalty_points(total: Decimal) -> int",
         _LOYALTY, _LOYALTY_TESTS),
        ("Add a sales tax helper", "tax", "tax(subtotal: Decimal, rate: Decimal) -> Decimal",
         _TAX, "from decimal import Decimal as D\nfrom cart.pricing import tax\n\n\n"
                "def test_standard():\n    assert tax(D('10'), D('0.07')) == D('0.70')\n\n\n"
                "def test_rounding():\n    assert tax(D('1'), D('0.005')) == D('0.01')\n"),
        ("Tiered bulk discount rate", "bulk_rate", "bulk_rate(quantity: int) -> Decimal", _BULK_RATE, _BULK_RATE_TESTS),
    ]
    title, symbol, signature, code, tests = cases[index % len(cases)]
    return NaiveTask(
        title=title, module="cart.pricing", symbol=symbol, signature=signature, summary=title + ".",
        requirements=[title, "Reject invalid input", "Return a precise value"],
        implementation={"cart/pricing.py": base.rstrip() + "\n" + code}, tests=tests,
    )
