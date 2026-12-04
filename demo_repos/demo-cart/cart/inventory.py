from dataclasses import dataclass, field


@dataclass
class Inventory:
    stock: dict[str, int] = field(default_factory=dict)

    def available(self, sku: str) -> int:
        return self.stock.get(sku, 0)

    def restock(self, sku: str, quantity: int) -> None:
        if quantity <= 0:
            raise ValueError("Restock quantity must be positive")
        self.stock[sku] = self.available(sku) + quantity

    def reserve(self, sku: str, quantity: int) -> None:
        if quantity <= 0 or quantity > self.available(sku):
            raise ValueError("Reservation quantity must be positive and available")
        self.stock[sku] = self.available(sku) - quantity
