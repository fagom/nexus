### What this is about
A class keeps data together with the rules that protect it. You write a shopping cart, then a money type that cannot be created wrong or changed afterwards.

### What you need to know
- `__init__` sets up each object's own data.
- `@property` lets `cart.total` run a method without brackets.
- `__len__` makes `len(cart)` work.
- `@dataclass(frozen=True)` gives immutability, equality and hashing; `__post_init__` validates.

### What you'll do
Run the first cells for dataclasses and protocols. Then do both tasks.

## Task 1
Write the class `Cart`:
- `add(name, price, qty=1)`: adding a name again increases its quantity; `qty` below 1 raises `ValueError`.
- property `total`: the sum of price × quantity.
- `len(cart)`: the total number of units.

## Task 2
Write `Amount(cents, currency)`.
- Cannot be changed after creation.
- Equal values are equal and count once in a set.
- Raise `ValueError` if `cents` is not an `int` or `currency` is not three capital letters.
- `a + b` returns a new `Amount`; different currencies raise `ValueError`.
