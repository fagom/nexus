## 1
The choice mostly follows from your write rate and how you read.

## 2
This is write amplification: a small change costs far more bytes on disk.

## 3
Batching helps, but random page writes remain the limit.

## 4
A crash loses nothing, because the log rebuilds the memtable.

## 5
Deleted data still occupies space until compaction removes it.

## 6
Measure with your own workload, since both designs have been tuned to cover each other's weaknesses.
