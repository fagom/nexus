## Real costs and memory

Appending is constant on average, but a resize copies everything and briefly needs both buffers, so reserve capacity when the size is known. Inserting at the front moves every element. Contiguous values are very cache friendly; an array of references to scattered objects is not. Row-by-row traversal of a matrix can be several times faster than column-by-column.

## Where it is used

Buffers, database pages, columnar storage and tensors. Ring buffers give a fixed-memory queue in logging and networking.

## A worked example

Rotating an array right by k positions without a second array:

```python
def rotate(a, k):
    n = len(a)
    k %= n
    def reverse(i, j):
        while i < j:
            a[i], a[j] = a[j], a[i]
            i, j = i + 1, j - 1
    reverse(0, n - 1)
    reverse(0, k - 1)
    reverse(k, n - 1)
```

For `[1,2,3,4,5]` and k = 2: reverse all to get `[5,4,3,2,1]`, the first two to get `[4,5,...]`, then the rest to get `[4,5,1,2,3]`. It is O(n) time and O(1) space, while inserting at the front k times would be O(n × k).

## In Python

A `list` is a dynamic array of references. The numbers themselves are separate objects, so it is less compact than a C array. When compactness matters, `array.array` or NumPy stores raw values side by side.

Slicing copies: `a[1:]` costs O(n). A recursive function that slices its input at every step is quietly O(n²). Pass indexes instead.

`[[0] * 3] * 3` creates three references to one row. Use `[[0] * 3 for _ in range(3)]`.

## Common mistakes

- Removing items inside a loop over the same list.
- `x in a` inside a loop, which is a hidden second loop.
- Reading one past the end, or relying on negative indexes by accident.
- Forgetting `k %= n` when k can exceed the length.
- Not handling an empty array.

## What interviewers probe

Give the costs without hesitating: index O(1), append O(1) amortised, insert or delete in the middle O(n), search O(n), or O(log n) if sorted. Then explain amortised: a few appends are expensive, but the average over many is constant. Say why arrays beat linked lists in practice, contiguous memory and the cache, and when they do not, such as constant insertion at a position you already hold.

For two dimensions, row-major order means scanning rows first is much faster than columns first on large matrices.

## Check yourself

**Why double the capacity instead of adding a fixed amount?** Adding a fixed amount makes copies happen every few appends, for O(n²) in total.

**What does `pop(0)` cost?** O(n), because every element shifts. Use a deque for a queue.

**How would you delete all zeroes in one pass?** Copy the other values forward with a write index and truncate the tail.

**When is a linked list still the right choice?** When you hold a node and must remove or splice it in constant time, as in an LRU cache paired with a hash map.

## Practice problems

1. **Running sum** in place.
2. **Rotate an array** by three reversals.
3. **Merge two sorted arrays** into the first, filling from the back.
4. **Find all numbers missing from 1 to n** by marking positions with negation.
5. **First missing positive.** Swap each value into its index, then scan for the first mismatch, O(n) time and O(1) space.
6. **Spiral order of a matrix.** Shrink four boundaries and take care with a single row or column.
7. **Rotate a square matrix** by transposing and reversing each row.

These reward careful index work rather than clever structures. Name your boundaries, say whether each is inclusive, and check them on a two by three example.

Test an empty array, one element, a rotation larger than the length and repeated values. In the swapping problem, guard against a loop that never ends when two equal values try to replace each other: compare with the value already at the destination, not with the index.

State the space honestly. A solution that slices or copies uses O(n) even if it looks in place.
