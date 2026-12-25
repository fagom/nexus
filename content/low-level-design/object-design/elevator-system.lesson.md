---
title: "Exercise: a lift system"
level: advanced
minutes: 14
summary: "Three lifts, twenty floors, Monday at nine. Who takes which call, in what order does a lift stop, and how do you make sure that the doors never open while it's moving?"
outcomes:
  - Keep calls from the corridor and wishes from inside apart
  - Plan the stops of a lift so that it doesn't zigzag
  - Swap the choice of the lift as a rule
  - Rule out dangerous states by the structure
key_points:
  - A corridor call has a floor and a direction. A wish from inside has only a floor, and belongs to this one lift.
  - Finish one direction, then turn round.
  - The dispatcher only distributes. Safety lies in the lift itself.
  - One loop per lift processes its messages one after another. That way it needs no locks.
references:
  - {kind: article, title: "Elevator Low Level Design", url: "https://www.hellointerview.com/learn/low-level-design/problem-breakdowns/elevator", source: Hello Interview, minutes: 25, why: "The same task in detail, with typical mistakes."}
  - {kind: article, title: "LOOK algorithm", url: "https://en.wikipedia.org/wiki/LOOK_algorithm", source: Wikipedia, minutes: 4, why: "The rule by which our lift travels. It comes from hard disks."}
  - {kind: article, title: "Elevator algorithm", url: "https://en.wikipedia.org/wiki/Elevator_algorithm", source: Wikipedia, minutes: 5, why: "The variant SCAN and its relatives."}
  - {kind: article, title: "State", url: "https://gameprogrammingpatterns.com/state.html", source: Robert Nystrom, minutes: 25, why: "The basis for the part about doors and movement."}
interview:
  - q: How does your dispatcher choose a lift?
    level: advanced
    a: "It estimates for each lift how long it would take to get there, and takes the smallest. If the lift is standing still, that's the distance. If it's moving towards the caller in the same direction, also the distance, plus time for every stop in between. If it's moving away, it has to finish first and come back. I'd put that behind an interface, because in the morning, at noon and in the evening different things are good. And I'd measure average and longest waiting time in a simulation before switching."
  - q: What if a lift gets stuck with calls assigned to it?
    level: advanced
    a: "The dispatcher notices because the lift no longer sends any position reports. Then it's out of service, and its corridor calls go to the others again. That's why the dispatcher remembers which call it gave to whom, until it's been served. The wishes from inside stay with this lift, because the people are standing in it. For them there's an emergency call, and no software rule."
---
Monday, 9 a.m., an office tower in Bengaluru with 20 floors. Hundreds of people press buttons. You're on the 12th floor, press "up", and **one** lift comes, usually the right one.

Who decided that? And why does it stop on the 14th on the way?

## Two kinds of request

Both look like "someone wants a lift". But:

:::compare
title: Outside and inside
tabs:
  - label: From the corridor
    text: |
      "**Floor 7, down.**"

      A floor and a **direction**. Any lift can take it, so somebody has to choose.
  - label: From inside
    text: |
      "**To 2.**"

      Just a floor. The person is standing **in this lift**. There's nothing to choose.
:::

Whoever stores both as the same thing gets into trouble later. That's why there are two methods: `hall_call(floor, direction)` on the whole system and `press(floor)` on one lift.

:::slides
title: Who's responsible for what?
nodes:
  p: crowd 0,1.5 People
  d: gateway 5,0 Dispatcher | which lift?
  c1: worker 10.4,0 Lift 1 | its stops
  c2: worker 10.4,3 Lift 2 | its stops
frames:
  - title: "Call from the corridor"
    text: "It goes to the dispatcher. That asks every lift \"how quickly would you be there?\" and gives it to **one**."
    links: ["p ~> d: 7, down", "d ~> c1: 7"]
    hot: [d]
  - title: "Wish from inside"
    text: "Goes straight to the lift. The dispatcher has no say here."
    links: ["p ~> c2: to 2"]
    hot: [c2]
  - title: "Travelling"
    text: "Each lift decides by itself in what order it serves its stops, and when doors may open. **The dispatcher never tells it to open a door.**"
    links: ["d -> c1", "d -> c2"]
    hot: [c1, c2]
:::

## One lift: finish the direction

A lift is on 5. It has been pressed, in this order: 9, 2, 8, 3.

If you serve in order of arrival: 5→9→2→8→3. That's 4 + 7 + 6 + 5 = **22 floors**, and it rushes past 8 on the way to 9.

If you go up first, then down: 5→8→9→3→2. That's 3 + 1 + 6 + 1 = **11 floors**.

:::bars
title: The same four stops
unit: floors
items:
  - {label: "In order of arrival", value: 22}
  - {label: "Finish one direction first", value: 11}
:::

This rule is called **LOOK** and originally comes from hard disks, whose read head has the same problem.

```python
class Stops:
    def __init__(self): self._up, self._down = set(), set()

    def add(self, floor, going_up):
        (self._up if going_up else self._down).add(floor)

    def next(self, floor, up):
        """Next stop and the direction from there on, or None."""
        if up:
            ahead = [f for f in self._up if f >= floor]
            if ahead:      return min(ahead), True
            if self._down: return max(self._down), False     # turn round at the top
            if self._up:   return min(self._up), True        # start again at the bottom
        else:
            ahead = [f for f in self._down if f <= floor]
            if ahead:      return max(ahead), False
            if self._up:   return min(self._up), True
            if self._down: return max(self._down), False
        return None
```

Two sets, because a person on 7 who wants **down** shouldn't be collected on the way up. They'd just ride along first.

