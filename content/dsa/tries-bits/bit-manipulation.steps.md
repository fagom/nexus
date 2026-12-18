## 1
### Numbers as rows of light switches

Think of a row of light switches on a wall in an old house in Kolkata, each either **off (0)** or **on (1)**. A computer stores every whole number as such a row of switches, called **bits**. The number 5, for instance, is the pattern *off, on, off, on* when read with four switches: `0101`.

How does this work? Each switch position has a **place value**, doubling as you move left:

```
position:   3    2    1    0
value:      8    4    2    1
5 = 0101:   0    1    0    1        → 4 + 1 = 5
6 = 0110:   0    1    1    0        → 4 + 2 = 6
```

This is just the way we write 365 as 3 hundreds, 6 tens and 5 ones, except that the places are worth 1, 2, 4, 8, 16, ... instead of 1, 10, 100, ...  (We call this **binary**, or base 2.)

The picture shows three rows of four bits: `5 = 0101`, `6 = 0110`, and `5 ^ 6 = 0011`. The last one is the result of combining the first two with **XOR**, explained below.

### The tools

Operators work on every bit position at once:

| Operator | Name | Rule for each bit position | Example |
|---|---|---|---|
| `&` | AND | 1 only if **both** are 1 | `5 & 6 = 0101 & 0110 = 0100 = 4` |
| `\|` | OR | 1 if **either** is 1 | `5 \| 6 = 0111 = 7` |
| `^` | XOR | 1 if the bits **differ** | `5 ^ 6 = 0011 = 3` |
| `~` | NOT | flips every bit | `~5 = ...11111010 = -6` |
| `<<` | shift left | moves bits left, filling with 0 | `5 << 1 = 1010 = 10` |
| `>>` | shift right | moves bits right | `5 >> 1 = 0010 = 2` |

Two facts about shifts: `x << k` is the same as `x × 2ᵏ` (each shift left doubles), and `x >> k` is `x // 2ᵏ` (each shift right halves, dropping the remainder).

### Reading and setting single bits

The caption says: *"Bit i of x is `(x >> i) & 1`."* Why? Shift x right by i places, so the bit you want lands in position 0, then `& 1` keeps only that last bit:

```python
def get_bit(x, i):
    return (x >> i) & 1

def set_bit(x, i):
    return x | (1 << i)          # force bit i to 1

def clear_bit(x, i):
    return x & ~(1 << i)         # force bit i to 0

def toggle_bit(x, i):
    return x ^ (1 << i)          # flip bit i

get_bit(5, 2)      # 1   (5 = 0101, bit 2 is the 4's place)
set_bit(5, 1)      # 7   (0101 → 0111)
clear_bit(5, 0)    # 4   (0101 → 0100)
toggle_bit(5, 3)   # 13  (0101 → 1101)
```

`1 << i` builds a **mask**: a number with only bit i set. A mask is a stencil: ANDing with it reads those bits, ORing with it sets them.

### XOR is special

XOR is the star of this lesson. Its rules:

```
0 ^ 0 = 0       1 ^ 1 = 0
0 ^ 1 = 1       1 ^ 0 = 1
```

From these come three properties that are the basis of most bit puzzles:

```
x ^ x = 0          a number XOR itself cancels to zero
x ^ 0 = x          XOR with zero changes nothing
a ^ b = b ^ a      order doesn't matter (commutative), and (a ^ b) ^ c = a ^ (b ^ c)
```

Put them together: XOR a whole list of numbers in any order, and **every number that appears twice disappears**, leaving the XOR of those that appear an odd number of times. That's the trick of the next steps.

### Why bother with bits in an interview?

- **Speed and memory:** a single integer can hold 32 or 64 yes/no flags
- **Tricks that avoid extra space:** finding the lone number in a list with no hash map
- **Subsets as numbers:** a set of up to 64 items fits in an integer (the "bitmask" from the subsets lesson), the basis of bitmask DP
- **Systems work:** flags, permissions, network masks and hardware registers are all bit patterns

### Reading the diagram

