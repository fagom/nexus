---
title: The notebook at the door
level: beginner
minutes: 11
summary: "Find two that together make 12. With a notebook you need one pass instead of a double loop. How a hash map does that, and what happens when two want the same place."
outcomes:
  - Turn a double loop into one pass with a map
  - Explain hashing, collisions and growing
  - Decide what's the key and what's the value
  - Name the cases in which a map is slow or wrong
key_points:
  - A hash map answers "have I seen this before?" in O(1) on average.
  - From the key a number is calculated, and from that the place. Like a cloakroom ticket.
  - Two keys can want the same place. That's normal, and handled.
  - Check first, then write. Otherwise an element pairs with itself.
  - Keys must not change. So a tuple works, and a list doesn't.
references:
  - {kind: article, title: "Faster Go maps with Swiss Tables", url: "https://go.dev/blog/swisstable", source: Go, minutes: 15, why: "How a modern hash map is built, with good drawings."}
  - {kind: docs, title: "VisuAlgo: Hash Table", url: "https://visualgo.net/en/hashtable", source: VisuAlgo, minutes: 10, why: "Provoke collisions yourself, and watch what happens."}
  - {kind: docs, title: "Python: Design and History FAQ", url: "https://docs.python.org/3/faq/design.html", source: Python, minutes: 6, why: "Look for \"How are dictionaries implemented\" and \"Why must dictionary keys be immutable\"."}
  - {kind: article, title: "Hash Tables", url: "https://algs4.cs.princeton.edu/34hash/", source: "Sedgewick, Wayne", minutes: 20, why: "The two classic ways of dealing with collisions."}
interview:
  - q: How does a hash map work, and when does it get slow?
    level: intermediate
    a: "From the key a hash function calculates a number, and from it the place in an array. If two keys end up at the same place, they're kept in a small list there, or the next free place is taken. As long as the table isn't too full, that's O(1) on average. If it gets too full, it's doubled and everything is redistributed. It gets slow, O(n), if very many keys land in the same place, through a poor hash function or on purpose by an attacker. That's why languages mix in a random number."
  - q: Two Sum, but the array is sorted. Do you still take a map?
    level: beginner
    a: "No, then two pointers from both ends are better. Also O(n), but without extra memory. The map is for the unsorted case, and particularly when I have to return the original positions, because sorting would destroy them."
---
A tea stall, a coupon for exactly ₹12, and you have to pick **two** things. Prices: 3, 8, 11, 5, 7.

You could try all pairs. But look at what happens in your head: you see the 3 and think "then I need a **9**". You're not looking for any pair. You're looking for *one particular* number.

So: write down what you've seen. For each new price, look whether its partner's already there.

:::slides
title: "Two that make 12"
frames:
  - {title: "3: is there a 9?", step: 2, text: "No. Write down: 3 is at place 0."}
  - {title: "8: is there a 4?", step: 3, text: "No. Write it down."}
  - {title: "11: is there a 1?", step: 4, text: "No. Write it down."}
  - {title: "5: is there a 7?", step: 5, text: "Not yet! The 7 comes right after. Doesn't matter. When it comes, the 5 is already in the book."}
  - {title: "7: is there a 5?", step: 6, text: "**Yes, at place 3.** Done, in a single pass."}
:::

```python
def two_sum(nums, target):
    seen = {}                          # value → place
    for i, x in enumerate(nums):
        if target - x in seen:         # 1. check
            return [seen[target - x], i]
        seen[x] = i                    # 2. then write
```

:::note
kind: warning
title: Check first, then write
text: "The other way round, the 6 finds itself when looking for 12. This small order saves you a special case."
:::

What does it cost? One pass, and at each number one look-up and one entry. **O(n)** instead of O(n²). The price is the notebook: up to n entries of memory.

Every pair is found as soon as the **second** of the two turns up. So you never need to look ahead.

## How can it be that fast?

Think of a cloakroom with 100 hooks. If they hung up coats just anywhere, they'd have to search. Instead they **calculate the hook from your name**. On the way back they calculate again, and go straight there.

