# %% [lab] 30 | Byte-pair encoding
# %%
from collections import Counter

words = Counter("low low low lower lower newest newest newest newest widest widest".split())
words
# %% [task] Learn merges and encode
# Write `learn(words, n)` returning the first `n` merges (pairs). Start with each word as a tuple of its
# characters; repeatedly merge the most frequent adjacent pair (ties: the smallest pair). Write
# `encode(word, merges)` applying the merges in order.
# %% [starter]
def learn(words, n):
    return []

def encode(word, merges):
    return list(word)
# %% [solution]
def apply(symbols, pair):
    out, i = [], 0
    while i < len(symbols):
        if tuple(symbols[i:i + 2]) == pair:
            out.append(symbols[i] + symbols[i + 1])
            i += 2
        else:
            out.append(symbols[i])
            i += 1
    return out

def learn(words, n):
    parts = {w: list(w) for w in words}
    merges = []
    for _ in range(n):
        pairs = Counter()
        for w, s in parts.items():
            for a, b in zip(s, s[1:]):
                pairs[a, b] += words[w]
        if not pairs:
            break
        best = min(pairs, key=lambda p: (-pairs[p], p))
        merges.append(best)
        parts = {w: apply(s, best) for w, s in parts.items()}
    return merges

def encode(word, merges):
    s = list(word)
    for pair in merges:
        s = apply(s, pair)
    return s
# %% [check]
m = learn(words, 10)
assert len(m) == 10 and m[0] == ("e", "s"), f"first merge should be ('e','s'), got {m[:1]}"
assert encode("newest", m) == ["newest"], encode("newest", m)
assert "".join(encode("lowest", m)) == "lowest" and len(encode("lowest", m)) < 6, "Unseen words reuse learned pieces"
