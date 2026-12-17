## 1
### A pile of answer sheets

Term exams are over, and a teacher in Coimbatore has **800 answer sheets that must be put in roll number order.** They are completely shuffled.

One way: go through all 800 to find number 1, put it down. Go through 799 to find number 2. Then 798. **That is about 3,20,000 sheets looked at, and most of an evening.**

What an experienced teacher actually does is split the pile. *You take these 400, I'll take those 400.* Each half is split again between two more colleagues. Once the piles are tiny they are trivial to order, **and putting two ordered piles together turns out to be very easy.**

That is merge sort, and it was described by John von Neumann in 1945. This step is the splitting. The next is the putting together.

### The idea that makes it work

Start from an observation that sounds almost too obvious to be useful:

> **A list with one element is already sorted.**

There is nothing to do. It can't be out of order with itself. So if we keep cutting the problem in half, **we are guaranteed to reach pieces that need no sorting at all.**

That is a base case. And if you have done the recursion lesson, you can feel the rest of the shape arriving:

```
1. CONTRACT   sort(a) returns the elements of a, in order
2. SMALLER    if someone sorted my left half and my right half,
              I would merge the two
3. BASE       one element or none: already sorted
```

### Watch it split

Take `[5, 2, 8, 1]`:

```
                 [ 5   2   8   1 ]
                  ╱             ╲
           [ 5   2 ]           [ 8   1 ]        split in half
            ╱     ╲             ╱     ╲
         [ 5 ]   [ 2 ]       [ 8 ]   [ 1 ]      split again

                                                every piece has one
                                                element: all sorted
```

**Nothing has been compared yet.** No value has moved relative to any other. Splitting is pure bookkeeping, and all the sorting will happen on the way back up.

With eight elements, the same thing takes three levels:

```
level 0    [ 38  27  43   3   9  82  10  19 ]         1 piece  of 8
level 1    [ 38  27  43   3 ] [  9  82  10  19 ]       2 pieces of 4
level 2    [ 38  27 ] [ 43   3 ] [  9  82 ] [ 10  19 ] 4 pieces of 2
level 3    [38] [27] [43] [3] [9] [82] [10] [19]       8 pieces of 1
```

### How many levels?

This number will decide the speed of the whole algorithm, so notice it now. **Each level halves the size of the pieces.** The number of levels is the number of times n can be halved before reaching 1, which is **log₂ n.**

```
n = 8            3 levels
n = 1,024       10 levels
n = 1 million   20 levels
n = 1 billion   30 levels
```

A million elements are only twenty levels deep.

### In code

Writing the splitting half is short. We'll assume a `merge` function exists and write it in the next step:

```python
def merge_sort(a):
    if len(a) <= 1:               # base case
        return a
    mid = len(a) // 2
    left = merge_sort(a[:mid])    # sort the left half
    right = merge_sort(a[mid:])   # sort the right half
    return merge(left, right)     # combine (step 2)
```

Seven lines, and it reads like the description. **Resist the urge to trace into `merge_sort(a[:mid])`.** By the contract, it returns the left half, sorted. That's all you need to know about it.

### Odd lengths

A detail to check, since off-by-one errors live here. **What about five elements?**

```
a = [9, 4, 7, 1, 6]      len 5,  mid = 5 // 2 = 2

a[:2] = [9, 4]           2 elements
a[2:] = [7, 1, 6]        3 elements
```

Unequal halves are fine. **Both are strictly smaller than the input, which is all that termination needs.** And the base case is `<= 1` and not `== 1`, so that an empty input stops immediately.

### This pattern has a name

*Split the problem into smaller problems of the same kind, solve those and combine the answers.* It is called **divide and conquer**, and it is worth recognising as a general move:

| Algorithm | Divide | Combine |
|---|---|---|
| **Merge sort** | Cut in half, trivially | **All the work is here** |
| **Quicksort** (step 4) | **All the work is here** | Nothing to do |
| Binary search | Cut in half, keep one side | Nothing to do |

The contrast between the first two rows is a lovely one, and it will make quicksort much easier to understand when you get there.

### Why learn this at all?

