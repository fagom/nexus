---
title: Raise the alarm in the right place
level: beginner
minutes: 11
summary: "Errors aren't an accident but a message. Who sends it, who can do something with it, and why the worst line in Python is `except: pass`. Plus files that always get closed."
outcomes:
  - Catch only what you can do something about
  - Raise your own errors with context
  - Clean up safely with with
  - Read and write text, JSON and CSV
key_points:
  - Catch narrowly and precisely. Never everything, silently.
  - Whoever can do nothing about it lets it through.
  - "raise … from e keeps the cause visible."
  - with closes things, whatever happens.
  - Always give encoding="utf-8" when opening text.
references:
  - {kind: docs, title: "Errors and Exceptions", url: "https://docs.python.org/3/tutorial/errors.html", source: Python, minutes: 15, why: "The official chapter, including grouped exceptions."}
  - {kind: docs, title: "pathlib", url: "https://docs.python.org/3/library/pathlib.html", source: Python, minutes: 12, why: "Paths as objects instead of glued strings."}
  - {kind: docs, title: "json", url: "https://docs.python.org/3/library/json.html", source: Python, minutes: 8, why: "The most common format, including what JSON can't do (dates, for example)."}
  - {kind: docs, title: "Built-in Exceptions", url: "https://docs.python.org/3/library/exceptions.html", source: Python, minutes: 8, why: "Which one means what. At the end, the whole family tree."}
interview:
  - q: "What's wrong with `except Exception: pass`?"
    level: beginner
    a: "It hides mistakes I didn't expect, including typos. The programme carries on with wrong data, and the error shows up somewhere else hours later. I catch the concrete type, and only around the line that may raise it. At the outermost edge, for instance in a web server or a worker, catching everything is all right, but then with a log including the stack trace, and with a clear answer to the caller."
  - q: Ask first or try? LBYL or EAFP?
    level: intermediate
    a: "In Python you usually try and handle the error. With files it's even safer, since between checking and opening someone may delete the file. For simple cases, like a key that may be missing, get is more readable than try. If failing is the normal case, I check first, since a raised exception costs more than a comparison."
---
A smoke detector. It doesn't try to put out the fire. It **raises the alarm**, and the alarm travels through the building until it reaches someone who can do something.

That's how errors work in Python. A function deep down notices: this doesn't work. It raises. The error travels upwards from call to call, until someone catches it. If nobody does, the programme stops with a report.

:::slides
title: An error travels upwards
nodes:
  main: service 0,1.6 main() | can ask again
  load: worker 4,1.6 load_order()
  parse: worker 8,1.6 int("two")
frames:
  - title: "Down"
    text: "main calls load_order, which calls int."
    links: ["main -> load", "load -> parse"]
  - title: "Alarm"
    text: "\"two\" isn't a number: ValueError. The remaining lines in load_order **aren't executed any more**."
    links: ["parse ~> load: ValueError"]
    hot: [parse]
  - title: "Somebody can do something"
    text: "load_order doesn't know what to do and lets it through. main can ask the user again."
    links: ["parse ~> load", "load ~> main: ValueError"]
    hot: [main]
:::

## Catch narrowly

```python
def read_quantity(text):
    try:
        qty = int(text)
    except ValueError:
        return 1
    return qty
```

Two things are good about this: **one** error type, and **one** line in the `try`. Now the opposite:

```python
try:
    qty = int(text)
    save(order, qtyy)          # typo!
except:                        # catches everything
    pass                       # and says nothing
```

The typo `qtyy` raises a NameError. It's swallowed. Nothing's saved, and nobody ever finds out.

:::compare
title: What do you do with an error?
tabs:
  - label: Repair
    text: |
      You have a sensible answer: a default value, another server, ask again. **Catch.**
  - label: Translate
    text: |
      You can't repair it but can say what it means.

      ```python
      class OrderError(Exception):
          """An order couldn't be read."""

      def load_order(row):
          try:
              return {"id": row["id"], "qty": int(row["qty"])}
          except (KeyError, ValueError) as e:
              raise OrderError(f"bad order: {row}") from e
      ```
      `from e` attaches the original cause to the report.
  - label: Let through
    text: |
      You know nothing about it that the caller doesn't know better. **Do nothing.** Usually that's the right answer.
:::