:::diagram
title: From key to place
nodes:
  k: doc 0,1.5 Key | Asha
  h: service 4.6,1.5 Hash function | always the same number
  m: gateway 9.6,1.5 Modulo | % 8
  b: db 14,1.5 Place 5 | Asha → 0171…
links: ["k ~> h", "h ~> m: 7461", "m ~> b: 5"]
hot: [h]
caption: "7461 % 8 = 5. Searching has turned into calculating."
:::

**And if Ben gets hook 5 too?** That's called a collision, and it's unavoidable: with 23 people, two probably share a birthday, though there are 365 days. Then a small list hangs there, or the next free hook is taken. When looking up, the keys themselves are compared to make sure.

So that it doesn't get crowded, the table grows. When it's about two thirds full, it's enlarged and everyone gets a new place. You know that from arrays: expensive but rare, so O(1) on average.

:::quiz
questions:
  - q: "Why can't a list be a key in Python?"
    options: ["Lists are too long", "Lists have no values", "It can change. Then its hash would no longer fit the place where it is", "It can, it's just slow"]
    answer: 3
    why: "You'd have hung up the coat under Asha, and then Asha changes their name. Take a tuple: `(x, y)`."
  - q: "What's the worst case of a look-up?"
    options: ["O(n), if all the keys end up in the same place", "O(1)", "O(log n)", "O(n²)"]
    answer: 1
    why: "Practically never by chance. On purpose, yes: attackers have paralysed web servers with cleverly chosen field names. That's why many languages mix in randomness."
:::

## What's the key, what's the value?

That's the real question in every task. Say it **as a sentence** before you write: "The map tells me, for a ___, the ___."

:::cards
title: Which map?
items:
  - {front: "Two numbers that make 12", back: "For a **value**, its **place**."}
  - {front: "Is there a duplicate?", back: "Only the values, no data with them. So a **set**."}
  - {front: "How often does each word occur?", back: "For a **word**, its **count**. `Counter` in Python."}
  - {front: "Two duplicates at most k places apart", back: "For a **value**, its **last place**. Overwrite it when it comes again."}
:::

## When not?

:::sort
prompt: Hash map, or something else?
buckets: [Hash map, Something else]
items:
  - {text: "Find a customer by exact email address", into: Hash map, why: "Exact look-up is what it's made for."}
  - {text: "All customers with names from M to P", into: Something else, why: "A map has no order. You need something sorted."}
  - {text: "Which is the smallest at the moment, again and again", into: Something else, why: "A heap."}
  - {text: "Count letters a–z", into: Something else, why: "An array with 26 places does the same, faster and smaller."}
  - {text: "Which of these 10,000 IDs have I already processed?", into: Hash map, why: "A set."}
:::

:::video
youtube_id: KLlXCFG5TnA
title: "Two Sum - Leetcode 1 - HashMap - Python"
channel: NeetCode
minutes: 8
why: "From the double loop to the map, exactly the steps you should say aloud in an interview."
:::

:::think
prompt: |
  Unsorted numbers, e.g. `[100, 4, 200, 1, 3, 2]`. How long is the longest run of consecutive numbers (here 1, 2, 3, 4 → 4)? In O(n), so without sorting. When do you start counting, and why isn't it O(n²)?
answer: |
  Put everything into a set. Then for each number: "is this the **start** of a run?" It is when `x − 1` isn't there. Only then do you count up.

  ```python
  def longest(nums):
      s, best = set(nums), 0
      for x in s:
          if x - 1 not in s:
              y = x
              while y in s:
                  y += 1
              best = max(best, y - x)
      return best
  ```

  Without that check, for 1, 2, 3, 4 you'd count four times (4 + 3 + 2 + 1 steps), so O(n²) for a long run.

  With it, the inner loop runs only from the 1. Every number belongs to exactly one run and is therefore counted up **only once**. Altogether O(n), although there's a loop inside a loop.

  That's worth remembering: two loops inside each other aren't automatically n². What matters is how often the inside runs **in total**.
:::
