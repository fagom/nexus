## Going deeper

Streams of bytes need an explicit character set to become text; UTF-8 has been the default since Java 18, and stating it still helps readers and older runtimes. `Files.lines` is lazy and must be closed. Buffering matters: unbuffered reads make a system call each time. `Files.move` with `ATOMIC_MOVE` replaces a file safely on one filesystem. NIO channels and memory mapping help with very large files and complicate cleanup.

## Harder questions, answered

**Why does the service run out of file descriptors?** Streams or directory listings not closed, often `Files.walk` without try-with-resources.

**How do you stop path traversal?** Resolve against the base, `normalize`, then check `startsWith(base)`; also consider symbolic links with `toRealPath`.

## A worked example

Counting errors per service in a large log, then saving a report safely:

```java
Map<String, Long> counts;
try (Stream<String> lines = Files.lines(input, StandardCharsets.UTF_8)) {
    counts = lines.filter(l -> l.contains(" ERROR "))
                  .collect(groupingBy(l -> l.split(" ")[1], TreeMap::new, counting()));
}

Path tmp = Files.createTempFile(target.getParent(), "report", ".tmp");
Files.write(tmp, counts.entrySet().stream().map(Object::toString).toList());
Files.move(tmp, target, StandardCopyOption.ATOMIC_MOVE);
```

Memory grows with the number of distinct services, not the file size. The temporary file is created in the target's folder so the rename stays on one file system.

## Common mistakes

- Relying on the platform's default character set. State UTF-8.
- Not closing `Files.lines`, `Files.walk` or `Files.list`, which leaks file descriptors until opening fails.
- Building paths by joining strings. Use `resolve`.
- Trusting a file name from a user: `../../etc/passwd` escapes the folder. Normalise and check it stays inside.
- Checking `exists` and then creating, which races. Use `CREATE_NEW` and handle the exception.

## What interviewers probe

Streams of bytes against readers of characters, why buffering matters, and how you would process a file larger than memory: stream it, keep only aggregates, and if aggregates are too large, split by a hash of the key into temporary files and process each in turn, or sort externally. That last step is the same idea as map and reduce. For durability, explain that a successful write only reaches the operating system's cache, and that `FileChannel.force` is what asks for the disk.

## Check yourself

**What is memory mapping for?** `FileChannel.map` lets you treat part of a file as memory, useful for random access into large files. It complicates closing and error handling, so it is not a default choice.

**Why might two processes corrupt a shared log?** Writes can interleave when each buffers and flushes partial lines. Append whole records, or give each process its own file and merge later.

**How do you test file code?** Use a temporary folder per test, such as JUnit's `@TempDir`, so tests do not share state and clean up after themselves.

## Practice

Generate a file of a few million lines and count matches twice, with `readAllLines` and with `lines`, under a small heap. Then copy a large file byte by byte, with a buffered stream and with `Files.copy`, and compare times.

Kill a program halfway through writing a report directly to its final name, then do the same with the temporary-file-and-rename method, and look at what is left on disk each time.

## In one minute

Stream large files, buffer writes, close what you open, state the character set, replace files by writing a temporary one and renaming it, and never trust a path that came from a user.

Decide too what happens when the disk is full.
