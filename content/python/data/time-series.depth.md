## Indexing by time

With a `DatetimeIndex` you can slice by period (`series["2026-03"]`), resample to a new frequency and compute rolling windows. Data should be sorted by time; several operations assume it.

## Resample and roll

`resample("1D").sum()` groups into regular bins; which edge labels the bin and which side is closed matter at boundaries. `rolling(7)` uses the last seven rows, while `rolling("7D")` uses the last seven days, which differ when data has gaps. `min_periods` controls what happens at the start.

## Time zones

Store instants in UTC. Convert before grouping into days if "day" means a local day. Daylight saving gives days of 23 and 25 hours, so hourly comparisons across the change need care.

## Looking only backwards

In forecasting and anomaly detection, a feature may use only what was known at the time. `shift(1).rolling(7).mean()` excludes today; without the shift the model sees the value it is predicting. Data also arrives late and gets corrected, so "what we knew then" can differ from what the table says now.

## Worked example: daily anomalies

```python
import pandas as pd

def anomalies(events: pd.Series, k: float = 3.0) -> pd.DataFrame:
    """events: amounts indexed by UTC timestamp."""
    daily = events.sort_index().resample("1D").sum(min_count=1)
    past = daily.shift(1).rolling(28, min_periods=14)
    out = pd.DataFrame({"value": daily, "expected": past.median(), "spread": past.std()})
    out["missing"] = out["value"].isna()
    out["anomaly"] = (out["value"] - out["expected"]).abs() > k * out["spread"]
    return out
```

`min_count=1` makes a day with no records missing rather than zero, so an outage in collection is not reported as a day of no sales. The baseline excludes the current day. The median resists being dragged by earlier spikes, though the standard deviation does not, and a robust alternative is worth testing. Weekly seasonality is ignored; comparing each day with the same weekday would be the first improvement.

## Testing time logic

Pass the current time in as a parameter so tests can choose it. Build series that include a gap, a duplicate timestamp, a daylight saving change and events just before and after midnight in the reporting zone. Check that a calculation for a past day gives the same answer when later data is appended: if it changes, the code is looking into the future. Backtest a forecast by walking forward, training on what was available at each step and scoring the next period, and compare it with the naive forecast of "same as last week". A model that cannot beat that line should not be maintained.

## Decisions and trade-offs

- **Zero or missing** for empty periods depends on whether no events means none happened.
- **Window length:** short reacts quickly and is noisy; long is stable and slow to accept a real change.
- **Simple baseline or model?** Seasonal naive forecasts are hard to beat and easy to explain.
- **Sensitivity:** alerts that fire constantly are ignored.

## How it fails

- Leakage from using future values in features or random train and test splits. Split by time.
- Naive timestamps from mixed zones.
- A partial current day looking like a collapse.
- Unsorted input producing meaningless rolling values.
- Gaps silently compressing "the last seven rows" across weeks.

## In production

Decide how late data is handled: recompute recent periods, or record a correction. Exclude or label the incomplete latest bin. Monitor the arrival of data separately from its values, so a broken feed is distinguishable from a real drop. Keep the forecast and the actual side by side and review error over time, since behaviour changes and a model that was good last year drifts.

## Debugging it

Check that the index is a real datetime type, sorted and free of duplicates. A rolling window over unsorted data gives nonsense without complaint. Gaps matter: a window of seven rows is not seven days if days are missing, so use a time-based window or reindex to a full range first. Daylight saving changes create repeated and missing local hours, which is why storing UTC and converting for display is the usual rule.

## Interview follow-ups

**Resample or group by?** Resampling buckets by time and includes empty periods; grouping by a derived column shows only periods that have data.

**What is leakage here?** Using information that would not have been available at that moment, such as a centred window or a statistic computed over the whole series.

**How do you compare with last week?** Shift by the right number of periods on a complete index, and handle the first week, which has nothing to compare with.

**Which anomaly rule would you start with?** A deviation from a trailing baseline for the same hour and weekday, tuned so people are not flooded with alerts.

In tests, fix the clock and include a month boundary, a leap day, a missing day and a daylight saving change. Code that passes on a tidy week often fails on exactly those.

## Check yourself

Compute a seven-day average that uses only past days. Which two arguments or steps stop today's value leaking into its own baseline, and what do you report for the first week?

Then say what changes if the data arrives a day late. The baseline must be built from what was known on the day, not from what you know now, so keep the arrival time as well as the event time.
