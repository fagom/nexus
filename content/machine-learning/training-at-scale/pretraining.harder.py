# %% [task] Harder: deduplicate the corpus
# Write `near_duplicates(docs, threshold=0.8, n=3)`: compare documents by the Jaccard similarity of their
# sets of word `n`-grams (lower case). Keep a document only if it is below the threshold against every
# kept one; documents shorter than `n` words are dropped. Return kept indices.
# %% [starter]
def near_duplicates(docs, threshold=0.8, n=3):
    return [i for i, d in enumerate(docs) if d not in docs[:i]]
# %% [solution]
def near_duplicates(docs, threshold=0.8, n=3):
    kept, grams = [], []
    for i, doc in enumerate(docs):
        words = doc.lower().split()
        g = {tuple(words[j:j + n]) for j in range(len(words) - n + 1)}
        if g and all(len(g & other) / len(g | other) < threshold for other in grams):
            kept.append(i)
            grams.append(g)
    return kept
# %% [check]
a = "the quick brown fox jumps over the lazy dog near the river bank today"
docs = [a, a.upper(), a + " again", "a completely different sentence about databases and indexes", "too short"]
assert near_duplicates(docs) == [0, 3]
