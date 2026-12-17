## 1
### A shelf with repeats

A librarian in Kottayam has a shelf of eight books, **already in order by volume number**, and the donors have been generous in an unhelpful way:

```
volume   1   1   2   2   2   3   4   4
slot     0   1   2   3   4   5   6   7
```

Two copies of volume 1, three of volume 2. They want **one of each, packed together at the left end of the shelf.** And there is no second shelf and no table. It has to be done on this one.

### The problem, stated

This is *Remove Duplicates from Sorted Array*:

> Given a sorted array, modify it **in place** so that its first k cells hold each distinct value once, in order. Return k.

```
before   [1, 1, 2, 2, 2, 3, 4, 4]
after    [1, 2, 3, 4, _, _, _, _]      return 4
```

The underscores mean *we don't care what is left there.*

### The solutions we are not allowed

It helps to see what the constraint rules out.

**A second array**, copying each new value into it. Easy, and it uses O(n) extra memory.

**Deleting each duplicate where it stands.** In place, but from the arrays lesson: every deletion shifts the whole tail left. With many duplicates that is **O(n²)**, and deleting while looping also skips elements.

```python
i = 1
while i < len(a):
    if a[i] == a[i - 1]:
        a.pop(i)        # shifts everything after i
    else:
        i += 1
```

We want O(n) time **and** O(1) space.

### Two hands

Watch what the librarian actually does, because it is the algorithm.

**Their right hand runs along the shelf, looking at every book in turn.** Their left hand stays behind, **resting on the slot where the next book worth keeping should go.**

- The right hand sees a book they already have → it just moves on
- The right hand sees a volume they don't have yet → they pull it out, put it in the left hand's slot and move the left hand one along

That's all. The right hand is the **read** pointer and the left is the **write** pointer.

```
[ 1   1   2   2   2   3   4   4 ]
      ▲
    write
    read

read  : "what is here?"        moves every time, without exception
write : "where does the next
         keeper go?"           moves only when we keep something
```

### Why they start at 1

Both pointers begin at index 1 and not 0. **The first book is always a keeper**: nothing comes before it for it to be a duplicate of. So slot 0 is already correct, the next keeper will go in slot 1 and the first book worth examining is at slot 1.

### How do we know a book is new?

Here the word **sorted** pays for everything. **In a sorted array, all copies of a value are next to each other.** So to know whether volume 2 has been kept already, we don't search and we don't keep a set. We look at **the last book we kept:**

```
kept so far:  [ 1   2 ]   last kept = 2

reading 2  →  same as last kept  →  duplicate
reading 3  →  different          →  new
```

The last kept book is at index `write − 1`. So the test is one comparison: `a[read] != a[write - 1]`.

### The code

```python
def dedupe(a):
    if not a:
        return 0
    write = 1
    for read in range(1, len(a)):
        if a[read] != a[write - 1]:   # new value?
            a[write] = a[read]        # keep it
            write += 1
    return write
```

Seven lines of substance. The next seven steps run them on our shelf, book by book.

### Isn't writing dangerous?

A reasonable worry: we are overwriting cells of the array while we read from the same array. **Could we destroy a book before the right hand has looked at it?**

No, and the reason is one inequality. **`write` is never ahead of `read`.** They start equal, `read` moves every iteration and `write` moves at most once per iteration. So any slot we write into is one the reader **has already passed, or is standing on.** Its old contents are no longer needed.

That is why this is safe in place, and it is the sentence to say if an interviewer asks.

### Three regions

At any moment, the two pointers divide the shelf into three parts, and seeing them makes the whole technique clear:

```
[   finished   |   rubbish   |   not yet looked at   ]
                ▲             ▲
              write          read

0 .. write-1     the answer so far. correct, packed
write .. read-1  already examined. can be overwritten
read .. n-1      untouched
```

The finished region grows from the left. The untouched region shrinks from the right. **The rubbish region is the space we have freed up by skipping duplicates**, and it gets wider each time we skip one.

### Reading the picture

Eight cells holding 1, 1, 2, 2, 2, 3, 4, 4, **with both pointers, `write` and `read`, at index 1.** The rubbish region has zero width, because nothing has been skipped yet. Predict the first iteration: what is compared with what, and which pointers move?

### What an interviewer will push on

*"Remove duplicates from a sorted array in place."* "I use a read pointer that visits every element and a write pointer marking where the next unique value goes. Because it's sorted, a value is new exactly when it differs from the last one I wrote. O(n) time, O(1) space. It's safe in place because write never gets ahead of read."

> **New words**
> - **Read pointer:** the index that visits every element in order.
> - **Write pointer:** the index at which the next element to be kept will be stored.
> - **Compact:** move the elements that are kept together at one end, closing the gaps.

### Check yourself

**1. Why is it enough to compare `a[read]` with the last kept value?**
The array is sorted, so equal values are adjacent. If the current value were a duplicate of anything kept, it would equal the most recently kept one.

**2. Can the write pointer ever overwrite an element the read pointer hasn't examined?**
No. `write` is always less than or equal to `read`, so every slot written to has already been read.

## 2
### "Got that one"

The librarian's right hand lands on the second book. **It is volume 1.** They already have a volume 1, in slot 0.

They do nothing at all. **The right hand moves on. The left hand stays where it is.**

It is the least eventful step there is, and it is where the technique actually happens: the gap between the two hands is created by moments like this.

### The state before

```
[ 1   1   2   2   2   3   4   4 ]
      ▲
    write = 1
    read  = 1

finished so far:  [ 1 ]
```

### The comparison

```
a[read]        = a[1]  = 1     the book in the right hand
a[write - 1]   = a[0]  = 1     the last book we kept

1 != 1 ?   no.   duplicate
```

