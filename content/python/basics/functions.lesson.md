---
title: A machine with a clear front panel
level: beginner
minutes: 10
summary: "A good function is like a vending machine. What you put in and what comes out is on the front. In addition, functions can be passed around like any other thing, and that opens up surprisingly much."
outcomes:
  - Design a signature that can't be misread
  - Use *args and **kwargs where they belong
  - Pass functions to functions
  - Explain what a closure remembers
key_points:
  - The signature is the most important documentation.
  - A * in the list forces the names after it to be written out when calling.
  - Functions are values. You can put them in a dict or hand them over.
  - A closure remembers the variable, not its value at that time.
  - One task per function. Either calculate something or change something.
references:
  - {kind: docs, title: "Defining Functions", url: "https://docs.python.org/3/tutorial/controlflow.html", source: Python, minutes: 20, why: "Section 4.8 onwards, all kinds of parameters with examples."}
  - {kind: docs, title: "Sorting Techniques", url: "https://docs.python.org/3/howto/sorting.html", source: Python, minutes: 10, why: "The place where you pass functions most often, with key."}
  - {kind: docs, title: "Functional Programming HOWTO", url: "https://docs.python.org/3/howto/functional.html", source: Python, minutes: 25, why: "Goes further, up to small functions built from others."}
interview:
  - q: What do / and * mean in a parameter list?
    level: intermediate
    a: "Everything before the slash can only be passed by position, everything after the star only by name. I use the star often, especially for booleans and numbers whose meaning you can't see in the call, such as timeout=5 or dry_run=True. It also lets me rename or reorder parameters later without silently breaking callers."
  - q: "`fs = [lambda: i for i in range(3)]`. What do the three functions return?"
    level: advanced
    a: "All three return 2. They don't remember the value of i but the variable, and when they're called, the loop has long finished and i is 2. If I want the value, I bind it as a default, lambda i=i, or use functools.partial. The same thing happens with callbacks created in a loop."
---
A vending machine. On the front it says everything you have to know: which button, how much money, sugar or not. And what comes out. **You don't have to open it.**

A function should be like that:

```python
def total(prices, *, tax=0.18, round_to=2):
    """Sum of the prices including tax."""
    return round(sum(prices) * (1 + tax), round_to)

total([100, 50])                 # 177.0
total([100, 50], tax=0.05)       # 157.5
```

If you only see the first line, do you know how to use it? Then it's good. If you have to read the inside first, a name or a default isn't right yet.

## The lone star

What does `send("asha", True, False, 3)` do? Nobody knows. What does `send("asha", urgent=True, retries=3)` do? Everybody.

With `*` in the list you force the second form: everything after it **must** be written with its name.

:::diagram
title: The parts of a signature
nodes:
  sig: doc 0,1.6 def book(…) | the panel
  pos: note 4.2,0 guest | by position
  def: note 4.2,1.6 nights=1 | has a default
  kw: note 4.2,3.2 "*, breakfast" | name required
  out: doc 8.4,1.6 return | what comes out
links: ["sig -> pos", "sig -> def", "sig -> kw", "def -> out"]
caption: "Put what's always needed at the front, what's rarely needed at the back with a default, and all switches behind the star."
:::

:::compare
title: The other stars
tabs:
  - label: "*args"
    text: |
      Collects any number of positional ones in a tuple.

      ```python
      def average(*numbers):
          return sum(numbers) / len(numbers)

      average(3, 5, 10)      # 6.0
      ```
  - label: "**kwargs"
    text: |
      Collects named ones in a dict. Useful for **passing on**:

      ```python
      def loud_print(*args, **kwargs):
          print("!", *args, **kwargs)
      ```
      Not for hiding what your function can do. `def f(**kwargs)` is a machine without labels.
  - label: When calling
    text: |
      There the stars do the opposite: they **unpack**.

      ```python
      point = (3, 4)
      options = {"tax": 0.05}
      total(point, **options)
      ```
:::

A function without `return` gives back `None`. That's fine if it *does* something. But if it calculates something and you forget the `return`, you get a `None` that only causes trouble much later. And several values? `return low, high` packs them into a tuple, and `low, high = limits(data)` unpacks them again.

