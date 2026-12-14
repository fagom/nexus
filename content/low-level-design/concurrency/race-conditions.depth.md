## Decisions and trade-offs

- **Lock, atomic, or confine to one thread.**
- **In memory or in the database:** across processes only the shared store can arbitrate.
- **Optimistic or pessimistic.**

## How it fails

Check-then-act lets two requests both pass, lost updates, lazy initialisation twice, and bugs that vanish under a debugger and return under load.

## In production

Put invariants where all writers pass, such as a unique constraint or conditional update. Use race detectors and stress tests, and review every shared mutable field.