The condition is false, so the body of the `if` doesn't run. **Nothing is written and `write` doesn't change.** The `for` loop advances `read` by itself.

### The state after

```
[ 1   1   2   2   2   3   4   4 ]
      ▲   ▲
  write   read = 2

finished:  slot 0
rubbish:   slot 1        ◀── a region has appeared
```

The pointers have separated. **Slot 1 still physically contains a 1, and it no longer matters.** It is free space, waiting for the next keeper.

### Start a trace

One row per book. We'll fill it in as we go:

```
 read │ a[read] │ last kept │ new? │ write after │ array after
──────┼─────────┼───────────┼──────┼─────────────┼──────────────────
   1  │    1    │     1     │  no  │      1      │ 1 1 2 2 2 3 4 4
```

### What the gap is worth

The distance between `read` and `write` has a precise meaning: **it is the number of elements discarded so far.** Right now it is 2 − 1 = 1, and one duplicate has been found. By the end it will be 4, and there are four duplicates.

That gives you a way to sanity-check a trace, and it explains the algorithm's economy. **Every keeper moves left by exactly the number of duplicates found before it, in a single jump.** Compare with deleting one at a time, where volume 4 would be shuffled along once for each of the four duplicates.

### A choice hiding in the comparison

Look again at what we compared with: `a[write - 1]`, the last book **kept**. There is another candidate that looks just as good: `a[read - 1]`, the book **previously read.**

For this problem, both happen to work. **It is worth preferring `a[write - 1]`, because it stays correct when the rule changes.** Here is the standard follow-up:

> "Now allow each value to appear **at most twice**."

With the last-kept comparison, the change is a single character. A value may be kept unless it equals the book **two** places back in the finished region:

```python
def dedupe_at_most(a, k):
    write = 0
    for x in a:
        if write < k or x != a[write - k]:
            a[write] = x
            write += 1
    return write

a = [1, 1, 2, 2, 2, 3, 4, 4]
dedupe_at_most(a, 1)   # 4   -> 1 2 3 4
a = [1, 1, 2, 2, 2, 3, 4, 4]
dedupe_at_most(a, 2)   # 7   -> 1 1 2 2 3 4 4
```

Read the condition as: **"I may keep x if I haven't already kept k copies of it."** Since the finished region is sorted, *I already have k copies of x* is exactly the same as *the element k places back equals x.*

With k = 2, trace the three 2s:

```
finished: 1 1         see 2.  two back is 1.  keep   →  1 1 2
finished: 1 1 2       see 2.  two back is 1.  keep   →  1 1 2 2
finished: 1 1 2 2     see 2.  two back is 2.  skip   →  third copy refused
```

One function now solves both problems, for any k.

### The lesson in the skip

There is a general habit here that is easy to miss. **When designing a read/write loop, decide first what "skip" means.** Ask: under what condition does this element *not* belong in the answer? Once you have that, the rest of the code is the same every time:

```python
write = 0
for read in range(len(a)):
    if keep(a[read]):        # ◀── the only part you design
        a[write] = a[read]
        write += 1
return write
```

| Problem | `keep` |
|---|---|
| Remove duplicates, sorted | Differs from the last kept |
| Remove all 7s | `x != 7` |
| Remove zeros | `x != 0` |
| Keep even numbers | `x % 2 == 0` |
| Remove spaces from a character array | `ch != ' '` |

### Reading the picture

`read` is on index 1, the second 1, **which is highlighted. Index 0 is marked done: it is the finished region.** `write` is also shown at 1. This frame is the moment of deciding. After it, which pointer will have moved? Then predict the next book: is it kept, and if so, into which slot?

### What an interviewer will push on

*"Now allow up to two copies of each value."* "Compare with the element two positions behind the write pointer instead of one. If x equals a[write − 2], I already have two copies and skip it. The same code works for any k." That generalisation, offered without much prompting, is a strong answer.

> **New words**
> - **Predicate:** a condition that is true or false for each element, here deciding whether the element is kept.

### Check yourself

**1. After processing a duplicate, which pointers have moved?**
Only `read`. `write` moves only when an element is kept.

**2. What does `dedupe_at_most([5, 5, 5, 5, 6], 3)` return?**
4. Three 5s are kept, the fourth is refused and the 6 is kept.

## 3
### Something new

The right hand moves to the third book. **Volume 2.** The librarian hasn't got a volume 2 yet.

This is the other branch, and it is the only interesting line of code in the lesson: **pull the book out, put it in the left hand's slot and move the left hand along.**

### The state before

```
[ 1   1   2   2   2   3   4   4 ]
      ▲   ▲
  write   read = 2
  = 1

finished:  [ 1 ]
rubbish:   slot 1
```

### The comparison

```
a[read]        = a[2]  = 2
a[write - 1]   = a[0]  = 1

2 != 1 ?   yes.   new
```

### The write

Two lines run, in this order:

```python
a[write] = a[read]    # a[1] = 2   the book moves into slot 1
write += 1            # write is now 2
```

```
before the write   [ 1   1   2   2   2   3   4   4 ]
                         ▲   ▲
                         │   └── from here
                         └────── to here

after              [ 1   2   2   2   2   3   4   4 ]
```

### The state after

```
[ 1   2   2   2   2   3   4   4 ]
          ▲
        write = 2
        (read moves to 3 next)

finished:  [ 1  2 ]
```

The finished region has grown by one, and it is correct: **one 1 and one 2, packed.**

### It's a copy, and that's fine

Look at slot 2. **There is still a 2 in it.** We didn't move the book so much as copy it, and the array briefly holds that value in two places.

