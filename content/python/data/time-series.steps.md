## 1
### Index: time as the label

Think of a **bank passbook**. Every line has a date, and the order matters: the balance on the 10th depends on everything before it. You ask time-based questions all the time: *what did I spend this week? what was my highest day? how does this month compare with last?* A **time series** is any data where each value belongs to a moment, and where **order and spacing are part of the meaning**. Server latency by minute, daily revenue, token usage per hour, stock prices, sensor readings, LLM calls per day: all time series. Pandas gives time its own tools, and the key idea is to make **time the index**.

The caption: *"`pd.date_range` and `df.set_index("ts").sort_index()`."* The picture shows one box: `events`.

### Real dates, not text

A column of strings like `"2026-01-05"` is just text: you can't ask "how many days apart" or "which week" of it. Convert to a real datetime type first (the cleaning lesson's `pd.to_datetime`), then make it the index:

```python
import pandas as pd

events = pd.DataFrame({
    "ts": pd.to_datetime(["2026-01-01 09:15", "2026-01-01 09:45",
                          "2026-01-01 11:05", "2026-01-02 10:00"]),
    "amt": [100, 50, 70, 200],
})
e = events.set_index("ts").sort_index()
```

Two operations, both important:

- **`set_index("ts")`** makes the timestamp the row label, which unlocks time slicing, resampling and alignment
- **`sort_index()`** puts rows in time order. Many time operations (slicing, `shift`, `rolling`) assume order; real data often arrives shuffled or merged from several sources. Check with `e.index.is_monotonic_increasing`

### Generating regular dates

```python
idx = pd.date_range("2026-01-01", periods=10, freq="D")
print(idx[:3])
# DatetimeIndex(['2026-01-01', '2026-01-02', '2026-01-03'], dtype='datetime64[us]', freq='D')
```

`date_range` builds an evenly spaced index; `freq` is a short code:

| `freq=` | Meaning |
|---|---|
| `"D"` | Calendar day |
| `"h"` | Hour (older versions spell it `"H"`) |
| `"min"` | Minute |
| `"W"` | Week (ending Sunday) |
| `"MS"` / `"ME"` | Month **s**tart / month **e**nd (older versions use `"M"` for end) |
| `"QS"`, `"YS"` | Quarter start, year start |
| `"B"` | Business day (Monday to Friday) |

Month-start versus month-end is a real difference:

```python
print(pd.date_range("2026-01-01", periods=3, freq="MS").strftime("%Y-%m-%d").tolist())
# ['2026-01-01', '2026-02-01', '2026-03-01']
print(pd.date_range("2026-01-31", periods=3, freq="ME").strftime("%Y-%m-%d").tolist())
# ['2026-01-31', '2026-02-28', '2026-03-31']      the end of each month, even though the lengths differ
```

Frequency aliases have been renamed across pandas versions (`"M"` → `"ME"`, `"H"` → `"h"`), so check the documentation for the version you run.

### A small series to work with

```python
s = pd.Series([10, 12, 9, 15, 20, 18, 25, 22, 30, 28],
              index=pd.date_range("2026-01-01", periods=10, freq="D"))
```

Ten daily values from 1 to 10 January 2026. Reading dates off an index:

```python
print(s.index.day_name()[:3].tolist())        # ['Thursday', 'Friday', 'Saturday']
print(s.index.day_of_week[:3].tolist())       # [3, 4, 5]    Monday = 0 ... Sunday = 6
print(s.index.month[0], s.index.year[0])      # 1 2026
```

(`dayofweek` is the older spelling and newer pandas deprecates it in favour of `day_of_week`.) The same attributes exist on a datetime **column** through the `.dt` accessor: `df["ts"].dt.hour`, `.dt.month`, `.dt.day_name()`. These are how you create **features** such as "hour of day" and "is weekend" for analysis and models.

### Slicing by time

With a sorted datetime index, partial strings work as slices, and **both ends are included**:

