### What this is about
A chart should answer a question. "Which service is slowest for the unlucky 1% of requests?" needs percentiles, sorted bars and a labelled axis, not an average.

### What you need to know
- Latency is skewed: the mean hides the **tail**.
- **p99** is the value 99% of requests stay under: `np.percentile(values, 99)`.
- `fig, ax = plt.subplots()`, `ax.bar(names, heights)`, `ax.set_ylabel(...)`.
- A statistic from a handful of samples is noise.

### What you'll do
Run the first cell to see the same latencies on two scales. Then do both tasks.

## Task 1
Write `plot_p99(data)`, `data` being `{service: [latencies]}`. Draw one bar per service showing its p99, highest first, label the y axis and **return the `Axes`**.

## Task 2
Write `chart_data(samples, minimum=20)` returning the rows a chart would use: `(group, n, median, p95)`.
- Ignore `None` values.
- Leave out groups with fewer than `minimum` real values.
- Sort by median, largest first.
