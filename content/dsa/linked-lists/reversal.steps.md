## 1
### A train made of separate coaches

Think of a goods train at a Nagpur yard. Each coach is a separate box with a hook on its back end, and that hook is coupled to the **next** coach. No coach knows how long the train is, where it started or what number it is in the line. It knows one thing only: **which coach is hooked behind it.** The engine at the front is the only thing the yard master holds on to.

That is a **linked list**. Each box is a **node** holding two things: a value, and a pointer called `next` to the following node. The last node's `next` is `None`, like a final coach with nothing coupled to it.

```
head
 ↓
[1|•]──▶[2|•]──▶[3|•]──▶[4|None]
```

```python
class Node:
    def __init__(self, val, next=None):
        self.val = val
        self.next = next
```

### How it differs from an array

Arrays, from the memory lesson, sit in one solid block, so index `i` is a quick arithmetic jump. A linked list's nodes can be **anywhere in memory**. To reach the fifth node, you must start at `head` and follow `next` four times.

| | Array | Linked list |
|---|---|---|
| Jump to the i-th item | O(1) | O(i), you must walk |
| Insert or delete at a known node | O(n), shift everything | **O(1)**, change two hooks |
| Memory | One block, cache friendly | Scattered, plus a pointer per node |
| Grow | Occasional resize | Just add a node |

So linked lists are for situations where you insert and remove often and rarely jump to a numbered position. They are also a favourite of interviewers, because they test whether you can **move pointers without losing anything**. That second reason is why we are here.

### The task: reverse the list

Turn `1 → 2 → 3 → 4` into `4 → 3 → 2 → 1`. The values stay in their nodes. Only the **hooks** change: each coach is uncoupled from the one behind it and coupled to the one in front.

```
before:  1 ─▶ 2 ─▶ 3 ─▶ 4 ─▶ None
after:   None ◀─ 1 ◀─ 2 ◀─ 3 ◀─ 4        head is now the node holding 4
```

### The tempting plan, and the trap

The first idea: walk the list, and for each node, point its `next` at the node before it.

```python
cur.next = prev          # flip the hook
```

Look at what that does to node 1 when `cur` is node 1 and `prev` is `None`:

```
before:   1 ─▶ 2 ─▶ 3 ─▶ 4
after:    1 ─▶ None          ← and 2, 3, 4 are now unreachable
```

**The moment we overwrite `cur.next`, we lose the only link to node 2.** Nobody else points at it. The rest of the train has been uncoupled and left in the yard, and we cannot find it. In a language with garbage collection it quietly disappears, and in C it leaks.

This is the single most important idea in the lesson: **before you change a pointer, save what it currently points to.**

### The three pointers

The standard fix uses three names:

```
prev   the node already reversed (starts as None: the new tail points at nothing)
cur    the node we are about to flip (starts at head)
nxt    a saved copy of cur.next, taken BEFORE the flip
```

Each round does four things, in this exact order:

```python
nxt = cur.next      # 1. save the rest of the list
cur.next = prev     # 2. flip the hook
prev = cur          # 3. step prev forward
cur = nxt           # 4. step cur forward to the saved node
```

### The code

```python
def reverse(head):
    prev, cur = None, head
    while cur:
        nxt = cur.next
        cur.next = prev
        prev = cur
        cur = nxt
    return prev          # the new head

# build 1 → 2 → 3 → 4 and reverse it
head = Node(1, Node(2, Node(3, Node(4))))
new_head = reverse(head)     # 4 → 3 → 2 → 1
```

When the loop ends, `cur` is `None` (we ran off the end), and `prev` holds the last real node, which is the new head.

### The cost

```
each node is visited once, with four constant-time steps

time    O(n)
space   O(1)       three pointers, no new nodes
```

Contrast with the "easy" way: copy all the values into an array, reverse the array and rebuild a list. That's O(n) time too, but O(n) extra memory and it creates new nodes. The pointer way reuses the existing ones.

### Reading the diagram

The picture draws four boxes with arrows between them, and **two pointer labels**: `prev`, shown as `None` (nothing), and `cur`, resting on the first node. The `next` arrows still point forward: 1→2→3→4. Before the next step, predict what the arrows will look like after the first flip: which one changes, and which stay the same?

### What an interviewer will push on

