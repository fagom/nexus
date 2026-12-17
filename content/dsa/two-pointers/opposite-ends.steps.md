## 1
### Two snacks, exactly ₹10

A vending machine at Ernakulam South station has six snacks, **arranged from cheapest to dearest**, and you have a ₹10 voucher that must be used up exactly, on two different snacks.

```
price   ₹1   ₹3   ₹4   ₹6   ₹8   ₹11
index    0    1    2    3    4    5
```

You already know one way to solve this: the hash map from the previous module, O(n) time and O(n) extra memory. **But this time the prices are sorted, and that is worth a great deal.** This lesson solves it in O(n) time with no extra memory at all, using two fingers.

### Put a finger on each end

Place your left index finger on the cheapest snack and your right on the dearest. Add them up:

```
[  1    3    4    6    8   11  ]
   ▲                         ▲
   l                         r

   1 + 11 = 12
```

In code these fingers are two integers, `l` and `r`, holding **indexes** into the array. That is all a "pointer" means in this context.

### Why start at the ends?

Because at the ends, **you know which way each move will take the sum.** The array is sorted, so:

- Moving `l` to the right lands on a bigger price. **The sum goes up, or stays the same**
- Moving `r` to the left lands on a smaller price. **The sum goes down, or stays the same**

So you have a dial with two buttons on it:

```
sum too small?   →   l += 1    (raise it)
sum too big?     →   r -= 1    (lower it)
sum just right?  →   done
```

Now imagine starting both fingers at the left end instead. Both moves would increase the sum. **You would have a dial that only turns one way**, and when the sum was too big you'd have nothing to press. Opposite ends is what gives you both directions.

### The claim that needs checking

That much is intuitive, and there is a gap in it that a careful person should notice. **Each move abandons an element forever.** `l` never goes back left and `r` never goes back right. How do we know we didn't just step over half of the answer?

The summary of this step says it: *each comparison safely removes one element.* **The word "safely" is the whole algorithm**, and it has a two-line proof.

Look at our first position, where 1 + 11 = 12, which is too big. Consider the 11. **It is being paired with 1, the smallest price there is.** If even the cheapest partner makes it overshoot, then every other partner overshoots by more:

```
11 + 1  = 12   too big
11 + 3  = 14   bigger
11 + 4  = 15   bigger
11 + 6  = 17   bigger
11 + 8  = 19   bigger
```

So **11 is in no valid pair at all.** We haven't guessed that. We know it, from one addition. Dropping it loses nothing.

The mirror argument works on the left. If `a[l] + a[r]` is too small, then `a[l]` is too small **even with the largest partner available**, so `a[l]` is in no valid pair and can go.

### Count what one comparison buys

```
pairs among 6 elements                      15
pairs involving the 11                       5

one addition, 12 > 10, eliminated           5 pairs
```

With n elements there are about n²/2 pairs. **Each comparison removes an element, and with it every pair that element was in.** After at most n − 1 comparisons, nothing is left. That is how O(n²) possibilities are dealt with in O(n) steps.

### The code

```python
def pair_sum(a, target):        # a must be sorted
    l, r = 0, len(a) - 1
    while l < r:
        s = a[l] + a[r]
        if s == target:
            return [l, r]
        if s < target:
            l += 1              # a[l] is too small for anyone
        else:
            r -= 1              # a[r] is too big for anyone
    return []
```

Note `while l < r`, with a strict less-than. **When the two fingers meet on the same snack, we stop, because a pair needs two different snacks.**

### Against the alternatives

| | Time | Extra memory | Needs |
|---|---|---|---|
| Try every pair | O(n²) | O(1) | Nothing |
| Hash map | O(n) | O(n) | Nothing |
| **Two pointers** | **O(n)** | **O(1)** | **Sorted input** |
| Sort, then two pointers | O(n log n) | O(1) or O(n) | Permission to reorder |

If the input arrives sorted, two pointers is the best of them. If it doesn't and you need the original indexes, the hash map is usually the better answer.

### Reading the picture

