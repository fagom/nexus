# %% [task] Harder: a report that survives bad lines
# Write `totals(lines)`: each good line is `"user,amount"` with an integer amount. Return
# `(sum_per_user, rejected_count)`. `lines` may be a generator that can be read only once.
# %% [starter]
def totals(lines):
    pairs = [line.split(",") for line in lines]
    return {u: int(a) for u, a in pairs}, 0
# %% [solution]
def totals(lines):
    sums, rejected = {}, 0
    for line in lines:
        user, sep, amount = line.strip().partition(",")
        try:
            value = int(amount)
        except ValueError:
            value = None
        if not user or not sep or value is None:
            rejected += 1
            continue
        sums[user] = sums.get(user, 0) + value
    return sums, rejected
# %% [check]
data = (x for x in ["a,1", "b,2", "a,4\n", "broken", ",3", "c,x", ""])
assert totals(data) == ({"a": 5, "b": 2}, 4)
assert totals(iter([])) == ({}, 0)
