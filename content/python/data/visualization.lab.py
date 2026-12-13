# %% [lab] 20 | Charts that answer a question
# %%
import numpy as np, matplotlib.pyplot as plt

rng = np.random.default_rng(1)
latency = rng.lognormal(mean=4, sigma=0.5, size=2000)
fig, (a, b) = plt.subplots(1, 2, figsize=(9, 3))
a.hist(latency, bins=50); a.set_title("Latency (ms)")
b.hist(np.log10(latency), bins=50); b.set_title("log10 latency")
plt.show()
round(latency.mean()), round(np.percentile(latency, 99))
# %% [task] Compare services
# Write `plot_p99(data)` where `data` maps service name to a list of latencies. Return a Matplotlib
# `Axes` with one bar per service showing its p99, sorted highest first, with a y label.
# %% [starter]
def plot_p99(data):
    fig, ax = plt.subplots()
    return ax

plot_p99({"api": [1, 2, 3], "db": [10, 20, 30]});
# %% [solution]
def plot_p99(data):
    p99 = sorted(((np.percentile(v, 99), k) for k, v in data.items()), reverse=True)
    fig, ax = plt.subplots()
    ax.bar([k for _, k in p99], [v for v, _ in p99])
    ax.set_ylabel("p99 latency (ms)")
    return ax

plot_p99({"api": [1, 2, 3], "db": [10, 20, 30]});
# %% [check]
ax = plot_p99({"a": [1] * 10, "b": [5] * 10, "c": [3] * 10})
ax.figure.canvas.draw()
assert [t.get_text() for t in ax.get_xticklabels()] == ["b", "c", "a"], "Sort by p99, highest first"
assert [round(p.get_height()) for p in ax.patches] == [5, 3, 1]
assert ax.get_ylabel(), "Label the y axis"
