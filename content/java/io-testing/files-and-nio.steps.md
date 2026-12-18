## 1
### Stream: a piece at a time

Imagine you must **count the words in a 10-volume encyclopedia**. One approach: carry all ten volumes onto your desk first, then start reading. The desk collapses. The sensible approach: pick up one page, count, put it back, take the next. At any moment only one page is on the desk, however long the encyclopedia is. Reading a big file in Java works the same way: the file is on disk (the shelf), your program's memory is the desk, and **streaming** means you handle one piece at a time.

The caption: *"`Files.lines` and `BufferedReader` keep memory flat."* The picture shows one box: `big file (10 GB)`.

### The mistake that crashes servers

```java
String all = Files.readString(Path.of("access.log"));          // reads the WHOLE file into one String
List<String> lines = Files.readAllLines(Path.of("access.log")); // reads everything into a list
```

Fine for a 50 KB configuration file. For a 10 GB log it needs *more* than 10 GB of heap: a Java `String` is stored as bytes (one per Latin-1 character, two for others), plus object overhead, and `readAllLines` creates one `String` object (~40+ bytes of overhead each) per line. A 10 GB file of 100-byte lines is 100 million `String`s: ~14+ GB. The JVM throws `OutOfMemoryError: Java heap space`, or the container is killed by the operating system's OOM killer, taking the whole service with it.

A single `String` also can't exceed about 2 billion characters (array limit), so very large files fail even with enough memory.

### Streaming instead

```java
try (Stream<String> lines = Files.lines(Path.of("access.log"))) {        // lazy: reads as the stream is consumed
    long errors = lines.filter(l -> l.contains(" 500 ")).count();
}
```

Memory use stays at a few kilobytes plus one line at a time, whether the file is 10 MB or 10 GB. The `try-with-resources` is essential: `Files.lines` keeps the file **open**, and the stream must be closed to release the file handle (the earlier exceptions lesson).

The classic equivalent, available since Java 1.1:

```java
try (BufferedReader reader = Files.newBufferedReader(Path.of("access.log"))) {     // UTF-8 by default
    String line;
    long errors = 0;
    while ((line = reader.readLine()) != null) {
        if (line.contains(" 500 ")) errors++;
    }
}
```

Both read a line at a time. Use `BufferedReader` when you need loop control (stateful parsing, early exit with counters), and `Files.lines` for pipeline-style work (the streams lesson covers when each reads better).

### Streams of bytes versus streams of characters

| Kind | Classes | Use for |
|---|---|---|
| **Bytes** | `InputStream` / `OutputStream` (`FileInputStream`, `ByteArrayInputStream`) | Images, PDFs, zip files, network protocols, anything not text |
| **Characters** | `Reader` / `Writer` (`FileReader`, `BufferedReader`, `InputStreamReader`) | Text: they decode bytes into `char`s using a **charset** |

A `Reader` is simply an `InputStream` plus a decoder. The bridge: `new InputStreamReader(inputStream, StandardCharsets.UTF_8)`.

### Charsets: the invisible bug

Text is stored in files as **bytes**, and the **encoding** says how bytes map to characters. The word "₹500" in UTF-8 is the bytes `E2 82 B9 35 30 30`; read as ISO-8859-1 it shows as `â‚¹500`: classic mojibake.

Rules:

1. **Always name the charset** when converting: `Files.readString(path, StandardCharsets.UTF_8)`, `new String(bytes, UTF_8)`, `text.getBytes(UTF_8)`
2. Since **Java 18** (JEP 400) the default charset is UTF-8 on all platforms. On older JDKs it followed the operating system (Windows often used Cp1252), which caused "works on my laptop, breaks on the server"
3. Beware `FileReader`/`FileWriter` constructors without a charset on old JDKs
4. A BOM (byte-order mark, `EF BB BF`) at the start of a UTF-8 file, common from Excel exports, appears as a stray character `﻿` at the start of the first line; strip it when parsing headers
5. A character outside the basic plane (an emoji) is **two** `char`s in a Java string: `"😀".length()` is 2. Use `codePoints()` for correct counting