:::quiz
questions:
  - q: "A web server: a request raises an unexpected error. Where do you catch it?"
    options: ["In every function", "At one place at the outermost edge: log with stack trace, answer 500, serve the next request", "Not at all, the server should stop", "With pass"]
    answer: 2
    why: "The edge is the one place where \"catch everything\" is right, because one bad request mustn't take the others with it."
  - q: "What's the `else` in try/except/else for?"
    options: ["If there was an error", "Always", "It doesn't exist", "Code that should run if there was **no** error, but whose errors shouldn't be caught here"]
    answer: 4
    why: "It keeps the try small. `finally`, on the other hand, always runs."
:::

## Give it back whatever happens

Opening a file means borrowing something from the operating system. Who gives it back if something goes wrong in between?

```python
with open("notes.txt", "w", encoding="utf-8") as f:
    f.write("Buy tea\n")
# closed here, even if write had raised
```

`with` is like a library in which the book returns by itself as soon as you leave the room, even if you run out because of the fire alarm. It works the same for locks, database transactions, temporary folders.

:::note
kind: warning
title: Always give the encoding
text: "Without `encoding=\"utf-8\"`, older Python versions take what the operating system prefers. On your Mac it works, on a Windows machine ₹ and नमस्ते become gibberish. From Python 3.15, UTF-8 is the default. Until then, write it down."
:::

## The three formats

```python
import csv, json
from pathlib import Path

p = Path("orders.json")
p.write_text(json.dumps([{"id": 1, "city": "Pune"}], ensure_ascii=False), encoding="utf-8")
orders = json.loads(p.read_text(encoding="utf-8"))

with open("orders.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["id", "city"])
    w.writeheader()
    w.writerows(orders)

with open("orders.csv", newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
# [{'id': '1', 'city': 'Pune'}]     <- the 1 is now a string!
```

Look at the last line. **CSV knows only text.** Numbers have to be converted when reading, and that's where they come from, the ValueErrors.

Never split CSV yourself with `line.split(",")`. The first "Mumbai, West" brings it down.

:::sort
prompt: How do you handle it?
buckets: [Repair, Let through or translate, Check beforehand]
items:
  - {text: "The settings file is missing at the first start", into: Repair, why: "`except FileNotFoundError:` take default values."}
  - {text: "The password for the database is wrong", into: Let through or translate, why: "The programme can't work without. Stop with a clear message."}
  - {text: "A field in a form is empty", into: Check beforehand, why: "That's normal, not an exception. Tell the user what's missing, everything at once."}
  - {text: "Another service doesn't answer for a moment", into: Repair, why: "Try again a few times with a pause. Then let it through."}
:::

## Reading a report

:::order
prompt: "A long traceback. In which order do you read it?"
items:
  - "The very last line: type and message"
  - "From the bottom up to the first line from **your** code"
  - "Look at the values in this line"
  - "If there is \"The above exception was the direct cause\": the part above it has the real cause"
why: "Beginners read from the top and get lost in library code. The most important thing is right at the bottom."
:::

:::video
youtube_id: NIWwJbo-9_8
title: "Python Tutorial: Using Try/Except Blocks for Error Handling"
channel: Corey Schafer
minutes: 10
why: "try, except, else and finally in ten minutes."
:::

:::think
prompt: |
  You read a CSV with 10,000 orders. 12 rows are broken. Three options: stop at the first one, silently skip the broken ones, or …? What would you like to have, if it's your money?
answer: |
  **Collect.** Process the good ones, remember the bad ones with row number and reason, and report at the end.

  ```python
  def load_all(rows):
      good, bad = [], []
      for n, row in enumerate(rows, start=2):        # row 1 is the header
          try:
              good.append(load_order(row))
          except OrderError as e:
              bad.append((n, str(e)))
      return good, bad
  ```

  - Stopping at the first: then you repair 12 times, one after the other.
  - Silently skipping: then 12 orders are missing, and nobody knows it until a customer calls.

  And one more limit: if **too many** are broken, something general is wrong, perhaps a column has been renamed. Then stop after all:

  ```python
  if len(bad) > 0.05 * (len(good) + len(bad)):
      raise OrderError(f"{len(bad)} bad rows, first: {bad[0]}")
  ```

  Otherwise you import, without noticing, a file from which 90% is missing.

  Whether a partial import is allowed at all is a question for the business, not for you. For a money transfer usually: **all or nothing**.
:::
