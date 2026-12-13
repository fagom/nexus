## Operations

Push, pop and peek are all O(1). In Python use a list, in Go a slice, in Java `ArrayDeque` (not the legacy `Stack`).

## Where stacks appear

- Matching and nesting: brackets, HTML tags.
- Expression evaluation: reverse Polish notation; two stacks for infix.
- Undo and backtracking.
- Replacing recursion in depth-first traversals.
- **Min stack:** store the minimum alongside each element so `getMin` stays O(1).
