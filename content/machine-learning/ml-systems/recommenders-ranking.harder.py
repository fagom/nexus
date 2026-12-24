# %% [task] Harder: not all from one source
# Write `diversify(ranked, category, k, max_run)`: keep rank order but never more than `max_run`
# consecutive items of one category; postpone items instead of dropping them. Return up to `k`; if only the
# same category remains, stop.
# %% [starter]
def diversify(ranked, category, k, max_run):
    return ranked[:k]
# %% [solution]
def diversify(ranked, category, k, max_run):
    rest, out = list(ranked), []
    while rest and len(out) < k:
        last = [category[i] for i in out[-max_run:]]
        for item in rest:
            if len(last) < max_run or set(last) != {category[item]}:
                out.append(item)
                rest.remove(item)
                break
        else:
            break
    return out
# %% [check]
cat = {"a": 1, "b": 1, "c": 1, "d": 2, "e": 1, "f": 3}
assert diversify(list("abcdef"), cat, 6, 2) == list("abdcef"), diversify(list("abcdef"), cat, 6, 2)
assert diversify(list("abce"), cat, 4, 2) == ["a", "b"]
assert diversify([], cat, 3, 1) == []
