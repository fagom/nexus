## Decisions and trade-offs

- **Eviction:** least recently used is simple; frequency-aware policies resist scans.
- **One lock or segments.**
- **Expire lazily on read or with a sweeper.**

## How it fails

No bound, a stampede on a miss, a loader exception cached or a partial value stored, a mutable value changed by a caller, and a background thread that never stops.

## In production

Expose hits, misses, evictions and load time. Bound by size or weight, coalesce loads, document thread safety and provide a close method. Callers need to know what happens when loading fails.
