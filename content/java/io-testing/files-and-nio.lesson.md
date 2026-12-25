---
title: Counting words in ten volumes
level: intermediate
minutes: 10
summary: "An encyclopaedia in ten volumes. Do you carry all ten to the table, or take one page at a time? Reading files is this question. Plus: closing, writing safely, and paths from strangers."
outcomes:
  - Read small and huge files in the right way
  - Close everything reliably
  - Write files so that they're never half-finished
  - Check paths from outside
key_points:
  - Path and Files. The old File is only for old interfaces.
  - Everything at once only if you know it's small.
  - Files.lines and Files.list have to be closed.
  - Write to a temporary file, then rename.
  - Never put a path from outside together without checking.
references:
  - {kind: docs, title: "The File System API", url: "https://dev.java/learn/java-io/file-system/", source: dev.java, minutes: 30, why: "Paths, reading, writing, walking directories."}
  - {kind: docs, title: "JEP 400: UTF-8 by Default", url: "https://openjdk.org/jeps/400", source: OpenJDK, minutes: 8, why: "Which encoding applies if you don't say anything."}
  - {kind: docs, title: "Path Traversal", url: "https://owasp.org/www-community/attacks/Path_Traversal", source: OWASP, minutes: 6, why: "How attackers use ../ to get at files they aren't meant to see."}
interview:
  - q: How do you read a 20 GB file with 512 MB of memory?
    level: intermediate
    a: "Line by line, with Files.lines in a try-with-resources or a BufferedReader. Then only one line and a small buffer are in memory. What counts is that my result stays small too, so sum up or write out at once, instead of collecting all lines in a list. If one line could be huge, I have to read in blocks."
  - q: How do you prevent a reader from seeing a half-written file?
    level: intermediate
    a: "I write to a temporary file in the same directory, and then rename it with ATOMIC_MOVE. Renaming within one file system is atomic, the reader sees either the old one or the new one. In another directory it might be another file system, then it's a copy. If it has to survive a power cut, I additionally need a force on the channel."
---
Your task: count how often "India" occurs in a ten-volume encyclopaedia.

- **Way A:** carry all ten volumes to the table and open them. The table collapses.
- **Way B:** take one page, count, put it back, next page. A tiny table's enough, whether for ten volumes or a thousand.

The table is your memory.

```java
import java.nio.file.*;
Path dir = Files.createTempDirectory("demo");
Path f = dir.resolve("notes.txt");
Files.writeString(f, "India is large\nTea from Assam\nIndia again\n");

Files.readString(f).length()                      // 42      way A: everything at once
long n;
try (var lines = Files.lines(f)) {                // way B: line by line
    n = lines.filter(l -> l.contains("India")).count();
}
n                                                 // 2
```

:::slides
title: What's in memory?
frames:
  - title: "readString, 20 GB"
    text: "Everything has to fit at the same time. `OutOfMemoryError`."
    viz:
      - {type: array, title: memory, values: [page 1, page 2, page 3, page 4, "…"], tones: {0: bad, 1: bad, 2: bad, 3: bad, 4: bad}}
  - title: "Files.lines, 20 GB"
    text: "One line at a time (plus a small buffer). The file can be as large as it likes."
    viz:
      - {type: array, title: memory, values: ["", "", page 3, "", ""], tones: {2: found}}
  - title: "Files.lines(…).toList()"
    text: "And back to way A. It isn't the reading that decides but what you **keep**."
    viz:
      - {type: array, title: memory, values: [page 1, page 2, page 3, page 4, "…"], tones: {0: bad, 1: bad, 2: bad, 3: bad, 4: bad}}
:::

## Closing isn't a formality

Each open file occupies a number in the operating system, and there are often only 1,024 of them. If you forget to close, everything runs fine, for days. Then: *Too many open files*, and suddenly the database connection doesn't work any more either.

`Files.lines`, `Files.list` and `Files.walk` are streams with an open file behind them. So always `try (…)`. `readString` and `readAllLines` close themselves.

:::quiz
questions:
  - q: "`Path p = Path.of(\"/data\", \"2026\", \"a.csv\")`. Does the file exist now?"
    options: ["No. A path is only an address. It says nothing about whether anybody lives there", "Yes", "Only on Linux", "It's created"]
    answer: 1
    why: "Only `Files.…` touches the disk."
  - q: "`if (Files.exists(p)) Files.delete(p);`. What's the weak point?"
    options: ["Too slow", "exists is out of date", "None", "Between the question and the deed somebody else can delete it. Better deleteIfExists"]
    answer: 4
    why: "\"Check, then act\" is a gap. You'll meet it again with threads and with databases."
