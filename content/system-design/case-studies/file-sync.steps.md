## 1
### A folder that is in two places

You save `thesis.docx` into a folder on your laptop. You walk to the library, open your phone and **it is there.** You fix a typo on the phone. When you get home, the laptop has the fix.

That is the entire product. Dropbox, Google Drive and OneDrive are versions of it, and it is a very good interview question, because the obvious implementation is wrong in about six interesting ways.

### Try the obvious implementation

*Watch the folder. When a file changes, upload it. On other devices, download it.* Now use it for a week.

- **Your thesis is 80 MB**, because of the figures. You fix a comma. **It uploads 80 MB.** You save every two minutes while writing. *Step 2*
- You rename a folder of 4,000 photos. **Does the phone download 4,000 photos it already has?** *Steps 2 and 3*
- The phone was off for a week. **How does it find out what changed?** Compare every file with the server? *Steps 3 and 7*
- You change something on the laptop. **How does the phone know to look?** *Step 4*
- You edit the thesis on the laptop on a flight, and on the phone at the airport. **Both upload. Whose version survives?** *Step 5*
- The laptop's battery dies halfway through uploading. **Is there now half a thesis on the server, syncing to your phone?** *Step 6*
- A bug in the client decides the folder is empty. **It faithfully syncs the deletion of everything you own to every device.** *Step 8*

That list is the lesson. It is also a good thing to produce in the first few minutes of the interview, because it shows where the difficulty lives.

### Requirements

| Functional | Non-functional |
|---|---|
| Add, edit, move and delete files, on any device | **Never lose a user's data.** This outranks everything |
| Changes reach other devices in seconds | Send as few bytes as possible |
| Works offline, catches up later | Devices converge to the same state |
| Previous versions can be restored | |

Out of scope unless asked: sharing with other users, real-time co-editing of a document and search.

Notice the first non-functional line. In many systems, availability or latency is the top requirement. **Here it is durability and safety**, and several design decisions will deliberately choose the slower or clumsier option because of it. Saying that early frames the whole answer.

### Numbers

```
users                     50 million
files per user            ~5,000
storage per user          ~20 GB     →  1 exabyte in total
file changes              1 billion a day  ≈  12,000 per second

devices connected
waiting for changes       ~30 million
```

What these say:

- **Storage is enormous**, so not storing the same bytes twice will matter a lot
- **The metadata is large in its own right**: 250 billion files have names, paths and versions. It is a serious database, and a different one from where the bytes live
- **30 million devices are mostly idle, waiting to hear about changes**, so "poll every few seconds" is out

### The central split

One idea organises the architecture, and it is worth stating before any boxes are drawn:

> **The contents of files and the facts about files are different data, and go to different systems.**

- **Contents**: large, immutable blobs of bytes. They go to a **block store**, which is object storage
- **Facts**: *`/thesis.docx`, version 14, made of these pieces, changed at 10:42.* Small, structured, transactional. They go to a **metadata service** with a real database

A library works this way. The books are on shelves in a warehouse and the catalogue is a separate thing that says which book is where. **Moving a book to another category is an edit to the catalogue**, and no paper moves. Renaming a folder of 4,000 photos will turn out to be exactly that.

### The client is half the system

One last framing. In most web system design, the client is a thin thing that calls an API. **Here, a great deal of the logic runs on the device**: watching the filesystem, splitting and hashing files, keeping a local database of what it knows and resolving what to do after a week offline. Remember to design it.

### Reading the diagram

A laptop marked **chunk + hash** and a phone, with nothing between them yet. The label on the laptop is the subject of the next step, and it answers the first problem on the list: 80 MB for a comma.

### What an interviewer will push on

*"Design Dropbox."* State that data safety is the top requirement, then make the central split: file contents as content-addressed chunks in object storage, and file metadata as a versioned journal in a database. List the hard cases, offline edits, partial uploads and conflicts, before solving them.

> **New words**
> - **Metadata:** information about a file, such as its path, size and version, as opposed to its contents.
> - **Block store:** storage for the contents of files, split into blocks or chunks.

### Check yourself

**1. A user renames a 2 GB file. In a well-designed sync system, roughly how much data is uploaded?**
Almost none. A rename changes metadata and no contents.

**2. Which requirement should win if "sync as fast as possible" and "never lose data" conflict?**
Never lose data.

## 2
### A comma should not cost 80 megabytes

You change one character in an 80 MB file. A naive sync uploads 80 MB. Over a hotel connection that is several minutes, for one comma, every time you press save.

The fix is the foundation of the whole system, and it has two ideas in it.

### Idea 1: cut files into chunks

Split each file into pieces of, say, **4 MB.** The thesis becomes 20 chunks.

```
thesis.docx   80 MB

[ 1 ][ 2 ][ 3 ][ 4 ][ 5 ] ... [ 19 ][ 20 ]
  4MB  4MB  4MB  4MB  4MB
```

