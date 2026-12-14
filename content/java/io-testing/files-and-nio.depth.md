## Going deeper

Streams of bytes need an explicit character set to become text; UTF-8 has been the default since Java 18, and stating it still helps readers and older runtimes. `Files.lines` is lazy and must be closed. Buffering matters: unbuffered reads make a system call each time. `Files.move` with `ATOMIC_MOVE` replaces a file safely on one filesystem. NIO channels and memory mapping help with very large files and complicate cleanup.

## Harder questions, answered

**Why does the service run out of file descriptors?** Streams or directory listings not closed, often `Files.walk` without try-with-resources.

**How do you stop path traversal?** Resolve against the base, `normalize`, then check `startsWith(base)`; also consider symbolic links with `toRealPath`.
