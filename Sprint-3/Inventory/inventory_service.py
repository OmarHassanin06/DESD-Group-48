
import json
from pathlib import Path

STOCK_FILE = Path(__file__).with_name("stock.json")


def get_stock():
    """Read current inventory from the JSON file."""
    with open(STOCK_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def check_stock(basket):
    """Check whether all requested products are available."""
    stock = get_stock()

    for item in basket:
        product_id = item["productId"]
        quantity = item["qty"]

        if quantity <= 0 or stock.get(product_id, 0) < quantity:
            return False

    return True


def update_inventory(items, payment_status):
    """Deduct stock only when payment succeeds."""
    stock = get_stock()

    if payment_status != "SUCCESS":
        print("Payment unsuccessful. Inventory unchanged.")
        return stock

    required = {}

    for item in items:
        product_id = item["productId"]
        quantity = item["qty"]

        if not isinstance(quantity, int) or quantity <= 0:
            raise ValueError("Invalid product quantity")

        required[product_id] = required.get(product_id, 0) + quantity

    for product_id, quantity in required.items():
        if stock.get(product_id, 0) < quantity:
            raise ValueError(f"Insufficient stock: {product_id}")

    for product_id, quantity in required.items():
        stock[product_id] -= quantity

    with open(STOCK_FILE, "w", encoding="utf-8") as file:
        json.dump(stock, file, indent=2)

    print("Inventory updated successfully!")
    return stock


if __name__ == "__main__":
    print("Current inventory:")
    print(get_stock())