The comma is in chapter 3, which is inside chunk 7. **Chunks 1 to 6 and 8 to 20 have not changed.** If we can tell that, we upload 4 MB and not 80.

### Idea 2: name each chunk by its contents

How do we tell? **Compute a cryptographic hash of each chunk**, such as SHA-256, and use the hash as the chunk's name.

```python
import hashlib

CHUNK = 4 * 1024 * 1024

def chunk_ids(path):
    with open(path, "rb") as f:
        while block := f.read(CHUNK):
            yield hashlib.sha256(block).hexdigest()
```

A hash is a fingerprint: **the same bytes always produce the same hash, and different bytes, for all practical purposes, never do.** So the thesis is now describable as a list of 20 names:

```
before:  [a3f9, 77b2, 09ce, 51d0, e8a1, 3c44, 9f02, ...]
after:   [a3f9, 77b2, 09ce, 51d0, e8a1, 3c44, d6b7, ...]
                                              ▲
                                        only this changed
```

Comparing two lists tells us exactly what to send. This is **content addressing**, and it is the same idea that git is built on.

### The upload becomes a conversation

The client does not upload and hope. **It asks first.**

```
client:  here are 20 hashes. which do you not have?

server:  I don't have d6b7.

client:  here is d6b7.   (4 MB)
```

In the diagram, that is the label on the block service: **has_blocks? upload missing.**

```python
def upload_file(path):
    ids = list(chunk_ids(path))
    missing = api.has_blocks(ids)
    for chunk_id, data in read_chunks(path):
        if chunk_id in missing:
            api.put_block(chunk_id, data)
    return ids
```

The server verifies each block it receives by **hashing it itself**, and rejects it if the hash does not match the name. A corrupted upload cannot enter the store.

### Look at what falls out for free

This one mechanism solves several problems that did not look related:

| Situation | What happens |
|---|---|
| Edit one comma | **One chunk** uploads |
| Copy the file to another folder | All hashes already exist. **Nothing uploads** |
| Rename a folder of 4,000 photos | **Nothing uploads** |
| Upload is interrupted at chunk 14 of 20 | Retry asks again. **Only 15 to 20 are missing.** Resumable, for free |
| Phone needs the new thesis | It compares the list with what it has and **downloads one chunk** |
| You restore last week's version | It is an older list of hashes. **The chunks are still there** |
| A bit is flipped on disk | **The hash no longer matches**, so corruption is detectable |

### The weakness of fixed-size chunks

A good interviewer will find it. **Instead of a comma, insert a paragraph on page 1.**

Every byte after it shifts forward. **Chunk 1's contents change, and so do chunk 2's, and chunk 3's, all the way to chunk 20**, because every boundary now falls in a different place. We upload 80 MB again.

The answer is **content-defined chunking**: place the boundaries where the *data* meets a condition, such as a rolling hash of the last few bytes ending in a certain pattern, and not every 4 MB. An insertion then disturbs the chunk it lands in, **and the boundaries after it stay where they were**, because the bytes that define them have not changed. rsync uses a related idea, and backup tools such as restic use this one.

In an interview: propose fixed chunks, raise the insertion problem yourself and name content-defined chunking. That sequence is very good.

### Deduplication, and a privacy trap

Since identical chunks have identical names, **the store holds each one once.** If a thousand employees sync the same 200 MB company handbook, it is stored once.

Across different users, this has a subtle leak worth knowing. **The answer to "do you have this hash?" reveals whether anybody has ever uploaded that content.** Someone who can guess a document precisely, a form letter with a salary filled in, could test whether it exists. So deduplication across accounts is either done carefully on the server side, without telling the client it was skipped, or scoped to within one account or organisation.

### Reading the diagram

Two new boxes: the **block service**, labelled *has_blocks? upload missing*, and the **block store**, labelled *content-addressed.* Narrate saving the thesis after fixing the comma, as a conversation between the laptop and the first box.

### What an interviewer will push on

*"How do you avoid re-uploading a large file when a small part changes?"* Split it into chunks named by their hash, ask the server which hashes it is missing and upload only those. Then mention that fixed-size chunks handle insertions badly and content-defined chunking fixes it.

> **New words**
> - **Chunk:** a piece of a file, stored and transferred as a unit.
> - **Content addressing:** identifying data by a hash of its contents.
> - **Deduplication:** storing identical data once, however many times it appears.
> - **Content-defined chunking:** choosing chunk boundaries based on the data itself, so insertions do not shift later boundaries.

### Check yourself

**1. A 40 MB file is split into 4 MB chunks. You overwrite 100 bytes in the middle of the third chunk. How much is uploaded?**
4 MB: that one chunk.

**2. With fixed-size chunks, you insert one byte at the very start of the file. How much is uploaded?**
The whole file, since every chunk's contents shift. Content-defined chunking avoids this.

## 3
### The bytes are up. What is the file?

The block store now contains a chunk called `d6b7`. It has no idea that `d6b7` is part of a thesis, or whose, or that it replaced anything. **It is a warehouse of anonymous boxes.**

