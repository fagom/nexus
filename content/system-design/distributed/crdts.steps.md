## 1
### Start with a heart button

You are building a photo app for trekkers, people who are offline for days in the mountains. A photo has a like count. It seems like the smallest possible feature:

```python
likes = 8
```

The app keeps a full copy of the data on each device, so that it works with no signal. Each copy is called a **replica.** Two friends have the same photo on their phones, both showing **8 likes.**

Both go offline. On Asha's phone, two people around a campfire tap the heart: **10.** On Ben's phone, in a different valley, three people tap it: **11.**

A week later they are both in a café with wifi. The phones sync.

**What is the like count?**

### Work out what the right answer even is

Five taps happened and it started at 8, so the answer is obviously **13.**

Now look at what the two phones have to work with. One says 10. The other says 11. **Neither number is 13, and nothing in "10" and "11" says how to get there.**

- Keep the larger: 11. Two likes lost
- Keep the newer: 10 or 11. Likes lost either way
- Add them: 21. Eight likes invented, because both include the original 8

The information needed to compute 13 was destroyed at the moment each phone wrote down a total.

### What we are asking for

Before solving it, state the requirements properly, because they are stricter than they first appear:

1. **Every replica accepts changes on its own**, without asking anyone. It may be offline for a week.
2. **Replicas exchange state whenever they happen to meet**, in any order: A with B, B with C, C with A next month.
3. **Once all of them have seen all the changes, they show exactly the same thing.**
4. **With no server deciding.** There may not be one.

Requirement 3 has a name: **strong eventual consistency.** Any two replicas that have received the same set of updates are in the same state, regardless of the order in which they received them.

### Where this comes up

It can sound like a niche, and it is the core problem of a whole class of products:

- **Collaborative editors**, where several people type in one document
- **Notes and to-do apps** that work on a plane
- **Design tools** where cursors and shapes move at once
- **Point-of-sale systems** that must keep selling when the shop's internet is down
- **Multi-region databases** where each region accepts writes

### The idea this lesson is about

The usual approach to conflicting writes is to detect them and then decide: locks, versions, a merge function written in a hurry. There is another approach, which is stranger and very elegant:

> **Choose a data structure for which there is no such thing as a conflict.** One where any two versions can always be combined, and the result is the same no matter who combines them or in what order.

These are called **CRDTs**: conflict-free replicated data types. Step 3 explains what makes one, and step 4 builds one that gets our 13.

### Reading the diagram

Two replicas and a line between them labelled peer sync. There is no server in the middle. And look closely at how each replica already stores its likes: not as one number, but as something like `{A:5, B:3}`. **That shape is the answer to the puzzle above.** See if you can guess why before step 4.

### What an interviewer will push on

*"How would you make a to-do app work offline on several devices?"* Say that each device keeps a local replica and writes to it immediately, and that the real design question is how replicas merge. Then give the options: a server that orders operations and clients that rebase, or CRDTs where merging needs no server.

> **New words**
> - **Replica:** one of several copies of the same data, each of which may be read and changed.
> - **Offline-first:** designing an app so that its main functions work without a network and sync later.
> - **Strong eventual consistency:** replicas that have received the same updates are in the same state, whatever the delivery order.

### Check yourself

**1. A counter starts at 20. Device A adds 4 offline and device B adds 1 offline. What is the correct merged value, and can it be computed from "24" and "21" alone?**
25. Not from the two totals alone: you also need to know that both started from 20.

**2. Why is "ask the server which value is right" not available here?**
The devices must accept changes while disconnected, and may sync directly with each other with no server involved.

## 2
### Try the obvious thing properly

Before the clever solution, it is worth building the naive one and watching exactly how it fails, because each failure points at a property the real solution needs.

### Version 1: send the value, keep the last one

Each phone sends its current value, and the receiver stores it.

```python
def on_sync(their_likes):
    global likes
    likes = their_likes
```

Asha has 10 and Ben has 11. They sync:

```
Asha receives 11  →  Asha shows 11
Ben  receives 10  →  Ben  shows 10
```

**They have swapped values.** They still disagree, and sync again and they will swap back. The problem: **the result depends on the order in which messages arrive.** Call that failure number one.

### Version 2: keep the larger

`max` does not care about order, so it fixes that.

```python
likes = max(likes, their_likes)
```

Both phones end up at **11**, whichever way round they sync. They agree. **And they are wrong: two campfire likes are gone**, because 10 lost to 11. Failure number two: **agreement is not enough. The merge must preserve what each side did.**

