## What each one costs

A list is a dynamic array of references: indexing and appending are constant time (appending is constant on average, as the array grows in steps), while inserting or removing at the front, and searching with `in`, are linear. A dict and a set are hash tables: lookup, insertion and membership are constant time on average. `collections.deque` adds and removes at both ends in constant time, so use it for queues instead of `list.pop(0)`.

## Hashing

A key must have a hash that does not change and an equality consistent with it. That is why lists cannot be keys and tuples of strings can. Dictionaries remember insertion order, a guarantee of the language. Sets do not promise any order, and string hashing is randomised between runs, so never rely on set iteration order for output, tests or reproducible jobs.

## The collections module

`Counter` counts and finds the most common items. `defaultdict` creates missing entries, which makes grouping short; be aware that merely reading a missing key inserts it. `namedtuple` and dataclasses give names to records. `heapq` turns a list into a priority queue, useful for "the ten largest of a million" without sorting everything. `bisect` searches a sorted list in logarithmic time.

## Views and copies

`dict.keys()`, `.values()` and `.items()` are live views, not copies. Key views support set operations, so `a.keys() - b.keys()` lists what is missing. Slicing and `copy()` are shallow. `[[0] * 3] * 3` repeats one inner list three times; write `[[0] * 3 for _ in range(3)]`.

## Sorting by several keys

Python's sort is stable and takes `O(n log n)`; it is particularly fast on data that is already partly ordered. A key function is called once per element. To sort by several criteria, return a tuple; to reverse only one of numeric criteria, negate it, and otherwise sort twice, least significant first.

## Worked example: top pages per user

Given a stream of `(user, page)` visits, report each user's two most visited pages.

```python
from collections import Counter, defaultdict
import heapq

def top_pages(visits, n=2):
    per_user = defaultdict(Counter)
    for user, page in visits:
        per_user[user][page] += 1
    return {
        user: heapq.nsmallest(n, counts, key=lambda p: (-counts[p], p))
        for user, counts in per_user.items()
    }
```

The structure follows the questions asked: find the user, then find the page, both in constant time. A list of visits searched repeatedly would be quadratic. `defaultdict(Counter)` removes the "is this user new?" branch. `heapq.nsmallest` keeps only `n` candidates, so for a user with thousands of pages it avoids sorting them all. The key sorts by count, highest first because it is negated, then by page name. That tie-break matters: without it, two pages with equal counts come out in whatever order they were first seen, and the same data in a different order gives a different report and a flaky test.

`visits` can be any iterable, including a generator reading a log file, so the input never has to fit in memory. The counters do: their size grows with the number of distinct user and page pairs, which is the number to estimate before running this on real traffic.

## Decisions and trade-offs

- **List of records or dict by id?** A dict gives direct lookup and costs a second structure to keep in step if you also need order by another field.
- **Set or sorted list?** A set answers "is it there?". A sorted list also answers "what is the next one after this?".
- **Dict or dataclass?** A dict suits data whose keys are not known in advance. For a fixed shape, a dataclass catches spelling mistakes and documents the fields.
- **Memory or speed?** Indexes and caches trade one for the other. `__slots__` or tuples shrink many small records.

## How it fails

- `if x in big_list` inside a loop makes a fast script quadratic.
- Using a mutable object as a key and changing it, so the entry can no longer be found.
- `d["missing"]` raising `KeyError` in production where test data always had the key; decide between `get`, a default and failing loudly.
- A `defaultdict` returned to a caller, where a typo in a key creates an entry instead of raising.
- Unbounded dictionaries used as caches, growing until the process is killed.

## In production

Ask how large each collection can get, and who controls that. A dictionary keyed by user input is as large as an attacker likes. Bound caches by size and age. Paginate results from databases rather than loading a table into a list.

In a web service, module-level collections are shared by every request in that process and invisible to other processes. Two workers will disagree about what is in the "cache", and a restart loses it. State that must be shared or durable belongs in a database or a cache server.

Threads can corrupt logical state even though individual operations on built-ins do not crash the interpreter. `if key not in d: d[key] = load(key)` can run the load twice; `d[key] += 1` can lose updates. Protect compound operations with a lock or use a queue to give one thread ownership.
