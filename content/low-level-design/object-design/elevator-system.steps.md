## 1
Ask: how many floors and cars, is the goal average waiting time or fairness, and are there VIP floors? Then state what you leave out. A narrow, working design beats a broad sketch.

## 2
A hall call knows a floor and a direction, not the destination. A car call is made inside and belongs to that car. Modelling them as two types stops the dispatcher from reassigning a passenger already inside.

## 3
Going up with stops at 3, 7 and 9, a new call for 5 is served on the way if the car has not passed it. A call for 2 waits for the downward run. No request waits for ever.

## 4
A score might be the distance in floors, plus a penalty if the car is moving away, plus a cost per queued stop. Choose the lowest. Keeping it behind an interface lets you compare policies in simulation.

## 5
States such as idle, moving, doors opening and doors closing each list allowed transitions. `move()` is only valid with doors closed. An emergency stop is a transition available from every moving state.

## 6
Button presses only append to a thread-safe queue. One loop per car reads it and updates floor, direction and doors. Since only that loop writes the state, races disappear by design.

## 7
In the morning most trips start at the lobby, so send idle cars there. In a fire, cancel all calls and return to the ground floor. Adding these should not require changing the car's movement code.