*"Reverse a linked list."* "I walk with `prev` and `cur`. Before changing `cur.next`, I save it in `nxt`, since otherwise the rest of the list is lost. Then I point `cur` back at `prev` and advance both. When `cur` runs out, `prev` is the new head. O(n) time, O(1) space."

*"Can you do it recursively?"* "Yes: reverse the rest, then make the next node point back at this one and set this node's `next` to `None`. It's O(n) time but uses O(n) call stack."

> **New words**
> - **Node:** one box in a linked list, holding a value and a pointer to the next node.
> - **Pointer (reference):** a handle that tells you where another object lives.
> - **Head:** the first node of the list, the only one we hold on to.
> - **Dangling / lost node:** one that no pointer reaches any more.

### Check yourself

**1. Why can't you do `cur.next = prev` first and save `nxt` afterwards?**
The assignment overwrites the only link to the rest of the list, so there would be nothing left to save.

**2. How long does it take to reach the 500th node of a linked list, versus an array?**
500 steps by following links, against one step for an array.

## 2
### Flipping the first node

We begin with `prev = None`, `cur = node 1`. One full round of the loop.

### The state before

```
prev = None
cur  = [1]
list:   [1|•]──▶[2|•]──▶[3|•]──▶[4|None]
```

### The four actions

```
1. nxt = cur.next       nxt = [2]            save the rest
2. cur.next = prev      [1].next = None      flip the hook
3. prev = cur           prev = [1]           advance prev
4. cur = nxt            cur = [2]            advance cur
```

### The state after

```
prev = [1]      cur = [2]

[1|None]         [2|•]──▶[3|•]──▶[4|None]
   ↑ prev           ↑ cur
```

Two separate pieces now exist:

- A **reversed part**: just node 1, whose `next` is `None`. It is the tail of the final answer
- An **untouched part**: nodes 2, 3, 4, still hooked up in their original direction

### The invariant

> **At the start of every round, `prev` is the head of the already-reversed list, and `cur` is the head of the not-yet-reversed list.**

At the very start, the reversed list is empty (`prev = None`) and the unreversed list is the whole thing (`cur = head`). Each round moves **one node** from the front of the unreversed part to the front of the reversed part. When the unreversed part is empty, we are done.

### Think of it as a stack of plates

Here's another picture. Hold two stacks of plates. The right stack is the original list, and you take plates off the top (front) of it one at a time. Each one you place on top of the left stack. The left stack ends up in the opposite order.

```
right (original)   left (reversed)
   1                   (empty)
   2
   3
   4

take 1 →   2 / 3 / 4        1

take 2 →   3 / 4            2 / 1       the newest is on top
```

Moving the top of one stack to another reverses the order, and that is exactly what each round does with the hooks.

### Why `nxt` has to exist

The picture after step 2 of the round shows what would have happened without it:

```
after "cur.next = prev" but with no saved nxt:

[1|None]      ???
              [2]──▶[3]──▶[4]      nobody holds a pointer to [2] any more
```

With `nxt` in hand, we can still reach `[2]`. Without it, the rest of the list floats away. It costs one extra variable and saves the whole list.

### The arrows in the diagram

The picture shows `next` arrows as an array of indexes. After round one the arrows read: node 1's `next` is None, and nodes 2 and 3 still point forward. In the lesson's data, `next` is `[None, 2, 3, None]`, meaning: the first node has no next, the second points at the third, the third points at the fourth, the fourth has no next. **Only one entry changed**, the first, and that is all one round does.

### Trace table

```
 round │ cur  │ nxt  │ cur.next becomes │ prev after │ cur after
───────┼──────┼──────┼──────────────────┼────────────┼──────────
   1   │ [1]  │ [2]  │ None             │ [1]        │ [2]
```

### Edge cases

An empty list and a one-node list are worth checking before going on:

```
head = None          while cur: never runs.  returns prev = None   ✓
head = [7]           round 1: nxt = None, [7].next = None, prev = [7], cur = None
                     returns [7]                                    ✓
```

Neither needs a special case. This is a mark of a good loop invariant: the edge cases fall out for free.

### Reading the diagram

Node 1 is tinted found, and the `prev` pointer rests on it, while `cur` moved to node 2. The first arrow, from 1, now points at nothing. The other arrows are as before. Predict the next frame fully: which node's arrow flips, to point at what, and where do `prev` and `cur` go?

### What an interviewer will push on

