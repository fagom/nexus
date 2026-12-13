# %% [lab] 25 | Lazy pipelines
# %%
def numbers():
    n = 0
    while True:
        print("producing", n)
        yield n
        n += 1

from itertools import islice
evens = (n for n in numbers() if n % 2 == 0)
list(islice(evens, 3))
# %%
from itertools import accumulate, batched
list(batched("abcdefg", 3)), list(accumulate([3, 1, 4, 1]))
# %% [task] A moving average stream
# Write the generator `moving_average(values, k)` yielding the average of the last `k` values, starting
# once `k` values have arrived. It must work on an endless input.
# %% [starter]
def moving_average(values, k):
    yield from values
# %% [hint]
# `collections.deque(maxlen=k)` keeps exactly the last `k`.
# %% [solution]
from collections import deque

def moving_average(values, k):
    window = deque(maxlen=k)
    for v in values:
        window.append(v)
        if len(window) == k:
            yield sum(window) / k
# %% [check]
from itertools import count, islice
assert list(moving_average([1, 2, 3, 4], 2)) == [1.5, 2.5, 3.5]
assert list(islice(moving_average(count(), 3), 3)) == [1, 2, 3], "It must not read the whole input first"
assert list(moving_average([1], 2)) == []