### Version 3: send the change

So do not send totals. Send what happened: Asha sends `+2`, Ben sends `+3`.

```python
def on_sync(delta):
    global likes
    likes += delta
```

```
Asha: 10 + 3 = 13  ✓
Ben:  11 + 2 = 13  ✓
```

**Thirteen.** It looks solved. Now put it on a real network. Ben's phone sends `+3`, Asha's phone applies it and **the acknowledgement is lost** as they walk out of wifi range. Ben's phone does what any sane client does: it retries.

```
Asha: 10 + 3 + 3 = 16  ✗
```

Failure number three: **applying the same message twice changes the answer.** And on unreliable networks, duplicates are routine. You could add message ids and remember every one ever seen, which is workable and becomes its own bookkeeping problem.

### Version 4: text, to see that it gets worse

For completeness, the same shape with a shared caption: *"sunrise at the pass"*.

- Asha inserts "Golden " at position 0: *"Golden sunrise at the pass"*
- Ben deletes characters 8 to 19, meaning to remove "at the pass"

If Asha's phone applies Ben's operation as sent, **positions 8 to 19 are now different characters**, because she inserted 7 at the front. She ends up with a mangled caption that neither of them wrote. **Positions are not stable names for things** when others can insert.

### Collect the failures

Each one is the absence of a specific property. This table is the whole theory of the next step.

| What went wrong | Property we need |
|---|---|
| Result depended on **which message arrived first** | Merging A then B must equal merging B then A |
| With three devices, it might depend on **how they paired up** | Merging (A with B) then C must equal A with (B with C) |
| A **retried message** was counted twice | Merging the same thing twice must change nothing |
| `max` of totals **lost likes** | The stored state must keep each device's contribution separately |
| Positions **shifted** | Things need stable identities and not positions |

### Why not just lock?

The other natural reaction is to prevent concurrent changes: take a lock before liking. With devices that are offline for a week, a lock means **nobody can like a photo until Asha comes down from the mountain.** Coordination is exactly the thing we cannot have.

### Reading the diagram

The same two replicas. Try each of the naive versions on the numbers printed in them, `{A:5, B:3}` on one side and `{A:4, B:6}` on the other. In particular, notice that the two disagree about A's count, 5 against 4, and ask which of those is more likely to be up to date.

### What an interviewer will push on

*"Why not just send increment operations between replicas?"* It works only if every operation is delivered exactly once. With retries, increments are double-counted unless you deduplicate by operation id. A state-based design that keeps a per-replica count is naturally safe to re-apply.

> **New words**
> - **State-based sync:** replicas exchange their current state and merge it.
> - **Operation-based sync:** replicas exchange the operations that were performed and apply them.
> - **Delta:** a description of a change, as opposed to the resulting value.

### Check yourself

**1. Two replicas merge counters with `max` of the totals. Replica A added 5 and replica B added 5, both from 100. What do they converge to, and what should it be?**
They converge to 105. It should be 110.

**2. An `+1` message is delivered three times because of retries. Which property is missing?**
Idempotence: applying the same message again should have no further effect.

## 3
### Three properties, and you already know examples of each

The failures in the previous step map onto three properties with slightly intimidating names. Each is something you understand already.

### 1. Commutative: order does not matter

> merge(A, B) = merge(B, A)

Addition is commutative: 2 + 3 = 3 + 2. Putting on socks and then shoes is not.

For us: **it must not matter whether Asha's phone hears from Ben's or Ben's from Asha's.**

### 2. Associative: grouping does not matter

> merge(merge(A, B), C) = merge(A, merge(B, C))

(2 + 3) + 4 = 2 + (3 + 4).

For us: **it must not matter whether Asha met Ben and they later met Chen, or Ben met Chen first.** In a system where devices pair up at random, this is what lets state travel by any route.

### 3. Idempotent: repeating does not matter

> merge(A, A) = A

Pressing a lift's call button five times summons it once. Addition is **not** idempotent: 3 + 3 is not 3. That is exactly why the `+3` messages broke.

For us: **receiving the same update twice, or syncing with a friend you synced with yesterday, must change nothing.**

### Find an operation with all three

Here is one you know: **the union of two sets.**

Suppose we store, instead of a count, the **set of people who liked the photo.**

```
Asha's phone:  {tara, om}
Ben's phone:   {om, lila, sam}

union:         {tara, om, lila, sam}    → 4 likes
```

Check the three properties against it:

