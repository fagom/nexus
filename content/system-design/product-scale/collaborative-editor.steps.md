## 1
### Two cursors

Ana is in Bengaluru and Bo is in Berlin. They have the same document open, and they are both typing in it.

```
┌──────────────────────────────────┐
│ Launch plan                      │
│                                  │
│ We ship on Friday.|Ana           │
│ Marketing emails go out|Bo at 9. │
└──────────────────────────────────┘
```

You have used this in Google Docs without thinking about it. **This lesson is about why it is hard**, and it is one of the more intellectually satisfying problems in system design.

### The two requirements

Everything follows from two things that must both be true, and they pull against each other.

**1. Typing must feel instant.** When Ana presses `F`, the letter appears **now.** A round trip from Bengaluru to a server and back might be 150 ms, and an editor in which every keystroke lags by 150 ms is unusable. **So her letter must appear on her screen before any server has been asked.**

**2. Both screens must end up the same.** When they both stop typing, Ana and Bo must be looking at **exactly the same document, character for character.** This property is called **convergence.**

Now put them together. If each person's edits are applied locally first, **then for a moment their two documents are different**, and they were edited independently while different. **Somehow they have to be brought back to one.**

### Why the easy answers fail

It is worth trying them, because an interviewer may suggest each.

**"Save the whole document and let the last save win."** Ana fixes the title. Bo adds a paragraph. Bo's copy, which has the old title, saves second. **Ana's fix is gone**, silently. This is the lost update problem, and with autosave it would happen all day.

**"Lock the document while someone is editing."** Correct, and it is no longer collaborative. Bo sees *Ana is editing* and waits.

**"Lock the paragraph."** Better. But they will want the same paragraph, acquiring a lock is a round trip before the first keystroke and a lock held by someone whose laptop lid closed has to be broken.

**"Merge like git does."** Git merges occasionally, and stops to ask a human when there is a conflict. **This would have to merge several times a second, and can never stop to ask.**

### Send operations, not documents

The first real step is a change in what travels. Ana does not send her document. **She sends what she did.**

```json
{ "op": "insert", "at": 18, "text": "F" }
{ "op": "delete", "at": 42, "length": 1 }
```

An **operation** is a few dozen bytes, whether the document is one line or a hundred pages. And operations from two people can, at least in principle, **both be applied**, where two whole documents could only compete.

So the flow is:

```
1. Ana presses F          → apply to her screen immediately
2.                        → send  insert(18, "F")  to the server
3. server                 → passes it on to Bo
4. Bo's editor            → applies it to his document
```

The hard part hides in step 4: **by the time Ana's operation reaches Bo, his document may no longer be the one she typed into.** That is the next step.

### Numbers

Modest, which is unusual for this track, and worth noticing:

```
editors in one document at once      usually 1–5, rarely 100
keystrokes per active editor         ~5 per second
documents open at once               millions
target: see a colleague's edit       under 200 ms
```

**No single document is heavy. There are a great many of them.** That shape will decide the architecture: it partitions beautifully by document.

### The problems, in order

| Problem | Step |
|---|---|
| Operations refer to positions, and positions move | 2 |
| Somebody must decide the order of operations | 3 |
| Nothing typed may be lost | 4 |
| How concurrent operations are actually merged | 5 |
| There must never be two deciders | 6 |
| The decider crashes | 7 |
| Seeing each other's cursors | 8 |

### Reading the diagram

Three boxes: **Ana**, **Bo** and a **gateway** marked *route by doc.* Each holds a persistent connection, typically a WebSocket, since traffic flows both ways all the time. Press a key as Ana and trace it to Bo. **Then ask what happens if Bo pressed a key at the same instant.**

### What an interviewer will push on

*"Design Google Docs."* State the two requirements, local edits apply instantly and all replicas converge, and show why last-write-wins and locking fail one of them. Then propose sending operations over WebSockets to a server that owns each document, and flag that merging concurrent operations is the core problem.

> **New words**
> - **Operation:** a description of a single edit, such as inserting text at a position.
> - **Convergence:** the property that all copies of a document become identical once they have received the same edits.

### Check yourself

**1. Why apply a user's keystroke locally before sending it to the server?**
A network round trip before each character appeared would make typing feel laggy. Local application keeps it instant.

**2. What goes wrong if two editors autosave the whole document and the last save wins?**
The later save overwrites the other person's changes, which are lost without any warning.

## 2
### The letter that moved

This step is a single example. **Work through it slowly, with a pencil if you have one**, because once it is clear, the rest of the lesson is straightforward.

### The setup

The document contains three letters. Positions are counted from 0.

```
 C   A   T
 0   1   2
```

Ana and Bo both see `CAT`. At the same moment, before either has heard from the other:

- **Ana** inserts `S` at the very front. She wants **SCAT.** Her operation: `insert(0, "S")`
- **Bo** deletes the `T` at the end. He wants **CA.** His operation: `delete(2)`