This bothers some people. It shouldn't, because of the three regions. **Slot 2 is now in the rubbish region**, between `write` and the unread part. Nobody will read its value again, and a later keeper will overwrite it. In fact volume 3 will, shortly.

You may see this written as a **swap** instead, `a[write], a[read] = a[read], a[write]`. That also works, and it preserves the discarded values at the back of the array. It does more writes. Use a swap when the problem needs the other elements to survive, as with moving zeros to the end, and a plain copy when it doesn't.

```python
def move_zeros(a):
    write = 0
    for read in range(len(a)):
        if a[read] != 0:
            a[write], a[read] = a[read], a[write]
            write += 1

a = [0, 4, 0, 7, 2]
move_zeros(a)
print(a)     # [4, 7, 2, 0, 0]
```

### Order of the two lines

A small thing that goes wrong under pressure. **Write first, then increment.** Reversed, the book lands one slot too far to the right:

```
write = 1

✓  a[write] = x ; write += 1     puts x in slot 1
✗  write += 1  ; a[write] = x    puts x in slot 2, leaving slot 1 stale
```

It follows from what `write` **means**: *the slot where the next keeper goes.* If you hold on to that sentence, the order is obvious. A great many off-by-one bugs come from a pointer whose meaning was never decided. **For every index variable, be able to finish the sentence "this is the position of…".**

### What the meaning gives you for free

That same sentence answers several other questions without any thought:

- How many elements have been kept? **`write`.** If the next goes in slot 2, there are two already
- Where is the last kept element? **`write - 1`**
- What should the function return? **`write`**
- What is the valid answer as a slice? **`a[:write]`**

### The invariant

And it gives the statement that makes the loop provably correct:

> **Before each iteration, `a[0 .. write−1]` holds the distinct values of `a[0 .. read−1]`, in order.**

Check it now, before `read = 3`. The elements read so far were 1, 1, 2, whose distinct values are 1 and 2. And `a[0..1]` is 1, 2. ✓

When `read` reaches the end, the sentence says that `a[0 .. write−1]` holds the distinct values of the whole array. **Which is the problem statement.**

### The trace

```
 read │ a[read] │ last kept │ new? │ write after │ array after
──────┼─────────┼───────────┼──────┼─────────────┼──────────────────
   1  │    1    │     1     │  no  │      1      │ 1 1 2 2 2 3 4 4
   2  │    2    │     1     │  YES │      2      │ 1 2 2 2 2 3 4 4
```

### Reading the picture

The array has changed for the first time: **it now begins 1, 2.** Cell 2 is marked found, being the value just read, and the first cells are marked done. Look at cells 0 and 1 only and check the invariant. Then predict the next two books. They are both volume 2.

### What an interviewer will push on

*"Move all zeros to the end of the array, keeping the order of the other elements, in place."* "Read/write pointers. I scan with read, and whenever I see a non-zero I swap it into position write and increment write. Non-zeros keep their relative order and the zeros collect at the back. O(n) time, O(1) space."

> **New words**
> - **Stale value:** a value still physically present in a cell that is no longer part of the logical result.

### Check yourself

**1. `write` is 5. How many elements have been kept, and where is the last of them?**
Five have been kept, and the last is at index 4.

**2. When would you use a swap instead of a plain copy in a read/write loop?**
When the discarded elements must still be in the array afterwards, as when moving zeros to the end. A plain copy overwrites them.

## 4
### Another volume 2

Fourth book. **Volume 2 again.** The librarian put a volume 2 in slot 1 a moment ago.

You know what happens. This step confirms it in a few lines, and then uses the breathing space for the question of **complexity, which has a slightly interesting answer for loops with two pointers.**

### The step

```
BEFORE   [ 1   2   2   2   2   3   4   4 ]
                   ▲   ▲
               write   read = 3
                 = 2

a[read]      = a[3] = 2
a[write - 1] = a[1] = 2      equal  →  skip

AFTER    write = 2.  read → 4.  array unchanged
```

```
 read │ a[read] │ last kept │ new? │ write after │ array after
──────┼─────────┼───────────┼──────┼─────────────┼──────────────────
   1  │    1    │     1     │  no  │      1      │ 1 1 2 2 2 3 4 4
   2  │    2    │     1     │  YES │      2      │ 1 2 2 2 2 3 4 4
   3  │    2    │     2     │  no  │      2      │ 1 2 2 2 2 3 4 4
```

### Compare with the right thing

Look at what `a[read - 1]` is at this moment. It is `a[2]`, which is 2, **but it is a 2 that we wrote there ourselves or left behind.** And `a[write - 1]` is `a[1]`, the 2 that is genuinely the last element of the answer.

They agree here. In general, once an algorithm starts overwriting an array, **"the element before me in the array" and "the previous element of the original input" can stop being the same thing.** Comparing with `a[write - 1]` sidesteps the whole issue, because the finished region is something we can always trust.

### What does this cost?

Count the work. **`read` visits each index from 1 to n − 1 exactly once.** At each, we do one comparison and at most one assignment.

```
n = 8        7 comparisons,  at most 7 writes
n = 1 lakh   99,999 comparisons
```

**O(n) time.** And the memory used is two integers, however long the shelf is: **O(1) space.**

### Against the delete version

It is worth putting numbers on the version with `pop`, because the gap is bigger than most people expect. Take the worst case, an array of a lakh copies of the same value:

```
READ/WRITE
  99,999 comparisons, 0 writes
  ≈ 100,000 steps

DELETE IN PLACE
  first pop shifts  99,998 elements
  second pop shifts 99,997
  ...
  ≈ 5,000,000,000 element moves
```

