## 1
### Two runners on a track

Two friends, Kavya and Arjun, jog on a track at Cubbon Park in Bengaluru. Kavya runs at one lap-length per ten minutes, Arjun at double that speed. If the track is a **closed loop**, Arjun will eventually come up behind Kavya from behind and pass her, because he is faster and the track has no end. If the track is a **straight path** that ends at a gate, Arjun simply reaches the gate first and stops, and never meets Kavya again.

So by watching whether the fast runner ever catches the slow one, you can tell whether the path loops or ends. Nobody has to count laps or draw a map. That is the whole idea of **fast and slow pointers**, also called the tortoise and the hare, or **Floyd's cycle detection**.

### The problem

A linked list is supposed to end with `None`. If a bug links a late node back to an earlier one, a walk along `next` pointers never ends. Here's a list with six nodes, where node 6 points back at node 3:

```
[1] ─▶ [2] ─▶ [3] ─▶ [4] ─▶ [5] ─▶ [6]
               ▲                    │
               └────────────────────┘
```

Walking it from the head gives 1, 2, 3, 4, 5, 6, 3, 4, 5, 6, 3, … forever. **How can we tell, without getting stuck in the loop ourselves?**

Cycles are not just a puzzle. They appear as an infinite loop in a corrupted file system, a circular dependency between services, a bug in an LRU cache, and in the hash functions used to crack passwords.

### The straightforward way: remember where you've been

Keep a set of visited nodes. If you ever step on one that is already in the set, there is a loop.

```python
def has_cycle_set(head):
    seen = set()
    while head:
        if head in seen:
            return True
        seen.add(head)
        head = head.next
    return False
```

It is correct and O(n) in time. But the set holds up to n nodes: **O(n) memory.** On a list of a hundred million nodes, that is a lot of RAM to answer a yes or no. Can we use O(1)?

### The clever way: two speeds

Use two pointers starting at the head:

```
slow   moves one step at a time
fast   moves two steps at a time
```

Move both in each round. Two outcomes are possible:

- **No cycle**: `fast` reaches `None` (the end). We answer "no cycle"
- **A cycle**: both pointers end up inside the loop, and `fast` keeps closing in on `slow`. They must meet. We answer "cycle"

```python
def has_cycle(head):
    slow = fast = head
    while fast and fast.next:
        slow = slow.next
        fast = fast.next.next
        if slow is fast:
            return True
    return False
```

Two names, no set. **O(1) space.**

### Why the loop condition is `fast and fast.next`

Fast jumps two nodes at once, so we must check both that `fast` exists and that `fast.next` exists, otherwise `fast.next.next` would be an error on the very last node. If either is `None`, fast has reached the end of a straight list: no cycle.

### Why they must meet: the gap argument

This is the part most people accept without proof. Suppose both pointers are inside the loop. Look at the **gap** between them, measured as the number of steps fast must go forward to reach slow.

```
each round:  slow moves 1,  fast moves 2   →   fast gains 1 step on slow
             so the gap shrinks by exactly 1
```

The gap shrinks by one every round, so it passes through every value on the way down: …, 3, 2, 1, 0. **It cannot skip over zero**, because it only ever changes by one. When the gap is 0, fast is standing on slow: they meet. If fast moved by *three* steps per round, the gap would shrink by two each time and could jump from 1 to −1, **skipping** the meeting point, and in some loop sizes that would fail forever. Two steps (a difference of exactly one) is what makes the guarantee.

### The cost

```
Slow does at most (n) steps before they meet.  Fast does twice that.

time    O(n)
space   O(1)       two pointers
```

For the meeting itself: once slow enters the loop (after μ steps), fast is already somewhere inside it, and the gap is less than the loop length λ. So they meet within another λ rounds. Total rounds ≤ μ + λ ≤ n.

### What else this trick does

Two speeds turn out to solve a family of problems that would otherwise need a count:

