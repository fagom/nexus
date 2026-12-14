### What this is about
The front door of a model platform shared by several teams: who gets in, in what order, and what each team owes. All numbers are simulated.

### What you need to know
- Limits are in **tokens**, since requests differ hugely in size.
- **Fair** scheduling serves whoever has had the least so far, so a heavy team cannot crowd out a light one.
- Each team's own requests stay in order.
- Cost `= tokens × price_per_million / 1,000,000`.

### What you'll do
Run the first cell for six requests from three teams. Then do the four tasks.

## Task 1
Write `admit(requests, limits)`, requests being `{"team", "tokens"}`. In order, accept one if the team's accepted total stays within `limits[team]` (0 if not listed). **Return** `(accepted, rejected)`.

## Task 2
Write `fair_order(requests)`: repeatedly take the next request of the team that has been served the fewest tokens so far (ties by team name). Return the requests in that order.

## Task 3
Write `bill(requests, price_per_million)` returning `{team: cost}`.

## Task 4
A different `fair_order(queue)`, the queue being `(tenant, request_id)` pairs. Serve one request per tenant per round, tenants in order of first appearance. **Return** the ids.