The meaning lives in the **metadata service**, and this step is what it stores.

### A version is a list of hashes

The complete description of your thesis, as of 10:42 today:

```json
{
  "path": "/uni/thesis.docx",
  "version": 14,
  "size": 83886080,
  "chunks": ["a3f9", "77b2", "09ce", "...", "d6b7", "..."],
  "device": "laptop",
  "at": "2026-12-17T10:42:09Z"
}
```

About a kilobyte, describing 80 MB. **Version 13 is a nearly identical record with a different seventh hash**, and both can exist at once, sharing 19 chunks. So keeping history costs almost nothing.

### Store changes, in order

Now the central design decision. We could keep a table of *current files* and update rows in place. Instead, keep a **journal**: an append-only list of every change, numbered.

```
namespace: asha's files

 id   action   path                  version  chunks
4401  put      /uni/thesis.docx        13     [a3f9, …, 9f02, …]
4402  put      /photos/goa-01.jpg       1     [b771]
4403  move     /photos → /pics          —     —
4404  delete   /notes/old.txt           —     —
4405  put      /uni/thesis.docx        14     [a3f9, …, d6b7, …]
```

Read it from the top and you have **everything that ever happened to Asha's files.** The current state of her folder is the result of applying the lines in order.

Why this shape? Because of the question that every device will ask, constantly:

> **"I have seen up to 4402. What has happened since?"**

With a journal, the answer is a range query, and it is exact:

```sql
SELECT * FROM journal
WHERE namespace_id = :asha AND id > 4402
ORDER BY id
LIMIT 1000;
```

Lines 4403, 4404 and 4405: *a folder was renamed, a file was deleted, the thesis changed.* Without a journal, the phone would have to compare its 5,000 files against the server's 5,000 files to discover those three facts.

It is a bank statement against a balance. **The balance tells you where you are. The statement tells you how to catch up.**

### Deletes are entries too

Look at 4404. A deletion is **recorded**, and not expressed by the absence of a row. It has to be: a phone that has been offline needs to be *told* to remove `old.txt`. If the row had simply vanished, the phone would look at its copy of the file, see nothing about it on the server **and helpfully upload it again.** Deleted files rising from the dead is a classic bug in naive sync.

This kind of entry is called a **tombstone.**

### And moves are one entry

Look at 4403. Renaming `/photos` to `/pics`, with 4,000 files inside, is **one line.** In a good data model, files point at their parent folder by id and not by path string, so nothing inside the folder changes at all.

### What is a namespace?

The journal is **per namespace**: one user's private files, or one shared folder. Within a namespace, entries have one order, numbered without ambiguity. **Between namespaces, no ordering is needed**, because nobody cares whether Asha's thesis changed before or after a stranger's holiday photos.

That makes the namespace the natural **shard key**:

- All of one namespace's journal lives on one database shard, so appending is an ordinary local transaction
- 50 million users spread over thousands of shards
- **No operation needs to coordinate across shards**

And for scale, very old journal entries can be compacted, with a snapshot of the state at that point. A brand new device reads the snapshot and then the tail.

### The device keeps a cursor

On each device, one small piece of state: **the id of the last journal entry it has applied.** For the phone, `4402`. After catching up, `4405`. That number is the whole of what "being in sync" means, and step 7 shows how much it handles.

### Reading the diagram

Two new boxes: a **metadata service** with `commit(parent_version)` on it, and **namespaces + journal, sharded by namespace.** There is also a new arrow from the phone to the service: `list_changes(cursor)`. Say what the phone sends and what it receives for the journal above, if its cursor is 4402.

### What an interviewer will push on

*"How does a device find out what changed while it was offline?"* The metadata service keeps an ordered, append-only journal per namespace, including deletes and moves, and the device asks for entries after its cursor. Sharding by namespace keeps each journal on one shard.

> **New words**
> - **Journal (change log):** an append-only, ordered record of changes.
> - **Namespace:** a unit of files with its own journal, such as one user's files or one shared folder.
> - **Cursor:** the position in the journal up to which a device has applied changes.
> - **Tombstone:** a record that something was deleted.

### Check yourself

**1. Why must a deletion be written to the journal and not just remove a row?**
Other devices need to learn that the file was deleted. Otherwise they cannot distinguish "deleted elsewhere" from "new here" and may upload it again.

**2. A user renames a folder containing 10,000 files. How many journal entries should that be?**
One.

## 4
### How does the phone know to look?

You save the thesis on your laptop at 10:42:09. The journal now has entry 4405. Your phone is in your pocket, and its cursor says 4404.

**Nothing has told it anything.** We have built a perfect way to answer "what changed?" and nobody is asking.

### Option 1: ask on a timer

Every 5 seconds, each device asks `list_changes`. Count it:

> 30 million devices ÷ 5 seconds = **6 million requests a second**

