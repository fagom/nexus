## 1
A recommendation service starts taking 30 seconds. Threads calling it stay blocked, the request pool fills, and endpoints that never use recommendations stop answering too. A slow dependency is often worse than a dead one, which at least fails quickly.

## 2
A bulkhead allows, say, 20 concurrent calls to that service and rejects the rest at once. A circuit breaker counts failures and, past a threshold such as 50%, stops calling for a while, then lets a few probes through. Resilience4j provides both.

## 3
A server with capacity for 1,000 requests per second receiving 2,000 can serve 1,000 well by rejecting the rest quickly with 429 or 503. Accepting everything makes all of them time out, so useful work falls towards zero. Shed low-priority traffic first.
