$body = @'
{
  "processDefinitionId": "checkout_order",
  "variables": {
    "customerEmail": "test@example.com",
    "basket": [
      {"productId": "egg", "name": "Free-range eggs (6)", "producerId": "P1", "producerName": "Farm A", "price": 3.5, "qty": 2},
      {"productId": "milk", "name": "Whole milk 1L", "producerId": "P2", "producerName": "Farm B", "price": 1.2, "qty": 1}
    ]
  }
}
'@

Invoke-RestMethod -Method Post -Uri "http://localhost:8080/v2/process-instances" `
  -ContentType "application/json" -Body $body