A person's files change perhaps a few dozen times a day, so **more than 99.9% of those requests return "nothing".** We would build a data centre to say no. Poll every 5 minutes and the load is fine and the product feels broken.

### Option 2: ask, and wait for the answer

Turn it round. The device asks *"has anything changed since 4404?"*, **and the server does not reply until something has.** It simply holds the request open, for up to a minute or so.

```
10:41:30  phone ──▶ "anything after 4404?"
                    ... server holds it ...
10:42:09            laptop's commit creates 4405
10:42:09  phone ◀── "yes"
10:42:09  phone ──▶ list_changes(after=4404)
10:42:10  phone     downloads one chunk. Done
```

**One second, end to end, and the phone made one request in the preceding 39 seconds.** This is **long polling.** If nothing happens for 60 seconds, the server replies "no" and the phone asks again.

A WebSocket would do the job as well. Long polling is popular here because the message is tiny and infrequent and it passes through awkward office networks happily.

### Separate the doorbell from the parcel

Look carefully at what the held request returned: **"yes".** Not the change. Not the file. This separation is deliberate and it is the important idea in the step:

- **The notification says only that there is something new**
- **The device then fetches what**, from the journal, with its cursor

Why is that better than pushing the change itself?

- **A notification can be lost and nothing breaks.** The device asks again in a minute, with the same cursor, and gets everything
- **Ten changes in a second are one "yes"**, and one fetch
- **It can be duplicated or arrive late**, harmlessly
- The notification servers **need no access to file data** and keep no queues of undelivered changes

A doorbell that rings twice does no harm. A parcel delivered twice, or lost, does.

### The notification service

It is a separate tier of servers whose only job is to hold millions of idle connections and release the right ones when told.

```python
waiting: dict[str, set[Request]] = defaultdict(set)

async def wait_for_change(namespace, cursor):
    if latest(namespace) > cursor:
        return "yes"                  # already something new
    req = Request()
    waiting[namespace].add(req)
    try:
        return await req.wait(timeout=60) or "no"
    finally:
        waiting[namespace].discard(req)

def on_commit(namespace):             # from the metadata service
    for req in waiting.pop(namespace, ()):
        req.release("yes")
```

The first two lines close a race that is easy to miss. **If the change happened between the device's last fetch and this request arriving**, there will be no future commit to wake it, so check the current position before going to sleep.

When the metadata service commits, it publishes *"namespace asha changed"* on an internal pub/sub, and whichever notification servers hold her devices release them.

### A shared folder is a fan-out

One case to mention. A company folder is synced by **20,000 employees.** Someone saves a file in it, and 20,000 held requests are released in the same instant, **and all 20,000 devices call `list_changes` at once and then download the same chunk.**

So: add a little **random delay** on the client before fetching, serve the journal read from cache, since all 20,000 ask the identical question, and serve chunks through a CDN. It is the thundering herd again.

### On a phone, in a pocket

A mobile OS will not let an app hold connections open in the background for long. So on phones the doorbell is often a **silent push notification** through APNs or FCM, and failing that, the app syncs when it is opened. The design does not change, **because the doorbell was never trusted to deliver anything.**

### On the laptop, the other direction

For completeness: how does the laptop know that *you* changed a file? The operating system provides file watching, FSEvents on macOS, inotify on Linux. Those are doorbells too, and can miss events, so the client **also rescans the folder periodically** and compares it with its local database.

### Reading the diagram

A new box: **notifications, long poll**, between the metadata service and the phone. Follow the thesis from the moment you press save to the moment it is on the phone, and count the arrows. Then cut the arrow from notifications to the phone and answer: does the phone ever get the file?

### What an interviewer will push on

*"How do other devices learn about a change within a second or two?"* Devices long-poll a notification service that releases them when their namespace changes. The notification carries no data, only a hint, and the device then fetches from the journal with its cursor, so lost notifications are harmless.

> **New words**
> - **Long polling:** a request that the server holds open until there is something to report or a timeout passes.
> - **Thundering herd:** many clients woken by the same event and acting simultaneously.

### Check yourself

**1. 10 million devices poll every 10 seconds. How many requests a second is that?**
One million.

**2. Why should a change notification not contain the change itself?**
Notifications can be lost, duplicated or reordered. If they only prompt a fetch from the journal using a cursor, none of those cases can corrupt the device's state.

## 5
### The flight

Asha has `thesis.docx`, version 14, on both her laptop and her phone. She gets on a plane with the laptop and no wifi, and **spends three hours rewriting chapter 4.**

Her supervisor texts while she is in the air: there is a wrong date on the title page. She lands, is standing at the baggage belt and **fixes the date on her phone.** The phone is online, so it syncs at once. **The server now has version 15: version 14 with the date fixed.**

Then she opens her laptop. It connects. It has a thesis with a new chapter 4, **and it wants to upload it.**

### What should happen?

Walk through the answers a system could give.

**"Accept it. It is the latest upload."** The laptop's file becomes version 16. That file was made from version 14, **so it has the old date.** Her fix is silently gone. She submits her thesis with the wrong date on the front.