Both intentions are perfectly clear. If a sensible human were asked to do both, **the answer would be `SCA`**: an S added at the front and the T gone.

### Ana's screen

She applies her own operation first, instantly.

```
 S   C   A   T
 0   1   2   3
```

Then Bo's operation arrives: **`delete(2)`.** She applies it. **What is at position 2?**

```
 S   C   A   T
 0   1   2   3
         ▲
         └── delete(2)

result:  S C T
```

**It deleted the A.** Her document says `SCT`.

### Bo's screen

He applied his own operation first:

```
 C   A
 0   1
```

Then Ana's arrives: `insert(0, "S")`.

```
result:  S C A
```

His document says `SCA`.

### Look at where we are

```
   Ana sees   S C T
   Bo sees    S C A
```

**Two people, one document, two different texts.** Nothing crashed. No message was lost. Every operation was delivered and applied. And the documents have **diverged, permanently**: every edit from now on will be made against different text, and the damage will compound.

It is worse than a lost edit. Ana's screen shows a letter deleted **that nobody asked to delete.**

### Say precisely what went wrong

Bo's operation was `delete(2)`. What he **meant** was *delete the T.*

**When he wrote it, those were the same thing.** By the time it reached Ana, she had inserted a character before it, **the T had moved to position 3 and position 2 was the A.**

> **A position is only meaningful relative to a particular version of the document.** An operation created against one version and applied to another may hit the wrong place.

That is the whole problem of collaborative editing. Everything else is machinery for dealing with this sentence.

### There are two ways out

And it is nice that they follow directly from that sentence. If the trouble is that positions shift, you can either:

**1. Adjust the position.** When Bo's `delete(2)` arrives at Ana's, notice that she has inserted one character before position 2 since he wrote it, and **shift it to `delete(3)`.** Try it: deleting position 3 of `SCAT` removes the T and gives `SCA`. **Correct.** This is **operational transformation.**

**2. Stop using positions.** Give every character a permanent name of its own. Bo's operation becomes *"delete the character named `bo-7`"*, which is the T **wherever it has moved to.** This is the idea behind **CRDTs.**

Step 5 goes into both. It is enough for now to see that there are exactly these two moves.

### Could we just apply everything in the same order?

A natural suggestion: have both screens apply Ana's operation first and Bo's second. **Then they would at least agree.**

They would agree, on `SCT`. **Both would have the A deleted.** Same order gives convergence and still gets the meaning wrong. So two things are needed: **an agreed order, and adjustment of operations that were written concurrently.** The agreed order is the next step.

### Reading the diagram

The same three boxes. Write `insert(0, S)` on Ana's arrow and `delete(2)` on Bo's, **let them cross in the middle** and write down what each screen says afterwards. If you can reproduce `SCT` and `SCA` without looking, you have the step.

### What an interviewer will push on

*"Why can't the server just relay each user's edits to the other?"* Because edits are expressed as positions against a version of the document. Walk the CAT example: a concurrent insert shifts the text, so a relayed delete removes the wrong character and the two clients diverge. You either transform positions or give characters stable identities.

> **New words**
> - **Concurrent operations:** edits made by different clients without either having seen the other's.
> - **Divergence:** a state in which copies of a document differ and will not become equal by themselves.

### Check yourself

**1. The text is `DOG`. Ana inserts `A` at 0, and Bo concurrently deletes position 0, meaning the D. If Bo's operation is applied unchanged after Ana's, what does Ana see?**
`DOG`. The delete removed Ana's new A in place of the D.

**2. In that case, what should Bo's operation be adjusted to?**
Delete position 1, since Ana's insert moved the D one place to the right.

## 3
### Somebody has to decide

From the last step: operations must be applied in **an agreed order**, with later ones adjusted for earlier ones. With two people, that raises the question of **who says which was first.**

### Ask the clients?

Ana's clock says she typed at 10:42:07.114. Bo's says 10:42:07.109. **Their clocks disagree by more than that**, as you saw in the globally consistent SQL lesson, and Bo could set his to 1997. Timestamps from clients cannot order anything.

Clients can agree among themselves with clever protocols, and peer-to-peer editors do. It is considerably harder, and **we have a server available.**

### Let one process decide

The simple and very effective answer: **for each document, exactly one server process is in charge.** Every editor of that document connects to it, and **the order in which operations reach it is the order.**

No clocks and no negotiation. If Bo's operation arrives at that process 3 ms before Ana's, **Bo's is first, by definition.**

This process is usually called the document's **session server.**

### Version numbers

The session server keeps a counter. Each operation it accepts becomes the next **version.** And each client, when it sends an operation, **says which version of the document it was looking at when it wrote it.**

That last part is the key, because it tells the server exactly what the client had not yet seen.

