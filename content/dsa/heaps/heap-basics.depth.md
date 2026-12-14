## Real costs and memory

An array with implicit children, compact and allocation free. Peek is constant; push and pop are logarithmic; building from a list is linear. There is no efficient search or arbitrary removal, so cancelled items are usually marked and skipped.

## Where it is used

Timers, schedulers, priority queues and shortest-path algorithms.
