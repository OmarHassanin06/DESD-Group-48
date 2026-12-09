
import sqlite3
from inventory_worker import DB_FILE, apply_paid_order

# Get the most recently processed order.
with sqlite3.connect(DB_FILE) as db:
    row = db.execute(
        "SELECT order_id FROM processed_orders "
        "ORDER BY rowid DESC LIMIT 1"
    ).fetchone()

    if row is None:
        raise RuntimeError("No processed order found")

    order_id = row[0]

    before = dict(
        db.execute("SELECT product_id, qty FROM stock")
    )

# Try processing the same order again.
producer_orders = [
    {"items": [{"productId": "egg", "qty": 2}]},
    {"items": [{"productId": "milk", "qty": 1}]}
]

result = apply_paid_order(order_id, producer_orders)

with sqlite3.connect(DB_FILE) as db:
    after = dict(
        db.execute("SELECT product_id, qty FROM stock")
    )

print("Stock before:", before)
print("Stock after:", after)
print("Duplicate detected:", result["inventoryAlreadyApplied"])

assert before == after
assert result["inventoryAlreadyApplied"] is True

print("Duplicate-order protection test PASSED!")