A fair question, since you will call `sorted()` for the rest of your life. Three reasons:

- **The ideas transfer.** Divide and conquer, and merging two sorted sequences, appear in dozens of interview problems that aren't about sorting
- **You will be asked what the built-in costs** and why
- **Merging is how large systems sort data that doesn't fit in memory**, and how databases and storage engines combine sorted files

### Reading the picture

Three arrays are drawn: the **input**, 5, 2, 8, 1, and below it the **left** half, 5, 2, and the **right** half, 8, 1. **One split has happened.** Draw the next level yourself, on paper. Then answer: after that next split, how many comparisons between values has the algorithm made?

### What an interviewer will push on

*"Explain merge sort."* "It's divide and conquer. If the array has one element or none it's sorted. Otherwise I split it in half, recursively sort both halves and merge the two sorted halves in a single linear pass. There are log n levels and each does O(n) work, so it's O(n log n)."

> **New words**
> - **Divide and conquer:** solving a problem by splitting it into smaller problems of the same kind, solving them and combining the results.
> - **Merge sort:** a sorting algorithm that splits the input in half, sorts each half and merges them.

### Check yourself

**1. How many levels of splitting does merge sort need for 32 elements?**
5, since 32 → 16 → 8 → 4 → 2 → 1.

**2. Why is the base case `len(a) <= 1` and not `len(a) == 1`?**
So that an empty array also stops immediately. With `== 1`, an empty input would keep splitting into empty halves and never terminate.

## 2
### Two queues, one door

A school assembly. **Two classes have each lined up by height, shortest first**, in two queues, and the sports teacher wants a single line through the door, also shortest first.

They don't measure anybody against everybody. **They look at the two children at the front, points at the shorter one and says "you".** That child walks through. Now there is a new child at the front of that queue. They look at the two fronts again. *You. You. Now you.*

Each decision takes a second and involves exactly two children. **This is the merge, and it is the heart of merge sort.**

### Why only the fronts?

It is worth seeing why this is allowed, because it is the entire reason the algorithm is fast. **Each queue is already sorted.** So the child at the front of the left queue is the shortest in that whole queue. The child at the front of the right is the shortest in theirs.

Which means **the shortest child of all must be one of those two.** Nobody further back can possibly be next. One comparison settles it, however long the queues are.

### Step by step

Merge `[2, 5]` and `[1, 8]`. Keep a pointer on the front of each, `i` and `j`:

```
left   [ 2   5 ]     right  [ 1   8 ]     output [ ]
         i                    j

compare 2 and 1.  1 is smaller → take it, advance j
                                          output [ 1 ]

left   [ 2   5 ]     right  [ 1   8 ]
         i                        j

compare 2 and 8.  2 is smaller → take it, advance i
                                          output [ 1  2 ]

left   [ 2   5 ]     right  [ 1   8 ]
             i                    j

compare 5 and 8.  5 is smaller → take it, advance i
                                          output [ 1  2  5 ]

left   [ 2   5 ]     right  [ 1   8 ]
              (empty)             j

left is used up. copy what remains of right
                                          output [ 1  2  5  8 ]
```

Three comparisons, four values placed, done.

### In code

```python
def merge(left, right):
    out = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            out.append(left[i])
            i += 1
        else:
            out.append(right[j])
            j += 1
    out.extend(left[i:])     # whatever is left over
    out.extend(right[j:])    # (one of these is empty)
    return out
```

### The two lines people forget

Look at the two `extend` lines. **The loop stops as soon as either side runs out**, and the other side may still hold values. Without those lines, merging `[1, 2]` with `[7, 8, 9]` returns `[1, 2]` and the rest vanish.

This is the single most common bug in a hand-written merge. **Both lines can run unconditionally**, since one of the two slices will be empty.

### The `<=` matters

And look at the comparison: `left[i] <= right[j]`, with the equals sign. **When the two fronts are equal, we take from the left.**

That seems immaterial when you're sorting plain numbers. Now sort people. Suppose students are already in alphabetical order, and you sort them by marks:

