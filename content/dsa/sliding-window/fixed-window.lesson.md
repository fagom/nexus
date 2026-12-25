---
title: The best three days in a row
level: beginner
minutes: 9
summary: "How many cups of chai were sold in the best three days in a row? Instead of adding up each time, you take one off at the back and add one at the front. That makes O(n·k) into O(n)."
outcomes:
  - Slide a window of fixed size over an array in O(n)
  - Decide what you need to know about the window, and update it
  - Recognise when a value can't simply be taken out again
key_points:
  - Neighbouring windows share everything but two elements.
  - Add the new one, take away the old one, compare.
  - "Work out the first window on its own, or check i >= k − 1."
  - Works for everything you can undo. Sum yes, maximum no.
references:
  - {kind: course, title: "Sliding Window", url: "https://usaco.guide/gold/sliding-window", source: USACO Guide, minutes: 25, why: "From the sum to the maximum, with exercises."}
  - {kind: article, title: "Minimum stack / Minimum queue", url: "https://cp-algorithms.com/data_structures/stack_queue_modification.html", source: CP-Algorithms, minutes: 15, why: "What to do when the minimum of the window's wanted. You'll need this two modules later."}
  - {kind: docs, title: "Python: collections.deque", url: "https://docs.python.org/3/library/collections.html", source: Python, minutes: 6, why: "`deque(maxlen=k)` is a ready-made window, and the docs show a moving average with it."}
interview:
  - q: When can you slide a window, and when not?
    level: beginner
    a: "I need a state that I can update when one comes in and one goes out. With sum, count and frequencies that's simple, because I can subtract. With a maximum it isn't. If the maximum leaves the window, I don't know the second largest. For that I need more state, a monotonic deque or a heap with lazy deletion. For the product I have to watch out for zeros, because I can't divide by them."
  - q: Find all the places where an anagram of p begins in s.
    level: intermediate
    a: "The window has the length of p. I count the letters in p and in the window. When sliding, I count one up and one down. Comparing 26 numbers per step is already O(n). A bit nicer is a counter of how many letters match at the moment, then each step is really constant. If all 26 match, the window is an anagram."
---
Anil runs a chai stall and writes down how many cups were sold per day: `2, 1, 5, 1, 3, 2`. **Which three days in a row were best?**

You could add up three each time: 2+1+5, then 1+5+1, then 5+1+3. But look closely: **1 and 5** occur in both of the first two. You're adding up the same thing twice.

:::slides
title: The window slides
frames:
  - {title: "First window: 8", step: 1, text: "Add up once: 2 + 1 + 5."}
  - {title: "+1 at the front, −2 at the back", step: 2, text: "8 + 1 − 2 = 7. Two calculations, not three. With k = 1,000 it's still two."}
  - {title: "+3, −1: 9", step: 3, text: "A new record."}
  - {title: "+2, −5: 6", step: 4, text: "Finished. The best is **9**."}
:::

```python
def best_window(a, k):
    s = best = sum(a[:k])
    for i in range(k, len(a)):
        s += a[i] - a[i - k]
        best = max(best, s)
    return best
```

O(n), **no matter how large the window is**.

## The recipe

:::order
prompt: "What happens in each step, if you want to write everything in one loop?"
items:
  - "Take the new element in"
  - "If the window's too large, take out the one at i − k"
  - "If the window's full (i >= k − 1), look at the answer"
why: "In this order the window always has at most k elements when you look at it. If you look at the answer first, you're one step behind."
:::

The real question is always: **what do I have to know about the window**, and can I update it when one comes and one goes?

:::cards
title: What do you keep?
items:
  - {front: "Average of the last 7 days", back: "The sum. Divide by 7 at the end."}
  - {front: "How many different products among the last 100 orders", back: "A counter per product. If one falls to 0, remove it. The answer is the size of the map."}
  - {front: "Does the window contain an anagram of 'abc'?", back: "How often each letter occurs. Compare with the target."}
  - {front: "Is there a duplicate at most k apart?", back: "A set with the last k elements. If the new one's already in it: yes."}
:::

## Anagram in a text

Does `eidbaooo` contain an anagram of `ab`? So any arrangement, next to each other.

