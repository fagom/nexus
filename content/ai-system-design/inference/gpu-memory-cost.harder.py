# %% [task] Harder: size the fleet, with failures
# Write `gpus(peak_tokens_per_s, per_gpu, utilisation, spares)`: the whole number of GPUs to serve the
# peak at that utilisation plus `spares` extra. Raise `ValueError` for non-positive throughput or a
# utilisation outside (0, 1].
# %% [starter]
def gpus(peak_tokens_per_s, per_gpu, utilisation, spares):
    return int(peak_tokens_per_s / per_gpu)
# %% [solution]
import math

def gpus(peak_tokens_per_s, per_gpu, utilisation, spares):
    if per_gpu <= 0 or not 0 < utilisation <= 1:
        raise ValueError("bad input")
    return math.ceil(peak_tokens_per_s / (per_gpu * utilisation)) + spares
# %% [check]
assert gpus(10_000, 1500, 0.7, 2) == 12
assert gpus(0, 1500, 0.7, 1) == 1
for bad in ((1, 0, 0.5, 0), (1, 10, 1.5, 0), (1, 10, 0, 0)):
    try:
        gpus(*bad)
        raise AssertionError(bad)
    except ValueError:
        pass