### `java.nio.file`: the modern API

`java.io.File` (1996) has weak error reporting (`delete()` returns `false` without saying why). `java.nio.file` (Java 7) is the replacement:

```java
Path dir = Path.of("/data/reports");
Path file = dir.resolve("2026-12.csv");                 // join paths safely (handles separators)
Files.exists(file);  Files.isDirectory(dir);  Files.size(file);
Files.createDirectories(dir);                            // like mkdir -p
Files.copy(src, dst, StandardCopyOption.REPLACE_EXISTING);
Files.move(src, dst, StandardCopyOption.ATOMIC_MOVE);   // rename (step 3)
Files.delete(file);                                      // throws NoSuchFileException with a reason
Files.deleteIfExists(file);

try (Stream<Path> walk = Files.walk(dir)) {              // recursive listing (lazy)
    walk.filter(p -> p.toString().endsWith(".csv")).forEach(System.out::println);
}
try (DirectoryStream<Path> ds = Files.newDirectoryStream(dir, "*.csv")) { ... }
```

Exceptions are specific and informative: `NoSuchFileException`, `AccessDeniedException`, `FileAlreadyExistsException`, `DirectoryNotEmptyException`. Remember that `Files.list`, `Files.walk` and `Files.lines` return streams that **must be closed**.

### Path safety

When a path comes from a user (an upload name, a URL parameter), never concatenate it blindly:

```java
Path base = Path.of("/data/uploads").toRealPath();
Path target = base.resolve(userSuppliedName).normalize();
if (!target.startsWith(base)) throw new SecurityException("path escapes upload directory");   // blocks "../../etc/passwd"
```

This **path traversal** check prevents requests like `../../etc/passwd` from reaching files outside the intended directory. Also consider symbolic links (`toRealPath()` resolves them) and the user-supplied name's length and characters.

### Large file processing patterns

| Need | Approach |
|---|---|
| Count/filter lines | `Files.lines` or `BufferedReader` |
| Parse CSV | A real parser (Apache Commons CSV, OpenCSV, Jackson CSV): quotes and embedded commas break `split(",")` |
| Sort a file bigger than memory | External merge sort: sort chunks, merge (see the sorting lesson) or use `sort` on the OS |
| Random access (index files, databases) | `FileChannel` or `RandomAccessFile` with offsets |
| Very fast bulk reads | `FileChannel.map` (memory-mapped file): the OS pages it in on demand |
| Copy a big file | `Files.copy` (OS-assisted) or `FileChannel.transferTo` (zero-copy) |
| Process while it is still being written (tail -f) | Poll the file or use `WatchService` |
| Many small files | Directory streams, parallelism at the file level |

### Reading the diagram

One box: `big file (10 GB)`. **The size in the box is the point: the file is far larger than your memory, so the next boxes can only ever hold a small window of it.** Say how much heap `Files.lines` needs for this file compared with `Files.readAllLines`.

### What an interviewer will push on

*"How do you process a file that's larger than memory?"* "Stream it: `Files.lines` or a `BufferedReader` reads one line at a time, so memory use is constant. I close the stream with try-with-resources, name the charset explicitly, and avoid `readAllLines` or `readString` for anything large."

*"Why specify a charset explicitly?"* "Bytes only become text through an encoding. Relying on the platform default caused different results on different machines before Java 18; being explicit, usually UTF-8, makes behaviour the same everywhere."

> **New words**
> - **Stream (I/O):** data processed sequentially in pieces.
> - **Heap:** the JVM's object memory.
> - **`OutOfMemoryError`:** thrown when the heap is exhausted.
> - **Charset / encoding:** the rule mapping bytes to characters.
> - **Mojibake:** garbled text from decoding with the wrong charset.
> - **BOM:** byte-order mark at the start of some text files.
> - **Path traversal:** using `..` to escape an intended directory.
> - **Memory-mapped file:** a file exposed as memory by the OS.

### Check yourself

