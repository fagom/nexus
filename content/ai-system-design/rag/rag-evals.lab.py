# %% [lab] 35 | Measure retrieval and answers separately
# %%
golden = [{"q": "refund window", "relevant": {"d1"}}, {"q": "ship time", "relevant": {"d2", "d5"}},
          {"q": "warranty", "relevant": {"d3"}}]
results = {"refund window": ["d1", "d4", "d9"], "ship time": ["d7", "d5", "d2"], "warranty": ["d8", "d6", "d4"]}
golden[1]
# %% [task] Recall, MRR and faithfulness
# Write `recall_at(k)` (mean fraction of relevant documents in the top k), `mrr()` (mean of 1/rank of the first
# relevant document, 0 if none) and `faithfulness(answer, context)`: the fraction of the answer's sentences
# whose every number also appears in the context.
# %% [starter]
import re

def recall_at(k):
    return 0.0

def mrr():
    return 0.0

def faithfulness(answer, context):
    return 1.0
# %% [solution]
import re

def recall_at(k):
    return sum(len(g["relevant"] & set(results[g["q"]][:k])) / len(g["relevant"]) for g in golden) / len(golden)

def mrr():
    total = 0.0
    for g in golden:
        total += next((1 / i for i, d in enumerate(results[g["q"]], 1) if d in g["relevant"]), 0.0)
    return total / len(golden)

def faithfulness(answer, context):
    known = set(re.findall(r"\d+", context))
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", answer.strip()) if s]
    return sum(set(re.findall(r"\d+", s)) <= known for s in sentences) / len(sentences)
# %% [check]
assert abs(recall_at(1) - 1 / 3) < 1e-9 and abs(recall_at(3) - 2 / 3) < 1e-9
assert abs(mrr() - (1 + 0.5 + 0) / 3) < 1e-9
assert faithfulness("Refunds take 30 days. We add a 15 percent fee.", "Refunds within 30 days.") == 0.5
