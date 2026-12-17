## 1
### House number 47

You are delivering a parcel to number 47 on a long street where every plot is exactly 10 metres wide and they are numbered in order from 0.

**You don't knock on 46 doors to find it.** You do a sum: 47 plots × 10 metres = 470 metres from the start of the street. You drive 470 metres and stop. It would be just as quick for number 4,700.

That is the whole secret of an array, and everything else in this lesson, the fast parts and the slow parts, follows from it.

### Memory is a street

Your computer's memory is a very long row of bytes, and **each byte has a number, its address.** When you create an array of four integers, the computer reserves one unbroken stretch of that row and puts the values in it side by side.

Say the stretch begins at address 1000, and each integer takes 8 bytes:

```
a = [5, 2, 9, 4]

address   1000    1008    1016    1024
         ┌───────┬───────┬───────┬───────┐
         │   5   │   2   │   9   │   4   │
         └───────┴───────┴───────┴───────┘
index        0       1       2       3
```

Now you write `a[2]`. **The computer doesn't search for anything. It calculates:**

```
address of a[i]  =  start  +  i × size

address of a[2]  =  1000   +  2 × 8    =  1016
```

One multiplication, one addition and it goes straight there. Read what is at 1016: **9.**

### Why that is O(1)

Look at the formula and notice what isn't in it. **The length of the array doesn't appear.** `a[2]` costs one multiply and one add whether the array has four elements or four million. So does `a[3999999]`.

```
a[2]          in an array of 4           1000 + 16
a[3_999_999]  in an array of 4 million   1000 + 31,999,992

same work
```

Reading or writing any index is therefore **O(1), constant time.** This property has a name, **random access**: you can jump to any position without passing through the others.

### Two requirements

The formula only works because of two things, and it's worth naming them, since removing either gives you a different data structure:

1. **The elements are contiguous.** Side by side, with no gaps. If number 2 lived somewhere else entirely, `start + 2 × size` would point at garbage
2. **Every slot is the same size.** If some elements took 8 bytes and others 500, you'd have to add up all the earlier sizes to find element i

"But my Python list holds strings of different lengths." It does, and the trick is one level of indirection: **the slots hold addresses of the objects, and every address is 8 bytes.** The formula finds the slot, and the slot tells you where the string is.

```
words = ["hi", "Thiruvananthapuram"]

         ┌────────┬────────┐
slots    │ → 5200 │ → 7840 │     same size each: 8 bytes
         └───┬────┴───┬────┘
             ▼        ▼
           "hi"   "Thiruvananthapuram"
```

### Why indexes start at 0

The formula also answers an old beginner's question. **The index is a distance from the start.** The first element is zero steps from the start: `1000 + 0 × 8 = 1000`. Once you read `a[i]` as *"go i slots past the beginning"*, starting at 0 stops being strange, and so does the fact that the last index is `len(a) - 1`.

### What is fast and what isn't

Being able to compute *where* an element is does not tell you anything about *what* is in it. Keep the two questions apart:

| Question | Cost | Why |
|---|---|---|
| What is at index 2? | **O(1)** | Compute the address |
| Set index 2 to 7 | **O(1)** | Same |
| How long is it? | **O(1)** | The length is stored |
| **Is 9 in here? Where?** | **O(n)** | You must look at the values |
| What is the largest? | O(n) | Same |

*"Index to value"* is instant. *"Value to index"* is a search. When you find yourself needing the second one repeatedly, that is the cue for a hash map.

### A bonus you don't see in Big-O

One more consequence of being contiguous, which explains why arrays often beat cleverer structures in practice. **When the CPU reads address 1000, it fetches the neighbouring 64 bytes or so at the same time**, into a small, very fast memory called the cache.

So while you loop over an array, the next several elements have usually arrived before you ask for them. A linked list, whose nodes are scattered, gets no such help. **Both are O(n) to traverse, and the array can be several times faster.**

### Edges

The most common bugs with indexing are at the two ends, and they behave differently by language:

```python
a = [5, 2, 9, 4]

a[4]     # IndexError: valid indexes are 0..3
a[-1]    # 4   Python counts back from the end
```

