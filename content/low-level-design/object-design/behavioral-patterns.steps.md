## 1
Four methods each test `if status == "new"`, `"paid"` or `"shipped"`. Adding `"returned"` means editing all four, and the one you miss fails only in production. The repeated branching is the signal to restructure.

## 2
`Order(pricing=HolidayPricing())` computes its total by calling `pricing.price(self)`. A new rule is a new class or function, tested alone, with no edit to `Order`. In Python a plain function is often enough.

## 3
`Paid.ship()` returns `Shipped()`, while `New.ship()` raises an error. Each state lists its own legal moves, so `order.state = order.state.ship()` cannot skip payment. It is worth it when behaviour differs by state, not for two flags.

## 4
`order.on("paid", send_email)` registers a listener. The order does not know who listens. Decide what happens when one listener fails, since a synchronous call would block or break the payment; a queue or outbox isolates it.

## 5
Each command has `execute` and `undo`; `InsertText(pos, "hi")` undoes by deleting two characters at `pos`. Running one pushes it on the undo stack and clears the redo stack, a detail often forgotten.

## 6
Each handler gets the request and the next handler. Authentication returns 401 itself or calls onwards. This is how web middleware works. Order matters: rate limit before expensive work.

## 7
Interviewers reward “new payment rules arrive monthly, so I isolate them” more than the word Strategy. A pattern added for a change that never comes is only extra reading.