**1. Why must you close the stream returned by `Files.lines`?**
It holds an open file handle that is released only on close.

**2. What does `"😀".length()` return, and why?**
2: the emoji lies outside the basic plane and is stored as two UTF-16 `char`s.

## 2
### Buffer: fewer system calls

Reading is half of the story; writing has a different cost. The caption: *"Buffered writers batch small writes."* The picture adds `reader (line by line)` and `temp file (write)`: `big file → reader → temp file`.

### What a system call costs

Your program can't touch the disk directly. Each read or write asks the operating system through a **system call**, which switches from user mode to kernel mode, copies data, and returns: typically **0.5–2 µs** of fixed overhead even for one byte. The disk itself may add far more (an SSD write ~20–100 µs when it must reach the device; a spinning disk ~5–10 ms).

Writing a 100 MB file one byte at a time:

```
100,000,000 bytes × ~1 µs per call = ~100 seconds
```

Writing it in 8 KB blocks:

```
100,000,000 / 8192 ≈ 12,200 calls × ~10 µs each ≈ 0.12 seconds
```

An 800× difference for exactly the same data. **Buffering** collects many small writes in a memory array and flushes them in one system call when the buffer fills.

### Unbuffered versus buffered

```java
// Slow: each write() goes to the operating system
try (var out = new FileOutputStream("out.bin")) {
    for (int i = 0; i < 100_000_000; i++) out.write(i);
}

// Fast: writes land in an 8 KB array; the OS is called once per 8 KB
try (var out = new BufferedOutputStream(new FileOutputStream("out.bin"))) {
    for (int i = 0; i < 100_000_000; i++) out.write(i);
}
```

For text:

```java
try (BufferedWriter w = Files.newBufferedWriter(Path.of("report.csv"))) {       // UTF-8, buffered
    w.write("id,city,total");
    w.newLine();
    for (Order o : orders) {
        w.write(o.id() + "," + o.city() + "," + o.totalPaise());
        w.newLine();
    }
}   // close() flushes the remaining buffer and releases the file
```

`Files.newBufferedReader/Writer` and `Files.lines` already buffer. `FileReader` (without `BufferedReader`) reads in small chunks and is slow for line-by-line work. `PrintWriter` wraps a writer and swallows exceptions (check `checkError()`), so for production code prefer `BufferedWriter`.

### Flush, close and durability

Three different guarantees, often confused:

| Action | What it does | Survives a power cut? |
|---|---|---|
| `write()` into a `BufferedWriter` | Data sits in **your program's** buffer | No: lost if the process dies |
| `flush()` | Pushes the buffer into the **operating system's** page cache | If the *process* crashes, yes; if the *machine* loses power, no |
| `close()` | Flushes and releases the file | Same as flush |
| `FileChannel.force(true)` / `FileOutputStream.getFD().sync()` | Asks the OS to write to the physical device (fsync) | **Yes**, once the call returns |

So "I closed the file" does not mean the bytes are on the disk. The operating system keeps recently written data in memory and writes it out within seconds. For data that must survive a crash, such as a transaction log or a payments journal, call `force()` (fsync) at the commit point. Databases do exactly this, and it is why `fsync` latency limits commits per second (on a typical cloud SSD, a few hundred to a few thousand a second per device unless batched: **group commit**).

Forgetting to close is a leak and can also lose the buffered tail: always use try-with-resources.

### Buffer sizes

The default `BufferedReader`/`BufferedOutputStream` buffer is 8,192 bytes. Larger buffers (64 KB–1 MB) can help for bulk sequential copies; beyond that, returns diminish and memory grows. Match the I/O to the device: SSDs and network file systems often prefer 64 KB+ blocks. Measure rather than guess.

```java
try (var in = new BufferedInputStream(new FileInputStream(src), 1 << 16);       // 64 KB
     var out = new BufferedOutputStream(new FileOutputStream(dst), 1 << 16)) {
    in.transferTo(out);                                                           // Java 9: copy everything, chunked
}
```

### Don't buffer twice or wrongly

