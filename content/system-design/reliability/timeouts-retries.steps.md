## 1
If each dependency is up 99.9% of the time and all are required, the page is at best 99.7%. Decide which ones it can live without.

## 2
With 200 threads and 30 second waits, a few requests a second to the dead service are enough to use every thread within a minute.

## 3
If p99 is 80 ms, a 200 ms timeout is generous; a 30 second default is not. A caller with 100 ms left should not start a 200 ms call.

## 4
Backoff spaces attempts and jitter keeps clients from retrying together. A retry budget of 10% keeps a failing dependency from receiving triple load.

## 5
An open breaker gives the dependency room to recover and your users a fast, degraded page instead of a slow error.
