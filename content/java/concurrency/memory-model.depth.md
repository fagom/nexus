## Going deeper

The model permits any behaviour consistent with happens-before, so reasoning from "what the machine would do" is unreliable. Edges come from monitor unlock and lock, volatile write and read, thread start and join, and the library's own guarantees: putting into a concurrent queue happens-before taking from it. A data race is two accesses, at least one a write, with no such edge. Safe publication means making an object visible through one of these edges, or through static initialisation or final fields.

## Harder questions, answered

**Is a volatile reference to an array enough?** It covers the reference, not the elements. Use `AtomicReferenceArray` or publish a new array.

**Why did the bug appear only on ARM servers?** x86 orders memory operations more strongly and can hide missing synchronisation that a weaker architecture exposes.
