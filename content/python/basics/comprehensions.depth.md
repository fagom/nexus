## Four forms

Square brackets make a list, braces with `key: value` a dict, braces with a single expression a set, and parentheses a generator. The first three build the whole result at once. A generator produces items on demand and holds only its current state, so `sum(len(line) for line in file)` processes a huge file in constant memory.

A comprehension has its own scope, so its loop variable does not leak into the surrounding function.

## Order of clauses

The clauses read in the order the equivalent nested loops would be written. `for row in grid if row` filters rows before descending into them; a condition after the inner `for` filters cells. A conditional expression before the first `for`, as in `x if x > 0 else 0`, chooses the value and keeps every item, while an `if` at the end drops items. Confusing the two is a common slip.

## When not to

A comprehension describes a new collection from an existing one. If you are calling a function for its side effect, write a loop: a list of `None` results is waste and hides intent. If the expression needs more than a filter and a transform, or three levels of `for`, a loop or a small generator function with names is easier to read and to step through in a debugger.

## Lazy pipelines

Generators compose: one reads lines, the next parses, the next filters, and nothing runs until something consumes the end. This keeps memory flat and allows early exit with `next`, `any` or `itertools.islice`. It also moves errors: an exception in parsing is raised where the data is consumed, far from where the pipeline was built.

## Worked example: a streaming report

Sum the sizes of failed requests in a log too large to load.

```python
import json

def parse(line):
    try:
        row = json.loads(line)
        return int(row["status"]), int(row["bytes"])
    except (ValueError, KeyError, TypeError):
        return None

def failed_bytes(path):
    rejected = 0
    total = 0
    with open(path, encoding="utf-8") as f:
        for parsed in (parse(line) for line in f):
            if parsed is None:
                rejected += 1
            elif parsed[0] >= 500:
                total += parsed[1]
    return total, rejected
```

The generator expression parses one line at a time, so memory stays flat whatever the file size. It is consumed inside the `with` block, while the file is still open. Parsing lives in a named function because an expression cannot contain `try`, and because it can then be tested with one string at a time.

The shorter version, `sum(b for s, b in map(parse, f) if s >= 500)`, breaks on the first bad line, or with a looser `parse` hides how many were skipped. Returning the rejected count lets the caller decide what is acceptable: three bad lines in ten million is noise, three million means the format changed and the total is meaningless. That judgement belongs in the report, not buried inside a filter.

## Decisions and trade-offs

- **List or generator?** A list can be indexed, measured and iterated again. A generator uses little memory and can be consumed once. If you need it twice and it fits in memory, make a list.
- **Comprehension or `map`/`filter`?** Comprehensions are usually clearer in Python; `map` with an existing function, such as `map(int, parts)`, is fine.
- **Readability over brevity.** One line that needs a comment to explain is worse than five that do not.
- **Speed** is a small gain over an appending loop, rarely a reason by itself.

## How it fails

- A generator passed to two consumers: the second sees nothing, and `sum` returns 0 without complaint.
- A list comprehension over millions of rows exhausts memory where a generator would not.
- A generator that reads from a file is returned out of the `with` block, and fails when consumed because the file is closed.
- A dict comprehension with duplicate keys keeps only the last value, losing data silently. Group with `defaultdict(list)` if duplicates are possible.
- The source is changed while a lazy pipeline over it is still being consumed.

## In production

Stream large inputs. Reading a whole export with `read().splitlines()` works on the developer's sample and fails on the real file. Process line by line, and write output incrementally too.

Keep error handling in mind when building pipelines. One malformed record raises out of the whole comprehension, and there is no place inside an expression for `try`. Move the parsing into a function that returns a result or records the failure, then filter; count what was rejected and report it, because silently skipping bad rows produces wrong totals that look plausible.

Close resources deterministically. A half-consumed generator holding a database cursor keeps it open until garbage collection. Consume it fully, call `close`, or wrap the whole consumption in the `with` block that owns the resource.

In data work, prefer vectorised operations in NumPy or pandas to comprehensions over individual values: they are far faster and use less memory.

## Interview follow-ups

**Comprehension or loop?** A comprehension when you are building one collection from another with a simple rule. A loop when there are side effects, several outputs or error handling.

A practical review rule: if you need a comment to explain a comprehension, write the loop. Keep one level of nesting, give the variables real names, and never rely on a comprehension for its side effects, such as appending to another list.
