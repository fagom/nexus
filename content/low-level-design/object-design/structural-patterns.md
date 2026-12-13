## Four wrappers that look alike

Adapter, decorator, proxy and facade all put one object in front of another. Interviewers like them because the code shapes are similar and the intents are not.

| Pattern | Interface seen by the caller | Purpose |
|---|---|---|
| Adapter | A different one from the wrapped object | Make incompatible things fit |
| Decorator | The same | Add behaviour, stackable |
| Proxy | The same | Control access to the real object |
| Facade | A new, simpler one | Hide a subsystem |

## Adapter

Third-party code arrives with its own vocabulary. An adapter translates method names, data types and, just as importantly, errors. A vendor's `StripeTimeoutException` should not be something your checkout logic knows about. Keep the adapter thin: translation only, no business rules, or the rules become impossible to test without the vendor.

This boundary is also where you put timeouts and where a fake goes in tests.

## Decorator

A decorator implements the same interface as the thing it wraps and calls through, adding work before or after.

```python
class Retrying:
    def __init__(self, inner, attempts=3):
        self.inner, self.attempts = inner, attempts

    def send(self, msg):
        for i in range(self.attempts):
            try:
                return self.inner.send(msg)
            except Temporary:
                if i == self.attempts - 1:
                    raise
```

Because layers share an interface they compose in any order, and the order is meaningful. A cache outside authentication would serve private data to the wrong person. HTTP middleware is this pattern. Python's `@decorator` syntax is a function-shaped version of the same idea.

## Proxy

A proxy stands in for the real object and decides what happens to the call: serve it from a cache, create the object on first use, check permission, count usage, or forward it over the network. Remote procedure stubs are proxies, which explains a classic danger: a method that looks local can fail, stall or run twice. Make that visible in the interface when it matters.

## Facade

When correct use of a subsystem means six calls in a particular order, write one method that does it. The facade reduces what most callers must know while leaving the parts available for the rare caller that needs them. A facade that grows business logic turns into a god class, so keep it an orchestrator.

## Composite

Composite handles part–whole trees: file systems, UI widgets, organisation charts, expression trees. A leaf and a container share an interface; the container implements it by asking its children.

```python
class Folder:
    def size(self):
        return sum(child.size() for child in self.children.values())
```

The design question is where `add` and `remove` live. On the shared interface, callers treat everything uniformly but a file must refuse to add children. On the container only, the types are safe but callers sometimes need to know which they hold. Say which trade you prefer. Also guard against cycles if users can move nodes, or the traversal never ends.

## Bridge and flyweight

**Bridge** separates two dimensions that would otherwise multiply subclasses (a shape and a renderer), by having one hold the other. It is composition with a name. **Flyweight** shares immutable state between many objects, such as one glyph definition used by a million characters, and matters when memory is the constraint.

## Interview approach

Describe the need, then the shape, then the name: "I want retries without touching the sender, so I will wrap it in something with the same interface; that is a decorator." If asked to add metrics, you add a layer and change the wiring. That is the property worth demonstrating.
