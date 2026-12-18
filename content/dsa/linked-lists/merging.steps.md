## 1
### Two queues at a counter, one line out

Two lines of customers wait at a bank in Kochi. Each line is already ordered by **token number**: the smallest is first. The manager wants to open one combined counter, so that people are served in token order across both lines. Nobody wants to re-sort everyone. The clerk simply looks at the **first person in each line**, calls the smaller token, and repeats.

```
line a:   1   4   7
line b:   2   3   8

combined: 1   2   3   4   7   8
```

That is **merging two sorted lists**. It is the engine inside merge sort, and a favourite linked-list problem, because it needs careful pointer work, not any trick.

### The data

Each line is a linked list, in ascending order:

```
a:  [1] ─▶ [4] ─▶ [7] ─▶ None
b:  [2] ─▶ [3] ─▶ [8] ─▶ None
```

We want one list that reads `1 → 2 → 3 → 4 → 7 → 8`, built **by relinking the existing nodes**. No new nodes, no copying of values.

### The plan

Keep one pointer on the front of each list. At every step, **compare the two front values, take the smaller node and attach it to the end of the result.** Move that list's pointer forward.

```
a-pointer at 1,  b-pointer at 2     take 1  (a moves)
a-pointer at 4,  b-pointer at 2     take 2  (b moves)
...
```

The comparison always involves just two numbers. We never look at the rest of either list.

### The awkward part: the first node

To attach a node to "the end of the result", we need a result to attach to. At the very start there is none. The naive code needs a special case:

```python
# naive: special case for the first node
if a.val <= b.val:
    head, a = a, a.next
else:
    head, b = b, b.next
tail = head
```

And then the loop. Two copies of the same decision. A neat trick removes it: start with a **dummy node**, a throwaway node whose `next` will become the head of the result.

```
dummy ─▶ (result will grow from here)
  ↑
 tail
```

```python
dummy = Node(0)       # the value is never used
tail = dummy
```

Now attaching the first real node is no different from attaching the tenth: `tail.next = node`. At the end, the answer is `dummy.next`. This idea, a **sentinel node**, appeared in the reversal lesson. It buys you a loop with no special cases.

### The code

```python
def merge(a, b):
    dummy = tail = Node(0)
    while a and b:
        if a.val <= b.val:
            tail.next = a
            a = a.next
        else:
            tail.next = b
            b = b.next
        tail = tail.next
    tail.next = a or b          # attach whatever is left
    return dummy.next
```

Four things to notice:

1. `while a and b`: we compare only while **both** lists have nodes
2. `<=` on a tie takes from `a` first, which keeps the merge **stable** (equal items stay in their original order)
3. `tail = tail.next` advances the end of the result
4. `tail.next = a or b` hooks the leftover, which is a whole sorted tail, in one move

### The cost

```
each node is taken exactly once          →  n + m steps in total

time    O(n + m)
space   O(1)      only dummy, tail and two pointers (the nodes are reused)
```

If we built a new list by copying values, space would be O(n + m). Relinking avoids that.

### Compare with merging arrays

Merging two sorted arrays needs a third array to write into (or shifting, which costs more). With linked lists, **splicing is free**: moving a node from one list into the result is two pointer changes, no shifting. That is a place where a list beats an array.

### Reading the diagram

Two short lists are drawn, titled `a` and `b`, with one pointer on the first node of each: `a` on 1 and `b` on 2. There is no result list yet. Before the next step, simulate the first four picks yourself by comparing the fronts, and write down what the result will read.

### What an interviewer will push on

*"Merge two sorted linked lists."* "I use a dummy node and a `tail` pointer. While both lists have nodes, I compare the heads, hook the smaller onto `tail`, advance that list and `tail`. When one runs out I attach the other, which is already sorted. O(n + m) time, O(1) extra space."

*"Why a dummy node?"* "It removes the special case for the first node: attaching to `tail.next` works the same from the start, and `dummy.next` is the answer."

> **New words**
> - **Merge:** combining two sorted sequences into one sorted sequence.
> - **Dummy (sentinel) node:** a placeholder node before the real head that simplifies the code.
> - **Stable:** keeping equal items in the order they came in.
> - **Splice:** attaching a node into a list by changing pointers.

### Check yourself

