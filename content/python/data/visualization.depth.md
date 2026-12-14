## Choose by question

Lines show change over time, bars compare categories, histograms and box plots show distributions, and scatter plots show relationships. A pie with more than a few slices is hard to read. If the reader needs exact values, use a table.

## Matplotlib's model

A figure holds axes; each axes holds the data marks, labels and legend. Using `fig, ax = plt.subplots()` and calling methods on `ax` is clearer than the global state style, particularly with several panels. Save with `fig.savefig` and close figures in long-running programs.

## Avoiding misleading charts

Bars must start at zero, because length is what is compared. Lines may use a narrower range if it is labelled. Two vertical axes invite false correlations. Averages hide spread; show the distribution or percentiles. State the sample size and the period.

## Readability

Label axes with units, title with the finding, sort categories by value and remove decoration that carries no information. Choose colour-blind-safe palettes and do not rely on colour alone: use direct labels, markers or line styles. Large point clouds need transparency, binning or sampling.

## Worked example: a latency chart

```python
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

def latency_chart(days, samples, target_ms, path):
    """samples: one array of request latencies per day."""
    p50 = [np.percentile(s, 50) for s in samples]
    p99 = [np.percentile(s, 99) for s in samples]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(days, p50, label="median", marker="o")
    ax.plot(days, p99, label="99th percentile", marker="s", linestyle="--")
    ax.axhline(target_ms, color="grey", linewidth=1)
    ax.set_ylabel("latency (ms)")
    ax.set_ylim(bottom=0)
    ax.set_title("Request latency by day, against target")
    ax.legend(frameon=False)
    fig.autofmt_xdate()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
```

The chart shows the typical and the slow request together; a mean would hide the tail. The target line lets a reader judge without remembering a number. Markers and line styles distinguish the series without colour. The `Agg` backend draws without a screen, as a server requires, and closing the figure frees its memory.

## Reviewing a chart

Ask what decision the reader will make and whether the chart shows the thing that decides it. Check the axis baseline, the units, the period and the number of observations behind each mark. Look at the data table behind it for one or two points and confirm they appear where expected; a wrong aggregation is far more common than a wrong plotting call. Try reading it in greyscale and at the size it will really be viewed. Then remove one element at a time and see whether anything is lost. For recurring dashboards, delete panels nobody acts on, since every extra chart makes the important one harder to find.

## Decisions and trade-offs

- **Static image or interactive?** Images are simple and archivable; interactivity helps exploration.
- **Library:** Matplotlib for control, seaborn for statistical defaults, Plotly for the browser.
- **Linear or log scale?** Log reveals ratios over wide ranges and confuses readers who do not expect it.
- **Detail or summary?** Dashboards need the few numbers that drive action.

## How it fails

- A truncated axis turning a 1% change into a cliff.
- Averages of percentiles, which are not percentiles of anything.
- Thousands of overlapping points hiding where most of the data lies.
- Figures never closed, so a report server slowly exhausts memory.
- A missing period drawn as a straight line across the gap, implying data existed.

## In production

Generate charts from versioned code with the data period and source noted on them. Test the data preparation rather than the pixels. Provide alternative text or a data table for readers who cannot see the image. Be careful with aggregated views of small groups, which can reveal individuals; suppress cells below a minimum count.

## Debugging it

An empty or strange plot usually comes down to types, such as numbers stored as text being drawn as categories, or unsorted dates producing a line that zigzags. Figures that accumulate marks across runs were never closed. Plot a few rows first and compare them with the table.

## Testing it

Do not compare pixels. Put the data preparation in a function and test that, then check a few properties of the figure if needed: labels present, the right number of series, axis starting where it should.

## Interview follow-ups

**Which chart for which question?** Lines for change over time, bars for comparing categories, histograms or box plots for distributions, scatter plots for relationships.

**Why start bars at zero?** Their length encodes the value, so a cut axis exaggerates differences. A line chart may use another baseline if labelled.

**How do you show a skewed latency distribution?** Percentiles over time, not the mean, with a log scale if the range is wide.

**What about colour?** Do not rely on it alone; use labels or line styles so the chart still reads in grey and for colour-blind readers.

Say what the chart is for in its title, give units on the axes, and state the time range and the source. A reader should not need you in the room to interpret it, and you should be able to regenerate it from code next month.

## Check yourself

Take one chart you use at work and name the question it answers, the unit on each axis and one way a reader could be misled by it.
