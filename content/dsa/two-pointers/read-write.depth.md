## Real costs and memory

In place, one pass, no allocation. Mutating shared input surprises callers, and in managed languages leftover references past the new length keep objects alive unless cleared.

## Where it is used

Compaction in garbage collectors and buffers, deduplicating sorted streams and filtering without copying.

## A worked example

Remove duplicates from a sorted array in place and return the new length:

```python
def dedupe(a):
    write = 0
    for read in range(len(a)):
        if write == 0 or a[read] != a[write - 1]:
            a[write] = a[read]
            write += 1
    return write
```

On `[1, 1, 2, 3, 3, 3]`, index 0 is kept. The next 1 equals the last kept value and is skipped. The 2 is written to position 1, the first 3 to position 2, and the other 3s are skipped. The result is length 3, with `[1, 2, 3]` at the front. Whatever remains beyond that is left-over data the caller must ignore.

The invariant makes it easy to check: `a[0:write]` is always exactly the correct output for `a[0:read]`. It holds before the loop, when both are empty, and each step keeps it true.

Allowing each value twice needs one change: compare with `a[write - 2]`, and keep the first two without a test.

## Common mistakes

- Removing from the list while iterating over it, which skips elements and costs O(n²).
- Returning the array without its new length.
- Comparing with `a[read - 1]`, which has sometimes already been overwritten.
- Writing zeroes into the tail when the order requirement says they should be moved, not just appended, or the reverse.

## What interviewers probe

Be ready to say what stability means here: kept elements stay in their original order because we only copy forward. If order does not matter and removals are rare, swapping the unwanted element with the last one does fewer writes. You may be asked for the three-way partition, the Dutch national flag: three pointers keep regions of 0s, 1s, unknown and 2s, and the middle pointer must not advance after swapping with the right end, because the value that arrived has not been examined.

Connect it to real systems: log compaction, filtering a buffer and compacting memory during garbage collection all move survivors to the front.

## Check yourself

**Why can `write` never overtake `read`?** At most one element is kept for each element read, so writing only ever touches positions already examined.

## Practice problems

1. **Remove element.** Copy forward everything that differs from the value. Return `write`.
2. **Move zeroes.** Copy the non-zero values forward, then fill from `write` to the end with zeroes. The relative order of the others is preserved.
3. **Remove duplicates, allowing two.** Keep `a[read]` when `write < 2` or it differs from `a[write - 2]`. The same line with `k` in place of 2 solves the general case.
4. **String compression.** Read a run of equal characters, write the character and then the digits of its count. The write index stays behind because a run of length n needs at most `1 + len(str(n))` slots.
5. **Sort colours.** Three pointers: values below `low` are 0, above `high` are 2, and `mid` scans. Swap with `high` without advancing `mid`.

A useful habit is to trace the two indexes on paper for five elements and mark which part of the array is final. Then check the boundaries: all elements removed, none removed, and an empty array. If the task returns a length, remember that the tests usually read only that many positions.

In a language with garbage collection, clear references past the new length when the array holds objects, or they stay alive longer than intended. That detail is small, but mentioning it shows you think about the program around the function.

## Before you move on

Write the invariant as a comment above your loop, then check each branch against it. Ask yourself what changes if the order of kept items did not matter: you could swap unwanted items with the end, doing one write per removal instead of one per survivor. Which is better depends on whether removals or survivors are the majority, and saying so shows you weigh the choice.

## In one minute

One index reads, another writes what is kept.
