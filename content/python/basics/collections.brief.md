### What this is about
The right container turns a slow or clumsy solution into a short one. You group anagrams, then build a size-limited cache, a favourite interview question.

### What you need to know
- `defaultdict(list)` creates a missing list for you.
- `Counter` counts; `deque(maxlen=n)` keeps only the last `n`.
- Anagrams have the same sorted letters.
- `OrderedDict` offers `move_to_end` and `popitem(last=False)`, both fast.

### What you'll do
Run the first cells to try the containers. Then do both tasks.

## Task 1
Write `group_anagrams(words)` returning a list of lists. Words stay in input order, and groups are in order of first appearance.

**Example:** `["eat", "tea", "tan", "ate", "nat", "bat"]` gives `[["eat","tea","ate"], ["tan","nat"], ["bat"]]`.

## Task 2
Write the class `LRU(capacity)` (least recently used):
- `get(key)` returns the value or `None`, and counts as a use.
- `put(key, value)` stores it, and drops the least recently used entry when over capacity.

**Check** runs 300,000 puts, so avoid anything that searches the whole cache.
