## Instances

`self` is the instance. Class attributes are shared by all instances, which surprises people when they are mutable.

## Special methods

`__repr__` for debugging, `__eq__` and `__hash__` together, `__len__` and `__iter__` for containers, `__enter__` and `__exit__` for `with`.

## Composition

Hold another object and delegate to it. It changes more easily than a class hierarchy.