Three rows of bits: `5 = 0101`, `6 = 0110`, and `5 ^ 6 = 0011`. **Compare column by column:** in positions 0 and 1 the first two rows differ, so the XOR has 1s there; in positions 3 and 2 they are the same (0,0 and 1,1), so the XOR has 0s. Before the next step, work out `5 & 6` and `5 | 6` in the same way.

### What an interviewer will push on

*"How do you read the i-th bit of a number?"* "Shift right by i and AND with 1: `(x >> i) & 1`."

*"What properties of XOR matter for puzzles?"* "A number XOR itself is zero, XOR with zero changes nothing, and XOR is commutative and associative. So XORing a list cancels every value that appears twice, whatever the order."

> **New words**
> - **Bit:** a single binary digit, 0 or 1.
> - **Binary:** writing numbers in base 2.
> - **AND / OR / XOR / NOT:** the bitwise operators described in the table.
> - **Shift:** moving all bits left or right.
> - **Mask:** a number used to select, set or clear particular bits.
> - **Commutative / associative:** order and grouping don't change the result.

### Check yourself

**1. What is `6 ^ 3`?**
`0110 ^ 0011 = 0101 = 5`.

**2. What does `1 << 4` equal?**
16, since each shift left doubles.

## 2
### XOR the first number: 4

Here is the problem the next five steps solve. **The famous "Single Number":** *every number in a list appears twice, except one. Find the one that appears only once.* Our list is `[4, 1, 2, 1, 2]`: the answer is **4**.

### The obvious ways

- **A hash map or counter:** count each number, then find the one with count 1. O(n) time, **O(n) space**
- **Sort, then compare neighbours:** O(n log n) time
- **A set that adds and removes:** O(n) time, O(n) space

All work. The question: *can we do it in O(n) time and **O(1)** space?* XOR says yes.

### The idea: pairs cancel

Take the XOR of **all** the numbers, one at a time, keeping a running value. Because `x ^ x = 0`, each pair of equal numbers cancels itself out, and because order doesn't matter, it doesn't matter where in the list the pairs sit. What's left is the number that has no partner. The caption: *"Equal values cancel, and order doesn't matter."*

```python
def single_number(nums):
    running = 0
    for x in nums:
        running ^= x
    return running

single_number([4, 1, 2, 1, 2])     # 4
```

Four lines. No dictionary, no sort.

### Step 1: XOR in the first number

```
running = 0 ^ 4 = 4
```

```
0 = 0000
4 = 0100
 ─────────
     0100 = 4
```

XOR with zero changes nothing, so the running value is just the first number. The picture shows `i = 0` tinted active over the first element, and a small table titled *state* with `running xor = 4` and `bits = 0100`.

### What the running value means

At each moment, `running` is the XOR of all the numbers seen so far. Its **bits** tell the story: a bit is 1 if an **odd number** of the numbers seen so far had a 1 in that position, 0 if an even number. That's why pairs vanish: a pair contributes two 1s to a position, which is even, so the bit goes back to 0.

### The cost

```
time    O(n)      one pass
space   O(1)      one variable
```

### Trace table

```
 i │ x │ running before │ running after (bits)
───┼───┼────────────────┼─────────────────────
 0 │ 4 │ 0              │ 4  (0100)
```

### Reading the diagram

The array `4 1 2 1 2` has the pointer `i` at index 0, tinted active. Beside it, the state box reads `running xor = 4` and `bits = 0100`. **The running value is the first number.** Before the next step, work out `4 ^ 1` in binary: which bit positions differ?

### What an interviewer will push on

*"Find the single number among pairs, using constant space."* "XOR all the numbers together. Equal pairs cancel to zero, XOR is order-independent, and zero is the identity, so the result is the unpaired number. It's O(n) time and O(1) space."

*"What does the running XOR represent?"* "For each bit position, whether an odd number of the numbers seen so far had that bit set."

> **New words**
> - **Identity (zero for XOR):** a value that leaves another unchanged.
> - **Parity:** whether a count is odd or even.

### Check yourself

