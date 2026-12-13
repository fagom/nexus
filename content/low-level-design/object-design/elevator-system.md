## Agreeing the problem

Ask how many cars and floors, whether all cars serve all floors, and what you are optimising: average wait, worst wait, or energy. Name the requests precisely. A **hall call** is (floor, direction) from a landing. A **car call** is a destination pressed inside one car. Confusing the two is the most common modelling mistake.

## Objects

- `Car`: current floor, direction, door state, a set of stops. Its methods are `add_stop` and `step`.
- `Dispatcher`: receives hall calls, asks a policy which car should take each, and tracks which calls are unserved.
- `DispatchPolicy`: a pure function from the cars' states and a call to a car.
- `Controller` loop: moves each car, opens doors, clears stops.

Buttons and displays observe state; they do not own logic.

## Serving stops

Keep stops above and below the current floor separately, or one sorted set. While moving up, stop at the next requested floor above; when none remain, turn round. This sweep is called SCAN (the variant that turns at the last request rather than the end of the shaft is LOOK). It bounds how long any request waits to roughly two sweeps, which first-come-first-served cannot promise.

A subtlety interviewers enjoy: a hall call "floor 5, down" should not stop a car that is passing 5 on the way **up**, or passengers board in the wrong direction. So stops carry a direction, or the car keeps separate up and down sets.

## Dispatching

A simple cost works well:

```text
if car is idle:                      cost = distance
elif moving towards and same way:    cost = distance
else:                                cost = distance to end of sweep + back to floor
cost += penalty * stops already queued
```

Pick the lowest. Add a small term that grows with the age of a waiting call so nothing is postponed for ever. Real buildings use destination dispatch, where riders choose a floor in the lobby and are grouped by destination; mention it as an extension that changes the input to the policy, not the car.

## State and safety

Car states are idle, moving up, moving down, doors open, and out of service. The transitions, not the callers, guarantee that doors open only when stopped and that the car does not move with doors open. Door obstruction and overload keep the car in "doors open". A fault moves it to out of service and returns its pending hall calls to the dispatcher.

## Concurrency

Button presses come from many places at once. Rather than locking every field, give each car one owning thread or event loop with an inbox. All changes to the car happen there, so its invariants cannot be observed half-updated. The dispatcher needs only snapshots; a slightly stale snapshot produces a slightly worse assignment, never an unsafe one. Say that distinction explicitly.

## Testing

Because the policy is pure and the car is a state machine driven by `step()`, a simulator needs no real time. Feed it a recorded or generated stream of calls and compare policies on 95th percentile wait, longest wait and distance travelled. This is the answer to "how do you know your scheduler is better?"
