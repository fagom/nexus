## Real costs and memory

An array-backed stack is fast and compact. A linked one allocates per element. The explicit stack lives on the heap, so it can go far deeper than the call stack, and should still be bounded for untrusted input.

## Where it is used

Parsers, undo histories, expression evaluation, depth-first search and the call stack itself.