**1. What does the merged list read for `[1, 4, 7]` and `[2, 3, 8]`?**
`1, 2, 3, 4, 7, 8`.

**2. Why is `tail.next = a or b` correct at the end?**
Only one of them is non-empty then, and it is already sorted and all its values are at least as large as everything taken, so it can be attached whole.

## 2
### The first pick

`a` points at 1 and `b` at 2. The result so far is empty: just the dummy.

### The state before

```
a:      [1] ─▶ [4] ─▶ [7]
         ↑
b:      [2] ─▶ [3] ─▶ [8]
         ↑
result: dummy
         ↑ tail
```

### The comparison

```
a.val = 1,  b.val = 2     1 <= 2 ?   yes
```

### The move

```python
tail.next = a        # hook node 1 onto the result
a = a.next           # a now points at 4
tail = tail.next     # the result's end is now node 1
```

```
a:      [4] ─▶ [7]
b:      [2] ─▶ [3] ─▶ [8]
result: dummy ─▶ [1]
                  ↑ tail
```

### Something subtle: node 1 still points at node 4

When we hooked node 1 onto the result, its own `next` still points to node 4, because it was part of list `a`. The result currently looks like `dummy → 1 → 4 → 7`, **not** `dummy → 1`. That is fine, and it's worth understanding why: the very next step overwrites it.

```
result right now:  dummy ─▶ [1] ─▶ [4] ─▶ [7]    (still dragging a's tail along)
```

At the next pick, `tail.next = b` will replace node 1's `next` (from node 4 to node 2). The stale link is overwritten before anyone reads it. And if node 1 were the very last pick, the leftover assignment `tail.next = a or b` would set it correctly, including to `None`.

```python
tail.next = a or b      # if both are None, this sets None: the end is clean
```

So we never see a half-merged state with wrong links at the end. But it is a source of **cycles** if you ever forget the final assignment: the result could end by pointing back into one of the original lists. Always finish with the tail assignment.

### The invariant

> **The nodes from `dummy.next` up to `tail` are the smallest nodes seen, in sorted order. Every node still in `a` or `b` is at least as large as `tail`.**

At the start the result part is empty, and every node is at least the (nonexistent) last one. After this pick, node 1 is in the result, and everything left, 4, 7, 2, 3, 8, is ≥ 1. ✓

### Why comparing the heads is enough

Each list is sorted, so its front is its **smallest** remaining value. The smallest value overall is therefore one of the two fronts. Take the smaller front, and it is the smallest of everything remaining. We never need to look at second elements.

```
a remaining: 1  4  7     front 1 is the smallest of a
b remaining: 2  3  8     front 2 is the smallest of b
smallest of all remaining = min(1, 2) = 1
```

### Trace table

```
 step │ a front │ b front │ take │ result so far
──────┼─────────┼─────────┼──────┼──────────────
  1   │    1    │    2    │  a   │ 1
```

### Ties

If the two fronts are equal, say both 3, which do we take? It does not affect the sorted order of values. It does affect **which node** comes first. Taking from `a` on a tie (`<=`) keeps all of `a`'s equal items ahead of `b`'s: the merge is **stable**. In merge sort, stability is what lets you sort by one key and then another and keep the first order intact. If it is a plain integer list, nobody can tell the difference.

### Reading the diagram

The `a` pointer has moved to 4, while `b` stays on 2, and below them a new list titled *merged* appears with one cell, 1, tinted found. **Two lists shrink while one grows.** Predict the next frame: compare 4 and 2, and say what is taken and what the merged list reads.

### What an interviewer will push on

*"What does 'stable' mean for a merge?"* "That equal elements keep the relative order they had in the inputs. Taking from the first list on a tie, with `<=`, gives that."

> **New words**
> - **Front (head) comparison:** looking only at the first remaining node of each list.

### Check yourself

**1. Why is the smaller of the two fronts the smallest of all remaining nodes?**
Both lists are sorted, so each front is the minimum of its own list. The smaller front is therefore the minimum overall.

**2. After the first pick, what does the result's `tail` point at?**
Node 1, the node just attached.

## 3
### List b's turn

`a` is on 4, `b` is on 2. The comparison goes the other way.

### The state before

```
a:      [4] ─▶ [7]
         ↑
b:      [2] ─▶ [3] ─▶ [8]
         ↑
result: dummy ─▶ [1]
                  ↑ tail
```