The second is a trap in interviews. **If a calculation accidentally produces `i = -1`, Python won't complain. It will quietly read the last element**, and you'll get a wrong answer instead of an error. Java throws. C reads whatever happens to be there. Check your boundaries deliberately.

### Reading the picture

Four boxes holding 5, 2, 9 and 4, with a pointer `i` at index 2 and the 9 marked found. **Say the calculation that got there, using a start address of 1000 and 8-byte slots.** Then say how the calculation would change if there were a million more boxes to the right. It wouldn't.

### What an interviewer will push on

*"Why is array access O(1)?"* "Because elements are stored contiguously and are the same size, so the address of element i is start plus i times the element size. That's one arithmetic operation, independent of the array's length."

*"What's the trade-off compared with a linked list?"* "Arrays give O(1) access by index and good cache locality, and pay O(n) to insert or delete in the middle. A linked list can splice in O(1) if you already hold the node, and takes O(n) to reach position i."

> **New words**
> - **Address:** the number identifying a location in memory.
> - **Contiguous:** stored in one unbroken stretch, with each element directly after the previous one.
> - **Random access:** the ability to reach any element directly by its index, in constant time.

### Check yourself

**1. An array of 4-byte integers starts at address 2000. What is the address of `a[5]`?**
2000 + 5 × 4 = 2020.

**2. Is finding whether 42 appears in an unsorted array O(1), since array access is O(1)?**
No. Access by index is O(1). Finding a value means examining elements one by one, which is O(n).

## 2
### Making room on the bench

Five friends are sitting on a bench at a bus stop, shoulder to shoulder, no gaps. **A sixth arrives and wants to sit second from the left**, next to their sister.

There is no free space there. So everyone from that position onwards has to **shuffle one place to the right**, one after another. If they wanted to sit at the far right end, nobody would move at all. If they insist on the far left, everybody does.

That is insertion into an array, completely.

### Why they have to move

It follows from the previous step. **An array promises that element i is at `start + i × size`, with no gaps.** So you can't squeeze a new element between two others. Every element after the insertion point gets a new index, and therefore must physically move to a new address.

### Watch it, one move at a time

Insert 7 at index 1 of `[5, 2, 9, 4]`. The array needs one more slot at the end, and then the values shift, **starting from the right:**

```
start                  [ 5 | 2 | 9 | 4 | _ ]

move 4 right           [ 5 | 2 | 9 | _ | 4 ]
move 9 right           [ 5 | 2 | _ | 9 | 4 ]
move 2 right           [ 5 | _ | 2 | 9 | 4 ]

write 7 in the hole    [ 5 | 7 | 2 | 9 | 4 ]
```

Three moves and one write. In code, this is what `a.insert(1, 7)` does for you:

```python
def insert(a, i, value):
    a.append(None)                        # make a slot
    for k in range(len(a) - 1, i, -1):    # right to left
        a[k] = a[k - 1]                   # shift right
    a[i] = value

a = [5, 2, 9, 4]
insert(a, 1, 7)
print(a)          # [5, 7, 2, 9, 4]
```

### Why right to left?

This detail is worth understanding, because it comes up in many in-place problems. **Try it left to right and watch the data get destroyed:**

```
[ 5 | 2 | 9 | 4 | _ ]

copy index 1 into 2    [ 5 | 2 | 2 | 4 | _ ]    the 9 is GONE
copy index 2 into 3    [ 5 | 2 | 2 | 2 | _ ]    the 4 is GONE
copy index 3 into 4    [ 5 | 2 | 2 | 2 | 2 ]

a row of 2s
```

Each copy overwrote a value that hadn't been moved yet. **Going right to left, every copy lands in a slot whose value has already been saved.**

> The rule: when shifting elements right within the same array, work from the right. When shifting left, work from the left.

### The cost

How many elements move? **Everything from the insertion point to the end**, which is `n - i`:

```
array of n = 1,000,000 elements

insert at index 0          1,000,000 moves   worst
insert at index 500,000      500,000 moves   middle
insert at index 999,990           10 moves   near the end
insert at the end                  0 moves   best
```

The worst case is n moves and the average is n/2. Both are **O(n)**, since Big-O drops the ½.

### Where this bites