```python
print(s["2026-01-03":"2026-01-05"].tolist())    # [9, 15, 20]
print(s.loc["2026-01"].shape)                   # (10,)      everything in January
```

A single string like `"2026-01"` selects the whole month, `"2026-01-03"` the whole day (all the rows of that date in an hourly series). It is far more readable than comparing timestamps by hand.

### Time zones: decide once

Timestamps without a zone are "naive": ambiguous about *which* noon. Best practice is to **store in UTC and convert for display**:

```python
u = pd.Timestamp("2026-01-01 12:00", tz="UTC")
print(u.tz_convert("Asia/Kolkata"))             # 2026-01-01 17:30:00+05:30
```

India is UTC+5:30 with no daylight saving, so 12:00 UTC is 17:30 IST. Many bugs come from mixing naive and aware timestamps (pandas refuses to compare them) or from daily summaries cut at UTC midnight when the business day runs on local time. Convert to the **business time zone before** you group by day.

### Date arithmetic

```python
print((pd.Timestamp("2026-03-01") - pd.Timestamp("2026-01-01")).days)      # 59
```

Subtracting timestamps gives a `Timedelta`; `.days`, `.total_seconds()` and the `.dt` accessor on a column of timedeltas read it. Add durations with `pd.Timedelta(days=7)` or calendar offsets with `pd.DateOffset(months=1)` (which understands month lengths).

### Gaps and missing times

Real series have holes: a server was down, a shop was closed. **Reindexing to a full range** makes the gaps explicit instead of invisible:

```python
full = pd.date_range(s.index.min(), s.index.max(), freq="D")
s = s.reindex(full)               # missing days appear as NaN
```

Then choose how to treat them, as in the cleaning lesson: leave as NaN, `fillna(0)` for counts of events (no events means zero), `ffill()` to carry the last value forward, or `interpolate()` for smoothly changing measurements:

```python
gap = pd.Series([1, None, 3], index=pd.date_range("2026-01-01", periods=3))
print(gap.ffill().tolist(), gap.interpolate().tolist())      # [1.0, 1.0, 3.0] [1.0, 2.0, 3.0]
```

Which is right depends on meaning: a missing day of *sales* is probably zero, while a missing *temperature* reading is a gap to estimate.

### Reading the diagram

One box: `events`. **Events are the raw, irregular records, each with a timestamp, and the next boxes will turn them into regular periods and rolling features; the very first move is to make the time column a sorted index of real datetimes.** Say what `sort_index` guards against and what goes wrong with slicing if you skip it.

### What an interviewer will push on

*"How do you prepare a table for time-series analysis?"* "Parse the timestamp column to real datetimes with an explicit format and time zone, set it as the index, sort it, remove or investigate duplicates, and reindex to a full frequency so gaps are visible, then decide how to treat the missing periods."

*"How do you deal with time zones?"* "Store and compute in UTC and convert to the business time zone before grouping into days or weeks, because a daily total cut at UTC midnight won't match what the business calls a day; and never mix naive and timezone-aware timestamps."

> **New words**
> - **Time series:** values ordered by time.
> - **`DatetimeIndex`:** an index of timestamps.
> - **`date_range`:** generates regular timestamps.
> - **Frequency (`freq`):** the spacing code, such as `"D"`.
> - **Naive / aware timestamp:** without / with a time zone.
> - **UTC:** the universal reference time zone.
> - **`Timedelta`:** a duration.
> - **Reindex:** conform to a new set of labels.

### Check yourself

**1. What does `s["2026-01"]` return on a daily series indexed by date?**
Every row in January 2026.

**2. Why convert to the business time zone before grouping by day?**
Otherwise days are cut at UTC midnight, which differs from the business's own day.

## 2
### Resample: change frequency

The caption: *"`s.resample("D").sum()`"*. The picture adds `resample` and `rolling`: `events → resample → rolling`.

