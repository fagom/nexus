---
title: One picture, one statement
level: beginner
minutes: 10
summary: "A chart without labels answers nothing. Which kind of chart belongs to which question, how a picture works without an explanation, and how it lies without you wanting it to."
outcomes:
  - Choose a chart by its question
  - Work with Figure and Axes
  - Draw a chart that stands on its own
  - Recognise misleading charts
key_points:
  - First the question, then the kind of chart.
  - "fig, ax = plt.subplots(). Then everything on ax."
  - The title says the statement, not the topic.
  - Bars begin at zero. Always.
  - Grey for everything that isn't the point.
references:
  - {kind: docs, title: "Quick start guide", url: "https://matplotlib.org/stable/users/explain/quick_start.html", source: Matplotlib, minutes: 20, why: "The parts of a figure, and why you work with ax."}
  - {kind: docs, title: "Matplotlib cheatsheets", url: "https://matplotlib.org/cheatsheets/", source: Matplotlib, minutes: 5, why: "Two pages for the wall."}
  - {kind: course, title: "Fundamentals of Data Visualization", url: "https://clauswilke.com/dataviz/", source: Claus O. Wilke, minutes: 90, why: "The best free book on it. Many pictures marked \"bad\", \"ugly\", \"wrong\", with reasons."}
  - {kind: article, title: "From Data to Viz", url: "https://www.data-to-viz.com/", source: "Holtz, Healy", minutes: 10, why: "A decision tree. What data do you have? Then these charts are possible."}
interview:
  - q: Which chart for which question?
    level: beginner
    a: "Development over time, line. Comparison of categories, bars, sorted, from zero. Distribution of one quantity, histogram, or box plots side by side for several groups. Relationship of two quantities, scatter plot. Shares, usually bars too, a pie only for two or three parts. If there are more than about five lines, I highlight one and make the rest grey, or draw small charts next to each other."
  - q: How would you know that a chart is misleading?
    level: intermediate
    a: "I look at the axes first. Bars that don't begin at zero, two y-axes whose scales were chosen freely, a cut-out period, cumulative values that can only rise, uneven time steps. Then the reference, absolute numbers without population size. And whether the number of cases is given, 50 percent of 4 isn't the same as of 4,000."
---
A notice board in a school. Pinned to it: a sheet with a drawing, a title, labelled axes. You go past. Do you understand it **without anybody explaining it**?

That's the yardstick for every chart. It'll be forwarded, and you won't be there.

## First the question

:::compare
title: What do you want to show?
tabs:
  - label: How does it change?
    text: |
      **Line.** Time on the x-axis.
  - label: Which is larger?
    text: |
      **Bars.** Sorted by size. For long names lying down (`barh`).
  - label: How's it spread?
    text: |
      **Histogram.** Average age 35 can mean: everyone's 35, or half are 10 and half are 60. Only the picture shows that.
  - label: Is it connected?
    text: |
      **Scatter plot.** One point per case. With many thousands, `alpha=0.2` so that you see where it's dense.
:::

:::sort
prompt: Which chart?
buckets: [Line, Bars, Histogram, Scatter]
items:
  - {text: "Response times of 10,000 requests", into: Histogram, why: "Where are the most, and how long is the tail?"}
  - {text: "Turnover per month over three years", into: Line, why: "Development."}
  - {text: "Turnover of the ten branches", into: Bars, why: "Comparison."}
  - {text: "Size of a flat and rent", into: Scatter, why: "Relationship."}
:::

## Sheet and board

```python
import matplotlib.pyplot as plt

months = ["Jan", "Feb", "Mar", "Apr"]
online = [120, 135, 180, 240]
shop = [200, 195, 190, 185]

fig, ax = plt.subplots(figsize=(7, 4))
ax.plot(months, online, marker="o", label="online")
ax.plot(months, shop, marker="o", label="shop")
ax.set_title("Online overtook the shop in April")
ax.set_ylabel("orders per day")
ax.legend()
fig.savefig("orders.png", dpi=150, bbox_inches="tight")
```

`fig` is the board (size, saving). `ax` is a sheet on it (drawing, axes, title). Several sheets: `fig, axes = plt.subplots(1, 3, sharey=True)`.

In many examples you see `plt.plot(…)`, `plt.title(…)`. That works on "the current" sheet, whichever that is. With `ax` you say which you mean. From two sheets on, there's no way round it.

From pandas directly: `df.plot(x="month", y="orders", ax=ax)`. A quick look: `df["age"].hist(bins=30)`.

:::slides
title: From the draft to the statement
nodes:
  d: dataset 0,1.2 Numbers
  q: note 3.6,1.2 Question
  c: panel 7.2,1.2 Chart
  s: doc 10.8,1.2 Statement