### The comparison

```
a.val = 4,  b.val = 2     4 <= 2 ?   no  →  take from b
```

### The move

```python
tail.next = b        # hook node 2 after node 1
b = b.next           # b now points at 3
tail = tail.next
```

```
a:      [4] ─▶ [7]
b:      [3] ─▶ [8]
result: dummy ─▶ [1] ─▶ [2]
                         ↑ tail
```

### The links that changed

Only one pointer in the whole structure was overwritten: `[1].next`, which used to point at node 4 (from list `a`) and now points at node 2. **The merge is just a sequence of such rewrites**, one per node taken.

```
step 1: dummy.next = [1]
step 2: [1].next   = [2]        ← overwrote the stale pointer to [4]
```

### What is happening to the two lists

Both input lists are being **consumed**. After step 2, `a` has lost its 1 and `b` has lost its 2. The original lists are no longer intact: nodes have been moved out of them. If the caller needs to keep the originals, merge copies instead (at the cost of O(n + m) extra space), or say aloud that the function destroys its inputs. That is a fair thing to mention.

```
a  was [1] ─▶ [4] ─▶ [7]    now [4] ─▶ [7]       (1 moved)
b  was [2] ─▶ [3] ─▶ [8]    now [3] ─▶ [8]       (2 moved)
```

### A recursive way to see it

The same merge can be written recursively, which many people find easier to read:

```python
def merge_rec(a, b):
    if not a: return b
    if not b: return a
    if a.val <= b.val:
        a.next = merge_rec(a.next, b)
        return a
    b.next = merge_rec(a, b.next)
    return b
```

It says: "the merged list starts with the smaller head, followed by the merge of the rest." It does exactly the same picks, but each call waits on the stack, so it needs **O(n + m) call-stack space** and can overflow on very long lists. The iterative version with a dummy is the safer answer.

### Trace table

```
 step │ a front │ b front │ take │ result so far
──────┼─────────┼─────────┼──────┼──────────────
  1   │    1    │    2    │  a   │ 1
  2   │    4    │    2    │  b   │ 1 2
```

### Handling edge cases

```
a = None, b = [1,2]     while a and b: never runs.  tail.next = a or b = b  →  [1,2]   ✓
a = [1], b = None       tail.next = a                                         →  [1]     ✓
a = None, b = None      tail.next = None   →  dummy.next = None                          ✓
```

The empty cases need no special code because `while a and b` skips the loop and the final line attaches whatever remains.

### Reading the diagram

The `b` pointer moved to 3, `a` is still on 4, and the merged row now reads 1, 2 with the second cell tinted found. **Note that the merged row is drawn as a fresh list**, but in memory these are the same nodes as in the inputs: the picture separates them to make the order clear. Predict the next comparison: 4 against 3.

### What an interviewer will push on

*"Does your merge modify the input lists?"* "Yes. It moves nodes from them into the result, so the originals are consumed. If they must be preserved, I would copy nodes, which costs O(n + m) space."

> **New words**
> - **Consumed:** having nodes removed from it as they are moved elsewhere.

### Check yourself

**1. In step 2, which pointer is overwritten?**
`[1].next`, which pointed at node 4 and now points at node 2.

**2. What does the merge return if both lists are empty?**
`None`: `dummy.next` is set to `None` by the final tail assignment.

## 4
### Another from b

`a` is on 4, `b` is on 3. List `b` wins again.

### The state before

```
a:      [4] ─▶ [7]
b:      [3] ─▶ [8]
         ↑
result: dummy ─▶ [1] ─▶ [2]
                         ↑ tail
```

### The comparison and move

```
a.val = 4,  b.val = 3     4 <= 3 ?  no   →  take from b
```

```
tail.next = b      [2].next = [3]
b = b.next         b → [8]
tail = tail.next   tail → [3]
```

```
a:      [4] ─▶ [7]
b:      [8]
result: dummy ─▶ [1] ─▶ [2] ─▶ [3]
                                ↑ tail
```

### The runs

Notice the pattern so far: `a`, `b`, `b`. The merge doesn't alternate. It takes **runs** from one list when that list has consecutive smaller values. Here `b` gave 2 and 3, both below `a`'s 4. If `a` held `[10, 20, 30]` and `b` `[1, 2, 3]`, the output would be all of `b` followed by all of `a`: three picks from `b`, then the leftover attach.

