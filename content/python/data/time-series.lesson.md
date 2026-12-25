---
title: Time runs in one direction
level: intermediate
minutes: 11
summary: "In a passbook the order matters. Make days out of moments, look at the last seven of them, and never, not even by accident, calculate with tomorrow's data."
outcomes:
  - Use a time index and select periods with it
  - Change the rhythm with resample
  - Calculate moving values without a look into the future
  - Handle time zones
key_points:
  - Time as index, sorted. Then you can ask for "January 2026".
  - resample makes even steps. Gaps become visible.
  - rolling looks back over a moving window.
  - "First shift(1), then rolling. Otherwise today knows itself."
  - Store in UTC, convert only for display.
references:
  - {kind: docs, title: "Time series / date functionality", url: "https://pandas.pydata.org/docs/user_guide/timeseries.html", source: pandas, minutes: 35, why: "The complete chapter, with a table of all abbreviations (D, W, ME, h)."}
  - {kind: docs, title: "Windowing operations", url: "https://pandas.pydata.org/docs/user_guide/window.html", source: pandas, minutes: 15, why: "rolling, expanding, ewm, with their settings."}
  - {kind: course, title: "Forecasting: Principles and Practice", url: "https://otexts.com/fpp3/", source: "Hyndman, Athanasopoulos", minutes: 90, why: "The free standard work on forecasting. Chapters 1 to 3 without much maths."}
interview:
  - q: How do you avoid leakage with features from time series?
    level: intermediate
    a: "For each row I ask, would I have known this at the moment of the prediction? So I shift by at least one step before I calculate a moving average, and I take into account when the data really arrives, not only when it's dated. I split by time, training before, test after, never at random. And scaling or fill values I learn only from the training period."
  - q: What do you do about time zones?
    level: beginner
    a: "I store everything with a time zone, in UTC. Local time only comes in when displaying or when the question is local, such as turnover per day in India, there I convert first and then group. A timestamp without a time zone is a trap, so I find out where it comes from and set it with tz_localize. And in countries with daylight saving, there's a day with 23 and one with 25 hours."
---
A passbook. Every line has a date, and the order isn't arbitrary: the balance on the 10th depends on everything before it. If you shuffled the lines, it would be worthless.

With such data you want to ask: how much in March? How does it develop per week? What's normal, and what stands out?

```python
import pandas as pd

s = pd.Series(
    [50, 30, 20, 100],
    index=pd.to_datetime(["2026-01-01 09:15", "2026-01-01 17:40",
                          "2026-01-03 11:05", "2026-02-02 08:00"]),
)
s.loc["2026-01"]                 # everything in January: three rows
s.loc["2026-01-01":"2026-01-03"] # both days included
```

If the **index** is a time (and sorted), pandas understands texts like `"2026-01"`.

## From moments to days

Events come when they like. Reports want an even rhythm:

```python
s.loc["2026-01"].resample("D").sum()
# 2026-01-01    80
# 2026-01-02     0
# 2026-01-03    20
```

:::slides
title: What resample does
frames:
  - title: "Events"
    text: "Two on the 1st, none on the 2nd, one on the 3rd."
    viz:
      - {type: table, rows: ["1 Jan 09:15", "1 Jan 17:40", "3 Jan 11:05"], cols: [amount], cells: [[50], [30], [20]]}
  - title: "resample(\"D\").sum()"
    text: "One row per day. **The 2nd appears, although nothing happened.** With groupby it'd be missing, and your line would lie."
    viz:
      - {type: table, rows: ["1 Jan", "2 Jan", "3 Jan"], cols: [amount], cells: [[80], [0], [20]], tones: {"1,0": active}}
  - title: "sum or mean?"
    text: "For turnover, \"nothing\" is a 0. For a temperature, \"nothing measured\" is a **gap**: `mean()` gives NaN there."
    viz:
      - {type: table, rows: ["1 Jan", "2 Jan", "3 Jan"], cols: ["sum", "mean"], cells: [[80, 40], [0, NaN], [20, 20]], tones: {"1,0": found, "1,1": bad}}
:::

Common abbreviations: `"h"` hour, `"D"` day, `"W"` week, `"MS"` start of month, `"ME"` end of month. With text and hours it's `"h"`, small. In old code you still see `"H"` and `"M"`.

## The last seven days

Daily values jump. A cricket commentator doesn't quote the last over but "the **last five overs**". That's a moving window:

```python
days = pd.date_range("2026-03-01", periods=10, freq="D")
sales = pd.Series([10, 12, 9, 30, 11, 13, 12, 10, 14, 11], index=days)
sales.rolling(3).mean()
```

:::compare
title: Which window?
tabs:
  - label: rolling(7)
    text: |
      The last 7 **rows**. At the beginning there are gaps, since there aren't 7 yet (`min_periods=1` allows fewer).
  - label: "rolling(\"7D\")"
    text: |
      The last 7 **days**, however many rows that is. Right if days are missing.
  - label: expanding()
    text: |
      Everything from the beginning until now. "Average so far."
  - label: ewm(span=7)
    text: |
      All of them, but newer ones weigh more. Reacts faster to changes.
