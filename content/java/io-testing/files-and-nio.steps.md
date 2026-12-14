## 1
`Files.readAllLines` on a 5 GB log needs more than 5 GB of heap. `try (var lines = Files.lines(path))` reads lazily, so memory stays in the kilobytes whatever the size. The try block matters: the stream holds an open file handle until it is closed.

## 2
Writing one byte at a time straight to a file makes one system call per byte. A `BufferedWriter` collects about 8,000 characters and writes them together, often many times faster. Buffered data is not on disk until flushed; a crash loses it, and `flush` alone does not force a disk sync.

## 3
Write to `report.tmp` in the same folder, then `Files.move(tmp, target, ATOMIC_MOVE)`. Readers see either the old file or the complete new one, never half. Moving across file systems is a copy and cannot be atomic. For durability against power loss, sync the file before renaming.