| Question | How |
|---|---|
| Does the list have a cycle? | Fast meets slow |
| Where does the cycle start? | After the meeting, reset one pointer to the head and move both one step at a time |
| How long is the cycle? | After meeting, keep one pointer still and count steps for the other to come back |
| What is the middle node? | When fast reaches the end, slow is halfway |
| What is the k-th node from the end? | Move fast k steps ahead first, then move both together |

### Reading the diagram

Six boxes are drawn with arrows between them, and **the arrow out of node 6 curls back to node 3.** That arrow is the cycle. The pointers are not yet placed. Before the next step, trace the walk by hand from the head: say the first eight nodes you visit, and notice where the sequence begins to repeat.

### What an interviewer will push on

*"Detect a cycle in a linked list."* "Two pointers, slow moving one step and fast moving two. If fast reaches the end there is no cycle. If there is one, both enter it and the gap closes by one per round, so they must meet. That's O(n) time and O(1) space, against the O(n) memory of a visited set."

> **New words**
> - **Cycle:** a path that returns to a node it has already visited, so it never ends.
> - **Fast and slow pointers (tortoise and hare):** two pointers moving at different speeds along the same list.
> - **Floyd's algorithm:** the name for the two-speed cycle detection method.

### Check yourself

**1. Why does a straight list make `fast` reach `None`?**
It has a last node whose `next` is `None`, and fast moves along `next` pointers until it arrives there.

**2. Why would moving fast by three steps risk missing the meeting?**
The gap would shrink by two per round and could jump from 1 to −1, skipping 0, so the pointers might pass each other forever depending on the loop length.

## 2
### The first move

Both pointers start at the head, node 1. We move once: slow by one step, fast by two.

### The state before

```
slow = fast = [1]
list:  [1] ─▶ [2] ─▶ [3] ─▶ [4] ─▶ [5] ─▶ [6] ─┐
                      ▲                          │
                      └──────────────────────────┘
```

### The move

```
slow = slow.next            [1] → [2]
fast = fast.next.next       [1] → [2] → [3]
```

```
slow = [2]
fast = [3]
```

Is `slow is fast`? No: node 2 and node 3 are different. Continue.

### What the picture shows

Slow, tinted blue, is on node 2, and fast, tinted amber, is on node 3. Two colours are a good idea to adopt on a whiteboard as well: it prevents you swapping them in your head. **Slow is the one that has travelled less.**

### The relationship between them

After `t` rounds:

```
slow has moved t steps         → at node t + 1
fast has moved 2t steps        → 2t steps from the head (before looping)
distance between them          → t steps
```

So the distance from slow to fast, **going forward**, is `t`. After one round that's one step (node 2 to node 3). Every round it grows by one while both pointers are still on the straight part of the path. The gap grows... until fast hits the loop, wraps around, and the gap measured the other way starts to shrink.

### Why we can't just compare the pointers' positions by number

There is no node number stored inside a node. We use `is` (identity) to compare the objects themselves, as in `slow is fast`. Comparing `slow.val == fast.val` would be a mistake: two different nodes can hold the same value, such as `[1, 2, 1]`, and we would claim a meeting that didn't happen.

```python
if slow is fast:          # same object in memory ✓
if slow.val == fast.val:  # same value, possibly different nodes ✗
```

This is worth saying aloud in an interview. Use `is` for node comparison, always.

### Trace table

```
 round │ slow │ fast │ meet?
───────┼──────┼──────┼───────
   0   │ [1]  │ [1]  │ start
   1   │ [2]  │ [3]  │ no
```

### Why start both at the head

Starting them at different places would be fine for a cycle test, but both at head is the standard so that the later "find the start of the cycle" reasoning works. The start also means that in a one-node list `[1]` pointing to itself, the first round gives `slow = fast = [1]` (slow moves to its own next, which is itself, and fast moves twice, ending at itself too), and they meet. A one-node self-loop is a cycle, and it is caught.

### How the simplest edge cases behave

```
head = None            while fast: false immediately → False
head = [1], next None  fast.next is None → loop doesn't run → False
head = [1] → [1]       round 1: slow = [1], fast = [1], slow is fast → True
head = [1] → [2] → None   round 1: slow=[2], fast = [2].next = None?
```

