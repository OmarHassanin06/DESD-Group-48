# Functionality 1 – Multi-Vendor Checkout (Sprint 3)

**Owner:** Chetan
**Sprint:** 3 (integrated process)
**Use case:** Use Case 2 – Customer Multi-Vendor Order, Checkout and Payment
**Sprint 2 version:** `Sprint-2/Functionality-1/`

## What changed since Sprint 2

| Sprint 2 | Sprint 3 |
|---|---|
| One delivery/collection choice for the whole basket (evaluator feedback) | The customer chooses delivery or collection **per producer**, in a sequential multi-instance sub-process |
| Delivery fee = £3.50 × number of producers | £3.50 for each producer the customer chooses delivery for, £0 for collection |
| `stock` passed in as a start variable | **Load Current Stock** service task (`load-stock`) reads live stock from the inventory worker's SQLite database |
| A product missing from `stock` was not flagged | Products with no stock entry are treated as unavailable (0 in stock) |
| Ended at "Order ready for payment" | **Process Simulated Payment** call activity starts `payment_confirmation` (Functionality 2) |
| Forms did not show which producer or how much stock | Forms show the producer, their items, subtotal, and how many of each unavailable item are in stock |

## Files

The checkout process is kept with the payment process in `Sprint-3/Integration/`, because the two run together as one integrated system. The other paths are relative to `Sprint-3/Functionality-1/`.

| File | What it is |
|---|---|
| `Sprint-3/Integration/checkout_integrated.bpmn` | Executable checkout process (process ID `checkout_order`) |
| `forms/review_unavailable_items.form` | Unavailable items with quantity wanted vs in stock – remove them or cancel |
| `forms/fulfilment_choice.form` | Per-producer header (items, subtotal); delivery with address or collection with time slot, both required |
| `forms/confirm_order.form` | Summary per producer (subtotal, fulfilment, delivery fee) and total – confirm or cancel |
| `tests/start-test-checkout.ps1` | Starts a checkout instance for each test scenario |
| `../Evidence/` | Test screenshots and the exported process diagram (shared with the rest of Sprint 3) |

The forms keep the Sprint 2 form IDs, so the BPMN does not change between versions. Deploy the Sprint 3 forms **after** any Sprint 2 copies, because Camunda uses the latest deployed version of a form ID.

## How the process works

**Pool:** Multi-Vendor Checkout. **Lanes:** Customer (user tasks) and Marketplace System (service, script and gateway steps).

| Step | Element | What happens |
|---|---|---|
| Customer proceeds to checkout | Start event | Starts with `customerEmail` and `basket` |
| Load Current Stock | Service task `load-stock` | Inventory worker returns `stock` from SQLite |
| Check stock availability | Script task | Items with no stock entry or too little stock → `unavailableItems` (each with `inStock`) |
| Stock sufficient? | Exclusive gateway | Nothing unavailable → split order; otherwise → review |
| Review unavailable items | User task | Customer removes the items or cancels |
| Remove unavailable items → Basket empty? | Script task, gateway | Empty → "Order cancelled – basket empty"; otherwise back to **Load Current Stock** to revalidate |
| Split order by producer | Script task | Groups the basket into `rawProducerOrders` (producer, items, subtotal) |
| Process fulfilment per producer | Sequential multi-instance sub-process | For each producer: choose delivery/collection → fee 3.50 or 0. Each run has its own `fulfilmentMethod`, `deliveryAddress`, `collectionSlot`, `deliveryFee`, so choices never overwrite each other. Output: `producerOrders` |
| Calculate order total | Script task | `totalAmount = sum(subtotals) + sum(delivery fees)` |
| Review and confirm order | User task | Customer confirms or cancels ("Order cancelled – by customer") |
| Create order | Script task | `orderId = "ORD-" + timestamp` |
| Process Simulated Payment | Call activity | Starts `payment_confirmation` with all variables; payment and inventory variables are passed back |

## Variable contract with Functionality 2 and the inventory worker

| Variable | Created by | Used by | Structure |
|---|---|---|---|
| `basket` | Start payload | Check stock, Split order | List of `{productId, name, producerId, producerName, price, qty}` |
| `customerEmail` | Start payload | Payment (customer confirmation) | String |
| `stock` | Inventory worker (`load-stock`) | Check stock, Remove unavailable | `{productId: qty}` |
| `producerOrders` | Fulfilment sub-process | Order total, `confirm_order`, payment, inventory worker | List of `{producerId, producerName, items, subtotal, fulfilmentMethod, fulfilmentType, deliveryAddress, collectionSlot, deliveryFee}` |
| `totalAmount` | Calculate order total | `confirm_order`, payment | Number |
| `orderId` | Create order | Payment, inventory worker (duplicate-order key) | String |