**"Compare timestamps and keep the newest."** The phone's edit was at 18:05 and the laptop's last save was at 17:50. So keep the phone's, **and discard three hours of work on chapter 4.** This is worse. (And it trusted two device clocks to agree.)

**"Merge them."** It is a `.docx`, a zipped bundle of XML. We have no idea how to merge it correctly, and a plausible-looking wrong merge is worse than no merge. For a PSD or a video it is not even a meaningful question.

**Both versions contain work she wants. Any answer that picks one destroys something.**

### Detect it first

The system has to *notice* that this is different from an ordinary upload, and the mechanism is one field. **Every upload states which version it was based on.**

```json
{
  "path": "/uni/thesis.docx",
  "parent_version": 14,
  "chunks": ["a3f9", "...", "e11c", "..."]
}
```

*"Here is a new thesis. I made it by editing version 14."* The metadata service compares that with what is current:

```python
def commit(ns, path, parent_version, chunks):
    with db.transaction():
        current = files.get_for_update(ns, path)
        if current.version != parent_version:
            raise Conflict(current=current.version)
        return journal.append_put(ns, path,
                                  current.version + 1, chunks)
```

Replay both arrivals:

- **The phone**, at 18:05: *based on 14.* Current is 14. **Match. Accepted as 15**
- **The laptop**, at 18:20: *based on 14.* Current is **15. Mismatch. Refused**

That refusal is the whole detection. It needs no clocks and no comparison of contents. It is **optimistic concurrency control**, the same `WHERE version = 14` you would use for any database row, and the `for_update` makes sure two commits cannot both pass the check at once.

### Then keep both

On receiving the conflict, the laptop's client does the humble, safe thing:

1. **Save its own version under a new name**: `thesis (Asha's MacBook conflicted copy 2026-12-17).docx`, and upload that as a new file
2. **Download version 15** as `thesis.docx`
3. **Tell her**

She now sees two files. One has the right date, one has the new chapter 4. **It takes her two minutes to combine them, and nothing was lost.**

It is not elegant. It is what Dropbox does, and the reasoning is sound: **the system knows that two people, or two devices, made incompatible choices, and it does not know which choice was right. So it does not make one.** Recall the top requirement from step 1.

### Cases that are not conflicts

To keep this from being annoying, a few situations should resolve silently:

| Situation | Resolution |
|---|---|
| Both devices made **identical** changes | Same chunk hashes. **Not a conflict.** Accept |
| Laptop edited `thesis.docx`, phone edited `notes.txt` | Different files. **No conflict** |
| Phone **renamed** the file, laptop edited its contents | Track files by id, and **apply both** |
| Phone **deleted** it, laptop edited it | **Keep the edit.** An unwanted file is a small problem. Lost work is a large one |

The last row is a good illustration of the principle: when in doubt, the answer that can be undone wins.

### Where merging is possible

For some formats, automatic merging is reasonable: plain text with a three-way merge, as git does, or a document format designed for it with CRDTs, as in that lesson. **That is a different product**, a collaborative editor. For a system that syncs arbitrary files, it cannot be the general answer.

### An ordering rule, before we go on

The callout on this step points at the next one: **commit metadata only after the chunks are safely stored.** Notice that in the sequence above the laptop had already uploaded its new chunks before calling `commit`. Why that order matters is step 6.

### Reading the diagram

The label on the metadata service has said it since step 3: **`commit(parent_version)`.** That argument is this entire step. Narrate the baggage belt and the laptop opening, and say what number each device sends.

### What an interviewer will push on

*"Two devices edit the same file offline and reconnect. What happens?"* Each commit carries the version it was based on. The first succeeds and the second is rejected because its parent is stale, so that client saves its copy as a conflicted copy and downloads the winner. No data is lost, and I wouldn't use timestamps to decide.

> **New words**
> - **Parent version:** the version of a file that a new version was derived from.
> - **Optimistic concurrency control:** accepting a write only if the data has not changed since the writer read it.
> - **Conflicted copy:** a second file created to preserve a change that could not be applied safely.

### Check yourself

**1. A client commits with `parent_version: 7` and the server's current version is 9. What does this tell the server?**
The file was changed at least twice by others since this client last saw it, so applying the commit would overwrite their work.

**2. Why not resolve file conflicts by keeping the most recently modified copy?**
It silently discards the other person's work, and it relies on device clocks being correct.

## 6
### The battery dies at 61%

Saving a new version of the thesis involves two writes, to two different systems: **the chunks go to the block store**, and **the new version record goes to the metadata database.** They cannot be done in one transaction.

So, as with every dual write, the question is: **in which order, and what if we stop halfway?**

### Order 1: metadata first

1. Commit: *thesis is now version 16, made of chunks a3f9 … e11c … 7b40*
2. Start uploading the three new chunks
3. **At 61%, the laptop's battery dies**

