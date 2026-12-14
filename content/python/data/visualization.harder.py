# %% [task] Harder: chart data that does not mislead
# Write `chart_data(samples, minimum=20)` where `samples` maps a group to a list of latencies (may hold
# `None`). Return rows `(group, n, median, p95)` sorted by median descending, leaving out groups with fewer
# than `minimum` real values. Use `numpy.percentile`.
# %% [starter]
def chart_data(samples, minimum=20):
    return [(g, len(v), sum(x or 0 for x in v) / max(len(v), 1), max((x or 0 for x in v), default=0)) for g, v in samples.items()]
# %% [solution]
import numpy as np

def chart_data(samples, minimum=20):
    rows = []
    for group, values in samples.items():
        real = [v for v in values if v is not None]
        if len(real) >= minimum:
            rows.append((group, len(real), float(np.median(real)), float(np.percentile(real, 95))))
    return sorted(rows, key=lambda r: (-r[2], r[0]))
# %% [check]
samples = {"a": list(range(1, 101)) + [None] * 5, "b": [500] * 30, "tiny": [9999] * 3, "empty": []}
rows = chart_data(samples)
assert [r[0] for r in rows] == ["b", "a"], rows
assert rows[1][1] == 100 and rows[1][2] == 50.5 and round(rows[1][3], 2) == 95.05
