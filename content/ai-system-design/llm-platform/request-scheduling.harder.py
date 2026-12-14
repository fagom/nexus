# %% [task] Harder: preempt, but never for ever
# Write `pick(waiting, now, max_wait)`: entries are `(id, priority, arrived)`; lower priority number is more
# important. Anything waiting longer than `max_wait` goes first, oldest first; otherwise by priority then
# arrival. Return the ids in service order.
# %% [starter]
def pick(waiting, now, max_wait):
    return [i for i, _, _ in sorted(waiting, key=lambda w: w[1])]
# %% [solution]
def pick(waiting, now, max_wait):
    def key(w):
        _, priority, arrived = w
        return (0, arrived, 0) if now - arrived > max_wait else (1, priority, arrived)
    return [w[0] for w in sorted(waiting, key=key)]
# %% [check]
q = [("batch-old", 9, 0), ("vip-new", 0, 95), ("vip", 0, 90), ("batch-older", 9, -5), ("normal", 5, 80)]
assert pick(q, 100, 50) == ["batch-older", "batch-old", "vip", "vip-new", "normal"]
assert pick(q, 100, 1000) == ["vip", "vip-new", "normal", "batch-older", "batch-old"]