*"What invariant does your loop keep?"* "`prev` heads the reversed part and `cur` heads the remainder. Every round moves one node from the front of the remainder to the front of the reversed part."

> **New words**
> - **Reversed part / remainder:** the two pieces the list is split into while the loop runs.

### Check yourself

**1. After round one, what is node 1's `next`?**
`None`. It is now the tail of the reversed list.

**2. What does the list look like if `head` is `None`?**
There is nothing to do. The loop never runs and the function returns `None`.

## 3
### Flipping the second node

`prev` is node 1 and `cur` is node 2. Another round.

### The state before

```
prev = [1]
cur  = [2]

[1|None]      [2|•]──▶[3|•]──▶[4|None]
   ↑ prev        ↑ cur
```

### The four actions

```
1. nxt = cur.next       nxt = [3]
2. cur.next = prev      [2].next = [1]       the hook now points BACKWARD
3. prev = cur           prev = [2]
4. cur = nxt            cur = [3]
```

### The state after

```
[2|•]──▶[1|None]        [3|•]──▶[4|None]
   ↑ prev                  ↑ cur
```

The reversed part has grown to `2 → 1`, and the untouched remainder is `3 → 4`. **The new node went in at the front of the reversed part**, which is why the reversed list reads in the opposite order.

### Where do we hold the reversed list?

Look at the picture and find the head of the reversed list: it is `prev`, not the original `head`. The original `head` variable still points at node 1, which is now the **tail**. If the code kept using `head` after the loop, it would have a one-node list. This is a bug that appears often in interviews:

```python
reverse(head)
print(head.val)      # still 1, but node 1 is now the LAST node
```

The function's return value, `prev`, is the only correct handle. Callers must write `head = reverse(head)`.

### A hazard to look out for: cycles

After a flip, nodes 1 and 2 point at each other only if we make an error, such as flipping a node twice. Look at the state: 2 points at 1, and 1 points at `None`. No loop. But if the code forgot `[1].next = None` in round one and left it pointing at node 2, then 1 → 2 → 1 would form a **cycle**, and any later walk would never end. This is one more reason `prev = None` at the start: it gives the original head a proper `None` for its new `next`.

### Doing it by hand

A quick manual method you can use on a whiteboard, which also catches mistakes. Draw the arrows as a row of `next` values:

```
node:       1     2     3     4
next:       2     3     4     None          start

after r1:   None  3     4     None
after r2:   None  1     4     None
after r3:   None  1     2     None
after r4:   None  1     2     3
```

Read the last row: 1's next is None (it's the tail), 2's next is 1, 3's next is 2, and 4's next is 3. Walk from node 4: 4 → 3 → 2 → 1 → None. ✓

### Trace table

```
 round │ cur  │ nxt  │ cur.next becomes │ prev after │ cur after
───────┼──────┼──────┼──────────────────┼────────────┼──────────
   1   │ [1]  │ [2]  │ None             │ [1]        │ [2]
   2   │ [2]  │ [3]  │ [1]              │ [2]        │ [3]
```

### How an array reversal compares

When reversing an array in place you swap items from both ends toward the middle, using two pointers (that was the opposite-ends lesson). A list cannot do that cheaply: there is no `a[n − 1 − i]`, since reaching the last node costs O(n). The list reversal is not a swap, it's a **relinking**. The elements stay where they are in memory. Only the direction of the hooks changes.

### Reading the diagram

Node 1 is now tinted done (finished) and node 2 is tinted found (just processed), and the `prev` pointer sits on node 2 while `cur` has moved to node 3. The arrows now read: 1 has no next, and 2 points backward at 1. Predict the third round: which arrow changes, and how will the reversed part look?

### What an interviewer will push on

*"Why do callers need the return value?"* "After reversal the old head is the tail. The new head is `prev` when the loop ends, so the function must return it, and the caller must reassign."

> **New words**
> - **Relinking:** changing which node each node points to, without moving any node.

### Check yourself

**1. After round two, in what order does the reversed part read from `prev`?**
2, then 1: `[2] → [1] → None`.

**2. Which variable is the head of the reversed list while the loop runs?**
`prev`.

## 4
### Flipping the third node

`prev` is node 2 and `cur` is node 3. The shape of each round is now familiar.

### The state before

```
[2|•]──▶[1|None]        [3|•]──▶[4|None]
   ↑ prev                  ↑ cur
```

### The four actions