```
left  [ (Anu, 72)  ]     right [ (Zoya, 72) ]

with <=   →   Anu, Zoya     alphabetical order kept   ✓
with <    →   Zoya, Anu     flipped
```

A sort that **keeps equal elements in their original order** is called **stable.** Merge sort is stable, and it is stable *because of that one character.* The next step says why you'd care.

### The cost of one merge

Count the work. **Every turn of the loop puts exactly one value into the output**, and each value is placed once. So merging two lists with n values between them takes **O(n)**, with at most n − 1 comparisons.

```
merge two lists of     comparisons, at most
      2 and 2                  3
    500 and 500              999
500,000 and 500,000      999,999
```

Linear. Compare that with sorting a million values from scratch by repeatedly finding the minimum, which is about 500 billion comparisons. **Having two sorted halves is worth an enormous amount.**

### The whole sort, running

Now the two steps together. Here is `[5, 2, 8, 1]`, down and back up:

```
DOWN: split              [ 5  2  8  1 ]
                        ╱              ╲
                   [ 5  2 ]          [ 8  1 ]
                   ╱     ╲           ╱     ╲
                 [5]     [2]       [8]     [1]

UP: merge        [5]     [2]       [8]     [1]
                   ╲     ╱           ╲     ╱
                   [ 2  5 ]          [ 1  8 ]
                        ╲              ╱
                         [ 1  2  5  8 ]
```

The merge we traced by hand above is the last one, at the bottom.

### Merging is a tool of its own

Once you have this, a whole family of interview problems becomes the same problem:

- **Merge two sorted linked lists.** Identical, with nodes
- **Merge two sorted arrays in place**, when the first has spare room at the end. Same idea, filling from the back
- **Find the elements common to two sorted arrays.** Same two pointers, emit only when equal
- **Merge k sorted lists.** Same, with a heap to find the smallest of k fronts
- **Count inversions.** Merge sort, counting how often the right side wins

When you see *two sorted things* in a problem, think of two children at a door.

### Reading the picture

Three rows. The first holds 2, 5 with pointer `i` on the 2. The second holds 1, 8 with pointer `j` on the 1, **and the 1 is marked found: it won the comparison.** The third is the output, which so far contains just that 1. **Do the next move: which two values are compared, which is taken and which pointer advances?**

### What an interviewer will push on

*"Merge two sorted arrays."* Two indexes, repeatedly take the smaller front, then append whatever remains of either. O(m + n) time. Mention using `<=` to keep it stable, and test with one array empty and with all of one array smaller than the other.

> **New words**
> - **Merge:** combining two sorted sequences into one sorted sequence in a single pass.
> - **Stable sort:** a sort in which elements that compare as equal keep their original relative order.

### Check yourself

**1. Why can the merge decide the next output value by looking only at the first remaining element of each side?**
Each side is sorted, so its first remaining element is its smallest. The smallest value overall must therefore be one of those two.

**2. A merge implementation returns `[1, 3]` for inputs `[1, 3]` and `[5, 6]`. What is missing?**
Appending the leftovers. The loop ended when the left side ran out, and the remaining `5, 6` were never copied.

## 3
### Count the work

We have an algorithm that splits and merges and produces a sorted array. **How fast is it?** It isn't obvious from the code, which is seven lines of recursion and a loop.

There is a way to see it at a glance, with a picture and one multiplication.

### The picture

Draw merge sort on eight elements, and at each level ask only one question: **how many values get placed into an output during this level?**

```
                                                  values handled

level 3   [3][38]  [27][43]  [9][82]  [10][19]
            ╲ ╱      ╲  ╱      ╲ ╱      ╲  ╱
          4 merges, of 2 values each               4 × 2 = 8

level 2   [ 3 38 ] [ 27 43 ]  [ 9 82 ] [ 10 19 ]
              ╲      ╱             ╲      ╱
          2 merges, of 4 values each               2 × 4 = 8

level 1   [ 3 27 38 43 ]        [ 9 10 19 82 ]
                    ╲              ╱
          1 merge, of 8 values                     1 × 8 = 8

level 0   [ 3  9  10  19  27  38  43  82 ]
```

