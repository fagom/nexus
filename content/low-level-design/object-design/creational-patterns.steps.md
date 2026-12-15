## 1
Twenty call sites construct `CardGateway(api_key)` directly. Changing its arguments edits twenty files, and a test cannot substitute a fake. Creation is a decision that belongs in one place.

## 2
`gateway = gateway_for(payment.method)` returns a card, UPI or bank object. Callers use `charge()` only. A dictionary from name to constructor is often all a factory needs in Python.

## 3
`Report(a, b, None, True, False, None, 3, ...)` is unreadable. `Report.builder().title("x").paged(50).build()` names each value and `build` rejects impossible combinations. Keyword arguments and dataclasses cover many of these cases in Python.

## 4
A `Database.instance()` call inside a method hides that the method needs a database. Tests share the instance and affect one another, and lazy creation needs care with threads.

## 5
`main` creates one pool and passes it to repositories through their constructors. There is still exactly one, but the dependency is visible and a test passes a fake. This is dependency injection without any framework.

## 6
Start with `Thing()`. Add a factory only when callers cannot know the type, a builder only when construction has rules. Each pattern adds a class that a reader must follow.