Six cells, 1, 3, 4, 6, 8, 11, **with `l` under the first and `r` under the last.** Nothing has been compared yet. Before going on, do the first move in your head: what is the sum, is it above or below 10 and which pointer moves? Then, harder, **say which element is eliminated and why nobody could ever pair with it.**

### What an interviewer will push on

*"Find two numbers in a sorted array that sum to a target, in O(1) space."* "Two pointers from opposite ends. If the sum is too small I move the left one up, too big and I move the right one down."

*"How do you know you don't skip the answer?"* "When the sum is too big, the right element is already paired with the smallest remaining value and still overshoots, so it can't be in any solution and discarding it is safe. Symmetrically for the left."

> **New words**
> - **Pointer:** here, an integer index into an array, moved as the algorithm progresses.
> - **Two pointers:** a technique that maintains two indexes and moves them according to a rule, commonly inward from opposite ends.

### Check yourself

**1. In a sorted array, `a[l] + a[r]` is less than the target. Which pointer moves?**
`l`, to the right. `a[l]` is too small even with the largest available partner, so it can be discarded.

**2. Why does the loop condition use `l < r` and not `l <= r`?**
When `l == r` both pointers are on the same element, and a pair requires two different elements.

## 2
### Too dear

First press of the calculator. The cheapest snack and the dearest:

```
[  1    3    4    6    8   11  ]
   ▲                         ▲
   l                         r

   1 + 11 = 12        target 10        too big by 2
```

**Twelve rupees. You have ten.** Something has to give, and this step is about being completely sure which.

### Who is the problem?

There are two snacks in your hands. It would be easy to think you have a free choice: put back the 1, or put back the 11. **You don't.** Try both.

**Suppose you put back the 1**, moving `l` right. The next cheapest is 3, and 3 + 11 = 14. That is worse, and everything further right is worse still. **You would have thrown away the 1, which may be in the answer, and kept the 11, which can't be.**

**Suppose you put back the 11**, moving `r` left. The next is 8, and 1 + 8 = 9. That is closer, and a whole new set of possibilities is open.

So the rule is forced: **when the sum is too big, move `r`.**

### The argument, in one breath

This is the sentence to be able to say at a whiteboard:

> The 11 is already with the **smallest** partner that exists, and it is **still** too big. So no partner can save it. Remove it.

Notice its structure, because every two-pointer proof has the same one. **You find an element that fails even in its best case.** Once something fails in the most favourable circumstances available, you don't need to try the others.

### Make the eliminated pairs visible

It can help to see the problem as a grid. Each cell is one possible pair, showing its sum. **We want to find a 10:**

```
              r →
         3    4    6    8   11
      ┌────┬────┬────┬────┬────┐
l   1 │  4 │  5 │  7 │  9 │ 12 │  ◀── we looked here
    3 │    │  7 │  9 │ 11 │ 14 │
    4 │    │    │ 10 │ 12 │ 15 │
    6 │    │    │    │ 14 │ 17 │
    8 │    │    │    │    │ 19 │
      └────┴────┴────┴────┴────┘
```

We looked at the top-right cell and saw 12. Now look down that column. **Sums increase as you go down, because the left value increases.** 12, 14, 15, 17, 19. If the top of the column is already too big, **the entire column is too big:**

```
              r →
         3    4    6    8   11
      ┌────┬────┬────┬────┬────┐
l   1 │  4 │  5 │  7 │  9 │ ╳  │
    3 │    │  7 │  9 │ 11 │ ╳  │
    4 │    │    │ 10 │ 12 │ ╳  │   one comparison
    6 │    │    │    │ 14 │ ╳  │   crossed out a column
    8 │    │    │    │    │ ╳  │
      └────┴────┴────┴────┴────┘
```

**Moving `r` left is crossing out a column. Moving `l` right will be crossing out a row.** The algorithm starts in the top-right corner of this grid and walks, one row or column at a time, towards the 10. The grid has about n²/2 cells and there are only about n rows and columns to cross out.

If you remember one picture from this lesson, make it this one.

### In the code

This step is one branch of the loop:

```python
s = a[l] + a[r]      # 1 + 11 = 12
if s > target:       # 12 > 10
    r -= 1           # column for 11 is gone
```