```
a = 10, 20, 30
b =  1,  2,  3     →  picks: b b b, then a's whole tail is attached
```

In the best case for speed, the loop ends when one list is exhausted, and the other tail is hooked in **one operation, O(1)**, however long it is. So the work is at most `min(n, m)` comparisons plus a constant, not always n + m. The bound O(n + m) is the worst case (perfectly interleaved lists).

### What this means for merge sort

Merge sort splits a list in half, sorts each half and merges. The merge step is the whole cost, and it's linear. Let me draw the cost:

```
level 0:    one merge of n nodes                   n
level 1:    two merges of n/2                      n
level 2:    four merges of n/4                     n
  ...                                              n   (each level)
levels:     log₂ n

total:      n log n
```

And sorting a **linked list** by merge sort is the standard answer to "sort a linked list in O(n log n) with O(1) extra space" (if you use the bottom-up version). Quicksort is awkward on lists because it needs random access, and heap sort needs an array. Merge sort needs only sequential access, which is exactly what a list offers.

### Walking through the whole code once

Let me write it as a table of the state before each round:

```
 round │ a      │ b      │ a<=b? │ take │ result
───────┼────────┼────────┼───────┼──────┼───────────
  1    │ 1,4,7  │ 2,3,8  │ yes   │  1   │ 1
  2    │ 4,7    │ 2,3,8  │ no    │  2   │ 1 2
  3    │ 4,7    │ 3,8    │ no    │  3   │ 1 2 3
```

### Reading the diagram

Now the merged row reads 1, 2, 3, with the last cell tinted found. The `b` list has a single node left, 8, and `a` still has 4 and 7. Predict the next two picks: compare 4 with 8, and then 7 with 8.

### What an interviewer will push on

*"What is the best case for a merge?"* "When one list is entirely smaller than the other: the loop ends after the shorter list is used up, and the rest of the other is attached in constant time. The worst case, perfect interleaving, is O(n + m)."

> **New words**
> - **Run:** a stretch of consecutive picks from the same list.
> - **Bottom-up merge sort:** sorting by merging pairs of length 1, then 2, then 4, with no recursion.

### Check yourself

**1. If `a = [10, 20, 30]` and `b = [1, 2, 3]`, how many loop rounds happen, and how is `a` attached?**
Three rounds, taking all of `b`. Then `a` is attached whole in one assignment.

**2. Why is merge sort a good fit for linked lists?**
It only needs sequential access and splicing, which lists provide cheaply, while quicksort wants random access.

## 5
### Taking 4

`a` is on 4 and `b` is on 8. Now `a` wins.

### The state before

```
a:      [4] ─▶ [7]
         ↑
b:      [8]
         ↑
result: dummy ─▶ [1] ─▶ [2] ─▶ [3]
                                ↑ tail
```

### The comparison and move

```
a.val = 4,  b.val = 8     4 <= 8 ?  yes  →  take from a
```

```
tail.next = a      [3].next = [4]
a = a.next         a → [7]
tail = tail.next   tail → [4]
```

```
a:      [7]
b:      [8]
result: dummy ─▶ [1] ─▶ [2] ─▶ [3] ─▶ [4]
                                       ↑ tail
```

### The result is always sorted, and why

At every point the result is **sorted** and **every remaining node is at least as large as its end.** That is the invariant from step 2. Let's re-check it now:

```
result:     1  2  3  4
remaining:  7, 8        both ≥ 4  ✓
```

Why will it hold at the next step? The next pick is the smaller of the two fronts. Both fronts are ≥ the current tail (by the invariant), so whichever is taken is ≥ the tail, and the result stays sorted. The invariant is **self-reinforcing**: it holds at the start, and each step keeps it. That is a complete proof of correctness, and it fits in three lines.

### Add two numbers: a variation on the same loop

A different linked-list problem uses the same "walk two lists together with a dummy" scaffolding. Numbers are stored as lists of digits **in reverse order**, so 342 is `2 → 4 → 3`. Add two such numbers:

```
  2 → 4 → 3        (342)
  5 → 6 → 4        (465)
  ─────────
  7 → 0 → 8        (807)
```