```
Ana → server    { base: 41, op: insert(0, "S") }
Bo  → server    { base: 41, op: delete(2)      }
```

Both say `base: 41`. **So both were written against the same text, and neither knew about the other.**

### Run CAT through it

```
document at version 41:   C A T

1. Ana's op arrives first.  base 41, current 41. nothing to adjust
   apply insert(0, "S")                        → S C A T    version 42
   tell everyone: #42 insert(0, "S")

2. Bo's op arrives.         base 41, current 42
   "he hasn't seen #42."  #42 inserted 1 char at 0, before his position
   delete(2)  becomes  delete(3)
   apply delete(3)                             → S C A      version 43
   tell everyone: #43 delete(3)

everybody:  S C A  ✓
```

**The right answer, on both screens.** The server noticed that Bo's base was old, looked at what had happened since and adjusted his operation before applying it.

### In code

The session server's core is strikingly small:

```python
class Session:
    def __init__(self):
        self.text = ""
        self.history = []                        # operations, in order

    def receive(self, base: int, op):
        for earlier in self.history[base:]:      # what the client missed
            op = transform(op, against=earlier)
        self.text = op.apply(self.text)
        self.history.append(op)
        version = len(self.history)
        broadcast(version, op)
        return version
```

`transform` is the function that shifts positions. Everything else is bookkeeping.

(The client has a matching job: when operation 42 arrives from the server while the client has local edits that are not yet acknowledged, it adjusts between them in the same way.)

### "One server per document? Does that scale?"

This is the objection to expect, and the numbers from step 1 answer it. **A document with five people typing produces perhaps 25 small operations a second.** One process can own tens of thousands of such documents.

The system scales by **having many session servers, and dividing the documents among them.**

```
doc:launch-plan    ──▶  session server 14
doc:q3-budget      ──▶  session server 3
doc:wedding-list   ──▶  session server 14
doc:thesis         ──▶  session server 27
```

This is why the gateway is labelled **route by doc.** A connection arrives saying which document it wants, and the gateway looks up which server owns it and connects them.

**Documents never need to coordinate with each other**, since no operation spans two. It is a perfectly partitionable workload, and "one writer per partition" is a pattern you have seen in the distributed log and in the stock of a ticketing system.

The limit is a single document with hundreds of simultaneous editors. Those exist, and products handle them by capping active editors and making everyone else a viewer.

### Reading the diagram

A new box: **session server, owns doc**, behind the gateway, with the change marked **+ session server per document.** Send `insert(0, S)` and `delete(2)` from the two clients, both marked `base: 41`. **Write down what the session server does to the second one, and what it broadcasts.**

### What an interviewer will push on

*"Where are concurrent edits ordered and merged?"* In a session process that owns the document. All editors connect to it, it assigns each operation the next version and transforms incoming operations against anything the client hadn't seen, based on the version the client sends. It scales by partitioning documents across servers.

> **New words**
> - **Session server:** the process that currently owns a document and orders all edits to it.
> - **Base version:** the version of the document that a client had when it created an operation.

### Check yourself

**1. The server is at version 90 and receives an operation with base 87. How many operations must it be transformed against?**
Three: the ones that became versions 88, 89 and 90.

**2. Why is it feasible to have a single process order all edits to a document?**
A document produces very few operations per second. The system scales by giving different documents to different processes.

## 4
### "I typed it. It was there."

Ana spends an hour writing her section of the launch plan. **At 4:10 pm the session server's machine loses power.**

Where was her hour of work? If the answer is "in the memory of that process", **it is gone.** And there are few things a product can do that people forgive less.

### When is an edit safe?

Follow one operation and ask at each point: if everything crashed now, would it survive?

```
1. Ana types                      on her screen only        ✗
2. it is sent to the server       in flight                 ✗
3. the server applies it          in the server's memory    ✗
4. the server writes it to disk   DURABLE                   ✓
5. the server acknowledges        Ana's editor knows        ✓
```

So there is one rule, and it is the callout of this step in the diagram's terms: **the operation is written to a durable log before it is acknowledged.** The acknowledgement is a promise, and it must not be made before it is true.

### The operation log

It is an append-only table, one row per operation:

```
doc           version   author   operation
launch-plan   41882     ana      insert(1204, "We ship on Friday.")
launch-plan   41883     bo       delete(88, 4)
launch-plan   41884     bo       insert(88, "Thursday")
launch-plan   41885     ana      insert(1222, " Probably.")
```

```python
async def receive(self, base, op, client):
    op = self.rebase(op, base)
    version = self.version + 1
    await log.append(self.doc_id, version, client.user, op)   # 1. durable
    self.apply(op, version)                                   # 2. then apply
    await client.ack(version)                                 # 3. then promise
    broadcast(version, op)
```

A few milliseconds are added by the write. **Ana does not feel them**, because her letter was on her screen long before. Only the acknowledgement waits. Under load, several operations can be written in one batch.

