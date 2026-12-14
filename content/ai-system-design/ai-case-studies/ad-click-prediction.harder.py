# %% [task] Harder: is it calibrated?
# Write `calibration(labels, scores, bins=10)`: for each non-empty equal-width bin of predicted
# probability return `(mean_score, click_rate, count)`. A score of exactly 1.0 belongs to the last bin.
# Raise `ValueError` for different lengths or a score outside 0 to 1.
# %% [starter]
def calibration(labels, scores, bins=10):
    return [(sum(scores) / len(scores), sum(labels) / len(labels), len(labels))]
# %% [solution]
def calibration(labels, scores, bins=10):
    if len(labels) != len(scores) or any(not 0 <= s <= 1 for s in scores):
        raise ValueError("bad input")
    groups = {}
    for y, s in zip(labels, scores):
        groups.setdefault(min(int(s * bins), bins - 1), []).append((s, y))
    return [(sum(s for s, _ in g) / len(g), sum(y for _, y in g) / len(g), len(g)) for _, g in sorted(groups.items())]
# %% [check]
out = calibration([0, 0, 1, 1], [0.1, 0.12, 0.9, 1.0], bins=5)
assert len(out) == 2 and out[0][2] == 2 and out[0][1] == 0 and abs(out[1][0] - 0.95) < 1e-9
assert calibration([], []) == []
for bad in (([1], []), ([1], [1.2])):
    try:
        calibration(*bad)
        raise AssertionError(bad)
    except ValueError:
        pass
