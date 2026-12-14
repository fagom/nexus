# %% [task] Harder: remove position bias
# Write `compare(judge, a, b)`: `judge(first, second)` returns `"first"`, `"second"` or anything else for
# unclear. Ask in both orders and return `"a"` or `"b"` only when the two verdicts agree on the same
# answer, else `"tie"`.
# %% [starter]
def compare(judge, a, b):
    return "a" if judge(a, b) == "first" else "b"
# %% [solution]
def compare(judge, a, b):
    one = {"first": "a", "second": "b"}.get(judge(a, b))
    two = {"first": "b", "second": "a"}.get(judge(b, a))
    return one if one and one == two else "tie"
# %% [check]
longer = lambda x, y: "first" if len(x) > len(y) else "second"
assert compare(longer, "xxx", "y") == "a" and compare(longer, "y", "xxx") == "b"
assert compare(lambda x, y: "first", "p", "q") == "tie", "a position-biased judge decides nothing"
assert compare(lambda x, y: "both are fine", "p", "q") == "tie"
