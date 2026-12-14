## Real costs and memory

Two indices that only move forward give linear time despite the nested loop. The method needs a condition that changes predictably as the window grows; negative numbers break it for sum targets.

## Where it is used

Sessionising events, congestion windows and finding the longest period meeting a condition in logs.

## A worked example

Longest substring with no repeated character:

```python
def longest_unique(s):
    last = {}
    left = best = 0
    for right, ch in enumerate(s):
        if ch in last and last[ch] >= left:
            left = last[ch] + 1
        last[ch] = right
        best = max(best, right - left + 1)
    return best
```

On `abcabcbb`, the window grows to `abc`, length 3. The next `a` was last seen at index 0, so the left edge jumps to 1. This continues and the answer stays 3. The test `last[ch] >= left` matters: in `abba`, the final `a` was seen before the window started, and moving back would be wrong.

The general shape for “longest valid window” is: extend on the right, then shrink from the left while the window is invalid, then record. For “shortest valid window” it flips: extend until valid, then record and shrink while it stays valid.

```python
left = total = 0
best = float("inf")
for right, x in enumerate(a):
    total += x
    while total >= target:
        best = min(best, right - left + 1)
        total -= a[left]; left += 1
```

## Common mistakes

- Using `if` where `while` is needed, so the window stays invalid.
- Recording the answer before restoring validity.
- Using the method on arrays with negative numbers. Adding an element can then lower the sum, so shrinking is no longer justified.
- Forgetting to remove counts that reach zero when the number of distinct keys is the condition.

## What interviewers probe

Explain why it is linear although there is a loop inside a loop: the left edge only moves forward, so across the whole run it moves at most n times. Then state the property that makes the pattern legal: if a window is invalid, every larger window containing it is also invalid, or the mirror of that. When the property fails, use prefix sums with a hash map for an exact sum, or a monotonic deque for shortest sum with negatives.

## Check yourself

**How would you count subarrays with at most k distinct values?** For each right edge, after shrinking, add `right - left + 1`. Exactly k is the count for at most k minus the count for at most k − 1.

## Practice problems

1. **Minimum size subarray with sum at least S,** positive numbers only. Grow, then shrink while the condition holds, recording the length each time.
2. **Longest substring with at most two distinct characters.** Keep counts; while there are three keys, remove from the left and delete keys that reach zero.
3. **Longest run of ones after flipping at most k zeroes.** The window is valid while it holds at most k zeroes, so only one counter is needed.
4. **Fruit into baskets.** Problem 2 in a story: recognising that is the exercise.
5. **Subarray product less than k.** Multiply on entry, divide on exit, and add `right - left + 1` to the count at each step. Handle `k <= 1` separately.
6. **Minimum window substring.** Track how many required characters are still missing.

Before writing, answer two questions. What makes a window valid? Does adding an element only ever move it towards invalid, or only towards valid? If the answer to the second is “it depends”, the pattern does not apply.

Trace the pointers for one example and count the total moves: at most 2n. Then test a string where the whole input is valid, one where nothing is, and a single character. Returning 0 or an empty string when no window qualifies is a detail that is easy to miss and often the first hidden test.

## Before you move on

Be able to write both skeletons, longest and shortest, without looking. The only difference is where the answer is recorded: after the shrinking loop for the longest, inside it for the shortest. Mixing them up gives answers that look nearly right on small examples.