Look at the right-hand column. **Every level handles all 8 values, exactly once.** Near the bottom there are many small merges and near the top one big one, and they come to the same total.

### The multiplication

So the total work is:

```
work per level   ×   number of levels
      n          ×        log₂ n          =   n log n
```

That's the whole analysis. **O(n log n).** Each of the log n levels merges n elements.

For our eight: 8 values × 3 levels = 24. And for something bigger:

```
n            n log n         n²               how much better
──────────   ──────────   ─────────────────   ───────────────
1,000            10,000           1,000,000        100 ×
100,000       1,700,000      10,000,000,000      6,000 ×
1,000,000    20,000,000   1,000,000,000,000     50,000 ×
```

**A million values: twenty million operations instead of a trillion.** Under a second, instead of hours.

### "Always"

The step's title says *O(n log n) always*, and the last word is doing work. **Merge sort splits at the midpoint regardless of what the values are.** Already sorted, reverse sorted, random, all the same: the same number of levels and at most n per level.

```
input                     merge sort    quicksort, naive pivot
random                    n log n       n log n
already sorted            n log n       n²   ◀── 
reverse sorted            n log n       n²   ◀── 
```

There is no input that makes it slow. That predictability is a real selling point, and step 4 will show what it looks like to lack it.

### Stable, and why you'd care

The second property: **merge sort is stable.** Equal elements come out in the order they went in, because of the `<=` in the merge.

A concrete reason to want this. You have a list of orders, newest first, and the user clicks to sort by city:

```
STABLE, sort by city             UNSTABLE, sort by city

Chennai   10:45  ┐ still         Chennai   09:10  ┐ times are
Chennai   09:10  ┘ newest first  Chennai   10:45  ┘ now jumbled
Kochi     11:30  ┐               Kochi     08:05
Kochi     08:05  ┘               Kochi     11:30
```

With a stable sort, **you get orders grouped by city and, within each city, still newest first**, for free. It also means you can sort by several keys by sorting several times, least important first:

```python
orders.sort(key=lambda o: o.time, reverse=True)
orders.sort(key=lambda o: o.city)   # Python's sort is stable
```

### The price: memory

The third property is the bad news. **Merging writes into a new array.** You can't easily merge two halves on top of themselves, because you'd overwrite values you haven't read yet.

So merge sort needs **O(n) extra space.** To sort 4 GB of data, you need about another 4 GB.

```
             time         extra space   stable   worst case
merge sort   O(n log n)      O(n)        yes     O(n log n)
```

For most programs that is fine. When memory is tight it is the reason to reach for something else, such as quicksort, which sorts in place.

### What about data that doesn't fit at all?

The same structure answers a classic system question. **You have 100 GB to sort and 4 GB of RAM.** Read 4 GB, sort it, write it to disk as a sorted run. Repeat 25 times. Then merge the 25 sorted runs, **which needs only the front of each run in memory at any moment.**

```
100 GB ──▶ 25 sorted runs of 4 GB ──▶ merge the fronts ──▶ 100 GB sorted
           each fits in RAM           tiny memory needed
```

This is **external merge sort**, and it is how databases sort large tables. It works because merging only ever looks at the fronts.

### Can we beat n log n?

One more fact worth knowing. **Any sort that works only by comparing pairs of elements needs on the order of n log n comparisons in the worst case.** The reason, in one breath: n items can be in n! different orders, each yes-or-no comparison can at best halve the possibilities and it takes about n log n halvings to get from n! down to one.

So merge sort is as good as comparison sorting gets. **To go faster, you have to stop comparing**, which is what step 5 does.

### What you actually call

In practice:

```python
a.sort()                     # in place
b = sorted(a)                # new list
people.sort(key=lambda p: p.age)
```

Python uses an algorithm based on merge sort, tuned to exploit runs that are already in order. It is **O(n log n) worst case and stable.** Java uses the same family for objects. **In an interview, call the built-in unless you are asked to implement a sort, and state that it costs O(n log n).**

### Sorting first is a technique

Which brings up the other half of this lesson's summary. **Many problems become easy once the input is sorted:**