**1. After the first number, what is `running` and what are its bits?**
4, with bits `0100`.

**2. Why is the running XOR the same whatever order the numbers come in?**
XOR is commutative and associative, so reordering doesn't change the result.

## 3
### XOR the second number: 1

```
running = 4 ^ 1
```

In bits:

```
4 = 0100
1 = 0001
─────────
    0101 = 5
```

The caption: *"Equal values cancel, and order doesn't matter."* The picture shows `i = 1` (the number 1) active, and the state box with `running xor = 5` and `bits = 0101`.

### Reading the bits

`0101`: the bit for 4 (position 2) is set because there's one 4 so far, and the bit for 1 (position 0) is set because there's one 1. The two numbers don't overlap in bits, so XOR here acts like addition (4 + 1 = 5). That's a coincidence of these particular numbers: in general XOR and addition differ.

### XOR is addition without carrying

A neat way to think of XOR: **add the bits in each column, but throw away the carry.** `1 + 1 = 10` in binary: XOR gives 0 (the sum digit) and discards the carry 1. The carry is what AND gives (shifted left by one). Indeed:

```
a + b = (a ^ b) + ((a & b) << 1)
```

repeat until the carry is 0, and you've added two numbers using only bit operations. This is how hardware adders work, and a favourite interview puzzle: **add two integers without using `+`**.

```python
def add(a, b):
    mask = 0xFFFFFFFF
    while b:
        a, b = (a ^ b) & mask, ((a & b) << 1) & mask
    return a if a <= 0x7FFFFFFF else ~(a ^ mask)
```