### What the editor shows

This gives the client an honest status to display, and you have seen it:

```
"Saving…"   there are operations not yet acknowledged
"Saved"     everything I typed has been acknowledged
"Offline"   I can't reach the server. changes are kept here
```

And the client keeps unacknowledged operations **until they are acknowledged**, resending them after a disconnection. Close the tab while it says *Saving…* and the browser warns you.

### The log is the document

Notice something pleasant: **the current text is not the primary thing stored. It can be computed.** Start with an empty document, apply operation 1, then 2, up to 41,885, and you have the launch plan.

That gives several features for almost nothing:

- **Version history**: the document as it was on Tuesday is *apply operations up to Tuesday*
- **Who wrote what**: every operation has an author
- **Undo across a crash**
- **Debugging**: a user's "my text got scrambled" can be replayed exactly

### Snapshots

And it creates one problem. The launch plan is eight months old and has **40,000 operations.** Opening it by replaying all of them would take seconds, **and it gets slower every day.**

So save the full text **occasionally**, together with the version it corresponds to. That is a **snapshot.**

```
operations   1 ─────────────── 41,500 ──────────── 41,885
                                  ▲                   ▲
                              snapshot              now
                              (full text)

open the document:  load snapshot 41,500,
                    apply 385 operations.   ~20 ms
```

```python
async def load(doc_id):
    snap = await snapshots.latest(doc_id)
    text, version = (snap.text, snap.version) if snap else ("", 0)
    for row in await log.read(doc_id, after=version):
        text = row.op.apply(text)
        version = row.version
    return text, version
```

A background job writes a new snapshot every few hundred operations. **Loading is now bounded by the snapshot interval, however old the document is.**

It is the same pairing as a database's write-ahead log and its checkpoints, and as the order book's event log in the exchange lesson: **a log for durability and history, and a snapshot for fast recovery.**

### How long to keep operations

Old operations can eventually be compacted: keep every keystroke for a month, and then only snapshots at intervals, for version history. It is a storage decision. **One caution**: text that a user deleted is still in the log. If somebody pastes a password into a document and deletes it, "deleted" must eventually mean deleted, which history features and privacy obligations have to take into account.

### Reading the diagram

Two new boxes: **operation log**, with an arrow labelled *append*, and **snapshots.** Press a key as Ana and number the arrows in order, including **the acknowledgement going back to her.** Then cut the power between each pair of numbers and say whether her letter survives.

### What an interviewer will push on

*"How do you make sure no edits are lost?"* Append each operation to a durable per-document log with its version before acknowledging it, and have clients resend anything unacknowledged. Take periodic snapshots so loading a document is a snapshot plus a short replay. Version history falls out of the log.

> **New words**
> - **Operation log:** a durable, ordered record of every edit to a document.
> - **Snapshot:** a saved copy of the full document at a particular version.

### Check yourself

**1. A document's latest snapshot is at version 9,000 and its log ends at 9,240. How is it opened?**
Load the snapshot and apply operations 9,001 to 9,240.

**2. Why must the operation be written to the log before the client is told "saved"?**
If the server acknowledged first and then crashed before writing, the user would have been told their work was safe when it was lost.

## 5
### How the merging is actually done

Step 2 found two ways out of the moving-positions problem: **adjust the positions, or stop using them.** Here is each, properly. Then a third, which is the right answer for a surprising number of products.

### Approach 1: operational transformation

**OT** keeps positions, and fixes them up. The heart of it is a function: *given my operation, and another one that was applied first, what should mine become?*

For plain text there are only a few cases:

```python
def transform(op, against):
    if against.kind == "insert":
        if against.at <= op.at:
            return op.shift(+len(against.text))   # it pushed me right

    elif against.kind == "delete":
        if against.at + against.length <= op.at:
            return op.shift(-against.length)      # it pulled me left
        if against.at <= op.at:
            return op.clamp(to=against.at)        # my spot was deleted

    return op                                     # it was after me
```

Read the cases in English:

- **Someone inserted before me**: my target moved right, so add
- **Someone deleted before me**: my target moved left, so subtract
- **Someone deleted the spot I was aiming at**: move to where the hole is
- **It happened after me**: it doesn't affect me

Check it on CAT: `delete(2)` against `insert(0, "S")`. The insert is before position 2, so shift right by one: **`delete(3)`.**

One more case needs a decision: **two people insert at the same position at the same time.** Whose text goes first? Either, as long as **the rule is the same everywhere**, such as *the lower user id first.*

This is what Google Docs uses. **It is compact and proven.** Its reputation for difficulty comes from richer operations: with formatting, tables and lists, the number of pairs of operation types to get right grows quickly, and published algorithms have had subtle bugs. **A central server ordering everything makes it much more tractable.**

### Approach 2: CRDTs

