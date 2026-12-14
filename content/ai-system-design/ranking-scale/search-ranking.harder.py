# %% [task] Harder: judge the ranking properly
# Write `ndcg(relevance, k)`: `relevance` lists the graded relevance of results in ranked order. Use gain
# `2^rel - 1` and discount `log2(rank + 1)`. Return `None` when nothing is relevant.
# %% [starter]
def ndcg(relevance, k):
    return sum(relevance[:k]) / sum(sorted(relevance, reverse=True)[:k])
# %% [solution]
import math

def ndcg(relevance, k):
    def dcg(values):
        return sum((2**r - 1) / math.log2(i + 2) for i, r in enumerate(values[:k]))
    best = dcg(sorted(relevance, reverse=True))
    return dcg(relevance) / best if best else None
# %% [check]
assert ndcg([3, 2, 0], 3) == 1
assert abs(ndcg([0, 3], 2) - 0.6309297535714575) < 1e-9, "order matters"
assert ndcg([0, 0, 3], 2) == 0, "the best result is below the cut"
assert ndcg([0, 0], 2) is None and ndcg([], 5) is None
