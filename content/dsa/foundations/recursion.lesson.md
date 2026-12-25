---
title: Ask the person in front of you
level: beginner
minutes: 11
summary: "In a dark cinema, you want to know which row you're in. You ask the one in front. From this comes everything you need for recursion, including what the computer remembers while it does it."
outcomes:
  - Write a recursive function from three questions
  - Explain what's on the call stack while it runs
  - Say what depth costs, and where it breaks
  - Recognise overlapping calls, and remember them
key_points:
  - Trust that the smaller call is right, and only think about your own step.
  - Three parts. When is it trivial, what's smaller, how do I put it together?
  - Every open call takes up memory. Depth is memory.
  - Without a reachable end, the stack overflows.
  - If the same calls come again and again, remember the results.
references:
  - {kind: paper, title: "Algorithms, chapter 1: Recursion", url: "https://jeffe.cs.illinois.edu/teaching/algorithms/book/01-recursion.pdf", source: Jeff Erickson, minutes: 60, why: "Free textbook chapter. The author calls the smaller call the 'recursion fairy' whom you trust."}
  - {kind: docs, title: "VisuAlgo: Recursion", url: "https://visualgo.net/en/recursion", source: VisuAlgo, minutes: 10, why: "Draws the tree of calls for your own function."}
  - {kind: docs, title: "Python: functools (cache)", url: "https://docs.python.org/3/library/functools.html", source: Python, minutes: 5, why: "One line above the function, and it remembers its results."}
interview:
  - q: When do you turn recursion into a loop?
    level: intermediate
    a: "When the depth depends on the input and can get large. Python stops at about 1,000 by default, and in other languages the stack overflows at some point. A list with 100,000 nodes, processed recursively one by one, breaks. If the depth is logarithmic, as with merge sort or a balanced tree, recursion is fine and easier to read. If I convert it, I keep a stack of my own."
  - q: How do you find the time complexity of a recursive function?
    level: intermediate
    a: "I draw the tree of calls. The number of nodes times the work per node gives the time, the depth gives the memory. Merge sort has log n levels, and n work on each, so n log n. Naive Fibonacci branches in two each time and is n deep, so roughly 2 to the n. With remembering, there are only n different calls, so O(n)."
---
You come into the cinema late, it's dark, and you sit down somewhere. **Which row am I in?** You can't see far enough to count.

You ask the person in front of you: "Which row are you in?" They don't know either, so they ask the one in front of them. And so on. Up to the first row, where someone says: "One." Then the answers travel back: two, three, four … and you hear "eleven" and say "**twelve**".

You did only two things: **ask somebody who has it easier, and add one.**

```python
def row(person):
    if person.in_front is None:
        return 1                       # first row: I just know
    return row(person.in_front) + 1    # ask, add one
```

## Three questions

You can write any recursive function by answering these:

1. **When is it trivial?** (first row)
2. **What's the same task, only smaller?** (the person in front)
3. **How do I turn their answer into mine?** (add one)

And then comes the hard part: **trust**. Don't follow in your head what the smaller call does. Assume that it's right, and check only your own step.

:::order
prompt: "Write a function that adds up a list. Put the thoughts in order."
items:
  - "What should it return? The sum of the list."
  - "When is it trivial? For the empty list: 0."
  - "What's smaller? The list without its first element."
  - "Assume that the call for the smaller list is right."
  - "My step: first element + that result."
why: "Begin with what it returns. If you can't say that in one sentence, the rest won't work either."
:::

## What the computer remembers

While you wait for an answer in the cinema, you have to remember that you still have to add one. So does the computer. It puts every open call on a stack.

:::slides
title: factorial(3) on the stack
frames:
  - title: "Three calls are open"
    text: "Each waits for the one above it. Each remembers its own `n`."
    viz:
      - {type: stack, title: "call stack", items: ["fact(3)", "fact(2)", "fact(1)"], tones: {2: active}}
  - title: "The simple case answers"
    text: "`fact(1)` returns 1 and disappears. Now `fact(2)` can carry on: 2 × 1."
    viz:
      - {type: stack, title: "call stack", items: ["fact(3)", "fact(2)"], tones: {1: active}}
      - {type: map, title: "known", entries: [["fact(1)", 1]]}
  - title: "The answers come back"
    text: "`fact(3)` gets 2, calculates 3 × 2. Only on **the way back** does the real work happen."
    viz:
      - {type: stack, title: "call stack", items: ["fact(3)"], tones: {0: active}}
      - {type: map, title: "known", entries: [["fact(1)", 1], ["fact(2)", 2]]}
  - title: "Done"
    text: "The stack is empty, the result is 6."
    viz:
      - {type: map, title: "known", entries: [["fact(1)", 1], ["fact(2)", 2], ["fact(3)", 6]], tones: {"fact(3)": found}}
