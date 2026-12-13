## The invariant

The stack holds indices whose answer is unknown, with values in sorted order. A new value resolves every item it beats, and those are exactly the ones on top.

## Why O(n)

Each index is pushed once and popped at most once.

## Which direction

| Want | Stack keeps | Pop while |
|---|---|---|
| next greater | decreasing | new > top |
| next smaller | increasing | new < top |

The **previous** greater or smaller element is whatever remains on top just before you push.

## Largest rectangle in a histogram

With an increasing stack, popping a bar reveals its limits: the current index on the right and the new top on the left. Add a zero-height sentinel to flush the stack at the end.
