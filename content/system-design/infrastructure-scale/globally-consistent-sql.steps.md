## 1
The application sees ordinary tables and transactions, while the system decides where each range lives. A transfer between two users may touch two continents.

## 2
With five replicas, two can fail. Every write waits for the nearest majority, so replica placement sets the write latency. Data is split into many such ranges, so leaders and load spread across all the machines.

## 3
If a payment commits, then a second one that depends on it gets a smaller timestamp from a slow clock, readers see effects before causes. Waiting out the known clock uncertainty before confirming a commit removes this possibility.

## 4
With uncertainty of a few milliseconds, the wait is that long. Better clocks mean shorter waits; this is why the hardware matters.

## 5
This is two-phase commit where each participant is itself replicated, removing its classic weakness of a coordinator that dies and leaves locks held.

## 6
A report can read a consistent picture of the whole database without blocking a single writer, possibly slightly in the past.

## 7
Storing order lines beside their order keeps most transactions inside one group. A badly chosen key spreads every write across the world.

## 8
Three replicas in one region survive a machine loss; surviving a region loss needs copies in three, at higher write latency.