**Fifty thousand times more work, for code that is the same length.**

### Two pointers doesn't mean two loops

A point about analysis that applies to this whole family. There are two index variables, and people sometimes reason: *two pointers, each can go up to n, so O(n²).* **That is wrong, and the way to see it is to count movements and not variables.**

- `read` moves forward n − 1 times in total
- `write` moves forward at most n − 1 times in total
- Neither ever moves back

So there are fewer than 2n pointer movements in the entire run. **If pointers only move in one direction, the total work is bounded by how far they can travel.**

This argument even covers code that *looks* nested. Here is the same algorithm written with an inner loop that skips a run of duplicates:

```python
def dedupe_runs(a):
    write = read = 0
    n = len(a)
    while read < n:
        value = a[read]
        a[write] = value
        write += 1
        while read < n and a[read] == value:   # skip the run
            read += 1
    return write
```

A loop inside a loop. **It is still O(n)**, because the inner loop advances the same `read` that the outer loop is counting on. Across the whole execution, `read += 1` runs exactly n times. You will need this argument again for sliding windows.

### When the same shape counts instead of copies

The run-skipping version points at a close relative. **If you record how long each run was, you have run-length encoding**, a simple form of compression:

```python
def compress(s):
    out, i = [], 0
    while i < len(s):
        j = i
        while j < len(s) and s[j] == s[i]:
            j += 1
        out.append(f"{s[i]}{j - i}")
        i = j
    return "".join(out)

compress("aaabccdddd")    # 'a3b1c2d4'
```

`i` marks the start of a run and `j` runs ahead to find its end. **Then `i` jumps to `j`.** Again two indexes, again only forward, again O(n).

### Reading the picture

`read` is on index 3, highlighted, **and `write` is still at 2. The array is identical to the previous frame.** When nothing changes between two pictures, the step was a skip. The next book is also a 2. Say what the next picture will look like before you look at it, including both pointer positions.

### What an interviewer will push on

*"You have a loop inside a loop. Isn't that O(n²)?"* "No. The inner loop advances the same index as the outer one and it never moves backwards, so across the whole run that index is incremented at most n times. The total work is O(n)."

> **New words**
> - **Run:** a maximal sequence of consecutive equal elements.
> - **Run-length encoding:** representing each run by its value and its length.

### Check yourself

**1. How many times does `read += 1` execute in `dedupe_runs` on an array of 1,000 elements?**
Exactly 1,000, regardless of how the values are distributed, since `read` goes from 0 to n and never moves back.

**2. What does `compress("xxyxx")` return?**
`"x2y1x2"`. Runs are consecutive, so the two groups of x are encoded separately.

## 5
### And another

The fifth book. **Volume 2, for the third time.** Skip.

By now you could run this algorithm in your sleep, so this step does the skip in four lines and then tackles a problem that looks very different and is the same technique with **three** hands.

### The step

```
read = 4,  a[4] = 2,  last kept = a[1] = 2   →  equal, skip
write stays 2,  read → 5
```

```
[ 1   2   2   2   2   3   4   4 ]
          ▲           ▲
        write = 2     read = 5  (next)

finished:  [ 1  2 ]
rubbish:   slots 2, 3, 4      three wide: three duplicates so far
```

The gap is now 3. **Volume 3, when we reach it, will jump from slot 5 straight to slot 2.**

### A harder shelf

Here is another problem, a classic with a memorable name: the **Dutch national flag.**

> An array contains only 0s, 1s and 2s. Sort it in place, in one pass.

Think of them as three colours of a flag. All the 0s must end up on the left, the 1s in the middle and the 2s on the right.

```
before   [2, 0, 1, 2, 0, 1]
after    [0, 0, 1, 1, 2, 2]
```

You could count them and rewrite the array, which is two passes and a perfectly good answer. The follow-up is always: *in one pass.*

### Use a write pointer at each end

In the duplicate problem, there was one destination, so there was one write pointer. **Here there are two destinations that need packing**: 0s packed against the left end and 2s packed against the right. So use two write pointers, and one reader between them:

- `lo`: **where the next 0 goes**
- `hi`: **where the next 2 goes**, moving leftwards
- `mid`: the reader

Four regions:

```
[  0s  |  1s  |  not yet looked at  |  2s  ]
        ▲      ▲                   ▲
        lo     mid                 hi
```

### Three cases

At each step, look at `a[mid]`:

```
it's a 0  →  swap it to lo.  lo += 1, mid += 1
it's a 1  →  it's already in the right region.  mid += 1
it's a 2  →  swap it to hi.  hi -= 1.   mid STAYS
```

```python
def sort_colours(a):
    lo, mid, hi = 0, 0, len(a) - 1
    while mid <= hi:
        if a[mid] == 0:
            a[lo], a[mid] = a[mid], a[lo]
            lo += 1
            mid += 1
        elif a[mid] == 1:
            mid += 1
        else:
            a[mid], a[hi] = a[hi], a[mid]
            hi -= 1
```

### The one subtle line

Everything here is predictable except this: **after swapping with `lo`, `mid` advances, and after swapping with `hi`, it doesn't.** Why the difference?

Ask where the element that arrives came from.

- **From `lo`**: that is behind or at the reader. **It has already been examined**, and it can only be a 1. It's safe to move on
- **From `hi`**: that is in the unexamined region. **We have no idea what just landed at `mid`.** It might be a 0. So we must look at it before moving on

Get this wrong and a 0 that arrives from the right is left stranded in the middle. It is the standard bug, and the standard question.

### Trace it

