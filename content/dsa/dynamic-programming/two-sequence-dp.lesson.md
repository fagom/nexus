---
title: From horse to ros
level: advanced
minutes: 12
summary: "How many keystrokes turn one word into another? A table with one word at the side and the other at the top. Spelling checkers, diffs and DNA comparison are all in this one picture."
outcomes:
  - Build a table over two strings and read it
  - Explain each of the three directions
  - Reconstruct the changes themselves
  - Bring the memory down to one row
key_points:
  - "dp[i][j] is about the first i letters of one and the first j of the other."
  - Look at the last letters. Equal means diagonal for free.
  - Row 0 and column 0 stand for the empty word.
  - Each cell only looks up, left and diagonally. So one row is enough.
references:
  - {kind: article, title: "Levenshtein distance", url: "https://en.wikipedia.org/wiki/Levenshtein_distance", source: Wikipedia, minutes: 12, why: "With filled-in tables and faster variants."}
  - {kind: article, title: "The Myers diff algorithm", url: "https://blog.jcoglan.com/2017/02/12/the-myers-diff-algorithm-part-1/", source: James Coglan, minutes: 20, why: "How git diff solves the same task faster, as a path through a grid."}
  - {kind: article, title: "How to Write a Spelling Corrector", url: "https://norvig.com/spell-correct.html", source: Peter Norvig, minutes: 20, why: "A corrector in 36 lines, which goes round the table altogether."}
  - {kind: course, title: "Paths on Grids", url: "https://usaco.guide/gold/paths-grids", source: USACO Guide, minutes: 25, why: "Exercises on tables of this kind."}
interview:
  - q: Edit distance. Explain the three options.
    level: advanced
    a: "The state is the first i letters of a and the first j of b. If the last letters are the same, they cost nothing, and I take the diagonal. Otherwise 1 plus the minimum of three. From above, delete the last letter of a. From the left, insert the last letter of b. Diagonal, replace one by the other. Row 0 and column 0 are the lengths, since from an empty word I have to insert everything. O(n times m) time, and with only one row O(min(n, m)) memory."
  - q: How does a diff between two files work?
    level: advanced
    a: "The lines are the letters. I look for the longest common subsequence, everything that isn't in it is a deletion or an insertion. The full table would be a billion cells for 30,000 lines each. But files are usually nearly the same. The Myers algorithm therefore searches along the diagonal and costs about n times d, with d as the number of differences. That's what Git uses by default."
---
You type **horse** and mean **ros**. Allowed: insert a letter, delete one, replace one. How few changes are enough?

Trying it out branches in three at every place. So again: **look at the end of both words.**

Say you've got two shortened words, the first *i* letters of `horse` and the first *j* letters of `ros`.

- **Last letters the same?** Leave them. The rest costs what the rest costs.
- **Different?** Then the last thing was one of three:

:::compare
title: Where does the value come from?
tabs:
  - label: Diagonal
    text: |
      **Replace.** `dp[i−1][j−1] + 1`

      Turn the last letter of one into the last of the other. Then both are done.

      If they're the same: `dp[i−1][j−1]`, for free.
  - label: From above
    text: |
      **Delete.** `dp[i−1][j] + 1`

      Remove the last letter of the first word.
  - label: From the left
    text: |
      **Insert.** `dp[i][j−1] + 1`

      Append the last letter of the second.
:::

:::slides
title: horse → ros
frames:
  - {title: "The edges", step: 1, text: "From the empty word to `ros`: insert 3. From `horse` to the empty one: delete 5."}
  - {title: "ho → ro", step: 3, text: "The o is the same. So as much as h → r: 1."}
  - {title: "hor → r", step: 5, text: "r is the same as r. As much as ho → empty: 2."}
  - {title: "hors → ros", step: 7, text: "s same as s. 2."}
  - {title: "horse → ros", step: 8, text: "e isn't s. The cheapest: delete the e. 2 + 1 = 3."}
  - {title: "Bottom right: 3", step: 9, text: "h → r, delete r, delete e."}
:::

```python
def edit_distance(a, b):
    dp = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        dp[i][0] = i
    for j in range(len(b) + 1):
        dp[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            if a[i - 1] == b[j - 1]:
                dp[i][j] = dp[i - 1][j - 1]
            else:
                dp[i][j] = 1 + min(dp[i - 1][j - 1], dp[i - 1][j], dp[i][j - 1])
    return dp[-1][-1]
```

:::note
kind: warning
title: One off
text: "`dp[i]` means \"the first i letters\", so the last of them is `a[i - 1]`. The extra row and column for the empty word cause the shift. Whoever gets confused should write the letters next to the table on paper."
:::

