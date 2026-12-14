## Real costs and memory

Each element enters and leaves once. Keep the window's aggregate instead of recomputing it. With floating point, repeated add and subtract drifts, so recompute occasionally in long-running streams.

## Where it is used

Moving averages, rate limits and rolling metrics. A stream needs only the window in memory.

## A worked example

Largest sum of any three neighbouring values:

```python
def best_window(a, k):
    if k > len(a):
        return None
    total = sum(a[:k])
    best = total
    for i in range(k, len(a)):
        total += a[i] - a[i - k]
        best = max(best, total)
    return best
```

For `[2, 1, 5, 1, 3, 2]` with k = 3, the first window is 8. Sliding adds 1 and drops 2, giving 7; then adds 3 and drops 1, giving 9; then adds 2 and drops 5, giving 6. The best is 9. Recomputing each window costs O(n × k), about a hundred million steps for n = 100,000 and k = 1,000. Sliding costs 100,000.

The same frame works for any measure that can be updated in constant time when one item joins and one leaves: a sum, a count of vowels, a count of odd numbers or a frequency table.

A maximum is different. When the largest value leaves, you cannot recover the next largest from a single number. Keep a deque of indexes whose values decrease: pop smaller values from the back before adding, drop the front when it leaves the window, and the front is always the maximum. Each index enters and leaves once, so it stays O(n).

## Common mistakes

- Off-by-one on the outgoing element: it is `a[i - k]`.
- Recording the best before the window is full.
- Starting `best` at 0, which is wrong when every value is negative.
- Not handling k larger than the array.
- Using `heapq` for the window maximum without discarding stale entries.

## What interviewers probe

State why the work is O(n): each element is added once and removed once. Expect the follow-up of a stream with no fixed end: keep a ring buffer of the last k values and the running total. With floating-point values, repeated add and subtract drifts, so recompute now and then. In systems this is a moving average or a rate limit over the last minute, where time-based windows drop entries by timestamp instead of by count.

## Check yourself

**How many windows of size k are there in n items?** n − k + 1. Saying it aloud is a quick check on your loop bounds.

**When does a fixed window not apply?** When the length is what you are looking for, such as the shortest subarray with a sum of at least S. That is a variable window.

## Practice problems

1. **Maximum average subarray of length k.** Keep the sum, and divide once at the end rather than on every step.
2. **Count vowels in every window.** Add one when the entering character is a vowel and subtract one when the leaving one is.
3. **Contains a duplicate within k positions.** Keep a set of the last k values; if the new value is already there, answer yes, then drop the value that fell out.
4. **Permutation in a string.** A fixed window the length of the pattern, with character counts compared as it moves.
5. **Sliding window maximum.** The deque of indexes described above. Trace `[1, 3, -1, -3, 5, 3, 6, 7]` with k = 3 by hand; the output is `[3, 3, 5, 5, 6, 7]`.

For the deque, state the invariant: its values decrease from front to back, and every index in it lies inside the current window. A value behind a larger, newer one can never be the maximum again, because the newer one will outlive it.

Test k equal to 1, which should return the input itself, k equal to the length, which gives one window, and negative values. A common slip is producing output before the first window is complete: start recording only when `i >= k - 1`.

Say the space used: O(1) for a running sum, O(k) for the set or deque, and O(alphabet) for counts.

## Before you move on

Say what leaves and what enters on each step, in that order, and what you store about the window.