```
array            lo mid hi   a[mid]   action
[2 0 1 2 0 1]     0   0  5     2      swap with hi, hi--
[1 0 1 2 0 2]     0   0  4     1      mid++
[1 0 1 2 0 2]     0   1  4     0      swap with lo, lo++ mid++
[0 1 1 2 0 2]     1   2  4     1      mid++
[0 1 1 2 0 2]     1   3  4     2      swap with hi, hi--
[0 1 1 0 2 2]     1   3  3     0      swap with lo, lo++ mid++
[0 0 1 1 2 2]     2   4  3     —      mid > hi. done
```

Look at rows 5 and 6. **The swap with `hi` brought a 0 into `mid`, and because `mid` didn't advance, the very next row caught it.**

Note also the loop condition, `mid <= hi`, with the equals sign. The element at `hi` hasn't been examined yet, so the reader must be allowed to reach it.

### Partitioning, in general

Step back and both problems are the same activity: **rearranging an array so that elements of each kind end up in their own region, by maintaining boundaries.** This is called **partitioning**, and you have already met it once: it is the heart of quicksort.

| Problem | Regions | Pointers |
|---|---|---|
| Remove duplicates | Keep, discard | read, write |
| Move zeros to the end | Non-zero, zero | read, write |
| Quicksort's partition | Less than pivot, the rest | read, boundary |
| **Dutch flag** | 0, 1, 2 | **lo, mid, hi** |

And the design method is the same for all of them: **draw the regions first, decide what each pointer means and only then write the cases.**

### Reading the picture

`read` is at index 4, on the last of the three 2s, **and `write` has not moved from 2 in three frames.** Count the cells from `write` up to and including `read`. Then look ahead: the next value is a 3, and it is new. State exactly which cell will change and to what.

### What an interviewer will push on

*"Sort an array of 0s, 1s and 2s in one pass, in place."* Describe the four regions and the three cases. They will ask why mid doesn't advance after swapping with hi: "because the element that comes back from hi hasn't been examined yet."

> **New words**
> - **Partitioning:** rearranging an array into contiguous regions according to a property of the elements.
> - **Dutch national flag problem:** partitioning an array into three regions in a single pass.

### Check yourself

**1. In the Dutch flag algorithm, `a[mid]` is 1. What happens?**
Only `mid` increases. A 1 is already in the correct region.

**2. What goes wrong if `mid` is incremented after a swap with `hi`?**
The element brought in from `hi` is never examined. If it is a 0, it stays in the middle region and the output is not sorted.

## 6
### Volume three

Sixth book, and the run of 2s is over. **The right hand lands on volume 3.** New.

This is the most satisfying frame in the lesson, because the gap has been widening for three steps and you now get to see what it was for.

### The step

```
BEFORE   [ 1   2   2   2   2   3   4   4 ]
                   ▲           ▲
               write = 2       read = 5

a[read]      = a[5] = 3
a[write - 1] = a[1] = 2      different  →  keep

             a[2] = 3
             write = 3

AFTER    [ 1   2   3   2   2   3   4   4 ]
                       ▲
                   write = 3
```

**The 3 has jumped three places left in a single assignment.** Every duplicate that was skipped is accounted for in that one jump.

### The mess in the middle

Look at the array now: `1, 2, 3, 2, 2, 3, 4, 4`. **It isn't sorted any more.** There are 2s after the 3, and two 3s.

If you printed the array at this moment while debugging, you might think you had broken it. You haven't:

```
[ 1   2   3  |  2   2   3  |  4   4 ]
  finished      rubbish       unread
  ✓ correct     ✓ irrelevant  ✓ untouched
```

The only part that has to be right is the part before `write`. **Judge a read/write algorithm by its finished region, and ignore how the rest looks.**

### The trace

```
 read │ a[read] │ last kept │ new? │ write after │ array after
──────┼─────────┼───────────┼──────┼─────────────┼──────────────────
   1  │    1    │     1     │  no  │      1      │ 1 1 2 2 2 3 4 4
   2  │    2    │     1     │  YES │      2      │ 1 2 2 2 2 3 4 4
   3  │    2    │     2     │  no  │      2      │ 1 2 2 2 2 3 4 4
   4  │    2    │     2     │  no  │      2      │ 1 2 2 2 2 3 4 4
   5  │    3    │     2     │  YES │      3      │ 1 2 3 2 2 3 4 4
```

### Sorted is doing the work

Now is a good moment to ask what would happen **without** the sortedness, because it is a very common follow-up. Suppose the shelf were `[3, 1, 3, 2, 1]`.

Run the same code on it:

```
kept: 3        see 1.  last kept 3, different  →  keep
kept: 3 1      see 3.  last kept 1, different  →  keep   ◀── a second 3!
kept: 3 1 3    ...
```

**It keeps duplicates**, because copies of a value are no longer adjacent, and comparing with the last kept element tells you nothing about the earlier ones.

For unsorted input you need a memory of everything kept, which means a set. **The read/write structure survives intact. Only the `keep` test changes:**

```python
def dedupe_unsorted(a):
    seen = set()
    write = 0
    for x in a:
        if x not in seen:
            seen.add(x)
            a[write] = x
            write += 1
    return write

a = [3, 1, 3, 2, 1]
dedupe_unsorted(a)    # 3   ->  3 1 2
```

Now it is O(n) time and **O(n) space.** So the choices are:

| Input | Method | Time | Extra space | Keeps original order? |
|---|---|---|---|---|
| Sorted | Compare with last kept | O(n) | **O(1)** | Yes |
| Unsorted | Set + write pointer | O(n) | O(n) | **Yes** |
| Unsorted | Sort first, then compare | O(n log n) | O(1) or O(n) | No |