For the last one: fast starts at `[1]`, `fast.next` is `[2]`, so the loop runs; `fast = fast.next.next = [2].next = None`. Then `slow is fast` is false, and the next `while` check, `fast and ...`, fails because `fast` is `None`. The function returns False. ✓

### Reading the diagram

Node 2 is tinted blue (slow) and node 3 amber (fast), with the arrows unchanged. The `next` array in the picture, `[1, 2, 3, 4, 5, 2]`, says node indexes: node 6's `next` is index 2, which is node 3. Predict the next frame: where will each pointer be, and will fast have reached the loop?

### What an interviewer will push on

*"Why do you compare with `is` and not `==`?"* "I need to know whether the two pointers are the same node. Two different nodes may hold equal values, and comparing values would report a meeting that didn't happen."

> **New words**
> - **Identity (`is`):** whether two names refer to the very same object.

### Check yourself

**1. After one round on this list, where are slow and fast?**
Slow is at node 2 and fast is at node 3.

**2. What does the loop do for a one-node list pointing to itself?**
Both pointers stay on that node after one round, they are identical, and the function returns True.

## 3
### Fast enters the loop

The second round. Slow goes from node 2 to node 3. Fast goes from node 3 to node 5.

### The state before

```
slow = [2]
fast = [3]
```

### The move

```
slow = slow.next            [2] → [3]
fast = fast.next.next       [3] → [4] → [5]
```

```
slow = [3]       ← this is the first node OF the cycle
fast = [5]
```

### Slow arrives at the cycle's mouth

Node 3 is where the cycle starts, because it is the node that node 6 points back to. Notice that slow is now **exactly at the entrance** of the loop, while fast is already inside, having entered earlier. **Fast got in first, because it moves faster.** Slow follows.

```
tail (not in the loop):   [1] ─▶ [2]
loop:                     [3] ─▶ [4] ─▶ [5] ─▶ [6] ─┐
                            ▲                        │
                            └────────────────────────┘
```

Let me name the pieces, since the argument later needs them:

```
μ (mu)      length of the straight part before the loop:  2   (nodes 1, 2)
λ (lambda)  length of the loop:                           4   (nodes 3, 4, 5, 6)
```

### How far apart are they now?

Inside the loop, measure the gap as the number of steps fast would need to go *forward* to land on slow:

```
loop positions:   [3]  [4]  [5]  [6]  then back to [3]
slow at [3]  (loop position 0)
fast at [5]  (loop position 2)
```

Fast is at position 2. To reach slow at position 0, going forward: 5 → 6 → 3, which is **2 steps**. So the gap is 2.

### Since fast is chasing from behind

Here is the picture. On a circular track, fast is "behind" slow by 2 steps (it must run 2 more to land where slow is). Every round, fast gains one step. So:

```
gap 2  →  after one round, gap 1  →  after two rounds, gap 0  →  meet
```

We can predict the meeting in two more rounds, before running them. The table will show it.

### The pointers keep their tones

Slow is blue, tinted on node 3, and fast is amber, on node 5. They are in the loop, but this is only the beginning of the chase.

### Trace table

```
 round │ slow │ fast │ gap (fast → slow, forward) │ meet?
───────┼──────┼──────┼────────────────────────────┼───────
   0   │ [1]  │ [1]  │  —  (not in a loop yet)    │ start
   1   │ [2]  │ [3]  │  —                          │ no
   2   │ [3]  │ [5]  │  2                          │ no
```

### Doing this on paper

A way to do this reliably on a whiteboard: write the nodes of the cycle in a ring, and put an **S** and an **F** on them:

```
        [3]S ── [4]
         │        │
        [6] ── [5]F
```

Each round, move S one place clockwise, and F two. After round 3, S on [4], F on [3]... Let's verify with a different count in the next step. Doing this by hand on a ring catches mistakes more quickly than reasoning in your head.

### What if the loop is very long?

