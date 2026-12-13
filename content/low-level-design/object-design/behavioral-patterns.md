## Dividing behaviour

Behavioral patterns answer who does what when something happens. In interviews four of them cover most prompts.

## Strategy

A strategy is an algorithm passed in as an object or function: pricing, ranking, matching, retry delay. The caller's code stays fixed while the rule changes.

```python
orders.sort(key=priority)          # priority is a strategy
```

In languages with first-class functions a strategy is often just a parameter. Use a class when the rule carries configuration or has more than one operation.

## State

Some objects behave differently depending on where they are in a lifecycle: an order, a document, a vending machine, a network connection. Without structure, every method starts by testing a status flag and some combinations are never considered.

With the state pattern each state is an object that implements the operations and returns the next state. Invalid operations fail by default, so adding a state forces you to decide what it allows. The cost is more types, and transitions that are spread across files. When states carry little behaviour, a table is clearer:

```python
NEXT = {("created", "pay"): "paid", ("paid", "ship"): "shipped", ("created", "cancel"): "cancelled"}
```

The table is also easy to review and to draw. For real orders, store transitions with a version check so two requests cannot both move the same order.

## Observer

A publisher announces events; subscribers register interest. New reactions arrive without editing the publisher. The hazards are practical:

- A listener that is never unsubscribed keeps its object alive and keeps running.
- A slow or failing listener delays or breaks the publisher if delivery is synchronous.
- Listeners that publish events can cascade in ways nobody can trace.
- Modifying the subscriber list while iterating over it causes subtle bugs; iterate over a copy.

Across processes the same idea becomes publish/subscribe on a broker, where you must add delivery guarantees, ordering and idempotent consumers.

## Command

A command packages an action with its arguments, and optionally how to reverse it. Once an action is data you can queue it, retry it, record it for audit, replay it, or undo it. An editor keeps a stack of done commands and a stack of undone ones; a new edit clears the second. For commands that cannot be reversed exactly, store the previous value (a memento) or apply a compensating action.

## Chain of responsibility

Each handler either deals with the request or passes it to the next: authentication, throttling, validation, approval levels. The order lives in configuration. Decide what happens when nobody handles it, because silence is a poor default.

## Others worth recognising

- **Template method**: a base class fixes the steps of an algorithm and subclasses fill some in. Strategy is usually a more flexible substitute.
- **Iterator**: already built into all three interview languages; implement the language protocol rather than your own.
- **Mediator**: objects talk through a coordinator instead of to each other, such as a chat room. Watch that the mediator does not absorb all the logic.
- **Visitor**: adds operations to a fixed set of types, as in compilers. Painful when the types change often.
- **Null object**: a do-nothing implementation that removes `if x is not None` checks.

## Picking one

Ask what varies. The algorithm: strategy. The behaviour over time: state. The set of reactions: observer. The action itself needs to be stored: command. Several possible handlers: chain. If nothing varies yet, write the straightforward code and say which of these you would reach for when it does.
