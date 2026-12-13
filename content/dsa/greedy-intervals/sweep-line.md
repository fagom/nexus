## Recipe

1. Turn intervals into start and end events.
2. Sort by time; decide the order of ties (end before start if touching meetings can share a room).
3. Sweep, updating a counter or a structure of active items.

## Heap variant

Keep the end times of rooms in use; reuse the earliest if it has finished. This also tells you **which** room.

## In systems

Capacity planning from request logs, peak concurrent connections, and detecting double bookings.