(Python integers are unlimited, so this version masks to 32 bits to mimic fixed-width arithmetic and converts the result back to a signed value; in C or Java the masking isn't needed.)

### Trace table

```
 i │ x │ running before │ running after (bits)
───┼───┼────────────────┼─────────────────────
 0 │ 4 │ 0              │ 4  (0100)
 1 │ 1 │ 4 (0100)       │ 5  (0101)
```

### Reading the diagram

The pointer is on index 1, tinted active, and the state box reads `running xor = 5`, `bits = 0101`. **The 1 added a bit at position 0.** Predict the next number, 2 (`0010`): which bit does it add?

### What an interviewer will push on

*"Add two integers without using plus or minus."* "XOR gives the sum without carries, and AND shifted left by one gives the carries. Repeat with those two until the carry is zero. In a language with unlimited integers like Python, mask to a fixed width to handle negatives."

> **New words**
> - **Carry:** the digit passed to the next column when a column's sum overflows.

### Check yourself

**1. What is `4 ^ 1` in binary and decimal?**
`0100 ^ 0001 = 0101`, which is 5.

**2. Which operator gives the carries when adding two numbers in binary?**
AND, shifted left by one place.

## 4
### XOR the third number: 2

```
running = 5 ^ 2
```

```
5 = 0101
2 = 0010
─────────
    0111 = 7
```

The caption: *"Equal values cancel, and order doesn't matter."* The picture shows `i = 2` active and the state box reading `running xor = 7`, `bits = 0111`.

### Three bits are on

`0111` has bit 2 (from 4), bit 1 (from 2) and bit 0 (from 1) all set. Each number so far has contributed a distinct bit. The running XOR is now a **mixture** of three numbers and doesn't look like any of them: 7 is none of 4, 1 or 2. The information isn't lost; it's folded together. The next numbers will unfold it.

### Why does folding work?

Think of each bit position separately as a **parity counter** (odd or even). We have:

```
bit 2:  numbers with bit 2 set so far: just 4        → 1 (odd)  → bit is 1
bit 1:  numbers with bit 1 set so far: just 2        → 1 (odd)  → bit is 1
bit 0:  numbers with bit 0 set so far: just 1        → 1 (odd)  → bit is 1
```

When the second 1 arrives, bit 0's count becomes 2 (even) and the bit returns to 0. When the second 2 arrives, bit 1 returns to 0. Bit 2 only ever sees the lone 4, so it stays 1. The final value is `0100` = 4. A bit-by-bit view makes the cancellation concrete.

### Two missing numbers (a harder variant)

*"Two numbers appear once, all others twice. Find both."* XOR everything: pairs cancel, and you get `a ^ b` (the two singles XORed). Since `a ≠ b`, at least one bit in `a ^ b` is 1: that bit is a position where `a` and `b` **differ**. Use it to split the list into two groups (those with that bit set, those without), each containing one of the singles and complete pairs. XOR each group:

```python
def two_singles(nums):
    xor_all = 0
    for x in nums:
        xor_all ^= x
    low_bit = xor_all & -xor_all          # isolate one differing bit (explained in step 7)
    a = b = 0
    for x in nums:
        if x & low_bit:
            a ^= x
        else:
            b ^= x
    return a, b

two_singles([1, 2, 1, 3, 2, 5])           # (3, 5), in some order
```

A lovely extension, and a common follow-up.

### Trace table

```
 i │ x │ running before │ running after (bits)
───┼───┼────────────────┼─────────────────────
 0 │ 4 │ 0              │ 4  (0100)
 1 │ 1 │ 4 (0100)       │ 5  (0101)
 2 │ 2 │ 5 (0101)       │ 7  (0111)
```

### Reading the diagram

The pointer is on index 2 (the first 2), and the state reads `running xor = 7`, `bits = 0111`. **All three low bits are on.** Predict the next number, 1 (`0001`): it will switch one bit back off. Which one, and what will the running value become?

### What an interviewer will push on

*"Two numbers appear once and the rest twice. How do you find them?"* "XOR everything to get a ^ b. Pick any set bit of that result, since the two numbers differ there, and split the list by whether each number has that bit. Each group has one single and complete pairs, so XORing each group gives one of the singles."

> **New words**
> - **Parity counter:** a bit that records whether a count is odd or even.

### Check yourself

**1. What is `running` after the third number, and what are its bits?**
7, with bits `0111`.

**2. Why does the XOR of everything equal `a ^ b` in the two-singles problem?**
All the paired numbers cancel, leaving only the two singles XORed together.

## 5
### XOR the fourth number: the second 1

```
running = 7 ^ 1
```

```
7 = 0111
1 = 0001
─────────
    0110 = 6
```

The caption: *"Equal values cancel, and order doesn't matter."* The picture shows `i = 3` (the second 1) active and the state box reading `running xor = 6`, `bits = 0110`.

### The first cancellation

Bit 0 has turned back **off**: the two 1s have cancelled. The running value `0110` now contains the 4 (`0100`) and the 2 (`0010`) and no trace of 1. **The 1s are gone.** Equivalent: the running XOR is `4 ^ 2`, because `1 ^ 1 = 0` removed them even though a 2 sits between them in the list.

```
4 ^ 1 ^ 2 ^ 1  =  4 ^ 2 ^ (1 ^ 1)  =  4 ^ 2 ^ 0  =  6
```

This is where "order doesn't matter" is concretely used: the 2 sits between the two 1s, but they cancel anyway.

### What if a number appears three times?

A number appearing three times contributes 1 ^ 1 ^ 1 = 1: it **doesn't cancel**. XOR cancels pairs, so only an **even** number of copies vanish. For the problem *"every number appears three times except one that appears once"*, XOR alone fails, and a bit-counting method works: for each bit position, count how many numbers have it set, and take that count modulo 3. The remainder gives the single's bit.

```python
def single_number_ii(nums):
    result = 0
    for bit in range(32):
        count = sum((x >> bit) & 1 for x in nums)
        if count % 3:
            result |= 1 << bit
    # handle negative numbers in Python:
    return result - (1 << 32) if result >= 1 << 31 else result
```

Same spirit: view each bit position as an independent counter.

### The pattern: count mod k at each bit

| Problem | At each bit position, compute | The single's bit is |
|---|---|---|
| Others appear twice | count mod 2 (that's XOR) | 1 if odd |
| Others appear three times | count mod 3 | 1 if the remainder is non-zero |
| Others appear k times | count mod k | 1 if the remainder is non-zero |

### Trace table

```
 i │ x │ running before │ running after (bits)
───┼───┼────────────────┼─────────────────────
 1 │ 1 │ 4 (0100)       │ 5  (0101)
 2 │ 2 │ 5 (0101)       │ 7  (0111)
 3 │ 1 │ 7 (0111)       │ 6  (0110)    ← the 1s cancelled
```

### Reading the diagram

The pointer is on index 3 (the second 1), and the state reads `running xor = 6`, `bits = 0110`. **Bit 0 switched off.** Predict the last number, the second 2 (`0010`): which bit will it switch off?

### What an interviewer will push on

*"Every number appears three times except one that appears once."* "XOR can't cancel triples. I'd count, for each bit position, how many numbers have the bit set, take that count modulo 3, and set the bit in the answer if the remainder is non-zero. It's O(32·n) time and O(1) space."

> **New words**
> - **Modulo:** the remainder after division.

### Check yourself

**1. What is the running value after the second 1, and which bit turned off?**
6 (`0110`), and bit 0 turned off.

**2. Why doesn't XOR alone solve the "three times" version?**
Three equal numbers XOR to the number itself, so they don't cancel.

## 6
### XOR the fifth number: the second 2

```
running = 6 ^ 2
```

```
6 = 0110
2 = 0010
─────────
    0100 = 4
```

The caption: *"Equal values cancel, and order doesn't matter."* The picture shows `i = 4` (the last number) active and the state box reading `running xor = 4`, `bits = 0100`.

### The answer: 4

Every pair has cancelled, and the single remaining number is **4**, the answer. The loop ends and returns `running = 4`.

```
4 ^ 1 ^ 2 ^ 1 ^ 2
= 4 ^ (1 ^ 1) ^ (2 ^ 2)
= 4 ^ 0 ^ 0
= 4
```

### The full run

```
 i │ x │ running before │ running after (bits)
───┼───┼────────────────┼─────────────────────
 0 │ 4 │ 0              │ 4  (0100)
 1 │ 1 │ 4 (0100)       │ 5  (0101)
 2 │ 2 │ 5 (0101)       │ 7  (0111)
 3 │ 1 │ 7 (0111)       │ 6  (0110)
 4 │ 2 │ 6 (0110)       │ 4  (0100)
```

One pass, one variable, no extra memory.

### Missing number: the same trick, different question

*"An array holds n distinct numbers from 0 to n, with exactly one missing. Find it."* XOR all the array's values **and** all the numbers from 0 to n. Every number present appears twice (once in each group) and cancels. The missing number appears once.

```python
def missing_number(nums):
    result = len(nums)                  # start with n (the one index not covered below)
    for i, x in enumerate(nums):
        result ^= i ^ x
    return result

missing_number([3, 0, 1])      # 2
```

An alternative is the sum formula `n(n+1)/2 − sum(nums)`, which is as good in most languages (watch for overflow in fixed-width languages, where XOR is safe).

### Other cancellation tricks

| Problem | The XOR idea |
|---|---|
| Single Number | XOR everything |
| Missing Number | XOR indices and values |
| Swap two variables without a temporary | `a ^= b; b ^= a; a ^= b` |
| Detect if two numbers have opposite signs | `(a ^ b) < 0` |
| Find the bit where two numbers differ | `a ^ b` and look at its set bits |
| Hamming distance | popcount of `a ^ b` |

Hamming distance, the number of positions where two bit patterns differ, is `bin(a ^ b).count("1")`.

### Trace table

```
 i │ x │ running before │ running after (bits)
───┼───┼────────────────┼─────────────────────
 3 │ 1 │ 7 (0111)       │ 6  (0110)
 4 │ 2 │ 6 (0110)       │ 4  (0100)    ← the answer
```

### Reading the diagram

The pointer is on the last index, and the state box reads `running xor = 4`, `bits = 0100`. **Only the bit for the unpaired 4 remains.** Say which bit each of the two pairs removed, and in which order.

### What an interviewer will push on

*"Find the missing number in 0..n using XOR."* "XOR every index with every value, plus n. Each present number appears twice and cancels, leaving the missing one. It uses constant space and can't overflow."

*"How do you compute the Hamming distance of two integers?"* "XOR them, so differing positions become 1, then count the set bits of the result."

> **New words**
> - **Hamming distance:** the number of bit positions at which two numbers differ.
> - **Popcount:** the number of 1 bits in a number.

### Check yourself

**1. What does the loop return and why?**
4, since both pairs cancelled and only the unpaired 4 remains.

**2. How would you use XOR to find the missing number in `[3, 0, 1]`?**
XOR all the indices 0..3 and the values; the matching ones cancel, leaving 2.

## 7
### Three identities worth knowing

The last picture shows a small table titled *examples*:

```
x = 12                1100
x & (x-1)             1000
x & -x                0100
```

The caption: *"`x & (x−1)` clears the lowest set bit. `x & −x` isolates it. A set of up to 64 items fits in one integer."*

### Identity 1: `x & (x − 1)` clears the lowest set bit

Subtracting 1 from a number **flips the lowest 1 bit to 0 and turns every 0 below it into 1**. Then ANDing with the original wipes out exactly that lowest 1 (and the new ones below it cancel to 0).

```
x     = 12 = 1100
x - 1 = 11 = 1011
x & (x-1)  = 1000 = 8      ← the lowest set bit (the 4's place) is gone
```

Uses:

- **Count the 1 bits (popcount):** keep clearing the lowest set bit and count how many times until zero. It runs once per set bit, not once per bit position (**Brian Kernighan's algorithm**):

```python
def popcount(x):
    count = 0
    while x:
        x &= x - 1
        count += 1
    return count

popcount(12)     # 2
popcount(255)    # 8
```

- **Is x a power of two?** A power of two has exactly one set bit, so clearing it leaves 0: `x > 0 and x & (x - 1) == 0`

```python
def is_power_of_two(x):
    return x > 0 and (x & (x - 1)) == 0

is_power_of_two(16)    # True    (10000 & 01111 = 0)
is_power_of_two(12)    # False   (1100 & 1011 = 1000)
```

### Identity 2: `x & -x` isolates the lowest set bit

In two's complement (how computers store negative numbers), `-x` is the bitwise NOT of x, plus 1: it flips all bits above the lowest 1 and leaves the lowest 1 and the zeros below it unchanged. ANDing with x keeps only that lowest 1.

```
x   = 12 =  ...0001100
-x  = -12 = ...1110100
x & -x    =  ...0000100 = 4        ← only the lowest set bit
```

Uses: enumerate the set bits one at a time; build **Fenwick trees** (binary indexed trees), where `i & -i` steps through the tree; the two-singles problem in step 4.

```python
x = 0b101100
while x:
    low = x & -x                  # the lowest set bit as a number
    print(low)                    # 4, 8, 32
    x ^= low                      # remove it
```

### Identity 3: a set fits in an integer

If you have up to 64 items, number them 0 to 63. A **subset** is an integer in which bit i is 1 when item i is in the set. The set operations become single instructions:

| Set operation | Bit operation |
|---|---|
| Add item i | `s \| (1 << i)` |
| Remove item i | `s & ~(1 << i)` |
| Is i in the set? | `(s >> i) & 1` |
| Union | `a \| b` |
| Intersection | `a & b` |
| Difference | `a & ~b` |
| Is `a` a subset of `b`? | `a & b == a` |
| Size | `popcount(s)` |
| All items 0..n−1 | `(1 << n) - 1` |

**Enumerate all subsets of a set `s`** (the trick used in bitmask DP):

```python
sub = s
while sub:
    # process sub
    sub = (sub - 1) & s
# (and the empty subset, 0, separately)
```

This visits every non-empty subset of `s` in decreasing order, in time proportional to their number: the loop in the travelling-salesman and "partition into k groups" DPs.

### A bitmask DP in one picture

*"Visit every city exactly once at the least cost"* (travelling salesman, for ~20 cities): the state is `(set of visited cities, current city)`, and the set is a bitmask:

```python
# dp[mask][i] = least cost to visit exactly the cities in mask, ending at city i
# transitions: for each j not in mask:  dp[mask | (1 << j)][j] = min(..., dp[mask][i] + dist[i][j])
```

There are 2ⁿ × n states, far fewer than n! permutations: for n = 20, about 20 million rather than 2.4 × 10¹⁸. That's the payoff of using a bitmask as the DP state.

### Gotchas to remember

| Gotcha | Detail |
|---|---|
| **Python's `~x` is `−x − 1`** | `~5 = -6`. To flip within a width, XOR with a mask: `x ^ 0b1111` |
| **Python integers are unbounded** | Negative numbers have infinitely many leading 1s. Mask with `& 0xFFFFFFFF` to see 32-bit behaviour |
| **Right shift of negatives** | In Python, `>>` is arithmetic (keeps the sign); in Java, `>>>` is the unsigned shift |
| **Operator precedence** | `x & 1 == 0` parses as `x & (1 == 0)`. Always parenthesise: `(x & 1) == 0` |
| **Off-by-one in masks** | `(1 << n) - 1` has n ones; `1 << n` has a single 1 at position n |
| **Even or odd** | `x & 1` is the last bit: 1 for odd |

The precedence trap is the commonest cause of "my bit trick doesn't work": comparisons bind tighter than `&`, `|` and `^` in Python.

### The whole answer, in one minute

> "A number is a row of bits, and the bitwise operators work on all positions at once. XOR is the key one: a number XOR itself is zero, XOR with zero changes nothing, and it's order-independent. So XORing a whole list cancels every value that appears twice and leaves the unpaired one: the single number, in O(n) time and O(1) space. The same idea finds a missing number by XORing indices and values. Three identities come up often: `x & (x − 1)` clears the lowest set bit, which gives popcount and power-of-two tests, `x & −x` isolates the lowest set bit, and a set of up to 64 items fits in one integer, with union as OR, intersection as AND and membership as a shift and mask. That last one is the basis of bitmask DP. I'd watch for Python's unbounded integers and the operator precedence of `&` against `==`."

### Reading the diagram

The picture is a small table: `x = 12` as `1100`, `x & (x-1)` as `1000`, and `x & -x` as `0100`. **The first identity removed the lowest 1 (the 4), and the second kept only that 1.** Check both by hand with x = 20 (`10100`) and say what each expression gives.

### What an interviewer will push on

*"Count the set bits in an integer."* "Brian Kernighan's method: repeat `x &= x - 1`, which clears the lowest set bit, and count the iterations. It runs once per set bit."

*"Check whether a number is a power of two."* "It must be positive and have exactly one set bit, so `x > 0 and x & (x - 1) == 0`."

*"How would you represent a set of small integers compactly?"* "As a bitmask: bit i is set when i is in the set. Union is OR, intersection is AND, membership is a shift and AND, and the size is the popcount. For up to 64 items it's a single integer."

> **New words**
> - **Kernighan's algorithm:** counting set bits by repeatedly clearing the lowest one.
> - **Two's complement:** the usual way computers store negative integers.
> - **Fenwick tree (binary indexed tree):** a structure for prefix sums and updates in O(log n), navigated with `i & -i`.
> - **Bitmask DP:** DP whose state includes a subset stored as a bitmask.
> - **Lowest set bit:** the rightmost 1 in a number's binary form.

### Check yourself

**1. What are `20 & (20 - 1)` and `20 & -20`?**
`10100 & 10011 = 10000 = 16`, and `20 & -20 = 00100 = 4`.

**2. Why does `x & (x - 1) == 0` test for a power of two (for positive x)?**
A power of two has a single set bit, and clearing the lowest set bit leaves nothing.

**3. What is the operator-precedence trap in Python?**
Comparisons bind tighter than `&`, so `x & 1 == 0` means `x & (1 == 0)`. Write `(x & 1) == 0`.
