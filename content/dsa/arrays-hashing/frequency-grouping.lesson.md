---
title: Labels for trays
level: beginner
minutes: 10
summary: "eat, tea and ate belong together, but how does the computer see that? By a label that's the same for all three. One idea that solves a whole family of tasks."
outcomes:
  - Group things by a suitable key
  - Count with a Counter or an array
  - Compare sorting and counting as a key
  - Find the k most frequent in O(n)
key_points:
  - Look for a label that's the same exactly for the things that belong together.
  - For anagrams, it's the sorted letters or their counts.
  - With a small alphabet, an array of 26 is enough.
  - A frequency is never larger than n. So you can sort by it without comparing.
references:
  - {kind: docs, title: "Python: collections", url: "https://docs.python.org/3/library/collections.html", source: Python, minutes: 10, why: "Counter and defaultdict. They take half the code off your hands."}
  - {kind: course, title: "Introduction to Sets & Maps", url: "https://usaco.guide/bronze/intro-sets", source: USACO Guide, minutes: 15, why: "Exercises in ascending difficulty, with solutions."}
  - {kind: article, title: "Boyer–Moore majority vote algorithm", url: "https://en.wikipedia.org/wiki/Boyer%E2%80%93Moore_majority_vote_algorithm", source: Wikipedia, minutes: 6, why: "Finds an element that makes up more than half, without counting at all."}
interview:
  - q: Group anagrams. Which key, and what does it cost?
    level: intermediate
    a: "The simplest is the word with its letters sorted. For n words of length k, that's n times k log k. If only small letters occur, I count into 26 places and use the tuple as the key, that's n times k. With short words the difference is small in practice, because sorting ten letters is very fast. I'd write the sorted version first, and mention the other."
  - q: The k most frequent elements, faster than n log n?
    level: intermediate
    a: "Count, that's O(n). Then either a heap of size k, that's n log k. Or buckets: a frequency lies between 1 and n, so I create n plus 1 lists, put each element in the list of its frequency, and read from the back until I have k. That's O(n). If data keeps streaming in, buckets don't work, and the heap is better."
---
A librarian has a sack full of word tiles: `eat, tea, tan, ate, nat, bat`. Words made of the **same letters** should go in the same tray.

They could compare each word with each other. But there's something smarter: a **label** on every tray. For *eat* they sort the letters: `aet`. For *tea*: also `aet`. And there it is.

:::slides
title: Which tray?
frames:
  - {title: "eat → aet", step: 2, text: "There's no tray yet with this label. So a new one."}
  - {title: "tea → aet", step: 3, text: "There is one. In it goes. **Nobody compared 'tea' with 'eat'.**"}
  - {title: "tan → ant", step: 4, text: "Another label, a new tray."}
  - {title: "ate → aet", step: 5, text: "Third word in the first tray."}
  - {title: "nat → ant", step: 6, text: "And so on. One pass, one look-up per word."}
:::

```python
from collections import defaultdict

def group_anagrams(words):
    trays = defaultdict(list)
    for w in words:
        trays["".join(sorted(w))].append(w)
    return list(trays.values())
```

## Finding the label

This idea goes far beyond anagrams. **Look for something that's the same exactly when two things belong together.** The technical term is *canonical form*.

:::cards
title: What's the label?
items:
  - {front: "Words with the same letters", back: "The sorted letters. Or how often each one occurs."}
  - {front: "Words shifted by the same amount: abc, bcd, xyz", back: "The distances between neighbours: (1, 1)."}
  - {front: "Points on the same line through zero", back: "The direction, reduced: (2, 4) and (3, 6) both become (1, 2)."}
  - {front: "Email addresses that end up in the same inbox", back: "The cleaned-up address: lower case, everything from the + removed."}
:::

It mustn't be too coarse either. The **sum** of the letters would be the same for all anagrams, but also for `ad` and `bc`. Then things that don't belong together share a tray.

So there are two ways to go wrong: a label that's **too coarse** throws strangers together, and one that's **too fine** separates relatives (the word itself would be such a label). When you've chosen one, test it with one pair of each kind.

## Without sorting

Sorting costs k log k for a word of length k. If there are only 26 letters, count:

```python
def key(w):
    counts = [0] * 26
    for ch in w:
        counts[ord(ch) - ord("a")] += 1
    return tuple(counts)               # a list can't be a key
```

:::compare
title: Sort or count?
tabs:
  - label: Sort
    text: |
      One line. Works with every alphabet, including Hindi and emoji.

      O(k log k) per word. With words of 10 letters, incredibly fast.
  - label: Count
    text: |
      O(k) per word. Worth it for **long** strings, thousands of characters.

      Only with a small, known alphabet. And the key always has 26 numbers, even for the word "a".
  - label: In an interview
    text: |
      Write the sorted version. Then say: "If the words get long, I can count instead and save the log." That's exactly what the other person wants to hear.
:::

:::quiz
questions:
  - q: "Why `tuple(counts)` and not `str(sum(counts))`?"
    options: ["Tuples are shorter", "The sum is only the length of the word. All words of the same length would share a tray", "Strings can't be keys", "It's a matter of taste"]
    answer: 2
    why: "The label must contain everything that matters, and nothing else."
  - q: "`counts` as a string: `''.join(map(str, counts))`. What's wrong with it?"
    options: ["Nothing", "Too slow", "Strings are too long", "[1, 11] and [11, 1] both give '111'. Without a separator, different counts can look the same"]
    answer: 4
    why: "Such a bug passes all small tests. A separator (`'#'.join`) or a tuple solves it."
:::

## The most frequent ones

Which three words occur most often? Counting is easy: `Counter(words)`. And then sort by count? O(m log m).

It can be done without sorting. A frequency is **at most n**. So create n + 1 buckets, one per possible frequency.

:::slides
title: "Top 2 of [1, 1, 1, 2, 2, 3]"
frames:
  - title: "Count"
    text: "One pass."
    viz:
      - {type: map, title: "how often", entries: [[1, 3], [2, 2], [3, 1]]}
  - title: "Into the bucket for its frequency"
    text: "Bucket 3 contains everything that occurs three times."
    viz:
      - {type: map, title: "bucket", entries: [[1, [3]], [2, [2]], [3, [1]], [4, []], [5, []], [6, []]]}
  - title: "Read from the back"
    text: "6, 5, 4 are empty. In bucket 3 is the 1, in bucket 2 the 2. That makes two, done. **O(n).**"
    viz:
      - {type: map, title: "bucket", entries: [[1, [3]], [2, [2]], [3, [1]], [4, []], [5, []], [6, []]], tones: {"3": found, "2": found}}
:::

:::sort
prompt: Array with 26 places, or a Counter?
buckets: [Array, Counter]
items:
  - {text: "Are two words made of small letters anagrams?", into: Array, why: "Count up for the first, down for the second. In the end everything must be zero."}
  - {text: "The most frequent words in a book", into: Counter, why: "You don't know beforehand which words there are."}
  - {text: "Count marks from 0 to 100", into: Array, why: "A small, known range."}
  - {text: "Texts in any language", into: Counter, why: "There are more than 150,000 characters."}
:::

:::video
youtube_id: vzdNOK2oB2E
title: "Group Anagrams - Categorize Strings by Count - Leetcode 49"
channel: NeetCode
minutes: 8
why: "Compares both keys and explains the cost of each."
:::

:::think
prompt: |
  A list of files with their contents, some gigabytes each. Find all groups of files with identical contents. What's the label, and how do you avoid having to read everything completely?
answer: |
  The label is a **fingerprint of the content**, for example SHA-256. Same content, same fingerprint, so into the same tray.

  But for that, every byte has to be read. So first a **cheaper label, which is coarser**, and sort out with it:

  1. **Size.** It costs nothing, it's in the directory. Files of different sizes can't be identical. Most are out already.
  2. Within the same size: the fingerprint of the **first 4 KB**.
  3. Only for the groups that are left: the complete fingerprint.

  Coarse labels may throw together what doesn't belong together, as long as the last step separates it. They must never separate what belongs together.

  And if it has to be absolutely certain (before deleting, for example): compare the last candidates byte by byte. With SHA-256 a coincidence is practically impossible, but it costs hardly anything extra.
:::
