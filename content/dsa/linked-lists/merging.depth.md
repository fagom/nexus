## Real costs and memory

Merging reads each input once and needs only the current heads, so it works on data far larger than memory. Merging many inputs uses a heap for `O(n log k)`.

## Where it is used

External sorting, combining sorted log files and compaction of sorted tables in log-structured stores.

## A worked example

```python
def merge(a, b):
    dummy = tail = ListNode(0)
    while a and b:
        if a.val <= b.val:
            tail.next, a = a, a.next
        else:
            tail.next, b = b, b.next
        tail = tail.next
    tail.next = a or b
    return dummy.next
```

Merging 1 → 4 → 5 with 2 → 3 → 6 takes 1, 2, 3, 4, 5 and then attaches the remaining 6 in one step. No new nodes are created; existing ones are relinked. The dummy avoids a special case for choosing the first node.

To merge k sorted lists, keep the head of each in a min-heap:

```python
heap = [(node.val, i, node) for i, node in enumerate(lists) if node]
heapq.heapify(heap)
```

Pop the smallest, append it, push its successor. With N nodes in total the cost is O(N log k). The index `i` breaks ties, since nodes themselves cannot be compared.

## Common mistakes

- Forgetting to advance `tail`, which keeps overwriting one link.
- Looping over the remainder instead of attaching it.
- Using `<` and so taking equal elements from the second list first, which loses stability.
- Merging k lists one after another, which costs O(N × k).
- Pushing nodes into a heap without a tie-breaker.

## What interviewers probe

This is the core of merge sort, so expect to sort a linked list: split with slow and fast pointers, sort each half, merge. It needs no random access, which is why merge sort suits lists better than quicksort does.

Compare the two ways of merging k lists: a heap, or pairwise merging in rounds, which also gives O(N log k) and needs no extra structure. Then connect to systems: databases and log-structured stores merge sorted files on disk in exactly this way, reading a small buffer from each, so the data never has to fit in memory. Say that when an interviewer asks how to sort a file larger than RAM.

## Check yourself

**What happens if both inputs share nodes?** Relinking can create a cycle. The function assumes two separate lists, and it is worth stating that assumption.

**Why is the recursive merge risky?** Its depth equals the total length, which overflows the stack for long lists.

## Practice problems

1. **Merge two sorted lists** with a dummy and a tail.
2. **Merge sorted arrays in place,** where the first has spare room at the end. Fill from the back so nothing is overwritten before it is read.
3. **Merge k sorted lists** with a heap.
4. **Sort a linked list** by splitting at the middle and merging.
5. **Partition a list around a value.** Build two lists with two dummies and join them, remembering to end the second one.
6. **Odd and even positions.** The same two-list technique.
7. **Smallest range covering one element from each of k lists.** A heap of front items plus the current maximum.

The dummy node technique appears in all of these. It costs one temporary node and removes every “is this the first one” branch, which is where mistakes usually hide.

When you join lists, set the final `next` to `None` explicitly. In the partition problem, the last node of the larger list may still point to a node in the smaller one, producing a cycle. Test with all elements on one side, equal values and one empty input.

State the cost of each: merging two is O(m + n), merging k is O(N log k), sorting a list is O(n log n) with O(log n) stack. Mention that the merge is stable if ties take from the first list.

## Before you move on

Explain what the tail pointer means at the top of the loop: it is the last node of the merged result so far, and everything behind it is in order.

## In one minute

Use a dummy head and a tail, attach the smaller front each time, then attach whatever is left. For many lists, a heap of fronts chooses the next node.
