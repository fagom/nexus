## Requirements to agree

- Several levels, several entrances and exits.
- Spot sizes: motorcycle, compact, large. A vehicle may use a larger spot than it needs.
- On entry: assign a spot and issue a ticket. On exit: compute the fee and free the spot.
- Show free counts per level and size.
- Out of scope: payment processing, number-plate recognition, reservations (but be ready to add them).

## The model

```python
@dataclass(frozen=True)
class Ticket:
    id: str
    plate: str
    spot_id: str
    entered_at: datetime

class Spot:
    id: str
    level: int
    size: Size
    ticket_id: str | None
```

`Vehicle` can be a plate and a size. Subclasses such as `Car` and `Truck` add nothing until they behave differently. `ParkingLot` offers `park`, `leave` and `free`. Two policies are injected: an allocator and a pricing rule.

## Allocation

A naive scan over all spots is fine for hundreds and awkward for many thousands. Keep, per size, a set or heap of free spot ids. With a heap ordered by distance to the entrance, the nearest free spot comes out in logarithmic time. With several entrances each may want a different ordering, so either keep one heap per entrance and discard stale entries lazily, or settle for "lowest level first". State the trade-off and choose the simple one unless asked.

The fit rule is an ordered list of acceptable sizes per vehicle: a motorcycle tries motorcycle, then compact, then large. This avoids a conditional that grows with every new type.

## Pricing

Keep the rule pure: it takes entry time, exit time and spot size, and returns an integer number of cents. Purity makes boundary cases cheap to test: exactly one hour, one second over, a stay across midnight, a daily cap, a change of rate during the stay. Pass the clock in rather than calling `now()` deep inside. Store times in UTC, because daylight saving changes create hours that happen twice or never.

## Concurrency

The critical section is small: take a free spot and record the ticket. In a single process:

```python
with self.lock:
    spot = self.allocator.pick(vehicle)
    if spot is None:
        raise LotFull()
    spot.ticket_id = ticket.id
```

One lock for the whole lot is correct and, for a car park, entirely sufficient: entries take seconds and the lock is held for microseconds. Say so before offering per-size locks. Across many servers, let the database decide:

```sql
UPDATE spots SET ticket_id = $1 WHERE id = $2 AND ticket_id IS NULL;
```

If no row changes, someone else won; pick another spot. A unique index on active tickets per plate stops the same car entering twice.

## Failure cases worth raising

- **Lost ticket**: look up by plate, or charge a fixed maximum.
- **Gate opens but the car leaves**: a ticket should expire or be voided if no spot sensor confirms arrival.
- **Sensor disagrees with records**: the database is the record; flag the spot for an attendant.
- **Network down at a gate**: decide whether the gate fails open (lose revenue) or closed (queue cars). This is a product decision worth naming.

## Extensions

Electric charging and accessible spots are features, not sizes. Model them as a set on the spot and a set of needs on the vehicle. Reservations add a time-bounded claim, which changes "free" from a flag into a question about an interval. Valet parking changes who chooses the spot and nothing else. Each follow-up should touch the allocator or the pricing rule and leave tickets and gates alone. If your design cannot show that, find the missing seam and add it in front of the interviewer.