State after: `l = 0`, `r = 4`.

### Start a trace

We'll add a row per step:

```
 l  r │ a[l]  a[r] │ sum │ decision        │ eliminated
──────┼────────────┼─────┼─────────────────┼───────────
 0  5 │   1    11  │  12 │ too big, r -= 1 │ 11
```

### What if the values are equal to each other?

A small worry that sometimes comes up: duplicates. Suppose the array ended `..., 11, 11`. **Nothing changes.** We would drop the first 11, meet the second, find it too big for the same reason and drop that. The argument never assumed the values were distinct, only that they are in non-decreasing order.

### What if it isn't sorted?

And the assumption that *is* essential. Run the same move on an unsorted array, `[8, 1, 6, 4, 11, 2]` with target 10:

```
l = 0 (8),  r = 5 (2).   8 + 2 = 10.  lucky

but with [8, 1, 6, 4, 11, 3]:
l = 0 (8),  r = 5 (3).   8 + 3 = 11.  too big, drop the 3?
the answer is 6 + 4, or... the 3 might have paired with a 7.
"8 is paired with the smallest" is simply false. nothing is proved
```

**On unsorted data, a sum being too big says nothing about any other pair.** The elimination is bought entirely with sortedness. Before using this technique, check that you have it, or that you are allowed to create it by sorting.

### Reading the picture

Both end cells are highlighted: **the 1 under `l` and the 11 under `r`.** Those are the two values in the addition. Say the sum, then point at the cell that will never be looked at again after this step. Then predict the next addition before you turn the page.

### What an interviewer will push on

*"Why move the right pointer and not the left?"* "Moving the left pointer would increase a sum that's already too large. More precisely, the right element is too large even with the smallest partner, so it's the one that's provably not in any answer."

> **New words**
> - **Eliminate:** rule a candidate out permanently, on the basis of a proof that it cannot be part of any solution.

### Check yourself

**1. In `[2, 5, 9, 15]` with target 12, the first sum is 17. Which value is eliminated?**
15. Even with the smallest partner, 2, it overshoots.

**2. In the grid of pair sums, what does moving `r` one place left correspond to?**
Crossing out a column: every remaining pair that uses the element `r` was pointing at.

## 3
### Too cheap

The 11 is back on the shelf. Your right finger has moved to the 8:

```
[  1    3    4    6    8   11  ]
   ▲                    ▲    ░
   l                    r   gone

   1 + 8 = 9          target 10        short by 1
```

**Nine rupees. One short.** So tempting. It is almost right, and "almost" is precisely when people make the wrong move.

### The tempting wrong idea

One short. *Surely we should keep the 1 and look for something that goes with it?* A 9 would be perfect.

But think about where a 9 could be. **The array is sorted, and everything to the right of the 8 has already been eliminated.** The 8 is the largest price still in play. The largest sum the 1 can possibly make, with anything that remains, is the one we are looking at: 9.

> The 1 is with the **largest** partner available, and it is **still** too small. So no partner can save it. Remove it.

It is the previous step's sentence with two words changed. **The 1 goes, and `l` moves right.**

### In the grid

Last time we crossed out a column. This time it's a row. The 1's row is what remains of its possible partners:

```
              r →
         3    4    6    8   11
      ┌────┬────┬────┬────┬────┐
l   1 │  4 │  5 │  7 │  9 │ ╳  │  ◀── we are at the 9
    3 │    │  7 │  9 │ 11 │ ╳  │
    4 │    │    │ 10 │ 12 │ ╳  │
    6 │    │    │    │ 14 │ ╳  │
    8 │    │    │    │    │ ╳  │
      └────┴────┴────┴────┴────┘
```

Along a row, sums increase to the right, so everything to the left of the 9 is smaller still: 7, 5, 4. **The biggest is too small, so all of them are:**

```
              r →
         3    4    6    8   11
      ┌────┬────┬────┬────┬────┐
l   1 │ ╳  │ ╳  │ ╳  │ ╳  │ ╳  │  whole row gone
    3 │    │  7 │  9 │ 11 │ ╳  │
    4 │    │    │ 10 │ 12 │ ╳  │
    6 │    │    │    │ 14 │ ╳  │
    8 │    │    │    │    │ ╳  │
      └────┴────┴────┴────┴────┘
```