- A `BufferedReader` wrapped around a `BufferedReader` doesn't help
- Reading a **network** stream line by line without a buffer causes many tiny packets
- Mixing buffered and unbuffered access to the same underlying stream gives surprising order
- Don't flush after every line "to be safe": that defeats the buffer (flush at meaningful boundaries, e.g. per batch or per message)
- For **System.out** with huge output, `PrintStream` flushes on newline when autoflush is on; wrap `System.out` in a `PrintWriter(new BufferedWriter(...))` for bulk output (competitive-programming trick)

### The temp-file pattern begins

Look at the picture: the reader reads the big file line by line, and results go to a **temp file**, not directly over the original. Why? Suppose you are rewriting `customers.csv` to fix a column. If you open the *original* for writing, it is truncated to zero bytes immediately, and your read of the old content is now impossible. Worse, if the program crashes halfway, the file is a half-written mess and the old data is gone. Writing the new version to a **separate file**, then swapping it into place, keeps the old version intact until the new one is complete:

```java
Path src = Path.of("customers.csv");
Path tmp = Files.createTempFile(src.getParent(), "customers-", ".tmp");        // same directory → same file system (step 3)

try (BufferedReader in = Files.newBufferedReader(src);
     BufferedWriter out = Files.newBufferedWriter(tmp)) {
    String line;
    while ((line = in.readLine()) != null) {
        out.write(fix(line));
        out.newLine();
    }
}   // both closed and flushed here
```

The swap is the next step.

### Other buffering layers

Data passes through several buffers on its way to disk: your `BufferedWriter` (8 KB) → the OS **page cache** (gigabytes, flushed every few seconds) → the disk controller's cache → the physical medium. Each layer improves speed and adds a place where data can be lost on a crash. Applications that care (databases, message brokers like Kafka, which relies on the page cache and replication instead of fsync-per-message) choose deliberately where to pay for durability.

### Performance notes

| Technique | When |
|---|---|
| `BufferedReader`/`Writer` | Default for text |
| `Files.readAllBytes` | Small files only |
| `FileChannel` + `ByteBuffer` | Binary protocols, fine control |
| `FileChannel.transferTo/From` | Copying (zero-copy via `sendfile` to sockets: how static file servers and Kafka work) |
| `MappedByteBuffer` | Random access over large files; beware unmapping and 2 GB per mapping |
| Parallel reading | Split a file into byte ranges aligned on line breaks; only helps if the disk isn't the bottleneck |
| Compression | `GZIPInputStream`/`GZIPOutputStream` trade CPU for disk; wrap with buffers on both sides |

### Reading the diagram

Three boxes: `big file (10 GB)`, `reader (line by line)` and `temp file (write)`. **Both ends are streams with small buffers, so only a few kilobytes occupy memory at any time even though ten gigabytes flow through.** Say what would be lost if the process crashed before the buffer was flushed.

### What an interviewer will push on

*"Why do buffered streams improve performance?"* "Each unbuffered read or write is a system call with fixed overhead. A buffer collects many small operations in memory and performs one large call, which can make bulk I/O hundreds of times faster."

*"Is a closed file guaranteed to be on disk?"* "No. `close()` flushes the process's buffer into the operating system's page cache, but the OS writes to the device later. For crash-safe durability you must force an fsync, for example `FileChannel.force(true)`."

> **New words**
> - **System call:** a request from a program to the operating system.
> - **Buffer:** a memory area batching small I/O operations.
> - **`flush()`:** pushes buffered data to the next layer.
> - **Page cache:** the OS's in-memory copy of file data.
> - **`fsync` / `force`:** forcing data to the physical device.
> - **Group commit:** batching several commits into one fsync.
> - **Zero-copy:** moving data without copying through user space.
> - **Durability:** data surviving crashes and power loss.

### Check yourself

**1. Why is writing one byte at a time to a `FileOutputStream` slow?**
Each write is a system call with fixed overhead, so a hundred million calls take minutes.

**2. What does `flush()` guarantee?**
Only that buffered data reaches the operating system, not that it's on the physical disk.

