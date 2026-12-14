## Going deeper

A consumer that pauses too long between polls is assumed dead and its partitions move, causing duplicates. Processing a partition in parallel needs care so that offsets are committed only up to the last contiguous finished message. Retrying in place blocks the partition; retry topics let others proceed and give up ordering. Producers should set the key deliberately, since a null key spreads related events.

## Harder questions, answered

**How do you handle a poison message in an ordered stream?** Decide whether order or progress matters more: park all later events for that key, or dead-letter and accept the gap.

**How do you drain a large backlog?** Scale consumers up to the partition count, protect downstream systems and discard work that has expired.