One insertion is nothing. **The trouble is an insertion inside a loop.** Suppose you want a list in reverse order, and write it like this:

```python
out = []
for x in data:
    out.insert(0, x)      # O(n) each time
```

It reads nicely. But the first insert moves 0 elements, the second moves 1, the third 2:

```
0 + 1 + 2 + … + (n − 1)  =  n(n − 1)/2   →   O(n²)

n = 100,000   →   5 billion moves. minutes
```

The fix is to add at the cheap end and reverse once:

```python
out = []
for x in data:
    out.append(x)         # O(1) each
out.reverse()             # O(n), once
```

```
n = 100,000   →   200,000 steps. milliseconds
```

Same result, 25,000 times less work. **Seeing `insert(0, ...)` inside a loop should make you stop.**

### If you need both ends

Sometimes adding at the front really is the operation you need, for instance in a queue. **Then use a structure built for it.** Python has `collections.deque`, which adds and removes at either end in O(1):

```python
from collections import deque

q = deque()
q.appendleft(7)    # O(1)
q.append(9)        # O(1)
```

Choosing the structure whose cheap operations match what your algorithm does most is a large part of this subject.

### Summary of the costs

| Operation | Python | Cost |
|---|---|---|
| Add at the end | `a.append(x)` | **O(1)** on average |
| Insert at index i | `a.insert(i, x)` | O(n − i) |
| Insert at the front | `a.insert(0, x)` | **O(n)** |
| Concatenate to make a new list | `[x] + a` | O(n), and a copy |
| Front of a deque | `q.appendleft(x)` | **O(1)** |

### Reading the picture

There are two rows. **The top one is caught mid-shift: the 2 appears twice**, at index 1 and index 2, because it has been copied right and its old slot hasn't been overwritten yet. The highlighted boxes are the ones that moved. **The bottom row is the result**, with 7 in the hole. Count the highlighted boxes and you have the cost. Then say how many would be highlighted if the 7 had gone in at index 3.

### What an interviewer will push on

*"What's the cost of inserting into the middle of an array?"* "O(n), because every element after the insertion point shifts one place to keep the array contiguous."

*"Merge sorted array `b` into sorted array `a`, which has spare space at the end, in place."* This is the right-to-left rule as a full problem. Fill from the back, taking the larger of the two last elements each time, so nothing that is still needed gets overwritten. O(m + n) time and O(1) extra space.

> **New words**
> - **Shift:** moving elements to adjacent positions to open or close a gap.
> - **In place:** modifying the existing array instead of building a new one.
> - **Deque:** a double-ended queue, with O(1) insertion and removal at both ends.

### Check yourself

**1. How many elements move when you insert at index 3 of an array of 10 elements?**
7: the elements at indexes 3 through 9.

**2. Why is building a list with `insert(0, x)` in a loop O(n²)?**
Each insertion shifts everything already in the list, so the work is 0 + 1 + 2 + … + (n − 1), which grows with n².

## 3
### Someone gets up

Back on the bench at the bus stop. **The person second from the left gets up and leaves.** There is now a gap in the middle of the row.

If the rule of this bench is *no gaps*, then everyone to the right of the gap shuffles one place left to close it. And if the person who left had been at the far right end, **nobody would need to move at all.**

Deletion is insertion in a mirror, and by now you can probably predict the whole step.

### Why the gap can't stay

It's fair to ask why we don't just leave a hole. **Because of the formula again.** The array promises that element i is at `start + i × size`, and that its n elements are at indexes 0 to n − 1. With a hole at index 1:

```
[ 5 | _ | 2 | 9 | 4 ]

what is a[1]?        nothing
what is a[2]?        2, which is now the SECOND element, at the third address
how long is it?      5 slots, 4 values
```

Every piece of code that loops over the array would have to check for holes, and *the third element* and *index 2* would stop meaning the same thing. **Keeping it contiguous keeps indexing simple and fast.** The price is paid at deletion time.

### Watch it

Remove the element at index 1 from `[5, 7, 9, 4]`. This time shift **left**, so work from the **left**:

```
start                  [ 5 | 7 | 9 | 4 ]
                             ▲ remove

move 9 left            [ 5 | 9 | 9 | 4 ]
move 4 left            [ 5 | 9 | 4 | 4 ]

drop the last slot     [ 5 | 9 | 4 ]
```