| Problem | Unsorted, naive | After sorting |
|---|---|---|
| Are there duplicates? | Compare all pairs, O(n²) | **Equal values are adjacent.** One pass |
| Closest two values | O(n²) | **They must be neighbours.** One pass |
| Merge overlapping meetings | Messy | Sort by start time, one pass |
| Two values summing to k | O(n²) | Two pointers from both ends |
| Many lookups | O(n) each | Binary search, O(log n) each |

In each case you pay O(n log n) once and then finish in O(n). **"What if I sorted it first?" is one of the most productive questions you can ask about an array problem.**

### Reading the picture

All four boxes now read 1, 2, 5, 8 and every one is marked found. **For this input, say how many levels of merging there were and how many values each level handled. Multiply.** Then predict the same product for an input of 16 values, without drawing it.

### What an interviewer will push on

*"Why is merge sort O(n log n)?"* "The array is halved until the pieces have one element, so there are log n levels, and at each level the merges together touch every element once, which is O(n) per level."

*"Merge sort or quicksort?"* "Merge sort guarantees O(n log n) and is stable, at the cost of O(n) extra memory, and it works well for linked lists and external sorting. Quicksort sorts in place and is often faster in memory, but isn't stable and has an O(n²) worst case that needs randomised pivots to avoid."

> **New words**
> - **In place:** using only a small amount of memory beyond the input itself.
> - **External sort:** sorting data too large for memory by sorting chunks and merging them from disk.

### Check yourself

**1. Roughly how many element placements does merge sort perform on 1,024 values?**
About 10,240: 10 levels, each placing 1,024 values.

**2. You need to report whether any two timestamps in a list of a million are within one second of each other. What would you do?**
Sort them, O(n log n), then check each adjacent pair, O(n). The closest two values must be neighbours in sorted order.

## 4
### Turn it inside out

In merge sort, splitting was trivial and all the work was in combining. **What if we did the work while splitting, so that combining was trivial?**

Imagine a PE teacher with a crowd of children to put in height order, and a different plan. They pick one child, Arun, and calls out: **"Everyone shorter than Arun, go to their left. Everyone taller, go to their right."**

There is some shuffling. And when it stops, something remarkable is true. **Arun is standing in exactly the place they will occupy in the final line.** Everyone who belongs before them is before them. Everyone who belongs after is after.

Neither side is sorted yet. But Arun never needs to move again, **and the two sides never need to interact.** Do the same thing to each side and you are done. There is nothing to merge.

That is quicksort, invented by Tony Hoare around 1960.

### Partition

The operation the teacher performed has a name: **partitioning around a pivot.** Arun is the pivot. On `[5, 2, 8, 1, 4]`, with 4 as the pivot:

```
before    [  5   2   8   1   4  ]        pivot = 4
                             ▲

after     [  2   1   4   8   5  ]
            └────┘   ▲   └────┘
            smaller  │   larger
             than 4  │   than 4
                     │
              4 is in its final position
```

Check it. 2 and 1 are less than 4 and are on the left, in no particular order. 8 and 5 are greater and are on the right, in no particular order. **And 4 is at index 2, which is where it sits in the sorted array `[1, 2, 4, 5, 8]`.**

### How partitioning works

It can be done in one pass, in place, with swaps. **Keep a boundary marking the end of the "smaller" region.** Walk the array, and whenever you meet something smaller than the pivot, swap it to the boundary and move the boundary up:

```
pivot = 4 (parked at the end).  b = where the next small value goes

[ 5   2   8   1 | 4 ]    b=0   see 5: not smaller. leave it
  b

[ 5   2   8   1 | 4 ]    b=0   see 2: smaller. swap with a[0]
[ 2   5   8   1 | 4 ]    b=1
      b

[ 2   5   8   1 | 4 ]    b=1   see 8: not smaller. leave it

[ 2   5   8   1 | 4 ]    b=1   see 1: smaller. swap with a[1]
[ 2   1   8   5 | 4 ]    b=2
          b

finally, swap the pivot into position b:
[ 2   1   4   5   8 ]
          ▲  pivot, home
```

### In code

