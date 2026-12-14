# %% [task] Harder: unseen words and empty input
# Write `perplexity(tokens, counts, vocab)`: `counts[prev][next]` are bigram counts. Use add-one smoothing
# so unseen pairs never give infinity. Raise `ValueError` for fewer than two tokens or a token outside
# `vocab`.
# %% [starter]
import math

def perplexity(tokens, counts, vocab):
    logs = [math.log(counts[a][b] / sum(counts[a].values())) for a, b in zip(tokens, tokens[1:])]
    return math.exp(-sum(logs) / len(logs))
# %% [solution]
import math

def perplexity(tokens, counts, vocab):
    if len(tokens) < 2 or any(t not in vocab for t in tokens):
        raise ValueError("bad input")
    logs = []
    for a, b in zip(tokens, tokens[1:]):
        row = counts.get(a, {})
        logs.append(math.log((row.get(b, 0) + 1) / (sum(row.values()) + len(vocab))))
    return math.exp(-sum(logs) / len(logs))
# %% [check]
V = {"a", "b", "c"}
c = {"a": {"b": 7}}
assert abs(perplexity(["a", "b"], c, V) - 10 / 8) < 1e-9
assert abs(perplexity(["c", "a"], c, V) - 3) < 1e-9, "an unseen context is uniform"
for bad in (["a"], ["a", "z"]):
    try:
        perplexity(bad, c, V)
        raise AssertionError(bad)
    except ValueError:
        pass