```
1. nxt = cur.next       nxt = [4]
2. cur.next = prev      [3].next = [2]
3. prev = cur           prev = [3]
4. cur = nxt            cur = [4]
```

### The state after

```
[3|•]──▶[2|•]──▶[1|None]        [4|None]
   ↑ prev                          ↑ cur
```

The reversed part is `3 → 2 → 1`. The remainder is just `[4]`.

### The real list, not just a diagram

It's worth asking what this looks like in memory, since the whole lesson is about pointers. Suppose the nodes live at these addresses:

```
address   value   next
0x10        1     0x20
0x20        2     0x30
0x30        3     0x40
0x40        4     None
```

Reversing never moves a node. It rewrites only the `next` column:

```
address   value   next (after full reversal)
0x10        1     None
0x20        2     0x10
0x30        3     0x20
0x40        4     0x30
```

Four writes. The values, and the addresses where they live, are untouched. That is why it is O(1) extra space: we edited existing nodes and created none.

### The cost of each round

```
nxt = cur.next      1 read
cur.next = prev     1 write
prev = cur          1 copy of a pointer
cur = nxt           1 copy of a pointer
```

Four tiny operations, regardless of the size of the list. **That makes the whole thing exactly n rounds of constant work: O(n).**

### A common misreading: reversing the values

Some people reverse a list by walking it, collecting the values into a Python list, reversing that and writing the values back:

```python
vals = []
cur = head
while cur:
    vals.append(cur.val); cur = cur.next
vals.reverse()
cur = head
for v in vals:
    cur.val = v; cur = cur.next
```

It works and is O(n) time, but O(n) extra space, and it **modifies the values and not the structure**. If other code holds references to specific nodes (say, "the node with id 7"), that node now contains a different value. The pointer version keeps each node's identity. In interviews, the pointer version is what's asked.

### The recursive version, to see the connection

The same reversal written recursively, which some interviewers ask for as a follow-up:

```python
def reverse_rec(head):
    if head is None or head.next is None:
        return head
    new_head = reverse_rec(head.next)    # reverse everything after
    head.next.next = head                # the next node points back at me
    head.next = None                     # I become the tail
    return new_head
```

It reads: "reverse the rest, then hook me onto the end of it." On `1 → 2 → 3 → 4`: the recursion goes down to node 4, returns it as the new head, and as each call unwinds, node 3 is hooked after 4, then 2 after 3, then 1 after 2. It does the same four flips, in the opposite order of discovery. But it uses **O(n) space for the call stack**, from the recursion lesson, and can hit Python's recursion limit on a long list. The loop is the safer answer.

### Trace table

```
 round │ cur  │ nxt  │ cur.next becomes │ prev after │ cur after
───────┼──────┼──────┼──────────────────┼────────────┼──────────
   1   │ [1]  │ [2]  │ None             │ [1]        │ [2]
   2   │ [2]  │ [3]  │ [1]              │ [2]        │ [3]
   3   │ [3]  │ [4]  │ [2]              │ [3]        │ [4]
```

### Reading the diagram

Nodes 1 and 2 are tinted done, node 3 is tinted found, and the pointer `prev` is on node 3 while `cur` is on the last node, 4. **The arrows in the picture are now `None, 1, 2` for the first three nodes, pointing backwards, and `None` for node 4 still.** One round remains. Predict the arrow node 4 will get, and where `cur` will end up after it.

### What an interviewer will push on

*"What is the space cost of the recursive version?"* "O(n) for the call stack, one frame per node, which can overflow on a very long list. The iterative version uses O(1)."

> **New words**
> - **Call stack:** the memory used to track pending function calls, one entry per active call.

### Check yourself

**1. After round three, what does the remainder contain?**
Just the last node, `[4]`.

**2. How many node `next` fields are written in a full reversal of n nodes?**
n, one per node.

## 5
### The last node

`prev` is node 3 and `cur` is node 4, the last one. Its `next` is `None`, so `nxt` will be `None`.

### The state before

```
[3|•]──▶[2|•]──▶[1|None]        [4|None]
   ↑ prev                          ↑ cur
```

### The four actions

```
1. nxt = cur.next       nxt = None            (nothing after node 4)
2. cur.next = prev      [4].next = [3]
3. prev = cur           prev = [4]
4. cur = nxt            cur = None            ← the loop is about to end
```

### The state after

```
[4|•]──▶[3|•]──▶[2|•]──▶[1|None]        cur = None
   ↑ prev
```

