# %% [task] Harder: a filter that starves the search
# Write `filtered(order, allowed, k, start=10)`: `order(n)` returns the ids of the `n` nearest items. Ask
# for more (doubling) until `k` allowed ones are found or the index is exhausted (fewer than `n` returned).
# Return at most `k`.
# %% [starter]
def filtered(order, allowed, k, start=10):
    return [i for i in order(k) if allowed(i)]
# %% [solution]
def filtered(order, allowed, k, start=10):
    n = start
    while True:
        found = order(n)
        hits = [i for i in found if allowed(i)]
        if len(hits) >= k or len(found) < n:
            return hits[:k]
        n *= 2
# %% [check]
asked = []
def order(n):
    asked.append(n)
    return list(range(min(n, 1000)))
assert filtered(order, lambda i: i % 100 == 99, 3) == [99, 199, 299]
assert max(asked) <= 640, asked
assert filtered(order, lambda i: i == 7, 5) == [7], "stop when the index is exhausted"
assert filtered(order, lambda i: False, 1) == []