Look at the world. **The journal says version 16 exists.** It is committed, so the notification goes out. Asha's phone wakes up, reads the journal, learns that version 16 needs chunk `7b40` and goes to download it. **It does not exist.** It is on a dead laptop.

Her phone now shows a thesis that cannot be opened. If it helpfully replaced its working version 15 first, **she currently has no readable thesis on any device that is switched on.** That is close to the worst thing this product can do.

### Order 2: blocks first

1. Upload the three new chunks
2. **At 61%, the battery dies**

Look at the world now. Two chunks are in the block store and nobody refers to them. **The journal has not changed. Version 15 is current, everywhere, and opens fine.** No notification was sent. From Asha's phone, nothing has happened at all.

She plugs the laptop in that evening. The client asks `has_blocks`, is told that only one is missing, **uploads it and then commits version 16.**

### The rule

> **Write the data first. Publish the reference to it last.**

```python
def save_version(path, parent_version):
    ids = chunk_ids(path)

    missing = api.has_blocks(ids)
    upload(missing)                  # 1. may stop anywhere

    api.commit(                      # 2. the only step that
        path=path,                   #    makes anything visible
        parent_version=parent_version,
        chunks=ids,
    )
```

Everything before `commit` is **invisible preparation.** `commit` is one database transaction, so it happens completely or not at all. **There is a single instant at which version 16 comes into existence, and at that instant everything it needs is already in place.**

That is the second callout for the lesson: *nothing is visible until the commit succeeds.*

### It is a pattern you already know

Once you see it, it is everywhere:

- **git** writes the objects first and moves the branch pointer last
- **A careful program saving a file** writes `file.tmp` and then atomically renames it over `file`
- **Video publishing**, in the previous lesson, writes segments first and the manifest last
- **A blue-green deploy** starts the new servers first and switches traffic last

In each, the last step is small and atomic and it is the one that makes the work visible. Naming the pattern in an interview lands well.

### Do not trust the client about step 1

One hardening detail. `commit` names chunks, and a buggy client might commit hashes it never uploaded, recreating order 1. **So the server checks, inside `commit`, that every referenced chunk exists**, and refuses otherwise.

### And the same care on the way down

The phone receiving version 16 has the mirror-image problem. It must not write new bytes into `thesis.docx` as they arrive, or a dropped connection leaves half a file where a whole one was. So it:

1. Downloads the missing chunks
2. Assembles the file **under a temporary name**
3. Verifies the hashes
4. **Atomically renames it into place**

```python
tmp = path + ".part"
assemble(tmp, chunks)
verify(tmp, chunks)
os.replace(tmp, path)      # atomic: old file or new, never half
```

At every moment, `thesis.docx` is either the complete old version or the complete new one.

### What about the orphans?

Order 2 has a price: chunks that were uploaded and never committed. Over millions of dead batteries, that is real storage. A **garbage collector** finds chunks referenced by no version in any journal and deletes them.

It needs one safeguard, and it is a good catch to make: **a chunk uploaded ten seconds ago is unreferenced because its commit has not happened yet.** So the collector only removes chunks that have been unreferenced for **longer than a generous grace period**, such as days.

Orphaned data is a cost problem. Dangling references are a data loss problem. **Given the choice, design for orphans.**

### Reading the diagram

No new boxes. There are two arrows leaving the laptop, one to the block service and one to the metadata service, and this step is **the order in which they are used.** Put a finger on each in turn and, between them, pull the plug. Then do it the other way round.

### What an interviewer will push on

*"The client crashes in the middle of an upload. What state is the system in?"* Unchanged from any reader's point of view: chunks are uploaded first and the version only becomes visible with an atomic metadata commit afterwards. The leftover chunks are reused on retry or garbage collected after a grace period.

> **New words**
> - **Atomic commit:** a step that takes effect completely or not at all.
> - **Orphaned chunk:** stored data that no version refers to.
> - **Garbage collection:** deleting stored data that is no longer referenced.

### Check yourself

**1. Why upload chunks before committing the metadata that references them?**
If the process stops in between, the result is unreferenced chunks, which are harmless. The other order can leave a published version that points at data which does not exist.

**2. Why must the garbage collector not delete chunks that are unreferenced right now?**
They may belong to an upload in progress whose commit has not happened yet. Only chunks unreferenced for a long grace period are safe to remove.

## 7
### List the ways a device can fall behind

This step is short on new machinery and long on payoff. Make a list of every way a device can end up not matching the server:

- The phone was in a lift for 40 seconds
- The laptop was asleep overnight
- The desktop in the office was off for a month over a sabbatical
- A notification was lost
- A notification server crashed and dropped its held connections
- The app crashed halfway through applying a batch of changes
- A deploy of the metadata service caused five minutes of errors
- It is a brand new laptop with nothing on it

A naive design has code for several of these. **This design has code for none of them.** Every item on the list is handled by one loop.

### The loop

