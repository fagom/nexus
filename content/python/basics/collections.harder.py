# %% [task] Harder: a bounded cache
# Write class `LRU(capacity)` with `get(key)` (or `None`) and `put(key, value)`. When full, drop the
# entry used least recently. Both operations must stay fast with 100,000 entries.
# %% [starter]
class LRU:
    def __init__(self, capacity):
        self.data = {}

    def get(self, key):
        return self.data.get(key)

    def put(self, key, value):
        self.data[key] = value
# %% [solution]
from collections import OrderedDict

class LRU:
    def __init__(self, capacity):
        self.capacity, self.data = capacity, OrderedDict()

    def get(self, key):
        if key not in self.data:
            return None
        self.data.move_to_end(key)
        return self.data[key]

    def put(self, key, value):
        self.data[key] = value
        self.data.move_to_end(key)
        if len(self.data) > self.capacity:
            self.data.popitem(last=False)
# %% [check]
c = LRU(2)
c.put("a", 1); c.put("b", 2)
assert c.get("a") == 1
c.put("c", 3)
assert c.get("b") is None and c.get("a") == 1 and c.get("c") == 3, "b was used least recently"
big = LRU(100_000)
for i in range(300_000):
    big.put(i, i)
assert big.get(0) is None and big.get(299_999) == 299_999