- Union it the other way round: same four names. **Commutative** ✓
- Bring in a third set in any grouping: same result. **Associative** ✓
- Union it with Ben's set again: still four names. **Idempotent** ✓

So a set that you only ever add to, merged by union, **is a CRDT.** You can sync it in any order, any number of times, over any route, and every replica arrives at the same set. It is called a **G-Set**, for grow-only set, and you have just designed one.

And notice `om`, who appears in both. A count would have counted them twice. The set does not.

### Another one: max

`max` also has all three properties. max(3, 7) = max(7, 3), grouping is irrelevant and max(7, 7) = 7. So a value that only ever goes up, merged with `max`, is a CRDT. For example: **the furthest chapter a reader has reached** across their devices.

Then why did `max` fail for likes? Because the *total* is not something where the larger value contains the smaller. 11 did not include Asha's two taps. **The merge was fine. The state was the wrong shape.** That is the main lesson in designing these:

> **Shape the state so that combining it with union or max gives the right answer.**

### The picture behind it

If you want one mental image: the possible states form a structure in which you only ever move **upwards**, towards "knows more". Merging two states gives the smallest state that knows everything both of them knew. Since everyone only moves up and merging never loses knowledge, **all replicas that hear the same news reach the same height.**

The mathematical name is a join-semilattice. You will not need it, and you may see it in papers.

### What this buys

Look at what you no longer have to build, once the type has these properties:

- **No message ordering.** Deliver out of order, it is fine
- **No deduplication.** Deliver twice, it is fine
- **No coordinator.** Peers can sync directly
- **No conflict resolution code.** There are no conflicts

The difficulty has been moved, once, into the design of the data type.

### Reading the diagram

A new box: **merge = element-wise max.** You now know why that is a promising phrase: max is commutative, associative and idempotent. What remains is the word *element-wise*, meaning max of what, exactly? That is the next step.

### What an interviewer will push on

*"What makes a data type a CRDT?"* Its merge is commutative, associative and idempotent, so replicas converge regardless of message order, grouping or duplication. Then give the smallest example, a grow-only set with union, which shows you understand it and have not only memorised it.

> **New words**
> - **CRDT:** conflict-free replicated data type. A data type whose replicas can be merged automatically and always converge.
> - **Commutative / associative / idempotent:** order does not matter / grouping does not matter / repetition does not matter.
> - **G-Set:** a grow-only set. Elements can be added and never removed, and replicas merge by union.

### Check yourself

**1. Is "average of the two replicas' values" a valid merge?**
No. It is commutative and idempotent but not associative, and it does not preserve what each side did.

**2. Two devices track the highest level a player has unlocked. What merge would you use?**
`max`. It has all three properties, and the larger value genuinely includes the smaller.

## 4
### Get the thirteen

We can now solve the original problem. The trick is the shape we glimpsed in step 1.

**Do not store one total. Store one count per device, and let each device change only its own.**

```
likes = {asha: 5, ben: 3}      # value shown: 5 + 3 = 8
```

That is a photo with 8 likes, of which 5 were tapped on Asha's phone and 3 on Ben's.

### The three operations

```python
class GCounter:
    def __init__(self, me):
        self.me = me
        self.counts = {}

    def increment(self):
        mine = self.counts.get(self.me, 0)
        self.counts[self.me] = mine + 1

    def value(self):
        return sum(self.counts.values())

    def merge(self, other):
        for device, n in other.counts.items():
            self.counts[device] = max(
                self.counts.get(device, 0), n)
```

Read them as sentences:

- **increment**: add one to *my own* slot. I never touch anyone else's
- **value**: add up all the slots
- **merge**: for each device, keep the **larger** of the two numbers I have for it

### Run the week

Both phones start with `{asha: 5, ben: 3}`, showing 8.

| | Asha's phone | Ben's phone |
|---|---|---|
| Start | `{asha: 5, ben: 3}` → 8 | `{asha: 5, ben: 3}` → 8 |
| Two taps at the campfire | `{asha: 7, ben: 3}` → **10** | |
| Three taps in the valley | | `{asha: 5, ben: 6}` → **11** |

Those are the 10 and the 11 that could not be combined in step 1. Now merge, slot by slot:

```
asha:  max(7, 5) = 7
ben:   max(3, 6) = 6
                  ────
                   13  ✓
```

**Thirteen.**

### Why max is right here and was wrong before

This is the insight worth slowing down for. Taking the max of **totals** lost data, because two totals are contributions from different people.

