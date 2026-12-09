# Sprint 3 – Checkout, Payment and Inventory Integration

## 1. Overview

For Sprint 3, we integrated the two main functionalities developed during Sprint 2 for **Use Case 2: Customer Multi-Vendor Order, Checkout and Payment**.

The aim was to create a working end-to-end marketplace process using Camunda, connecting customer checkout, simulated payment processing and inventory management.

**Group responsibilities:**
- **Omar:** Process integration, inventory implementation and testing.
- **Chetan:** Multi-vendor checkout and order management.
- **Abdul:** Simulated payment processing and order confirmation.

## 2. Integration

The checkout and payment processes were connected using a **Camunda Call Activity**.

The integrated workflow follows these steps:

1. Customer starts checkout with a shopping basket.
2. The system loads current stock from the inventory database.
3. Product availability is validated.
4. Unavailable items can be removed, or the order can be cancelled.
5. The customer selects delivery or collection.
6. The system creates producer-specific orders and calculates the total.
7. The customer reviews and confirms the order.
8. Camunda calls the simulated payment process.
9. After successful payment, inventory quantities are updated.
10. Producer and customer confirmations are generated within the simulated workflow.

Payment is simulated; no real payment gateway or financial transaction is used.

## 3. Inventory Implementation

A Python inventory worker was developed using the Camunda Orchestration SDK.

It handles two Service Tasks:

| Service Task | Job Type | Responsibility |
|---|---|---|
| Load Current Stock | `load-stock` | Reads the latest inventory quantities from SQLite |
| Update Inventory | `update-inventory` | Deducts purchased quantities after successful payment |

### SQLite Database

Inventory is stored locally in `inventory.db`.

The database provides:
- Persistent product quantities.
- Stock checks during checkout.
- Inventory deductions after successful payment.
- Protection against processing the same paid order twice.
- Transactional updates to prevent partial deductions when stock is insufficient.

The `stock.json` file provides initial stock values when the database is first created.

The local database is excluded from GitHub using `.gitignore`.

## 4. Testing

The following scenarios were tested during integration:

| Test | Expected Result | Outcome |
|---|---|---|
| Successful payment | Inventory decreases | Passed |
| Declined payment | Inventory remains unchanged | Passed |
| Duplicate-order processing | Stock is not deducted twice | Passed |
| Live stock loading | Checkout reads SQLite quantities | Passed |
| Insufficient stock | Unavailable items are detected | Passed |
| Order cancellation | Inventory remains unchanged | Passed |
| Remove unavailable items | Remaining products stay in the basket | Passed |
| Inventory revalidation | Latest stock is loaded again | Passed |
| Complete checkout and payment | Processes finish successfully | Passed |

Testing was performed using Camunda Modeler, Tasklist, Operate, Python worker logs and SQLite database queries.

## 5. Project Files

```text
Sprint-3/
├── .gitignore
├── README.md
├── Integration/
│   ├── checkout_integrated.bpmn
│   └── payment_inventory_integrated.bpmn
└── Inventory/
    ├── inventory_worker.py
    ├── inventory_service.py
    ├── stock.json
    ├── test_inventory.py
    └── test_duplicate.py
```

## 6. Running the Integration

### Requirements

- Camunda 8 local environment
- Camunda Modeler
- Python
- Camunda Orchestration SDK 10.0.0

Install the SDK:

```powershell
python -m pip install camunda-orchestration-sdk==10.0.0
```

### Running the Workflow

1. Start the local Camunda environment.
2. Deploy both integrated BPMN files.
3. Deploy the required Camunda Forms from Sprint 2.
4. Start the inventory worker from the repository root:

```powershell
python Sprint-3\Inventory\inventory_worker.py
```

5. Start the `checkout_order` process with a shopping basket containing `customerEmail` and `basket`.
6. Complete checkout and simulated payment tasks in Camunda Tasklist.
7. Monitor process execution in Camunda Operate.

The checkout process loads stock automatically, so the starting variables do not need a manually supplied `stock` value.

For successful simulated payment, the test card `4242 4242 4242 4242` can be used.

### Checking Inventory

From the repository root:

```powershell
python -c "import sqlite3; db=sqlite3.connect('Sprint-3/Inventory/inventory.db'); print(db.execute('SELECT * FROM stock').fetchall()); db.close()"
```

## 7. Limitations and Future Improvements

This implementation is a functional prototype.

- Payments are simulated.
- Producer and customer notifications are represented within the BPMN workflow rather than delivered through external messaging services.
- SQLite is used as a local inventory database.
- A customer-facing recovery path could be added for stock becoming unavailable between checkout and payment.
- Further automated end-to-end testing could improve reliability.

## 8. Conclusion

Sprint 3 successfully connected checkout, simulated payment and persistent inventory management into one working Camunda workflow.

The integration supports successful orders, declined payments, unavailable products, cancellations, duplicate-order protection and stock revalidation.

The completed implementation demonstrates how BPMN processes, user tasks, Python service workers and a database can work together in a multi-vendor marketplace.