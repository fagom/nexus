# %% [task] Harder: reuse a shared prefix
# Write class `PrefixCache(blocks, block_size)` with `lookup(tokens)` returning how many leading tokens are
# cached, and `store(tokens)`. Only whole blocks are cached, a block is valid only after the same
# preceding blocks, and the least recently used block is evicted when full.
# %% [starter]
class PrefixCache:
    def __init__(self, blocks, block_size):
        self.seen = []

    def store(self, tokens):
        self.seen.append(tokens)

    def lookup(self, tokens):
        return len(tokens) if tokens in self.seen else 0
# %% [solution]
from collections import OrderedDict

class PrefixCache:
    def __init__(self, blocks, block_size):
        self.blocks, self.size, self.cache = blocks, block_size, OrderedDict()

    def _keys(self, tokens):
        for end in range(self.size, len(tokens) + 1, self.size):
            yield tuple(tokens[:end])

    def store(self, tokens):
        keys = list(self._keys(tokens))
        for key in reversed(keys):
            self.cache[key] = True
            self.cache.move_to_end(key)
        while len(self.cache) > self.blocks:
            self.cache.popitem(last=False)

    def lookup(self, tokens):
        hit = 0
        for key in self._keys(tokens):
            if key not in self.cache:
                break
            self.cache.move_to_end(key)
            hit = len(key)
        return hit
# %% [check]
c = PrefixCache(blocks=3, block_size=2)
c.store([1, 2, 3, 4, 5])
assert c.lookup([1, 2, 3, 4, 9, 9]) == 4
assert c.lookup([1, 2, 3, 9]) == 2
assert c.lookup([9, 9, 3, 4]) == 0, "the same block after a different prefix is not reusable"
assert c.lookup([1]) == 0
c.store([7, 7, 8, 8])
assert c.lookup([7, 7, 8, 8]) == 4 and c.lookup([1, 2, 3, 4]) == 2, "the deepest, least used block goes first"