Suppose the tail μ is tiny and the loop λ is a million nodes. Fast enters the loop almost at once, and slow enters after μ rounds. At that moment the gap could be up to λ − 1 (nearly a million), and it takes that many rounds to close. **Total rounds are at most μ + λ.** Both are at most n, so the work is O(n). It does not become quadratic, because the pointers never go around the loop more than about once.

### Reading the diagram

Slow, in blue, is on node 3, and fast, in amber, on node 5. **Slow stands at the loop's entrance, where node 6's arrow lands.** Only two more rounds are needed, per the gap. Predict where each pointer will be after the next round.

### What an interviewer will push on

*"How long can it take for the pointers to meet?"* "At most the tail length plus the cycle length, so O(n). Slow needs μ rounds to enter the loop, and after that the gap, at most λ − 1, closes by one per round."

> **New words**
> - **Tail (μ):** the part of the list before the cycle starts.
> - **Cycle length (λ):** the number of nodes in the loop.
> - **Gap:** how many forward steps fast needs to reach slow.

### Check yourself

**1. What are μ and λ for this list?**
μ = 2 (nodes 1 and 2 before the loop) and λ = 4 (nodes 3, 4, 5, 6).

**2. After round 2, how many rounds will it take for them to meet, given the gap?**
Two, since the gap is 2 and shrinks by one each round.

## 4
### Fast laps around

The third round. Slow moves from node 3 to node 4. Fast moves from node 5 to node 6 to node 3, **wrapping round the loop**.

### The state before

```
slow = [3]
fast = [5]
```

### The move

```
slow = slow.next            [3] → [4]
fast = fast.next.next       [5] → [6] → [3]
```

```
slow = [4]
fast = [3]
```

Fast has just gone around the corner: its second step took it from node 6 back to node 3, along the curved arrow.

### The gap, again

On the ring:

```
loop positions:   [3]=0  [4]=1  [5]=2  [6]=3
slow at [4]  (position 1)
fast at [3]  (position 0)
```

Fast is at position 0, slow at position 1. To go forward from fast to slow is **1 step**. The gap is 1, down from 2. ✓ As predicted, it shrank by one.

### What the picture is telling you

Look at the image carefully: fast, amber, is on node 3, which is *earlier* in the list than slow, blue, on node 4. It looks as if fast is behind slow. **It is, in loop terms:** fast is exactly one step behind. One more round, and fast moves two, slow one, closing the one-step gap to zero.

This is the mental flip that confuses people. In a straight list, "fast ahead" means a larger index. In a cycle, there's no "ahead" or "behind"; there is only the **forward distance** around the ring.

### Why they can't pass each other without meeting

This is the nice part. Could fast jump *over* slow without landing on it? Look at the gap of 1:

```
gap 1:   fast at position 0,  slow at position 1

after one round:
  slow moves 1  →  position 2
  fast moves 2  →  position 2          the same!  they meet
```

Fast takes two single steps. After its **first** single step, it is at position 1, where slow *was*. But slow moved at the same time, to position 2. Then fast's second step lands on position 2. They coincide. The only worry would be a gap of **0 or negative**, and a gap of 1 gives exactly 0.

Compare with an imaginary hare moving three steps and gap 1: slow → position 2, fast → position 3. Now fast is **ahead** by 1 and the new gap is the loop length minus 1. It overshot, and may do so repeatedly. That's why the speed difference must be exactly one.

### What if the gap were 2 and then...

```
gap 2 → (round) → gap 1 → (round) → gap 0
```

Always passes through 1 on the way to 0. Never from 2 to 0 directly... hold on: **the gap changes by exactly one per round**, so from 2 it goes to 1. ✓

### Trace table

```
 round │ slow │ fast │ gap │ meet?
───────┼──────┼──────┼─────┼───────
   0   │ [1]  │ [1]  │  —  │ start
   1   │ [2]  │ [3]  │  —  │ no
   2   │ [3]  │ [5]  │  2  │ no
   3   │ [4]  │ [3]  │  1  │ no
```

