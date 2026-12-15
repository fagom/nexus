## 1
A service averaging 200 requests per second may see 1,000 at noon on a sale day. Size for the peak plus growth over the planning period, and find the limit per instance with a load test that uses realistic data, since guesses are usually optimistic.

## 2
Little's law says concurrency is rate times duration. At 1,000 requests per second and 200 ms each, 200 requests are in progress. That is the number of threads or virtual threads, and it bounds connections needed. If latency doubles, so does the number in flight.

## 3
With three zones and one lost, two must take all the traffic, so normally run each below about 65% of its limit. If you need 10 instances at peak, run 15. The database and every other dependency must survive the same failure.
