from decimal import Decimal, ROUND_HALF_UP


def tax(subtotal: Decimal, rate: Decimal) -> Decimal:
    if subtotal < 0 or not Decimal("0") <= rate <= Decimal("1"):
        raise ValueError("Subtotal must be nonnegative and tax rate must be between zero and one")
    return (subtotal * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def total_with_tax(subtotal: Decimal, rate: Decimal) -> Decimal:
    return subtotal + tax(subtotal, rate)