Two moves and the length goes down by one. In code:

```python
def delete(a, i):
    value = a[i]
    for k in range(i, len(a) - 1):    # left to right
        a[k] = a[k + 1]               # shift left
    a.pop()                           # drop last slot
    return value

a = [5, 7, 9, 4]
delete(a, 1)
print(a)          # [5, 9, 4]
```

Python's `a.pop(1)` and `del a[1]` do exactly this.

### The cost, by position

The number of elements that move is the number **after** the one removed, `n - i - 1`:

```
array of n = 1,000,000 elements

remove index 0           999,999 moves   worst
remove index 500,000     499,999 moves   middle
remove the last                0 moves   O(1)
```

So, the two lines from the summary of this step: **removing from the middle is O(n), and removing the last element is O(1).**

That asymmetry is worth designing around. `a.pop()` with no argument removes from the end and is instant. `a.pop(0)` removes from the front and moves everything.

### Two operations in one

Watch out for `a.remove(x)`, which takes a **value** and not an index. **It has to find the value first and then close the gap:**

```python
a.remove(9)
# 1. search for 9        O(n)
# 2. shift the tail left O(n)
# still O(n) in total, but both halves are real work
```

### The classic bug: deleting while looping

Here is a mistake that nearly everybody makes once. **Remove all the zeros from a list:**

```python
a = [1, 0, 0, 2]
for i, x in enumerate(a):
    if x == 0:
        a.pop(i)
print(a)    # [1, 0, 2]   ◀── a zero survived
```

Trace it. At `i = 1` we remove the first zero. **Everything shifts left, so the second zero is now at index 1.** But the loop moves on to `i = 2`, and never looks at it.

```
i = 1    [ 1 | 0 | 0 | 2 ]   see 0, remove it
                  ↓
         [ 1 | 0 | 2 ]       second zero slid INTO index 1
i = 2            ▲           loop looks here. it has been skipped
```

And even if it were correct, it would be O(n²), with a shift per removal.

### Remove many in one pass

The right way handles both problems at once, and the technique is worth learning now because it returns as the **read/write pointer** pattern later in the course. **Keep a second index for where the next survivor should go:**

```python
def remove_all(a, unwanted):
    write = 0
    for x in a:               # read every element once
        if x != unwanted:
            a[write] = x      # keep it, packed to the left
            write += 1
    del a[write:]             # drop the leftover tail
```

```
[ 1 | 0 | 0 | 2 ]    read 1  keep → write at 0
[ 1 | 0 | 0 | 2 ]    read 0  skip
[ 1 | 0 | 0 | 2 ]    read 0  skip
[ 1 | 2 | 0 | 2 ]    read 2  keep → write at 1
[ 1 | 2 ]            drop the tail
```

Every survivor moves **once, directly to its final place.** O(n) time and O(1) extra space, however many elements are removed.

### The pair of tables

Insertion and deletion, side by side:

| Where | Insert | Delete |
|---|---|---|
| At the end | **O(1)** average | **O(1)** |
| In the middle | O(n) | O(n) |
| At the front | O(n) | O(n) |
| k items in one pass, packed | — | **O(n) total** |

### Reading the picture

The row now reads 5, 9, 4. **The 7 has gone and the last two boxes are highlighted: those are the two values that each moved one place left.** Cover the picture and reconstruct the array from before the deletion. Then say which single element you could have removed from that original array with no highlighted boxes at all.

### What an interviewer will push on

*"Remove every occurrence of a value from an array in place."* Use a write index: scan once, copy each element that should stay to `a[write]` and increment `write`. O(n) time, O(1) space. Explain why the naive version with `pop` inside the loop is both O(n²) and buggy, since it skips elements after each removal.

> **New words**
> - **Tail:** the elements of an array after a given position.
> - **Write index:** a second position marking where the next kept element should be stored during a single pass.

### Check yourself

**1. How many elements move when you remove index 2 from an array of 8 elements?**
5: the elements at indexes 3 through 7.

**2. Why does removing items from a Python list while iterating over it with `enumerate` skip elements?**
A removal shifts the following elements left by one, so the next element moves into the index just visited, while the loop advances past it.

