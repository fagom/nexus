---
title: In or out
level: intermediate
minutes: 11
summary: "Packing a bag for the weekend. Every item is either in or out. Three lines (choose, go on, take back) are enough to try every possibility, and the art lies in not trying most of them."
outcomes:
  - Write the template choose, go on, take back
  - List subsets and combinations without duplicates
  - Prune branches early
  - Estimate how large the search gets
key_points:
  - Choose, go on, take back. After the return, everything has to be as before.
  - A start index prevents the same selection in a different order.
  - Save a copy, not the list itself.
  - Sort, then skip equal ones on the same level.
  - 2ⁿ grows fast. About 20 elements work, 40 don't.
references:
  - {kind: paper, title: "Algorithms, chapter 2: Backtracking", url: "https://jeffe.cs.illinois.edu/teaching/algorithms/book/02-backtracking.pdf", source: Jeff Erickson, minutes: 45, why: "From n queens to subset sum, with excellent drawings of the search trees."}
  - {kind: course, title: "Complete Search with Recursion", url: "https://usaco.guide/bronze/complete-rec", source: USACO Guide, minutes: 25, why: "Subsets, permutations and queens to practise."}
  - {kind: docs, title: "Python: itertools", url: "https://docs.python.org/3/library/itertools.html", source: Python, minutes: 6, why: "`combinations` does the simple cases for you. And it's a good opponent for testing."}
interview:
  - q: Combination Sum. How do you avoid finding 2,2,3 and 2,3,2?
    level: intermediate
    a: "With a start index. In each call I only choose from the current position onwards, never backwards. So each selection is only created in one order. If an element may be used several times, I go on with the same index i, otherwise with i plus 1. And if the input has duplicates, I sort and skip an element that's the same as the previous one on the same level."
  - q: What does listing all the subsets cost?
    level: intermediate
    a: "There are 2 to the n of them, and copying one costs up to n, so O(n times 2 to the n). It can't be faster because the output is that large. The memory without the output is O(n) for the current selection and the recursion. With 20 elements that's a million, no problem. With 40, a trillion, so then I need another idea, such as meet in the middle or dynamic programming."
---
A weekend in Hampi. On the bed are a book (1), a camera (2) and a jacket (3). For each one: **in or out**. How many different bags are there?

2 × 2 × 2 = **8**. With 10 things 1,024, with 20 about a million.

And how do you list them all without forgetting any? The way you'd do it by hand: put something in. Try everything you can do with it. **Take it out again.** Then the next.

:::slides
title: All bags with 1, 2, 3
frames:
  - {title: "Empty", step: 2, text: "Also a bag. Write it down."}
  - {title: "1 in", step: 3, text: "Write it down, and go on with what comes **after** 1."}
  - {title: "2 in as well", step: 4, text: "Write it down."}
  - {title: "3 in as well", step: 5, text: "Write it down. Nothing comes after it. So back."}
  - {title: "3 out, 2 out, 3 in", step: 6, text: "1 is still inside. That's the taking back."}
  - {title: "1 out, now 2", step: 7, text: "Bags without the 1."}
  - {title: "8 bags", step: 10, text: "Each exactly once."}
:::

```python
def subsets(items):
    out, bag = [], []
    def go(start):
        out.append(bag[:])                    # a copy!
        for i in range(start, len(items)):
            bag.append(items[i])              # choose
            go(i + 1)                         # go on
            bag.pop()                         # take back
    go(0)
    return out
```

This is **backtracking**. Depth-first search through a tree of decisions that nobody ever writes down.

## Three places, three mistakes

:::compare
title: What happens if …
tabs:
  - label: … the copy's missing
    text: |
      `out.append(bag)` always stores **the same** list. At the end it's empty, and you have eight empty bags.

      A classic. `bag[:]` or `list(bag)`.
  - label: … the start index is missing
    text: |
      With `range(len(items))`, you find [1, 2] **and** [2, 1], and [1, 1] too. Never look backwards.
  - label: … the pop is missing
    text: |
      What you packed for the first bag is still inside in the second. The rule: **after returning, everything has to be exactly as before.**
:::

:::quiz
questions:
  - q: "Each item may be packed as often as you like (combination sum with coins). What do you change?"
    options: ["Leave out the start index", "Two loops", "`go(i)` instead of `go(i + 1)`", "Leave out pop"]
    answer: 3
    why: "You may take the same one again but not go back to earlier ones. A single character."
  - q: "How deep does the recursion get with n items?"
    options: ["2ⁿ", "n", "log n", "n²"]
    answer: 2
    why: "Each level packs one more. So the call stack is harmless. The *time* is the problem, not the memory."
