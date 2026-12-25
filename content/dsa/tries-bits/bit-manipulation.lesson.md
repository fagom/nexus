---
title: Light switches
level: intermediate
minutes: 11
summary: "A number is a row of switches. With four small tricks you find the lonely one among pairs, store sets in a single number, and flip through all subsets."
outcomes:
  - Read, set, clear and toggle single bits
  - Use XOR to make pairs disappear
  - Store a set as a number
  - Recognise when bits help, and when they only confuse
key_points:
  - "x ^ x is 0, and x ^ 0 is x. Pairs disappear, regardless of the order."
  - "x & (x − 1) deletes the lowest 1. x & −x isolates it."
  - A number with n bits is a subset of n things.
  - Watch out for the sign and the width in Java and Go. Python has neither.
references:
  - {kind: article, title: "Bit Twiddling Hacks", url: "https://graphics.stanford.edu/~seander/bithacks.html", source: Sean Eron Anderson, minutes: 30, why: "The legendary collection. For browsing and being amazed."}
  - {kind: article, title: "Bit manipulation", url: "https://cp-algorithms.com/algebra/bit-manipulation.html", source: CP-Algorithms, minutes: 15, why: "All basic operations, tidily explained."}
  - {kind: docs, title: "VisuAlgo: Bitmask", url: "https://visualgo.net/en/bitmask", source: VisuAlgo, minutes: 10, why: "Flip switches yourself, and see the number beside it."}
  - {kind: course, title: "Intro to Bitwise Operators", url: "https://usaco.guide/silver/intro-bitwise", source: USACO Guide, minutes: 20, why: "Exercises, including on subsets."}
interview:
  - q: Every number occurs twice, only one occurs once. O(1) memory?
    level: beginner
    a: "XOR over all. Equal numbers cancel each other out, and the order doesn't matter, so the lonely one is left. If two are lonely, the XOR of both is left. In it I take any set bit, there the two differ, and divide all numbers by this bit into two groups. In each group there's then one lonely one. If the others occur three times, I count for each bit position how many have it, modulo 3."
  - q: When do you use bitmasks in real code?
    level: intermediate
    a: "For flags and permissions, such as with Unix files, for bloom filters and bitmap indexes, and in network code for subnet masks. In algorithms for subsets of up to about 20 elements, as an index into a DP table. Otherwise I avoid it. x times 2 is more readable than a shift, and the compiler makes the same of it. If I use a trick, I give it a name with a function."
---
An old house in Kolkata, with a row of light switches by the door. Each is up (1) or down (0). A number in a computer is just that: `13` is `1101`, 8 + 4 + 1.

You can handle the row as a **number**, or as **switches**. This lesson is about the second.

:::slides
title: The four operations
frames:
  - title: "AND (&): both"
    text: "1 only where both are 1. With this you **read out** and **clear**."
    viz:
      - {type: table, rows: ["12", "10", "12 & 10"], cols: ["8", "4", "2", "1"], cells: [[1, 1, 0, 0], [1, 0, 1, 0], [1, 0, 0, 0]], tones: {"2,0": found}}
  - title: "OR (|): at least one"
    text: "With this you **set** switches."
    viz:
      - {type: table, rows: ["12", "10", "12 | 10"], cols: ["8", "4", "2", "1"], cells: [[1, 1, 0, 0], [1, 0, 1, 0], [1, 1, 1, 0]], tones: {"2,0": found, "2,1": found, "2,2": found}}
  - title: "XOR (^): exactly one"
    text: "1 where they **differ**. With this you **toggle**."
    viz:
      - {type: table, rows: ["12", "10", "12 ^ 10"], cols: ["8", "4", "2", "1"], cells: [[1, 1, 0, 0], [1, 0, 1, 0], [0, 1, 1, 0]], tones: {"2,1": found, "2,2": found}}
  - title: "Shift (<<, >>)"
    text: "Everything one to the left doubles, one to the right halves. `1 << 3` is a row in which only switch 3 is on."
    viz:
      - {type: table, rows: ["3", "3 << 2"], cols: ["8", "4", "2", "1"], cells: [[0, 0, 1, 1], [1, 1, 0, 0]], tones: {"1,0": found, "1,1": found}}
:::

| I want to … | Expression |
|---|---|
| read switch i | `x >> i & 1` |
| set it | `x \| 1 << i` |
| clear it | `x & ~(1 << i)` |
| toggle it | `x ^ 1 << i` |

## The lonely one

`[4, 1, 2, 1, 2]`. Each number occurs twice, only one alone. A set would find it. It can be done **without memory** too.

XOR has a wonderful property: **the same twice cancels itself out.** Flip a switch twice, and it's as before. And the order doesn't matter.

:::slides
title: XOR over everything
frames:
  - {title: "4", step: 2, text: "0 ^ 4 = 4"}
  - {title: "1", step: 3, text: "5"}
  - {title: "2", step: 4, text: "7"}
  - {title: "1 again", step: 5, text: "The 1 goes out: 6"}
  - {title: "2 again", step: 6, text: "The 2 goes out. The **4** is left."}
:::

```python
from functools import reduce
from operator import xor

def single(nums):
    return reduce(xor, nums)
```

