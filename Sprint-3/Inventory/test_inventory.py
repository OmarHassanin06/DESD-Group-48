
import json
import tempfile
from pathlib import Path
import inventory_service

items = [
    {"productId": "egg", "qty": 2},
    {"productId": "milk", "qty": 1}
]

# Use temporary stock so testing doesn't alter real stock.json
with tempfile.TemporaryDirectory() as folder:
    inventory_service.STOCK_FILE = Path(folder) / "stock.json"
    inventory_service.STOCK_FILE.write_text(
        json.dumps({"egg": 10, "milk": 5}),
        encoding="utf-8"
    )

    print("Initial stock:", inventory_service.get_stock())

    # Test 1: Declined payment
    result = inventory_service.update_inventory(items, "DECLINED")
    assert result == {"egg": 10, "milk": 5}
    print("Declined payment:", result)

    # Test 2: Successful payment
    result = inventory_service.update_inventory(items, "SUCCESS")
    assert result == {"egg": 8, "milk": 4}
    print("Successful payment:", result)

    # Test 3: Insufficient stock
    try:
        inventory_service.update_inventory(
            [{"productId": "egg", "qty": 20}],
            "SUCCESS"
        )
        raise AssertionError("Should reject insufficient stock")
    except ValueError:
        print("Insufficient stock correctly rejected")

    assert inventory_service.get_stock() == {"egg": 8, "milk": 4}

print("All inventory tests passed!")
