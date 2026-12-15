### What this is about
A **supervisor** hands each task to the specialist that suits it. You build the routing graph, then handle failures and a spending limit.

### What you need to know
- A compiled graph can be a node inside another (**subgraph**).
- A routing function on `START` picks the node.
- One specialist failing should not stop the rest.
- A **budget** decides when to stop starting new work.

### What you'll do
Run the first cell to see a specialist graph. Then do both tasks.

## Task 1
Build `app`: tasks containing a digit go to node `math`, others to `writer`. The chosen node adds `"<node name>: <task>"` to `notes`, then end.

## Task 2
Write `supervise(tasks, workers, budget)`, tasks being `(kind, payload)` and `workers[kind](payload)` returning `(result, cost)`.
- Once spent cost has reached `budget`, skip the remaining tasks.
- A worker that raises, or an unknown kind, counts as failed.

**Return** `{"results": [...], "failed": [payloads], "skipped": [payloads]}`.
