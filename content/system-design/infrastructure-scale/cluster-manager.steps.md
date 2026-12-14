## 1
You declare the outcome rather than naming machines. When one dies, nobody is paged to restart tasks by hand; the system notices the difference and fixes it.

## 2
Each loop reads the desired state and the actual state and closes the gap. Being level triggered, it does not depend on never missing a notification.

## 3
Scoring can pack tightly to save money or spread to limit the damage of a failure. Scoring every machine for every task would be too slow in a large cell.

## 4
A batch job evicted midway must be able to restart. Lending idle reservations raises utilisation from very low levels, at the risk of evictions when demand returns.

## 5
A partitioned machine may still be running its tasks. Replacing too eagerly creates duplicates and a storm of restarts if a whole rack loses connectivity. Stateful tasks need extra care, since a second copy writing the same data can corrupt it.

## 6
This static stability means a control plane outage stops deploys and rescheduling, while requests continue to be served. Test this by switching the control plane off and confirming that user traffic is unaffected.

## 7
Several medium cells mean a bad scheduler release or runaway job affects one. Cross-cell placement is handled by a layer above. A cell of a few thousand machines also keeps the scheduler's view of them small and fresh.
