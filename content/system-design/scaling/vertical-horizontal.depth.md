## Decisions and trade-offs

- **Bigger machine first** is often right: no code changes and no distributed failure modes, up to a ceiling and with one thing to lose.
- **Many small or a few large instances:** small ones isolate failures and scale in fine steps; large ones use memory and connection pools more efficiently.
- **Autoscale or fixed:** autoscaling saves money on daily curves and reacts too slowly for sudden spikes.

## How it fails

Adding web servers moves the bottleneck to the database, which then receives more connections than it can handle. A hidden piece of local state, such as an in-memory session or a scheduled job on each instance, breaks or duplicates once there are two. Autoscaling on CPU does nothing when instances are waiting on a dependency, and new instances with cold caches can make an overload worse.

## In production

Know the sustainable load of one instance from a test, and scale on a signal that reflects it, such as requests in flight. Keep enough spare capacity to lose a zone or take a rolling deploy. Warm instances before they receive traffic. Set a maximum on autoscaling, both to protect dependencies and to limit the bill from a runaway loop or an attack.
