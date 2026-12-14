# %% [task] Harder: percentiles from a stream
# Write `latency_report(requests)`: each is `(sent, [token_times])`. Return `(p95_first, p95_per_token)`
# with the nearest-rank method: time to first token, and the gap between later tokens pooled together.
# Requests with no tokens count in neither; return `None` for an empty measure.
# %% [starter]
def latency_report(requests):
    firsts = [t[0] - s for s, t in requests]
    return sum(firsts) / len(firsts), None
# %% [solution]
import math

def latency_report(requests):
    def p95(values):
        values = sorted(values)
        return values[math.ceil(0.95 * len(values)) - 1] if values else None
    firsts = [t[0] - s for s, t in requests if t]
    gaps = [b - a for _, t in requests for a, b in zip(t, t[1:])]
    return p95(firsts), p95(gaps)
# %% [check]
reqs = [(0, [i, i + 2, i + 3]) for i in range(1, 101)] + [(0, [])]
assert latency_report(reqs) == (95, 2)
assert latency_report([(5, [6])]) == (1, None)
assert latency_report([]) == (None, None)