Two comparisons so far, **and 9 of the 15 possible pairs are gone.**

### Note what was never computed

We never tried 1 + 3, 1 + 4 or 1 + 6. Those three pairs were eliminated **without being added up.** If you only take in one thing about why this algorithm is fast, take that: it wins by not looking.

### The trace

```
 l  r │ a[l]  a[r] │ sum │ decision          │ eliminated
──────┼────────────┼─────┼───────────────────┼───────────
 0  5 │   1    11  │  12 │ too big,   r -= 1 │ 11
 0  4 │   1     8  │   9 │ too small, l += 1 │ 1
```

### The invariant

With one move in each direction done, we can state what is true throughout. This sentence is the correctness proof:

> **If a valid pair exists, both of its elements are between `l` and `r`, inclusive.**

Check it holds in all three moments:

- **At the start**, `l` and `r` span the whole array. Trivially true
- **After each move**, the element we dropped was proved to be in no valid pair. So if a pair existed inside before, it still exists inside now
- **At the end**, if `l` meets `r` without a hit, there is no room for two elements. So no pair existed

That last line matters as much as the others. **It is why `return []` is a trustworthy answer**, and not just "we didn't find one".

### A common bug: moving both

Under pressure, people sometimes write this:

```python
if s != target:
    l += 1
    r -= 1          # ✗ moves both
```

Each proof eliminates **one** element. Moving both throws away a second element about which nothing has been proved. On our array:

```
1 + 11 = 12  → move both →  3 + 8 = 11
3 + 8  = 11  → move both →  4 + 6 = 10   found. by luck

[1, 4, 6, 9], target 10
1 + 9 = 10   found immediately

[1, 4, 6, 8], target 10
1 + 8 = 9    → move both →  4 + 6 = 10   found. luck again

[2, 3, 7, 20], target 10
2 + 20 = 22  → move both →  3 + 7 = 10   luck

[1, 2, 8, 9], target 11
1 + 9 = 10   → move both →  2 + 8 = 10   → loop ends.  MISSED
                             the answer was 2 + 9
```

It is a nasty bug precisely because it passes so many tests. **One comparison, one proof, one move.**

### How many steps can this take?

Every iteration either returns, or moves exactly one pointer one place towards the other. They start n − 1 apart and stop when they meet. **So there are at most n − 1 iterations.** O(n), with no further analysis needed.

### Reading the picture

The 11 is now dimmed. **The two highlighted cells are the 1 and the 8.** Dimmed means eliminated. Add the highlighted pair, decide which way it misses and say which cell will be dimmed in the next picture. Then check the invariant: are both halves of the real answer, 4 and 6, still between `l` and `r`?

### What an interviewer will push on

*"Prove that your algorithm is correct."* State the invariant: if a solution exists, both its elements lie within [l, r]. It holds initially, each move only discards an element shown to be in no solution and when the pointers meet no pair remains. That is a complete proof in three sentences.

> **New words**
> - **Invariant:** a property that holds before the loop starts and is preserved by every iteration.

### Check yourself

**1. With `l` on 2 and `r` on 7, target 12, what is eliminated?**
The 2. Even with 7, the largest value still in play, the sum is only 9.

**2. Why is it wrong to move both pointers when the sum doesn't match?**
A single comparison proves only that one of the two elements can't be in any solution. Moving both discards an element that might be part of the answer.

## 4
### Over again

Your left finger is on the 3 now, and your right is still on the 8:

```
[  1    3    4    6    8   11  ]
   ░    ▲              ▲    ░
        l              r

   3 + 8 = 11         target 10        over by 1
```

**Eleven. One over.** You know this move. So this step runs it quickly and then does something more valuable: it shows you the same technique solving a problem that has no sums in it at all.

### The move

> The 8 is with the smallest partner still available, the 3, and it is still too big. The 8 is out.

