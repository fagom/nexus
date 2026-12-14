## 1
A transfer must check the balance inside a transaction. The history screen wants a month of entries with merchant names, joined and sorted. Serving both from normalised tables makes reads slow or writes contended.

## 2
A balance of 70 is stored as deposit 100 then withdraw 30. A command that would overdraw is rejected before any event is written. A version number on the stream stops two writers appending at once.

## 3
One projector keeps current balances, another a searchable history, a third daily totals. Each consumes the same events and can be written later, then filled by replaying from the start.

## 4
Reads are spread over replicas and caches without touching the event store. They lag by milliseconds or seconds, so the screen after a payment may need to show the pending entry itself.

## 5
Replaying a million events per account is slow, hence periodic snapshots. To erase a user from an append-only log, teams encrypt personal fields with a per-user key and delete the key.