:::

So depth costs memory. And there's a limit: in Python, about **1,000** calls by default. Then: `RecursionError`.

If the first row is missing (no end, or an end you jump over), everyone asks forever. That's the most common error.

:::quiz
questions:
  - q: "`def f(n): if n == 0: return 0; return f(n - 2)`. What happens with f(5)?"
    options: ["Returns 0", "Goes past zero (1, −1, −3 …) and overflows", "Returns 5", "Syntax error"]
    answer: 2
    why: "The end is there, but it's jumped over. `if n <= 0` is safer than `==`."
  - q: "What costs more memory with 1,000,000 elements: recursion that goes n deep, or one that halves each time?"
    options: ["The one that's n deep: a million open calls versus 20", "The same", "The halving one", "Neither, recursion needs no memory"]
    answer: 1
    why: "log₂ of a million is 20. That's why recursion is no problem with merge sort or a balanced tree, and it is with a long list."
:::

## The same thing again and again

Fibonacci: 0, 1, 1, 2, 3, 5, 8. Each is the sum of the two before it.

```python
def fib(n):
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)
```

Beautiful, and disastrous. `fib(40)` makes over **300 million** calls. Why? Because it calculates the same things again and again:

:::slides
title: The tree of calls for fib(4)
frames:
  - title: "It branches"
    text: "fib(4) needs fib(3) and fib(2). fib(3) needs fib(2) again and fib(1)."
    viz:
      - {type: tree, values: ["f4", "f3", "f2", "f2", "f1", "f1", "f0"], tones: {0: active}}
  - title: "Already had that"
    text: "fib(2) is calculated twice. With fib(40), fib(2) is calculated around **63 million** times."
    viz:
      - {type: tree, values: ["f4", "f3", "f2", "f2", "f1", "f1", "f0"], tones: {2: bad, 3: bad}}
  - title: "Remember it"
    text: "With a notebook, every value is calculated only once. The rest are look-ups. **From 2ⁿ to n.**"
    viz:
      - {type: map, title: "notebook", entries: [["f0", 0], ["f1", 1], ["f2", 1], ["f3", 2], ["f4", 3]], tones: {f4: found}}
:::

In Python it's one line:

```python
from functools import cache

@cache
def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)
```

Keep this trick in mind. **It's half of dynamic programming.**

:::sort
prompt: Is recursion a good idea here?
buckets: [Good, Better a loop]
items:
  - {text: "Add up the size of a folder with all its subfolders", into: Good, why: "The data is itself recursive: folders in folders."}
  - {text: "Add up a list of a million numbers", into: Better a loop, why: "A million deep. It breaks, and a loop is simpler."}
  - {text: "Merge sort", into: Good, why: "Halves each time, so it's only log n deep."}
  - {text: "Try all combinations of three toppings", into: Good, why: "Every decision branches. This is called backtracking, a module of its own later."}
:::

:::video
youtube_id: ivl5-snqul8
title: "Learn RECURSION in 5 minutes! 😵"
channel: Bro Code
minutes: 6
why: "Shows the loop and the recursive version side by side, with the stack beside them."
:::

:::think
prompt: |
  Write `power(x, n)`, which calculates xⁿ, with n up to a billion. The obvious recursion `x * power(x, n-1)` breaks. Which *smaller* task would be much smaller?
answer: |
  **Half** instead of one less: x¹⁰ = (x⁵)². So

  ```python
  def power(x, n):
      if n == 0:
          return 1
      half = power(x, n // 2)
      return half * half if n % 2 == 0 else half * half * x
  ```

  1. Trivial: n = 0 gives 1.
  2. Smaller: n // 2.
  3. Put together: square it, and with an odd n, one more x.

  Depth and number of calls: log₂ of a billion = **30**. Instead of a billion.

  The most common mistake: `power(x, n//2) * power(x, n//2)`. That looks the same but calls it **twice**, and with that all of the gain is gone, back to O(n). Remember the result once, use it twice.
:::