### From messy moments to regular periods

Events arrive whenever they like: 9:15, 9:45, 11:05. Reports ask for regular buckets: *per hour*, *per day*, *per week*. **Resampling** groups time into regular intervals and applies an aggregation, the time-series version of groupby. Imagine a **bank statement**: dozens of individual transactions are rolled up into one line per month.

```python
print(e.resample("D").amt.agg(["sum", "count"]))
#             sum  count
# ts
# 2026-01-01  220      3
# 2026-01-02  200      1
```

The three events on 1 January (100 + 50 + 70 = 220) form one daily bucket with count 3, and the one event on 2 January (200) forms the next. Resampling requires a **datetime index** (that's why step 1 matters).

### Downsampling and upsampling

| Direction | Meaning | Needs | Example |
|---|---|---|---|
| **Downsample** | Fewer, coarser periods (hourly → daily) | An **aggregation** (sum, mean, last, count) | Daily revenue from transactions |
| **Upsample** | More, finer periods (daily → hourly) | A **fill rule** (ffill, interpolate) | Spread a daily rate over hours |

Choosing the aggregation is a question about meaning:

| Quantity | Aggregate with |
|---|---|
| Amounts, counts of events, tokens used | `sum` |
| Prices, latency, temperature | `mean` (or `median`, `max`) |
| A balance, an inventory level, a closing price | `last` |
| An opening price | `first` |
| Highest / lowest in the period | `max` / `min` |
| Candlestick (open, high, low, close) | `ohlc()` |

A common error is `mean` for something that should be summed (average of daily revenue is not weekly revenue) or `sum` for a level (adding up end-of-day balances).

### Empty buckets are real

Look at the hourly view of our events:

```python
hourly = e.resample("h").amt.sum()
print(hourly.shape)                                                  # (26,)   hours from 09:00 on 1 Jan to 10:00 on 2 Jan
print(hourly.loc["2026-01-01 09:00":"2026-01-01 11:00"].tolist())    # [150, 0, 70]
```

At 9:00 two events (100 + 50 = 150), at 10:00 **nothing happened**, and at 11:00 one event (70). Resampling inserts the empty 10:00 bucket with `0` (a sum of nothing), so the series has no holes; 26 hourly buckets cover the 25 hours from 09:00 to 10:00 the next day. For `mean`, an empty bucket would be `NaN` (the average of nothing is undefined). This is exactly why resample is better than groupby for time: groupby only reports groups that exist, so quiet periods vanish from charts and averages.

### Regular grids with `resample`

```python
s = pd.Series([10, 12, 9, 15, 20, 18, 25, 22, 30, 28],
              index=pd.date_range("2026-01-01", periods=10, freq="D"))

print(s.resample("3D").sum().tolist())     # [31, 53, 77, 28]
print(s.resample("W").sum())
# 2026-01-04     46
# 2026-01-11    143
# Freq: W-SUN, dtype: int64
```

Work them out: "3D" windows are days 1–3 (10 + 12 + 9 = 31), 4–6 (15 + 20 + 18 = 53), 7–9 (25 + 22 + 30 = 77) and day 10 alone (28). Weekly buckets end on Sunday: 1 January 2026 was a Thursday, so the first week covers Thursday 1 to Sunday 4 January (10 + 12 + 9 + 15 = 46), and the next covers Monday 5 to Saturday 10 (20 + 18 + 25 + 22 + 30 + 28 = 143, a partial week because our data stops). **Partial first and last periods are normal; don't compare them with full ones** unless you flag them.

Other controls: `label="left"/"right"` (which end names the bucket), `closed="left"/"right"` (which end belongs to the bucket), `origin` and `offset` for odd boundaries such as a retail day starting at 6 a.m.

### Upsampling

```python
daily = s.resample("12h").asfreq()          # creates 12-hourly slots, NaN where no data
filled = s.resample("12h").ffill()          # carry the last value forward
```

Upsampling doesn't create information; it only gives you slots to fill. Forward fill is right for "state" values (a price stays until changed), interpolation for smoothly varying measurements, and never for counts (you can't spread one day's 30 orders as 30 orders in each of two half-days).

### `groupby` on time features, a different question

Resampling answers "how did it change over time?". Grouping by a calendar attribute answers "what's typical for a weekday or an hour?":

```python
by_weekday = s.groupby(s.index.day_of_week).sum()
print(by_weekday.to_dict())     # {0: 20, 1: 18, 2: 25, 3: 32, 4: 42, 5: 37, 6: 15}
```

Monday (0) is 5 January only (20); Thursday (3) holds 1 and 8 January (10 + 22 = 32). With only ten days each weekday has one or two observations, so such a profile needs more data to be believable. Use `df.groupby(df.index.hour)` for "busiest hour of day".

### Resample plus groupby: per-entity series

For several entities (shops, customers, models), combine the two:

```python
(df.set_index("ts")
   .groupby("shop")
   .resample("D")["amount"].sum()
   .reset_index())
```

This gives one row per shop per day, including shop-days with zero activity, in tidy long form ready to plot (the merging lesson's long format).

### Common mistakes

| Mistake | Effect | Fix |
|---|---|---|
| Resampling an unsorted or non-datetime index | Error or nonsense | `to_datetime`, `set_index`, `sort_index` first |
| `mean` where `sum` is meant (or the reverse) | Wrong totals | Decide by what the quantity means |
| Comparing a partial period with full ones | A fake "drop" in the latest week | Drop or label the incomplete period |
| Ignoring time zones before daily resample | Events fall into the wrong day | Convert first |
| Filling counts with `ffill` | Invented events | `fillna(0)` for counts |
| Looking at the mean across uneven sample sizes | Noisy groups dominate | Show counts alongside |

### Reading the diagram

Three boxes: `events`, `resample` and `rolling`. **The middle box turns the irregular events into regular periods with one number each, and that regular series is what the rolling window in the next step slides over.** Say what `e.resample("D").amt.sum()` returns for 1 January and why.

### What an interviewer will push on

*"What does `resample` do and how is it different from `groupby`?"* "It groups a datetime-indexed series into regular intervals and aggregates, like a groupby on time, but it also creates empty buckets for periods with no data, so quiet periods show up as zeros or NaN instead of disappearing; groupby only reports groups that exist."

*"How do you choose the aggregation when downsampling?"* "By what the quantity means: sum for flows such as revenue or counts, mean or median for rates and measurements, last for levels like balances or closing prices, first for opens, and min and max for extremes."

> **New words**
> - **Resample:** regroup a time series into regular intervals.
> - **Downsample / upsample:** to coarser / finer intervals.
> - **Bucket:** one resampled interval.
> - **`asfreq`:** change frequency without aggregating.
> - **`ohlc`:** open, high, low, close per period.
> - **Partial period:** an incomplete first or last interval.
> - **Forward fill:** carry the last value forward.
> - **Seasonality:** repeating patterns (daily, weekly, yearly).

### Check yourself

**1. What does resampling hourly put in an hour with no events, using `sum`?**
0, because the sum of nothing is zero.

**2. Which aggregation suits an end-of-day account balance?**
`last`.

## 3
### Window: past only

The caption: *"`s.shift(1).rolling(7).mean()`"*. The picture's last box: `features`.

### Smoothing and memory

Daily numbers jump around. A cricket commentator doesn't quote a single over; they say "**the last five overs**" run rate. That moving look-back is a **rolling window**: for each point, summarise the most recent *n* values. It smooths noise, shows the trend, and creates **features** that describe recent history for forecasting and anomaly detection.

```python
s = pd.Series([10, 12, 9, 15, 20, 18, 25, 22, 30, 28],
              index=pd.date_range("2026-01-01", periods=10, freq="D"))

print(s.rolling(3).mean().round(2).tolist())
# [nan, nan, 10.33, 12.0, 14.67, 17.67, 21.0, 21.67, 25.67, 26.67]
```

Trace the first few. The first two positions are `NaN` because a 3-wide window needs 3 values. Position 3: (10 + 12 + 9) ÷ 3 = 10.33. Position 4: (12 + 9 + 15) ÷ 3 = 12.0. Position 5: (9 + 15 + 20) ÷ 3 = 14.67. The window **slides** one step at a time, each time dropping the oldest value and adding the newest. The smoothed series climbs steadily from about 10 to about 27, while the raw numbers dip and jump.

Options and relatives:

| Call | Meaning |
|---|---|
| `s.rolling(3).sum()`, `.std()`, `.max()`, `.min()`, `.median()` | Any aggregate over the window |
| `s.rolling(3, min_periods=1).mean()` | Allow partial windows at the start: `[10.0, 11.0, 10.33, ...]` |
| `s.rolling("3D").sum()` | A **time-based** window (the last 3 days); works with irregular timestamps |
| `s.expanding().mean()` | Everything from the start up to now (running average) |
| `s.ewm(span=3).mean()` | Exponentially weighted: recent points count more |
| `s.diff()` | Change from the previous value: `[nan, 2, -3, 6, 5, ...]` |
| `s.pct_change()` | Percentage change: `[nan, 0.2, -0.25, 0.667, ...]` (10 → 12 is +20%; 12 → 9 is −25%) |

A time-based window `rolling("3D")` counts by *time*, not by number of rows, so it stays correct when data is missing or uneven; it requires a datetime index. Its running sums on our series start `[10, 22, 31, 36, ...]`: the first window holds only day 1, the second days 1 and 2, the third days 1 to 3 (10 + 12 + 9 = 31), and the fourth days 2 to 4 (12 + 9 + 15 = 36).

### `shift`: look at the past

`shift(n)` slides the values down by `n` positions, so each row sees the value from `n` steps earlier:

```python
print(s.shift(1).tolist())
# [nan, 10.0, 12.0, 9.0, 15.0, 20.0, 18.0, 25.0, 22.0, 30.0]
```

Row for 2 January now shows 10, 1 January's value: "yesterday's number". This is how you build **lag features**: `lag_1`, `lag_7` (same weekday last week), and how you compute change (`s - s.shift(1)` is `diff()`).

### The crucial subtlety: past only

Here is the sentence in the caption: *"past only"*. When you predict tomorrow's value, you may use only what you knew **by today**. A rolling mean that includes *today's own value* quietly smuggles the answer into the feature:

```python
leaky = s.rolling(3).mean()            # at day 4 this includes day 4's own 15
safe  = s.shift(1).rolling(3).mean()   # at day 4 this uses only days 1 to 3
print(safe.round(2).tolist())
# [nan, nan, nan, 10.33, 12.0, 14.67, 17.67, 21.0, 21.67, 25.67]
```

Compare day 4 (4 January): `leaky` is 12.0 (it used the day's own 15), while `safe` is 10.33, the average of days 1 to 3, which is all you would genuinely know that morning. **`safe` is the leaky series moved one step later**, which is exactly what `shift(1)` before `rolling` does. Using the leaky version in a model or a backtest makes results look wonderful and then fail in production: the same disease as **data leakage** in the sklearn lesson, now in time. Whenever a feature will be used to predict a value at time *t*, build it only from times *before t*.

The order matters: `s.shift(1).rolling(3).mean()` (shift, then roll) is leak-free; `s.rolling(3).mean().shift(1)` gives the same numbers here but the first form reads as "the three days before today".

### Building a feature table

```python
f = pd.DataFrame({"y": s})
f["lag1"] = f["y"].shift(1)
f["roll3"] = f["y"].shift(1).rolling(3).mean()
print(f.head(5))
#               y  lag1      roll3
# 2026-01-01   10   NaN        NaN
# 2026-01-02   12  10.0        NaN
# 2026-01-03    9  12.0        NaN
# 2026-01-04   15   9.0  10.333333
# 2026-01-05   20  15.0  12.000000
print(f.dropna().shape)          # (7, 3)
```

The first three rows lack enough history, so we drop them: ten rows become seven. That's a real cost: every lag and window length removes rows at the start, so don't use a 30-day window on a 40-day dataset without noticing. This `features` table (target `y`, plus history-based columns) is what you'd hand to scikit-learn.

### Splitting time series for testing

Never shuffle time series randomly into train and test: a model would train on the future and be tested on the past. Split **by time**: train on the earlier part, test on the later part (`train = f[:"2026-01-07"]`, `test = f["2026-01-08":]`). scikit-learn's `TimeSeriesSplit` does repeated forward-chaining versions of this (the sklearn lesson).

### Seasonality and trends in plain words

| Component | Meaning | A tool for seeing it |
|---|---|---|
| **Trend** | Long-run rise or fall | A long rolling mean (7-day, 30-day) |
| **Seasonality** | Repeating cycle (weekly, daily, yearly) | Group by weekday or hour; compare with `shift(7)` |
| **Noise** | Random wobble | What smoothing removes |
| **Outliers / anomalies** | Points far from the rolling norm | `(s - roll.mean()) / roll.std()` above 3, say |

A very effective baseline forecast is just **"same as last week"** (`s.shift(7)`) for weekly-patterned data. Beat that before reaching for anything fancier.

### The whole answer, in one minute

> "A time series is data where order and spacing matter, so I parse timestamps to real datetimes with an explicit format and time zone, make them a sorted index, and reindex to a regular frequency so gaps are visible. `resample` regroups into regular buckets and aggregates according to meaning, sum for flows, mean for rates, last for levels, and unlike groupby it creates empty buckets so quiet periods don't vanish; partial first and last periods need flagging. `rolling` summarises a sliding window for smoothing and features, `expanding` and `ewm` weight history differently, `shift` gives lags, and `diff` or `pct_change` give changes. For prediction features I use only the past, `shift(1)` before `rolling`, because including the current value leaks the answer, and I split train and test by time, not randomly."

### Reading the diagram

Four boxes: `events`, `resample`, `rolling` and `features`. **Raw events become regular periods, a window slides over those periods looking only backwards, and the last box is the table of history-based columns a model or a dashboard can use; the 'past only' rule is what keeps that last box honest.** Say how `s.shift(1).rolling(7).mean()` differs from `s.rolling(7).mean()` and why the first is safe for prediction.

### What an interviewer will push on

*"How do you avoid look-ahead bias when creating rolling features?"* "I shift the series by one step before computing the window, so the feature at time t uses only values before t, and I split train and test chronologically instead of randomly; including the current value, or shuffling, lets future information leak in and inflates results."

*"What is the difference between `rolling`, `expanding` and `ewm`?"* "`rolling` uses a fixed-size sliding window, `expanding` uses everything from the start to now, and `ewm` uses all history with exponentially decaying weights so recent points matter most."

> **New words**
> - **Rolling window:** a sliding look-back of fixed size.
> - **`shift`:** move values by n positions (a lag).
> - **Lag feature:** a past value used as a predictor.
> - **`diff` / `pct_change`:** absolute / relative change.
> - **`expanding`:** cumulative window from the start.
> - **`ewm`:** exponentially weighted window.
> - **Look-ahead bias:** using information from the future.
> - **Backtest:** testing a method on past data.

### Check yourself

**1. What is the 3-day rolling mean at the third point of 10, 12, 9?**
(10 + 12 + 9) ÷ 3 = 10.33.

**2. Why shift before rolling when building a feature to predict today?**
So the window excludes today's own value, which you wouldn't know in advance.
