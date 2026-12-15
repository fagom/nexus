## Real costs and memory

Library sorts are highly tuned and adaptive; write your own only to learn. Merge sort is stable and needs extra space; quicksort works in place with a poor worst case that real implementations guard against. Comparing long strings or computing keys can dominate. Data larger than memory needs an external merge sort using disk.

## Where it is used

Index building, merge joins, ordering results with a tie-breaker for stable pagination, and compaction in storage engines.

## A worked example

```python
def merge_sort(a):
    if len(a) <= 1:
        return a
    mid = len(a) // 2
    left, right = merge_sort(a[:mid]), merge_sort(a[mid:])
    out, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            out.append(left[i]); i += 1
        else:
            out.append(right[j]); j += 1
    return out + left[i:] + right[j:]
```

The `<=` keeps equal elements in their original order. The same merge can count inversions: whenever an item is taken from the right, add the number of items still waiting on the left.

In real code you call the library:

```python
people.sort(key=lambda p: (-p.score, p.name))
```

Python's Timsort is stable, O(n log n) in the worst case and close to O(n) on partly ordered data.

## Comparing the algorithms

| Sort | Average | Worst | Extra space | Stable |
|---|---|---|---|---|
| Insertion | n² | n² | 1 | yes |
| Merge | n log n | n log n | n | yes |
| Quick | n log n | n² | log n | no |
| Heap | n log n | n log n | 1 | no |
| Counting | n + k | n + k | n + k | yes |

Insertion sort is excellent for tiny or nearly sorted inputs, which is why libraries use it for short runs.

## Common mistakes

- Sorting inside a loop.
- A comparison that is not consistent.
- Forgetting that `sort` returns `None`.
- Losing original positions when they are needed.
- Sorting strings of numbers, where `"10"` precedes `"9"`.

## What interviewers probe

Why can comparison sorts not beat n log n? There are n! orderings and each comparison halves the possibilities at best. Explain quicksort's pivot and why a random one protects against bad inputs. For data larger than memory, describe external merge sort: sort chunks, write them to disk, then merge with a heap. Then ask yourself whether sorting is needed at all: top k, a median or a set membership test can each be done more cheaply.

## Check yourself

**Why does stability matter?** It lets you sort by a secondary key first and the primary key second.

**When does sorting unlock a simpler algorithm?** Pairs with two pointers, interval merging, binary search and grouping equal values all depend on it.

## Practice problems

1. **Implement merge sort and quicksort,** and test them against the built-in sort on random lists.
2. **Sort colours** in one pass.
3. **K-th largest** with quickselect.
4. **Largest number** formed from a list: order strings by comparing `a + b` with `b + a`, using `functools.cmp_to_key`.
5. **Count inversions** during a merge.
6. **Sort a linked list** with merge sort.
7. **Custom sort string.** Count characters, then emit them in the given order.
8. **Maximum gap** between neighbours after sorting, in linear time with buckets.

Comparing with the library on thousands of random inputs, including empty lists and many duplicates, is the fastest way to find boundary errors in your own sort.

Say which properties you need before choosing: stability, worst-case guarantee, memory, or partial order only. “I need the ten largest of a million” calls for a heap, not a sort.

Test already sorted and reverse sorted input against your quicksort. With a fixed pivot they show quadratic behaviour and may exceed the recursion limit, which is a convincing demonstration of why the pivot is chosen at random.
