## 1
With a sorted datetime index you can select `df.loc["2026-03"]` and use time-based windows. Parse time zones explicitly and store UTC, or daylight saving will create missing and repeated hours. Check for gaps: a missing day is not the same as a day with zero.

## 2
`resample("D").sum()` groups readings into days; `.mean()` suits temperatures, `.last()` balances. Going to a finer frequency creates empty slots that you must fill on purpose. The choice of aggregation changes the meaning, so state it on the chart. Check what happens to empty days before drawing conclusions from them.

## 3
`shift(1)` moves values down, so the average for today uses only the previous seven days. Without it, the window includes the value being predicted and the model looks far better than it is. This look-ahead leak is the most common time series mistake.
