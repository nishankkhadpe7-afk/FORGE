"""Deterministic model responses for the committed demo cart."""

import re
from textwrap import dedent


EXISTING_SYMBOL = "tax"


FEATURES = {
    "tax": {
        "module": "cart.pricing", "category": "pricing_rule", "title": "Calculate rounded sales tax",
        "edge_cases": ["Zero subtotal", "Half-cent rounding", "Rates outside zero to one"],
        "summary": "Calculate sales tax from a decimal subtotal and rate, rounding half up to cents.",
        "signature": "tax(subtotal: Decimal, rate: Decimal) -> Decimal",
        "body": "# Sales tax is rounded half up to cents.",
        "requirements": [
            ("Multiply the subtotal by the rate", "A subtotal of 10 and rate of 0.07 yield 0.70."),
            ("Round tax half up to cents", "A subtotal of 1 and rate of 0.005 yield 0.01."),
            ("Reject invalid rates and subtotals", "A negative subtotal or rate above one raises ValueError."),
        ],
        "tests": """
        def test_r1_standard_tax():
            assert tax(D("10"), D("0.07")) == D("0.70")
            assert tax(D("0"), D("0.2")) == D("0.00")

        def test_r2_half_up_rounding():
            assert tax(D("1"), D("0.005")) == D("0.01")
            assert tax(D("1"), D("0.004")) == D("0.00")
        """,
        "hidden": """
        @pytest.mark.parametrize("subtotal, rate", [("-1", "0.1"), ("1", "1.01"), ("1", "-0.1")])
        def test_r3_invalid_tax(subtotal, rate):
            with pytest.raises(ValueError):
                tax(D(subtotal), D(rate))
        """,
    },
    "bulk_total": {
        "module": "cart.pricing", "category": "pricing_rule", "title": "Calculate bulk merchandise totals",
        "edge_cases": ["Zero quantity and price", "Quantity exactly at threshold", "Savings equal to price",
                       "Nonpositive threshold", "Negative quantity"],
        "summary": "Apply fixed per-unit savings when the order reaches a bulk threshold.",
        "signature": "bulk_total(unit_price: Decimal, quantity: int, savings: Decimal, threshold: int) -> Decimal",
        "body": """
        def bulk_total(unit_price: Decimal, quantity: int, savings: Decimal, threshold: int) -> Decimal:
            if unit_price < 0 or quantity < 0:
                raise ValueError("Invalid merchandise")
            if savings < 0 or savings > unit_price or threshold <= 0:
                raise ValueError("Invalid bulk terms")
            subtotal = unit_price * quantity
            if quantity >= threshold:
                return subtotal - savings * quantity
            return subtotal
        """,
        "requirements": [
            ("Charge full price below threshold", "With price 5, quantity 3, savings 2, threshold 4, charge 15."),
            ("Apply per-unit savings at and above threshold", "At quantity 4 charge 12 and at quantity 5 charge 15 on the same terms."),
            ("Reject invalid quantities and bulk terms", "Reject negative quantity, savings greater than price, and a nonpositive threshold."),
        ],
        "tests": """
        def test_r1_charge_full_price():
            assert bulk_total(D("5"), 3, D("2"), 4) == D("15")
            assert bulk_total(D("0"), 0, D("0"), 1) == D("0")

        def test_r2_apply_threshold_savings():
            assert bulk_total(D("5"), 4, D("2"), 4) == D("12")
            assert bulk_total(D("5"), 5, D("2"), 4) == D("15")
            assert bulk_total(D("2"), 1, D("2"), 1) == D("0")
        """,
        "hidden": """
        @pytest.mark.parametrize("price,quantity,savings,threshold", [
            ("-1", 1, "0", 1), ("5", -1, "2", 4), ("5", 1, "-1", 4),
            ("5", 1, "6", 4), ("5", 1, "2", 0),
        ])
        def test_r3_invalid_bulk_inputs(price, quantity, savings, threshold):
            with pytest.raises(ValueError):
                bulk_total(D(price), quantity, D(savings), threshold)
        """,
    },
    "available_after_holds": {
        "module": "cart.inventory", "category": "state_management", "title": "Respect inventory holds and safety stock",
        "edge_cases": ["All stock already held", "Reserve equals remaining inventory", "Holds exceed inventory"],
        "summary": "Calculate what can be sold after existing holds and minimum stock are accounted for.",
        "signature": "available_after_holds(on_hand: int, held: int, safety: int) -> int",
        "body": """
        def available_after_holds(on_hand: int, held: int, safety: int) -> int:
            if on_hand < 0 or held < 0 or safety < 0:
                raise ValueError("Stock counts cannot be negative")
            if held > on_hand:
                raise ValueError("Holds exceed stock")
            remaining = on_hand - held
            if remaining <= safety:
                return 0
            return remaining - safety
        """,
        "requirements": [
            ("Subtract holds and safety reserve", "With 12 on hand, 3 held and safety 2, return 7."),
            ("Clamp stock available for sale at zero", "With 4 on hand, 2 held and safety 3, return 0."),
            ("Reject negative counts and oversubscribed holds", "Reject on hand 4 and held 5."),
        ],
        "tests": """
        def test_r1_subtract_hold_and_safety():
            assert available_after_holds(12, 3, 2) == 7
            assert available_after_holds(1, 0, 0) == 1

        def test_r2_safety_reserve():
            assert available_after_holds(4, 2, 3) == 0
            assert available_after_holds(4, 2, 2) == 0
            assert available_after_holds(4, 4, 0) == 0
            assert available_after_holds(0, 0, 0) == 0
        """,
        "hidden": """
        @pytest.mark.parametrize("counts", [(-1, 0, 0), (1, -1, 0), (1, 0, -1), (4, 5, 0)])
        def test_r3_impossible_stock(counts):
            with pytest.raises(ValueError):
                available_after_holds(*counts)
        """,
    },
    "return_credit": {
        "module": "cart.models", "category": "validation", "title": "Determine partial return credits",
        "edge_cases": ["Return all purchased units", "Fee equals merchandise credit", "Return exceeds purchase"],
        "summary": "Determine merchandise credit for returned items after a single handling fee.",
        "signature": "return_credit(unit_price: Decimal, purchased: int, returned: int, fee: Decimal) -> Decimal",
        "body": """
        def return_credit(unit_price: Decimal, purchased: int, returned: int, fee: Decimal) -> Decimal:
            if unit_price < 0 or purchased < 0 or returned < 0 or fee < 0:
                raise ValueError("Return inputs cannot be negative")
            if returned > purchased:
                raise ValueError("Return exceeds purchase")
            gross = unit_price * returned
            if gross <= fee:
                return Decimal("0")
            return gross - fee
        """,
        "requirements": [
            ("Deduct the handling fee once per return", "Two units at 4.75 with a 1.25 fee return 8.25."),
            ("Floor the refund at zero", "One unit worth 2 and a fee of 3 returns zero."),
            ("Reject negative values and returns above the purchase", "Returning four units out of three raises ValueError."),
        ],
        "tests": """
        def test_r1_single_fee():
            assert return_credit(D("4.75"), 3, 2, D("1.25")) == D("8.25")
            assert return_credit(D("4.75"), 3, 3, D("0")) == D("14.25")

        def test_r2_no_negative_credit():
            assert return_credit(D("2"), 1, 1, D("3")) == D("0")
            assert return_credit(D("2"), 1, 1, D("2")) == D("0")
            assert return_credit(D("0"), 0, 0, D("0")) == D("0")
        """,
        "hidden": """
        @pytest.mark.parametrize("price,purchased,returned,fee", [
            ("-1", 1, 0, "0"), ("1", -1, 0, "0"), ("1", 1, -1, "0"),
            ("1", 1, 0, "-1"), ("1", 3, 4, "0"),
        ])
        def test_r3_impossible_returns(price, purchased, returned, fee):
            with pytest.raises(ValueError):
                return_credit(D(price), purchased, returned, D(fee))
        """,
    },
}



