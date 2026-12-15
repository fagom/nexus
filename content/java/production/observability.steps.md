## 1
Metrics are cheap aggregates, such as requests per second, error rate and a latency histogram. With Micrometer, `Timer.record(...)` around a call is enough. Avoid labels with unbounded values such as user IDs, which multiply the stored series until the metrics system struggles.

## 2
A request enters with a trace ID, passed to each downstream call in the `traceparent` header. Logs include it, so one search shows the whole journey. A trace records a timed span per hop, showing that 800 of 900 ms were spent in one database query.

## 3
Page someone when users are affected: the error rate or latency breaks its target. High CPU alone may be harmless. Each alert needs an owner and a first action. Alerts that are routinely ignored train people to miss the real one.
