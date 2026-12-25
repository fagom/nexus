---
title: Arrays, one house next to another
level: beginner
minutes: 10
summary: "Why the millionth element is as quick to reach as the first, why inserting at the front is expensive, and how a list can grow even though its memory can't."
outcomes:
  - Explain why indexing is O(1)
  - Say what inserting and deleting cost, and where
  - Explain why append is cheap although it sometimes copies everything
  - Delete in O(1) when the order doesn't matter
key_points:
  - An array is one connected piece of memory. The position of an element is a calculation.
  - Inserting and deleting in the middle moves everything behind it.
  - A dynamic array doubles its space when it's full. So append is O(1) on average.
  - If the order doesn't matter, swap with the last one and shorten.
  - Neighbours in memory are fast. That's often why arrays win in practice.
references:
  - {kind: article, title: "Go Slices: usage and internals", url: "https://go.dev/blog/slices-intro", source: Go, minutes: 12, why: "Pointer, length, capacity, with drawings. Explains shared memory best."}
  - {kind: code, title: "CPython: listobject.c", url: "https://github.com/python/cpython/blob/main/Objects/listobject.c", source: CPython, minutes: 10, why: "Look for list_resize. The comment contains the real growth pattern."}
  - {kind: article, title: "Data Locality", url: "https://gameprogrammingpatterns.com/data-locality.html", source: Robert Nystrom, minutes: 25, why: "Why the same number of steps can run at very different speeds."}
  - {kind: article, title: "Time complexity of array/list operations", url: "https://yourbasic.org/algorithms/time-complexity-arrays/", source: YourBasic, minutes: 6, why: "A compact table for Java and Python."}
interview:
  - q: Why is append O(1) if the array sometimes has to be copied?
    level: intermediate
    a: "Because it rarely happens, and more and more rarely. If the space doubles each time, then for n appends the copies add up to 1 plus 2 plus 4 and so on, together less than 2n. Spread over n appends, that's a constant amount each. It's called amortised O(1). A single append can still take long, which matters if I have a hard limit per operation. If I know the size beforehand, I reserve it."
  - q: When do you take a linked list instead of an array?
    level: intermediate
    a: "Rarely. In theory it inserts in O(1), but only if I'm already at the place, and getting there is O(n). And the nodes are scattered in memory, so the processor can't read ahead. It's worth it when I already hold references to the nodes and constantly move them around, as in an LRU cache. For a queue I take a deque."
---
You're delivering a parcel to number 47. The street is dead straight, every plot is exactly 10 metres wide, and the numbers start at 0.

You don't knock on 46 doors. You calculate: 47 × 10 = 470 metres from the corner. **Go there, done.** And number 900,000? Also one calculation.

That's an array. Everything lies next to each other, everything is the same width, so an address is a multiplication. `a[i]` costs **O(1)**.

:::slides
title: Inserting and deleting
frames:
  - {title: "One block", step: 1, text: "Nothing in between, no gaps. That's where the speed comes from, and the trouble too."}
  - {title: "Insert: all have to move up", step: 2, text: "Five friends on a bench, a sixth wants the second place. Everyone from there on shuffles along. At the very front: **n** people."}
  - {title: "Delete: all move back", step: 3, text: "Someone gets up, the gap closes. The same work the other way round."}
:::

| Operation | Cost |
|---|---|
| `a[i]` read or write | O(1) |
| `a.append(x)`, `a.pop()` | O(1) on average |
| `a.insert(0, x)`, `a.pop(0)` | O(n) |
| `x in a` | O(n) |
| `a[i:j]` | O(j − i), it copies |

:::note
kind: warning
title: The most common hidden O(n)
text: "`while a: x = a.pop(0)` looks harmless and is O(n²). For a queue take `collections.deque`, there `popleft()` is O(1)."
:::

## A list that never fills up

An array is a fixed piece of memory. But you can append to a Python list a million times. How?

When it's full, a **larger** piece is reserved, everything is copied over, and the old one is given back.

Sounds terribly expensive. It isn't, because of one trick: **don't make one more place, double it.**

