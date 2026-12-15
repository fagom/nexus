## 1
`@dataclass class Item: name: str; price: float; qty: int = 1` generates `__init__`, `__repr__` and `__eq__`. For list fields use `field(default_factory=list)`, so instances do not share one list. Add `frozen=True` for values that must not change and can be dictionary keys.

## 2
A `withdraw` method can refuse to take the balance below zero, and `__post_init__` can reject bad values at creation. A `@property` computes a value such as `total` while reading like an attribute. A leading underscore marks internal fields by convention; nothing enforces it.

## 3
A function that calls `source.read()` accepts a file, a network stream or a test fake without any shared base class. `typing.Protocol` lets a type checker verify that shape. It keeps code loosely coupled, and inheritance can be reserved for cases that share real behaviour.
