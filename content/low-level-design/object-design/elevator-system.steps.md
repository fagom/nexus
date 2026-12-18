## 1
### A building, several cars

Think of a 20-storey office tower in Bengaluru at 9:00 on a Monday. Hundreds of people press the call button in the lobby; three or four lifts shuttle up and down. Nobody coordinates by hand, yet when you press "up" on the 12th floor, *some* lift arrives, usually the sensible one. Behind that is a small piece of software making many decisions per second: *which car should answer this call, and in what order should each car visit floors?*

An elevator is a classic design prompt because it mixes **scheduling** (which car, which order), a **state machine** (doors, moving, idle) and **concurrency** (buttons keep arriving). The caption sets the scope: *"Agree on the number of floors and cars, the two kinds of request, and what may be ignored: weight limits and fire mode can be extensions."*

### Questions to ask

- **How many floors and how many cars?** Say 20 floors and 3 cars. A single car is a very different (much simpler) problem
- **What kinds of request exist?** Two: a **hall call** (a button on a floor: up or down) and a **car call** (a button inside the car: go to floor 9)
- **Is it one bank of cars or zones?** (Low-rise and high-rise cars)
- **What are we optimising?** Average wait? Worst-case wait? Energy?
- **What can we ignore for now?** Weight limit, door-hold button, fire mode, maintenance mode. Say them as *extensions* you'd add later

### The written requirements

```
Building: 20 floors (0-19), 3 cars, one bank.
Requests:
  hall call  (floor, direction)  → some car must come
  car call   (car, floor)        → that car must go there
Behaviour:
  a car serves stops in its direction of travel, then reverses
  doors open on arrival, close after a short time
Out of scope for now: weight limit, fire mode, door-hold, VIP keys
Concurrency: buttons are pressed while cars are moving
```

### The core objects, previewed

```
Hall button ─▶ Dispatcher ─▶ chooses a Car ─▶ Car controller
Car button  ────────────────────────────────▶ Car controller
```

- A **hall button** produces a *hall call*
- The **Dispatcher** decides which car takes it (step 4)
- Each **Car** has its own **controller**: it keeps a set of stops, a direction, and a state (steps 3 and 5)
- **Policy** is a replaceable rule for choosing the car (step 4)

### Why this isn't just "go to the nearest request"

Imagine one car at floor 1 and requests for floors 10, 2 and 15. If you always go to the *nearest unserved* request you'd do 2, then 10, then 15: fine here. Add a request at floor 3 while moving toward 15 from 2, and you have to decide whether to turn back. Without a rule you get a car that **bounces**, and everyone waits longer. Step 3 gives the rule.

### Reading the diagram

Four boxes: `hall button(floor, up/down)`, `Dispatcher`, `Car A(controller)` and `Car B(controller)`, with arrows `hall>disp`, then `disp>a1` and `disp>a2`. **The hall button never talks to a car directly; the dispatcher stands between.** Say why a car button won't need to pass through the dispatcher (look ahead to step 2).

### What an interviewer will push on

*"Design an elevator system."* "I'd first ask how many floors and cars, and what request types exist. There are two: hall calls, up or down at a floor, and car calls from inside. I'd note that I'm ignoring weight limits and fire mode for now. The core is a dispatcher that assigns hall calls to cars, and a per-car controller that serves stops in order."

*"What are you optimising for?"* "Typically average wait time, with attention to the tail, the worst waits. I'd confirm with the interviewer and say the choice drives the dispatch policy."

> **New words**
> - **Hall call:** a request from a floor: "up" or "down".
> - **Car call:** a request from inside the car: a destination floor.
> - **Dispatcher:** the component that assigns hall calls to cars.
> - **Controller:** the component that runs one car's behaviour.
> - **Bank:** a group of elevators serving the same floors.

### Check yourself

**1. What two kinds of request exist?**
Hall calls (floor and direction) and car calls (destination floor from inside).

**2. Name two things that can be left out of the first version.**
Weight limits and fire mode (also door-hold and maintenance mode).

## 2
### Calls: two different requests

It looks like "someone wants a lift", but there are two quite different requests. The caption: *"A hall call says 'floor 7, going down'. A car call says 'take me to 2'. Only the hall call needs choosing among cars."*

### The difference

| | Hall call | Car call |
|---|---|---|
| Pressed at | A floor | Inside a car |
| Carries | Floor + direction (up/down) | Destination floor |
| Which car? | **Undecided**: any car could serve it | **Already decided**: the car you're in |
| Who handles | Dispatcher chooses a car | Goes straight to that car |