### Floyd's algorithm in other places

The same two-speed idea powers more than linked lists. It detects a cycle in **any sequence defined by repeated application of a function**, `x → f(x)`:

- **Happy number**: replace a number by the sum of the squares of its digits, repeatedly. It either reaches 1 or loops forever. Fast and slow detect the loop without a set
- **Find the duplicate number** in an array of n+1 values from 1 to n: treat `i → a[i]` as a linked list. The duplicate is the entrance of the cycle. That's O(1) space with no changes to the array
- **Pollard's rho** factoring algorithm uses it to find cycles in a pseudo-random sequence

```python
def is_happy(n):
    def step(x):
        return sum(int(d) ** 2 for d in str(x))
    slow, fast = n, step(n)
    while fast != 1 and slow != fast:
        slow = step(slow)
        fast = step(step(fast))
    return fast == 1
```

Here `x → step(x)` plays the role of `node → node.next`.

### Reading the diagram

Slow, blue, has moved to node 4. Fast, amber, has wrapped around to node 3. In the picture, fast sits **to the left** of slow. Resist the urge to call that "behind": forward from node 3 you reach node 4 in one step. One more round and the meeting happens. Predict the meeting node before looking at the next step.

### What an interviewer will push on

*"Where else does fast and slow apply?"* "To any sequence generated by repeatedly applying a function, such as happy numbers, or finding the duplicate in an array where each value points to an index. In each case I treat 'next' as the function and look for a cycle in O(1) space."

> **New words**
> - **Forward distance:** the number of steps needed to go from one node to another following `next`.
> - **Happy number:** a number whose repeated digit-square sum reaches 1.

### Check yourself

**1. Why does fast appear to the left of slow, though it is the faster one?**
The list is a loop, so fast has gone around it. Only the forward distance matters, and here fast is one step behind slow.

**2. In the happy-number version, what plays the role of `node.next`?**
The function that takes a number to the sum of the squares of its digits.

## 5
### They meet

The fourth round. Slow moves from node 4 to node 5. Fast moves from node 3 to node 4 to node 5. **Both land on node 5.**

### The state before

```
slow = [4]
fast = [3]
```

### The move

```
slow = slow.next            [4] → [5]
fast = fast.next.next       [3] → [4] → [5]
```

```
slow = [5]
fast = [5]       slow is fast  →  return True
```

**They are on the same node.** The list has a cycle.

### What the meeting tells us, and what it does not

It tells us there is a cycle. It does **not** tell us where the cycle starts: the meeting point (node 5) is not the entrance (node 3). The meeting is somewhere inside the loop, wherever the chase happened to end.

```
entrance of the loop:   node 3
where they met:         node 5
```

If the interviewer asks "where does the cycle begin?", there is a neat second phase.

### Finding the start of the cycle

After they meet, put one pointer back at the head, and keep the other at the meeting point. Now move **both one step at a time.** They meet again, and this time **at the start of the cycle.**

```python
def cycle_start(head):
    slow = fast = head
    while fast and fast.next:
        slow = slow.next
        fast = fast.next.next
        if slow is fast:
            p = head
            while p is not slow:
                p = p.next
                slow = slow.next
            return p              # the entrance
    return None
```

On our list: reset `p` to node 1. `slow` is at node 5.

```
p:     [1] → [2] → [3]
slow:  [5] → [6] → [3]
```

Two steps each, and both at node 3. ✓

### Why that works

Let μ = 2 be the distance from the head to the loop entrance, λ = 4 the loop length, and let the meeting point be `k` steps past the entrance (here k = 2).

At the meeting, slow has walked `μ + k` steps. Fast has walked twice as many: `2(μ + k)`. Fast has also made some whole number of extra laps `m` of the loop, so:

```
2(μ + k) = (μ + k) + m·λ
   μ + k = m·λ
       μ = m·λ − k
```

That last line says: **the distance from the head to the entrance equals the distance from the meeting point onward, around the loop, to the entrance** (that is `λ − k`, plus any whole laps). So a pointer from the head and a pointer from the meeting point, both moving one step at a time, reach the entrance together.

