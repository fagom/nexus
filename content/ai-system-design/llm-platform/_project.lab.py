# %% [lab] 60 | Project: a mini LLM platform
# Admission, scheduling and accounting for many teams. All numbers are simulated.
# %%
requests = [{"team": t, "tokens": n} for t, n in
            [("a", 400), ("a", 400), ("a", 400), ("b", 100), ("b", 100), ("c", 900)]]
len(requests)
# %% [task] Admission by token budget
# Write `admit(requests, limits)` returning `(accepted, rejected)`: accept in order while the team's total
# tokens stay within `limits[team]`.
# %% [starter]
def admit(requests, limits):
    return requests, []
# %% [solution]
def admit(requests, limits):
    used, ok, no = {}, [], []
    for r in requests:
        if used.get(r["team"], 0) + r["tokens"] <= limits.get(r["team"], 0):
            used[r["team"]] = used.get(r["team"], 0) + r["tokens"]
            ok.append(r)
        else:
            no.append(r)
    return ok, no
# %% [check]
ok, no = admit(requests, {"a": 800, "b": 1000})
assert [r["team"] for r in ok] == ["a", "a", "b", "b"] and len(no) == 2
# %% [task] Fair scheduling
# Write `fair_order(requests)`: repeatedly take the next request of the team that has been served the fewest
# tokens so far (ties: team name), keeping each team's own order.
# %% [starter]
def fair_order(requests):
    return list(requests)
# %% [solution]
def fair_order(requests):
    queues = {}
    for r in requests:
        queues.setdefault(r["team"], []).append(r)
    served, out = dict.fromkeys(queues, 0), []
    while queues:
        team = min(queues, key=lambda t: (served[t], t))
        r = queues[team].pop(0)
        served[team] += r["tokens"]
        out.append(r)
        if not queues[team]:
            del queues[team]
    return out
# %% [check]
order = [r["team"] for r in fair_order(requests)]
assert order == ["a", "b", "c", "b", "a", "a"], order
# %% [task] The bill
# Write `bill(requests, price_per_million)` returning `{team: cost}`.
# %% [starter]
def bill(requests, price_per_million):
    return {}
# %% [solution]
def bill(requests, price_per_million):
    out = {}
    for r in requests:
        out[r["team"]] = out.get(r["team"], 0) + r["tokens"] * price_per_million / 1e6
    return out
# %% [check]
b = bill(requests, 10)
assert abs(b["a"] - 0.012) < 1e-12 and abs(b["c"] - 0.009) < 1e-12 and set(b) == {"a", "b", "c"}