All four nodes are reversed. `cur` is `None`, so the condition `while cur` is false and the loop ends.

### Why `nxt = None` is not a problem

At the last node, saving `cur.next` gives `None`. That is fine: `None` is a valid value to store, and `cur = nxt` simply sets `cur` to `None`, which is exactly the signal "no more nodes." We never *use* `nxt` as a node, only assign it. The common crash is writing `nxt.next` or `cur.next.next` somewhere in the loop, which would fail on the last node. Keep to the four lines and it never happens.

### The new head

At this moment the whole reversed list starts at `prev`, which is node 4. The old head, node 1, is the tail. **Where is the head of the answer stored?** In `prev`, and nowhere else. That is why the function ends with `return prev` and not `return cur` (which is `None`) or `return head` (which is the old head).

```
return cur     ✗   always None
return head    ✗   a one-node list [1]
return prev    ✓   the full reversed list
```

Of the three wrong places to look, `head` is the most dangerous, because it silently returns a valid-looking, tiny list.

### Verifying the result

Walk the result from `prev`:

```python
def to_list(head):
    out = []
    while head:
        out.append(head.val)
        head = head.next
    return out

head = Node(1, Node(2, Node(3, Node(4))))
print(to_list(reverse(head)))      # [4, 3, 2, 1]
```

A helper like `to_list` is worth writing in every linked-list problem. It lets you test in one line instead of tracing pointers by eye.

### Trace table

```
 round │ cur  │ nxt  │ cur.next becomes │ prev after │ cur after
───────┼──────┼──────┼──────────────────┼────────────┼──────────
   1   │ [1]  │ [2]  │ None             │ [1]        │ [2]
   2   │ [2]  │ [3]  │ [1]              │ [2]        │ [3]
   3   │ [3]  │ [4]  │ [2]              │ [3]        │ [4]
   4   │ [4]  │ None │ [3]              │ [4]        │ None
```

### Variations that use the same four lines

The reversal loop is a building block. Interviewers hide it inside bigger problems:

| Problem | How reversal is used |
|---|---|
| **Reverse a sublist** between positions `m` and `n` | Run the loop for `n − m + 1` rounds, then reattach both ends |
| **Reverse in groups of k** | Reverse k nodes, then link the group to the next one |
| **Palindrome list** | Find the middle (next lesson), reverse the second half, compare with the first |
| **Reorder list** `1→n→2→n−1…` | Find the middle, reverse the second half, then interleave |
| **Add two numbers stored in reverse** | Not reversal, but the same pointer care |

The palindrome check is a good one to know: it needs O(1) space by reversing half the list in place, and it combines this lesson with the next one.

### Reversing a part: the extra care

For a sublist, you need two more pointers: the node just before the part (`before`) and the first node of the part (`start`), which will become its tail. After reversing, `before.next` must point at the new head of the part, and `start.next` at the node after the part:

```python
def reverse_between(head, m, n):
    dummy = Node(0, head)
    before = dummy
    for _ in range(m - 1):
        before = before.next
    start = before.next                 # will become the tail of the part
    prev, cur = None, start
    for _ in range(n - m + 1):
        nxt = cur.next
        cur.next = prev
        prev, cur = cur, nxt
    before.next = prev                  # reconnect the front
    start.next = cur                    # reconnect the back
    return dummy.next
```

The `dummy` node (also called a sentinel) in front means that even when `m = 1`, there is a `before` node to attach to. You will see it again in the merging lesson.

### Reading the diagram

Three nodes are tinted done, node 4 is tinted found, and `prev` is on node 4 with **`cur` gone: it is `None`.** The arrows are `None, 1, 2, 3`, all pointing backwards. The structure is complete, and only the handover is left. Say which variable names the head of the answer and why `head` can't.

### What an interviewer will push on

*"Reverse the nodes between positions m and n."* "I find the node before position m, reverse n − m + 1 nodes with the standard loop, then reconnect: the node before points at the new front of the segment, and the old first node of the segment points at whatever followed the segment. A dummy node handles m = 1."

> **New words**
> - **Sentinel (dummy) node:** an extra node placed before the head so that edge cases need no special handling.
> - **Sublist:** a contiguous run of nodes inside a longer list.

### Check yourself

**1. What is `nxt` in the last round, and is it a problem?**
It is `None`. That's fine, since it is only assigned to `cur` to end the loop.

