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

## 9. Individual Contribution – Functionality 2: Simulated Payment and Order Confirmation (Abdul)

### 9.1 Purpose

Functionality 2 receives a validated order from the checkout process (Functionality 1) and completes it: it calculates what each producer receives, collects simulated payment details, handles the payment outcome, creates the order confirmation, passes the purchased items to the inventory update and notifies the producers and the customer.

It is the Camunda process `payment_confirmation` in `Integration/payment_inventory_integrated.bpmn`, started from `checkout_order` through the **Process Simulated Payment** Call Activity. The standalone Sprint 2 version is kept in `Sprint-2/Functionality-2/`.

### 9.2 Data received from Functionality 1

The Call Activity propagates all checkout variables, so the payment process uses:

| Variable | Meaning |
|---|---|
| `orderId` | Order reference created at checkout |
| `totalAmount` | Items for all producers plus the delivery fee |
| `customerEmail` | Recipient of the customer confirmation |
| `producerOrders` | One entry per producer: `producerId`, `producerName`, `subtotal`, `items` |
| `deliveryFee`, `fulfilmentMethod` | Delivery fee for the order and the customer's delivery or collection choice |

If a producer order contains its own `deliveryFee` or `fulfilmentType`, those values are used instead of the order-level ones.

### 9.3 Commission and producer payments

- The marketplace commission is **5% of each producer's item subtotal**, rounded to 2 decimals per producer. `totalCommission` is the sum of these amounts.
- Delivery fees are **not commissioned**. Each producer receives their share of the delivery fee because the producer's farm carries out the delivery.
- Checkout currently produces one order-level delivery fee (£3.50 per producer), so the payment process splits it equally between the producers.
- Each producer's payment is `net = subtotal - commission + delivery fee share`.

Worked example (Farm A: eggs £7.00, Farm B: milk £1.20):

| Fulfilment | Farm A net | Farm B net | Commission | Total paid by customer |
|---|---|---|---|---|
| Home delivery | £10.15 | £4.64 | £0.41 | £15.20 |
| Collection | £6.65 | £1.14 | £0.41 | £8.20 |

In both cases the producer payments plus the commission equal `totalAmount`.

### 9.4 Payment processing

The customer enters simulated card details in the `payment_details` form. No real payment provider is called and no real transaction takes place. The result depends on the card number entered:

| Card number | Result |
|---|---|
| `4242 4242 4242 4242` | Success |
| `4000 0000 0000 0002` | Declined |
| Any other number | Payment service unavailable |

- **Success:** the order confirmation is built, the purchased items are passed to the **Update inventory** task, the producers and the customer are notified, and the order ends as confirmed.
- **Declined:** the attempt is recorded and the customer chooses to retry with another card or cancel (`retry_decision` form). After 3 declines the order is cancelled.
- **Service unavailable:** the attempt is recorded and the process waits for a timer before trying again. After 3 unavailable attempts a **Manual follow-up** task is created for the marketplace administrator and the order is put on hold.

The producer notification includes the order number, the fulfilment type (delivery or collection) and the amount the producer will receive. The customer confirmation includes the order number and total.

### 9.5 Testing

| Test | Expected result | Outcome | Evidence |
|---|---|---|---|
| Successful payment (delivery) | Payment succeeds, producer amounts £10.15 and £4.64, commission £0.41, inventory reduced | Passed | Passed |
| Successful payment (collection) | Producer amounts £6.65 and £1.14, commission £0.41, no delivery fee | Passed | Passed |
| Declined payment | Retry or cancel offered, inventory unchanged | Passed  | Passed  |
| Declined three times | Order cancelled, inventory unchanged | Passed | Passed |
| Service unavailable | Timer retries, then manual follow-up task | Passed | Passed |
| Complete checkout and payment | `checkout_order` calls the payment process and both finish | Passed | Passed |

The test data used for the payment process is in `Sprint-2/Functionality-2/tests/start-test-order.ps1`. Complete orders are started with `Sprint-3/start-checkout.ps1`. Results were checked in Camunda Tasklist and Operate (process path, `allocations`, `totalCommission`, `totalAmount`).

### 9.6 Design decisions

- Commission is calculated on items only, so the marketplace does not take a share of the delivery cost that the farm carries.
- Commission is rounded per producer, so every producer's payment is exact and the total commission always equals the sum of the individual amounts.
- Retry limits (3 declines, 3 unavailable attempts) prevent endless loops. The unavailable path ends in a human task so a failed payment is never lost silently.
- Missing delivery or fulfilment values default to 0 or "unspecified", so the process does not fail if checkout does not provide them.

### 9.7 Limitations

- Payments and notifications are simulated inside the BPMN process; no external messaging or payment services are used.
- Card numbers entered in the form are only for simulation and would never be stored in a real system.
- Checkout provides one order-level delivery choice and delivery fee, so the delivery fee is split equally between producers rather than set per producer.
- Message flows to external participants (payment service, customer, producers) are not modelled.
- Refunds and cancellations after a successful payment are not modelled.

### 9.8 Legal, ethical, social and professional considerations

- **Data protection (GDPR):** the customer email and order details are personal data. The process uses only what it needs and each producer is notified only about their own part of the order.
- **Payment card security (PCI DSS):** real card data must never be kept in process variables or logs. In a real system a certified payment provider would handle card entry and the marketplace would store only a payment reference.
- **Transparency and fairness:** the 5% commission and each producer's payment are calculated in the open, so small local producers can see exactly what they receive. Taking commission only on goods, not on delivery, avoids charging producers for a cost they carry themselves.
- **Consumer protection:** limited retries and clear outcomes for declined or unavailable payments, with a manual follow-up, reduce the risk of customers being left without an order or without information.
- **Professional practice:** the simulated nature of the payment is stated clearly, and the logic is documented so that it can be maintained and reused in Task 2.

### 9.9 Use of generative AI

I used Claude (Anthropic) as a learning and debugging aid for Functionality 2: to explain Camunda and FEEL concepts, to review and correct the FEEL expressions in the script tasks, to prepare test data and test scenarios, to help diagnose deployment and runtime problems, and to help draft this section. I created and tested the process in Camunda Modeler, Tasklist and Operate myself, reviewed all AI-assisted logic, and can explain how each part of the process works.

### 9.10 Contribution record

| Item | Status |
|---|---|
| Payment process (allocation, commission, payment outcomes, retries, manual follow-up) | Done |
| Delivery fee and fulfilment type in producer payments and notifications | Done |
| Order confirmation and producer and customer notifications | Done |
| Connection to checkout (Call Activity) and inventory update | Done, with Omar and Chetan |
| Test cases run with evidence | TODO: complete the table in 9.5 |