```python
def sync_forever():
    while True:
        cursor = local.get_cursor()
        page = api.list_changes(after=cursor, limit=500)

        for entry in page.entries:
            apply(entry)                  # idempotent
            local.set_cursor(entry.id)

        if not page.has_more:
            api.wait_for_change(after=local.get_cursor())
```

In words: **ask for what happened after my cursor, apply it, move the cursor. When there is nothing more, wait for the doorbell.** That is the entire sync engine for incoming changes.

### Run the list through it

| Situation | Cursor | What the same loop does |
|---|---:|---|
| 40 seconds in a lift | 4404 | Gets 1 entry |
| Asleep overnight | 4380 | Gets 25 entries |
| Off for a month | 1220 | Gets 3,185 entries, **in pages of 500** |
| Notification was lost | 4404 | The wait times out after 60 s, asks again, gets the entry |
| **Crashed while applying** | 4402 | Restarts and **asks again from 4402** |
| Service was erroring | 4405 | Retries with backoff, then continues where it was |
| Brand new laptop | 0 | Loads a snapshot, then the entries after it |

No branch for any of them. **One log, and a number.**

### Why the crash case works

It deserves a closer look, because two small details make it safe.

**The cursor is advanced after the entry is applied**, and not before. If the app dies between applying 4403 and saving the cursor, it restarts at 4402 and **applies 4403 a second time.**

So **applying must be idempotent.** And it naturally is, if written as "make the state match":

- `put /uni/thesis.docx version 14`: if the file already has those chunks, **do nothing**
- `delete /notes/old.txt`: if it is already gone, **do nothing**
- `move /photos → /pics`: if it is already at `/pics`, **do nothing**

*At-least-once application, idempotent operations.* It is the same combination as in the queues lesson, and in the chat lesson, where the identical loop was "give me everything after 4,812". **Recognising that file sync and chat sync are the same problem is worth saying out loud in an interview.**

### Catching up efficiently

One refinement for the sabbatical desktop. Among its 3,185 entries, **the thesis was saved 600 times.** Applying each in turn would download 600 intermediate versions of a file, to arrive at the last one.

So before touching the filesystem, **collapse the batch**: for each file, only its final state matters. Six hundred puts become one download.

```python
def collapse(entries):
    latest = {}
    for e in entries:               # in journal order
        latest[e.file_id] = e       # later entries win
    return sorted(latest.values(), key=lambda e: e.id)
```

### When the log no longer goes back far enough

Journals are compacted eventually. A device whose cursor is older than the oldest retained entry cannot be caught up incrementally, so the server answers **"reset"**, and the client does a full comparison: fetch a snapshot of the current state and reconcile it against the local files.

This path needs more care than any other, because **"a file is here locally and not in the snapshot" could mean it was deleted long ago, or that it is new work created offline.** A safe client errs towards keeping and uploading it. That ambiguity is exactly what the journal normally saves us from.

### Outgoing changes have the same shape

The other direction is symmetric. Local changes go into **a local journal on the device**, and an uploader drains it: upload chunks, commit, mark the entry done. Offline for a week means the local journal grows for a week and drains on reconnection. A commit that succeeded on the server, where the reply was lost, is retried with the same operation id and recognised.

### Reading the diagram

No new boxes: the arrow `list_changes(cursor)` from the phone is the star. Pick any failure from the list at the top, inflict it on the diagram and describe the recovery. If your description ever needs a special case, look again.

### What an interviewer will push on

*"A device has been offline for three weeks. How does it sync?"* Exactly as it does after three seconds: it requests journal entries after its cursor, in pages, collapses them per file and applies them idempotently, advancing the cursor as it goes. Mention the reset path for a cursor older than the retained journal.

> **New words**
> - **Idempotent apply:** applying the same change more than once has the same effect as applying it once.
> - **Compaction:** discarding old journal entries after capturing their combined effect in a snapshot.

### Check yourself

**1. Why is the cursor advanced after applying a change and not before?**
If the client crashed after advancing and before applying, the change would be skipped for ever. Advancing afterwards means a crash causes a harmless re-application.

**2. A device catches up on 2,000 journal entries, 900 of which are saves of the same file. How many times should it download that file?**
Once, for its final version.

## 8
### The worst day

The last step is different from the others. It is about the property of this system that should slightly frighten whoever builds it:

> **A sync system is a machine for making the same change on all of a person's devices, quickly and reliably. That includes mistakes.**

### How it happens

Version 8.4 of our desktop client ships on a Tuesday. It contains a small bug: **if the laptop wakes up before an external drive has mounted, the sync folder appears to be empty.**

Follow a photographer's morning.

- **08:12:00** Her laptop wakes. Her sync folder lives on an external drive, which takes four seconds to mount
- **08:12:01** The client scans the folder. **It contains nothing.** The client's local database says it should contain 212,000 files
- **08:12:01** The client reasons, correctly according to its code: *the user has deleted 212,000 files*
- **08:12:09** It commits 212,000 deletions. **The server accepts them.** They are valid requests from an authenticated device
- **08:12:10** The notification service rings her other devices
- **08:12:14** **Her studio desktop deletes fifteen years of wedding photographs.** So does her phone. So does her assistant's laptop, through the shared folder