A **conflict-free replicated data type** removes positions altogether. **Every character gets a unique, permanent id when it is typed**, and an insertion says which character it goes after.

```
CAT, as stored

  id     char   after
  ana-1   C     start
  ana-2   A     ana-1
  ana-3   T     ana-2
```

Now the same two edits:

```
Ana:  insert  { id: ana-4, char: S, after: start }
Bo:   delete  { id: ana-3 }                          "the T, whoever moves it"
```

**Apply them in either order:**

```
Ana's first:  S C A T  → delete ana-3 →  S C A  ✓
Bo's first:   C A      → insert ana-4 →  S C A  ✓
```

Same result, **with no adjusting of anything and no server deciding an order.** Operations that give the same result in either order are said to **commute**, and that is the whole trick.

Deleted characters are kept as invisible **tombstones**, because a later insertion might say *"after `ana-3`"* and needs `ana-3` to still exist as an anchor.

This is what Yjs and Automerge do. **It is the natural choice when clients may be offline for hours, or sync with each other directly.** The costs are metadata on every character, tombstones that accumulate and some care over how concurrently typed words interleave.

### Approach 3: do you even have text?

Now a different product. In **Figma**, Ana and Bo are editing a poster. Ana makes a rectangle red. Bo, at the same moment, makes it blue.

There are no positions here. There is an object with properties. **And the sensible merge is simply that the last value the server receives wins, per property.**

```
rect_7.fill    ← "red"     Ana, arrives first
rect_7.fill    ← "blue"    Bo,  arrives second     result: blue
rect_7.width   ← 240       Ana                     unaffected by any of it
```

Ana changing the colour and Bo changing the width do not conflict at all. **No transformation and no character ids.** Figma has written about choosing essentially this design, because it is far simpler and matches what their users expect.

### Choose by what the document is made of

That is the callout, and it is the line to lead with in an interview.

| The document is | Natural fit | Because |
|---|---|---|
| **Text, always online**, with a server | **OT** | Compact, and the server provides the order |
| **Text, offline-first** or peer to peer | **CRDT** | No server is needed to merge |
| **Objects with properties**: designs, boards, spreadsheets' cells | **Last write wins per property**, on the server | Conflicts are rare and the simple rule is what people expect |

*"Before choosing between OT and CRDTs I'd want to know whether this is text or objects, and whether offline editing is required"* is a much stronger opening than either acronym.

### What no algorithm does

A last point that shows perspective. These guarantee that both screens **agree.** They do not guarantee that the result **makes sense.** If Ana rewrites "we ship Friday" as "we ship Monday" while Bo rewrites it as "we do not ship Friday", a perfect merge can produce **"we do not ship Monday".** Converged, and said by neither of them. **That is why seeing each other's cursors matters**, which is step 8.

### Reading the diagram

The boxes are the same, because this step is about what happens inside the **session server.** With OT, it transforms before it appends. Now imagine the product uses a CRDT: **which of the server's jobs disappears, and which remain?** (Ordering for merging goes. Durability, access control and relaying stay.)

### What an interviewer will push on

*"OT or CRDT?"* Explain both in a sentence, transform positions against concurrent operations versus give every element a stable id so operations commute, then decide by requirements: OT fits server-mediated text editing, CRDTs fit offline and peer-to-peer and for object editors a per-property last-write-wins on the server is often enough.

> **New words**
> - **Operational transformation (OT):** adjusting an operation's positions to account for concurrent operations applied before it.
> - **CRDT:** conflict-free replicated data type. A structure whose concurrent updates produce the same result in any order.
> - **Commutative:** giving the same result regardless of the order of application.

### Check yourself

**1. Using OT, `insert(10, "x")` is transformed against an earlier `insert(3, "abc")`. What does it become?**
`insert(13, "x")`, shifted right by the three inserted characters.

**2. Why does a CRDT keep deleted characters as tombstones?**
Other operations may refer to them, for example as the character to insert after. Removing them would leave those operations with nothing to attach to.

## 6
### Two deciders

Everything since step 3 rests on one sentence: **exactly one process orders the operations for a document.** This step is about the day when that sentence is false.

### How it becomes false

Session server 14 owns the launch plan. Then:

```
16:20:00   server 14 freezes. a long garbage collection pause
16:20:12   it has answered no health checks for 12 s. declared dead
16:20:13   the launch plan is assigned to server 27
16:20:14   Bo reconnects, to 27. he types. 27 appends version 41,886

16:20:31   server 14 WAKES UP. it has no idea it was asleep
           Ana is still connected to it
           her buffered keystroke arrives. 14 appends... version 41,886
```

**Two operations now claim to be version 41,886.** Ana and Bo are each being served by a process that believes it owns the document. Each orders edits, applies them and acknowledges them.