def _solve(payload):
    symbol = payload["spec_json"]["interface"]["symbols"][0]["name"]
    solutions = {
        "bulk_total": """
        def bulk_total(unit_price: Decimal, quantity: int, savings: Decimal, threshold: int) -> Decimal:
            if any(value < 0 for value in (unit_price, quantity, savings)):
                raise ValueError("Negative bulk input")
            if threshold < 1 or savings > unit_price:
                raise ValueError("Invalid threshold or savings")
            effective_price = unit_price - savings if threshold <= quantity else unit_price
            return effective_price * quantity
        """,
        "available_after_holds": """
        def available_after_holds(on_hand: int, held: int, safety: int) -> int:
            if min(on_hand, held, safety) < 0:
                raise ValueError("Negative inventory")
            return max(0, on_hand - held - safety)
        """,
    }
    if symbol not in solutions:
        raise ValueError(f"No offline solver fixture for {symbol}")
    [(path, original)] = payload["base_files"].items()
    return {"files": {path: original.rstrip() + "\n\n\n" + dedent(solutions[symbol]).lstrip()}}


def respond(schema, payload, *, role=None):
    if role == "solver":
        return _solve(payload)
    if schema == "Proposals":
        modules = {node["id"] for node in payload["graph"]["nodes"] if node["kind"] == "module"}
        if not {feature["module"] for feature in FEATURES.values()}.issubset(modules):
            raise ValueError("Offline model responses support the demo cart repository")
        return {"candidates": [
            {"title": feature["title"], "category": feature["category"], "target_module": feature["module"],
             "symbol": name, "reason": feature["summary"]} for name, feature in FEATURES.items()
        ]}
    if schema == "TaskSpec":
        name = payload["candidate"]["symbol"]
    else:
        name = payload["spec"]["interface"]["symbols"][0]["name"]
    feature = FEATURES[name]
    module = feature["module"]
    path = module.replace(".", "/") + ".py"
    if schema == "TaskSpec":
        return {
            "task_id": payload["task_id"], "base_commit": payload["base_commit"], "origin": "synthetic",
            "title": feature["title"], "category": feature["category"], "summary": feature["summary"],
            "target_modules": [module], "constraints": {"allowed_paths": [path]},
            "interface": {"symbols": [{"name": name, "module": module, "kind": "function",
                                       "signature": feature["signature"], "raises": ["ValueError"]}]},
            "requirements": [{"id": f"R{index}", "behavior": behavior, "acceptance": acceptance}
                             for index, (behavior, acceptance) in enumerate(feature["requirements"], 1)],
            "ambiguity_flags": [], "edge_cases": feature["edge_cases"],
        }
    if schema == "Implementation":
        return {"files": {path: payload["files"][path].rstrip() + "\n\n\n" + dedent(feature["body"]).lstrip()}}
    if schema == "FeatureTests":
        prefix = f"from decimal import Decimal as D\nimport pytest\nfrom {module} import {name}\n"
        examples = dedent(feature["tests"])
        private = re.sub(r"(def test_r[0-9]+_)", r"\1hidden_", examples)
        visible = "\n".join(
            "\n".join(block.splitlines()[:2]) for block in examples.strip().split("\n\n")
        )
        invalid = dedent(feature["hidden"])
        second_invalid = invalid[invalid.index("def test_r3_"):].replace("test_r3_", "test_r3_additional_", 1)
        boundary_cases = {
            "tax": '("-0.01", "0")',
            "bulk_total": '("1", 1, "1.01", 1)',
            "available_after_holds": '(5, 6, 1)',
            "return_credit": '("2", 3, 4, "1")',
        }
        signature = second_invalid.splitlines()[0]
        arguments = signature[signature.index("(") + 1:signature.index(")")].strip()
        values = boundary_cases[name]
        decorator = f'@pytest.mark.parametrize("{arguments}", [{values}])\n'
        return {"module": prefix + "\n" + visible + "\n" + private + invalid + "\n" + decorator + second_invalid}
    raise ValueError(f"No offline fixture for {schema}")
