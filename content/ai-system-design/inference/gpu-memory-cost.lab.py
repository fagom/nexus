# %% [lab] 35 | From model size to cost per million tokens
# Prices and speeds here are made up for practice.
# %%
def weights_gb(params_billions, bytes_per_param):
    return params_billions * bytes_per_param

weights_gb(70, 2), weights_gb(70, 1)
# %% [task] Size and price a deployment
# Write `gpus_needed(params_b, bytes_per, kv_gb, gpu_gb=80, usable=0.9)` and
# `cost_per_million(gpus, gpu_hour_price, tokens_per_second, utilisation)`.
# %% [starter]
def gpus_needed(params_b, bytes_per, kv_gb, gpu_gb=80, usable=0.9):
    return 1

def cost_per_million(gpus, gpu_hour_price, tokens_per_second, utilisation):
    return 0.0
# %% [solution]
import math

def gpus_needed(params_b, bytes_per, kv_gb, gpu_gb=80, usable=0.9):
    return math.ceil((params_b * bytes_per + kv_gb) / (gpu_gb * usable))

def cost_per_million(gpus, gpu_hour_price, tokens_per_second, utilisation):
    return gpus * gpu_hour_price / (tokens_per_second * utilisation * 3600) * 1e6
# %% [check]
assert gpus_needed(70, 2, 40) == 3 and gpus_needed(70, 1, 0) == 1
assert abs(cost_per_million(2, 3.6, 1000, 1.0) - 2.0) < 1e-9
assert abs(cost_per_million(2, 3.6, 1000, 0.5) - 4.0) < 1e-9, "Idle GPUs still cost money"