A hall call carries a **direction** because the person on floor 7 pressing "down" wants a car that is **going down** (or will go down after). A car that's passing floor 7 going up shouldn't stop for them. A car call has no direction: you're already inside, you just say where.

### Modelling them

```python
from dataclasses import dataclass
from enum import Enum

class Direction(Enum):
    UP = 1
    DOWN = -1
    IDLE = 0

@dataclass(frozen=True)
class HallCall:
    floor: int
    direction: Direction            # UP or DOWN, never IDLE

@dataclass(frozen=True)
class CarCall:
    car_id: int
    floor: int
```

Both are small immutable records: *requests are facts*, so freeze them. The dispatcher receives `HallCall`s; each car's panel produces `CarCall`s for that car.

### Flows

```
hall button ──▶ HallCall(7, DOWN) ──▶ Dispatcher.assign(call) ──▶ car.add_stop(7, DOWN)
panel (car 2) ─▶ CarCall(2, floor=2) ───────────────────────────▶ car2.add_stop(2)
```

The picture adds a box `car buttons` (the panel) with a direct arrow to `Car B` (`panel>a2`), skipping the dispatcher. **Only hall calls pass through the dispatcher.**

### An important observation: a hall call isn't "done" until served

Once the dispatcher assigns `HallCall(7, DOWN)` to Car B, the call is *claimed*. But what if Car B breaks down? What if another car becomes a better fit? Keep the assignment visible so it can be **reassigned**. This is why step 5's callout says a faulty car must hand its hall calls back.

### Dedupe

Five people press "down" on floor 7. One lift is enough. The dispatcher should treat identical pending hall calls as **one** (store them in a set keyed by `(floor, direction)`). Likewise, pressing the same car button twice shouldn't add two stops; a **set of stops** per car handles this automatically.

### Edge cases to mention

- A person presses "up" at the **top floor** or "down" at the **ground floor**: invalid; reject or ignore
- A car call for the **floor the car is already at**: open the doors
- A call for a floor outside the building: reject at the boundary (validate early)
- A person boards a car going "up" and presses a floor *below*: ignore, or treat as a stop for the next downward trip (a policy choice; say which)

### Why separate the types?

If both were the same class `Request(floor)`, you'd lose the direction and the "who decides" distinction, and the dispatcher would have to guess. Two small types make the types themselves explain the model, and the compiler or type checker catches a car call passed where a hall call belongs.

### Reading the diagram

A new box, `car buttons`, appears with an arrow to Car B only (`panel>a2`). The existing arrows `hall>disp`, `disp>a1` and `disp>a2` remain. **There are now two entrances to a car: via the dispatcher (hall calls) and directly (car calls).** Say which box would need to know about both kinds of request.

### What an interviewer will push on

*"What kinds of requests are there?"* "Hall calls, with a floor and direction, which need a car chosen; and car calls, with just a destination, which belong to the car you're in. Only hall calls go through the dispatcher."

*"Why does a hall call carry a direction?"* "The person wants a car heading their way. A car passing in the opposite direction shouldn't stop for them, and the direction lets the scheduler combine the stop with the right trip."

> **New words**
> - **Direction (UP / DOWN / IDLE):** which way a car is heading, or none.
> - **Immutable record:** a fixed set of facts, like a request.
> - **Dedupe:** treat repeated identical requests as one.
> - **Assign:** hand a hall call to a specific car.

### Check yourself

**1. Which request needs the dispatcher to choose a car?**
The hall call; a car call is already tied to the car it was pressed in.

**2. Why keep pending hall calls in a set?**
Many people pressing the same button should count as one call.

## 3
### One car: finish the direction first

Take one car and a handful of stops. In what order should it visit them? The caption: *"A car keeps a set of stops. It serves those ahead in its direction, then turns. This is the SCAN rule from disk scheduling."* And the callout: *"First come, first served sends the car bouncing up and down and lengthens every wait."*

### First come, first served: the bad rule

A car at floor 5 gets requests in this order: **floor 9, floor 2, floor 8, floor 3.** If it serves them in arrival order:

```
5 → 9 (4 floors) → 2 (7) → 8 (6) → 3 (5)  =  22 floors travelled
```

It crosses the same floors again and again. Every passenger waits longer than needed. It's like a delivery rider who visits addresses in the order the orders were placed, ignoring that three of them are on the same road.

### The SCAN rule (the "elevator algorithm")

Operating-system designers solved the same problem for **disk heads** and named it SCAN, also called the elevator algorithm: *keep moving in the current direction, serving every stop on the way, and only reverse when there is nothing further ahead.*

Same requests, car at floor 5 moving **up**:

