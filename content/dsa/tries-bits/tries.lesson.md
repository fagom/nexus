---
title: Finishing your word for you
level: intermediate
minutes: 10
summary: "You type ca, and at once there's car, cart and cat. A tree in which words with the same beginning share the same path. The search takes as long as what you typed, not as long as the dictionary."
outcomes:
  - Build a trie, and search for words and beginnings
  - Search with placeholders
  - Make suggestions quickly by preparing them
  - Say when a sorted list is enough
key_points:
  - Every letter is one step down. Words with the same beginning share the path.
  - Mark where a word ends. car is a word, and at the same time the beginning of cart.
  - The cost depends on the length of the word, not on the number of words.
  - For suggestions, store the best few in every node.
  - Tries eat memory. Often a sorted array with binary search is enough.
references:
  - {kind: article, title: "Tries", url: "https://algs4.cs.princeton.edu/52trie/", source: "Sedgewick, Wayne", minutes: 25, why: "Also ternary search tries, which need far less memory."}
  - {kind: article, title: "Index 1,600,000,000 Keys with Automata and Rust", url: "https://burntsushi.net/transducers/", source: Andrew Gallant, minutes: 60, why: "What becomes of a trie when shared endings are merged too. That's how Lucene stores its words."}
  - {kind: article, title: "Aho-Corasick algorithm", url: "https://cp-algorithms.com/string/aho_corasick.html", source: CP-Algorithms, minutes: 20, why: "Search for thousands of words in a text at once. A trie with extra arrows."}
interview:
  - q: Trie or hash set?
    level: intermediate
    a: "For the exact question, is this word in it, the hash set. It's simpler and more compact. The trie's worth it as soon as beginnings are concerned. All words with this prefix, the longest prefix that matches, or a search through a grid in which I can stop as soon as no word begins like this. If the word list never changes, a sorted array with binary search can do prefixes too, and needs much less memory."
  - q: Autocomplete with the 10 most popular per prefix. How do you get it fast?
    level: advanced
    a: "Not by searching the subtree when it's requested, under a short prefix that's hundreds of thousands. I store the top 10 in each node beforehand. Then a request is walking down the prefix and reading one list. The price is memory and updating. Popularity changes slowly, so I rebuild it periodically offline and swap it. Short prefixes can also be cached right at the edge or in the browser, as they make up most requests."
---
You type **ca** and at once see *car, cart, cat*. The dictionary has half a million words. Did the phone read all of them?

No. It went down two steps, and there they all were.

:::slides
title: car, cat, cart, dog
frames:
  - {title: "car", step: 2, text: "Three new nodes. The last one gets a mark: **a word ends here**."}
  - {title: "cat", step: 3, text: "c and a are already there. Only the t is new."}
  - {title: "cart", step: 4, text: "Goes on from car. Without the mark, nobody would know that car is a word too."}
  - {title: "dog", step: 5, text: "Shares nothing. A new branch from the root."}
  - {title: "What begins with ca?", step: 6, text: "Two steps, and everything below it is the answer."}
:::

Such a tree is called a **trie** (from re*trie*val, usually pronounced "try").

```python
class Trie:
    def __init__(self):
        self.next, self.end = {}, False

    def insert(self, word):
        node = self
        for ch in word:
            node = node.next.setdefault(ch, Trie())
        node.end = True

    def _walk(self, s):
        node = self
        for ch in s:
            if ch not in node.next:
                return None
            node = node.next[ch]
        return node

    def search(self, word):
        node = self._walk(word)
        return node is not None and node.end

    def starts_with(self, prefix):
        return self._walk(prefix) is not None
```

Each operation costs **O(length of the word)**. Whether there are 1,000 words or 10 million doesn't matter.

:::quiz
questions:
  - q: "In the trie are only 'cart' and 'cat'. What does search('car') return?"
    options: ["True, the path exists", "False: the path exists, but no word ends there", "An error", "None"]
    answer: 2
    why: "That's the difference between `search` and `starts_with`. Forgetting the mark is the most common mistake."
  - q: "How would a hash set answer \"what begins with ca\"?"
    options: ["Just as fast", "Not at all", "It has to look at every single word", "By sorting"]
    answer: 3
    why: "Similar words end up in entirely different places in a hash. That's exactly what it's supposed to do."
:::

## With a placeholder

`b.d` should find *bad*, *bed* and *bid*. At the dot, go into **all** the children:

```python
def match(node, pattern, i=0):
    if i == len(pattern):
        return node.end
    if pattern[i] == ".":
        return any(match(child, pattern, i + 1) for child in node.next.values())
    return pattern[i] in node.next and match(node.next[pattern[i]], pattern, i + 1)
```