```
 l  r │ a[l]  a[r] │ sum │ decision          │ eliminated
──────┼────────────┼─────┼───────────────────┼───────────
 0  5 │   1    11  │  12 │ too big,   r -= 1 │ 11
 0  4 │   1     8  │   9 │ too small, l += 1 │ 1
 1  4 │   3     8  │  11 │ too big,   r -= 1 │ 8
```

One subtlety in that sentence: **"the smallest partner still available".** 1 is smaller than 3, and 8 + 1 would have been 9. But the 1 was eliminated in the previous step, so it isn't a candidate for anybody. Each proof is relative to what is still in play, and the invariant makes that legitimate.

### The same shape, without any arithmetic

Here is a problem: **is this word a palindrome?** Does it read the same backwards? `malayalam` does.

Put a finger on each end. Compare. **If they match, both move inward. If they don't, the answer is no:**

```
m  a  l  a  y  a  l  a  m
▲                       ▲     m == m   ✓
   ▲                 ▲        a == a   ✓
      ▲           ▲           l == l   ✓
         ▲     ▲              a == a   ✓
            ▲                 met in the middle. palindrome
```

```python
def is_palindrome(s):
    l, r = 0, len(s) - 1
    while l < r:
        if s[l] != s[r]:
            return False
        l += 1
        r -= 1
    return True
```

O(n) time and O(1) space. The one-liner `s == s[::-1]` also works and **builds a whole reversed copy**, so it uses O(n) space. Interviewers sometimes ask for the version above for that reason.

Notice that here **moving both pointers is correct**, because a match settles both characters at once. The rule was never *move one pointer.* It is *move whatever you have proved you are finished with.*

### The realistic version

The interview problem usually adds a twist: **ignore case, spaces and punctuation.** `"Was it a car or a cat I saw?"` should pass. You don't need to clean the string first. Let the pointers skip:

```python
def is_palindrome(s):
    l, r = 0, len(s) - 1
    while l < r:
        if not s[l].isalnum():
            l += 1
        elif not s[r].isalnum():
            r -= 1
        elif s[l].lower() != s[r].lower():
            return False
        else:
            l += 1
            r -= 1
    return True
```

The `if / elif` chain does **one thing per iteration** and lets the loop condition re-check `l < r` each time. Writing it with inner `while` loops is also fine, and then each inner loop needs its own `l < r` check or it can run off the end of a string like `"!!!"`.

### And reversing in place

A third member of the family. **Reverse an array without using another array:** swap the two ends, step inward.

```python
def reverse(a):
    l, r = 0, len(a) - 1
    while l < r:
        a[l], a[r] = a[r], a[l]
        l += 1
        r -= 1
```

```
[1, 2, 3, 4, 5]   swap 1 and 5   →   [5, 2, 3, 4, 1]
                  swap 2 and 4   →   [5, 4, 3, 2, 1]
                  l meets r. done
```

### The skeleton

Put the three side by side and the common structure is plain:

```python
l, r = 0, len(a) - 1
while l < r:
    # look at a[l] and a[r]
    # decide which end (or both) is finished
    # move it inward
```

| Problem | Look at | Finished with |
|---|---|---|
| Pair with sum k, sorted | `a[l] + a[r]` | **One end**: left if too small, right if too big |
| Palindrome | `s[l]` against `s[r]` | Both, on a match |
| Reverse in place | — | Both, after swapping |
| Container with most water (step 6) | Two heights | **The shorter one** |

That is what the lesson's summary means by *sorted or symmetric data.* Sorted gives you the sum problems. Symmetric gives you the palindromes and reversals.

### How to recognise it

When reading a problem, these should make you think of two fingers on two ends:

- The input is **sorted**, and the question is about a **pair**
- The words **palindrome, mirror, reverse, symmetric**
- **"In place"** or **"O(1) extra space"** on an array problem
- The answer depends on **the distance between two positions**

### Reading the picture

Two cells are dimmed now, the 1 and the 11, **and the highlighted pair is the 3 and the 8.** Do the addition, decide and say which cell is dimmed next. Then count: after that, how many cells remain between the pointers, inclusive, and how many pairs do they make? It started at 15.

### What an interviewer will push on

