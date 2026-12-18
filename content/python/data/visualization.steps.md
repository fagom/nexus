## 1
### Figure: figure and axes

Picture a **school notice board**. The board itself is the frame you hang things on; pinned to it are one or more **sheets**, each with its own title, labelled axes and a drawing. You choose the board's size, how many sheets fit on it, and what goes on each. **Matplotlib**, the foundation library for plotting in Python (seaborn, pandas' `.plot()` and many others sit on top of it), works the same way: a **Figure** is the board, and each **Axes** is one sheet, one individual chart with its own x-axis and y-axis.

The caption: *"`fig, ax = plt.subplots()`"*. The picture shows one box: `data`.

### Why plot at all

Numbers in a table hide patterns your eyes find instantly in a picture: a trend, a cluster, an outlier, a seasonal wave, two groups that behave differently. Anscombe's famous quartet is four small datasets with the **same mean, variance and correlation** and four completely different shapes when drawn. So plotting is part of *understanding* data, not decoration, and the habit is: **look before you model**. Equally, a chart is how you **communicate** a result to someone who will not read your code.

```python
import matplotlib.pyplot as plt     # the conventional alias
import numpy as np
import pandas as pd
```

Install with `pip install matplotlib`.

### The object-oriented way: `plt.subplots()`

Matplotlib has two styles. The older "pyplot state machine" style (`plt.plot(x, y)` with a hidden "current" chart) is fine for a quick look, but it gets confusing with several charts. The recommended style makes the objects explicit:

```python
fig, ax = plt.subplots()
print(type(fig).__name__, type(ax).__name__)      # Figure Axes
```

`plt.subplots()` creates a Figure and one Axes and returns both. You then **call methods on `ax`** (`ax.plot`, `ax.set_title`, ...), so it's always clear which chart you're changing.

```python
fig, ax = plt.subplots(figsize=(6, 3))      # size in inches (width, height)
```

Several charts on one figure:

```python
fig, axes = plt.subplots(1, 2, figsize=(8, 3))      # 1 row, 2 columns
print(axes.shape)                                    # (2,)    an array of Axes
left, right = axes
```

With a grid like `plt.subplots(2, 3)` the `axes` array has shape `(2, 3)`; use `axes[row, col]` or `axes.flat` to loop. Options such as `sharex=True` / `sharey=True` give the charts a common scale so they can be compared honestly, and `constrained_layout=True` stops labels overlapping.

### The anatomy of an Axes

```
 Figure (the whole canvas)
 └── Axes (one chart)
      ├── title                ax.set_title(...)
      ├── x-axis and y-axis    ax.set_xlabel(...), ax.set_ylabel(...), ticks, ax.set_xlim(...)
      ├── artists (the data)   lines, bars, bins, points: what plot/bar/hist/scatter create
      ├── legend               ax.legend()
      └── grid, annotations    ax.grid(True), ax.annotate(...)
```

Almost every plotting question is "which of these parts do I change?"

### Where the data comes from

Plotting takes NumPy arrays, lists or pandas columns. The typical pipeline is the whole data module in miniature:

```python
df = pd.DataFrame({
    "day":     pd.date_range("2026-01-01", periods=7, freq="D"),
    "revenue": [42, 38, 45, 60, 71, 95, 88],
})
```

`day` is a real datetime column (the time-series lesson) and `revenue` is numeric, so Matplotlib knows how to place both. Cleaning (missing values, wrong types) comes first; a chart of text-typed numbers is the usual cause of "my axis is in the wrong order" or "all my points are in a row".

### Showing, saving, closing

```python
plt.show()                          # opens a window (scripts) or displays inline (notebooks)
fig.savefig("revenue.png", dpi=150, bbox_inches="tight")     # write a file: png, svg, pdf
plt.close(fig)                      # free the memory
```

In a script, nothing appears until `plt.show()`. On a server (no display), use the non-interactive backend: `import matplotlib; matplotlib.use("Agg")` before importing pyplot, then `savefig`. Each unclosed figure holds memory; a loop that makes thousands of charts must `close` each one or it will slowly eat RAM and Matplotlib will warn after about 20 open figures.

### Reading the diagram

