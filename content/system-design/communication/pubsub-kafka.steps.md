## 1
A slow analytics service now makes checkout slow, and an outage there fails orders. The order service also has to know every consumer's address and retry rules.

## 2
`OrderPlaced` with the order ID and details is appended once. Consumers that are down miss nothing, since the log keeps it for, say, seven days.

## 3
Each group stores how far it has read. Billing at offset 10,000 and analytics at 7,500 are independent. Lag, the distance from the end, is the number to monitor.

## 4
With 12 partitions, up to 12 consumers in a group work in parallel. Events with one key always go to one partition. Adding partitions later changes that mapping, so choose generously.

## 5
A consumer that charges a card and crashes before committing will see the event again. Record the event ID in the same transaction as the effect, or make the operation naturally repeatable.