## Functions are things

`total` without brackets is the machine itself. With brackets, you press the button. You can hand over the machine:

```python
people = [("Ravi", 27), ("Asha", 31), ("Meena", 19)]
sorted(people, key=lambda p: p[1])        # by age

def by_age(p):
    return p[1]
min(people, key=by_age)                   # ('Meena', 19)
```

`sorted` calls your function for every element. `lambda` is only a function without a name, for a single expression.

And in a dict, functions replace a long `if` chain:

```python
def add(a, b): return a + b
def sub(a, b): return a - b
OPS = {"+": add, "-": sub}
OPS["-"](10, 4)                           # 6
```

:::quiz
questions:
  - q: "`button.on_click = save()` instead of `= save`. What happens?"
    options: ["save runs immediately, and on_click becomes its result (usually None)", "Nothing different", "Error at the click", "It saves twice"]
    answer: 1
    why: "With brackets you press at once. Without, you hand over the machine."
  - q: "`sorted(words, key=len, reverse=True)`: what comes first?"
    options: ["The alphabetically last", "The shortest", "The longest word", "The first in the list"]
    answer: 3
    why: "key says by what, reverse turns it round. If two are the same length, they keep their original order."
:::

## Functions with a memory

A function can create another. The inner one remembers what was around it:

```python
def make_discount(percent):
    def apply(price):
        return price * (1 - percent / 100)
    return apply

festival = make_discount(20)
members = make_discount(5)
festival(500)       # 400.0
members(500)        # 475.0
```

`make_discount` has long finished. Nevertheless `festival` still knows its 20. That's called a **closure**. It's the basis for decorators, which come later.

:::note
kind: warning
title: It remembers the variable, not the value
text: "`fs = [lambda: i for i in range(3)]` and then `[f() for f in fs]` gives `[2, 2, 2]`. All three look at the same `i`, and only when you call them. With `lambda i=i: i`, you store the value right away."
:::

## One task

:::sort
prompt: A good function?
buckets: [Good, Better split]
items:
  - {text: "`load_and_clean_and_save(path)`", into: Better split, why: "Three times \"and\". You can test nothing without a file."}
  - {text: "`is_valid_email(text)` returns True or False", into: Good, why: "One question, one answer."}
  - {text: "`get_user(id)` that secretly also writes the last visit", into: Better split, why: "Whoever asks shouldn't change anything. Nobody expects it from the name."}
  - {text: "`parse_date(text)` that returns a date or raises an error", into: Good, why: "Clear input, clear output, clear failure."}
:::

The most useful separation is: **calculate** here, **do** (write, send, store) there. A function that only calculates can be tested in one line.

:::order
prompt: "How do you design a new function?"
items:
  - "Write down a call as you'd like to read it"
  - "Derive the signature from it"
  - "Write the one sentence for the docstring"
  - "Now fill in the content"
why: "Whoever begins with the content usually ends up with a signature that suits the content, and not the one who calls it."
:::

:::video
youtube_id: 9Os0o3wzS_I
title: "Python Tutorial for Beginners 8: Functions"
channel: Corey Schafer
minutes: 21
why: "From the first def to *args and **kwargs, typed calmly."
:::

:::think
prompt: |
  Write `compose(f, g)` that returns a new function: first g, then f. With it, build one that trims a text and turns it into lower case. Then: how would you do it for any number of functions?
answer: |
  ```python
  def compose(f, g):
      def both(x):
          return f(g(x))
      return both

  clean = compose(str.lower, str.strip)
  clean("  HELLO ")                      # 'hello'
  ```

  For any number, in reading order:

  ```python
  def pipeline(*steps):
      def run(x):
          for step in steps:
              x = step(x)
          return x
      return run

  slug = pipeline(str.strip, str.lower, lambda s: s.replace(" ", "-"))
  slug("  Hello World ")                 # 'hello-world'
  ```

  Three things from this lesson are in it: functions as values, `*steps` for any number, and a closure that remembers the steps.

  You'll meet the same idea again: scikit-learn's `Pipeline` and LangChain's `prompt | model` are nothing other than this function with a lot of comfort.
:::
