## 1
Producers add to the end and consumers read by offset, so no record is updated in place. Old segments are deleted whole by age or size.

## 2
Ten consumer groups add no write load. Recent data is served from memory without being copied through the application. A new consumer can start from the beginning and rebuild its state without affecting the others.

## 3
With `acks=all` and at least two in-sync copies required, an acknowledged record survives one broker loss. Looser settings are faster and can lose data.

## 4
A replica that fell behind leaves the in-sync set. Allowing it to lead keeps the partition available and discards committed records, a choice you set deliberately. Placing replicas in different zones means one zone failing leaves a complete copy.

## 5
Effects outside the log, such as an email, need their own deduplication by event ID, whatever the broker guarantees. Transactions within the log can cover consume and produce together, but stop at its edge.

## 6
With 20 partitions, at most 20 consumers in a group share the work. One busy customer can leave 19 idle. Choose the key for both ordering and spread, such as order ID rather than country.

## 7
A replacement broker then copies hours rather than weeks of data. Reads of old data are slower, which suits replays. This also makes keeping months of history affordable for reprocessing after a bug.