One box: `data`. **A chart begins with data in a known shape, and the figure and axes are the empty canvas you are about to put it on; spending a moment to get the data clean and typed saves every later headache.** Say what `plt.subplots(1, 2)` returns and what the second item's shape is.

### What an interviewer will push on

*"What is the difference between a Figure and an Axes?"* "A Figure is the whole canvas, the window or image, and an Axes is one plot inside it with its own axes, title and data; one figure can hold many axes, and I draw by calling methods such as `ax.plot` on the Axes object."

*"Why prefer `fig, ax = plt.subplots()` over bare `plt.plot`?"* "It makes the target chart explicit, so with several subplots, functions that take an axes argument, or reusable plotting code, there's no ambiguity about the hidden current plot."

> **New words**
> - **Matplotlib:** the core Python plotting library.
> - **Figure:** the whole canvas.
> - **Axes:** one chart inside a figure.
> - **`subplots`:** creates a figure and axes in a grid.
> - **Backend:** the part that renders (window, file).
> - **`savefig` / `dpi`:** save to a file / resolution.
> - **Artist:** any drawn element (line, bar, text).
> - **Inline:** charts displayed inside a notebook.

### Check yourself

**1. What does the first argument pair in `plt.subplots(2, 3)` mean?**
2 rows and 3 columns of axes.

**2. Why call `plt.close(fig)` in a loop that makes many charts?**
Open figures keep using memory.

## 2
### Draw: one call per series

The caption: *"`ax.plot`, `ax.bar`, `ax.hist`, `ax.scatter`"*. The picture adds `plot`: `data → plot`.

### Pick the chart by the question

The first decision is not the code; it's **which question you are answering**. Every chart type exists for a kind of question:

| Question | Chart | Call | Example |
|---|---|---|---|
| How does a value **change over time / an ordered axis**? | **Line** | `ax.plot(x, y)` | Daily revenue |
| How do **categories compare**? | **Bar** | `ax.bar(labels, heights)` / `ax.barh` | Revenue per city |
| How are the values of **one variable distributed**? | **Histogram** | `ax.hist(values, bins=...)` | Order sizes, response times |
| Are **two numeric variables related**? | **Scatter** | `ax.scatter(x, y)` | Price versus quantity |
| What are the **median, spread and outliers** by group? | **Box plot** | `ax.boxplot(groups)` | Latency by region |
| How do **two category dimensions** interact? | **Heatmap** | `ax.imshow(matrix)` | Weekday × hour of orders |
| What **share of a whole**? | **Bar** (stacked or sorted) | Pies are hard to read beyond 2-3 slices | Revenue share |

Choose the chart **after** you know the question, and never because it looks impressive.

### Line: change over an ordered axis

```python
days = np.arange(7)
revenue = np.array([42, 38, 45, 60, 71, 95, 88])

fig, ax = plt.subplots(figsize=(6, 3))
ax.plot(days, revenue, marker="o", label="revenue")
ax.plot(days, revenue.mean() * np.ones(7), linestyle="--", label="average")
```

Each `ax.plot` call adds **one series** (a line); call it again for another, which then appears on the same axes. `marker="o"` marks the actual data points (helpful when there are few), `linestyle="--"` makes the average a dashed reference. `ax.plot(...)` returns a list of line objects (one here). Use lines only when the x-axis is ordered (time, distance); connecting unordered categories with a line suggests a trend that doesn't exist.

### Bar: compare categories

```python
cities = ["Pune", "Delhi", "Mumbai"]
sales = [370, 300, 520]

fig, ax = plt.subplots()
bars = ax.bar(cities, sales)           # vertical bars
ax.bar_label(bars)                     # print each value on its bar
```