```python
def add_numbers(a, b):
    dummy = tail = Node(0)
    carry = 0
    while a or b or carry:
        total = carry
        if a:
            total += a.val
            a = a.next
        if b:
            total += b.val
            b = b.next
        carry, digit = divmod(total, 10)
        tail.next = Node(digit)
        tail = tail.next
    return dummy.next
```

The loop condition includes `carry`, so a final carry (like 5 + 5 = 10) produces one extra node. And it builds **new** nodes, since the digits don't come directly from either input. Same scaffolding as merge: a dummy, a tail, and two pointers advanced in step.

### Reorder list: split, reverse, interleave

A third task combines the three lessons of this module. Given `1 → 2 → 3 → 4 → 5`, reorder to `1 → 5 → 2 → 4 → 3`: first, last, second, second-to-last, …

```
1. find the middle                (fast and slow)
2. reverse the second half        (reversal lesson)
3. weave the two halves together  (this lesson's two-pointer walk)
```

```
first half:   1 → 2 → 3
second half reversed:  5 → 4
weave:        1 → 5 → 2 → 4 → 3
```

The weave takes one node alternately from each half instead of comparing values. It is the merge loop with the comparison replaced by "take from the other list."

### Trace table

```
 round │ a      │ b      │ a<=b? │ take │ result
───────┼────────┼────────┼───────┼──────┼───────────
  1    │ 1,4,7  │ 2,3,8  │ yes   │  1   │ 1
  2    │ 4,7    │ 2,3,8  │ no    │  2   │ 1 2
  3    │ 4,7    │ 3,8    │ no    │  3   │ 1 2 3
  4    │ 4,7    │ 8      │ yes   │  4   │ 1 2 3 4
```

### Reading the diagram

The merged row now reads 1, 2, 3, 4. List `a` has one node left, 7, and `b` has one node left, 8. The final stretch is short. Predict the next pick, and then work out what happens when `a` runs out while `b` still has a node.

### What an interviewer will push on

*"Add two numbers stored as reversed digit lists."* "Walk both lists with a dummy and a tail, adding the digits and a carry, creating a node for each result digit. Keep looping while either list has nodes or the carry is non-zero, so a final carry gets its own node."

*"Reorder a list as first, last, second, second-to-last."* "Find the middle, reverse the second half in place, then interleave the two halves node by node. It's O(n) time and O(1) space."

> **New words**
> - **Carry:** the digit moved to the next place when a column sum reaches 10 or more.
> - **Interleave (weave):** taking alternately from two sequences.

### Check yourself

**1. In the add-numbers loop, why does the condition include `or carry`?**
A final carry, such as from 5 + 5, needs one more node even when both lists are finished.

**2. Which three techniques does "reorder list" combine?**
Fast and slow pointers to find the middle, in-place reversal of the second half, and a merge-style weave of the halves.

## 6
### Taking 7

`a` is on 7, `b` is on 8. List `a` takes its last node, and it **runs out.**

### The state before

```
a:      [7]
         ↑
b:      [8]
         ↑
result: dummy ─▶ [1] ─▶ [2] ─▶ [3] ─▶ [4]
                                       ↑ tail
```

### The move

```
a.val = 7,  b.val = 8     7 <= 8 ?  yes  →  take from a
```

```
tail.next = a      [4].next = [7]
a = a.next         a → None                  ← a is exhausted
tail = tail.next   tail → [7]
```

```
a:      None
b:      [8]
result: dummy ─▶ [1] ─▶ [2] ─▶ [3] ─▶ [4] ─▶ [7]
                                              ↑ tail
```

### The loop ends

The loop condition `while a and b` is now false, because `a` is `None`. **We stop comparing.** There is no longer a choice: only one list has nodes.

### Why we don't loop on

If we kept looping with a comparison, we would hit `None.val` and crash. We would also be doing needless work. Think about what remains: `b = [8]`. It is sorted (a suffix of a sorted list is sorted), and every value in it is **at least as large as everything already in the result**. Why? Because at each step we took the smaller of the two fronts, `b`'s front was never smaller than what we took. So `b`'s entire remainder can only go at the end.

```
result so far:   1  2  3  4  7
b remaining:     8                 8 ≥ 7 ✓  and sorted
```

### The picture of the pointer

In the diagram the `a` pointer is shown as pointing at nothing. **A pointer at `None` is the signal that a list is used up**, just as in the reversal lesson, where `cur = None` ended the loop. Many linked-list loops are written with that signal.