```python
import random

def partition(a, lo, hi):
    p = random.randint(lo, hi)          # choose a pivot
    a[p], a[hi] = a[hi], a[p]           # park it at the end
    pivot = a[hi]
    b = lo
    for k in range(lo, hi):
        if a[k] < pivot:
            a[b], a[k] = a[k], a[b]     # into the small region
            b += 1
    a[b], a[hi] = a[hi], a[b]           # pivot to its place
    return b

def quicksort(a, lo=0, hi=None):
    if hi is None:
        hi = len(a) - 1
    if lo >= hi:                        # 0 or 1 element
        return
    m = partition(a, lo, hi)
    quicksort(a, lo, m - 1)             # left of pivot
    quicksort(a, m + 1, hi)             # right of pivot
```

Look at the two recursive calls. **They skip `m` itself**, since the pivot is finished. And there is no third line combining anything.

### When the pivot is good

If the pivot lands somewhere near the middle each time, the picture is the same as merge sort's: **the problem halves at each level, so there are about log n levels, and each level partitions n elements in total.**

```
[               n                ]     n work
[      n/2      ] [     n/2      ]     n work
[  n/4  ][  n/4  ][  n/4  ][ n/4 ]     n work
   ...                                 about log n levels

O(n log n)
```

### When the pivot is terrible

Now suppose the teacher always picks the first child in the line, **and the children happened to arrive already in height order.** The first child is the shortest of all.

*Everyone shorter, go left.* **Nobody moves.** *Everyone taller, go right.* Everybody. They have spent n comparisons and reduced the problem by one child. And the same thing happens next time:

```
[ 1  2  3  4  5  6  7  8 ]   pivot 1:  7 comparisons
   [ 2  3  4  5  6  7  8 ]   pivot 2:  6
      [ 3  4  5  6  7  8 ]   pivot 3:  5
         [ 4  5  6  7  8 ]   pivot 4:  4
            ...
                             n levels instead of log n

7 + 6 + 5 + … + 1  →  O(n²)
```

**On a million already-sorted values, that is 500 billion comparisons**, and a recursion a million frames deep. The input that should have been easiest is the worst possible.

### So choose at random

That is why the first line of `partition` picks a random index. **With a random pivot, no particular input is bad.** You could still be unlucky on a given run, and the chance of being unlucky at every level is astronomically small. The expected time is O(n log n), for any input, including sorted ones.

It is a neat idea to be able to explain: **randomness takes the worst case away from the input and gives it to the dice.**

### Duplicates

One more weak spot, briefly, because it is a good follow-up question. **If every value is the same, nothing is ever `< pivot`**, so every partition is maximally lopsided and it is O(n²) again, random pivot or not. The fix is **three-way partitioning**: smaller, equal and larger, with the whole equal block finished in one go.

### Side by side

| | **Merge sort** | **Quicksort** |
|---|---|---|
| Work happens | When combining | **When splitting** |
| Average | O(n log n) | O(n log n) |
| Worst | **O(n log n)** | O(n²), made unlikely by random pivots |
| Extra space | O(n) | **O(log n)**, for the recursion |
| Stable | **Yes** | No |
| Good when | You need guarantees or stability, or data is on disk | **You want to sort in memory, in place** |

### Partition on its own

The partition step is worth remembering separately, because it solves problems by itself. **"Find the kth smallest element."** Partition once: if the pivot landed at index k, you're done. If it landed past k, look only on the left. Otherwise only on the right.

You recurse into **one** side instead of both, so the work is n + n/2 + n/4 + …, **which is O(n) on average.** It is called quickselect, and it beats sorting the whole array to read one value.

### Reading the picture

Five values: 2, 1, 4, 8, 5, with a pointer marked **pivot** on the 4. **The two boxes on its left are one colour and the two on its right another.** State what is guaranteed about each colour, and what is not guaranteed about the order within it. Then say which of the five values will not move again for the rest of the sort.

### What an interviewer will push on

*"Explain quicksort and its worst case."* "Pick a pivot, partition so smaller values are to its left and larger to its right, which puts the pivot in its final position, then recurse on both sides. Balanced partitions give O(n log n). Consistently bad pivots, like the first element of a sorted array, give O(n²), so I choose the pivot at random."

