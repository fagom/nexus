## Real costs and memory

Big-O drops constants that matter in practice. A linear scan of a small array often beats a hash lookup because memory is read in cache lines and the processor predicts the next one. Following pointers costs far more than reading neighbouring elements. Amortised cost hides occasional slow operations, which show up in latency percentiles.

## Where it is used

Deciding whether a query, a loop in a request handler or a batch job will survive ten times the data. Accidental quadratic work, such as a lookup inside a loop, is among the commonest production performance bugs. Some inputs are chosen by attackers to reach the worst case.

## A worked example

```python
def has_pair(a, target):
    for i in range(len(a)):
        for j in range(i + 1, len(a)):
            if a[i] + a[j] == target:
                return True
    return False
```

The inner loop runs n − 1, then n − 2, down to 0 times: n(n − 1)/2 in total. We drop the constant and the smaller term and call it O(n²). Using a set of seen values gives O(n) time and O(n) space.

## Rules for reading code

- Consecutive steps add, and the largest wins: a sort followed by a scan is O(n log n).
- Nested loops multiply.
- A loop that halves or doubles is O(log n).
- A loop whose index only moves forward across the whole run is O(n), even if nested.
- Recursion costs the number of calls times the work in each.
- Hidden costs count: slicing, `in` on a list, string concatenation and `list.index` are all linear.

## Sizes that matter

| n | Practical limit |
|---|---|
| up to 20 | O(2ⁿ) |
| about 500 | O(n³) |
| about 5,000 | O(n²) |
| up to 1,000,000 | O(n log n) |
| larger | O(n) or O(log n) |

Python does roughly tens of millions of simple operations a second, so these are rough guides.

## Common mistakes

- Calling two nested loops O(n²) when the inner one has a fixed size.
- Forgetting the output size.
- Ignoring the recursion stack in space.
- Writing O(n) when there are two independent sizes; say O(m + n) or O(m × n).

## What interviewers probe

State time and space for your solution without being asked, and name what n is. Know the difference between worst, average and amortised: a hash lookup is O(1) on average and O(n) in the worst case; a dynamic array append is O(1) amortised. Then remember that big-O is about growth, not speed. For small inputs a simple O(n²) loop can beat a clever structure, and constant factors such as cache behaviour decide between two O(n) solutions.

## Check yourself

**What is the cost of checking every substring of a string?** There are O(n²) substrings and copying each costs up to n, so O(n³).

**Is O(n + 100n) different from O(n)?** No. Constants are dropped, though they still matter to a stopwatch.

**What is the cost of building a string with `+=` in a loop?** Potentially O(n²); collect parts in a list and join.

## Practice problems

Give the time and space for each before reading the answer.

1. A loop from 1 to n where `i *= 2`: O(log n) time, O(1) space.
2. A loop of n that sorts a list of n each time: O(n² log n).
3. `for i in range(n): for j in range(100)`: O(n), because the inner bound is fixed.
4. Recursion that halves and does O(n) work per level: O(n log n). Halving with O(1) work per call on one side only is O(log n); on both sides it is O(n).
5. Two arrays of sizes m and n compared pairwise: O(m × n).
6. Building every subset of n items: O(n × 2ⁿ).

Then improve one: replace `x in list` inside a loop with a set and say what you paid in memory.

In an interview, state the bound, name the variables, and add the case it describes. “O(n) average, O(n²) if every key collides” is a complete answer.

Measuring helps intuition. Time a quadratic and a linear solution at 1,000, 10,000 and 100,000 items. The quadratic one grows a hundredfold for each tenfold increase, and seeing that once makes the notation concrete. Small inputs can mislead, since fixed overheads dominate until n is large enough.
