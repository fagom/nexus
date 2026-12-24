# %% [task] Harder: ids that have not earned a row
# Write class `Table(capacity, min_count)` with `row(key)`: keys seen fewer than `min_count` times get row
# 0 (shared). Then a key gets its own row from 1 to `capacity`; when full, later keys stay on row 0.
# %% [starter]
class Table:
    def __init__(self, capacity, min_count):
        self.rows = {}

    def row(self, key):
        return self.rows.setdefault(key, len(self.rows) + 1)
# %% [solution]
class Table:
    def __init__(self, capacity, min_count):
        self.capacity, self.min_count, self.seen, self.rows = capacity, min_count, {}, {}

    def row(self, key):
        if key in self.rows:
            return self.rows[key]
        self.seen[key] = self.seen.get(key, 0) + 1
        if self.seen[key] >= self.min_count and len(self.rows) < self.capacity:
            self.rows[key] = len(self.rows) + 1
            del self.seen[key]
            return self.rows[key]
        return 0
# %% [check]
t = Table(2, 3)
assert [t.row("a") for _ in range(4)] == [0, 0, 1, 1]
assert t.row("once") == 0
assert [t.row("b") for _ in range(3)][-1] == 2
assert [t.row("c") for _ in range(9)] == [0] * 9, "the table is full"
assert t.row("a") == 1
