# %% [lab] 15 | Comprehensions
# %%
prices = {"pen": 2, "book": 15, "lamp": 30}
{name: round(p * 1.2, 2) for name, p in prices.items() if p > 5}
# %%
grid = [[1, 2], [3, 4], [5]]
[c for row in grid for c in row], sum(c * c for row in grid for c in row)
# %% [task] Index by first letter
# Write `index(words)` returning `{first letter: sorted unique words}`, ignoring empty strings and case.
# Use comprehensions.
# %% [starter]
def index(words):
    return {}
# %% [solution]
def index(words):
    clean = {w.lower() for w in words if w}
    return {c: sorted(w for w in clean if w[0] == c) for c in {w[0] for w in clean}}
# %% [check]
assert index(["Bee", "ant", "bat", "", "Ant"]) == {"a": ["ant"], "b": ["bat", "bee"]}
assert index([]) == {}