:::quiz
questions:
  - q: "A lift is travelling up from 3 with a stop on 10. On 7, someone presses 'down'. What does a good lift do?"
    options: ["Stop on 7 right away", "Turn round immediately", "Travel to 10 first and collect 7 on the way down", "Ignore the call"]
    answer: 3
    why: "Whoever wants to go down gets nothing from a ride to 10. Collecting on the way back costs nobody any detour."
  - q: "Is there anyone who could wait forever with this rule?"
    options: ["No, the lift turns round at some point and passes every floor in every direction", "Yes, the top floor", "Yes, whoever presses last", "Yes, all those who want to go down"]
    answer: 1
    why: "That's the great advantage over \"always the nearest one\". With that, someone at the edge could be left waiting if there's always something in the middle."
:::

## Several lifts: who takes it?

The dispatcher gives each lift a number: **about how many seconds until you're there?**

```python
class NearestCar:
    PER_FLOOR, PER_STOP = 2, 8                      # seconds, an example

    def cost(self, car, floor, up):
        if car.idle:
            return abs(car.floor - floor) * self.PER_FLOOR
        towards = (floor >= car.floor) if car.up else (floor <= car.floor)
        if towards and car.up == up:
            between = car.stops_between(car.floor, floor)
            return abs(car.floor - floor) * self.PER_FLOOR + between * self.PER_STOP
        turn = car.last_stop
        travel = abs(car.floor - turn) + abs(turn - floor)
        return travel * self.PER_FLOOR + car.stop_count * self.PER_STOP

    def choose(self, cars, floor, up):
        return min(cars, key=lambda c: self.cost(c, floor, up))
```

An example: a call "7, down".

- Lift 1 is standing on 1: 6 × 2 = **12 s**.
- Lift 2 is travelling down from 9, with a stop on 8: 2 × 2 + 8 = **12 s**.
- Lift 3 is on 6, travelling up to 15, one stop: (9 + 8) × 2 + 8 = **42 s**. The nearest, and the worst choice.

If two are equal, it's better to take the one that's already moving. That saves electricity, and the standing one stays free for the next.

## Moving with the doors open must not be possible

You could write `if not self.moving: self.open_doors()`, in every place where doors open. At some point somebody forgets one.

Better: **there's no way to express it.** The lift has states, and only certain transitions exist.

:::diagram
title: The only paths
nodes:
  i: panel 0,1.5 IDLE
  m: panel 5,0 MOVING
  o: panel 10,1.5 DOORS OPEN
  x: guardrail 5,3 OUT OF SERVICE
links: ["i -> m: stop set", "m -> o: arrived", "o -> i: closed", "i -> x: fault"]
hot: [m, o]
caption: "From DOORS OPEN there's no arrow to MOVING. It always goes through \"closed\", and that's only reported by the sensor. No dispatcher, however faulty, can change that."
:::

:::note
kind: warning
title: Software isn't the last line of defence
text: "In real lifts, mechanical brakes and switches ensure safety, independently of any program. Say this in an interview. It shows that you know where your design ends."
:::

## Buttons get pressed while it's moving

Buttons, door sensors, position sensors: all of them report at the same time. If they all change the lift's state directly, you need locks everywhere.

Easier: each lift has a **mailbox** and one single loop that empties it.

:::order
prompt: One pass through the lift's loop
items:
  - "Take the next message from the mailbox (button, sensor or timer)"
  - "Pass it to the current state, which decides whether it means anything"
  - "Update the stops or the position"
  - "Determine the next stop"
  - "Give the motor or door the command"
why: "Because only this loop touches the state, there are no races. That's the idea from the concurrency module, don't share but pass on messages."
:::

## Follow-ups

:::sort
prompt: Where does this change belong?
buckets: [Choice rule, Lift state, New part]
items:
  - {text: "Mornings: send empty lifts to the ground floor", into: Choice rule, why: "A different rule for idle lifts, depending on the time of day."}
  - {text: "Fire: everyone down, doors open, ignore calls", into: Lift state, why: "A state of its own that overrides everything. It mustn't depend on the dispatcher."}
  - {text: "Lift 3 only goes to floors 10 to 20", into: Choice rule, why: "Whoever doesn't serve the floor doesn't get asked."}
  - {text: "Overload: don't leave", into: Lift state, why: "Stays in DOORS OPEN until the weight fits."}
  - {text: "Enter the destination in the corridor, not in the lift", into: New part, why: "Now the call contains the destination too. The dispatcher can group people with the same destination, and has to tell them which lift to take."}
:::

:::video
youtube_id: siqiJAJWUVg
title: "Elevator System Design | Grokking the Object Oriented System Design Interview Question"
channel: Think Software
minutes: 42
why: "A detailed walk through requirements, classes and rules for distribution."
:::

:::think
prompt: |
  The building management complains: "On average people wait for 25 seconds, that's good. But there are complaints from the 18th floor." What do you look at, and what could you change without buying new lifts?
answer: |
  **Look at:** the average hides the edge. Look at waiting time by floor and time of day, and there the longest 5%. Presumably people on 18 often wait two minutes, because there the lift only comes by once each round trip, and calls in the middle are always "nearer".

  **Change the choice rule:** let the time already waited go into the cost. For example deduct one second from the cost for each second somebody has been waiting beyond 40. A call that has been waiting for long becomes more and more attractive, and at some point it wins against the nearer one. The average gets slightly worse from it, and the longest wait much better. **That's a decision, not a bug fix**, so agree on it with the management.

  **Change where they rest:** let an idle lift wait at the 15th and not on the ground floor, outside the morning rush.

  **Beforehand:** replay a recorded day in a simulation, with the old and the new rule. The interface for the choice was made for exactly this.
:::