The document has **split in two.** Ana's next hour goes into one history and Bo's into the other, both editors say *Saved* and there is no correct way to combine them afterwards. **Of all the failures in this design, this is the worst**, because it is silent.

### A lease

The first half of the answer: ownership is explicit and time-limited. Server 14 holds a **lease** on the document, in a consistent store such as etcd, and must keep renewing it.

```
launch-plan   owner: server-14   epoch: 6   expires: 16:20:10
```

If 14 stops renewing, the lease expires, and only then can 27 take over. **When it does, the epoch goes up by one.**

```
launch-plan   owner: server-27   epoch: 7   expires: 16:20:23
```

### The lease is not enough

But look at the timeline again. **Server 14 was frozen.** It did not notice its lease expiring, because it was not running. When it wakes, its last memory is that it holds the lease, and it has a keystroke to write.

You can tell it to check the lease before writing. **It can freeze again between the check and the write.** This is exactly the problem from the locks and leases lesson, and it has exactly that answer.

### Fence the log

The second half: **every append carries the epoch, and the log refuses anything from an older one.**

```python
async def append(doc, version, epoch, op):
    rows = await db.execute("""
        INSERT INTO ops (doc, version, op)
        SELECT %(doc)s, %(version)s, %(op)s
        FROM   documents
        WHERE  id = %(doc)s
        AND    epoch = %(epoch)s
    """, ...)
    if rows == 0:
        raise Fenced(f"{doc}: epoch {epoch} is no longer current")
```

Replay 16:20:31. Server 14 wakes and tries to append **with epoch 6.** The document's row says epoch 7. **Zero rows. The write is refused.**

```
16:20:31   server 14:  append, epoch 6
           log:        current epoch is 7.  REFUSED
           server 14:  "I have been replaced."
                       → stop serving the document
                       → disconnect its clients
```

Ana's editor is disconnected, **reconnects through the gateway, reaches server 27 and resends her unacknowledged keystroke there.** It is transformed against Bo's edit and becomes version 41,887. **One history. Nothing lost.**

### A second safety net

There is another constraint that costs nothing and would have caught this too: **make `(doc, version)` the primary key of the log.** Two rows claiming to be version 41,886 of the same document cannot both be inserted.

It is worth having both. The epoch expresses the intent directly, *only the current owner may write*, and also stops a stale owner that happens to write an unused version number.

### Who provides what

It is the same division as before, and saying it in these terms is efficient:

| Mechanism | Gives | Without it |
|---|---|---|
| **The lease** | **Liveness**: a dead owner is replaced | A crashed server leaves the document uneditable |
| **The epoch check at the log** | **Safety**: a replaced owner cannot write | A paused server splits the document |

### Don't acknowledge what was refused

One consequence for the code, which is easy to get wrong. **The acknowledgement to Ana must come after the fenced append succeeds.** A version that acknowledged first and wrote asynchronously would have told her *Saved* for a keystroke that the log then refused. The ordering from step 4, write and then acknowledge, is what makes the fencing visible to the client in time.

### Reading the diagram

A new box: **ownership lease**, with an arrow to the session server. Freeze the session server for thirty seconds and narrate. **At the moment it wakes and tries to write, point to the box that stops it.** It is not the lease box. It is the operation log.

### What an interviewer will push on

*"What if the session server pauses, another takes over and then the first comes back?"* Two processes would order edits and the document would split. Ownership is a lease with an epoch incremented on each handover, and every append to the operation log is conditional on the current epoch, so the old owner's writes are rejected and its clients reconnect to the new one.

> **New words**
> - **Split brain:** a failure in which two processes both act as the single owner of the same data.
> - **Epoch:** a number incremented on each change of owner, checked on writes to reject a previous owner.

### Check yourself

**1. A document's epoch is 12 and an append arrives marked epoch 11. What happens?**
It is rejected. It comes from a previous owner.

**2. Why is a lease alone insufficient to prevent two session servers from writing?**
A paused server doesn't notice its lease expiring and may write after another has taken over. The storage has to check the epoch at the time of the write.

## 7
### 4:10 pm, again

Now the power cut from step 4, with all the pieces in place. **Session server 14 loses power while Ana and Bo are both typing.** Walk through the next fifteen seconds. It is a satisfying step, because nothing new is needed.

### The state at the moment of the crash

```
operation log      … 41,883   41,884   41,885        ◀── durable
snapshot           at 41,500                         ◀── durable

in server 14's memory      gone
Ana's editor               2 operations sent, NOT acknowledged
Bo's editor                all acknowledged
```

One of Ana's two unacknowledged operations had been written to the log as 41,885, **but the server died before telling her.** The other never arrived. She cannot tell these two cases apart. Keep that in mind.

### The recovery

**1. The failure is noticed.** Both editors' connections drop. They show *Reconnecting…* **and Ana and Bo can keep typing**, since edits are applied locally and queued.