*"Find the kth largest element without sorting."* Quickselect: partition, then recurse only into the side containing k. O(n) average. Or a min-heap of size k, at O(n log k).

> **New words**
> - **Pivot:** the element around which an array is partitioned.
> - **Partition:** rearranging elements so that those smaller than the pivot come before it and those larger come after.
> - **Quickselect:** finding the kth smallest element by partitioning and recursing into one side only.

### Check yourself

**1. After partitioning `[7, 3, 9, 1, 5]` around the pivot 5, at which index is the 5?**
Index 2. Two values, 3 and 1, are smaller than it, so it must sit after exactly those two.

**2. Why does choosing the first element as the pivot perform badly on sorted input?**
The first element is the smallest, so every partition puts all other elements on one side. The problem shrinks by one element per level, giving n levels and O(n²) work.

## 5
### Marks out of 100

The board results are in. **You have to sort the maths marks of 10 lakh students**, and each mark is a whole number from 0 to 100.

You could run merge sort: about twenty million operations. But think about what a clerk with a pencil would do, long before computers. **They would draw 101 boxes on a sheet of paper, labelled 0 to 100. Then go down the list once, putting a tally mark in the right box for each student.**

```
  0 | ||
  1 | |
 ...
 72 | ||||| ||||| |||
 73 | ||||| ||
 ...
100 | |||
```

Now read the sheet from the top. *Two students with 0. One with 1. …* **Write them out and the list is sorted.** They never compared one student's marks with another's.

That is counting sort, and it beats O(n log n).

### By hand

Take five values that can only be 0, 1 or 2:

```
input    [ 2   0   1   2   0 ]

PASS 1: count how many there are of each value

  see 2  →  counts  [0, 0, 1]
  see 0  →  counts  [1, 0, 1]
  see 1  →  counts  [1, 1, 1]
  see 2  →  counts  [1, 1, 2]
  see 0  →  counts  [2, 1, 2]
                     │  │  │
                     │  │  └── two 2s
                     │  └───── one 1
                     └──────── two 0s

PASS 2: write each value out, as many times as it was counted

  two 0s, one 1, two 2s

output   [ 0   0   1   2   2 ]
```

Two passes and no comparisons between elements at all.

### In code

```python
def counting_sort(a, k):
    # every value in a is an int from 0 to k-1
    counts = [0] * k
    for x in a:                        # O(n)
        counts[x] += 1
    out = []
    for value, c in enumerate(counts):  # O(k)
        out.extend([value] * c)        # O(n) in total
    return out

counting_sort([2, 0, 1, 2, 0], 3)   # [0, 0, 1, 2, 2]
```

The trick is in one line: `counts[x] += 1`. **The value itself is used as an index.** From the arrays lesson, going to index x is O(1), so each element finds its box instantly, without being compared with anything.

### The cost

Let `n` be the number of elements and `k` the number of possible values:

```
count the elements       n
walk over the boxes      k
write the output         n
                       ──────
                       O(n + k)
```

For the board results:

```
n = 10,00,000 students,  k = 101 possible marks

counting sort     ~  2 million operations
merge sort        ~ 20 million operations
```

Ten times less work, and the gap grows with n.

### Didn't we prove this was impossible?

Step 3 said no sort can beat n log n. **Read the small print: no sort *that works by comparing elements* can.** Counting sort doesn't compare. It uses extra knowledge, *that the values are small integers*, to jump straight to the right place.

This is a pattern worth noticing well beyond sorting. **When a general method has a lower bound, ask what you know about your particular data that the general method isn't using.**

### When it is a disaster

The `k` in O(n + k) is not decoration. **Watch what happens when the range is large:**

```
sort these five phone numbers:

[9847012345, 9895567890, 9446011223, 9745098765, 9633044556]

counting sort needs one box per possible value:
  k ≈ 10,000,000,000 boxes   ≈  80 GB of memory

to sort 5 numbers
```