Check with numbers: μ = 2, λ = 4, k = 2, m = 1 gives `μ = 1·4 − 2 = 2` ✓.

### Measuring the loop

After the pointers meet, hold one still and walk the other until it returns:

```python
def cycle_length(meet):
    n, p = 1, meet.next
    while p is not meet:
        p = p.next
        n += 1
    return n
```

From node 5: 6, 3, 4, 5: four steps. λ = 4 ✓.

### Trace table

```
 round │ slow │ fast │ gap │ meet?
───────┼──────┼──────┼─────┼───────
   0   │ [1]  │ [1]  │  —  │ start
   1   │ [2]  │ [3]  │  —  │ no
   2   │ [3]  │ [5]  │  2  │ no
   3   │ [4]  │ [3]  │  1  │ no
   4   │ [5]  │ [5]  │  0  │ YES
```

### Why a visited set is still sometimes better

The set approach is simpler, and for *finding the start* it is even simpler: the first node you see twice is the entrance. If memory is cheap and the list is short, the set is perfectly fine and less error-prone. Floyd's is the answer when the interviewer says **"in constant space"**, or when the sequence is so long that storing it is out of the question.

| | Set of visited nodes | Fast and slow |
|---|---|---|
| Time | O(n) | O(n) |
| Space | O(n) | **O(1)** |
| Finds the entrance | First repeat | Needs a second phase |
| Needs nodes to be hashable | Yes | No |
| Simplicity | Simplest | Needs the proof |

### Reading the diagram

Node 5 is tinted found, and **the pointer label reads *both*,** since slow and fast share it. The arrows are unchanged. The chase took four rounds. Say aloud what we now know (a cycle exists) and what we don't yet know (its entrance and length), and which of the two follow-up procedures finds each.

### What an interviewer will push on

*"Where does the cycle begin?"* "After the pointers meet, I reset one to the head and move both one step at a time. They meet at the entrance, because the distance from the head to the entrance equals the distance from the meeting point around to the entrance, modulo whole laps."

*"Why does this need exactly two steps for fast?"* "The gap must shrink by exactly one per round so it can't skip over zero. A bigger difference can step past the meeting point, and for some loop lengths never land on it."

> **New words**
> - **Entrance (start of the cycle):** the first node that belongs to the loop.
> - **Meeting point:** the node where slow and fast first coincide, not necessarily the entrance.

### Check yourself

**1. Does the meeting point equal the entrance of the cycle in this list?**
No. They meet at node 5, and the entrance is node 3.

**2. After they meet, what do you do to find the entrance?**
Move one pointer back to the head and advance both one step at a time. They meet at the entrance.

## 6
### The same trick on a straight list

No cycle this time. Take the list `1 → 2 → 3 → 4 → 5 → 6 → None`. Fast and slow still help, in a different way: **finding the middle in one pass.**

### The problem

Return the middle node of a linked list. With an array you would read `a[len // 2]`. With a list, you do not know the length without walking all of it.

The two-pass way: walk once to count, then walk `n // 2` steps to the middle. That is 1.5 passes in total, and works, but it feels wasteful.

### The one-pass way

Run fast and slow again. Fast moves two for slow's one. **When fast reaches the end, slow has covered half the distance.**

```python
def middle(head):
    slow = fast = head
    while fast and fast.next:
        slow = slow.next
        fast = fast.next.next
    return slow
```

Same loop as the cycle check, with no meeting test.

### Run it on six nodes

```
 round │ slow │ fast
───────┼──────┼──────
   0   │ [1]  │ [1]
   1   │ [2]  │ [3]
   2   │ [3]  │ [5]
   3   │ [4]  │ None     ← fast = [5].next.next = [6].next = None
```

After round 3, `fast` is `None`, so the loop stops. **Slow is on node 4**, the middle. The picture shows exactly this: slow at index 3 (the fourth node) and fast at `None`.

### Which middle?