## The same table, other questions

:::cards
title: What does the transition look like?
items:
  - {front: "Longest common subsequence: ABCDE and ACE → 3", back: "Equal: diagonal **+ 1**. Otherwise the larger of above and left."}
  - {front: "Longest common **connected** piece", back: "Equal: diagonal + 1. Otherwise **0**, since it breaks off. The answer's the largest in the entire table."}
  - {front: "How many ways from top left to bottom right, only right and down?", back: "above + left. No strings at all, but the same table."}
  - {front: "Does a pattern with ? and * match a text?", back: "`*` matches nothing (from above) or one more letter (from the left)."}
:::

:::quiz
questions:
  - q: "Subsequence or substring? Is ACE contained in ABCDE?"
    options: ["As a substring", "Neither", "As a subsequence: same order, but with gaps", "As both"]
    answer: 3
    why: "Always clarify this. The transition for \"different\" is fundamentally different: take over or start again at 0."
  - q: "Two texts with 100,000 characters each. What's the problem with the table?"
    options: ["None", "10 billion cells, both time and memory", "Only the time", "The recursion"]
    answer: 2
    why: "With one row you solve the memory. For the time, you need something that uses the fact that the texts are similar."
:::

## One row is enough

Every cell only looks at the row above and at its left neighbour. So keep only **one row** and overwrite it. You have to remember the diagonal separately, because it's just been overwritten:

```python
def edit_distance_row(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        diag, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            diag, row[j] = row[j], diag if x == y else 1 + min(diag, row[j], row[j - 1])
    return row[-1]
```

Two texts with 10,000 characters: 10,000 numbers instead of 100 million.

## What was changed?

A diff shows not "3 changes" but **which ones**. So walk back from the bottom right: at each cell ask where its value came from.

:::order
prompt: "Reconstruct the changes."
items:
  - "Begin bottom right"
  - "Letters the same? Diagonally up, nothing written down"
  - "Otherwise: which of the three neighbours is smaller by exactly 1?"
  - "Write down the matching change, go there"
  - "Finished at the top left, reverse the list"
why: "For this you need the whole table, or you use a trick by Hirschberg that recalculates halves, and manages with one row. The same as for the houses: the number needs little, the way there needs all of it."
:::

## In real life

:::sort
prompt: What do you compare?
buckets: [Letters, Lines, Something else]
items:
  - {text: "Did you mean 'restaurant'?", into: Letters, why: "But not against the whole dictionary. First narrow it down to candidates, then calculate exactly."}
  - {text: "git diff", into: Lines, why: "Longest common subsequence of lines, with Myers' method."}
  - {text: "How similar are two DNA sequences?", into: Something else, why: "Bases, with different costs for different exchanges. Needleman-Wunsch, exactly this table."}
  - {text: "Error rate of speech recognition", into: Something else, why: "Whole words. Changes divided by the number of words."}
:::

:::video
youtube_id: XYi2-LPrwm4
title: "Edit Distance - Dynamic Programming - Leetcode 72 - Python"
channel: NeetCode
minutes: 21
why: "Fills the table from the bottom right. The other way round from ours, with the same result. Good for checking that you've understood it."
:::

:::think
prompt: |
  A search box: "restaraunt" → "restaurant". The dictionary has 500,000 words, and the answer has to come in 20 ms. Calculating the distance to all of them would be 500,000 × 100 cells = 50 million, per keystroke. How do you get it smaller?
answer: |
  Three levels, from cheap to expensive:

  **1. Throw out what can't be.** Only up to 2 errors are of interest. Words whose length differs by more than 2 are out. That's already a large part.

  **2. Only candidates.** Turn it round: which strings can arise from "restaraunt" with one change? Around 10 × 54 = 540. Look up each in a set. That's Norvig's method. For two changes it's over 100,000, too many. Trick (*SymSpell*): only **delete**, both in the input and beforehand in the dictionary. Then two deletions are at most 55 variants, and look-ups are enough.

  Or pieces of 3 letters (res, est, sta …): words that share many of them are candidates. That's how `pg_trgm` in Postgres does it.

  **3. Calculate exactly**, only for the 50 to 200 that are left. And with a limit: along the diagonal, only a strip of width 5 is of interest if more than 2 errors are out of the question. That's 50 instead of 100 cells.

  **And then sort**, not only by distance: *how often* is the word searched for? And adjacent keys or swapped letters ("au" / "ua") cost less than arbitrary mistakes. With pure Levenshtein, a swap costs 2.

  The dynamic programming is still in it, but only as the last, most accurate judge.
:::
