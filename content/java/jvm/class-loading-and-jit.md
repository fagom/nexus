## Loading

Class loaders form a hierarchy and normally ask their parent first. Loading is followed by linking (verification, preparation) and initialisation, which runs static initialisers once, thread-safely, at first use.

## Compilation

HotSpot uses two compilers in tiers: a quick one first, then an optimising one for the hottest code. Inlining unlocks further optimisations such as escape analysis, which can avoid heap allocation altogether.

## Decisions and trade-offs

- **Warm-up:** send synthetic traffic before joining the load balancer, or use class data sharing and similar start-up caches.
- **Small methods** help the JIT inline; hand-tuning for imagined compiler behaviour usually does not.

## How it fails

- A static initialiser that throws leaves the class unusable: later uses throw `NoClassDefFoundError`, hiding the first cause.
- Two loaders loading the same class give `ClassCastException: X cannot be cast to X`, common in plugin systems.
- A microbenchmark measures dead code that the compiler removed.

## In production

Treat start-up time as a feature if you scale often. Measure latency separately for the first minutes after deploy. Use JMH for benchmarks, and Java Flight Recorder to see what is actually hot before optimising anything.
