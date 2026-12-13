# %% [lab] 35 | BM25, vectors and rank fusion
# %%
import math
from collections import Counter
import nexus_lab

docs = ["error E1234 when saving files", "how to save a document", "the app crashes on startup",
        "saving work automatically", "billing and invoices"]
tokens = [d.lower().split() for d in docs]
emb = nexus_lab.embeddings()
vectors = emb.embed_documents(docs)

def vector_rank(query):
    q = emb.embed_query(query)
    return sorted(range(len(docs)), key=lambda i: -sum(a * b for a, b in zip(q, vectors[i])))

vector_rank("saving a file")
# %% [task] Add BM25 and fuse
# Write `bm25_rank(query, k1=1.5, b=0.75)` (doc ids, best first) and `rrf(rankings, k=60)` which scores each
# id `sum(1 / (k + position))` with positions starting at 1.
# %% [starter]
def bm25_rank(query, k1=1.5, b=0.75):
    return list(range(len(docs)))

def rrf(rankings, k=60):
    return rankings[0]
# %% [solution]
def bm25_rank(query, k1=1.5, b=0.75):
    avg = sum(map(len, tokens)) / len(tokens)
    def score(i):
        tf, total = Counter(tokens[i]), 0.0
        for term in query.lower().split():
            df = sum(term in t for t in tokens)
            if tf[term]:
                idf = math.log(1 + (len(docs) - df + 0.5) / (df + 0.5))
                total += idf * tf[term] * (k1 + 1) / (tf[term] + k1 * (1 - b + b * len(tokens[i]) / avg))
        return total
    return sorted(range(len(docs)), key=lambda i: -score(i))

def rrf(rankings, k=60):
    scores = Counter()
    for r in rankings:
        for pos, i in enumerate(r, start=1):
            scores[i] += 1 / (k + pos)
    return sorted(scores, key=lambda i: -scores[i])
# %% [check]
assert bm25_rank("E1234")[0] == 0, "An exact code must rank first"
assert bm25_rank("invoices billing")[0] == 4
assert rrf([[1, 2, 3], [2, 3, 1]])[0] == 2
assert rrf([bm25_rank("E1234"), vector_rank("E1234")])[0] == 0