It's backtracking, but the trie prunes for you: where there's no child, there's no word.

The same helps when searching a grid of letters for **many** words at once. Instead of one search per word, you walk through the grid and the trie at the same time. If the path so far isn't the beginning of any word, turn back immediately.

## Suggestions, and really fast

Under "c" there might be 40,000 words. You can't look at them all on every keystroke, only to show ten.

:::compare
title: When's the work done?
tabs:
  - label: When asked
    text: |
      Down to the prefix, then go through everything below it, sort by popularity.

      Slow exactly where it's needed most: with one or two letters.
  - label: Beforehand
    text: |
      In **every node** its ten most popular words. Request = walk down, read the list.

      Costs memory, and must be updated when the popularity changes. Usually it's rebuilt once an hour or a day.
  - label: Not at all
    text: |
      There are only 26 + 26² = 702 beginnings with one or two letters. Calculate those once and keep them in a cache. Most requests end there.
:::

:::order
prompt: "What happens when you type into a good search box?"
items:
  - "Wait a moment (some 100 ms) to see whether you go on typing"
  - "Look whether the browser already knows the answer for this prefix"
  - "The server looks in its cache"
  - "Otherwise: down the trie, read the list"
  - "Answers that arrive late, for an older prefix, are thrown away"
why: "The trie is only one of five parts. Without the last point, suggestions for 'ca' suddenly appear when you've already typed 'cart'."
:::

## The price

A trie in Python with a dict per node easily takes a few hundred **bytes per letter**. Half a million words can become several hundred megabytes.

:::sort
prompt: Trie or something simpler?
buckets: [Trie, Sorted array, Hash set]
items:
  - {text: "Is this a valid word? (spell check)", into: Hash set, why: "Exact question."}
  - {text: "City names by beginning, 5,000 entries, they never change", into: Sorted array, why: "`bisect` finds the first one, and those after it follow directly. Hardly any memory."}
  - {text: "Which network rule applies to this IP? The **longest** matching beginning", into: Trie, why: "Walk down bit by bit, and remember the last mark. Routers do it like this."}
  - {text: "Replace 10,000 forbidden words in a text", into: Trie, why: "With Aho-Corasick, one pass over the text, regardless of how many words there are."}
:::

In the sorted array, all words with the same beginning lie next to each other:

```python
from bisect import bisect_left

def by_prefix(words, prefix, limit=10):          # words is sorted
    i = bisect_left(words, prefix)
    out = []
    while i < len(words) and len(out) < limit and words[i].startswith(prefix):
        out.append(words[i])
        i += 1
    return out
```

:::note
kind: insight
title: Merge the endings too
text: "*walking, talking, working*: in the trie, \"king\" is stored three times. If you merge identical endings as well, a graph comes out that can be ten times smaller. The search engine Lucene keeps its word lists that way in memory."
:::

:::video
youtube_id: oobqoCJlHA0
title: "Implement Trie (Prefix Tree) - Leetcode 208"
channel: NeetCode
minutes: 18
why: "Builds the class line by line, with a drawing."
:::

:::think
prompt: |
  A list of numbers (up to 100,000, each up to 2³¹). Find the pair with the largest XOR. Trying all the pairs would be 5 billion. What has a trie got to do with it? (Tip: write the numbers in binary, all the same length.)
answer: |
  A number is a word made of the letters 0 and 1, 31 characters long. The largest bit comes first.

  XOR is large when the bits at the **front** differ. So: for a number, walk down the trie and at every step take the **opposite** direction if it exists. That's the best partner, found in 31 steps.

  ```python
  def max_xor(nums, bits=31):
      root = {}
      for x in nums:
          node = root
          for i in range(bits - 1, -1, -1):
              node = node.setdefault(x >> i & 1, {})
      best = 0
      for x in nums:
          node, value = root, 0
          for i in range(bits - 1, -1, -1):
              want = 1 - (x >> i & 1)
              if want in node:
                  node, value = node[want], value | 1 << i
              else:
                  node = node[1 - want]
          best = max(best, value)
      return best
  ```

  100,000 × 31 × 2 = around 6 million steps.

  **Why may you be greedy here?** Because a difference in a front bit is worth more than all the bits behind it together (8 > 4 + 2 + 1). So a front bit is never sacrificed for later ones.

  A trie isn't only for words. Everything that can be written as a **sequence of steps** fits: numbers, IP addresses, file paths, chess openings.
:::
