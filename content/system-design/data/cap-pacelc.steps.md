## 1
Both replicas normally exchange changes within about 80 ms, so users see local reads and writes that agree shortly after. The design question is what happens when that exchange stops.

## 2
A cable fault or a misconfigured router is enough. Each region is healthy and reachable by its own users, yet neither knows what the other has accepted since.

## 3
For a balance, CP means one side returns an error so money is not spent twice. For a shopping cart, AP means both accept additions and merge them when the link returns.

## 4
Waiting for Europe to confirm a write made in the US adds roughly 80 to 100 ms to every write, all year, to protect against a rare event.

## 5
Route balance changes to one home region and confirm synchronously there; serve profile views and counters from the nearest replica. Say which staleness each screen can tolerate.
