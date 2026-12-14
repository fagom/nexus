## 1
Many HTTP clients default to very long or no timeouts. Set both a connect timeout and a read timeout on every call. Choose from measured latency, for instance a little above the 99.9th percentile, and keep the total within what your own caller is willing to wait.

## 2
Wait about 100 ms, then 200, then 400, each multiplied by a random factor. Without the randomness, thousands of clients that failed together retry together and knock the service down again. Retry only errors that may pass, such as timeouts and 503, never a 400.

## 3
Three layers that each try three times turn one request into 27 at the bottom. Retry in one layer, cap attempts, and use a retry budget, for example retries no more than 10% of requests. During a real outage the budget runs out and the load stops growing.
