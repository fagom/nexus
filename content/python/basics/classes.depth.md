## Attribute lookup

Reading `obj.name` looks first in the instance, then in the class and its base classes. Assigning `obj.name = value` writes to the instance. So a mutable class attribute is shared until an instance rebinds it, and `self.items.append(x)` changes the shared list without ever rebinding. Create per-instance state in `__init__`.

## Dataclasses and properties

`@dataclass` writes `__init__`, `__repr__` and `__eq__` from annotated fields. `frozen=True` makes instances immutable and hashable, a good default for values. Use `field(default_factory=list)` for mutable defaults, and `__post_init__` to validate. `@property` computes an attribute on access, so a public attribute can later gain logic without changing callers. It should be cheap: a property that queries a database surprises whoever reads it.

## Inheritance

A subclass may override methods and call the next implementation with `super()`. With multiple inheritance, Python follows a fixed method resolution order, visible in `Class.__mro__`. Inheritance couples the subclass to details of its parent, so use it for a true "is a" relationship with a stable base. Otherwise pass in a collaborator.

## Interfaces without inheritance

Python cares what an object can do. `typing.Protocol` states the methods required, and any class that has them satisfies it, with no common base. This suits tests, where a fake needs only the two methods you call. `abc.ABC` is for when you want instantiation to fail if a method is missing.

## Equality and hashing

Defining `__eq__` without `__hash__` makes instances unhashable, deliberately. Objects used in sets or as keys need both, based on fields that do not change. Return `NotImplemented` when comparing with an unrelated type.

## Worked example: a value and a service

```python
from dataclasses import dataclass, field
from typing import Protocol

@dataclass(frozen=True, slots=True)
class Money:
    cents: int
    currency: str

    def __post_init__(self):
        if len(self.currency) != 3:
            raise ValueError("currency must be a three-letter code")

    def __add__(self, other):
        if not isinstance(other, Money):
            return NotImplemented
        if other.currency != self.currency:
            raise ValueError("cannot add different currencies")
        return Money(self.cents + other.cents, self.currency)

class Gateway(Protocol):
    def charge(self, amount: Money, key: str) -> str: ...

@dataclass
class Checkout:
    gateway: Gateway
    receipts: dict[str, str] = field(default_factory=dict)

    def pay(self, order_id: str, amount: Money) -> str:
        if order_id not in self.receipts:
            self.receipts[order_id] = self.gateway.charge(amount, key=order_id)
        return self.receipts[order_id]
```

`Money` is a value: immutable, compared by contents and unable to exist in an invalid state. `Checkout` is a service: it holds a collaborator given to it, and any object with a matching `charge` method will do, so a test passes a few-line fake. The order id is sent as an idempotency key, so the provider can recognise a repeat. The in-memory `receipts` shows the idea only; it is lost on restart and not shared between processes, so a real system records this in its database.

## Decisions and trade-offs

- **Class, dataclass or dict?** A dataclass for data with a fixed shape, a class when behaviour must protect its state, a dict when keys are dynamic.
- **Encapsulation** is by convention: a leading underscore means internal. It relies on review rather than the compiler.
- **Mixins** reuse behaviour and make it harder to see where a method comes from.
- **Singletons** are rarely needed: a module already is one. Shared global state makes tests order-dependent.

## How it fails

- A list declared at class level collects data from every instance, or every request.
- `__init__` does network calls, so creating an object in a test needs a server.
- A subclass overrides one method of a parent that calls it internally, changing behaviour in ways neither author expected.
- An object in a set is mutated and becomes unfindable.
- `__del__` used for cleanup runs late or not at all; use a context manager.

## In production

Make resource-owning classes context managers, so connections and files close on every path. Keep constructors cheap and take dependencies as arguments, so production passes a real client and tests pass a fake.

Give objects a useful `__repr__`, and make sure it omits passwords and tokens, because it will end up in logs and error reports. Dataclasses print every field unless told otherwise with `field(repr=False)`.

At high volume, instance overhead matters. `@dataclass(slots=True)` removes the per-instance dictionary, saving memory and catching misspelled attribute assignments.

Be careful serialising objects. `pickle` can execute arbitrary code when loading, so never unpickle data from an untrusted source, and remember that renaming a class breaks previously stored pickles. Prefer an explicit format such as JSON with a version field.

## Debugging it

An `AttributeError` on an object usually means a typo, an attribute set in one method but read before that method ran, or a subclass whose `__init__` did not call the parent's. State shared between instances usually traces to a mutable class attribute. `vars(obj)` shows what an instance actually holds, and `type(obj).__mro__` shows where a method will be found.

## Testing it

Test behaviour through the public methods, not private attributes. Construct objects with their dependencies passed in, so a test can supply a fake clock or store. If a test needs many mocks to create one object, the class is doing too much.

Before adding a class, ask whether it holds state or enforces an invariant. If it does neither, a function or a plain module is simpler to read and to test.
