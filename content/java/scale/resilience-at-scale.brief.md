### What this is about
An overloaded service should do less work, not collapse. Callers can reject some requests themselves when the server keeps refusing, and the server should serve the important ones first.

### What you need to know
- Reject probability: `max(0, (requests − k × accepts) / (requests + 1))`.
- While most requests are accepted it is 0.
- Criticality 0 is the most important.
- A request past its **deadline** is not worth serving.

### What you'll do
Run the first cell to see the probability rise. Then do the task.

## Task 1
- `Throttle.rejectProbability(requests, accepts, k)`: the formula above, as a `double`.
- `Shedder.admit(queue, capacity, now)`: drop requests with `deadline <= now`, order by criticality (arrival order for ties) and **return** the first `capacity` ids.
