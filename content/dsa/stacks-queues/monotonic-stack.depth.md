## Real costs and memory

Each element is pushed and popped at most once, so the total is linear even though one step may pop many. Worst case the stack holds everything.

## Where it is used

Next-greater queries in price data, histogram areas and pruning dominated candidates.

## A worked example

For each day, how many days until a warmer one:

```python
def warmer(temps):
    out = [0] * len(temps)
    waiting = []                      # indexes, temperatures decreasing
    for i, t in enumerate(temps):
        while waiting and temps[waiting[-1]] < t:
            j = waiting.pop()
            out[j] = i - j
        waiting.append(i)
    return out
```

On `[73, 74, 75, 71, 69, 72, 76]`, 74 resolves 73 and 75 resolves 74. Then 71 and 69 wait. The 72 resolves 69 after one day and 71 after two, and 76 resolves 72 and 75. Days still on the stack never get warmer and keep 0.

The stack holds items that have not yet found their answer. A new value answers all the smaller ones on top at once, and those can never be needed again. Each index is pushed once and popped at most once, so the total is O(n), even with a loop inside the loop.

Turning the comparison round gives the next smaller element, and reading the stack top after popping gives the previous one.

## Common mistakes

- Storing values when distances or widths need indexes.
- Choosing `<` or `<=` without thinking about equal values.
- Forgetting the items left on the stack at the end. A sentinel value of 0 or infinity appended to the input can flush them.
- Using it where a simple running maximum would do.

## What interviewers probe

The classic hard case is the largest rectangle in a histogram: keep an increasing stack, and when a shorter bar arrives, each popped bar's rectangle extends from the new top to the current index. Trapping rain water and stock span use the same idea. The cue is “next greater”, “previous smaller” or “how far can this extend”.

Explain the amortised argument clearly, since interviewers often challenge the nested loop. For a circular array, iterate twice over the indexes modulo n and only push during the first pass.

## Check yourself

**Why can popped elements be thrown away?** The new value is at least as close to every future position and at least as good, so it dominates them.

**What does the stack look like on a strictly falling input?** It holds every index, the worst case for memory, O(n).

## Practice problems

1. **Next greater element.** The base form, resolving smaller values as a larger one arrives.
2. **Daily temperatures.** The same with distances.
3. **Next greater in a circular array.** Loop over twice the length, using `i % n`.
4. **Stock span.** How many consecutive earlier days had a price not above today's: keep a decreasing stack.
5. **Largest rectangle in a histogram.** When a shorter bar arrives, pop and compute height times the width between the new top and the current index. Append a zero to flush.
6. **Maximal rectangle in a binary matrix.** Build a histogram of consecutive ones for each row and reuse problem 5.
7. **Sum of subarray minimums.** For each element, count how far it remains the minimum on both sides and multiply.

Decide three things before writing: whether the stack holds indexes or values, whether it increases or decreases from bottom to top, and whether equal values pop. For the counting problem, make one side strict and the other not, so that equal minimums are not counted twice.

Trace a strictly increasing input, a strictly decreasing one and one with all values equal. They exercise the empty stack, the full stack and the tie rule. State O(n) and justify it: each index is pushed once and popped at most once.

## Before you move on

Explain what it means for an index to still be on the stack: nothing that answers it has appeared yet.

## In one minute

Keep unanswered indexes in order and resolve them as soon as a value answers them.
