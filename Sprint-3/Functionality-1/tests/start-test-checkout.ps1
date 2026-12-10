# Starts a checkout_order instance for the Sprint 3 Functionality 1 test cases.
# Prerequisite: Camunda 8 Run is running on localhost:8080, the BPMN files and forms are deployed,
# and the inventory worker is running (python Sprint-3\Inventory\inventory_worker.py).
# Usage: .\start-test-checkout.ps1 -Scenario happy | shortfall | unknown
#   happy     - eggs (Farm A) + milk (Farm B), all in stock      -> Tests 1, 3b and 4
#   shortfall - 6 milk requested, only 5 in a fresh inventory.db -> Test 2
#   unknown   - a product that is not in stock at all            -> Test 3a (basket empty)

param(
  [ValidateSet("happy", "shortfall", "unknown")]
  [string]$Scenario = "happy"
)

$egg  = '{"productId": "egg", "name": "Free-range eggs (6)", "producerId": "P1", "producerName": "Farm A", "price": 3.5, "qty": 2}'
$milk = '{"productId": "milk", "name": "Whole milk 1L", "producerId": "P2", "producerName": "Farm B", "price": 1.2, "qty": 1}'

switch ($Scenario) {
  "happy"     { $basket = "[$egg, $milk]" }
  "shortfall" { $basket = "[$egg, " + $milk.Replace('"qty": 1', '"qty": 6') + "]" }
  "unknown"   { $basket = '[{"productId": "cheese", "name": "Farmhouse cheddar", "producerId": "P3", "producerName": "Farm C", "price": 4.0, "qty": 1}]' }
}

$body = @"
{
  "processDefinitionId": "checkout_order",
  "variables": {
    "customerEmail": "test@example.com",
    "basket": $basket
  }
}
"@

Invoke-RestMethod -Method Post `
  -Uri "http://localhost:8080/v2/process-instances" `
  -ContentType "application/json" `
  -Body $body