## 4
### The list that never fills up

Something should be bothering you. **An array is one fixed stretch of memory, reserved when it is created.** And yet you have written code like this hundreds of times:

```python
a = []
for i in range(1_000_000):
    a.append(i)
```

You never said how big it would be. **It grew from nothing to a million.** How, if the stretch is fixed? And how, if growing is hard, is `append` supposed to be O(1)?

### It can't grow in place

Start with the problem. An array of four values sits at addresses 1000 to 1031, and it is full:

```
 1000   1008   1016   1024   1032
┌──────┬──────┬──────┬──────┬───────────────────┐
│  5   │  2   │  9   │  4   │  someone else's   │
└──────┴──────┴──────┴──────┴───────────────────┘
                              ▲
                    a fifth element would go here.
                    that memory is already in use
```

**You can't just extend it.** Whatever the program allocated next is living at 1032. It is like wanting one more bedroom when your house is built wall to wall with the neighbour's.

### So it moves house

There is only one option, and it is a bit brutal:

1. **Allocate a new, bigger block** somewhere else
2. **Copy every element** into it
3. **Free the old block**
4. Add the new element

```
BEFORE   capacity 4, length 4
┌───┬───┬───┬───┐
│ 5 │ 2 │ 9 │ 4 │   full
└───┴───┴───┴───┘
  │   │   │   │     copy all four
  ▼   ▼   ▼   ▼
AFTER    capacity 8, length 5
┌───┬───┬───┬───┬───┬───┬───┬───┐
│ 5 │ 2 │ 9 │ 4 │ 8 │   │   │   │   three spare
└───┴───┴───┴───┴───┴───┴───┴───┘
```

This is a **dynamic array**, and it is what Python's `list`, Java's `ArrayList`, Go's slice and C++'s `vector` all are underneath. It keeps two numbers: the **length**, how many elements you have, and the **capacity**, how many it has room for.

### A working one, in twenty lines

It is short enough to write, and writing it removes the mystery:

```python
class DynArray:
    def __init__(self):
        self.cap = 1
        self.n = 0
        self.data = [None] * self.cap

    def append(self, x):
        if self.n == self.cap:
            self._grow()
        self.data[self.n] = x        # O(1)
        self.n += 1

    def _grow(self):
        bigger = [None] * (self.cap * 2)
        for i in range(self.n):      # O(n) copy
            bigger[i] = self.data[i]
        self.data = bigger
        self.cap *= 2
```

### But then append is O(n)?

That `_grow` copies everything. **So a single `append` can cost O(n).** How can anybody call append O(1)?

Because it happens rarely, and you can count exactly how rarely. Append 16 items, starting with capacity 1:

```
append #   1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16
copies     0  1  2  0  4  0  0  0  8  0  0  0  0  0  0  0
              ▲  ▲     ▲           ▲
           grow to 2  4   8          16

total copies:  1 + 2 + 4 + 8  =  15
```

**Sixteen appends cost fifteen copies in total: less than one each.** And it holds at any size. To reach a million elements, the copies are 1 + 2 + 4 + … + 524,288, which adds up to about a million. **One copy per element, on average, forever.**

This kind of average has a name: **amortised.** *Append is amortised O(1)*: an individual call can be slow, and any long run of calls costs O(1) per call.

It is like an annual railway pass. ₹12,000 is a painful day in January and ₹33 a day over the year.

### Why double?

The factor matters more than you might guess. **Suppose it grew by a fixed 10 slots each time instead:**

```
reach 1,000,000 elements by growing +10 slots

100,000 resizes, copying on average 500,000 elements each
= 50,000,000,000 copies        ◀── O(n²)

reach 1,000,000 by doubling

20 resizes
= about 1,000,000 copies       ◀── O(n)
```

**Fifty thousand times more work.** As the array gets bigger, each copy gets more expensive, so the resizes must get proportionally rarer. Multiplying the capacity by a constant does that. Adding a constant doesn't. (Real implementations use factors between about 1.125 and 2. Any factor above 1 gives amortised O(1).)

### The price