:::quiz
questions:
  - q: "From 0 to n, one number is missing: [3, 0, 1]. How does XOR find it?"
    options: ["Not at all", "Sort first", "Subtract 1", "XOR over all numbers **and** over 0 to n. Everything occurs twice, except the missing one"]
    answer: 4
    why: "3^0^1 ^ 0^1^2^3 = 2. The sum does it too: n(n+1)/2 − sum. In Java the sum may overflow, XOR never can."
  - q: "Everyone occurs **three** times, one alone. Does XOR over all help?"
    options: ["No: a ^ a ^ a = a, three times isn't cancelled out. Count each bit position, and take modulo 3", "Yes", "Yes, if sorted", "Only with small numbers"]
    answer: 1
    why: "At each switch: how many numbers have it on? If it isn't a multiple of 3, the lonely one has it."
:::

## Two tricks with minus 1

What happens to `12 = 1100` when you subtract 1? `11 = 1011`. The lowest 1 becomes 0, and everything below it becomes 1.

:::slides
title: Lowest switch
frames:
  - {title: "x & (x − 1) deletes it", step: 7, text: "1100 & 1011 = 1000. And `x & −x` keeps **only** it: 0100."}
  - title: "Counting ones"
    text: "Delete until nothing's left. As many rounds as there are ones, not 32."
    viz:
      - {type: table, rows: ["12", "12 & 11", "8 & 7"], cols: ["8", "4", "2", "1"], cells: [[1, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 0]], tones: {"0,1": active, "1,0": active}}
:::

And a power of two has exactly **one** 1. So: `x > 0 and x & (x - 1) == 0`.

(In real code: `x.bit_count()` in Python, `Integer.bitCount` in Java, `bits.OnesCount` in Go. The processor has an instruction for this.)

## A set in a number

Three things: book, camera, jacket. Switch 0, 1, 2. Then `5 = 101` is the bag with book and jacket.

:::compare
title: Working with sets
tabs:
  - label: Operations
    text: |
      - together: `a | b`
      - in both: `a & b`
      - in a but not in b: `a & ~b`
      - is a completely in b? `a & b == a`

      Each is **one** instruction, for up to 64 elements.
  - label: All subsets
    text: |
      Just count from 0 to 2ⁿ − 1!

      ```python
      def all_subsets(items):
          n = len(items)
          return [[items[i] for i in range(n) if mask >> i & 1]
                  for mask in range(1 << n)]
      ```
      The same as backtracking, without recursion.
  - label: As an index
    text: |
      A set is a number, so it can be a **place in an array**. `dp[mask]`: the best for exactly these visited places. That's how the round trip through 15 cities works.
  - label: Permissions
    text: |
      Read 4, write 2, execute 1. `chmod 6` = 110 = read and write.
:::

:::sort
prompt: Are bits a good idea here?
buckets: [Good, Better not]
items:
  - {text: "Which of 20 cities have been visited, as a key in a table", into: Good, why: "One number instead of a set. Small, fast, usable as an index."}
  - {text: "`x << 1` instead of `x * 2`, because it's faster", into: Better not, why: "Any compiler does that itself. You only make it harder to read."}
  - {text: "Has this user seen notification number 1 to 1,000,000? For a million users", into: Good, why: "One bit each. Compressed bitmaps (Roaring) are made for this."}
  - {text: "Swap two variables with XOR", into: Better not, why: "A party trick. `a, b = b, a`. And if both are the same place in memory, the trick makes 0 of it."}
:::

:::note
kind: warning
title: Width and sign
text: "In Python numbers have any length, and `~5` is −6. In Java, an `int` has 32 bits, and `1 << 31` is negative. `>>` in Java takes the sign along, `>>>` doesn't. And in Go, `^` is also the \"not\". If a solution from Java returns nonsense in Python, usually an `& 0xFFFFFFFF` is missing."
:::

:::order
prompt: "Precedence is a trap. In which order does Python evaluate `x >> i & 1 == 1`?"
items:
  - "`x >> i` (shift)"
  - "`(x >> i) & 1` (and)"
  - "`… == 1` (compare)"
why: "In Python this is right, because & binds more tightly than ==. In Java and C it's **the other way round**: there `1 == 1` would be calculated first. So always put brackets, then nobody has to know."
:::

:::video
youtube_id: qMPX1AOa83k
title: "Single Number - Leetcode 136 - Python"
channel: NeetCode
minutes: 7
why: "Shows the XOR trick bit by bit."
:::

:::think
prompt: |
  Among pairs there are now **two** lonely ones: `[1, 2, 1, 3, 2, 5]` → 3 and 5. XOR over everything gives 3 ^ 5 = 6 = `110`. How do you get the two numbers out of the 6, still in O(1) memory?
answer: |
  In the 6 there's a 1 wherever 3 (`011`) and 5 (`101`) **differ**. Take any of these places, the lowest for example: `6 & −6 = 2` (`010`).

  At this place, one of the two has a 1, the other a 0. So divide **all** numbers by this switch into two groups:

  - switch 1 on: 2, 3, 2 → XOR = **3**
  - switch 1 off: 1, 1, 5 → XOR = **5**

  Equal numbers always end up in the same group, so they still cancel each other out. And the two lonely ones are separated. Two problems with one lonely one each, and you can do that.

  ```python
  def two_singles(nums):
      both = reduce(xor, nums)
      low = both & -both
      a = reduce(xor, (x for x in nums if x & low))
      return a, both ^ a
  ```

  The last line saves the second pass: if I know one, the other is `both ^ a`.

  The way of thinking is worth more than the trick: **divide the problem so that each part is one that you can already solve.** That runs through this whole course.
:::