## 3
### Replace: all or nothing

The danger moment. The caption: *"Rename is atomic on the same file system."* The picture's last box: `target (atomic rename)`.

### Why overwriting in place is dangerous

Suppose your service rewrites `prices.json` every minute, and other processes read it. What can go wrong if you open it for writing and stream the new content in?

1. **A reader sees half a file:** truncated JSON that fails to parse, or old and new data mixed
2. **A crash mid-write:** the power fails, the process is killed (`kill -9`), the disk fills up: the file is left truncated or corrupt, and **the old good version is gone**
3. **Two writers collide:** both truncate and interleave their output

The result is the kind of bug that appears once a month in production and is impossible to reproduce.

### The pattern: write aside, then rename

1. Write the complete new content to a **temporary file in the same directory**
2. Make sure it is fully written (flush; for crash-safety `force()` the file)
3. **Rename** the temp file over the target in a single atomic step

```java
Path target = Path.of("/data/prices.json");
Path tmp = Files.createTempFile(target.getParent(), "prices-", ".tmp");        // same directory → same file system
try {
    try (FileChannel ch = FileChannel.open(tmp, StandardOpenOption.WRITE)) {
        ch.write(ByteBuffer.wrap(json.getBytes(StandardCharsets.UTF_8)));
        ch.force(true);                                                        // data on the device before the rename
    }
    Files.move(tmp, target, StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
} catch (IOException | RuntimeException e) {
    Files.deleteIfExists(tmp);                                                 // clean up leftovers on failure
    throw e;
}
```

On POSIX file systems (Linux, macOS), `rename(2)` is **atomic**: at every instant a reader opening `prices.json` sees either the *complete old file* or the *complete new file*, never a mixture and never a missing file. A crash before the rename leaves the old file intact (plus a stray temp file to clean up); a crash after leaves the new one.

### Why "on the same file system" matters

Rename is atomic only **within one file system** (one mounted volume). A move across volumes (say `/tmp` on a RAM disk to `/data` on a network disk) can't be a rename; the OS must **copy then delete**, which is neither atomic nor instantaneous. Hence the temp file goes in the target's own directory, not in `System.getProperty("java.io.tmpdir")`.

`StandardCopyOption.ATOMIC_MOVE` makes Java *throw* `AtomicMoveNotSupportedException` instead of silently falling back to copy-and-delete: loud failure beats a false guarantee. Notes:

- On Windows, replacing an open file may fail if another process has it open
- Some network file systems (NFS, SMB) offer weaker guarantees
- With `ATOMIC_MOVE`, whether an existing target is replaced is platform-dependent; on POSIX it replaces, on others it may throw

### Make the directory entry durable too

A rename changes the **directory**, and that also sits in cache. For full crash safety, `fsync` the directory after the rename (on Linux, open the directory and call `FileChannel.force`); databases and package managers do this. For most application files, the temp-and-rename gets you "never corrupt", which is the important property; fsync of file and directory add "never lost".

### Where else you meet "write aside, swap"

| Place | Same idea |
|---|---|
| Config reloads | Build the new config object fully, then swap the **reference** atomically (`AtomicReference.set`) |
| Deployments | Upload to a new directory, then flip a `current` symlink (symlink replacement via rename is atomic): zero-downtime releases |
| Database migrations | Build a new table, then rename it |
| Databases themselves | Write-ahead log, then apply; copy-on-write B-trees (LMDB) swap the root pointer |
| Caches | Build the new map offline, then replace the field (a `volatile`/`AtomicReference` write) |
| Object storage (S3) | A new object version is visible all at once; there is no partial overwrite |
| Git | Objects are immutable; refs update by lockfile + rename |

### Locks: coordinating multiple writers

Atomic rename protects readers; two writers still race ("lost update": both read v1, both write, one result is lost). Options:

- **One writer** by design (a single scheduled job)
- **File lock:** `FileChannel.tryLock()` (advisory; coordinates cooperating processes; behaviour differs on network file systems)
- **Lock file:** `Files.createFile(lockPath)` fails if it exists: an atomic "create if absent"
- Move the state into a **database** that already solves this

