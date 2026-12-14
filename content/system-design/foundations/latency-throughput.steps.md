## 1
Adding servers raises throughput and does little for latency.

## 2
This is queueing, not slow code.

## 3
Alert on utilisation before the bend.

## 4
Report percentiles, never only the mean.

## 5
If latency doubles, so does the number in flight, which is how pools run out.

## 6
Choose the wait from the latency your users can tolerate.