*"Check whether a string is a palindrome, ignoring punctuation, in O(1) space."* "Two pointers from both ends, skipping non-alphanumeric characters and comparing lowercased characters. I don't build a cleaned or reversed copy, so it's O(n) time and O(1) space." Mention testing it on a string that is all punctuation.

> **New words**
> - **Palindrome:** a sequence that reads the same forwards and backwards.

### Check yourself

**1. How many comparisons does the basic palindrome check make on a palindrome of length 9?**
Four. The pointers compare positions 0/8, 1/7, 2/6 and 3/5, and meet at the middle character, which needs no comparison.

**2. Why is moving both pointers correct for a palindrome check and wrong for pair sum?**
A character match settles both positions at once. A sum comparison only proves that one of the two elements can't be in the answer.

## 5
### Closing in

The 8 has gone back on the shelf. **Four snacks have been touched, three eliminated**, and the fingers are now quite close together:

```
[  1    3    4    6    8   11  ]
   ░    ▲         ▲    ░    ░
        l         r

   3 + 6 = 9          target 10        short by 1
```

Nine again. The 3 is with the largest partner that remains, and is still short. **The 3 is out.**

### The trace

```
 l  r │ a[l]  a[r] │ sum │ decision          │ eliminated
──────┼────────────┼─────┼───────────────────┼───────────
 0  5 │   1    11  │  12 │ too big,   r -= 1 │ 11
 0  4 │   1     8  │   9 │ too small, l += 1 │ 1
 1  4 │   3     8  │  11 │ too big,   r -= 1 │ 8
 1  3 │   3     6  │   9 │ too small, l += 1 │ 3
```

Four comparisons and four eliminations. Only the 4 and the 6 are left, and you can see what is about to happen.

### The path through the grid

Now that the walk is nearly over, it's worth looking at all of it at once. Number the cells in the order we visited them:

```
              r →
         3    4    6    8   11
      ┌────┬────┬────┬────┬────┐
l   1 │    │    │    │ ②  │ ①  │
    3 │    │    │ ④  │ ③  │    │
    4 │    │    │ ⑤  │    │    │   ⑤ = 4 + 6 = 10
    6 │    │    │    │    │    │
    8 │    │    │    │    │    │
      └────┴────┴────┴────┴────┘
```

**It is a staircase**: left when the sum is too big, down when it is too small. It starts in the top-right corner and descends towards the answer. It can never double back, so it can never be longer than the number of rows plus the number of columns.

This exact walk solves another well-known problem directly. **"Search for a value in a matrix whose rows and columns are each sorted."** Start top-right. Value too big, move left. Too small, move down. It is the same algorithm, with the grid given to you instead of imagined.

```python
def search_matrix(m, target):
    r, c = 0, len(m[0]) - 1          # top-right
    while r < len(m) and c >= 0:
        if m[r][c] == target:
            return True
        if m[r][c] > target:
            c -= 1                   # drop a column
        else:
            r += 1                   # drop a row
    return False
```

For an m × n matrix that is **O(m + n)**, against O(m · n) for looking everywhere.

### Why top-right?

A good question to ask yourself. **Try starting top-left**, at the smallest value. If the target is bigger, do you go right or down? *Both increase the value.* The comparison gives you no reason to prefer either, so you can't eliminate anything.

At top-right, one direction decreases and the other increases, so every comparison has a definite answer. (Bottom-left works equally well.) It is the same reason the two pointers start at **opposite** ends.

### A variant: closest, when there is no exact pair

Interviewers often follow up with: **"What if no pair sums to exactly 10? Return the closest."** The walk doesn't change at all. You just remember the best sum seen on the way:

```python
def closest_pair_sum(a, target):
    l, r = 0, len(a) - 1
    best = a[l] + a[r]
    while l < r:
        s = a[l] + a[r]
        if abs(s - target) < abs(best - target):
            best = s
        if s == target:
            break
        if s < target:
            l += 1
        else:
            r -= 1
    return best

closest_pair_sum([1, 3, 4, 8, 11], 10)   # 9
```

The same elimination argument holds: when a sum is too big, every other pair using `a[r]` is **even bigger, and so even further from the target.** It can be dropped safely.

