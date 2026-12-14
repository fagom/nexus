# %% [task] Harder: documents that disagree
# Write `current(facts, today)`: facts are `(key, value, valid_from, source_rank)`. For each key return the
# value in force today with the latest `valid_from`, the lower `source_rank` winning a tie. Future facts
# are ignored.
# %% [starter]
def current(facts, today):
    return {k: v for k, v, _, _ in facts}
# %% [solution]
def current(facts, today):
    best = {}
    for key, value, valid, rank in facts:
        if valid <= today and (key not in best or (valid, -rank) > best[key][0]):
            best[key] = ((valid, -rank), value)
    return {k: v for k, (_, v) in best.items()}
# %% [check]
facts = [("fee", 10, "2025-01-01", 1), ("fee", 12, "2026-01-01", 2), ("fee", 99, "2027-01-01", 1),
         ("fee", 11, "2026-01-01", 1), ("sla", "2d", "2024-05-01", 3)]
assert current(facts, "2026-06-01") == {"fee": 11, "sla": "2d"}
assert current(facts, "2025-06-01") == {"fee": 10, "sla": "2d"}
assert current(facts, "2020-01-01") == {}
