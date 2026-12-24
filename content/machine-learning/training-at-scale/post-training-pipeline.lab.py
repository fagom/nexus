# %% [lab] 40 | Data quality and a release gate
# %%
pairs = [{"prompt": "p1", "chosen": "good", "rejected": "bad", "annotator": "a"},
         {"prompt": "p1", "chosen": "bad", "rejected": "good", "annotator": "b"},
         {"prompt": "p2", "chosen": "x", "rejected": "x", "annotator": "a"},
         {"prompt": "p3", "chosen": "y", "rejected": "z", "annotator": "c"}]
len(pairs)
# %% [task] Filter and gate
# Write `usable(pairs)`: drop pairs whose two answers are identical, and every pair whose prompt has
# contradicting preferences. Write `gate(metrics, baseline, limits)`: `metrics` must not fall below
# `baseline` by more than `limits[name]` for any name; return the sorted names that do.
# %% [starter]
def usable(pairs):
    return pairs

def gate(metrics, baseline, limits):
    return []
# %% [solution]
def usable(pairs):
    votes = {(p["prompt"], p["chosen"], p["rejected"]) for p in pairs}
    contested = {q for q, c, r in votes if c != r and (q, r, c) in votes}
    return [p for p in pairs if p["chosen"] != p["rejected"] and p["prompt"] not in contested]

def gate(metrics, baseline, limits):
    return sorted(n for n in limits if baseline[n] - metrics[n] > limits[n])
# %% [check]
assert [p["prompt"] for p in usable(pairs)] == ["p3"], usable(pairs)
assert gate({"helpful": 0.9, "safety": 0.95, "math": 0.5}, {"helpful": 0.8, "safety": 0.99, "math": 0.51},
            {"helpful": 0.02, "safety": 0.01, "math": 0.02}) == ["safety"]