**2. Ownership moves.** After the lease expires, a few seconds, **a standby server takes the lease and the epoch goes from 6 to 7.** From this instant, anything server 14 might still try to write is refused.

**3. The new owner loads the document.** Snapshot, then the tail of the log:

```python
text, version = snapshot.text, snapshot.version       # 41,500
for row in log.read(doc, after=version):              # 385 operations
    text = row.op.apply(text)
    version = row.version
# text is exactly the launch plan at version 41,885
```

Twenty milliseconds, and it has **precisely the state that had been promised to anyone.**

**4. Clients reconnect.** Each says where it had got to and hands over what it is still holding:

```json
{ "doc": "launch-plan", "last_seen": 41883,
  "pending": [ {"id": "ana-9921", "op": "..."},
               {"id": "ana-9922", "op": "..."} ] }
```

**5. The server catches them up.** It sends Ana operations 41,884 and 41,885, which she missed.

**6. Their pending operations are applied**, transformed against anything that happened in between, appended and acknowledged. Both editors show *Saved.*

Total: **perhaps five to fifteen seconds**, most of it waiting for the lease to expire. No text is lost.

### The detail that makes it correct

Go back to Ana's first pending operation, the one that **had** been written as 41,885 before the crash. She does not know that, so she resends it.

**Apply it naively and her sentence appears twice.**

So every operation carries **an id generated by the client**, stored with it in the log. On receiving one, the server checks:

```python
if op.id in self.applied_ids:
    return client.ack(self.applied_ids[op.id])   # already have it. just ack
```

Her first resent operation is recognised and simply acknowledged. Her second is new, and is applied. **It is the idempotency key, once more**, the same device as in payments and in click deduplication. And because the ids are in the log, the new owner rebuilds `applied_ids` while replaying it.

### What each piece contributed

It is worth seeing how every earlier decision pays off here, since this is how to present it:

| Without | The crash would have caused |
|---|---|
| Logging before acknowledging (step 4) | **Lost text** that users had been told was saved |
| Snapshots (step 4) | A recovery that takes minutes for an old document |
| Base versions (step 3) | No way to merge the pending edits correctly |
| The epoch (step 6) | **A split document**, if 14 came back |
| Client operation ids (this step) | **Duplicated sentences** |

### Planned restarts

The same path handles the much more common event: **a deploy.** A server that is about to be restarted does it politely: it stops accepting new documents, **finishes writing, releases its leases explicitly**, so nobody waits for an expiry, and tells its clients to reconnect. The interruption is under a second. Doing this a few servers at a time means a deploy is invisible.

### Many documents at once

Server 14 owned 20,000 documents, and all of them need new owners at once. Two things keep that from becoming a second incident: **they are spread over many servers**, and not moved to one standby, **and documents are loaded lazily**, when the first client reconnects. Most of the 20,000 had nobody typing in them at 4:10.

### Reading the diagram

Two new arrows and a box: **standby server**, with *failover* from the gateway and *replay* from the operation log. Cross out the session server and narrate the six numbered steps, pointing at the box or arrow for each. **If you can do it from the diagram alone, you can do it on a whiteboard.**

### What an interviewer will push on

*"The server owning a document crashes mid-session. Walk me through recovery."* A new server takes the lease with a higher epoch, loads the latest snapshot and replays the log tail, and clients reconnect with their last seen version and their unacknowledged operations. Operations carry client ids, so ones that had already been logged are acknowledged and not reapplied.

> **New words**
> - **Failover:** moving responsibility to another server after the current one fails.
> - **Lazy loading:** loading data only when it is first needed.

### Check yourself

**1. A client resends an operation that the old server logged but never acknowledged. What prevents the text from appearing twice?**
The operation carries a client-generated id, which is stored in the log. The new owner recognises it and acknowledges it without applying it again.

**2. Can users keep typing during the ten seconds of failover?**
Yes. Edits are applied locally and queued, then sent and merged when the connection to the new owner is established.

## 8
### Where is Bo?

One feature remains, and it is the one that makes the product feel alive:

```
┌──────────────────────────────────────┐
│ Launch plan             (A) (B) (M)  │   who is here
│                                      │
│ We ship on Friday.│Ana               │   Ana's cursor
│ Marketing emails go out at 9.        │
│ Support needs ▓▓▓▓▓▓▓▓▓ by Monday.   │   what Bo has selected
└──────────────────────────────────────┘
```

Avatars, coloured cursors and selections. This is called **presence.** And it is a good closing lesson, because **it looks like the rest of the system and should be built completely differently.**

### Compare it with an edit

Both are small messages from a client, relayed to the other clients. Now ask the questions that shaped the edit path:

| | **An edit** | **A cursor position** |
|---|---|---|
| Must it be delivered? | **Yes. Always** | No. Another will follow |
| Must it be stored? | **Yes. For ever** | **No. Never** |
| Does order matter? | **Critically** | Only the newest matters |
| Is an old one worth anything? | Yes | **No. It is wrong** |
| If the server crashes? | Must be recovered | **Who cares** |

