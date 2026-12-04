from dataclasses import dataclass, field
from decimal import Decimal


@dataclass(frozen=True)
class LineItem:
    sku: str
    unit_price: Decimal
    quantity: int = 1

    def __post_init__(self):
        if not self.sku.strip() or self.quantity <= 0 or self.unit_price < 0:
            raise ValueError("A line requires an SKU, positive quantity and nonnegative price")

    @property
    def subtotal(self) -> Decimal:
        return self.unit_price * self.quantity


@dataclass
class Cart:
    items: list[LineItem] = field(default_factory=list)

    def add(self, item: LineItem) -> None:
        self.items.append(item)

    def remove(self, sku: str) -> None:
        self.items[:] = [item for item in self.items if item.sku != sku]

    @property
    def subtotal(self) -> Decimal:
        return sum((item.subtotal for item in self.items), Decimal("0"))