Two things are being paid for this. **Memory**: just after a resize, up to half the capacity is empty. And **an occasional pause**: the append that triggers a copy of ten million elements takes a noticeable fraction of a second, which matters in a game loop or a trading system and hardly ever elsewhere.

### If you know the size, say so

That leads to the callout on this step: **if you know the final size, pre-allocate it.**

```python
# grows about 20 times along the way
a = []
for i in range(n):
    a.append(f(i))

# one allocation
a = [0] * n
for i in range(n):
    a[i] = f(i)
```

In Java it is `new ArrayList<>(n)`, and in Go `make([]int, 0, n)`.

One Python trap comes attached. **`[[]] * 3` doesn't make three lists. It makes three references to one list:**

```python
rows = [[]] * 3
rows[0].append(7)
print(rows)        # [[7], [7], [7]]

rows = [[] for _ in range(3)]   # three separate lists
```

`[0] * n` is fine, because integers can't be modified. For nested lists, use the comprehension.

### Reading the picture

Two rows again. **The top one is labelled capacity 4, full: every box is taken.** The bottom is labelled capacity 8, holds the same four values followed by the new 8 and has three empty slots. Count how many values had to be copied to get from one to the other, and how many appends can now happen before anything is copied again.

### What an interviewer will push on

*"Why is appending to a dynamic array O(1) if it sometimes has to copy everything?"* "It's amortised O(1). Capacity doubles when it's full, so resizes get exponentially rarer. The total copying for n appends is 1 + 2 + 4 + … + n, which is less than 2n, so the average per append is constant."

*"What if it grew by a fixed amount?"* "Then there'd be about n/k resizes each copying O(n), so n appends would cost O(n²)."

> **New words**
> - **Dynamic array:** an array that replaces itself with a larger copy when it runs out of room.
> - **Capacity:** the number of elements the current block can hold, as opposed to the length in use.
> - **Amortised:** averaged over a long sequence of operations, so that occasional expensive ones are spread across many cheap ones.

### Check yourself

**1. A dynamic array with capacity 8 holds 8 elements and doubles when full. What happens on the next append?**
It allocates a block of 16, copies the 8 elements into it and writes the new element in slot 8.

**2. Is every individual `append` O(1)?**
No. The one that triggers a resize is O(n). Append is O(1) amortised, meaning on average over many calls.

## 5
### A question worth asking

You run the seating for a shared taxi stand. **There are a lakh of names on a waiting board, in no particular order**, stored as an array, and people cancel all the time. Every cancellation is a deletion from somewhere in the middle, and step 3 says that costs O(n): shift everything after it left.

Fifty thousand moves, on average, to remove one name.

Now look again at the description. **"In no particular order."** Why are we going to all that trouble to preserve an order that nobody cares about?

### The trick

If order doesn't matter, you don't need to shift anything. **Take the last element, put it in the hole and drop the last slot.**

Delete index 1 from `[5, 7, 9, 4]`:

```
start                 [ 5 | 7 | 9 | 4 ]
                            ▲         ▲
                          remove     last

copy last into hole   [ 5 | 4 | 9 | 4 ]

drop the last slot    [ 5 | 4 | 9 ]        done
```

**One copy and one pop. O(1)**, whether the array has four elements or four crore. It is usually called **swap-remove**, or swap and pop.

It is what you would do yourself with a row of books where the order didn't matter. You pull one out of the middle and, instead of sliding forty books along, move the one from the end into the gap.

### In code

```python
def swap_remove(a, i):
    value = a[i]
    a[i] = a[-1]      # last element fills the hole
    a.pop()           # O(1): removing from the end
    return value

a = [5, 7, 9, 4]
swap_remove(a, 1)
print(a)              # [5, 4, 9]
```

Three lines. It works because it only uses the two operations that were cheap all along: **writing to an index, and removing from the end.**

### Check the edges

Whenever a trick feels this neat, test the awkward cases before trusting it. **What if the element being removed is the last one?**

```
a = [5, 7, 9],  i = 2

a[2] = a[-1]     →  a[2] = 9     copies it onto itself. harmless
a.pop()          →  [5, 7]       ✓
```

**What if there is only one element?**

```
a = [5],  i = 0
a[0] = a[-1]  →  no change
a.pop()       →  []   ✓
```