### The assignment that finishes the job

```python
tail.next = a or b
```

`a or b` evaluates to the first non-empty one. Here `a` is `None` (falsy), so the expression gives `b`, the node 8, and `tail.next = b` hooks it on. In one step, however long `b`'s remainder is. If `b` had been a million nodes, it would still be one assignment.

If **both** were exhausted at the same time, it evaluates to `None`, which cleanly terminates the result. So the line works for all three endings: `a` left, `b` left, or neither left.

### Trace table

```
 round │ a      │ b      │ a<=b? │ take │ result
───────┼────────┼────────┼───────┼──────┼─────────────
  1    │ 1,4,7  │ 2,3,8  │ yes   │  1   │ 1
  2    │ 4,7    │ 2,3,8  │ no    │  2   │ 1 2
  3    │ 4,7    │ 3,8    │ no    │  3   │ 1 2 3
  4    │ 4,7    │ 8      │ yes   │  4   │ 1 2 3 4
  5    │ 7      │ 8      │ yes   │  7   │ 1 2 3 4 7
 end   │ None   │ 8      │  —    │ attach b                │ 1 2 3 4 7 8
```

### A bug that is easy to introduce

Some people write the loop as `while a or b`, and handle `None` inside:

```python
while a or b:
    if not b or (a and a.val <= b.val):
        ...
```

It works but is harder to read and easier to get wrong. The pattern `while a and b` followed by one attachment is cleaner and is what interviewers expect. When there are more than two lists, though, the loop must handle exhaustion in the middle, which is the next step.

### Reading the diagram

The `a` pointer reads `None` (no node under it), `b` stays on 8, and the merged row now reads 1, 2, 3, 4, 7, the last cell tinted found. One node remains, and its place is certain. Say what the next frame will show and which assignment does the work.

### What an interviewer will push on

*"Why can the remainder be attached without comparisons?"* "It's a suffix of a sorted list, so it is sorted, and every element in it is at least as large as everything already taken, because each pick was the smaller front. It can only belong at the end."

> **New words**
> - **Suffix:** the remaining part of a list from some node to its end.
> - **Exhausted:** having no nodes left.

### Check yourself

**1. Why does the loop use `while a and b` and not `while a or b`?**
Comparing needs both fronts to exist. When one is gone, the other is attached directly.

**2. What does `a or b` give when `a` is `None` and `b` is node 8?**
Node 8, so `tail.next = b` hooks it on.

## 7
### Attaching what's left

The loop has ended with `a` empty and `b` at node 8. One assignment finishes the merge.

### The move

```python
tail.next = a or b       # a is None, so this is b: [8]
```

```
result: dummy ─▶ [1] ─▶ [2] ─▶ [3] ─▶ [4] ─▶ [7] ─▶ [8] ─▶ None
```

The function returns `dummy.next`, which is node 1. The merged list reads **`1 → 2 → 3 → 4 → 7 → 8`**.

### The complete code

```python
def merge(a, b):
    dummy = tail = Node(0)
    while a and b:
        if a.val <= b.val:
            tail.next, a = a, a.next
        else:
            tail.next, b = b, b.next
        tail = tail.next
    tail.next = a or b
    return dummy.next
```

(This form writes both assignments on one line, a Python tuple assignment, which is convenient but evaluates the right side first, so `a.next` is read before `a` changes. Be careful using it when you are less sure of the order.)

### The cost

```
Every node is taken once, whether in the loop or in the final attach (which is O(1))

time    O(n + m)    at worst, perfectly interleaved lists
space   O(1)        dummy and a few pointers; nodes are reused
```

Compare with the straightforward non-solutions:

| Approach | Time | Space |
|---|---|---|
| Dump both into one array, sort, rebuild | O((n+m) log(n+m)) | O(n + m) |
| Insert each node of `b` into `a` by scanning | O(n · m) | O(1) |
| **Two-pointer merge** | **O(n + m)** | **O(1)** |

The second is the trap: scanning from the front of `a` for each node of `b` means rescanning `a` repeatedly. The merge never goes backwards, which is the point.

### Testing

