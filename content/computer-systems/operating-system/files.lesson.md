---
title: Has it really been saved?
level: intermediate
minutes: 13
summary: write says "done", and the data is only in memory. What really happens when saving, why databases call fsync, and how a deleted file goes on filling up the disk.
outcomes:
  - Explain what lies between write and the disk
  - Save a file so that it survives a power cut
  - Solve the riddle of the full disk
key_points:
  - write only puts things in the page cache. Only fsync brings them to the disk.
  - A name is just an entry in a directory. The file is an inode.
  - Whoever wants to replace a file writes a new one, fsyncs it and renames it.
  - Free memory is wasted memory. Linux uses it for files.
references:
  - {kind: article, title: Files are hard, url: "https://danluu.com/file-consistency/", source: Dan Luu, minutes: 21, why: "How even good programs save incorrectly. Sobering and very instructive."}
  - {kind: article, title: "PostgreSQL's fsync() surprise", url: "https://lwn.net/Articles/752063/", source: LWN, minutes: 6, why: "What happens when fsync reports an error, and why Postgres got it wrong for twenty years."}
  - {kind: video, title: PostgreSQL vs. fsync, url: "https://www.youtube.com/watch?v=1VWIGBQLtxo", source: FOSDEM, minutes: 44, why: "The same story, told by somebody who was involved."}
  - {kind: article, title: Help! Linux ate my RAM!, url: "https://www.linuxatemyram.com/", source: linuxatemyram.com, minutes: 3, why: "For everyone who's ever been startled by \"free\"."}
interview:
  - q: How do you replace a configuration file safely?
    level: intermediate
    a: I write the new content into a temporary file in the same directory, call fsync on it, and rename it over the old one. The renaming is atomic, so readers see either the old or the new one, never half. To be sure that the renaming itself survives a power cut, I also call fsync on the directory.
  - q: df says the disk is full, but du only finds half of that. Why?
    level: intermediate
    a: Most likely a deleted file that a process still has open. The name's gone, so du doesn't find it, but the blocks are only released when the last one closes it. lsof +L1 shows them. The usual culprit is a log file, and the solution is to have the program reopen it or to restart it.
---
You hand the post office a letter, and they say "all right". Has it arrived? No. It's in a sack. If the sack burns this evening, it's gone, even though they said "all right".

`write()` is that post office.

## The way to the disk

:::slides
title: What "saved" means
nodes:
  p: service 0,1.3 Program
  c: cache 4.6,1.3 Page cache | in memory
  d: db 9.2,1.3 Disk
frames:
  - title: write
    text: "The kernel copies the data into its **page cache** and says \"done\". With 4 KB that took 0.4 µs in my measurement. The disk doesn't know about it yet."
    links: ["p ~> c: write"]
    hot: [c]
  - title: Later
    text: "Within the next half a minute or so, the kernel writes it out in the background, many at once and well sorted. If the power fails before that, it's gone. If only the **program** crashes, nothing happens, since the kernel's still there."
    links: ["c ~> d: some time"]
  - title: fsync
    text: "\"Now, please, and don't answer until it's really on the disk.\" That took 187 µs for me, over 400 times as long. On other disks it may be many milliseconds."
    links: ["p ~> c: fsync", "c ~> d: now"]
    hot: [d]
:::

This explains a lot. Why programs that write a lot seem so fast. Why a database is slower than a text file: it really **means it** with every `COMMIT`. And why it helps to collect several commits into one `fsync`.

For reading, it's the reverse. The first time from the disk, and every other time from the page cache. That's why the second run of a program is always quicker, and why you should be suspicious with measurements.

:::note
kind: tip
title: "\"My memory's full!\""
text: |
  It isn't. `free -h` shows little under `free`, as Linux uses everything that's left over for the page cache. As soon as a program needs it, it's cleared. Look at **`available`**. That's the honest number.
:::

## A name isn't a file

A file is an **inode**: a number with size, owner, rights and a list of blocks. The **name** isn't in it. Names are in directories, and are nothing but "tea.txt → inode 4711".