Rules for honest bars: **start the y-axis at zero** (a bar's *length* encodes the value, so a truncated axis exaggerates differences), sort by value when categories have no natural order, and use horizontal bars (`ax.barh`) when labels are long. For grouped comparisons, offset two bar calls by half a width or let pandas do it: `df.pivot_table(...).plot.bar()`.

### Histogram: the shape of one variable

```python
rng = np.random.default_rng(0)
values = rng.normal(loc=50, scale=10, size=1000)       # 1,000 numbers around 50

fig, ax = plt.subplots()
counts, edges, patches = ax.hist(values, bins=10)
print(len(counts), len(edges), int(counts.sum()))      # 10 11 1000
```

A histogram cuts the range into **bins** (10 here, hence 11 edges) and counts how many values fall in each, so the 10 counts add up to the 1,000 values. The *bin count is a choice*: too few bins hides structure, too many produces noise; try 10, 30 and `bins="auto"`. Histograms show **skew** (a long tail of a few huge orders), **multiple peaks** (two customer groups hiding in one column) and **outliers**, all things a mean alone conceals. For comparing groups, plot densities (`density=True`) or use box plots.

### Scatter: relationships

```python
fig, ax = plt.subplots()
ax.scatter(price, qty, alpha=0.6, s=20)       # alpha: transparency; s: marker size
```

Use `alpha` when points overlap, colour by a third variable with `c=category_codes`, and size by a fourth with `s=...` (sparingly). A scatter reveals correlation, clusters and outliers. It **does not prove causation**; say "related to", not "causes".

### Plotting straight from pandas

For quick looks, pandas wraps Matplotlib:

```python
df.plot(x="day", y="revenue", kind="line")      # returns an Axes you can keep customising
df["revenue"].plot.hist(bins=5)
df.groupby("city")["amount"].sum().plot.bar()
ax = df.plot(x="day", y="revenue"); ax.set_title("Revenue")
```

Because the return value is an Axes, everything in this lesson (`set_title`, `legend`, `savefig`) still applies. For statistical plots with less code (grouped boxes, regression lines, faceting), **seaborn** builds on the same objects.

### Several series, one call each

```python
fig, ax = plt.subplots()
for city, group in df.groupby("city"):
    ax.plot(group["day"], group["revenue"], label=city)       # one line per city
ax.legend()
```

The loop-per-series pattern is why tidy, long data (the merging lesson) is the natural input: group by the category, draw one artist each, label it.

### Colours and style that help, not decorate

| Do | Don't |
|---|---|
| Use **one colour** for one series and emphasise the one that matters (grey the rest) | Rainbow palettes for ordered data |
| Check colour-blind safety (avoid red-green pairs; use a CVD-safe palette) | Rely on colour alone to tell series apart; vary line style or label directly |
| Keep a consistent colour for the same entity across charts | Change a city's colour from chart to chart |
| Remove clutter: heavy gridlines, 3-D, shadows | 3-D bars, exploded pies |
| Use `ax.set_ylim(bottom=0)` for bars | Truncate a bar axis to make a small gap look big |

### A note on scale and fairness

A chart is a claim. Cut the axis, compress the time range or choose a favourable bin width and the same data tells a different story. Show the full range for bars, label units (₹ thousands, milliseconds), and mention the sample size. A reader who trusts your charts once will ask for them again.

### Reading the diagram

Two boxes: `data` and `plot`, joined by an arrow. **The arrow is the choice of chart type: line, bar, histogram or scatter are different ways of mapping the same data to marks, and the right one is decided by the question being asked, not the other way round.** Say which chart you'd use to show how order values are spread, and which to compare four cities.

### What an interviewer will push on

*"How do you choose a chart type?"* "From the question: lines for change over an ordered axis, bars for comparing categories starting at zero, histograms or box plots for the distribution of one variable, scatter plots for the relationship between two numeric variables, and heatmaps for two categorical dimensions."

*"What makes a chart misleading?"* "Truncated bar axes, cherry-picked ranges or bin widths, unlabelled units, dual axes that imply correlation, 3-D effects and colour-only encodings; I start bars at zero, label units and sample sizes, and keep scales comparable across panels."

> **New words**
> - **Series:** one set of values drawn as a line, bars or points.
> - **Bin:** an interval counted in a histogram.
> - **Histogram:** counts of values per bin.
> - **Scatter plot:** points showing two variables.
> - **Box plot:** median, quartiles and outliers.
> - **`alpha`:** transparency of marks.
> - **Reference line:** a line for context (average, target).
> - **Seaborn:** a statistical plotting library built on Matplotlib.

### Check yourself

**1. Why must bar charts start at zero?**
Bar length encodes the value, so a truncated axis exaggerates differences.

**2. A histogram of 1,000 values with 10 bins has how many bin edges and what do the counts sum to?**
11 edges; the counts sum to 1,000.

## 3
### Explain: title, labels, legend

The caption: *"A chart without labels answers nothing."* The picture's last box: `chart`.

### A chart must stand alone

Imagine the chart pasted into a message with no explanation. Can a stranger tell *what* is measured, *in what units*, *over what period*, *which line is which*, and *what to notice*? A drawing with no title or axis labels is a puzzle, not a result. These few lines turn a plot into a message:

```python
fig, ax = plt.subplots(figsize=(7, 3.5))
ax.plot(days, revenue, marker="o", label="Daily revenue")
ax.axhline(revenue.mean(), linestyle="--", color="grey", label=f"Average ({revenue.mean():.1f})")

ax.set_title("Revenue rises through the week and peaks on Saturday")
ax.set_xlabel("Day of week (Mon = 0)")
ax.set_ylabel("Revenue (₹ thousands)")
ax.legend()
ax.grid(alpha=0.3)
fig.tight_layout()
```

With the week's data `[42, 38, 45, 60, 71, 95, 88]` the average is 62.7 (439 ÷ 7 = 62.71) and the peak is 95 on day 5. The checklist embodied here:

| Element | Call | What it must say |
|---|---|---|
| **Title** | `ax.set_title(...)` | The takeaway or the subject, ideally the insight ("peaks on Saturday") rather than "Revenue" |
| **Axis labels** | `set_xlabel`, `set_ylabel` | **What and in what unit**: "Revenue (₹ thousands)", "Latency (ms)" |
| **Legend** | `ax.legend()` | Which colour or style is which series; skip it if there is one series and the title covers it |
| **Reference lines** | `axhline`, `axvline` | Targets, averages, thresholds, launch dates |
| **Annotations** | `ax.annotate("peak", xy=(5, 95), xytext=(3.2, 92), arrowprops={"arrowstyle": "->"})` | Point the eye at the event that explains the shape |
| **Ticks** | `ax.set_xticks(...)`, `set_xticklabels([...])`, `ax.tick_params(axis="x", rotation=45)` | Readable, meaningful tick labels (weekday names instead of 0 to 6) |
| **Grid** | `ax.grid(alpha=0.3)` | Light, to help reading values; never loud |
| **Limits** | `ax.set_ylim(bottom=0)` | A fair starting point |

Writing labels is cheap; the real work is deciding what the single most important message is and making it the title.

### Weekday names instead of numbers

```python
names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
ax.set_xticks(days)
ax.set_xticklabels(names)
```

For real dates on the x-axis, give Matplotlib actual datetimes and it picks sensible ticks; format them with `matplotlib.dates.DateFormatter("%d %b")` and rotate with `fig.autofmt_xdate()`.

### Several panels telling one story

```python
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.5), sharey=False)

ax1.plot(days, revenue, marker="o")
ax1.set_title("Revenue by day")
ax1.set_xlabel("Day"); ax1.set_ylabel("₹ thousands")

ax2.hist(revenue, bins=4)
ax2.set_title("How revenue values are spread")
ax2.set_xlabel("₹ thousands"); ax2.set_ylabel("Number of days")

fig.suptitle("Week of 1 January 2026", y=1.02)
fig.tight_layout()
fig.savefig("week.png", dpi=150, bbox_inches="tight")
```

`fig.suptitle` titles the whole figure; `tight_layout()` (or `constrained_layout=True` at creation) fixes overlapping labels. When panels show the **same quantity**, use `sharey=True` so the eye can compare heights; when they show different quantities, don't.

### Dual axes: a warning

`ax.twinx()` puts a second y-axis on the same chart (revenue and temperature, say). It is easy to **manufacture a correlation** by choosing the two scales, so use it rarely and colour each axis to match its line; often two stacked small charts with a shared x-axis are clearer.

### Accessibility and reuse

- **Alt text and caption** when the chart goes into a document: say the finding in words
- Fonts large enough for a slide or a phone: `plt.rcParams.update({"font.size": 12})`
- Use **styles** for consistency: `plt.style.use("seaborn-v0_8-whitegrid")` or your team's own `.mplstyle` file
- Save vector formats (`.svg`, `.pdf`) for print and slides, `.png` at 150 to 300 dpi for web
- Wrap your standard look in a small function so every chart in a report matches:

```python
def line_chart(x, y, title, xlabel, ylabel):
    fig, ax = plt.subplots(figsize=(7, 3.5))
    ax.plot(x, y, marker="o")
    ax.set_title(title); ax.set_xlabel(xlabel); ax.set_ylabel(ylabel)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    return fig, ax
```

### A worked example, from table to message

Take the grouped sales of the earlier lessons (₹: Pune 370, Delhi 300, unknown city 80). The honest chart is a bar chart, sorted, starting at zero, labelled:

```python
by_city = pd.Series({"Pune": 370, "Delhi": 300, "Unknown": 80}).sort_values()
fig, ax = plt.subplots(figsize=(5, 2.5))
bars = ax.barh(by_city.index, by_city.values)
ax.bar_label(bars)
ax.set_title("Pune leads; 80 of ₹750 has no city on record")
ax.set_xlabel("Revenue (₹)")
fig.tight_layout()
```

The title carries two findings at once (Pune is the biggest, and about 11% of revenue, 80 ÷ 750 = 10.7%, is missing its city), and the 'Unknown' bar is kept visible instead of dropped, the same principle as `dropna=False` in the groupby lesson. A reader sees a data-quality problem that a table would bury.

### Plots as part of testing and monitoring

Charts also catch bugs: plot a model's predictions against truth, the distribution of an input before and after a change, latency over time per deploy. In the observability module you'll chart cost and latency per call; the habit is identical: labelled axes with units, the average or target as a reference line, and one clear message.

### Common mistakes

| Mistake | Fix |
|---|---|
| No title, labels or units | Write them first, before styling |
| Overlapping tick labels | Rotate (`rotation=45`), shorten, or use horizontal bars |
| Too many series (spaghetti) | Highlight one, grey the rest, or small multiples |
| Legend covering data | `ax.legend(loc="upper left", frameon=False)` or move outside |
| Using `plt.plot` after creating subplots | Call methods on the intended `ax` |
| Forgetting to `close` figures in loops | `plt.close(fig)` |
| Telling the story in a caption only | Put the takeaway in the title |

### The whole answer, in one minute

> "In Matplotlib a Figure is the canvas and an Axes is one chart, and I use the explicit `fig, ax = plt.subplots()` style so each call targets a known chart. I choose the type from the question: lines for ordered change, bars for comparing categories starting at zero, histograms or box plots for distribution, scatter for relationships, heatmaps for two categorical dimensions, drawing one call per series on clean, correctly typed data. A chart must stand alone, so every one gets a title that states the takeaway, axis labels with units, a legend for multiple series, reference lines or annotations for the key event, readable ticks and a light grid, with shared scales when panels are compared, no 3-D or truncated bars, then `tight_layout`, `savefig` at a suitable dpi and `close`. Because a chart is a claim, I keep scales honest and show the data-quality problems such as the unknown-city bar instead of hiding them."

### Reading the diagram

Three boxes: `data`, `plot` and `chart`. **The plot is only the middle step; the last box is the finished chart, the one with a title that states the finding, labelled axes with units and a legend, because that is the version that can be handed to someone else.** Say which three labels a stranger needs before they can read a chart, and what a good title says.

### What an interviewer will push on

*"What do you put on every chart you share?"* "A title that states the takeaway, axis labels with units, a legend when there are several series, a fair axis range, and annotations or reference lines for the event that explains the pattern; the chart should be understandable without the surrounding text."

*"When is a dual-axis chart a bad idea?"* "Almost always when it implies a relationship, because the two scales can be chosen to make any two series look correlated; I prefer two aligned panels sharing the x-axis, or I colour each axis to match its series and note the scales clearly."

> **New words**
> - **Title / axis label / legend:** the words that make a chart readable.
> - **Reference line:** a line for a target or average.
> - **Annotation:** text and arrow pointing at a point.
> - **`tight_layout`:** adjusts spacing to avoid overlap.
> - **Shared axis:** panels using the same scale.
> - **Dual axis (`twinx`):** two y-axes on one chart.
> - **Small multiples:** a grid of similar mini charts.
> - **Colour-blind safe palette:** colours distinguishable by everyone.

### Check yourself

**1. What should a chart title ideally contain?**
The takeaway or subject, such as "Revenue peaks on Saturday", not just a variable name.

**2. What share of the ₹750 total is the ₹80 with no city?**
80 ÷ 750 = 10.7%.