```
Stops: {2, 3, 8, 9}
Going up from 5: serve 8, then 9      (4 floors: 5→8→9 = 4)
Nothing above 9 → reverse
Going down: serve 3, then 2           (9→3→2 = 7)
Total: 4 + 7 = 11 floors
```

Half the distance, and nobody waited for a pointless reversal. Also a stop requested *while* the car moves, say floor 7 pressed when the car is at 6 heading up, gets served **on the way**, for free.

### The state of one car

```python
class Car:
    def __init__(self, car_id, floor=0):
        self.id = car_id
        self.floor = floor
        self.direction = Direction.IDLE
        self.stops: set[int] = set()        # floors to visit
```

The caption's `changes` line: `+ per-car stop set and direction`. A **set** because duplicates must collapse and because order is decided by the rule, not by arrival.

### Choosing the next stop

```python
def next_stop(self) -> int | None:
    ahead = [f for f in self.stops
             if (f - self.floor) * self.direction.value > 0]      # in the direction of travel
    behind = [f for f in self.stops
              if (f - self.floor) * self.direction.value < 0]

    if self.direction == Direction.UP and ahead:
        return min(ahead)                    # the nearest one above
    if self.direction == Direction.DOWN and ahead:
        return max(ahead)                    # the nearest one below
    if behind:                               # nothing ahead: turn around
        self.direction = Direction.UP if self.direction == Direction.DOWN else Direction.DOWN
        return self.next_stop()
    if self.floor in self.stops:
        return self.floor
    self.direction = Direction.IDLE
    return None
```

Walk through the example: floor 5, UP, stops `{2,3,8,9}`. `ahead` = `[8, 9]` (above 5); `min = 8`. After visiting 8 and 9 (removing them), `ahead` is empty, `behind = [2, 3]`, so reverse to DOWN; `ahead` (below) is `[2, 3]`, take the nearest below the current floor, `max = 3`, then 2. Idle when empty.

### Trace table

| Step | Floor | Direction | Stops left | Action |
|---|---|---|---|---|
| 0 | 5 | UP | {2,3,8,9} | Next = 8 |
| 1 | 8 | UP | {2,3,9} | Open doors, remove 8 |
| 2 | 8 | UP | {2,3,9} | Next = 9 |
| 3 | 9 | UP | {2,3} | Open doors, remove 9 |
| 4 | 9 | UP→DOWN | {2,3} | Nothing ahead: reverse; next = 3 |
| 5 | 3 | DOWN | {2} | Open, remove 3; next = 2 |
| 6 | 2 | DOWN | {} | Open, remove 2; direction → IDLE |

### Fairness: can anyone starve?

SCAN has a nice property: **every stop is served within one sweep up and one sweep down**, so no request waits forever. A variant, **LOOK**, reverses at the last requested stop (as above) rather than going to the building's end; **C-SCAN** only serves in one direction and jumps back, giving more even waits for very tall buildings. Name them; know that the simple SCAN/LOOK version is what you'd code.

### Hall calls and direction

A stop added from a hall call carries a **direction**. A car going UP shouldn't pick up a "down" call at floor 8 on the way up (the person would be carried the wrong way). It records the stop, and serves it **on the downward leg**. In code, keep stops as `(floor, direction_wanted)` for hall calls and plain floors for car calls, or two sets: `up_stops` and `down_stops`.

### Reading the diagram

A `Car state` box joins, with an arrow `a1>door` from Car A: each car has **its own** stops and direction, and a door behaviour. **The scheduling happens inside one car, independent of the others.** Say what `next_stop` would return for a car at floor 4 going UP with stops `{1, 6}`.

### What an interviewer will push on

*"In what order does a car serve its stops?"* "It continues in its current direction, serving every stop on the way, and reverses only when nothing remains ahead. That's the SCAN or elevator algorithm from disk scheduling. It travels far less than first-come-first-served and guarantees no stop waits forever."

*"What's wrong with first come, first served?"* "The car zigzags across the same floors repeatedly, wasting travel and lengthening everyone's wait."

> **New words**
> - **SCAN / elevator algorithm:** serve all requests in the direction of travel, then reverse.
> - **LOOK:** SCAN variant that reverses at the last request rather than the end of the building.
> - **Starvation:** a request that is never served.
> - **Sweep:** one pass in one direction.
> - **Stop set:** the floors a car still has to visit.

### Check yourself

**1. Car at floor 5 going UP with stops {2,3,8,9}: what is the visiting order?**
8, 9, then reverse: 3, 2.

**2. Why is the stop collection a set?**
Duplicate presses collapse into one stop, and the order is chosen by the rule, not by arrival.