*"Do I need to preserve the original order?"* is the clarifying question that chooses between the last two.

### When the copy can be skipped

A small refinement that sometimes comes up. **Until the first duplicate is found, `read` and `write` are equal**, and `a[write] = a[read]` copies a value onto itself. You can guard it:

```python
if write != read:
    a[write] = a[read]
```

It saves writes and changes nothing else. **Mention it if asked about minimising writes**, for instance on storage where writes are expensive, and otherwise leave it out. The unguarded version is shorter and obviously correct.

### Reading the picture

The array in this frame reads **1, 2, 3, 2, 2, 3, 4, 4.** Cell 5 is marked found: that is the 3 that was just read. Cell 2 now holds the 3 that was written. **Point at the source and the destination.** Then draw a line after the third cell and say which side of it you would show to a user. Two books remain, a 4 and a 4: predict both.

### What an interviewer will push on

*"What if the array isn't sorted?"* "Then equal values aren't adjacent, so comparing with the last kept value doesn't work. I'd keep the same read/write loop and use a hash set for the membership test, at O(n) extra space. Or sort first, if I don't need to preserve the original order."

> **New words**
> - **Order-preserving:** leaving the kept elements in the same relative order as in the input.

### Check yourself

**1. After processing index 5 the array is `[1, 2, 3, 2, 2, 3, 4, 4]` with write = 3. Is the algorithm broken, given it is no longer sorted?**
No. Only `a[0..2]` is the result so far, and it is correct. The cells after it are either stale or unread.

**2. What does the sorted-input version return for `[1, 2, 1]`, and why is that wrong?**
It returns 3, keeping both 1s. The input isn't sorted, so the second 1 is not adjacent to the first and differs from the last kept value, 2.

## 7
### Volume four

Seventh book. **Volume 4, new.** It goes into slot 3, on top of one of the leftover 2s.

One volume remains to be collected after this, and it is already decided. So this step does the write and then applies the same technique to a problem where **the pointers have to run backwards**, which is the variation most likely to catch you out.

### The step

```
BEFORE   [ 1   2   3   2   2   3   4   4 ]
                       ▲           ▲
                   write = 3       read = 6

a[read]      = a[6] = 4
a[write - 1] = a[2] = 3      different  →  keep

             a[3] = 4
             write = 4

AFTER    [ 1   2   3   4   2   3   4   4 ]
                           ▲
                       write = 4
```

```
 read │ a[read] │ last kept │ new? │ write after │ array after
──────┼─────────┼───────────┼──────┼─────────────┼──────────────────
   5  │    3    │     2     │  YES │      3      │ 1 2 3 2 2 3 4 4
   6  │    4    │     3     │  YES │      4      │ 1 2 3 4 2 3 4 4
```

**The finished region reads 1, 2, 3, 4.** That is already the whole answer, though the algorithm doesn't know it yet: there is still a book it hasn't looked at.

### A problem that runs the other way

Here is another classic, *Merge Sorted Array*:

> `a` contains m sorted values, **followed by n empty slots.** `b` contains n sorted values. Merge `b` into `a`, in place, so that `a` is sorted.

```
a  [ 2   5   9   _   _   _ ]     m = 3
b  [ 1   6   7 ]                 n = 3

result  [ 1   2   5   6   7   9 ]
```

The merge itself is familiar from merge sort: compare the fronts, take the smaller. **So try it, writing from the left:**

```
compare 2 and 1.  1 is smaller.  write it into a[0]

a  [ 1   5   9   _   _   _ ]
     ▲
     the 2 was here. it is gone. we hadn't used it yet
```

**The writer destroyed an unread value.** The safety rule from step 1 was *write never gets ahead of read*, and here it does, on the very first move, because values from `b` are being inserted in front of values from `a`.

### Turn it round

Now look at where the free space is. **It is at the right-hand end.** So write there. Put the write pointer on the last slot, compare the **backs** of the two sequences and take the **larger:**

```
         i           k
a  [ 2   5   9   _   _   _ ]     compare 9 and 7.  9 is larger
b  [ 1   6   7 ]                 → a[5] = 9
             j

         i       k
a  [ 2   5   9   _   _   9 ]     compare 5 and 7.  7 is larger
b  [ 1   6   7 ]                 → a[4] = 7
             j

         i   k
a  [ 2   5   9   _   7   9 ]     compare 5 and 6.  6 is larger
b  [ 1   6   7 ]                 → a[3] = 6
         j

         i
         k
a  [ 2   5   9   6   7   9 ]     compare 5 and 1.  5 is larger
b  [ 1   6   7 ]                 → a[2] = 5   (9 was already copied out)
     j

     i
     k
a  [ 2   5   5   6   7   9 ]     compare 2 and 1.  2 is larger
b  [ 1   6   7 ]                 → a[1] = 2
     j

a  [ 1   2   5   6   7   9 ]     a is used up.  copy the 1 from b
```

Nothing was lost. **Every write landed either in an empty slot or on a value that had already been moved.**

```python
def merge_into(a, m, b, n):
    i, j, k = m - 1, n - 1, m + n - 1
    while j >= 0:
        if i >= 0 and a[i] > b[j]:
            a[k] = a[i]
            i -= 1
        else:
            a[k] = b[j]
            j -= 1
        k -= 1
```

### Why the loop is only `while j >= 0`

A neat detail. **Once `b` is used up, we are finished**, even if `a` still has unread values: they are the smallest of all and they are already sitting in the right places. The opposite case does need work: if `a` runs out first, the rest of `b` still has to be copied, and the `else` branch does that.

### The general rule

Put the two problems together and you have the rule for any in-place rewrite:

