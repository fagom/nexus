# %% [lab] 30 | Objects with rules
# %%
from dataclasses import dataclass, field

@dataclass(frozen=True)
class Money:
    amount: int
    currency: str = "INR"

Money(5) == Money(5), Money(5)
# %%
from typing import Protocol

class Speaker(Protocol):
    def speak(self) -> str: ...

class Dog:
    def speak(self):
        return "woof"

def announce(s: Speaker):
    return s.speak().upper()

announce(Dog())
# %% [task] A cart that protects itself
# Write `Cart` with `add(name, price, qty=1)`, a `total` **property** and `len(cart)` giving the number of
# units. Adding a quantity below 1 must raise `ValueError`. Adding the same name again increases it.
# %% [starter]
class Cart:
    def add(self, name, price, qty=1):
        pass
# %% [solution]
class Cart:
    def __init__(self):
        self._lines = {}

    def add(self, name, price, qty=1):
        if qty < 1:
            raise ValueError("qty must be at least 1")
        _, have = self._lines.get(name, (price, 0))
        self._lines[name] = (price, have + qty)

    @property
    def total(self):
        return sum(p * q for p, q in self._lines.values())

    def __len__(self):
        return sum(q for _, q in self._lines.values())
# %% [check]
c = Cart()
c.add("pen", 2, 3)
c.add("pen", 2)
c.add("book", 15)
assert c.total == 23 and len(c) == 5, f"total should be 23 and len 5, got {c.total} and {len(c)}"
try:
    c.add("x", 1, 0)
except ValueError:
    pass
else:
    raise AssertionError("A quantity of 0 should raise ValueError")
assert Cart().total == 0, "Carts must not share state"