An anagram has the **same length**. So a window of length 2, and compare the letters:

```python
from collections import Counter

def has_permutation(p, s):
    k, need, win = len(p), Counter(p), Counter()
    for i, ch in enumerate(s):
        win[ch] += 1
        if i >= k:
            old = s[i - k]
            win[old] -= 1
            if win[old] == 0:
                del win[old]           # otherwise {a:1, b:0} ≠ {a:1}
        if win == need:
            return True
    return False
```

:::slides
title: "'ab' in 'eidbaooo'"
frames:
  - title: "ei, id, db"
    text: "Doesn't match. Each time one letter in, one out."
    viz:
      - {type: array, values: [e, i, d, b, a, o, o, o], window: [2, 3]}
      - {type: map, title: "window", entries: [[d, 1], [b, 1]]}
  - title: "ba"
    text: "**The same counts** as 'ab'. The order doesn't matter, and that's exactly what the counts don't know."
    viz:
      - {type: array, values: [e, i, d, b, a, o, o, o], window: [3, 4], tones: {3: found, 4: found}}
      - {type: map, title: "window", entries: [[b, 1], [a, 1]], tones: {b: found, a: found}}
:::

:::quiz
questions:
  - q: "How often is each element touched in total?"
    options: ["Twice: once in, once out", "k times", "log k times", "n times"]
    answer: 1
    why: "That's why it's O(n), regardless of k. This count (each one in once, out once) will help you with the variable window too."
  - q: "`a[i - k]` in the loop: with i = 3 and k = 3, which one is taken out?"
    options: ["a[1]", "a[3]", "a[-1]", "a[0], the first one of the old window"]
    answer: 4
    why: "The new window is 1, 2, 3. So 0 goes. When in doubt, always check it on a small example instead of guessing between k and k − 1."
:::

## When it can't be undone

**Maximum** of the last three? The window `[9, 2, 4]` has a maximum of 9. The 9 leaves. And now? The sum you could correct. But you no longer know what the second largest is.

:::sort
prompt: Can you simply take one out?
buckets: [Simply subtract, Needs more]
items:
  - {text: "Sum", into: Simply subtract, why: "Minus is the opposite of plus."}
  - {text: "Number of vowels", into: Simply subtract, why: "If a vowel goes, count one less."}
  - {text: "Maximum", into: Needs more, why: "A monotonic deque, comes in the next module."}
  - {text: "Median", into: Needs more, why: "Two heaps, or a sorted structure."}
  - {text: "Product, when there can be zeros", into: Needs more, why: "You can't divide by 0. Count the zeros separately."}
:::

:::note
kind: warning
title: Decimal numbers drift
text: "If you add and subtract decimal numbers millions of times, tiny errors add up. For a dashboard it doesn't matter. For money, calculate in whole paise anyway, or add up from scratch every now and then."
:::

:::video
youtube_id: 56TxHMG0qhQ
title: "Maximum Average Subarray (LeetCode 643)"
channel: Nikhil Lohia
minutes: 13
why: "Calmly explained, from adding up again and again to the window."
:::

:::think
prompt: |
  Cards lie in a row: `[1, 2, 3, 4, 5, 6, 1]`. You may take **3** cards, but each time only from the left or right end. What's the most you can get? Trying it out would be 2³ ways. Where's the window hiding?
answer: |
  Look at what **stays**: you take x from the left and 3 − x from the right. What's left is a **connected piece of length n − 3** in the middle.

  To get as much as possible, the remaining piece must be as **small** as possible. So: the smallest window of size 4.

  Total = 22. Windows of size 4:

  - 1+2+3+4 = **10**
  - 2+3+4+5 = 14
  - 3+4+5+6 = 18
  - 4+5+6+1 = 16

  Smallest = 10, so the answer's 22 − 10 = **12** (the cards 5, 6, 1 from the right).

  ```python
  def max_cards(a, k):
      m = len(a) - k
      s = low = sum(a[:m])
      for i in range(m, len(a)):
          s += a[i] - a[i - m]
          low = min(low, s)
      return sum(a) - low
  ```

  A good habit: if what you're looking for isn't connected, ask whether **the rest** is.
:::