> **If the output is shorter than the input, write from the left. If the output is longer, write from the right.**

In both cases the point is the same: **write into space that has already been read or was empty to begin with.**

| Problem | Output compared with input | Direction |
|---|---|---|
| Remove duplicates | Shorter | **Left to right** |
| Remove spaces from a string | Shorter | Left to right |
| Merge into an array with spare room | Fills the spare room | **Right to left** |
| Replace each space with `%20` | Longer | Right to left |
| Duplicate every zero, fixed length | Longer | Right to left |

### Reading the picture

The array reads **1, 2, 3, 4, then 2, 3, 4, 4.** Four cells are marked done and `write` is at 4. Cell 6, the value just read, is marked found. **Cover everything from index 4 onwards with your thumb. What you can still see is the answer.** One book is left. Say what the last step will do.

### What an interviewer will push on

*"Merge two sorted arrays in place, where the first has enough space at the end."* "I fill from the back. Writing from the front would overwrite values in the first array that I haven't used yet, while the back is empty. I compare the largest remaining value of each and place it at the last free slot. O(m + n) time, O(1) space."

> **New words**
> - **In-place rewrite:** transforming an array using the same memory for input and output.

### Check yourself

**1. Why does merging from the front fail when `b` contains a value smaller than `a[0]`?**
That value would be written into `a[0]`, overwriting a value of `a` that hasn't been placed yet.

**2. You must replace every `x` in a character array with `xx`, in place, and there is enough spare room at the end. Which direction do you write in?**
Right to left. The output is longer than the input, so writing from the left would overwrite characters not yet read.

## 8
### The last book

The right hand reaches the end of the shelf. **Volume 4.** The librarian put a volume 4 in slot 3 a moment ago. Skip, and there are no more books.

### The step

```
read = 7,  a[7] = 4,  last kept = a[3] = 4   →  equal, skip

read → 8.  the loop ends
return write = 4
```

### The complete run

```
 read │ a[read] │ last kept │ new? │ write after │ array after
──────┼─────────┼───────────┼──────┼─────────────┼──────────────────
   1  │    1    │     1     │  no  │      1      │ 1 1 2 2 2 3 4 4
   2  │    2    │     1     │  YES │      2      │ 1 2 2 2 2 3 4 4
   3  │    2    │     2     │  no  │      2      │ 1 2 2 2 2 3 4 4
   4  │    2    │     2     │  no  │      2      │ 1 2 2 2 2 3 4 4
   5  │    3    │     2     │  YES │      3      │ 1 2 3 2 2 3 4 4
   6  │    4    │     3     │  YES │      4      │ 1 2 3 4 2 3 4 4
   7  │    4    │     4     │  no  │      4      │ 1 2 3 4 2 3 4 4
```

Seven iterations. Three keepers were found in them, plus the free one in slot 0, **which makes `write` = 4.** And four duplicates were skipped, which is the final gap between the pointers, 8 − 4. Everything adds up.

### The edge cases

A loop that compares with `write - 1` should make you a little suspicious about its first moments. Test them:

```python
def check(a):
    k = dedupe(a)
    return a[:k]

assert check([]) == []                    # needs the empty guard
assert check([5]) == [5]                  # loop never runs
assert check([5, 5, 5, 5]) == [5]         # everything after is skipped
assert check([1, 2, 3]) == [1, 2, 3]      # nothing is skipped
assert check([-3, -3, 0, 0]) == [-3, 0]   # negatives and zero
```

The first is why `if not a: return 0` is in the code. **Without it, the function would return 1 for an empty array**, claiming that one cell of nothing is the answer. There is no crash to warn you, since the loop simply doesn't run.

### A test that checks itself

For algorithms like this one, where an easy slow solution exists, there is a very effective habit: **compare against the obvious version on lots of random input.**

```python
import random

for _ in range(10_000):
    a = sorted(random.choices(range(5), k=random.randint(0, 12)))
    expected = sorted(set(a))
    got = a[:dedupe(a)]
    assert got == expected, (expected, got)
```

`sorted(set(a))` is obviously correct and uses extra memory. Ten thousand small random arrays, checked in under a second, **will find an off-by-one far more reliably than five cases you thought of yourself.** Small values and short arrays on purpose: that produces lots of duplicates and lots of edge cases. In an interview, saying *"I'd test this against a brute force on random inputs"* is a good closing line.

### A common wrong return

One more bug that appears often: **returning `write - 1`, or `len(a)`.** It comes from being unsure whether `write` is the last kept index or the count.

It is the count, and you don't have to remember that as a fact. It follows from the sentence *"write is the slot where the next keeper goes."* **If the next one goes in slot 4, then slots 0 to 3 are taken, which is four.**

### Recognising the pattern

You will not be told that a problem is a read/write problem. These are the signs:

- **"In place"**, or **"O(1) extra space"**, on an array
- The words **remove, compact, filter, move to the end**
- **"Return the new length"**, which nearly gives it away
- **"Maintaining the relative order"** of the elements that stay

And when you recognise it, the work is three decisions:

```
1. What does `write` mean?     usually: where the next keeper goes
2. What is the keep test?      the only real design work
3. Which direction?            shorter output: left to right
                               longer output: right to left
```

### Reading the picture

`read` is on the last cell, highlighted as a skip. **`write` is at 4 and has not moved since the previous frame.** The four cells on the left are marked done. There is nothing left to read. State the return value, and then state the answer as a Python slice.

### What an interviewer will push on

*"How would you test this?"* Name the boundaries: empty, one element, all the same, all different. Then: "I'd also compare it against sorted(set(a)) on a few thousand short random arrays, which is a cheap way to catch off-by-ones."

