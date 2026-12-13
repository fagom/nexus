# %% [lab] 25 | Next-token prediction and perplexity
# %%
import numpy as np
from collections import Counter, defaultdict

train_text = "the model predicts the next token . the model learns from the text . the text is large .".split()
test_text = "the model learns the text .".split()
# %% [task] A bigram model with smoothing
# Write `bigram(tokens, k)` returning a function `p(prev, word)` with add-`k` smoothing over the
# vocabulary of `tokens`, and `perplexity(p, tokens)`: `exp` of the mean negative log probability of each
# token given the one before.
# %% [starter]
def bigram(tokens, k=0.1):
    return lambda prev, word: 1.0

def perplexity(p, tokens):
    return 1.0
# %% [solution]
def bigram(tokens, k=0.1):
    vocab = set(tokens)
    pairs, firsts = Counter(zip(tokens, tokens[1:])), Counter(tokens[:-1])
    return lambda prev, word: (pairs[prev, word] + k) / (firsts[prev] + k * len(vocab))

def perplexity(p, tokens):
    return float(np.exp(-np.mean([np.log(p(a, b)) for a, b in zip(tokens, tokens[1:])])))
# %% [check]
p = bigram(train_text, 0.1)
assert abs(sum(p("the", w) for w in set(train_text)) - 1) < 1e-9, "Probabilities after a word must sum to 1"
assert p("the", "model") > p("the", "from") > 0
assert 1 < perplexity(p, test_text) < perplexity(p, list(reversed(test_text))), "Natural order should be less surprising"