With an even number of nodes there are two middles: nodes 3 and 4. This loop returns the **second** one (node 4). Many problems say *"if there are two middles, return the second"*, which is exactly what this gives. If you need the first middle instead, change the loop condition:

```python
while fast.next and fast.next.next:      # stops one step earlier
```

For an odd count, like `1 → 2 → 3 → 4 → 5`, there is one middle, node 3:

```
 round │ slow │ fast
   0   │ [1]  │ [1]
   1   │ [2]  │ [3]
   2   │ [3]  │ [5]      fast.next is None → stop
```

Slow is on node 3. ✓

### Why it works

Fast moves at twice the speed. By the time fast has covered the whole list (n steps), slow has covered n / 2. It is the same ratio argument as two runners on a straight track: if one runs twice as fast, when the quick one finishes, the slow one is at the halfway mark.

### The k-th node from the end

A third use: *remove the n-th node from the end of the list.* The distance from the end is not known, but a **gap** of fixed size can be built between the pointers:

```python
def nth_from_end(head, n):
    fast = slow = head
    for _ in range(n):
        fast = fast.next            # fast gets n steps ahead
    while fast:
        fast = fast.next
        slow = slow.next            # both move; the gap stays n
    return slow
```

When fast falls off the end, slow is exactly `n` nodes from the end. For `1 → 2 → 3 → 4 → 5` and `n = 2`, fast starts at node 3 after two moves, and when it reaches `None`, slow is on node 4, the second from the end. ✓

To *remove* that node you need the node before it. Start both from a dummy node in front of the head (as in the reversal lesson), and stop slow one earlier. Then `slow.next = slow.next.next` unlinks it. The dummy also covers removing the head itself.

### The middle is a building block

| Problem | Where the middle is used |
|---|---|
| **Palindrome list** | Find the middle, reverse the second half, compare |
| **Sort a linked list** by merge sort | Split at the middle, sort both halves, merge them |
| **Reorder list** | Split, reverse the second half, interleave |
| **Convert a sorted list to a balanced BST** | The middle becomes the root |

The merge sort one is a natural pairing with the next lesson, where we merge two sorted lists.

### The whole answer, in one minute

> "I run two pointers from the head, slow moving one step and fast moving two. To detect a cycle, if fast reaches the end there's none, and if there is one the gap between them shrinks by exactly one each round once both are inside, so they must meet. That is O(n) time and O(1) space. The same speeds find the middle of a straight list, because when fast reaches the end slow is halfway. For the k-th node from the end, I start fast k steps ahead and move both until fast falls off."

### Reading the diagram

The picture shows the straight list, six nodes with no loop arrow back, with **slow, blue, on the fourth node, and fast with nothing under it because it has run off the end.** The middle has been found without ever counting the length. Say what the picture would show for a five-node list, and which node slow would be on.

### What an interviewer will push on

*"Find the middle of a linked list in one pass."* "Fast and slow pointers. When fast reaches the end, slow is at the middle, the second middle for an even count. It's one pass with O(1) space, and no length needed."

*"Remove the n-th node from the end."* "Put a dummy before the head and start two pointers there. Advance the first n + 1 steps, then move both until the first reaches the end. The second is just before the target, so I unlink with `slow.next = slow.next.next`."

> **New words**
> - **Gap (offset) technique:** keeping two pointers a fixed distance apart as they move.
> - **Merge sort:** a sorting method that splits the data in half, sorts each half and merges.

### Check yourself

**1. On `1 → 2 → 3 → 4 → 5`, which node does the middle function return, and why does the loop stop?**
Node 3. After two rounds `fast` is on node 5, whose `next` is `None`, so `fast.next` fails the loop condition.

**2. How would you find the node that is 3rd from the end of an 8-node list?**
Move `fast` 3 steps ahead, then move both until `fast` is `None`. `slow` then sits on the 6th node, the 3rd from the end.

**3. What is the one change that makes the middle function return the first middle of an even list?**
Stop one step earlier with `while fast.next and fast.next.next`.
