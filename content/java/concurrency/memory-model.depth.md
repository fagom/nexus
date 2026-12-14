## Going deeper

The model permits any behaviour consistent with happens-before, so reasoning from "what the machine would do" is unreliable. Edges come from monitor unlock and lock, volatile write and read, thread start and join, and the library's own guarantees: putting into a concurrent queue happens-before taking from it. A data race is two accesses, at least one a write, with no such edge. Safe publication means making an object visible through one of these edges, or through static initialisation or final fields.

## Harder questions, answered

**Is a volatile reference to an array enough?** It covers the reference, not the elements. Use `AtomicReferenceArray` or publish a new array.

**Why did the bug appear only on ARM servers?** x86 orders memory operations more strongly and can hide missing synchronisation that a weaker architecture exposes.

## A worked example

Publishing configuration that is read on every request:

```java
record Config(int limit, Set<String> blocked) {}

private volatile Config config = new Config(100, Set.of());

void reload(Source s) { config = new Config(s.limit(), Set.copyOf(s.blocked())); }

boolean allowed(String user, int used) {
    Config c = config;
    return used < c.limit() && !c.blocked().contains(user);
}
```

The writer builds a complete immutable object and then performs one volatile write. A reader sees either the old object or the new one, fully initialised. Copying `config` into a local matters: reading the field twice could mix the limit from one version with the block list from another.

## Common mistakes

- A plain boolean stop flag, which the loop may never re-read.
- `volatile` on an array or list, which covers the reference and not its elements.
- Double-checked locking without `volatile`, which can expose a half-built object.
- Letting `this` escape from a constructor, for example by registering a listener there.
- Concluding that code is correct because it passed on your laptop. Some processors reorder more than others.

## What interviewers probe

Separate the three problems clearly: atomicity (can it be interrupted), visibility (will others see it) and ordering (in what sequence). Then say what each tool gives. `volatile` provides visibility and ordering; locks provide all three for the guarded block; atomics provide all three for one variable. Explain happens-before as a guarantee between two actions, not as wall-clock time. The expert touch is to say that you avoid the question where possible by sharing only immutable data or using `java.util.concurrent`, which has already solved it.

## Check yourself

**Why are `final` fields special?** If an object does not leak during construction, every thread that obtains a reference to it sees its final fields correctly, with no extra synchronisation. This is why immutable objects are safe to hand between threads.

**How would you find such a bug?** Review and reasoning first, since tests rarely reproduce it. A stress tool such as jcstress can exercise a small piece of concurrent code across many interleavings.

## Practice

Explain, for each of these, whether it is safe and why: a lazily initialised field without `volatile`; an immutable map published through a `final` field; a `HashMap` filled in one thread before starting another that only reads it. The first is unsafe. The second is safe if the object does not leak during construction. The third is safe, because starting a thread creates a happens-before edge, so everything written earlier is visible.

Practise naming the edge. “It works because the executor's submit happens before the task runs” is the kind of sentence that settles a code review. If you cannot name one, add synchronisation or make the data immutable.