**2. Which one of `prev`, `cur` and `head` holds the reversed list after the loop?**
`prev`.

## 6
### The answer

The list reads `4 → 3 → 2 → 1`. The head is `prev`, the node holding 4. The function returns it.

### The final picture

```
head (new)
  ↓
[4|•]──▶[3|•]──▶[2|•]──▶[1|None]
```

The picture's values array now reads `[4, 3, 2, 1]` from the new head, with no `next` array needed since the nodes are in order.

### The cost

```
time    O(n)     one pass, four constant steps per node
space   O(1)    prev, cur, nxt: three pointers, no new nodes
```

Compare with the options:

| Method | Time | Extra space | Keeps node identity |
|---|---|---|---|
| Iterative pointer flip | O(n) | O(1) | Yes |
| Recursive | O(n) | O(n) stack | Yes |
| Copy values to an array, reverse, write back | O(n) | O(n) | No (values move) |
| Push onto a stack and rebuild | O(n) | O(n) | Depends |

### Why the loop is correct, in two sentences

The invariant says `prev` heads the reversed part and `cur` heads the rest. Each round moves one node from the rest to the reversed part, so when the rest is empty, all of it is in the reversed part, in the opposite order.

### Writing it in an interview

A calm order of events, which interviewers appreciate:

1. Draw `1 → 2 → 3 → None` with `prev` and `cur`
2. Say the trap aloud: "if I flip first, I lose the rest, so I save `next` first"
3. Write the four lines
4. Trace one round on the board
5. Check the empty and one-node cases
6. State the complexity

Step 2 is the one that tells the interviewer you understand the problem and haven't just memorised the code.

### Common bugs

| Bug | Symptom |
|---|---|
| Flip before saving `nxt` | The list is cut after the first node |
| `return head` | A one-node list |
| Forgetting `prev = None` at the start | The old head keeps a stale `next`, giving a cycle |
| Advancing `cur = cur.next` after the flip | Moves backwards, loops forever between two nodes |
| Not handling `head is None` | Usually fine with this loop, but a recursive version crashes |

The fourth is a classic. After `cur.next = prev`, the value `cur.next` no longer leads forward, so `cur = cur.next` takes a step **backward**, to `prev`. Then the next round flips again, and the two nodes alternate forever. That is why we use the saved `nxt`.

### A mental check for any pointer problem

Whenever you change a pointer in a linked list, ask: **"Does anything else still reach what this pointer used to lead to?"** If the answer is no, save it first. This one question prevents most linked-list bugs, in reversal, deletion, insertion and splicing.

### The whole answer, in one minute

> "I reverse the hooks and not the values. I keep `prev`, starting at `None`, and `cur`, starting at the head. In each round I first save `cur.next`, because the flip would otherwise lose the rest of the list, then set `cur.next` to `prev`, and advance `prev` to `cur` and `cur` to the saved node. The invariant is that `prev` heads the reversed part and `cur` the remainder. When `cur` is `None`, `prev` is the new head. It's O(n) time and O(1) space, and it works for empty and one-node lists without special cases."

### Reading the diagram

The last frame shows the values as `4, 3, 2, 1`, all four tinted found, with a single pointer `head` at the first cell. The arrows are all in order. Compare with the first frame and say which things changed (the arrows and the head) and which did not (the values and where the nodes live in memory).

### What an interviewer will push on

*"What are the common bugs in reversing a linked list?"* "Losing the rest of the list by flipping before saving `next`, returning the old head instead of `prev`, and advancing with `cur.next` after the flip, which walks backwards."

*"How would you check if a linked list is a palindrome in O(1) space?"* "Find the middle with fast and slow pointers, reverse the second half in place, walk both halves comparing values, and optionally reverse the second half back."

> **New words**
> - **Node identity:** a node being the same object, with the same address, before and after an operation.

### Check yourself

**1. What are the new head and the new tail after reversing `1 → 2 → 3 → 4`?**
The head is the node holding 4, and the tail is the node holding 1, whose `next` is `None`.

**2. What goes wrong if you advance with `cur = cur.next` after `cur.next = prev`?**
`cur.next` now points backwards, so `cur` moves back to `prev` and the loop bounces between two nodes forever.

**3. Why does this algorithm need no special case for an empty list?**
The loop condition `while cur` is false immediately, and `prev` is still `None`, which is the right answer.