frames:
  - title: "What it's often like"
    text: "Numbers in, chart out. Title: \"Orders\". The viewer has to find out for themselves what to look for."
    links: ["d ~> c"]
    hot: [c]
  - title: "With a question"
    text: "\"When did online overtake the shop?\" With that, the type (lines) and the choice (only these two) are clear."
    links: ["d -> q", "q ~> c"]
    hot: [q]
  - title: "With a statement"
    text: "Title: \"Online overtook the shop in April\". **The title says what one sees.** Whoever doesn't believe it looks at the lines."
    links: ["d -> q", "q -> c", "c ~> s"]
    hot: [s]
:::

:::quiz
questions:
  - q: "Four branches: 96, 97, 98, 99 satisfaction points. Your bars begin at 95. What does a viewer see?"
    options: ["The last looks four times as good as the first, although it's 3% better", "Exactly the right thing", "Nothing", "The mean"]
    answer: 1
    why: "With bars, the eye compares **lengths**. So always from zero. If the small difference matters, take points instead of bars, there the axis may start elsewhere."
  - q: "And a line chart?"
    options: ["From zero too, always", "Never with an axis", "Only for percent", "May start elsewhere, since the eye reads the slope. But then the range must be clearly labelled"]
    answer: 4
    why: "With body temperature, an axis from 0 °C would be nonsense. Fever would be invisible."
:::

## Leave things out

The most common beginner's mistake is too much of everything: ten colours, a grid, a frame, a legend far away, every value written on it.

```python
fig, ax = plt.subplots()
for name, values in {"Pune": [3, 4, 6], "Delhi": [5, 5, 5], "Goa": [2, 3, 2]}.items():
    hot = name == "Pune"
    ax.plot([2024, 2025, 2026], values, color="tab:orange" if hot else "lightgrey",
            linewidth=3 if hot else 1.5)
    ax.annotate(name, (2026, values[-1]), xytext=(6, 0), textcoords="offset points")
ax.spines[["top", "right"]].set_visible(False)
ax.set_xticks([2024, 2025, 2026])
```

**One** colour for what it's about, grey for the rest. The name directly at the line instead of in a legend. That has an effect at once.

:::note
kind: tip
title: Around one in twelve men sees red and green poorly
text: "So never separate by red and green alone. Use blue and orange, or additionally shape and labels. For areas from little to much: `viridis`, not a rainbow."
:::

## How charts lie

:::cards
title: What's wrong here?
items:
  - {front: "Two y-axes, left euros, right degrees. \"See how it runs in parallel!\"", back: "You can choose the scales in such a way that **any** two lines run in parallel. Better two charts one below the other."}
  - {front: "\"Total users since the start\" rises and rises", back: "Such a line can never fall. Show new or active users per week."}
  - {front: "A pie with nine slices", back: "Nobody can compare angles. Sorted bars."}
  - {front: "The turnover of the last three weeks, magnificent", back: "And the two years before? A short section can show everything."}
:::

:::order
prompt: "Before sending a chart"
items:
  - "Does the title contain the statement?"
  - "Are both axes labelled, with units?"
  - "Do bars begin at zero?"
  - "Is there a source and a period?"
  - "Show it to somebody without explaining, and ask what they see"
why: "The last step takes 30 seconds and is worth more than the other four put together."
:::

:::video
youtube_id: UO98lJQ3QGI
title: "Matplotlib Tutorial (Part 1): Creating and Customizing Our First Plots"
channel: Corey Schafer
minutes: 35
why: "Builds up a chart line by line, and explains every setting."
:::

:::think
prompt: |
  Your boss wants "a chart of the response time". The average per day has been a flat line at 200 ms for weeks. Yet customers complain. Which two charts do you draw, and why does the average hide it?
answer: |
  **1. A histogram** of the single response times of one day. You'll probably see a big mountain at 120 ms and far out on the right a small one at 4,000 ms. The average lies in between, where nobody is.

  ```python
  import numpy as np
  rng = np.random.default_rng(0)
  ms = np.concatenate([rng.gamma(9, 13, 9800), rng.normal(4000, 400, 200)])

  fig, ax = plt.subplots()
  ax.hist(ms, bins=np.geomspace(20, 10000, 60))
  ax.set_xscale("log")
  ax.set_title("2% of requests take 4 seconds")
  ax.set_xlabel("response time in ms (log scale)")
  ax.set_ylabel("requests")
  ```

  With a normal scale the small mountain would hardly be visible. The logarithmic x-axis makes room for both. (Then label it clearly.)

  **2. Lines over time for p50, p95 and p99** instead of the average. If p50 stays flat at 120 and p99 rises from 900 to 4,000 since the 12th, you know *when* it began, and what was changed on that day.

  Why does the average hide it? 98% at 120 and 2% at 4,000 give 198. If the slow ones become 3%, the average moves by some 40 ms, and that's lost in the noise.

  And ask who the 2% are. If it's always the same large customers with much data, they aren't 2% of your turnover.
:::
