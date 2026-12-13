## Shape of the solution

1. Build the state for the first k elements.
2. For each new element: add it, remove the one that fell out, record the answer.

The state can be a sum, a count of characters, a number of distinct values or a deque of candidates. What matters is that **adding and removing are cheap**.

## Signals

"Every k consecutive…", "substring of length k", "moving average", "within the last k events".

## In systems

The same idea powers sliding-window rate limiters and streaming aggregations, where events are bucketed by time and old buckets expire.
