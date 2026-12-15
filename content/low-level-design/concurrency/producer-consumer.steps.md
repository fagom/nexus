## 1
A web handler puts a job on the queue and returns; a worker processes it later. Short bursts are absorbed, and each side can be changed or scaled without the other knowing.

## 2
With jobs taking 100 ms, one consumer handles ten per second and five handle fifty. Each item is taken by exactly one consumer, so no coordination is needed beyond the queue.

## 3
If 100 jobs arrive per second and 50 are processed, the queue grows by 3,000 a minute. Waiting time rises without limit and memory eventually fails. Adding capacity or slowing the producer are the only cures.

## 4
`queue.Queue(maxsize=1000)` makes `put` block when full, which pushes the slowness back to the source. For telemetry, `put_nowait` and counting drops is better than stalling requests. For user actions, return “busy”.

## 5
To shut down, stop producing, then push one stop marker per consumer. Each takes work in order, so everything queued earlier is done first. Then `join` them with a time limit, and record what was left.

## 6
In Go, `ch <- item` hands the value over, and by convention the sender stops using it. Because only one party owns an item at a time, its fields need no locking.

## 7
Two consumers may finish “create order” after “cancel order”. Hash the order ID to choose a consumer's own queue, so one key's events are processed in order while different keys run in parallel.