## 4
### Dispatch: who takes the call

Now the part that makes a multi-car system feel smart. A hall call arrives, say floor 7 going down. Which of the three cars should answer? The caption: *"A dispatcher scores each car for a hall call: distance, direction, and stops already queued. The policy is pluggable."*

### Scoring each car

For each car, compute a **cost**: roughly *how long until this car could pick the person up?* Lower is better. Consider three cars when a "floor 7, DOWN" call arrives:

| Car | At floor | Direction | Stops | Verdict |
|---|---|---|---|---|
| A | 2 | IDLE | none | Free, 5 floors away |
| B | 9 | DOWN | {4} | Heading down, passes floor 7 on the way: **very good** |
| C | 3 | UP | {12} | Going up past 7, would have to go to 12 and come back: **bad** |

Intuition: Car B is already going the right way and will pass 7, so adding the stop costs it almost nothing. Car A is free but needs to travel. Car C is going the wrong way.

### A simple cost function

```python
def cost(car, call) -> int:
    distance = abs(car.floor - call.floor)

    if car.direction == Direction.IDLE:
        return distance                                   # just go there

    moving_toward = (call.floor - car.floor) * car.direction.value > 0
    same_direction = car.direction == call.direction

    if moving_toward and same_direction:
        return distance + 2 * len(car.stops_between(car.floor, call.floor))  # on the way, plus stops en route
    # otherwise it must finish its sweep first, then come back
    return (car.furthest_stop_distance()) + distance + 10    # penalty
```

Add roughly `2 seconds` per intermediate stop (doors open and close) and a penalty for wrong direction. These numbers aren't sacred; the point is **score by what delays the passenger**, and let tests tune them.

For the table above: cost A = 5; cost B = |9−7| = 2, same direction, stops between 9 and 7: none → 2; cost C = going up, wrong direction → big. **Car B wins.**

### The dispatcher and its pluggable policy

```python
class DispatchPolicy(ABC):
    @abstractmethod
    def choose(self, cars, call: HallCall) -> "Car": ...

class LowestCost(DispatchPolicy):
    def choose(self, cars, call):
        return min(cars, key=lambda c: cost(c, call))

class Dispatcher:
    def __init__(self, cars, policy: DispatchPolicy):
        self._cars = cars
        self._policy = policy
        self._pending: dict[HallCall, "Car"] = {}

    def hall_call(self, call: HallCall):
        if call in self._pending:
            return                                        # dedupe: already assigned
        car = self._policy.choose([c for c in self._cars if c.healthy], call)
        self._pending[call] = car
        car.add_stop(call.floor, call.direction)
```

The picture adds a `Policy` box between the dispatcher and the cars (`disp>pol`). **The dispatcher coordinates; the policy decides.** That's the strategy pattern from the behavioural lesson.

### Why pluggable?

Because "best" depends on the building and the hour:

| Policy | Idea | Suits |
|---|---|---|
| **Nearest car** | Closest car by distance | Tiny building, simple |
| **Lowest cost** (above) | Distance + direction + queued stops | General |
| **Zoning** | Each car serves a floor range | Skyscrapers (express/local) |
| **Destination dispatch** | Passengers enter their floor at the lobby; group them | Modern towers |
| **Energy saving** | Prefer cars already moving | Off-peak |

Because the policy is an interface, switching or A/B comparing them (step 7) means swapping one object.

### Reassigning

The dispatcher keeps `_pending` so that when a better situation arises, or a car is withdrawn, it can **re-run** the policy for calls not yet served. Some systems reassign continuously (every second), which improves waits but can confuse passengers when the "assigned" lift indicator changes. A real-world compromise: lock the assignment once a car is within a floor or two.

### Complexity

For `n` cars, each call costs O(n) to score (n is small, 3 to 8). No concern. In a destination-dispatch system with hundreds of simultaneous passengers, grouping becomes the heavier computation. Mention it and move on.

### Reading the diagram

A `Policy` box appears with `disp>pol` leaving the dispatcher; the existing `disp>a1` and `disp>a2` arrows show the chosen car receiving the call. **The dispatcher consults the policy, then forwards the call.** Say what the cost of Car C would be relative to A and B in the table, and why.

### What an interviewer will push on

*"How does the dispatcher pick a car for a hall call?"* "It scores each healthy car by how long it would take to reach the caller: distance, whether it's heading the right way, and how many stops are already queued on the way, and picks the lowest. The scoring is a swappable policy, so zoning or destination dispatch can replace it."