:::slides
title: Growing by doubling
frames:
  - {title: "Full", step: 4, text: "No room left. The next `append` has to move house."}
  - title: "Moved into twice the space"
    text: "Everything has been copied, and the next few places are free. For a while now, append costs almost nothing."
    viz:
      - {type: array, values: [1, 2, 3, 4, 5, null, null, null], tones: {4: found, 5: dim, 6: dim, 7: dim}}
  - title: "Add it all up"
    text: "For 8 appends, 1 + 2 + 4 = 7 copies. For a million appends, around a million. **So about one copy per append.** On average O(1)."
    viz:
      - {type: table, rows: ["space", "copied"], cols: ["1", "2", "3", "4", "5", "6", "7", "8"], cells: [[1, 2, 4, 4, 8, 8, 8, 8], [0, 1, 2, 0, 4, 0, 0, 0]]}
:::

This is called **amortised**: a rare expensive step that's paid for by many cheap ones. Compare it with only ever adding **10** places: for a million appends, that's 100,000 moves, and altogether 50 **billion** copies.

(Real languages grow a little more cautiously. Python by about an eighth, Go and Java by somewhat more. The argument is the same with every fixed factor.)

:::quiz
questions:
  - q: "You know beforehand that exactly 5 million elements are coming. What helps?"
    options: ["Reserve the space straight away", "Nothing, append is O(1)", "Insert at the front", "Use a linked list"]
    answer: 1
    why: "`[None] * n` in Python, `make([]int, 0, n)` in Go, `new ArrayList<>(n)` in Java. It saves all the moving, and the memory for the old copies."
  - q: "`for x in a[:]:` with a list of one million entries. What does the `[:]` cost?"
    options: ["Nothing, it's just a view", "O(log n)", "It changes a", "One complete copy"]
    answer: 4
    why: "In Python, a slice copies. In Go it doesn't, there it's a view of the same memory, and a change is seen by both. Both surprise people."
:::

## Deleting without moving

A waiting list with 100,000 names, **in no order**. Constantly someone cancels. Delete from the middle each time, and move up to 100,000 names?

If the order doesn't matter: put the **last** one in the gap, and shorten.

```python
def remove_at(a, i):
    a[i] = a[-1]
    a.pop()
```

Two steps, no matter how long the list is.

:::slides
title: Swap and shorten
frames:
  - {title: "The last one fills the gap", step: 5, text: "Nobody has to move. The only price is the order."}
  - title: "Remember where each one is"
    text: "If you also keep a dict with name → position, you find the place in O(1) as well. **Then don't forget to update the position of the one who moved.**"
    viz:
      - {type: array, values: ["Asha", "Dev", "Chitra"], tones: {1: found}}
      - {type: map, title: "position", entries: [["Asha", 0], ["Dev", 1], ["Chitra", 2]], tones: {Dev: found}}
:::

## Neighbours are fast

The processor never fetches one number from memory but a whole piece, usually 64 bytes. With an array, the next seven numbers are there already. With a linked list, the next node is somewhere else, and that means waiting again.

So walking over an array is often **many times** faster than over a linked list, though both are O(n).

:::video
youtube_id: MTl8djZFWE0
title: "What is Amortized Time Complexity? - Dynamic Array"
channel: Gaurav Sen
minutes: 12
why: "Adds up the copies on the board, and compares doubling with fixed steps."
:::

:::think
prompt: |
  Remove all zeros from a list with a million numbers, and keep the order. A colleague writes `while 0 in a: a.remove(0)`. What does it cost if half of them are zeros? How do you do it in O(n), and without a second list?
answer: |
  Each round searches from the front (`in`), searches again (`remove`), and then moves everything behind it. That's O(n) per zero, with 500,000 zeros O(n²): in the region of 10¹¹ steps. That takes hours.

  In O(n) with a new list: `[x for x in a if x != 0]`. One line, usually the right answer.

  Without a second list, with **two fingers**: one reads, one writes.

  ```python
  w = 0
  for x in a:
      if x != 0:
          a[w] = x
          w += 1
  del a[w:]
  ```

  The writing finger is never ahead of the reading one, so it never overwrites anything that's still needed. You'll meet exactly this again as "read and write pointers".

  Swapping with the last one would be wrong here, because the order has to stay.
:::
