## Recipe

1. State the answer as a number: speed, capacity, days, distance.
2. Write `feasible(x)`, usually a greedy pass in O(n).
3. Check monotonicity: if x works, does x+1 work?
4. Pick bounds that certainly contain the answer and run lower-bound.

## Signals

"Minimise the largest…", "maximise the smallest…", "smallest capacity such that…".

## Real-world echo

Capacity planning does the same: load-test at a replica count, decide pass or fail, and search for the smallest fleet that meets the SLO.