*"How do you avoid two cars answering the same call?"* "The dispatcher keeps a pending set keyed by floor and direction, so a repeated call is ignored, and a call is assigned to exactly one car at a time."

> **New words**
> - **Cost function:** a score for how good or bad an option is; lower is better.
> - **Policy (strategy):** a swappable decision rule.
> - **Zoning:** assigning each car a range of floors.
> - **Destination dispatch:** passengers choose their floor before boarding, and the system groups them.
> - **Pending set:** hall calls that are assigned but not yet served.

### Check yourself

**1. Why is a car moving down past floor 7 a good answer for a "7, down" call?**
It will reach the floor soon, on its way, with almost no extra travel.

**2. Why is the policy an interface?**
The best rule changes with the building and the hour, and a new rule should not require editing the dispatcher.

## 5
### State: make illegal moves impossible

An elevator that moves with its doors open is a lawsuit. The caption: *"Moving with doors open must not be expressible. The car's states allow only safe transitions, whatever the dispatcher asks."* Safety is not something you hope the scheduler remembers; it's something the **structure** enforces. That's the state pattern, from the behavioural lesson, at its most useful.

### The states

A car at any moment is in exactly one:

```
IDLE            stopped, doors closed, nothing to do
MOVING_UP       travelling up, doors closed
MOVING_DOWN     travelling down, doors closed
DOORS_OPENING   stopped at a floor, doors opening
DOORS_OPEN      stopped, doors open, passengers boarding (timer running)
DOORS_CLOSING   doors closing; obstruction sensor active
OUT_OF_SERVICE  fault or maintenance
```

And the **allowed transitions**:

```
IDLE ──has stops──▶ MOVING_UP/DOWN ──arrived──▶ DOORS_OPENING ──▶ DOORS_OPEN
DOORS_OPEN ──timer──▶ DOORS_CLOSING ──closed──▶ IDLE or MOVING_*
DOORS_CLOSING ──obstruction──▶ DOORS_OPENING        (re-open)
any state ──fault──▶ OUT_OF_SERVICE
```

No arrow leads from `DOORS_OPEN` to `MOVING_UP`. That move **doesn't exist**: you must pass through `DOORS_CLOSING` and reach "closed" first.

### State classes

```python
class CarState(ABC):
    def move(self, car, direction):   raise IllegalTransition(f"cannot move in {self}")
    def open_doors(self, car):        raise IllegalTransition(f"cannot open in {self}")
    def close_doors(self, car):       raise IllegalTransition(f"cannot close in {self}")

class Idle(CarState):
    def move(self, car, direction):
        car.state = MovingUp() if direction == Direction.UP else MovingDown()
    def open_doors(self, car):
        car.state = DoorsOpening()

class Moving(CarState):
    def arrive(self, car):
        car.state = DoorsOpening()            # stop, then open: never skip

class DoorsOpen(CarState):
    def close_doors(self, car):
        car.state = DoorsClosing()
    # move() inherited: raises IllegalTransition
```

Every state defines only what it allows; the **base class refuses everything else**. Even if a buggy dispatcher says `car.move(UP)` while doors are open, `DoorsOpen.move` raises. The structure is the safety net, not a convention.

### Safety interlocks beyond the software

Be honest: real elevators have hardware interlocks and safety brakes independent of any software. Say: *"The software state machine is a second layer; the doors' mechanical interlock is the first."* The design shows you understand which layer you control.

### The callout: a faulty car hands calls back

*"A faulty car must hand its hall calls back to the dispatcher."* When Car B enters `OUT_OF_SERVICE`, any **hall calls** assigned to it (people waiting on floors) would wait forever. So the car, on entering the fault state, **returns those calls** to the dispatcher, which reassigns them:

```python
def fail(self):
    self.state = OutOfService()
    for floor, direction in self.take_hall_stops():       # only hall stops, not passengers' car calls
        self.dispatcher.reassign(HallCall(floor, direction))
```

The **car calls** of passengers inside can't be reassigned: they're in a stuck car, which is an emergency-procedure matter, not a scheduling one.

### Testing the machine

A transition table lets you test exhaustively:

```python
@pytest.mark.parametrize("state,action", [
    (DoorsOpen(), "move"), (Moving(), "open_doors"), (DoorsClosing(), "move"),
])
def test_illegal_transitions_raise(state, action):
    car = Car(1)
    car.state = state
    with pytest.raises(IllegalTransition):
        getattr(state, action)(car, Direction.UP) if action == "move" else getattr(state, action)(car)
```

This is why state objects beat scattered `if` checks: you can enumerate and test the whole matrix.

### Alternative: a transition table

If states have little behaviour, a dictionary is shorter:

