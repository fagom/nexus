## 1
Keeping an exact counter for every term in every window needs enormous memory, so approximation is the point of the problem. Say what error is acceptable: a count off by 0.1% does not change which topics are trending.

## 2
If one term's events were spread across workers, a term could miss every local top list although it is globally popular. Each worker then reports its own top terms, and merging those short lists gives the global answer.

## 3
A count-min sketch adds to one cell per row and reads the smallest. It never undercounts, and uses fixed memory whatever the number of terms. Wider rows mean fewer collisions, so size them from the error you can tolerate.

## 4
The window slides by adding the newest minute and subtracting the oldest, without recounting an hour of events. Smaller buckets give a smoother window at the cost of more state. Expire old buckets automatically so memory stays flat.

## 5
“Good morning” is popular every day. A term at twenty times its usual rate is news, provided it has more than a minimum count.

## 6
Each source counts for a few seconds and sends one total, so a million events become a handful of messages. This trades a few seconds of freshness for a much lighter load.

## 7
A thousand new accounts posting one phrase should count for little. Some categories need human review before display. Keep the raw and filtered counts, so a wrong filter can be undone.

## 8
Compare the approximate top list with the exact one regularly; if they diverge, enlarge the sketch or fix the pipeline. This also shows whether rare terms are being overestimated by collisions.
