## 1
A mid-sized city might send 50,000 location updates a second. Each consumer, pricing, billing and analytics, reads the same log at its own pace, and can replay it after a bug.

## 2
A five minute window sliding every ten seconds counts requests and free drivers in each zone. The pricing service reads one key per zone in about a millisecond, instead of querying raw events.

## 3
Without event time, the late ride is counted in the wrong minute. A watermark such as “events up to two minutes late” trades freshness for completeness; later arrivals update or go to a side output.

## 4
Finance needs totals that match to the rupee, including events that arrived hours late. Because the raw events are kept, a corrected formula can recompute last month.

## 5
Choose by how stale the answer may be. Surge pricing needs seconds, a monthly report does not. Keeping one codebase and replaying seven days of the log is usually easier than keeping two implementations in agreement.