```python
TRANSITIONS = {
    ("IDLE", "go"): "MOVING", ("MOVING", "arrive"): "DOORS_OPENING",
    ("DOORS_OPENING", "opened"): "DOORS_OPEN", ("DOORS_OPEN", "timeout"): "DOORS_CLOSING",
    ("DOORS_CLOSING", "closed"): "IDLE", ("DOORS_CLOSING", "blocked"): "DOORS_OPENING",
}
```

The behavioural lesson's point stands: use classes when states do real work (the door timer, the motor commands), a table when only the graph differs.

### Reading the diagram

The picture still shows `Car state` as a box attached to the cars (`a1>door`). **Every command to the car goes through that box, so a bad command is refused where it's received.** Say which transition is missing from `DOORS_OPEN`, and which two transitions it must take instead.

### What an interviewer will push on

*"How do you guarantee the car never moves with the doors open?"* "I model the car as a state machine with doors-open, doors-closing, moving and so on. Each state allows only specific transitions and raises an error otherwise, so the move command simply doesn't exist from the doors-open state, whatever the dispatcher asks. Hardware interlocks are the layer beneath."

*"What happens to waiting passengers when a car breaks?"* "The car returns its unserved hall calls to the dispatcher, which reassigns them to healthy cars. Passengers inside are an emergency-procedure concern."

> **New words**
> - **State machine:** a set of states with allowed transitions between them.
> - **Illegal transition:** a move the machine does not allow from the current state.
> - **Interlock:** a safety mechanism that blocks an unsafe action.
> - **Obstruction sensor:** a sensor that detects something in the doorway.
> - **Out of service:** the car is withdrawn from scheduling.

### Check yourself

**1. How does the design make "move with doors open" impossible?**
`DoorsOpen` has no move transition, and the base state raises for anything not explicitly allowed.

**2. Which calls does a failing car return to the dispatcher?**
Its hall calls (waiting passengers), not the car calls of passengers inside.

## 6
### Concurrency: buttons arrive while cars move

Real buildings are busy: people press hall buttons, inside-car buttons, the door timer fires, a sensor reports arrival, all at once. If these events touch a car's state from many threads, you get races: a stop added while `next_stop` iterates the set, a door command crossing a move command. The caption's answer: *"Requests go into a queue per car and one control loop owns the car's state, so no locks are needed inside it."*

### The idea: one owner per car

Instead of letting every thread modify the car, give each car **one thread** (or one event loop) that is the **only** code allowed to touch its state. Everyone else *sends it messages* through a queue:

```
hall button thread ─┐
car panel thread   ─┼─▶ [ inbox queue ] ─▶ car control loop (the only writer)
timer / sensors    ─┘
```

```python
import queue, threading

class CarController(threading.Thread):
    def __init__(self, car):
        super().__init__(daemon=True)
        self.car = car
        self._inbox: queue.Queue = queue.Queue()

    def submit(self, event):               # called by ANY thread; thread-safe
        self._inbox.put(event)

    def run(self):
        while True:
            event = self._inbox.get()      # blocks until something arrives
            self._handle(event)            # only this thread touches self.car

    def _handle(self, event):
        match event:
            case AddStop(floor, direction):   self.car.add_stop(floor, direction)
            case Arrived():                   self.car.state.arrive(self.car)
            case DoorTimerExpired():          self.car.state.close_doors(self.car)
            case Fault():                     self.car.fail()
        self._decide_next_action()
```

`queue.Queue` is already thread-safe, so submitting is safe from anywhere. Inside `_handle`, **one thread at a time** touches the car: **no locks are needed** around the stop set, direction or state. This is the **actor model** (or "confinement"): share by passing messages, not by sharing memory.

### Why this is better than locks everywhere

- **Fewer bugs:** no forgotten lock, no lock-order deadlock
- **Easy to reason about:** events are processed one after another, in order; you can replay a log of events and get the same result
- **Easy to test:** feed a list of events and assert the final state, deterministically
- **Natural fit** for time: "the door timer fired" is just another event

### What the dispatcher needs

The dispatcher reads car positions to score them. If it reads `car.floor` from another thread while the car's loop updates it, it may see a slightly stale value. For *scoring*, slightly stale is fine: a decision made on a position one second old is still reasonable. If you need an exact snapshot, have each controller publish an **immutable status record** (`CarStatus(floor, direction, stops)`) to a shared reference after each event; reading a reference is atomic in Python.

```python
self.status = CarStatus(self.car.floor, self.car.direction, frozenset(self.car.stops))   # replaced whole, never mutated
```