Opposite answers, on every row. **So none of the machinery applies**: no log, no versions, no acknowledgements and no replay.

### Broadcast them

A presence message goes to the session server and straight out to the other clients, **from memory.**

```python
def on_presence(client, msg):
    presence[client.id] = msg                 # latest only, in memory
    for other in clients:
        if other is not client:
            other.send_presence(client.id, msg)
```

It is never written anywhere. When Bo's connection closes, his entry is deleted and the others are told that he left.

### Rate limit them

Bo drags his mouse across a paragraph to select it. **A mouse produces 120 or more events a second.** In a document with 20 people, sending each one on would be:

```
20 people × 120 events/s × 19 recipients  =  ~45,000 messages a second
```

for one document, to animate some highlights. **And nobody can perceive more than a handful of updates a second of somebody else's cursor.**

So throttle at the source to about ten a second, **always sending the most recent position**, and let the receiving editor animate smoothly between them.

```javascript
let latest = null
onSelectionChange((sel) => { latest = sel })

setInterval(() => {
  if (latest) { socket.send(presence(latest)); latest = null }
}, 100)
```

Notice the shape: intermediate values are **overwritten and never sent.** It is the drop-oldest policy from the live comments lesson.

### Cursors move when text moves

One subtlety connects presence back to step 2, and it is a nice thing to mention. Ana's cursor is at position 57. **Bo inserts a sentence above her.** If her cursor is drawn at 57, it is now in the middle of the wrong word.

A cursor is a position, **so it must be transformed against incoming edits exactly as an operation is.** (With a CRDT, it is anchored to a character's id, and moves by itself.)

### Who is here?

The avatars at the top are the same thing at a lower rate: the set of clients connected to this document's session server, with a heartbeat so that a laptop whose lid was closed disappears after half a minute.

And one product thought: **presence reveals information.** *Your manager is viewing your self-review right now* is not something everyone wants broadcast. It should respect the document's permissions, and anonymous viewers of a public document should stay anonymous.

### How do you change any of this safely?

The second callout ends the lesson with testing, and it is a very good answer to give. **A bug in merging does not throw an exception. It scrambles somebody's thesis, on one client, occasionally.** Unit tests on hand-written cases will not find it, because the bad cases are interleavings that nobody thought of.

Two techniques do:

**Replay recorded sessions.** The operation log is a perfect test corpus. Take millions of real editing sessions, run them through the new merge code **and compare the final documents with those the old code produced.** Any difference is examined before anything ships.

**Randomised convergence tests.** Generate random edits on several simulated clients, deliver them in random orders with random delays and assert the one property that must always hold:

```python
for seed in range(1_000_000):
    clients = simulate(seed, clients=3, edits=50)
    deliver_everything(clients)
    assert len({c.text for c in clients}) == 1, f"diverged, seed={seed}"
```

A failure prints a seed, **and the seed reproduces the bug exactly.** This style finds in an hour what users would find over a year.

### The whole answer, in one minute

> "Clients apply edits locally and send operations over a WebSocket to a session server that owns the document. It orders them, transforms each against what the client hadn't seen, appends it to a durable log and only then acknowledges and broadcasts. Snapshots keep loading fast. Ownership is a lease with an epoch that fences the log, and after a crash a new owner replays the log while clients resend unacknowledged operations with ids for deduplication. For offline-first I'd use a CRDT instead. Cursors are a separate ephemeral path, throttled and never stored."

### Reading the diagram

The diagram for this last step has shrunk back to four boxes: **Ana**, **Bo**, the **gateway** and the **session server.** The log, snapshots and lease are gone. **That is the point being drawn: presence uses none of them.** Trace a cursor movement from Bo to Ana and count the disk writes.

### What an interviewer will push on

*"How would you show other users' cursors?"* As ephemeral presence messages over the existing connection: kept in memory on the session server, broadcast, throttled to about ten a second at the client and never persisted. Cursor positions are adjusted for concurrent edits. Keeping this off the durable operation path is the main point.

> **New words**
> - **Presence:** short-lived information about who is connected and what they are doing, such as cursor positions.
> - **Throttling:** limiting how often a message or action is sent.

### Check yourself

**1. Should cursor positions be written to the operation log?**
No. They are worthless a moment later and need no durability or ordering. They are broadcast from memory and discarded.

**2. A client produces 150 selection events a second and throttles to 10 messages a second. Which positions are sent?**
The most recent one in each 100 ms interval. Intermediate positions are dropped.

**3. Why are recorded sessions valuable for testing a change to the merge algorithm?**
They contain real interleavings of concurrent edits. Running them through the new code and comparing final documents reveals divergence or changed results before users hit them.