```python
def build(vals):
    dummy = tail = Node(0)
    for v in vals:
        tail.next = Node(v); tail = tail.next
    return dummy.next

def to_list(h):
    out = []
    while h:
        out.append(h.val); h = h.next
    return out

assert to_list(merge(build([1,4,7]), build([2,3,8]))) == [1,2,3,4,7,8]
assert to_list(merge(build([]), build([1,2]))) == [1,2]
assert to_list(merge(build([1,2]), build([]))) == [1,2]
assert to_list(merge(build([]), build([]))) == []
assert to_list(merge(build([1,1]), build([1]))) == [1,1,1]       # ties
assert to_list(merge(build([5]), build([1,2,3]))) == [1,2,3,5]   # one is much shorter
```

The helper functions `build` and `to_list` are reusable for every linked-list problem.

### Merge sort on a linked list

Put it together with the previous lesson. A full sort of a linked list:

```python
def sort_list(head):
    if not head or not head.next:
        return head
    # find the middle and cut the list there
    slow, fast = head, head.next
    while fast and fast.next:
        slow = slow.next
        fast = fast.next.next
    mid, slow.next = slow.next, None
    return merge(sort_list(head), sort_list(mid))
```

The middle comes from fast and slow pointers, and the merge from this lesson. Time O(n log n). The recursion uses O(log n) stack, which is small. This is the classic answer to "sort a linked list".

### The whole answer, in one minute

> "I keep a pointer on the front of each sorted list and a dummy node whose `next` will be the result. While both lists have nodes, I compare the fronts, hook the smaller onto the result's tail, and advance that list and the tail. When one runs out, the rest of the other is sorted and at least as large as everything taken, so I attach it in one assignment. Each node is handled once, so it is O(n + m) time and O(1) extra space, since I relink the existing nodes."

### Reading the diagram

The final frame shows one list titled *merged* with six cells, `1, 2, 3, 4, 7, 8`. The two input lists have disappeared: their nodes now live in the result. Count the picks in the trace: five from the loop, one from the attach, six in all, for six nodes.

### What an interviewer will push on

*"Sort a linked list in O(n log n)."* "Merge sort: find the middle with fast and slow pointers, cut the list in two, sort each half recursively and merge them with the two-pointer merge. It uses O(log n) stack space and no extra arrays."

> **New words**
> - **Tuple assignment:** assigning several names at once, with the right side evaluated first.

### Check yourself

**1. How many nodes are taken by the loop and how many by the final attach, for our example?**
Five in the loop (1, 2, 3, 4, 7) and one by the attach (8).

**2. Why is inserting `b`'s nodes into `a` one by one from the head O(n · m)?**
Each insertion scans `a` from the front again, so the scans repeat, whereas the merge never moves backwards.

## 8
### More than two lists

Real systems rarely merge just two. A search engine merges the sorted results from **k shards**. A log aggregator merges k sorted files from k machines. Here are three sorted lists:

```
list 1:  1 → 2
list 2:  3 → 9
list 3:  0 → 5
```

The merged result should be `0 → 1 → 2 → 3 → 5 → 9`.

### Option A: merge one at a time

Merge list 1 with list 2, then merge that with list 3, and so on:

```
((l1 + l2) + l3) + ... + lk
```

Each merge costs the size of both inputs. The first merge costs 4 here, the next 6. With k lists of size n each, the accumulated list grows by n each time: costs are 2n, 3n, 4n, …, kn. Sum ≈ **k² n / 2**, so O(k · N), where N = k·n is the total number of nodes. For k = 1,000 lists that is a thousand times more work than necessary.

### Option B: a min-heap of the front nodes

At any moment, the next node of the answer is the smallest of the **k fronts**. Keep the k fronts in a **min-heap**, a structure that tells you the smallest item in O(1) and removes it in O(log k):

```python
import heapq

def merge_k(lists):
    heap = []
    for i, node in enumerate(lists):
        if node:
            heapq.heappush(heap, (node.val, i, node))
    dummy = tail = Node(0)
    while heap:
        _, i, node = heapq.heappop(heap)
        tail.next = node
        tail = node
        if node.next:
            heapq.heappush(heap, (node.next.val, i, node.next))
    return dummy.next
```

Each node is pushed once and popped once, each costing O(log k). **Total time O(N log k).** Space for the heap: O(k).

The `i` in the tuple is a **tie-breaker**. If two fronts have equal values, Python would compare the next tuple element, the node objects themselves, which can't be ordered and would raise an error. A unique index in the middle prevents that.

