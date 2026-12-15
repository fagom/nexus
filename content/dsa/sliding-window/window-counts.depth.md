## Real costs and memory

A counter of what is still needed makes each step constant. Memory is the size of the alphabet or of the distinct keys in the window. With Unicode, a map replaces the small array.

## Where it is used

Text search, intrusion detection over recent events and checking that all required items appear within a period.

## A worked example

Find where any anagram of `p` starts inside `s`:

```python
from collections import Counter

def anagrams(s, p):
    need, have, out = Counter(p), Counter(), []
    for i, ch in enumerate(s):
        have[ch] += 1
        if i >= len(p):
            old = s[i - len(p)]
            have[old] -= 1
            if not have[old]:
                del have[old]
        if have == need:
            out.append(i - len(p) + 1)
    return out
```

For `s = "cbaebabacd"` and `p = "abc"`, the windows starting at 0 (`cba`) and 6 (`bac`) match. Comparing two counters costs at most the size of the alphabet, so the total is O(26 × n) for lowercase letters.

A refinement keeps a single number, `missing`, the count of characters still needed. It changes only when a count crosses zero, and the window matches when it is zero. That removes the dependency on alphabet size and is what minimum window substring uses: grow until `missing` is zero, then shrink while it stays zero and record the shortest.

## Common mistakes

- Leaving zero entries in the dictionary on Python versions or languages where they make equal counters compare unequal.
- Sorting each window, which costs O(n × k log k).
- Decrementing `missing` for surplus characters that were not needed.
- Assuming lowercase English when the input may be any Unicode text.

## What interviewers probe

Be ready to move from the fixed version to the variable one and to say what invariant the counts hold. Ask about the alphabet before choosing an array of 26 or a dictionary. A common variation is the longest substring where at most k characters need replacing: the window is valid while its length minus the highest single count is no more than k. The highest count does not need to be lowered when the window shrinks, because only a larger one could improve the answer, a subtle point worth explaining if you use it.

In practice the same structure tracks the most frequent requests in a recent time window or detects a burst of one error type.

## Check yourself

**Why is a set not enough for anagrams?** An anagram needs the same multiplicities: `aab` and `abb` contain the same set of letters but are different multisets.

**What is the memory use?** Proportional to the number of distinct characters, not to the length of the window.

## Practice problems

1. **Valid anagram.** No window at all: compare two counters. It is the check the others repeat.
2. **Permutation in a string.** Slide a window of the pattern's length and compare counts, or track how many letters currently match exactly.
3. **All anagram start positions.** The same loop, collecting every match.
4. **Longest repeating character replacement.** Valid while `length - highest_count <= k`.
5. **Minimum window substring.** Grow until everything required is present, then shrink while it stays present.
6. **Substring with concatenation of all words.** Count words instead of characters and run one window for each starting offset below the word length.

The `missing` counter is worth practising until it is natural. On adding a character, decrease `missing` only if that character was still needed. On removing one, increase it only if the window no longer has enough. Keeping a `need` map that may go negative for surplus characters makes both tests a single comparison.

Test a pattern longer than the text, repeated letters in the pattern, and characters that do not appear in the pattern at all. State the time as O(n) with a fixed alphabet, and the memory as the number of distinct characters. If the input is a stream, note that you only need to keep the last window's worth of characters to know what leaves.

## Before you move on

Explain why the whole algorithm is linear even though the window shrinks in an inner loop: each character is added to the counts once and removed at most once, so the total work is bounded by twice the length of the text.