:::

## Writing: never half-finished

Your program writes `prices.json`, 200 MB. In the middle it crashes. Or another one reads just at this moment. Both see half a file.

:::order
prompt: "Write safely"
items:
  - "Create a temporary file **in the same directory**"
  - "Write everything into it"
  - "Close"
  - "`Files.move(tmp, target, ATOMIC_MOVE, REPLACE_EXISTING)`"
why: "Renaming within a file system happens in one go: before it, everybody sees the old one, afterwards the new one. In between there's nothing."
:::

```java
void save(Path target, String text) throws java.io.IOException {
    Path tmp = Files.createTempFile(target.getParent(), "save", ".tmp");
    try {
        Files.writeString(tmp, text);
        Files.move(tmp, target, StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
    } finally {
        Files.deleteIfExists(tmp);                // in case something went wrong
    }
}
save(dir.resolve("prices.json"), "{\"tea\": 20}");
Files.readString(dir.resolve("prices.json"))      // "{\"tea\": 20}"
```

## Paths from strangers

A web page offers `/download?file=report.pdf`. Somebody asks for `file=../../etc/passwd`.

```java
Path safe(Path base, String name) {
    Path p = base.resolve(name).normalize();
    if (!p.startsWith(base)) throw new SecurityException("outside: " + name);
    return p;
}
safe(Path.of("/data"), "report.pdf")              // /data/report.pdf
safe(Path.of("/data"), "../etc/passwd")           // SecurityException: outside: ../etc/passwd
```

`normalize` resolves the `..`, then check whether you're still in the right folder. Better still: don't accept file names at all but an ID, and look up the path yourself. The same applies when unpacking zip files, whose entries can also be called `../../something`.

:::compare
title: Which method when?
tabs:
  - label: Small, text
    text: |
      `Files.readString`, `Files.writeString`, `Files.readAllLines`. Configuration, templates.
  - label: Large, text
    text: |
      `Files.lines` or `Files.newBufferedReader`. For writing `Files.newBufferedWriter`.
  - label: Bytes, pass through
    text: |
      `Files.copy(in, path)` or `in.transferTo(out)`. An uploaded film goes straight on, without ever being in memory completely.
:::

:::sort
prompt: All at once or bit by bit?
buckets: [All at once, Bit by bit]
items:
  - {text: "A settings file of 2 KB", into: All at once, why: "Simple is good."}
  - {text: "A user uploads a file", into: Bit by bit, why: "You don't know how large it is. And set an upper limit!"}
  - {text: "A log of 8 GB", into: Bit by bit, why: "Line by line."}
  - {text: "An email template", into: All at once, why: "Once at the start, and then keep it."}
:::

:::note
kind: warning
title: In the container it's gone
text: "Files that you write inside a container disappear with it. And if three copies of your service are running, each has its own disk. Uploads belong in an object store (such as S3), not in `/tmp`."
:::

:::video
youtube_id: ScUJx4aWRi0
title: "Java File Input/Output - It's Way Easier Than You Think"
channel: Coding with John
minutes: 8
why: "Reading and writing in the simplest forms, with closing."
:::

:::think
prompt: |
  Every night a file arrives with orders, sometimes 5 MB, on sale days 9 GB. The program reads it with `readAllLines`, converts it into objects, and saves them with one `saveAll(list)`. On Diwali it crashes. What do you change, and is `Files.lines` enough?
answer: |
  `Files.lines` alone isn't enough, since afterwards the list with all the objects is in memory again. The **whole path** must flow:

  1. Read line by line.
  2. Collect 1,000 at a time.
  3. Save these 1,000, forget them, carry on.

  ```java
  <T> void inBatches(Iterator<T> it, int size, java.util.function.Consumer<List<T>> save) {
      var batch = new ArrayList<T>(size);
      while (it.hasNext()) {
          batch.add(it.next());
          if (batch.size() == size) { save.accept(List.copyOf(batch)); batch.clear(); }
      }
      if (!batch.isEmpty()) save.accept(List.copyOf(batch));
  }
  inBatches(List.of(1, 2, 3, 4, 5).iterator(), 2, b -> System.out.print(b + " "))     // [1, 2] [3, 4] [5]
  ```

  Never forget the last, half-full batch! It's a classic: 9,999,500 of 10,000,000 orders, and nobody notices.

  Now there's a new question. Everything used to be in one go, now half of it's in the database if it crashes in batch 400. So after a restart: which ones do we have already? Either the order number is unique and duplicates are ignored, or you note the last line that was done.

  That's the normal price: *flowing* instead of *everything at once* saves memory, and in return you have to think about half-finished states.
:::
