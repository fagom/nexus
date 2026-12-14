## Decisions and trade-offs

- **An abstraction has a cost:** an interface with one implementation and no prospect of another is indirection.
- **Split by reason to change,** not by size.
- **Duplication against coupling:** two similar pieces that change for different reasons should stay apart.

## How it fails

Principles applied as rules produce many tiny classes and a behaviour nobody can follow. A subclass that throws "not supported" breaks callers that rely on the base type. A high-level module that imports a vendor client cannot be tested without it.

## In production

Apply them where change actually happens. In review, ask what would need editing to add the next likely feature, and whether a test can run without the network.
