## Real costs and memory

Constant extra space, but each node is a separate allocation and a likely cache miss, so lists are slower than arrays for traversal. Recursive reversal uses linear stack.

## Where it is used

Inside allocators, hash table chains and least-recently-used caches, where splicing in constant time matters.

## A worked example

```python
def reverse(head):
    prev = None
    while head:
        nxt = head.next      # save before overwriting
        head.next = prev     # turn the arrow round
        prev, head = head, nxt
    return prev
```

For 1 → 2 → 3, the first pass makes 1 point to nothing, the second makes 2 point to 1, and the third makes 3 point to 2. `prev` ends on 3, the new head. At every moment the list is split in two valid parts: the reversed part from `prev` and the untouched part from `head`.

The recursive version reverses the rest first and then makes the next node point back:

```python
def reverse(head):
    if not head or not head.next:
        return head
    new_head = reverse(head.next)
    head.next.next = head
    head.next = None
    return new_head
```

It is shorter to say and uses O(n) stack, which overflows on long lists.

To reverse only positions m to n, use a dummy node before the head, walk to the node before m, then repeatedly move the node after the current one to the front of the section.

## Common mistakes

- Overwriting `next` before saving it, which loses the rest of the list.
- Returning `head`, which is `None` at the end.
- Forgetting `head.next = None` in the recursive form, creating a cycle.
- Not reconnecting both ends after a partial reversal.
- Failing on an empty list or a single node.

## What interviewers probe

Draw three nodes and move the pointers on the drawing; it shows control better than speed. State O(n) time and O(1) space for the loop. The usual extensions are reversing in groups of k, checking a palindrome by reversing the second half and comparing, then restoring it, and reordering first, last, second, second-last.

For restoration, say that mutating the caller's structure and leaving it changed is a bug in real code, and that another thread reading the list during a reversal would see it broken.

## Check yourself

**Which node was the tail after reversing?** The original head, whose `next` is now `None`. Keep a reference to it if you need to attach something after.

**Why does a dummy node help?** Reversing from position 1 changes the head; with a dummy there is always a node before the section, so no special case is needed.

## Practice problems

1. **Reverse a list,** both with a loop and recursively.
2. **Reverse between positions m and n** with a dummy head.
3. **Swap nodes in pairs.** Reversal in groups of two; change links, not values.
4. **Reverse in groups of k.** First check that k nodes remain, then reverse them and connect the previous group's tail.
5. **Palindrome list.** Find the middle, reverse the second half, compare, and restore.
6. **Rotate a list by k.** Make it circular, then cut at `n - k % n`.
7. **Add two numbers stored most significant digit first.** Reverse both, add with a carry and reverse the result, or use two stacks.

Draw every pointer before you change one. A helpful order for each step is: remember the next node, redirect the current node, advance. Name variables for what they are, such as `group_prev` or `tail`, so that reconnecting is obvious.

Test an empty list, one node, two nodes and a length that is not a multiple of k. After each change, make sure no node points back into the part already processed, which would create a cycle and hang any later traversal. A quick way to verify in practice is a helper that converts the list to an array with a limit on its length.

## Before you move on

After writing a reversal, walk the result with a counter and stop if it exceeds the original length. That catches an accidental cycle at once. Then say what you would do in production code: unless memory is tight, building a reversed copy is safer than mutating a structure that other code may still hold.

## In one minute

Save the next node, point the current one backwards, advance both. Return the previous pointer. Check empty and single-node lists.