> **New words**
> - **Randomised testing against an oracle:** running an implementation and a simple, obviously correct version on many random inputs and comparing the results.

### Check yourself

**1. What does the function return for `[9]`, and how many iterations does the loop run?**
It returns 1, and the loop runs zero times. `write` starts at 1 and the range from 1 to 1 is empty.

**2. A submission passes every test except the empty array, where it returns 1. What is missing?**
The guard for an empty input. `write` is initialised to 1 on the assumption that there is at least one element.

## 9
### What the caller gets

The librarian steps back and looks at the shelf.

```
[ 1   2   3   4   2   3   4   4 ]
  └────────────┘  └────────────┘
    the answer      leftovers
```

**Volumes 1 to 4, one of each, packed at the left.** And then, to the right, four books that shouldn't be there. They take a card saying *4* and stands it on the shelf after the fourth book. **Everything past the card is to be ignored.** That card is the return value.

### Why return a length?

This interface feels odd the first time. **Why not remove the leftovers?** Because an array is a fixed block of cells. In many languages you can't shrink it at all, and the caller owns that memory. So the convention is:

> Put the answer at the front, and **tell the caller how much of the array is answer.**

It is an old and widespread convention. C's standard functions for reading data work this way: here is your buffer, and here is how many bytes of it are valid. C++'s `std::unique` does precisely what we just wrote, and hands back the position where the valid part ends.

The caller then uses it like this:

```python
k = dedupe(a)
for x in a[:k]:
    print(x)          # 1 2 3 4
```

In Python, where lists can shrink, you can finish the job yourself with one line if you want to: `del a[k:]`.

### "Whatever is beyond it doesn't matter"

That sentence from the step is a real part of the specification, and it is worth being exact about. **After the call, the contents of `a[k:]` are unspecified.** They are not zero, not the duplicates and not anything in particular.

So a caller that does `len(a)`, or `sum(a)`, or loops over the whole array, has a bug:

```python
k = dedupe(a)
sum(a)        # ✗ 23. includes leftovers
sum(a[:k])    # ✓ 10. 1 + 2 + 3 + 4
```

In an interview, if you design a function with this interface, **say so in one sentence**: *"It returns k, and only the first k elements are meaningful afterwards."*

### The finished code

```python
def dedupe(a):
    """Keep one of each value of sorted list a, in place.

    Returns k. a[:k] is the result; a[k:] is unspecified.
    """
    if not a:
        return 0
    write = 1
    for read in range(1, len(a)):
        if a[read] != a[write - 1]:
            a[write] = a[read]
            write += 1
    return write
```

```
time    one pass                  O(n)
space   two integers              O(1)
writes  at most n − 1
order   preserved
```

### Should you mutate at all?

A closing thought from the world outside interviews. **In-place algorithms change their argument, and that can surprise whoever called you.** If another part of the program is holding the same list, its data has just been rearranged underneath it.

So in application code, the default is usually to return a new list, `sorted(set(a))` or a comprehension, **and to use the in-place version when memory or allocation actually matters**: very large arrays, embedded systems, tight inner loops. Interviews ask for in place because it tests whether you can reason about overlapping reads and writes. Knowing when you would *not* do it is part of a senior answer.

### The module so far

You have now seen two ways of using two indexes, and they are easy to tell apart:

| | **Opposite ends** | **Read and write** |
|---|---|---|
| Pointers start | At the two ends | **Both near the left** |
| They move | Towards each other | **In the same direction** |
| Question it answers | Is there a pair, or what is the best pair? | **Which elements stay?** |
| Typical input | Sorted, or symmetric | Any array to be filtered |
| Loop ends when | They meet | The reader reaches the end |
| Example | Pair with sum 10 | Remove duplicates |

A quick test when a problem arrives: **is the answer a pair of positions, or a rearranged array?** A pair suggests opposite ends. A rearranged array suggests read and write.

### The whole answer, in one minute

> "I use two indexes moving in the same direction. Read visits every element, and write marks the slot where the next element to keep goes. Since the array is sorted, an element is new exactly when it differs from the last one I kept, at write − 1. If it's new, I copy it to write and increment write. It's safe in place because write never passes read. At the end write is the number of unique values, and I return it: the first write cells are the answer. O(n) time, O(1) space."

### Reading the picture

The final frame has no pointers in it at all. **Four cells are marked found, 1, 2, 3, 4, and four are dimmed, 2, 3, 4, 4.** Explain where each of the dimmed values is left over from: two of them were never overwritten and are original, and so are the other two. Check that by comparing with the very first picture in the lesson. Then close your eyes and write the seven-line function.

### What an interviewer will push on

*"Why does your function return an integer instead of the array?"* "Because it works in place on a fixed buffer. The integer tells the caller how many elements at the front are valid, and the rest is unspecified. If the caller wants a list of exactly that length, they can slice it or I can truncate it."

> **New words**
> - **Mutate:** change an existing object, as opposed to creating a new one.
> - **Unspecified:** having contents about which the function makes no promise.

### Check yourself

**1. After `k = dedupe(a)` with `a = [2, 2, 3]`, what is k and what can you say about `a[2]`?**
k is 2. Nothing can be said about `a[2]`: it is beyond the returned length, so its value is unspecified.

**2. You need "all the even numbers from this list, in order", in ordinary application code. Would you write a read/write loop?**
Probably not. A list comprehension is clearer and doesn't mutate the input. The in-place version is for when extra memory is a real constraint.

**3. Name one sign that suggests opposite-end pointers and one that suggests read/write pointers.**
A question about a pair in a sorted array suggests opposite ends. A request to remove or filter elements in place and return the new length suggests read and write pointers.