The dispatcher's own state (`_pending`) is touched by many button threads, so give the dispatcher the same treatment: **its own inbox and loop**, or guard it with one small lock.

### Order of events and fairness

A single FIFO queue means a long burst of button presses delays an urgent `Fault` event. Give urgent events priority with a `PriorityQueue`: fault and obstruction first, ordinary stops after.

### Time without sleeping

Door timers and travel times shouldn't block the loop with `time.sleep`. Use **timer events** that post `DoorTimerExpired` to the inbox after N seconds (`threading.Timer`, or an event loop's `call_later`). The loop stays responsive: a new fault arrives instantly even mid-door-wait.

### Trace

```
t=0   Car 2 at floor 4, state DoorsOpen, door timer set for 5 s.
t=1   inbox ← AddStop(9)         handled: stops {9}
t=2   inbox ← AddStop(2, DOWN)   handled: stops {9, 2}
t=5   inbox ← DoorTimerExpired   handled: DoorsOpen → DoorsClosing
t=6   inbox ← DoorsClosed        handled: next_stop = 9 (up) → MOVING_UP
```

Every event is handled to completion before the next begins, so there is no moment where a stop is half-added.

### Reading the diagram

The picture is the same: dispatcher, policy, two cars, `Car state` and `car buttons`. **Each car box is now a loop with an inbox**, and every arrow into it (`disp>a1`, `disp>a2`, `panel>a2`) is a message put in that inbox. Say which arrows would be placed in Car B's inbox.

### What an interviewer will push on

*"Buttons are pressed while the car moves. How do you avoid races?"* "Each car has a single control loop that owns its state, and everything else, hall assignments, panel presses, timers, sensors, sends it events through a thread-safe queue. Only that loop mutates the car, so no locks are needed inside it, and I can test it by replaying events."

*"How does the dispatcher see the cars' positions safely?"* "Each controller publishes an immutable status snapshot after handling an event. Slightly stale data is fine for scoring."

> **New words**
> - **Actor model:** each unit owns its state and communicates only by messages.
> - **Confinement:** restricting data to one thread so no locking is needed.
> - **Inbox (queue):** a thread-safe line of incoming messages.
> - **Control loop:** a loop that takes one event at a time and handles it.
> - **Snapshot:** an immutable copy of state at one moment.
> - **Priority queue:** a queue that serves more urgent items first.

### Check yourself

**1. Why does the car's code not need locks?**
Only its own control loop ever touches its state; others send events through a queue.

**2. How should a door timer be implemented without blocking?**
As a timer that posts a `DoorTimerExpired` event to the car's inbox when it fires.

## 7
### Extend: peak hours and priority

The interviewer's last move: *"Now mornings are crazy: everyone arrives between 8:45 and 9:30 and goes up from the lobby."* The caption: *"Morning traffic parks idle cars at the lobby; fire mode overrides the policy. Both change the policy or add a state."* The design was built so that both follow-ups are small.

### Morning peak: a smarter idle rule

In the morning, most calls come **from the lobby, going up**. A car that finishes its trip and sits idle at floor 14 is badly placed. Add an **idle policy** (another strategy):

```python
class IdlePolicy(ABC):
    @abstractmethod
    def where_to_park(self, car, cars, now) -> int: ...

class LobbyInMorning(IdlePolicy):
    def where_to_park(self, car, cars, now):
        if time(8, 30) <= now.time() <= time(10, 0):
            return 0                         # return to the lobby
        return car.floor                     # otherwise stay put
```

An idle car then gets an automatic stop at the lobby. Other versions: *spread idle cars evenly through the building*, or *send one car to the middle*. Change: **a new policy class**, not the car or the dispatcher.

### Dispatch policy by time of day

The dispatcher can hold a different `DispatchPolicy` for peaks. For example, "up-peak mode" might send every car straight to the lobby after dropping passengers and serve upward hall calls first, while "normal mode" uses lowest-cost. The dispatcher switches policy by schedule or by measured traffic:

```python
self._policy = UpPeakPolicy() if self._is_up_peak(now) else LowestCost()
```

### Fire mode: a state that overrides everything

In a fire alarm, lifts must **return to the ground floor and stay**, ignoring all calls. Add one state and one rule:

```python
class FireRecall(CarState):
    # every command except "open at ground" and "firefighter key" is refused
    ...
```

Transition: **any state → FireRecall** on the alarm event (after the car reaches a safe stop and doors operate per code). The dispatcher stops assigning calls to it, and the policy is bypassed. A key switch lets fire crews drive a car manually. That's an extra state plus an extra event, with nothing else rewritten: exactly what the state design buys.

### Other extensions in one line each

