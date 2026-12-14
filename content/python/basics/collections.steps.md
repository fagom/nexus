## 1
`items[2]` is instant at any size, and `append` costs constant time on average. `items.insert(0, x)` shifts every element, and `x in items` scans them all. In a loop over 10,000 items, that scan makes 100 million comparisons; convert to a set first.

## 2
`ages["asha"] = 34` and `ages.get("ravi", 0)` take about the same time with ten keys or ten million. Keys must be hashable, so a tuple works and a list does not. Dictionaries keep insertion order. Reading a missing key with `[]` raises `KeyError`.

## 3
`admins & active` gives users in both, `invited - joined` those still outstanding, and `a | b` everyone. Duplicates vanish when you build a set, but order is not kept. Membership tests are constant time. `set()` makes an empty set; `{}` is an empty dictionary.

## 4
`Counter(words).most_common(3)` replaces a loop and a sort. `defaultdict(list)` lets you `append` without checking the key exists. `deque` adds and removes at both ends quickly, so it suits queues. `namedtuple` or a dataclass gives fields names instead of positions.
