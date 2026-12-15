## 1
The arithmetic rules out delivering everything. A person can read a few comments a second, so the problem is choosing which, not delivering all. State that viewers may see different samples, and confirm that is acceptable.

## 2
Spam filtering and limits run before fan-out, when rejecting costs one operation rather than two million. Keep this path fast, since the author is waiting to see their comment appear. Reject duplicates by a client-supplied ID, so retries do not post twice.

## 3
Each gateway holds perhaps a hundred thousand connections. Server-Sent Events suit this one-way flow, with comments posted by ordinary requests. A plain request per second from each viewer would cost far more.

## 4
Two million viewers on 20 gateways means 20 messages across the network, then local loops in memory. A small registry records which gateways have viewers for each stream.

## 5
Sampling keeps the stream readable, and each viewer's own comment is always shown to them. Batches every second or so cut overhead. Moderator and host messages can be given priority so they are never dropped.

## 6
A slow phone must not make the server hold thousands of messages. Keep a short ring buffer and skip ahead. One slow client must never delay the others on the same gateway.

## 7
A hundred thousand reconnects spread over several seconds, with spare gateway capacity, avoid a second failure. Without jitter they all return in the same second and overload the next gateway. Clients then ask for comments since the last ID they saw.

## 8
Lowering the per-viewer rate reduces bandwidth and CPU immediately, a gentle degradation most viewers will not notice. Decide this behaviour before a big event, and test it under load. Tell viewers nothing is broken: the stream simply shows a sample.