### Another variant: how many pairs are under the limit?

One more, because it shows that a single comparison can sometimes count many answers. **"How many pairs sum to less than 10?"** If `a[l] + a[r] < 10`, then `a[l]` works with `a[r]` **and with everything between them**, since those are all smaller. That is `r − l` pairs, counted in one go:

```python
def pairs_below(a, limit):
    l, r, count = 0, len(a) - 1, 0
    while l < r:
        if a[l] + a[r] < limit:
            count += r - l      # a[l] with a[l+1..r]
            l += 1
        else:
            r -= 1
    return count
```

```
[1, 3, 4, 6, 8, 11], limit 10
1 + 11 = 12  no   r--
1 + 8  =  9  yes  count += 4   (1 with 3, 4, 6, 8)   l++
3 + 8  = 11  no   r--
3 + 6  =  9  yes  count += 2   (3 with 4, 6)         l++
4 + 6  = 10  no   r--
total 6
```

There are six such pairs, found in five comparisons. **In the pair-sum problem a comparison eliminates many pairs. Here it accepts many pairs.** Same leverage.

### Reading the picture

Three cells are dimmed: the 1, the 8 and the 11. **The highlighted pair is the 3 and the 6.** One more cell will be dimmed by this comparison. Say which. Then look at what will be left between the two pointers, and add those two numbers before turning to the next step.

### What an interviewer will push on

*"Search a matrix where each row and each column is sorted."* "Start at the top-right. If the value is larger than the target, that whole column is too large, so move left. If it's smaller, that whole row is too small, so move down. O(m + n) time, O(1) space. It's the two-pointer elimination argument in two dimensions."

> **New words**
> - **Staircase search:** walking a grid with sorted rows and columns from a corner, eliminating one row or column per comparison.

### Check yourself

**1. In a row- and column-sorted matrix, you are at the top-right and the value is smaller than the target. What can you eliminate?**
The whole top row. The top-right value is the largest in that row, so every value in it is too small.

**2. When counting pairs with sum below a limit, why can you add `r - l` at once?**
If `a[l] + a[r]` is below the limit, then `a[l]` plus any value between `l` and `r` is also below it, since those values are no larger than `a[r]`. There are `r − l` such partners.

## 6
### Ten rupees exactly

```
[  1    3    4    6    8   11  ]
   ░    ░    ▲    ▲    ░    ░
             l    r

   4 + 6 = 10         target 10        ✓
```

**Four and six.** A murukku and a packet of banana chips, as it happens. You take both, the voucher is used up and the train is on time.

### The whole run

```
 l  r │ a[l]  a[r] │ sum │ decision          │ eliminated
──────┼────────────┼─────┼───────────────────┼───────────
 0  5 │   1    11  │  12 │ too big,   r -= 1 │ 11
 0  4 │   1     8  │   9 │ too small, l += 1 │ 1
 1  4 │   3     8  │  11 │ too big,   r -= 1 │ 8
 1  3 │   3     6  │   9 │ too small, l += 1 │ 3
 2  3 │   4     6  │  10 │ found. return     │
```

**Five additions**, no extra memory and every step justified.

### The finished code

```python
def pair_sum(a, target):
    l, r = 0, len(a) - 1
    while l < r:
        s = a[l] + a[r]
        if s == target:
            return [l, r]
        if s < target:
            l += 1
        else:
            r -= 1
    return []
```

```
time    each iteration moves one pointer, at most n − 1 iterations   O(n)
space   two integers                                                 O(1)
```

### Test it

Four inputs, a few seconds each, each aimed at something:

```python
assert pair_sum([], 10) == []               # r is -1, loop never runs
assert pair_sum([5], 10) == []              # one element can't pair with itself
assert pair_sum([5, 5], 10) == [0, 1]       # two equal elements can
assert pair_sum([-7, -2, 3, 9], 1) == [1, 2] # negatives need nothing special
```

The last is worth noting. **Negative numbers are fine.** The argument only used the fact that the array is sorted.

### A harder problem with the same proof

To finish, the problem where this technique stops being obvious and becomes impressive. It is called **Container With Most Water.**

