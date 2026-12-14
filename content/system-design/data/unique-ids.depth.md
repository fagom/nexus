## Decisions and trade-offs

- **Random or time-ordered:** random ids need no coordination and scatter index inserts; time-ordered ones index well and reveal creation time.
- **Size:** 64-bit is compact; 128-bit removes most coordination.
- **Sequential public ids** let others guess and count your records.

## How it fails

A clock stepping backwards makes a time-based generator repeat or go out of order. Two machines configured with the same worker number produce duplicates. A counter service becomes a single point of failure. JavaScript loses precision on 64-bit integers sent as JSON numbers, so identifiers change silently in the browser.

## In production

Assign worker numbers automatically with a lease, and refuse to generate if the clock has moved back. Send large ids as strings. Keep a unique constraint in the database as the last line of defence, and alert on violations. Do not treat an unguessable id as permission: check authorisation on every access.