### Cleaning up temp files

Failures leave `*.tmp` files behind. Defences: delete in `catch`/`finally` (as above), give temp files a recognisable prefix, run a sweep at start-up that removes stale ones (older than a day), and make sure partial files are never mistaken for real ones by reading code (consumers should ignore `*.tmp`).

### Testing the failure paths

Use JUnit's `@TempDir` to give each test an isolated directory. Simulate failure by making the directory read-only or throwing an exception midway, and assert that the **original file still has its old content**:

```java
@Test void failedWriteLeavesOldFileIntact(@TempDir Path dir) throws Exception {
    Path target = dir.resolve("prices.json");
    Files.writeString(target, "{\"v\":1}");
    assertThrows(IOException.class, () -> store.save(target, failingSource()));     // a source that throws midway
    assertEquals("{\"v\":1}", Files.readString(target));                            // the old content survived
    try (var s = Files.list(dir)) { assertEquals(1, s.count()); }                    // and no temp file left behind
}
```

### Summary: the file-handling checklist

1. **Stream** large inputs (`Files.lines`, `BufferedReader`), never read them whole
2. **Close** everything with try-with-resources (streams from `Files.lines`, `Files.walk`, `Files.list` too)
3. **Name the charset** (UTF-8)
4. **Buffer** writes; flush at meaningful boundaries
5. **Replace atomically** via temp file in the same directory + `ATOMIC_MOVE`
6. **fsync** when the data must survive power loss
7. **Validate paths** that come from users
8. **Handle failures** and clean up temp files
9. **Test** with `@TempDir`, including crash paths

### The whole answer, in one minute

> "For big files I stream rather than load: `Files.lines` or a `BufferedReader` keep memory constant at one line, with try-with-resources so handles are released and an explicit UTF-8 charset so text means the same everywhere. Writes go through a buffer, because each unbuffered write is a system call; but `close` only hands data to the OS page cache, so data that must survive power loss needs an fsync. To update a file safely I never overwrite in place: I write the new content to a temp file in the same directory, force it to disk, then `Files.move` with `ATOMIC_MOVE` over the target, because rename within one file system is atomic: readers see the old file or the new one, never half of it, and a crash leaves the old one intact. User-supplied paths get normalised and checked against the base directory to stop path traversal."

### Reading the diagram

Four boxes: `big file (10 GB)`, `reader (line by line)`, `temp file (write)` and `target (atomic rename)`. **The first three are the slow, interruptible work; only the last arrow is instantaneous and all-or-nothing, which is what makes a crash anywhere before it harmless.** Say where the temp file must be created for the final rename to be atomic.

### What an interviewer will push on

*"How do you safely update a file that other processes read?"* "Write the new content to a temporary file in the same directory, flush and fsync it, then atomically rename it over the original with `Files.move(..., ATOMIC_MOVE)`. Readers see either the complete old file or the complete new file, and a crash leaves the old one intact."

*"Why does the temp file have to be on the same file system?"* "Rename is atomic only within one file system. Across file systems the OS must copy and delete, which isn't atomic and can leave a partial file; `ATOMIC_MOVE` throws instead of falling back."

> **New words**
> - **Atomic:** happens entirely or not at all, with no visible middle state.
> - **Rename (move):** changing a file's directory entry.
> - **File system / volume:** one mounted storage area.
> - **`ATOMIC_MOVE`:** the NIO option demanding an atomic rename.
> - **Symlink:** a file that points to another path.
> - **Advisory lock:** a lock only cooperating programs honour.
> - **Lost update:** two writers overwrite each other's change.
> - **`@TempDir`:** JUnit's isolated temporary directory.

### Check yourself

**1. What does a reader see during an atomic rename that replaces a file?**
Either the complete old file or the complete new file, never a partial one.

**2. Why create the temp file in the target's directory instead of the system temp directory?**
So both are on the same file system; otherwise the move becomes a non-atomic copy and delete.
