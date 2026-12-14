## 1
Updating a balance means reading, checking and writing. Put all three inside `with lock:` and no other thread using that lock can interleave. The lock protects nothing by itself: every access to the data must take the same one.

## 2
An uncontended lock costs nanoseconds. A contended one puts the thread to sleep and wakes it later, costing microseconds. If many threads queue, throughput is limited to one over the time the lock is held.

## 3
A method holding the lock that calls another which takes it again would deadlock itself with a plain mutex. A reentrant lock counts acquisitions and frees on the matching releases. Needing it can signal unclear design.

## 4
Holding a lock across a 200 ms call limits the whole program to five such operations per second. Read what you need under the lock, release it, make the call, then lock again and check nothing changed.

## 5
A read-write lock lets many readers proceed together while a writer gets exclusive access. For a lookup lasting nanoseconds the extra bookkeeping costs more than a plain mutex. Measure before choosing it.

## 6
With 16 shards, each chosen by `hash(key) % 16`, two random operations rarely collide. The cost is that an operation across all keys, such as a total size, must visit every shard.

## 7
Write a comment naming the data each lock guards. Keep calls into unknown code, such as callbacks, outside the critical section, since they may block or try to take the same lock.