> You have vertical boards of different heights standing in a row. Pick two. Water poured between them forms a rectangle: its width is the distance between them and its height is **the shorter board**, since water spills over that. Which two hold the most?

```
heights   [ 3,  7,  2,  5,  4 ]

     7 │     █
       │     █
     5 │     █        █
     4 │     █        █  █
     3 │  █  █        █  █
     2 │  █  █  █     █  █
       └──────────────────
          0  1  2     3  4

area(1, 4) = width 3 × min(7, 4) = 12
```

Nothing is sorted here. **But the same style of argument works.** Start with the widest possible container, a finger on each end. Now, which finger moves?

> **Move the shorter board.** It is already at its best possible width, because the other finger is as far away as it will ever be. And it can't get more height than itself. So no container using it can beat this one. It is finished.

Read that next to *"11 is already with the smallest partner that exists and is still too big."* **It is the same proof**: an element that has had its best case can be discarded.

```python
def max_water(h):
    l, r, best = 0, len(h) - 1, 0
    while l < r:
        best = max(best, (r - l) * min(h[l], h[r]))
        if h[l] < h[r]:
            l += 1
        else:
            r -= 1
    return best
```

```
[3, 7, 2, 5, 4]

 l  r │ heights │ width │ area │ best │ move the shorter
──────┼─────────┼───────┼──────┼──────┼─────────────────
 0  4 │  3   4  │   4   │  12  │  12  │ l  (3 < 4)
 1  4 │  7   4  │   3   │  12  │  12  │ r  (4 < 7)
 1  3 │  7   5  │   2   │  10  │  12  │ r  (5 < 7)
 1  2 │  7   2  │   1   │   2  │  12  │ r  (2 < 7)
```

Ten possible containers, four looked at. O(n).

### Why not move the taller one?

The question you will be asked. **Moving the taller board inward makes the width smaller, and the height is still capped by the shorter board, which hasn't moved.** Width down, height no better: the area cannot improve. Only replacing the shorter board has any chance.

### The lesson on one card

```
TWO POINTERS FROM OPPOSITE ENDS

when    sorted + pair question
        palindromes, reversing
        "best pair", where one end can be proved finished

how     l = 0, r = n − 1
        while l < r:
            look at both
            move the one that cannot do better than it just did

why     each move discards an element that has already
        had its best possible partner

cost    O(n) time, O(1) space
```

### The whole answer, in one minute

> "Since the array is sorted, I put a pointer at each end. If the sum is too small, the left element is too small even with the largest partner, so I discard it by moving left up. If it's too big, the right element is too big even with the smallest partner, so I move right down. Each comparison eliminates one element, so it's at most n − 1 steps: O(n) time and O(1) space. If the array weren't sorted and I needed original indexes, I'd use a hash map instead."

### Reading the picture

The final frame. **The 4 and the 6 are marked found, and every other cell is dimmed.** For each dimmed cell, say in one sentence why it was safe to eliminate. There are four different moments, and only two different sentences. If you can give both, you understand this lesson.

### What an interviewer will push on

*"Container With Most Water: why is it correct to move the shorter line?"* "The area is width times the shorter height. For the shorter line, the current container is the best it can ever do: any other partner is closer, so the width is smaller, and the height can't exceed its own. So it can be discarded without missing the optimum."

> **New words**
> - **Greedy elimination:** discarding a candidate because it can be shown that no future choice involving it improves on what has already been seen.

### Check yourself

**1. Trace `pair_sum([2, 4, 5, 9, 13], 14)`.**
2 + 13 = 15, too big. 2 + 9 = 11, too small. 4 + 9 = 13, too small. 5 + 9 = 14, found: it returns `[2, 3]`.

**2. In Container With Most Water, the boards at `l` and `r` have heights 6 and 9. Which moves?**
The left one, since it is shorter. It already has the widest possible partner and can't use more than its own height.

**3. You are given an unsorted array and asked for the original indexes of a pair summing to k. Would you sort and use two pointers?**
Probably not. Sorting costs O(n log n) and destroys the original positions unless they are carried along. A hash map does it in O(n) directly.
