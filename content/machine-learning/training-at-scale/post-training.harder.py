# %% [task] Harder: clean the preference data
# Write `clean(pairs)`: pairs are `(prompt, winner, loser)`. Drop pairs where winner equals loser, and
# drop **all** pairs of a prompt and two answers that were ranked both ways. Keep one of exact duplicates,
# in first-seen order.
# %% [starter]
def clean(pairs):
    return [p for p in pairs if p[1] != p[2]]
# %% [solution]
def clean(pairs):
    have = set(pairs)
    out, seen = [], set()
    for p, w, l in pairs:
        if w == l or (p, l, w) in have or (p, w, l) in seen:
            continue
        seen.add((p, w, l))
        out.append((p, w, l))
    return out
# %% [check]
data = [("q", "a", "b"), ("q", "b", "a"), ("q", "c", "c"), ("q", "a", "c"), ("q", "a", "c"), ("r", "b", "a")]
assert clean(data) == [("q", "a", "c"), ("r", "b", "a")]
