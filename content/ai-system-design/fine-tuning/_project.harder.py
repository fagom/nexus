# %% [task] Harder: data that would poison the run
# Write `audit(rows, test_prompts)`: rows are `{"prompt", "completion"}`. Return indices to drop: empty
# fields, prompts that appear in `test_prompts` (ignoring case and spaces), and later duplicates of a pair.
# %% [starter]
def audit(rows, test_prompts):
    return [i for i, r in enumerate(rows) if not r["completion"]]
# %% [solution]
def audit(rows, test_prompts):
    norm = lambda s: " ".join(s.split()).casefold()
    held = {norm(p) for p in test_prompts}
    seen, drop = set(), []
    for i, r in enumerate(rows):
        key = (norm(r["prompt"]), norm(r["completion"]))
        if not all(key) or key[0] in held or key in seen:
            drop.append(i)
        seen.add(key)
    return drop
# %% [check]
rows = [{"prompt": "Hi", "completion": "Hello"}, {"prompt": "hi ", "completion": "hello"},
        {"prompt": "Capital of France?", "completion": "Paris"}, {"prompt": " ", "completion": "x"},
        {"prompt": "Hi", "completion": "Hey"}]
assert audit(rows, ["capital  of france?"]) == [1, 2, 3]