:::cards
title: What follows from that
items:
  - {front: "Two names for one file", back: "`ln tea.txt copy.txt` makes a hard link. Both are equally genuine. If you delete one, the other remains."}
  - {front: "Renaming is instant", back: "Even with 100 GB. Only an entry in the directory changes, as long as you stay on the same file system."}
  - {front: "Deleting is called unlink", back: "It removes a name. The file only goes once the last name is gone **and** nobody has it open."}
  - {front: "You can run out of inodes", back: "\"No space left on device\", and yet `df -h` shows space. Look at `df -i`. Millions of tiny files are to blame."}
:::

## The deleted file that's still there

An alarm at night: the disk's full. You find a log with 40 GB and delete it. `df` still says 100 percent.

The program still has it open, and goes on writing. I've reproduced it: after deletion, the open file has **0 names and still 50 MB**, and `/proc/self/fd` shows `/tmp/big (deleted)`.

```bash
lsof +L1                       # open files without a name
truncate -s 0 /var/log/app.log # empty it instead of deleting it
```

The best thing: don't delete logs in use, but **empty** them, or let logrotate do it, which tells the program to open a new file.

## Saving so that it lasts

The obvious way is `open(..., "w")`, and it's dangerous. It first empties the file, then writes. If something happens in between, you have **neither** the old one **nor** the new one.

:::order
prompt: How do you replace config.json so that there's always a complete version?
items:
  - "Write the new content to config.json.tmp, in the same directory"
  - "fsync on config.json.tmp"
  - "Rename it to config.json"
  - "fsync on the directory"
why: Renaming is atomic. Without the first fsync, the new name could already be on the disk while the content isn't there yet, and after a power cut you'd have an empty file. The last one makes sure that the renaming lasts as well.
:::

Databases do it differently, as they can't rewrite 100 GB each time. They write every change into a **log** first, with `fsync`, and only later into the actual tables. After a crash they read the log. You know this as the WAL.

:::note
kind: warning
title: If fsync reports an error
text: |
  Then don't simply try again. Linux may have thrown the page away already, and the second `fsync` says "all good", though the data's lost. Postgres relied on this for twenty years. Since 2018, it stops on purpose in such a case, and starts again from its log.
:::

## Large and small

A disk likes **large pieces, one after another**. Even SSDs, on which nothing turns any more. Reading 1 GB as a single file is far faster than as 250,000 files of 4 KB, since with each one there's a name to look up, an inode to read and a system call or three to make. That's why copying a folder with `node_modules` takes so long, and why you put it into an archive first.

:::quiz
questions:
  - q: "Your program calls write, gets a success, and crashes a second later. The computer goes on running. Is the data gone?"
    options: ["Yes, always", "No, it's in the kernel's page cache and will be written", "Only with SSDs", "Only without journaling"]
    answer: 2
    why: The page cache belongs to the kernel. The data's only lost if the kernel or the power goes.
  - q: "`df -h` shows 40 percent, but creating files fails with \"No space left\". What do you check?"
    options: ["Memory", "The permissions", "df -i, the inodes", "The network"]
    answer: 3
    why: Every file needs an inode, and on many file systems their number is fixed.
  - q: "Why write to a temporary file and then rename it?"
    options: ["Readers never see a half-finished file", "It's faster", "It saves space", "Because write can't overwrite"]
    answer: 1
    why: The name changes over in one go. Before that everyone sees the old one, and afterwards the new one.
:::

:::read
title: Files are hard
url: https://danluu.com/file-consistency/
source: Dan Luu
minutes: 21
why: "Afterwards you'll use a database in situations where you used to write a file yourself."
:::

:::think
prompt: |
  On your laptop, an import with one commit per row manages 5,000 rows per second. On the server, with better hardware on paper, it's 300. What could be the explanation?
answer: |
  Every commit waits for one `fsync`. So the rate is limited by how quickly the disk **confirms**, and not by CPU or bandwidth. 300 per second are about 3 ms each, which is typical for a network disk in the cloud, that has to store it in several places first. Your laptop has its SSD directly in it. And some operating systems cheat: on macOS, the ordinary `fsync` doesn't force it all the way through the disk's own cache. There you'd need `F_FULLFSYNC`. The solution is the same in any case: collect 1,000 rows per commit, and then one wait is shared between 1,000. Or use COPY straight away.
:::
