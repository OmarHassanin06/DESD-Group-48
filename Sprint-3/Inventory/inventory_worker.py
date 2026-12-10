
import asyncio
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from camunda_orchestration_sdk import (
    CamundaAsyncClient,
    ConnectedJobContext,
    WorkerConfig,
    JobFailure,
)

# -----------------------------------
# FILE PATHS
# -----------------------------------

FOLDER = Path(__file__).parent
DB_FILE = FOLDER / "inventory.db"
STOCK_FILE = FOLDER / "stock.json"


# -----------------------------------
# DATABASE INITIALISATION
# -----------------------------------

def initialise_database(db):
    """Create inventory tables and initialise stock only once."""

    db.execute("""
        CREATE TABLE IF NOT EXISTS stock (
            product_id TEXT PRIMARY KEY,
            qty INTEGER NOT NULL CHECK (qty >= 0)
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS processed_orders (
            order_id TEXT PRIMARY KEY
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS metadata (
            key TEXT PRIMARY KEY
        )
    """)

    initialized = db.execute(
        "SELECT 1 FROM metadata WHERE key = 'initialized'"
    ).fetchone()

    if initialized:
        return

    existing_count = db.execute(
        "SELECT COUNT(*) FROM stock"
    ).fetchone()[0]

    # Preserve any stock already stored in the database.
    if existing_count == 0:
        initial_stock = json.loads(
            STOCK_FILE.read_text(encoding="utf-8")
        )

        for product_id, qty in initial_stock.items():
            if type(qty) is not int or qty < 0:
                raise ValueError("Invalid initial stock quantity")

            db.execute(
                "INSERT INTO stock VALUES (?, ?)",
                (product_id, qty),
            )

    db.execute(
        "INSERT INTO metadata VALUES ('initialized')"
    )


# -----------------------------------
# READ CURRENT STOCK
# -----------------------------------

def read_current_stock():
    """Retrieve current product quantities from SQLite."""

    with closing(sqlite3.connect(DB_FILE, timeout=30)) as db:
        with db:
            db.execute("BEGIN IMMEDIATE")
            initialise_database(db)

            stock = dict(
                db.execute("SELECT product_id, qty FROM stock")
            )

    return stock


# -----------------------------------
# UPDATE INVENTORY AFTER PAYMENT
# -----------------------------------

def apply_paid_order(order_id, producer_orders):
    """Deduct stock once for each successfully paid order."""

    if not isinstance(order_id, str) or not order_id.strip():
        raise ValueError("Missing or invalid orderId")

    if not isinstance(producer_orders, list):
        raise ValueError("Missing producerOrders")

    required = {}
    items = []

    # Combine purchased quantities across all producers.
    for producer in producer_orders:
        if not isinstance(producer, dict):
            raise ValueError("Invalid producer order")

        for item in producer.get("items", []):
            product_id = item.get("productId")
            qty = item.get("qty")

            if not isinstance(product_id, str) or not product_id:
                raise ValueError("Invalid product ID")

            if type(qty) is not int or qty <= 0:
                raise ValueError("Invalid product quantity")

            required[product_id] = (
                required.get(product_id, 0) + qty
            )

            items.append(item)

    if not required:
        raise ValueError("Order contains no products")

    with closing(sqlite3.connect(DB_FILE, timeout=30)) as db:
        with db:
            # Lock during the stock update.
            db.execute("BEGIN IMMEDIATE")
            initialise_database(db)

            # Check for an already processed order.
            existing = db.execute(
                """
                SELECT 1
                FROM processed_orders
                WHERE order_id = ?
                """,
                (order_id,),
            ).fetchone()

            already_processed = existing is not None

            if not already_processed:

                for product_id, qty in required.items():

                    result = db.execute(
                        """
                        UPDATE stock
                        SET qty = qty - ?
                        WHERE product_id = ?
                          AND qty >= ?
                        """,
                        (qty, product_id, qty),
                    )

                    if result.rowcount != 1:
                        raise ValueError(
                            f"Insufficient stock: {product_id}"
                        )

                # Record successful application.
                db.execute(
                    "INSERT INTO processed_orders VALUES (?)",
                    (order_id,),
                )

            remaining = dict(
                db.execute("SELECT product_id, qty FROM stock")
            )

    return {
        "inventoryUpdated": True,
        "inventoryAlreadyApplied": already_processed,
        "remainingStock": remaining,
        "inventoryUpdate": items,
    }


# -----------------------------------
# CAMUNDA WORKER: LOAD STOCK
# -----------------------------------

async def handle_load_stock(job: ConnectedJobContext):
    """Called by the Load Current Stock Service Task."""

    stock = read_current_stock()

    print("Current stock loaded:", stock, flush=True)

    # Return stock as a Camunda process variable.
    return {
        "stock": stock
    }


# -----------------------------------
# CAMUNDA WORKER: UPDATE INVENTORY
# -----------------------------------

async def handle_inventory(job: ConnectedJobContext):
    """Called by the Update Inventory Service Task."""

    variables = job.variables.to_dict()

    # Print variable names for debugging, not payment details.
    print(
        "Received variable names:",
        sorted(variables.keys()),
        flush=True,
    )

    payment_status = variables.get("paymentStatus")

    # Inventory may only change following successful payment.
    if payment_status != "SUCCESS":
        raise JobFailure(
            message=(
                "Inventory update rejected: "
                f"paymentStatus={payment_status!r}"
            ),
            retries=0,
        )

    order_id = variables.get("orderId")

    # Support a nested order confirmation if present.
    if not order_id:
        confirmation = variables.get("orderConfirmation")

        if isinstance(confirmation, dict):
            order_id = confirmation.get("orderId")

    if not order_id:
        raise JobFailure(
            message=(
                "Missing orderId. Check checkout-to-payment "
                "variable propagation."
            ),
            retries=0,
        )

    producer_orders = variables.get("producerOrders")

    if not isinstance(producer_orders, list):
        raise JobFailure(
            message=(
                "Missing producerOrders. "
                "Check the checkout-to-payment handoff."
            ),
            retries=0,
        )

    try:
        result = apply_paid_order(
            order_id,
            producer_orders,
        )

    except ValueError as error:
        raise JobFailure(
            message=f"Inventory validation failed: {error}",
            retries=0,
        ) from error

    print("Inventory update completed!", flush=True)
    print("Order:", order_id, flush=True)
    print("Remaining stock:", result["remainingStock"], flush=True)

    if result["inventoryAlreadyApplied"]:
        print("Duplicate order detected: no second deduction.")

    return result


# -----------------------------------
# START BOTH CAMUNDA WORKERS
# -----------------------------------

async def main():

    print("Connecting to local Camunda...")

    async with CamundaAsyncClient(
        configuration={
            "CAMUNDA_REST_ADDRESS": "http://localhost:8080/v2",
            "CAMUNDA_AUTH_STRATEGY": "NONE",
        }
    ) as client:

        # Worker 1: Read stock during checkout.
        client.create_job_worker(
            config=WorkerConfig(
                job_type="load-stock",
                job_timeout_milliseconds=30000,
                max_concurrent_jobs=1,
            ),
            callback=handle_load_stock,
        )

        # Worker 2: Update stock after payment.
        client.create_job_worker(
            config=WorkerConfig(
                job_type="update-inventory",
                job_timeout_milliseconds=30000,
                max_concurrent_jobs=1,
            ),
            callback=handle_inventory,
        )

        print("Inventory workers started!")
        print("Listening for load-stock and update-inventory jobs...")

        await client.run_workers()


if __name__ == "__main__":
    asyncio.run(main())
