## Real costs and memory

Linear time and two pointers instead of a set of visited nodes. It gives the answer without extra memory and without modifying the list.

## Where it is used

Detecting cycles in references or repeating sequences, such as in pseudo-random generators or following redirect chains, where a maximum length is the simpler guard.

## A worked example

Find where a cycle begins:

```python
def cycle_start(head):
    slow = fast = head
    while fast and fast.next:
        slow, fast = slow.next, fast.next.next
        if slow is fast:
            slow = head
            while slow is not fast:
                slow, fast = slow.next, fast.next
            return slow
    return None
```

The fast pointer gains one node per step, so inside a cycle it must land on the slow one. Suppose the tail before the cycle has length a, and they meet b steps into a cycle of length c. The slow pointer walked a + b, the fast one twice that, and the difference, a + b, is a multiple of c. So walking a more steps from the meeting point lands on the cycle's entry, which is also a steps from the head.

The same two speeds find the middle: when fast reaches the end, slow is halfway. For the n-th node from the end, give one pointer a head start of n, then move both together.

## Common mistakes

- Checking only `fast.next` and crashing when `fast` is `None`.
- Comparing values with `==` when node identity is meant.
- Testing for a meeting before the first move, when both start at the head.
- For even length, not deciding which of the two middle nodes you want.
- Removing the n-th from the end without a dummy, which fails when it is the head.

## What interviewers probe

The alternative is a set of visited nodes: simpler, O(n) memory. Offer it first, then improve to O(1). Be prepared to explain why they must meet: the gap changes by exactly one each step, so it passes through zero. You may be asked for the cycle length: after meeting, count steps until you return.

The idea applies to any function that maps a value to a next value. Finding a duplicate among n + 1 numbers in the range 1 to n treats each value as a pointer, and the repeated number is the cycle's entry. Detecting whether a sequence such as the “happy number” process repeats is the same problem.

## Check yourself

**Would a fast pointer of three steps also work?** It can still meet, but the simple argument and the entry-finding trick no longer apply directly, so there is no reason to use it.

**How do you split a list in half for merge sort?** Stop slow one node before the middle and cut its `next`.

## Practice problems

1. **Middle of the list.** Stop when fast cannot move twice; decide which middle to return for even lengths.
2. **Detect a cycle.** Compare node identity.
3. **Find the cycle's entry.** Restart one pointer at the head and move both by one.
4. **Remove the n-th node from the end.** Lead by n with a dummy, then unlink.
5. **Happy number.** Repeatedly sum the squares of digits; a cycle that does not contain 1 means no.
6. **Find the duplicate number** in n + 1 values from 1 to n without modifying the array.
7. **Intersection of two lists.** Walk both, switching to the other head at the end; they meet after the same total distance.

The last one is worth understanding: each pointer travels the length of both lists, so any difference in the unshared parts cancels out. If there is no intersection, both reach the end together.

For each problem, check the loop condition against lists of length zero, one and two. Those decide whether `fast` or `fast.next` can be read safely. When explaining the meeting argument, use numbers: with a cycle of length 5 and a gap of 3, the gap becomes 4, then 0, within two steps.

## Before you move on

Draw the cycle as a clock face and move both pointers two or three steps; the gap closing by one is then visible.
