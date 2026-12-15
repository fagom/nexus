### What this is about

A service asks a feature-flag system whether a user may see a beta feature. Three things can happen: the user has the flag, the user doesn't (or is unknown), or the flag system is **down**. Code that treats "down" the same as "no" hides outages; code that treats it as "yes" can leak features. You model the three cases so that callers must deal with each.

### What you need to know

- `Optional<T>` is a box that holds a value or nothing. `filter`, `map` and `isPresent` work on it without `get()`, which throws when the box is empty.
- `orElse(x)` evaluates `x` even when a value is present; `orElseGet(() -> x)` only when it is needed. The first cell shows the difference.
- `Function<String, Optional<Set<String>>>` is a method passed as a value: give it a user id with `lookup.apply(id)`.
- An `enum` lists the possible outcomes, and a `switch` over it makes the compiler check you handled all of them.

### What you'll do

Run the first cell and note which line prints `expensive() ran`, and why. Then complete the task.

## Task 1
Complete the two methods in `Access`. The starter crashes for unknown users and ignores outages.

**`check(lookup, id)`** returns:
- `ALLOWED` if the user's flags contain `"beta"`
- `DENIED` if `lookup` returns an empty `Optional` (unknown user) or the flags lack `"beta"`
- `UNAVAILABLE` if calling `lookup` throws

**`visible(decision, failOpen)`** says whether to show the feature: `ALLOWED` always, `DENIED` never, and `UNAVAILABLE` only when the caller chose to *fail open*, that is, to show the feature while the flag system is down.

**Check expects** all three outcomes, and that `failOpen` never overrides a real `DENIED`.