So the condition in the summary is the whole condition: **integers in a small range.** A good rule: it's attractive when k is about the same size as n, or smaller.

| Sorting | Range, k | Counting sort? |
|---|---:|---|
| Exam marks | 101 | **Excellent** |
| Ages of customers | ~120 | **Excellent** |
| Letters in a string | 26 | **Excellent** |
| Star ratings | 5 | **Excellent** |
| Phone numbers | 10¹⁰ | No |
| Prices with paise | Enormous | No |
| Names | Not integers | No |

### Sorting records, and stability

One extension, since real data is rarely bare integers. **If you are sorting students by marks, you need the students to come out, and not just the numbers.** Use buckets that hold the records:

```python
def bucket_by_marks(students, k=101):
    buckets = [[] for _ in range(k)]
    for s in students:
        buckets[s.marks].append(s)    # keeps arrival order
    return [s for b in buckets for s in b]
```

Since each bucket is filled in input order, **two students with 72 come out in the order they went in. It is stable.** This stability is what lets **radix sort** handle larger numbers: it runs a stable counting sort on the last digit, then on the next digit and so on.

### The idea outlives the sort

In interviews you will use *counting* far more often than *counting sort.* The same array of tallies answers a whole class of questions:

```python
def is_anagram(s, t):
    counts = [0] * 26
    for ch in s:
        counts[ord(ch) - ord('a')] += 1
    for ch in t:
        counts[ord(ch) - ord('a')] -= 1
    return all(c == 0 for c in counts)
```

*Are "listen" and "silent" anagrams?* You could sort both strings and compare, in O(n log n). **Or count the letters, in O(n).** When a problem mentions lowercase letters, digits or values up to some small number, a count array should come to mind. And when the values aren't small integers, the same idea works with a hash map, which is the next module.

### Choosing a sort

The whole lesson, as a decision:

```
Do I need to implement it at all?
│
├─ no  →  call sorted() / .sort().  O(n log n), stable
│
└─ yes, or I can exploit the data
   │
   ├─ values are integers in a small range     →  counting sort   O(n + k)
   ├─ need a guaranteed n log n, or stability,
   │  or the data is on disk                   →  merge sort      O(n log n)
   ├─ in memory, want it in place              →  quicksort       O(n log n) avg
   └─ only need the kth smallest               →  quickselect     O(n) avg
```

And before any of them, the question from step 3: **would having it sorted make the actual problem easy?**

### Reading the picture

Three things, top to bottom: the **input**, 2, 0, 1, 2, 0, a map of **counts** saying there are two 0s, one 1 and two 2s and the **output**, 0, 0, 1, 2, 2. **Cover the output and produce it from the counts alone.** You didn't need to look at the input, which is the idea. Then say what the counts map would look like if a single value of 1,000 were added to the input, and why that would be bad news.

### What an interviewer will push on

*"Can you sort faster than O(n log n)?"* "Not with comparisons alone. If the values are integers in a small range k, counting sort does it in O(n + k) by counting occurrences and writing them out. It stops being worthwhile when k is much larger than n."

*"Sort an array containing only 0s, 1s and 2s."* Counting sort in two passes is a fine answer. The follow-up is usually to do it in one pass, which is three-way partitioning from step 4, known as the Dutch national flag problem.

> **New words**
> - **Counting sort:** sorting integers from a small range by counting how many times each value occurs.
> - **Bucket:** a slot that collects all elements sharing a key.
> - **Radix sort:** sorting numbers digit by digit, using a stable sort for each digit.

### Check yourself

**1. What are the counts, and the output, for counting sort on `[3, 1, 3, 0, 1, 3]`?**
Counts for values 0 to 3 are `[1, 2, 0, 3]`, and the output is `[0, 1, 1, 3, 3, 3]`.

**2. You must sort 1,000 integers that can be anywhere between 0 and 10⁹. Counting sort?**
No. It would need a billion counters to sort a thousand values. Use an ordinary O(n log n) sort.

**3. Why does counting sort not contradict the n log n lower bound for sorting?**
The bound applies to sorts that learn about the data only by comparing elements. Counting sort uses values as array indexes and makes no comparisons between elements.
