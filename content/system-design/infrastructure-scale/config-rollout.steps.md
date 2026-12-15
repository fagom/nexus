## 1
A typo in a timeout can break every service at once, with no build, test or canary in the way unless you add them.

## 2
A schema rejects a string where a number belongs, and an invariant rejects a pool size of zero. History shows who changed what and reverts it.

## 3
Having each of 100,000 hosts poll the central store would overwhelm it. Layers let one change reach all within seconds while the source serves only a few.

## 4
A check costs nanoseconds, so flags can sit in hot paths. The application still needs a sensible default if nothing has arrived yet.

## 5
An automatic comparison of error rate and latency between hosts with and without the change catches most bad values before they spread.

## 6
A new host with no cached copy needs a built-in default. Test this failure deliberately: a config outage should be a non-event for serving. Never make a service refuse to start merely because the config store is briefly unreachable.

## 7
The same user stays in the 5% as it grows to 20%. Stale flags leave dead branches that someone eventually switches by mistake.
