# %% [lab] 25 | Prefill, decode and latency
# A simulation with made-up hardware speeds.
# %%
PREFILL_TPS, DECODE_TPS = 5000, 50

def timeline(prompt_tokens, output_tokens):
    first = prompt_tokens / PREFILL_TPS
    return first, first + output_tokens / DECODE_TPS

timeline(2000, 200)
# %% [task] The metrics people ask about
# Write `metrics(prompt, output)` returning `{"ttft": seconds, "tpot": seconds per output token after the
# first, "total": seconds}`. The first token arrives at the end of prefill.
# %% [starter]
def metrics(prompt, output):
    return {"ttft": 0, "tpot": 0, "total": 0}
# %% [solution]
def metrics(prompt, output):
    ttft = prompt / PREFILL_TPS
    tpot = 1 / DECODE_TPS
    return {"ttft": ttft, "tpot": tpot, "total": ttft + tpot * max(output - 1, 0)}
# %% [check]
m = metrics(10_000, 101)
assert abs(m["ttft"] - 2.0) < 1e-9 and abs(m["tpot"] - 0.02) < 1e-9 and abs(m["total"] - 4.0) < 1e-9, m
assert metrics(100, 1)["total"] == metrics(100, 1)["ttft"]
