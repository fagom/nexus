# %% [lab] 40 | Cache arithmetic
# %%
usage_first = {"input_tokens": 50, "cache_creation_input_tokens": 2000, "cache_read_input_tokens": 0, "output_tokens": 300}
usage_next = {"input_tokens": 60, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 2000, "output_tokens": 280}
print(usage_first["cache_creation_input_tokens"])
# %% [task] Price a request
# Write `usage_cost(usage, in_price, out_price, write_mult=1.25, read_mult=0.1)`. Prices are dollars per million tokens. Normal input
# (`input_tokens`) costs `in_price`, cache writes cost `in_price * write_mult`, cache reads cost `in_price * read_mult`, and `output_tokens` cost `out_price`.
# Missing usage keys count as 0. Return the dollar cost rounded to 6 decimals.
# %% [starter]
def usage_cost(usage, in_price, out_price, write_mult=1.25, read_mult=0.1):
    return 0.0
# %% [hint]
# Sum the four parts in tokens times price, then divide by 1,000,000.
# %% [solution]
def usage_cost(usage, in_price, out_price, write_mult=1.25, read_mult=0.1):
    g = lambda k: usage.get(k, 0)
    total = (g("input_tokens") * in_price
             + g("cache_creation_input_tokens") * in_price * write_mult
             + g("cache_read_input_tokens") * in_price * read_mult
             + g("output_tokens") * out_price)
    return round(total / 1_000_000, 6)
# %% [check]
assert usage_cost(usage_first, 4.0, 20.0) == round((50*4 + 2000*4*1.25 + 300*20) / 1e6, 6)
assert usage_cost(usage_next, 4.0, 20.0) == round((60*4 + 2000*4*0.1 + 280*20) / 1e6, 6)
assert usage_cost({"input_tokens": 1000}, 2.0, 10.0) == 0.002
assert usage_cost({}, 2.0, 10.0) == 0.0
assert usage_cost({"cache_read_input_tokens": 1000}, 4.0, 20.0, read_mult=0.05) == 0.0002
uncached = usage_cost({"input_tokens": 2060, "output_tokens": 280}, 4.0, 20.0)
assert usage_cost(usage_next, 4.0, 20.0) < uncached, "a hit is cheaper than sending the same tokens uncached"
# %% [task] Read the cache report
# Write `cache_report(usages)` returning `(statuses, hit_rate)`. For each usage the status is `"partial"` when both `cache_creation_input_tokens` and `cache_read_input_tokens` are above 0,
# `"write"` when only creation is, `"hit"` when only reads are, otherwise `"uncached"`. The hit rate is total cache reads divided by total input
# (`input_tokens` + creation + reads) across all requests, rounded to 3 decimals, and 0.0 when there is no input.
# %% [starter]
def cache_report(usages):
    return ([], 0.0)
# %% [hint]
# Missing keys count as 0. Sum the three input fields over every usage for the rate.
# %% [solution]
def cache_report(usages):
    statuses, reads, total = [], 0, 0
    for u in usages:
        w, r, i = u.get("cache_creation_input_tokens", 0), u.get("cache_read_input_tokens", 0), u.get("input_tokens", 0)
        statuses.append("partial" if w and r else "write" if w else "hit" if r else "uncached")
        reads += r
        total += i + w + r
    return (statuses, round(reads / total, 3) if total else 0.0)
# %% [check]
assert cache_report([usage_first, usage_next, usage_next]) == (["write", "hit", "hit"], round(4000 / (2050 + 2060 + 2060), 3))
assert cache_report([{"input_tokens": 900}]) == (["uncached"], 0.0)
assert cache_report([{"cache_creation_input_tokens": 10, "cache_read_input_tokens": 90}])[0] == ["partial"]
assert cache_report([]) == ([], 0.0)
