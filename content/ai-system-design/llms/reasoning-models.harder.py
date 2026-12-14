# %% [task] Harder: stop sampling when the vote is decided
# Write `vote(sample, n)`: call `sample()` up to `n` times and return `(answer, calls)`, stopping as soon
# as no other answer could catch up. A `None` sample (unparseable) is a wasted call. Return `(None, n)` if
# there is never an answer.
# %% [starter]
from collections import Counter

def vote(sample, n):
    answers = Counter(sample() for _ in range(n))
    return answers.most_common(1)[0][0], n
# %% [solution]
from collections import Counter

def vote(sample, n):
    counts = Counter()
    for calls in range(1, n + 1):
        a = sample()
        if a is not None:
            counts[a] += 1
        top = counts.most_common(2)
        second = top[1][1] if len(top) > 1 else 0
        if top and top[0][1] > second + (n - calls):
            return top[0][0], calls
    return (counts.most_common(1)[0][0] if counts else None), n
# %% [check]
def script(*answers):
    it = iter(answers)
    return lambda: next(it)
assert vote(script(7, 7, 7, 1, 1), 5) == (7, 3)
assert vote(script(None, None, 2, None, None), 5) == (2, 5)
assert vote(script(None, None, None), 3) == (None, 3)
assert vote(script(1, 2, 2, 2, 9, 9, 9), 5) == (2, 4)