Every component worked exactly as designed. Durability, fast notification and reliable catch-up **delivered the disaster to all of her machines in fourteen seconds.**

Note also what did not help: **replication.** Three copies of the data in three data centres all faithfully hold the deletion.

### Safety net 1: deletion is not erasure

The most important protection was nearly built already. A delete is **a journal entry.** The previous versions are **lists of chunk hashes, and the chunks still exist.** So provided we do not garbage collect them for a good while:

- A deleted file goes to **trash, recoverable for 30 days or more**
- Every file keeps **version history**
- And the powerful one: **"restore this folder to how it was at 08:11 today."** It is a replay of the journal up to a point

For her, the recovery is one support action. **Without this, the company's next step is a public apology and then closure.**

The design rule: **no single operation from a client may destroy data irrecoverably.**

### Safety net 2: notice the implausible

A person does not delete 212,000 files in eight seconds at 8 am. So check, on both sides.

**On the client, before committing:**

```python
def check_deletions(deletes, total_files):
    if len(deletes) > 1_000 or len(deletes) > 0.25 * total_files:
        pause_sync()
        ask_user(
            f"{len(deletes):,} files appear to have been deleted "
            f"from this computer. Delete them everywhere?"
        )
        return False
    return True
```

That dialog would have stopped the whole incident. **The client should also refuse to interpret a missing root folder as deletions at all**: check that the drive is mounted and that a marker file written by us is present.

**On the server**, apply the same idea independently: a device that commits an abnormal volume of deletions has its commits held and the user notified. Server-side checks matter because **they protect against bugs in clients we have already shipped.**

### Safety net 3: ship clients slowly

The callout: **treat client releases with the same care as a database migration.** It is worth seeing why the comparison is apt.

A bug in a web backend is fixed by rolling back, in minutes, everywhere. A bug in a desktop client **is installed on millions of computers we do not control**, some of which will not update for months, and **it acts on data.** So:

| Stage | Who gets 8.4 | For |
|---|---|---|
| 1 | Employees | A week |
| 2 | **0.1%** of users | A week |
| 3 | 1%, then 10% | A week each |
| 4 | Everyone | |

With automated halting on the metrics that matter, above all **deletions per active device.** A bug like this one shows up as a spike in that graph in stage 1.

And two levers that must exist **before** they are needed: a **remote kill switch** that tells clients of a given version to stop syncing, and a **minimum supported version** that the server can enforce.

### Safety net 4: independent backups

Version history lives in the same system as the data, so a bug in the server, or in the garbage collector, could damage both. **Keep backups of metadata that are separate, immutable and regularly restored in tests**, and make the garbage collector itself cautious: rate limited, with a delay between marking chunks and deleting them, and with an alarm if it suddenly wants to delete far more than usual. **The garbage collector is the only component with the power to make a mistake permanent.**

### A ransomware variant

One more scenario the same nets catch, and it makes a good closing remark. Malware encrypts every file on a laptop. **To the sync client, that is 50,000 ordinary edits**, and it would dutifully sync the encrypted versions everywhere. Anomaly detection pauses it, and version history rolls it back.

### The whole answer, in one minute

> "Files are split into chunks named by their hash and stored in object storage, so only changed chunks move. A metadata service keeps an append-only journal per namespace. A client uploads chunks first and then commits a new version atomically, stating the version it was based on, so a stale commit becomes a conflicted copy. Devices long-poll for a hint and then fetch everything after their cursor, which handles offline for a second or a month. Because sync propagates mistakes, deletes are recoverable, mass deletions are held for confirmation and client releases roll out in stages."

### Reading the diagram

The complete system. Trace the photographer's morning through it at full speed, arrow by arrow, and notice how well it works. Then place the four safety nets on the diagram: **which box or arrow does each one belong to?**

### What an interviewer will push on

*"What's the worst thing that can go wrong with this system?"* A client bug or malware that deletes or corrupts files, which sync then propagates to every device. Version history with delayed garbage collection, detection of mass deletions on client and server, staged client rollout with a kill switch and independent backups.

> **New words**
> - **Point-in-time restore:** returning data to its state at a chosen moment.
> - **Staged rollout:** releasing to progressively larger groups of users, with checks between stages.
> - **Kill switch:** a remote control that disables a feature or version immediately.

### Check yourself

**1. Data is replicated to three regions. Does that protect a user whose client bug deleted all their files?**
No. The deletion is replicated too. Protection comes from version history, trash and backups.

**2. Why add a mass-deletion check on the server if the client already has one?**
The bug may be in the client, including versions already installed on users' machines. A server-side check does not depend on the client behaving.

**3. Which background job in this design most deserves rate limits and alarms, and why?**
The garbage collector. It is the component that permanently deletes chunks, so a bug in it can destroy the data that all the other safety nets rely on.