Taking the max of **one device's slot** is safe, because **only that device ever writes it and it only ever goes up.** So if I have `asha: 7` and you have `asha: 5`, there is no conflict. **Your 5 is simply older news about Asha.** 7 includes it.

### Now attack it

Try to break it with everything that broke the naive versions.

- **Sync in the other direction.** max is symmetric: 13
- **Deliver Ben's state twice.** max(6, 6) = 6. Still 13
- **Deliver a week-old message late.** It says `ben: 3`. max(6, 3) = 6. **Old news is ignored automatically.** Still 13
- **Route it through a third phone.** Chen syncs with Ben, then meets Asha and passes it on. Still 13

No message ids, no ordering, no server. About fifteen lines of code. This is a **G-Counter**, a grow-only counter.

### What about unliking?

It only grows, and people remove likes. You cannot decrement a slot, because max would undo it at the next sync. The fix is a nice piece of lateral thinking: **keep two grow-only counters.**

```
likes   = {asha: 7, ben: 6}     13
unlikes = {asha: 1}              1
                                ──
value = 13 - 1                = 12
```

Each only goes up, so each merges perfectly. That is a **PN-Counter**, positive-negative.

### The family

The same way of thinking produces types for other shapes of data. You should know what exists and roughly how each works.

| You want | Type | The trick |
|---|---|---|
| A counter that goes up | G-Counter | One slot per replica, merge by max |
| A counter that goes up and down | PN-Counter | Two G-Counters |
| A set with removal | OR-Set | Give every *add* a unique tag. A remove deletes only the tags it has seen |
| A single field, like a title | LWW-Register | Value plus a logical timestamp. **One concurrent edit loses**, by design |
| Collaborative text | RGA, Yjs, Automerge | **Give every character a unique id**, and insert "after character X" and not "at position 7" |

The last row solves the mangled caption from step 2: since characters have permanent names, someone else inserting text at the front does not change what your edit refers to.

In practice you would use Yjs or Automerge and not implement these.

### Is there a server, then?

Often, yes, and it is allowed to be a dull one. Two phones in different countries are rarely online at the same moment, so most products add a **relay** that stores updates and passes them on. It does not resolve anything or decide anything. It is a friend who is always in the café.

### Reading the diagram

The full picture. Replica A shows `{A:5, B:3}` and replica B shows `{A:4, B:6}`, with an optional relay between them. Do the merge yourself: for A, max(5, 4). For B, max(3, 6). **What do both replicas show afterwards?** And what did the "4" on replica B mean?

(Both show `{A:5, B:6}`, which is 11. The 4 was simply old news about A.)

### What an interviewer will push on

*"Design a view counter that accepts increments in three regions and never loses counts."* A G-Counter: each region increments its own slot and replicates its state, merge is per-region max and the displayed value is the sum. Mention that reads are eventually consistent and that this is fine for views.

> **New words**
> - **G-Counter:** a grow-only counter made of one count per replica.
> - **PN-Counter:** a counter supporting decrements, made of two G-Counters.
> - **OR-Set:** observed-remove set. A set where a removal affects only the additions that the remover had seen.
> - **Relay:** a server that stores and forwards updates between replicas without making decisions.

### Check yourself

**1. Merge `{a: 4, b: 9, c: 1}` with `{a: 6, b: 2}`. What is the displayed value?**
The merge is `{a: 6, b: 9, c: 1}`, so 16.

**2. Why may a replica increment only its own slot?**
If two replicas both wrote the same slot, taking the max would discard one of their increments. Single ownership is what makes max correct.

## 5
### What it costs, and where it stops

CRDTs can feel like magic after step 4. This step is the three things that keep them from being the answer to everything.

### 1. They remember a lot

Consider deletion in a collaborative text editor. Ben deletes the word "very". His replica cannot simply erase those four characters, because **Asha, offline, may have just typed something "after the y in very"**, and when her edit arrives it must still be able to find that y.

So a deleted character is kept and marked as deleted. That marker is called a **tombstone.**

```
what the user sees:   a good trek

what is stored:       a [v][e][r][y][ ] good trek
                        └── tombstones ──┘
```

Now consider a meeting-notes document edited every week for three years. It shows 2,000 words. **It may contain 400,000 characters' worth of history**, each with a unique id. It is slow to load on a phone.

Removing tombstones safely requires knowing that **every replica** has seen the deletion, including a laptop that has been in a drawer since March. So real systems compact carefully, set a horizon after which a very old replica must re-download, or both. **Metadata growth is the main engineering cost**, and it is a good thing to raise unprompted.