:::

## Not trying everything

Sum 7 from `[2, 3, 6, 7]`, each as often as you like. If the bag holds 6 and you need 7: a further 2 is already too much, and with sorted numbers **every one after it too**. So stop here at once.

```python
def combination_sum(nums, target):
    nums = sorted(nums)
    out, bag = [], []
    def go(start, rest):
        if rest == 0:
            out.append(bag[:])
            return
        for i in range(start, len(nums)):
            if nums[i] > rest:
                break                         # everything after it is even larger
            bag.append(nums[i])
            go(i, rest - nums[i])
            bag.pop()
    go(0, target)
    return out
```

:::note
kind: insight
title: Pruning is everything
text: "The template's always the same. Whether your solution takes a second or a day is decided by how early you notice that a branch has no future. Check **before** you go in, not at the end."
:::

## Duplicates in the input

`[1, 2, 2]`. The two 2s look the same. Then [1, 2] comes out twice.

Sort, and on the **same level** use each value only once:

```python
def subsets_unique(items):
    items = sorted(items)
    out, bag = [], []
    def go(start):
        out.append(bag[:])
        for i in range(start, len(items)):
            if i > start and items[i] == items[i - 1]:
                continue                      # tried this value here already
            bag.append(items[i])
            go(i + 1)
            bag.pop()
    go(0)
    return out
```

:::slides
title: "Why i > start and not i > 0?"
frames:
  - title: "[2, 2] is allowed"
    text: "In the bag there's the first 2. On the next level, start is at the second 2. It's the **first choice** on this level, so allowed."
    viz:
      - {type: array, values: [1, 2, 2], pointers: {start: 2}, tones: {1: found, 2: active}}
  - title: "The second 2 instead of the first isn't"
    text: "On the same level, the first 2 has already been tried. The second would give the same bags again."
    viz:
      - {type: array, values: [1, 2, 2], pointers: {start: 1, i: 2}, tones: {1: dim, 2: bad}}
:::

You know this rule from "Hold one, search for two".

## Cutting

The same idea sometimes looks different. "Divide `aab` so that each piece is a palindrome." The choice here is: **where do I cut next?**

:::order
prompt: "How do you fit a new task into the template?"
items:
  - "What's one decision? (take a thing, set a cut, place a number)"
  - "What are the options for this decision?"
  - "When is it finished, and what do I write down?"
  - "How do I see early that it has no future?"
  - "What do I have to undo afterwards?"
why: "Once these five answers are there, the code is only filling in. The fourth decides the speed."
:::

:::sort
prompt: Is trying out feasible?
buckets: [Feasible, Other idea needed]
items:
  - {text: "All subsets of 15 elements", into: Feasible, why: "32,768."}
  - {text: "Is there a subset of 40 numbers with sum X?", into: Other idea needed, why: "A trillion. Halve it: 2 × a million, then match (meet in the middle)."}
  - {text: "**How many** subsets of 200 small numbers have sum 1,000?", into: Other idea needed, why: "Only a count is wanted, not a list. That's dynamic programming."}
  - {text: "All ways to divide a 12-letter word into palindromes", into: Feasible, why: "At most 2¹¹ = 2,048 cuts."}
:::

:::video
youtube_id: REOH22Xwdkk
title: "Subsets - Backtracking - Leetcode 78"
channel: NeetCode
minutes: 8
why: "Draws the tree of decisions in/out. A somewhat different template, the same result."
:::

:::think
prompt: |
  Write the text-cutting: all ways to divide `"aab"` into palindromes (`a|a|b` and `aa|b`). Then the question: for a string of 1,000 letters only the **smallest number** of cuts is wanted. Why's your solution no good then?
answer: |
  ```python
  def partitions(s):
      out, parts = [], []
      def go(start):
          if start == len(s):
              out.append(parts[:])
              return
          for end in range(start + 1, len(s) + 1):
              piece = s[start:end]
              if piece == piece[::-1]:          # prune: only palindromes
                  parts.append(piece)
                  go(end)
                  parts.pop()
      go(0)
      return out
  ```

  With 1,000 times the same letter, there are 2⁹⁹⁹ divisions. Listing them all is impossible.

  But now you notice: what `go(start)` can do depends **only on `start`**, not on how you got there. And there are only 1,000 different `start`. If the question is only "how many cuts at least from here", you can remember the answer per `start`.

  That's the transition to **dynamic programming**: backtracking + "the same question comes again" + "I only need a number and not the list".

  As soon as *all* solutions are to be listed, though, nothing helps against the size of the output.
:::