Both work with no special cases. An empty array raises an error, which is correct, since there is nothing to remove. Running these two or three cases in your head is a habit worth showing in an interview.

### What it costs you

**The order changes.** The 4, which was last, is now second. That is the whole price, and it is sometimes unaffordable:

| The array is | Swap-remove? |
|---|---|
| A pool of active connections | **Yes.** Order is meaningless |
| Particles in a game | **Yes** |
| The set of free seat numbers | **Yes** |
| Messages in a chat | **No.** Order is the point |
| A sorted array you binary search | **No.** It would no longer be sorted |
| A queue of people waiting their turn | **No.** Someone jumps the queue |

So, look back at the taxi board. If it is only *who is currently waiting*, swap-remove. **If it is first come, first served, don't**, or the person who arrived last will find themselves second in line and there will be words.

### While iterating

One subtlety if you use it inside a loop. **After a swap-remove, a new and unexamined element is sitting at index i.** So don't advance:

```python
i = 0
while i < len(a):
    if should_remove(a[i]):
        swap_remove(a, i)    # don't advance: check what moved in
    else:
        i += 1
```

It is the skipped-element bug from step 3 in a slightly different form.

### A classic built on it

This trick is the heart of a well-known interview problem, and seeing it shows how small ideas combine. **Design a set that supports insert, delete and *get a random element*, all in O(1).**

Think about what each operation wants:

- *Random element* wants an **array**: pick a random index
- *Delete x* wants to know **where x is**, without searching: that is a **hash map** from value to index
- And deleting from the array in O(1) wants... **swap-remove**

```python
import random

class RandomSet:
    def __init__(self):
        self.items = []
        self.where = {}               # value -> index

    def insert(self, x):
        if x in self.where:
            return
        self.where[x] = len(self.items)
        self.items.append(x)

    def delete(self, x):
        if x not in self.where:
            return
        i = self.where.pop(x)
        last = self.items.pop()
        if i < len(self.items):       # x wasn't last
            self.items[i] = last
            self.where[last] = i      # it moved: update

    def random(self):
        return random.choice(self.items)
```

The line that people forget is `self.where[last] = i`. **The last element has a new index, and anything that remembered its old one must be told.** That is the general hazard of swap-remove: indexes held elsewhere go stale.

### The lesson on one card

Everything about arrays, derived from one formula:

```
element i lives at  start + i × size

so:
  read or write index i      O(1)   compute the address
  find a value               O(n)   must look
  insert in the middle       O(n)   shift right, from the right
  delete in the middle       O(n)   shift left, from the left
  add or remove at the end   O(1)   nothing shifts  (amortised)
  delete, order irrelevant   O(1)   move the last into the hole
```

If you forget any row, you can rebuild it by drawing four boxes and asking what has to move.

### Reading the picture

The row reads 5, 4, 9, with the 4 marked. **The starting array was 5, 7, 9, 4: say which value was deleted and which single value moved.** Then put the ordinary deletion from step 3 beside it, which produced 5, 9, 4 from the same start. Same elements remain, different order, different cost.

### What an interviewer will push on

*"Can you delete from an array in O(1)?"* "If order doesn't matter, yes: overwrite the element with the last one and pop. If order matters, no, the tail has to shift. And if other structures hold indexes into the array, I need to update the index of the element that moved."

*"Design insert, delete and getRandom in O(1)."* A dynamic array for random choice, a hash map from value to index for lookup and swap-remove for deletion, updating the moved element's index in the map.

> **New words**
> - **Swap-remove:** deleting an element by overwriting it with the last element and shrinking the array by one.
> - **Stale index:** a stored position that no longer points at the intended element because elements have moved.

### Check yourself

**1. What is `[10, 20, 30, 40, 50]` after swap-removing index 0?**
`[50, 20, 30, 40]`. The last element fills the hole and the array shrinks by one.

**2. Why can't you swap-remove from an array that you binary search?**
Binary search requires the array to be sorted, and swap-remove moves the last element into the middle, which breaks the ordering.

**3. In the RandomSet, what goes wrong if `self.where[last] = i` is left out?**
The map still records the moved element's old index, which is now out of range or belongs to something else, so a later delete of that element removes the wrong item or fails.
