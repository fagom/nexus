## 1
Ask about vehicle sizes, several floors, entrance gates and pricing. Agree that card processing is another system. The answers decide which classes are needed.

## 2
`ParkingSpot(size, vehicle)`, `Ticket(spot, plate, entered_at)` and `ParkingLot(spots, allocator, pricing)`. A `Level` class is worth adding only if levels have behaviour of their own.

## 3
`allocator.choose(vehicle, free_spots)` returns one spot or none. Keeping a sorted set of free spots per size makes the choice O(log n), where scanning every spot is O(n).

## 4
`fee = pricing.price(ticket.entered_at, now)`. Define the rounding: 61 minutes charged as two hours? Use integer paise or cents, and pass the time in, so tests do not depend on the clock.

## 5
Gate A and gate B both see spot 12 free and both assign it. Hold the lot's lock across choosing and marking. The critical section is tiny, so one lock is enough here.

## 6
With servers at several sites sharing a database, a mutex helps no one. `UPDATE spots SET ticket=? WHERE id=? AND ticket IS NULL` succeeds for exactly one; the loser picks another spot.

## 7
An electric car prefers a charger, a reservation removes a spot for a time window. Show that the allocator and pricing change while park and leave stay as they are.
