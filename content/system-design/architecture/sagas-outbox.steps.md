## 1
Each service owns its database, so one commit cannot cover all three. Two-phase commit would lock rows across services and stall everyone when one is slow, so it is rarely used here.

## 2
Publishing first is no better: the event goes out and the database write fails, announcing an order that does not exist. Any pair of separate writes can be interrupted between them.

## 3
`BEGIN; INSERT orders; INSERT outbox; COMMIT`. The relay polls the table or reads the database's change log. If it crashes after publishing, it publishes again, so consumers check the event ID.

## 4
The orchestrator stores state such as “payment done, reserving stock”. After a restart it continues from there. The alternative, choreography, lets services react to each other's events, which is harder to follow beyond a few steps.

## 5
A refund is a new action, not an erasure: the customer saw the charge. Order steps so those hard to undo, such as sending an email, come last, and show “pending” until the saga completes.
