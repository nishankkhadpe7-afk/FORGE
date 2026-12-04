from jsonschema import Draft202012Validator

from .ingest import git
from .runner import run_tests


def gate(gates, identifier, passed, detail):
    gates.append({"id": identifier, "status": "pass" if passed else "fail", "detail": detail})
    if not passed:
        raise ValueError(detail)


def check_spec(gates, document, schema):
    errors = sorted(Draft202012Validator(schema).iter_errors(document), key=str)
    gate(gates, "G01", not errors, errors[0].message if errors else "Task spec conforms to the JSON schema")
    symbols = document["interface"]["symbols"]
    keys = {(symbol["module"], symbol["name"]) for symbol in symbols}
    explicit = len(keys) == len(symbols) and all(symbol["signature"].strip() for symbol in symbols)
    gate(gates, "G02", explicit, "Interface declares unique symbols with explicit signatures")
    open_flags = [flag["id"] for flag in document["ambiguity_flags"] if not flag["resolved"] or not flag["resolution"].strip()]
    gate(gates, "G03", not open_flags, f"Unresolved flags: {', '.join(open_flags)}" if open_flags else "All ambiguity flags resolved")


def check_base(gates, checkout, base_commit):
    actual = git("-C", str(checkout), "rev-parse", "HEAD")
    gate(gates, "G04", bool(base_commit and actual == base_commit), f"Checkout HEAD: {actual}")


def verify_reference(gates, checkout, patch, symbols, report_path=None):
    checks = [(symbol.module, symbol.name, symbol.kind) for symbol in symbols]
    if not checks:
        gate(gates, "G05", False, "No reference contract symbols were provided to verify")
    test = f"""from importlib import import_module
from inspect import isclass

import pytest


@pytest.mark.parametrize("module,name,kind", {checks!r})
def test_contract_symbol(module, name, kind):
    owner = None
    value = import_module(module)
    for part in name.split("."):
        owner, value = value, getattr(value, part)
    if kind == "class":
        assert isclass(value)
    elif kind == "method":
        assert isclass(owner) and callable(value)
    else:
        assert callable(value)
"""
    name = "test_forge_reference_contract.py"
    if (checkout / name).exists():
        raise ValueError("Repository already contains the reference check path")
    result = run_tests(checkout, patch=patch, extra_tests={name: test}, select=name, report_path=report_path)
    passed = sum(case.status == "passed" for case in result.cases)
    success = result.passed and passed == len(checks) and len(result.cases) == len(checks)
    detail = f"Resolved {passed}/{len(checks)} reference contract symbols (isolation: {result.isolation})"
    if not success:
        detail += f"\nReference symbol check failed: {result.failure_kind or 'incomplete check'}\n{result.output[-2000:]}"
    gate(gates, "G05", success, detail)