| Extension | What changes |
|---|---|
| **Weight limit** | A sensor event; `DoorsOpen` refuses to close above the limit; beeper action |
| **Express / zoned cars** | A dispatch policy that restricts cars by floor range |
| **VIP / priority floors** | A priority field on stops; the stop selection weights it |
| **Destination dispatch** | Hall panel takes the destination floor; the dispatcher groups passengers by direction and floor |
| **Maintenance mode** | A state like `OUT_OF_SERVICE` with a key switch |
| **Door hold** | An event that restarts the door timer |

### The callout: how do you know a policy is better?

*"Say how you would compare policies: replay recorded traffic in a simulator and measure the 95th percentile wait."* This is where a senior answer shines. Opinions about the "best" policy are cheap; **measure**:

1. **Record** real call logs (time, floor, direction) from a typical day, a Monday morning, a Friday evening
2. **Build a simulator** that replays the log against a model of cars (speed, door time) with each policy plugged in
3. **Measure** the waiting time for every call: average, median, and the **95th percentile (p95)**, the wait that only 5% of passengers exceed
4. **Compare policies** on the same log, on several days, and also look at energy, trips and fairness

Why p95 and not just the average? Averages hide bad experiences. A policy can have a nice average while a few people wait three minutes; those are the ones who complain. The tail is what people remember.

### A table of the metrics

| Metric | What it tells you |
|---|---|
| Mean wait | General efficiency |
| p95 / p99 wait | The worst experiences |
| Max wait | Starvation risk |
| Trips / floors travelled | Energy and wear |
| Door cycles | Mechanical wear |

Because the policy is an interface, the simulator can swap implementations without touching the rest. This is the payoff of designing the seam in step 4.

### A tidy summary of the design

```
HallButton / CarPanel  ──▶  Dispatcher ──(DispatchPolicy)──▶ chooses a Car
                                 │
                              Car controller (one loop, inbox queue)
                                 ├─ stops (set), direction  (SCAN/LOOK)
                                 ├─ CarState (idle, moving, doors..., fire, out-of-service)
                                 └─ IdlePolicy
```

### The whole answer, in one minute

> "I scope the building and the two request types: hall calls with a direction, and car calls with a destination, ignoring weight and fire mode at first. Each car keeps a set of stops and serves everything ahead in its direction before turning, the SCAN rule, which avoids the zig-zag of first-come-first-served. A dispatcher scores every healthy car for a hall call by distance, direction and queued stops, and the scoring is a pluggable policy. The car is a state machine, so moving with doors open simply isn't a transition, and a faulty car hands its hall calls back. Each car has one control loop with an inbox, so requests from many threads need no locks. For rush hour I'd add an idle policy that parks cars at the lobby, and fire mode as an overriding state. To compare policies I'd replay recorded traffic in a simulator and measure the 95th percentile wait."

### Reading the diagram

The final diagram is the whole system: `hall button`, `Dispatcher` with its `Policy`, Cars A and B with `Car state`, and `car buttons`. **Each extension lands on one box:** a new idle policy beside the cars, fire mode as a new state in `Car state`, and a new dispatch policy in `Policy`. Pick two extensions and name the box each touches.

### What an interviewer will push on

*"How would you handle morning rush?"* "Add an idle policy that sends free cars to the lobby in the morning window, and perhaps switch the dispatch policy to an up-peak mode. Both are new strategy classes, so the car and dispatcher code stays."

*"How would you add fire mode?"* "A new overriding state reachable from any state on the alarm event, refusing all commands except the recall and firefighter controls, with the dispatcher no longer assigning calls to it."

*"How do you decide which policy is better?"* "Replay recorded traffic in a simulator with each policy plugged in and compare mean and 95th-percentile wait, plus energy and starvation measures. I'd look at several days, not one."

> **New words**
> - **Idle policy:** a rule for where a car waits when it has no work.
> - **Up-peak:** a period when most traffic goes up from the lobby.
> - **Fire recall:** returning all cars to a safe floor in an alarm.
> - **Simulator:** a program that replays recorded traffic against a model.
> - **p95 (95th percentile):** the value that 95% of observations are at or below.
> - **Destination dispatch:** choosing the destination at the hall panel so the system can group riders.

### Check yourself

**1. Which two classes change for the morning rush?**
An idle policy (park at the lobby) and optionally a dispatch policy; the car and dispatcher code stay.

**2. Why report p95 wait rather than only the mean?**
The mean hides the few very long waits that people remember and complain about.

**3. How is fire mode added without rewriting the car?**
As a new overriding state with its own transitions, entered on the alarm event.
