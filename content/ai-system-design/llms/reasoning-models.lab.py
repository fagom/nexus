# %% [lab] 30 | Spend compute at test time: self-consistency
# A simulated solver is right 60% of the time and scatters its wrong answers. Sampling several times and
# voting does much better, at a price.
# %%
import random
from collections import Counter

def solver(rng, truth=42):
    return truth if rng.random() < 0.6 else rng.choice([41, 43, 44, 40, 24])

rng = random.Random(0)
[solver(rng) for _ in range(10)]
# %% [task] Vote
# Write `answer(rng, n)` returning the most common of `n` samples, and `accuracy(n, trials=2000, seed=1)`.
# %% [starter]
def answer(rng, n):
    return solver(rng)

def accuracy(n, trials=2000, seed=1):
    return 0.0
# %% [solution]
def answer(rng, n):
    return Counter(solver(rng) for _ in range(n)).most_common(1)[0][0]

def accuracy(n, trials=2000, seed=1):
    rng = random.Random(seed)
    return sum(answer(rng, n) == 42 for _ in range(trials)) / trials
# %% [check]
a1, a5, a15 = accuracy(1), accuracy(5), accuracy(15)
assert 0.55 < a1 < 0.65, a1
assert a5 > a1 + 0.15 and a15 > a5, (a1, a5, a15)
# %% [md]
# The gain flattens while cost grows linearly with `n`.
# %%
import matplotlib.pyplot as plt

ns = [1, 3, 5, 9, 15]
plt.plot(ns, [accuracy(n) for n in ns], marker="o"); plt.xlabel("samples (cost)"); plt.ylabel("accuracy"); plt.show()
