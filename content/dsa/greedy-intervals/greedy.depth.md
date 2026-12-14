## Real costs and memory

Usually a sort plus one pass, cheap in time and memory. The risk is correctness: a greedy choice that is wrong on rare inputs passes the examples. Argue by exchange or compare with brute force on small random cases.

## Where it is used

Scheduling, Huffman coding, connection and load assignment, where near-optimal and fast often beats optimal.

## A worked example

The fewest jumps to the last index:

```python
def min_jumps(a):
    jumps = end = farthest = 0
    for i in range(len(a) - 1):
        farthest = max(farthest, i + a[i])
        if i == end:                 # the current jump is used up
            if farthest == i:
                return -1
            jumps += 1
            end = farthest
    return jumps
```

For `[2, 3, 1, 1, 4]`, the first jump covers indices 1 and 2. Among those, index 1 reaches farthest, to 4, so a second jump finishes. It is a breadth-first search where each level is a contiguous range, so only the range's edge needs storing.

## Proving a greedy choice

The usual argument is an exchange: take any optimal solution, and show that swapping its first choice for the greedy one leaves it just as good. For meeting selection, replacing the first meeting in an optimal schedule with the one that ends earliest can only free more time, so some optimal schedule begins with the greedy choice. Repeat on what remains.

The other common argument is that greedy stays ahead: after each step, its position is at least as good as that of any other strategy, as in the jump example.

If you cannot make either argument, look for a counter-example. With coins 1, 3 and 4 and target 6, taking the largest first gives three coins where two suffice. Dynamic programming is then the safe method.

## Classic patterns

- Sort by end time to keep the most non-overlapping intervals.
- Sort by ratio for the fractional knapsack.
- Track the lowest price so far for a single buy and sell.
- Restart at the next station when the fuel balance goes negative.
- Always merge the two smallest, as in Huffman coding.

## Common mistakes

- Sorting by the wrong key: start time or duration for meeting selection.
- Applying fractional-knapsack logic to whole items.
- Assuming a greedy answer is right because it passed two examples.
- Forgetting the unreachable or impossible case.

## What interviewers probe

State the choice, then why it is safe, then the cost, usually O(n log n) for the sort and O(1) beyond it. Interviewers often ask “what if it were 0/1 knapsack?” to see whether you know when the argument fails. A candidate who says “I suspect greedy, let me try to break it” shows better judgement than one who codes it at once.

## Check yourself

**Why can you restart after the failing gas station?** Every station between the old start and the failure has even less fuel on arrival, so none of them could get further.

**When is greedy preferable even if not optimal?** When an exact answer is too costly and a known approximation is good enough, such as set cover.

## Practice problems

1. **Best time to buy and sell once.** Track the lowest price so far.
2. **Buy and sell many times.** Add every rise.
3. **Jump game** and **jump game II.** Farthest reach, then counting ranges.
4. **Gas station.** If total fuel covers total cost, start after the point where the running balance was lowest.
5. **Assign cookies.** Sort both and give the smallest cookie that satisfies each child.
6. **Partition labels.** Extend the current part to the last occurrence of each letter in it.
7. **Candy distribution.** One pass from the left and one from the right.

For every problem, spend a minute trying to break your rule with a small input before trusting it: three or four items with awkward values are usually enough.

Write the exchange argument in one sentence, for example: “if an optimal answer skips the meeting that ends first, swapping it in keeps the same number of meetings”. If you cannot complete that sentence, consider dynamic programming and say why.

Test empty input, one item, all equal items and a case with no valid answer. Most of these solutions are a sort followed by a single pass, so give O(n log n) and note when the sort can be skipped because the input is already ordered.
