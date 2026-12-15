## Real costs and memory

`O(nm)` time and space: two files of 100,000 lines would need ten billion cells. Keeping two rows saves memory; practical diff algorithms exploit similarity to do far less work.

## Where it is used

Version control diffs, spell correction, fuzzy matching and genome alignment.

## A worked example

```python
def edit_distance(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            if ca == cb:
                cur.append(prev[j - 1])
            else:
                cur.append(1 + min(prev[j - 1],   # replace
                                   prev[j],       # delete
                                   cur[j - 1]))   # insert
        prev = cur
    return prev[-1]
```

`dp[i][j]` is the answer for the first i characters of one string and the first j of the other. Each cell looks only at three neighbours, so two rows are enough and memory is O(n).

Longest common subsequence uses the same frame. On a match, take the diagonal plus one; otherwise take the larger of the cell above and the cell to the left. For `abcde` and `ace` the result is 3.

## The pattern

Ask what happens to the last characters. They match, or one of them is left over, or both are changed. Each option leaves a smaller pair of prefixes.

- **Wildcard matching:** `*` either matches nothing (move in the pattern) or one more character (move in the text).
- **Interleaving strings:** the next character of the result comes from one source or the other.
- **Distinct subsequences:** use this character or skip it, and add the counts.

## Common mistakes

- Creating the table with `[[0] * n] * m`, which repeats one row object m times.
- Mixing up indexes of the table, which is one larger than the strings.
- Forgetting to initialise the first row and column.
- Adding the edit cost on a match.
- Reducing to one row and losing the diagonal value before using it.

## What interviewers probe

Draw a small table and fill two cells aloud. State O(m × n) time, then offer the space saving, and say that reconstructing the alignment needs the full table or a divide-and-conquer method such as Hirschberg's. Connect it to real tools: `diff` compares lines with a longest-common-subsequence idea, spell checkers rank suggestions by edit distance and biologists align DNA with weighted costs.

For long inputs, say that if only small distances matter you can fill a band of width 2k around the diagonal, in O(k × n).

## Check yourself

**How are longest common subsequence and edit distance related?** With only insertions and deletions allowed, the distance is m + n − 2 × LCS.

**How does longest common substring differ?** It must be contiguous, so a mismatch resets the cell to 0 and the answer is the maximum anywhere in the table.

**What is the first row for longest common subsequence?** All zeroes, since nothing is shared with an empty string.

## Practice problems

1. **Longest common subsequence.** Match takes the diagonal plus one.
2. **Delete operation for two strings.** m + n − 2 × LCS.
3. **Edit distance.** Three operations.
4. **Distinct subsequences.** Count the ways one string appears inside another: add the diagonal when the letters match, and always carry the cell above.
5. **Interleaving string.** A boolean table over how much of each source has been used.
6. **Regular expression matching** with `.` and `*`. A star means zero of the previous token, or one more if it matches.
7. **Shortest common supersequence.** Build the LCS table and walk back, emitting shared letters once.

Label the table's rows and columns with the two strings, including an empty prefix, and fill the first row and column from the meaning of the state. Then one general cell, explained in words, gives the recurrence.

Test one empty string, identical strings and strings with nothing in common; the answers are obvious and catch initialisation errors. Give O(m × n) time, say whether two rows suffice, and if the question wants the actual edits, explain that you keep the table and trace back from the corner.

## Before you move on

Fill the table for `cat` and `cut`: the answer is 1, and the path to it shows one replacement.