### 2. They guarantee agreement. They do not guarantee sense

Read the promise precisely: all replicas end up **the same.** Nothing says they end up **right.**

A recipe shared between two people reads: *Bake for 20 minutes.*

- Asha, offline, changes it to *Bake for 25 minutes*
- Ben, offline, changes it to *Bake for 30 minutes*

A text CRDT merges at the level of characters. A perfectly valid converged result is:

> *Bake for 2530 minutes.*

Both phones show it. **They agree completely.** The algorithm did its job, and the cake is on fire. Where meaning matters, the product still has to help: show who changed what, offer history, flag concurrent edits to the same sentence or use a whole-value register for fields like that one.

### 3. They cannot enforce a rule that spans replicas

This is the deep limitation, and the one to be able to explain in an interview.

A gift card has **₹1,000** on it. The rule: *the balance must never go below zero.* Make the balance a PN-Counter, replicated to two shop tills that work offline.

1. Till 1, offline, checks: balance is 1,000. A customer spends **800.** Allowed.
2. Till 2, offline, checks: balance is 1,000. The same card is used for **700.** Allowed.
3. They sync. The merge is flawless. **The balance is −500.**

Every operation was valid when it was made, the merge is mathematically correct and **the business has lost ₹500.**

There is no cleverer CRDT that fixes this. To refuse the second purchase, till 2 must know about the first **before it says yes**, and that is coordination, which is exactly what CRDTs avoid. The same argument applies to:

- *only one person can book seat 14C*
- *usernames are unique*
- *no more than 100 tickets are sold*

The test to apply:

> **If two replicas can each do something that is fine alone and wrong together, a CRDT cannot prevent it.**

### So where do they fit?

| Feature | CRDT? |
|---|---|
| Collaborative notes, whiteboards, design files | **Yes.** This is home ground |
| Offline to-do lists | **Yes** |
| Like and view counts | **Yes** |
| Presence, reactions, tags | **Yes** |
| Account balances | **No.** Use a transaction in one database |
| Inventory with a hard limit | **No** |
| Usernames, seat booking | **No** |

Products often mix them: in a ticketing app, the organisers' shared planning notes can be a CRDT and the sale of seats goes through one database.

### And ask whether you need one at all

A last comparison, because it is the judgement an interviewer is looking for. **If your users are online and you have a server, a server that orders operations is usually simpler.** Figma has written publicly about taking ideas from CRDTs while keeping a central server as the authority, and Google Docs is built on operational transformation, an older technique that also relies on a server.

CRDTs earn their complexity when you need **true offline editing, peer-to-peer sync or several writable regions.**

### The answer in thirty seconds

> "For offline-first collaborative notes I'd use a CRDT library like Yjs, with a relay server that stores and forwards updates. It guarantees replicas converge without coordination. The costs are metadata and tombstones, so I'd plan compaction, and convergence doesn't mean the merged text is what either user wanted, so I'd keep history visible. Anything with an invariant, like a balance or seat count, stays in a transactional database."

### Reading the diagram

The complete system once more. Put two features to it: the like counter on a photo, and "only 12 spots left on this trek". Decide which of the two belongs in this picture, and for the other, draw the box it needs.

### What an interviewer will push on

*"Could we use a CRDT for inventory so each warehouse can sell while disconnected?"* Not with a hard limit, since two can sell the last unit. But there is a neat middle design: split the stock in advance, 60 units to one and 40 to the other, so each can sell its own allocation safely and coordination is needed only to rebalance. That idea is called escrow.

> **New words**
> - **Tombstone:** a marker that an element was deleted, kept so that concurrent operations referring to it still make sense.
> - **Invariant:** a rule that must hold at all times, such as a balance not going below zero.
> - **Operational transformation (OT):** a technique for collaborative editing that adjusts operations against each other, typically with a central server.
> - **Escrow:** dividing a limited resource among replicas in advance so each can spend its share without coordinating.

### Check yourself

**1. Why can't a text CRDT delete a character from storage as soon as a user deletes it?**
Another replica may have a concurrent edit positioned relative to that character. It must remain findable until all replicas have seen the deletion.

**2. A conference app lets attendees register offline for a workshop with 30 seats. Is a CRDT suitable?**
No. Two offline devices can each register the 30th person. The seat limit needs coordination.

**3. What exactly does a CRDT guarantee?**
That replicas which have received the same updates are in the same state. It does not guarantee that the state is what users intended or that it satisfies business rules.