`fulfilmentMethod` and `fulfilmentType` hold the same value (`DELIVERY` or `COLLECTION`): checkout uses `fulfilmentMethod`, and the payment process reads `fulfilmentType` for producer payments and notifications.

## How to run

1. Start Camunda 8 Run.
2. Start the inventory worker from the repository root: `python Sprint-3\Inventory\inventory_worker.py` (wait for "Listening for load-stock and update-inventory jobs...").
3. Deploy from Camunda Modeler: both files in `Sprint-3/Integration/` (`checkout_integrated.bpmn` and `payment_inventory_integrated.bpmn`), `payment_details.form` and `retry_decision.form` from `Sprint-2/Functionality-2/forms/`, and finally the three forms in `forms/`.
4. Start a test: `.\Sprint-3\Functionality-1\tests\start-test-checkout.ps1 -Scenario happy`
5. Complete the tasks in Tasklist (`http://localhost:8080/tasklist`) and check variables in Operate (`http://localhost:8080/operate`).

For repeatable stock numbers, stop the worker and delete `Sprint-3/Inventory/inventory.db` before a test run; the worker recreates it from `stock.json` (egg 10, milk 5).

## Test cases

Expected values assume a fresh `inventory.db` (egg 10, milk 5).

| # | Scenario | Steps | Expected result | Status | Evidence |
|---|---|---|---|---|---|
| 1 | Multi-vendor, mixed fulfilment | `-Scenario happy`; Farm A: Delivery; Farm B: Collection; Confirm; card `4242 4242 4242 4242` | `producerOrders` fee 3.5 (Farm A) and 0 (Farm B); `totalAmount` 11.7; payment SUCCESS; stock egg 8, milk 4 | Passed | |
| 2 | Partial stock shortfall | `-Scenario shortfall`; review shows milk "wanted 6, 5 in stock"; Remove and continue; Farm A: Delivery; Confirm | Milk removed; Load Current Stock runs a second time; only one fulfilment task (Farm A); `totalAmount` 10.5 | Passed | |
| 3a | Basket empty | `-Scenario unknown`; review shows cheddar "0 in stock"; Remove and continue | Ends at "Order cancelled – basket empty"; payment not started | Passed | |
| 3b | Cancelled by customer | `-Scenario happy`; any fulfilment; Cancel at review | Ends at "Order cancelled – by customer"; payment not started | Passed | `../Evidence/Screenshot_4.png` |
| 4 | Payment declined, then retry | `-Scenario happy`; Confirm; card `4000 0000 0000 0002`; Retry; card `4242 4242 4242 4242` | First attempt DECLINED, stock unchanged; retry succeeds; stock deducted once | Passed | |
| 5 | Duplicate-order protection | After Test 1: `python Sprint-3\Inventory\test_duplicate.py` | Prints "Duplicate-order protection test PASSED!"; stock unchanged | Passed | |

## Design decisions

- **Sequential multi-instance sub-process:** the customer answers one producer at a time, in a predictable order, and each producer's choice is stored with that producer's order.
- **Per-run variables reset to null:** stops a choice from one producer leaking into the next.
- **Revalidate stock after removing items:** the process loads stock again instead of trusting the removal step, because stock may change while the customer decides.
- **Unknown products are unavailable:** prevents an order reaching payment and then failing at the inventory update.
- **Default flows on every decision gateway:** cancellation is always the safe default.

## Known limitations

- Partial quantities are not offered: if 6 are wanted and 5 are in stock, the item is removed rather than reduced to 5.
- Stock is checked during checkout, not reserved; another order could take the stock before payment, in which case the inventory update raises an incident.
- The customer fulfilment task sits inside the sub-process, which is drawn in the Marketplace System lane.
- Money is shown without fixed decimals in forms (e.g. £3.5).

## Legal, ethical, social and professional considerations

- **GDPR / data minimisation:** an address is collected only for producers the customer chooses delivery for, and a time slot only for collection.
- **Transparency:** the customer sees which items are unavailable and how many are in stock, and the full per-producer cost before confirming.
- **Fairness to producers:** each producer's order, fulfilment method and delivery fee are kept separate, so each farm is paid its own delivery fee.