:::

Why so often 7? Because shops are different on Sundays than on Tuesdays. A window of exactly one week always contains each weekday once.

## Never look into the future

You're to predict today's turnover, with "the average of the last 7 days" as a clue:

```python
sales.rolling(7).mean()              # contains TODAY
sales.shift(1).rolling(7).mean()     # yesterday and before
```

:::slides
title: What does the row for day 4 know?
frames:
  - title: "rolling(3) without shift"
    text: "Window: days 2, 3 **and 4**. The value to be predicted is contained in the clue. The model looks brilliant, and is useless."
    viz:
      - {type: array, title: "turnover", values: [10, 12, 9, 30, 11], window: [1, 3], pointers: {today: 3}, tones: {3: bad}}
  - title: "shift(1).rolling(3)"
    text: "Window: days 1, 2, 3. That's what you'd really have known on the morning of day 4."
    viz:
      - {type: array, title: "turnover", values: [10, 12, 9, 30, 11], window: [0, 2], pointers: {today: 3}, tones: {0: found, 1: found, 2: found}}
:::

:::quiz
questions:
  - q: "Training and test for a time series. How do you split?"
    options: ["At random 80/20", "Every fifth day into the test", "Before and after a point in time", "Doesn't matter"]
    answer: 3
    why: "At random, the model knows the day before and the day after each test day, and only has to fill the gap. In real life, there's no day after."
  - q: "The figures for a day are only final 3 days later. For the prediction tomorrow, you use yesterday's. What's the problem?"
    options: ["None", "Too little data", "In training you use the final value, in operation only the preliminary one is there", "The time zone"]
    answer: 3
    why: "So shift by 3, or also record what was known when. Not only the date of the event counts but also the date of the knowledge."
:::

For the comparison with the past: `sales.diff()` (difference to the previous day), `sales.pct_change(7)` (change compared with a week ago).

## When is midnight?

An order on 1 February at 02:00 in India. In UTC, it's **31 January, 20:30**. To which month does it belong?

```python
t = pd.Series([100], index=pd.to_datetime(["2026-01-31 20:30"], utc=True))
t.index.month.tolist()                               # [1]
t.tz_convert("Asia/Kolkata").index.month.tolist()    # [2]
```

:::order
prompt: "Turnover per Indian day from UTC times"
items:
  - "Read as UTC (`utc=True`)"
  - "Convert: `tz_convert(\"Asia/Kolkata\")`"
  - "Only then `resample(\"D\")`"
why: "The other way round, the day has already been cut in the wrong place. Between midnight and 5:30, everything would land on the day before."
:::

`tz_localize` says: "this time without a zone was meant as …". `tz_convert` calculates into another one. Mixing up the two shifts everything by hours.

:::sort
prompt: Which operation?
buckets: [resample, rolling, shift]
items:
  - {text: "Hourly temperatures become daily means", into: resample, why: "A new, coarser rhythm."}
  - {text: "A smoothed curve with as many points as before", into: rolling, why: "A window that moves along."}
  - {text: "Yesterday's value next to today's", into: shift, why: "Moves everything by one."}
  - {text: "Second-by-second prices become candles per minute", into: resample, why: "`.ohlc()` even gives open, high, low, close."}
:::

:::note
kind: warning
title: Always compare with \"like yesterday\"
text: "Before you build a forecast, calculate the simplest one: tomorrow = today, or tomorrow = the same weekday last week. Astonishingly many complicated models don't beat it."
:::

:::video
youtube_id: UFuo7EHI8zc
title: "Python Pandas Tutorial (Part 10): Working with Dates and Time Series Data"
channel: Corey Schafer
minutes: 35
why: "Reading dates, selecting periods and resampling, on real price data."
:::

:::think
prompt: |
  You want to raise the alarm when today's number of orders is "unusually low". First idea: alarm below 80% of the average of the last 7 days. Your shop has half as many orders on Sundays. What happens, and what would be better?
answer: |
  Every Sunday the alarm goes off. After three weeks nobody looks any more. And on Mondays the average is slightly lowered by the Sunday, so real slumps are noticed later.

  **Compare like with like:** Sundays with Sundays.

  ```python
  orders = pd.Series(range(100, 170), index=pd.date_range("2026-01-01", periods=70, freq="D"))

  weekday = orders.index.dayofweek
  usual = orders.groupby(weekday).transform(lambda x: x.shift(1).rolling(4).median())
  alarm = orders < 0.7 * usual
  ```

  - `groupby(weekday)`: Sundays among themselves.
  - `shift(1)`: today isn't in its own comparison.
  - `rolling(4)`: the last four Sundays.
  - **median** instead of mean: one public holiday doesn't ruin the comparison for four weeks.

  Then come holidays (Diwali moves!), sales campaigns, growth. You'll never catch everything. So a good alarm says **what's normal**: "412 orders, usually 900 to 1,100 on Fridays." Then a person sees in two seconds whether it matters.
:::