Walk through our three lists:

```
heap starts: (1, list1), (3, list2), (0, list3)
pop 0  (list3) → push its next 5      result: 0
pop 1  (list1) → push its next 2      result: 0 1
pop 2  (list1) → list1 empty          result: 0 1 2
pop 3  (list2) → push its next 9      result: 0 1 2 3
pop 5  (list3) → list3 empty          result: 0 1 2 3 5
pop 9  (list2) → empty                result: 0 1 2 3 5 9
```

### Option C: merge in pairs, like a tournament

Without any heap: merge lists **in pairs**, then merge the results in pairs, and so on, like a knockout tournament:

```
round 1:   (l1+l2)   (l3+l4)   (l5+l6)   ...       k/2 lists
round 2:   (...)     (...)                          k/4 lists
 ...
log₂ k rounds
```

```python
def merge_k_pairs(lists):
    while len(lists) > 1:
        merged = []
        for i in range(0, len(lists), 2):
            a = lists[i]
            b = lists[i + 1] if i + 1 < len(lists) else None
            merged.append(merge(a, b))
        lists = merged
    return lists[0] if lists else None
```

Each round touches every node once (cost N), and there are about log₂ k rounds. **Total O(N log k)**, the same as the heap, but it needs only the two-list merge you already wrote, and O(1) extra space apart from the list of heads. This is the one the prompt calls "merge in pairs".

### Compare the three

| Approach | Time | Extra space |
|---|---|---|
| One at a time | O(k · N) | O(1) |
| Min-heap of fronts | O(N log k) | O(k) |
| Merge in pairs | O(N log k) | O(1) |

### Why log k and not log N

The heap holds only k items, one per list, so each push and pop costs log k, not log N. For 1,000 lists of a million nodes each, N = 10⁹, and log k = 10, so about 10 billion operations. The one-at-a-time way would be 500 times worse.

### Where this shows up

- **External sorting**: sorting a file bigger than memory by sorting chunks, then merging the k sorted chunks with a heap
- **LSM-tree databases** (such as RocksDB and Cassandra): reads merge several sorted files
- **Search engines**: merging posting lists, one per query term
- **Log pipelines**: merging time-ordered logs from many servers

### The whole answer, in one minute

> "For two sorted lists I use a dummy and a tail, take the smaller front each time and attach the leftover when one is exhausted: O(n + m), O(1) space. For k lists, merging one by one is O(k · N), too slow. Instead I keep the k fronts in a min-heap, popping the smallest and pushing its successor, which is O(N log k). Or I merge the lists in pairs, round after round, which has the same O(N log k) cost with no heap."

### Reading the diagram

Three separate lists are drawn: `[1, 2]`, `[3, 9]` and `[0, 5]`. Look only at the three first values, 1, 3 and 0: **the smallest of these is the first node of the answer.** After taking 0, the new set of fronts is 1, 3 and 5. Say which is picked next, and how many comparisons a min-heap saves over scanning the k fronts each time.

### What an interviewer will push on

*"Merge k sorted lists."* "Put the k head nodes into a min-heap. Repeatedly pop the smallest, attach it, and push its successor. Each node is pushed and popped once at O(log k), so O(N log k). The alternative is to merge in pairs in log k rounds, which has the same cost and no heap."

*"Why isn't merging them one at a time good enough?"* "The accumulated list grows each time and is re-walked on every merge, so the total is O(k · N) instead of O(N log k)."

> **New words**
> - **Min-heap:** a structure that always gives the smallest item first, covered in the heaps module.
> - **Tie-breaker:** an extra field in a heap entry that makes comparisons unambiguous when values are equal.
> - **External sorting:** sorting data too large for memory by sorting pieces and merging them.
> - **LSM tree:** a database storage design that keeps sorted files and merges them.

### Check yourself

**1. For 8 sorted lists of 1,000 nodes each, about how many merge rounds does the pair method use?**
Three, since log₂ 8 = 3. Each round touches all 8,000 nodes.

**2. Why does the heap entry include an index `i` between the value and the node?**
When two values tie, Python would compare the node objects, which can't be ordered. The unique index settles the tie first.

**3. What is the cost of merging k lists one at a time, in terms of N total nodes?**
O(k · N), because the growing accumulated list is walked again at every merge.
