# %% [lab] 35 | Draft, then verify
# A simulation: the draft model is right with some probability; the big model checks several at once.
# %%
import random

def run(k, p_accept, n_tokens, seed=0):
    rng, produced, passes = random.Random(seed), 0, 0
    while produced < n_tokens:
        passes += 1
        accepted = 0
        while accepted < k and rng.random() < p_accept:
            accepted += 1
        produced += accepted + 1           # the big model supplies the next token either way
    return produced / passes

run(4, 0.8, 10_000)
# %% [task] The expected speed-up
# Write `expected_tokens(k, p)`: the expected number of tokens produced by one pass of the big model when it
# verifies `k` drafts, each accepted with probability `p` (acceptance stops at the first rejection).
# %% [starter]
def expected_tokens(k, p):
    return 1 + k
# %% [hint]
# One token is certain; the i-th draft counts only if the first i were all accepted: `p ** i`.
# %% [solution]
def expected_tokens(k, p):
    return sum(p**i for i in range(k + 1))
# %% [check]
for k, p in [(1, 0.5), (4, 0.8), (8, 0.3)]:
    assert abs(expected_tokens(k, p) - run(k, p, 200_000)) < 0.05, (k, p, expected_tokens(k, p))
assert expected_tokens(5, 0) == 1 and expected_tokens(3, 1) == 4
