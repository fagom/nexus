# %% [lab] 40 | What comes next?
# %%
sessions = [["phone", "case", "charger"], ["phone", "case", "screen"], ["phone", "case", "charger"],
            ["laptop", "mouse", "stand"], ["laptop", "mouse", "bag"], ["phone", "charger"]]
catalogue = sorted({i for s in sessions for i in s})
catalogue
# %% [task] Recent actions, weighted
# Write `fit(sessions)` returning transition counts, and `recommend(counts, history, k=2, decay=0.5)`: score
# each candidate by the sum over history of `decay ** age * P(candidate | item)` (age 0 is the latest), and
# never recommend something already in the history.
# %% [starter]
def fit(sessions):
    return {}

def recommend(counts, history, k=2, decay=0.5):
    return catalogue[:k]
# %% [solution]
from collections import Counter

def fit(sessions):
    counts = {}
    for s in sessions:
        for a, b in zip(s, s[1:]):
            counts.setdefault(a, Counter())[b] += 1
    return counts

def recommend(counts, history, k=2, decay=0.5):
    scores = Counter()
    for age, item in enumerate(reversed(history)):
        following = counts.get(item, {})
        total = sum(following.values())
        for cand, n in following.items():
            if cand not in history:
                scores[cand] += decay**age * n / total
    return [c for c, _ in sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))[:k]]
# %% [check]
c = fit(sessions)
assert recommend(c, ["phone"], 1) == ["case"]
assert recommend(c, ["phone", "case"], 2) == ["charger", "screen"], recommend(c, ["phone", "case"], 2)
assert recommend(c, ["phone", "laptop"], 1) == ["mouse"], "The most recent action should weigh most"
assert recommend(c, ["unknown"]) == []
