## 1
### A question asked a million times a second

Bo clicks a link to a document called **Q3 plan.** Before a single word is shown, the server has to answer:

> **Is Bo allowed to view this document?**

It sounds like a lookup. Go and see whether Bo is on the document's list. Then look at how Bo actually came to have access:

```
Q3 plan                      is in the folder  "Q3"
folder "Q3"                  is shared with    the group "engineering"
group "engineering"          contains          the group "platform"
group "platform"             contains          Bo
```

**Bo's name appears nowhere on the document.** Bo can view it because of four facts, held in four different places, chained together.

That is what makes the problem interesting. **The answer is a path through a graph.** And when Bo leaves the platform team tomorrow, their access to this document, and to ten thousand others, must end, without anybody touching those documents.

### Why this becomes a service

In a young company, each product answers this itself:

```python
def can_view(user, doc):
    return user.id == doc.owner_id or user.id in doc.shared_with
```

Then there are folders, then groups, then nested groups. Then the calendar team needs the same thing, and video, and the wiki. **Now eight teams have eight implementations of a security-critical graph algorithm**, each subtly different, and "remove this contractor's access to everything" is a project.

So the logic is pulled into one service. Google published theirs in 2019 as **Zanzibar**, and it serves Drive, YouTube, Calendar and others. SpiceDB and OpenFGA are open systems modelled on it.

### The interface

It is pleasingly small:

```python
check(object="doc:q3-plan", relation="viewer", user="user:bo")
# → True

write(add="group:platform#member@user:bo")
write(remove="group:platform#member@user:bo")
```

**Products write facts about relationships, and ask yes-or-no questions.** The service owns everything in between.

### The requirements are harsh

| Requirement | Why |
|---|---|
| **Fast**: a few milliseconds | It is on the path of **every request** to every product |
| **Huge throughput**: millions of checks a second | A single search results page checks dozens of documents |
| **Extremely available** | **If it is down, nobody can open anything** |
| **Correct, including about time** | A stale "yes" is a data leak |
| **Global** | Users and data are everywhere |

The fourth is the one that makes this a staff-level question. In most systems, serving data that is a second old is harmless. **Here, a one-second-old answer may let in someone who was just removed.** Steps 4 and 5 are about that.

### Authentication is someone else

A scoping sentence worth saying early, since the words are easily confused:

- **Authentication**: *who are you?* Passwords, sessions, tokens. **Out of scope.** By the time we are called, the caller knows this is Bo
- **Authorization**: *what may you do?* **This system**

### Numbers

```
relationships stored     ~1 trillion
checks                   10 million per second
writes                   thousands per second
read : write             over 1000 : 1
latency target           p95 under 10 ms
```

Read-heavy to an extreme, so **caching and replication of reads will carry the performance**, and the difficulty will be doing that without giving wrong answers.

### Reading the diagram

Three boxes: a **product service**, **check servers** marked *recursive eval* and a **tuple store.** There are two different arrows from the product: a frequent one, *check*, and a rare one, *write.* Bo's click travels along the first. Bo leaving the team travels along the second.

### What an interviewer will push on

*"Design the permissions system for Google Docs."* Show that access is transitive through folders and nested groups, so a check is a graph reachability query. Propose a central service storing relationship tuples, with check and write APIs, and name the hard parts early: low latency at huge volume and not granting access based on stale data.

> **New words**
> - **Authorization:** deciding whether an identified user may perform an action on a resource.
> - **Authentication:** establishing who a user is.
> - **Transitive access:** access that follows from a chain of relationships.

### Check yourself

**1. A file is in a folder shared with a group that contains Ana. Is Ana's name necessarily recorded on the file?**
No. Her access follows from the folder, the share and her group membership.

**2. Why is stale data more dangerous here than in, say, a like counter?**
A stale answer can allow someone whose access was revoked to read or change protected data.

## 2
### One kind of sentence

Documents, folders, groups, shares and ownership look like five different features. The central move of the design is to notice that **they can all be written as the same kind of sentence.**

> **This user** has **this relation** to **this object.**

Such a sentence is called a **relationship tuple**, and it has a compact notation:

```
object # relation @ subject
```

Read `#` as "'s" and `@` as "is":

```
doc:q3-plan # owner @ user:ana
"q3-plan's owner is Ana"
```

### Write out Bo's situation

The four facts from step 1, as four rows:

```
doc:q3-plan        # parent  @ folder:q3
folder:q3          # viewer  @ group:engineering#member
group:engineering  # member  @ group:platform#member
group:platform     # member  @ user:bo
```

Read them aloud:

1. *q3-plan's parent is the folder q3*
2. *folder q3's viewers are **whoever is a member of** engineering*
3. *engineering's members include **whoever is a member of** platform*
4. *platform's members include Bo*

The interesting ones are 2 and 3. **The subject is not a person. It is a set**, described as "the members of that group". That one feature gives you groups, nested groups and sharing with a team, with no further machinery.

### Facts alone are not enough

Look for a gap in the chain. Row 1 says that the folder is the document's parent. **Nothing yet says that viewers of a parent folder can view the document.** That is not a fact about this document. It is a rule about how documents work.

So the second ingredient is a **schema**, written once per type:

```
definition group {
  relation member: user | group#member
}

definition folder {
  relation viewer: user | group#member
  permission view = viewer
}

definition doc {
  relation parent: folder
  relation owner:  user
  relation viewer: user | group#member

  permission view = owner + viewer + parent->view
  permission edit = owner
}
```

(This is SpiceDB's syntax, which is readable.) The important line:

```
permission view = owner + viewer + parent->view
```

*You may view a doc if you are its owner, **or** you are one of its viewers, **or** you may view its parent.* The `+` is "or", and `->` means "follow this relation and ask there".

### Now the check can be done by hand

*Can Bo view doc:q3-plan?*

```
view = owner + viewer + parent->view

├─ is Bo the owner?                  owner is Ana.          no
├─ is Bo a viewer of the doc?        no tuples.             no
└─ can Bo view the parent?           parent is folder:q3
     └─ is Bo a viewer of folder:q3?  viewers: engineering#member
          └─ is Bo in engineering?    members: platform#member
               └─ is Bo in platform?  members: user:bo.     YES
```

**Yes.** And you have just executed the algorithm of the whole service, which is the next step.

### Look at what operations became

The model pays for itself when things change:

| Event | Write |
|---|---|
| Ana shares the folder with Meera | **Add one row**: `folder:q3#viewer@user:meera` |
| The document is moved to another folder | **Replace one row**: the `parent` |
| Bo leaves the platform team | **Delete one row**: `group:platform#member@user:bo` |

Read the last line again. **Deleting one row revokes Bo's access to every document reachable through that team**, ten thousand of them, instantly and with no cleanup, because nothing was ever copied onto those documents. The answer is computed.

### How it is stored

It is a table, in a globally replicated, strongly consistent database. Zanzibar uses Spanner.

```sql
CREATE TABLE tuples (
  object_type  text, object_id  text,
  relation     text,
  subject_type text, subject_id text, subject_relation text,
  PRIMARY KEY (object_type, object_id, relation,
               subject_type, subject_id, subject_relation)
);
```

The primary key is ordered for the question asked most: **"give me all subjects with relation R on object O"** is one contiguous range read.

### Roles or relationships?

A comparison that often comes up. **Role-based access control** says *Bo has the role editor.* It is simple and it answers "what kind of thing may Bo do?" It cannot naturally answer *"may Bo edit **this particular** document, because Ana shared it with them last Tuesday?"* **Relationship-based** control is built for that, and can express roles as a special case.

### Reading the diagram

The same three boxes. Put the four tuples inside the **tuple store** and the schema inside the **check servers.** That is the division: **facts are data and change all the time, rules are configuration and change rarely.**

### What an interviewer will push on

*"How would you model sharing with folders and nested groups?"* As relationship tuples of the form object, relation, subject, where a subject can be a user or the members of another object, plus a per-type schema that defines permissions as unions of relations and inherited permissions. Then walk a check through it.

> **New words**
> - **Relationship tuple:** a stored fact that a subject has a relation to an object.
> - **Userset:** a subject defined as a set, such as "members of group X".
> - **ReBAC:** relationship-based access control.

### Check yourself

**1. Write the tuple for "Meera is an owner of doc:budget".**
`doc:budget#owner@user:meera`

**2. Bo had access to 4,000 documents only through membership of one group. How many rows must change to revoke all of it?**
One: Bo's membership tuple.

## 3
### Turning a question into lookups

The check you did by hand in the previous step is the algorithm. It is a recursive function, and a first version is short:

```python
def check(obj, permission, user, depth=0) -> bool:
    if depth > 25:
        raise TooDeep()

    for branch in schema.branches(obj.type, permission):
        if branch.is_relation:                       # owner, viewer
            for subj in tuples.read(obj, branch.name):
                if subj == user:
                    return True
                if subj.is_userset:                  # group:x#member
                    if check(subj.obj, subj.relation, user, depth + 1):
                        return True

        elif branch.is_arrow:                        # parent->view
            for parent in tuples.read(obj, branch.through):
                if check(parent.obj, branch.permission, user, depth + 1):
                    return True

    return False
```

It is a depth-first search for Bo. **It is also far too slow**, and the reasons why are the content of this step.

### Improvement 1: ask in parallel

Count the latency of the sequential version. Bo's check needed about six reads, one after another, at 2 ms each: **12 ms.** A deeper chain takes longer, and branches that fail are paid for before the one that succeeds.

But look at the shape of the question. `owner + viewer + parent->view` is an **OR**, and **the three branches do not depend on each other.** Start them all at once.

### Improvement 2: stop at the first yes

And because it is an OR, **the moment any branch says yes, the answer is yes.** There is no reason to wait for the others. Cancel them.

```python
async def any_true(coros):
    tasks = [asyncio.create_task(c) for c in coros]
    try:
        for fut in asyncio.as_completed(tasks):
            if await fut:
                return True
        return False
    finally:
        for t in tasks:
            t.cancel()
```

Now Bo's check looks like this:

```
t=0 ms   ┌─ owner?         ── no  (2 ms)
         ├─ viewer?        ── no  (2 ms)
         └─ parent->view?  ── folder:q3
                └─ engineering? ── platform?  ── YES  (8 ms)

answer at ~8 ms. anything still running is cancelled
```

The latency is now that of **the fastest path to a yes**, and not the sum of all paths. (A "no" still has to wait for every branch. And permissions defined with AND, or with exclusion, such as *viewers except banned users*, invert the short-circuit rules.)

### Improvement 3: cache, at the right grain

Now think about traffic over a minute. Ten thousand employees open documents in folder q3. **Every one of those checks asks, at some point: "is this user in group engineering?"** And many ask the same sub-question for the same user.

So cache **sub-results**, and not only final answers:

```
cache key                                        value
(group:engineering, member, user:bo, snapshot)   yes
(folder:q3, view, user:bo, snapshot)             yes
```

Bo opens a second document in the same folder, and the check is: *parent is folder:q3, and can Bo view folder:q3? **Cached: yes.*** One read and one hit.

Note the fourth part of the key: **snapshot.** A cached answer is only valid for the state of the world at which it was computed. That detail looks minor here and becomes essential in steps 4 and 5.

### Improvement 4: send the same question to the same place

A cache spread over a thousand servers is useless if each sub-question lands on a random one. So **route sub-checks by consistent hashing on the object**: everything about `group:engineering` goes to the same few check servers, which therefore have it warm.

And add **request coalescing.** When a new company-wide document is announced, 5,000 people click it within seconds, and 5,000 checks need the same sub-result at once. **The first computes it and the other 4,999 wait for that answer.**

### Guard the recursion

Three protections belong in the code, because the graph is built by users:

- **A depth limit.** It is in the first version above
- **Cycle detection.** Someone will add group A to group B and group B to group A. Without a visited set, the check runs until it is killed
- **A budget on work per check.** A group with 500,000 direct members, nested in others, can make a single check read millions of rows. Fail that check with a clear error, and let step 6 handle such groups properly

### Reading the diagram

A new box: **result cache**, next to the check servers. Trace Bo's first click, which misses and fans out to the tuple store, and then Bo's second click on a neighbouring document, which mostly does not. Count the arrows used each time.

### What an interviewer will push on

*"How do you make a recursive permission check return in milliseconds?"* Evaluate union branches in parallel and return on the first success, cache sub-results keyed with the snapshot, route by object for cache locality and coalesce identical in-flight checks. Bound depth, detect cycles and precompute very large groups.

> **New words**
> - **Short-circuit evaluation:** stopping evaluation of an expression as soon as its result is determined.
> - **Request coalescing:** serving many identical concurrent requests from a single computation.

### Check yourself

**1. A permission is `owner + viewer + parent->view` and the owner branch returns true after 2 ms. Do we wait for the parent branch?**
No. It is a union, so one true branch determines the answer and the rest can be cancelled.

**2. Why include the snapshot in a cached permission result's key?**
The answer depends on the relationships as of a particular time. Without it, a result computed before a revocation could be served after it.

## 4
### The new enemy

This step contains the single most important idea in the lesson, and it is best told as a short story.

### The story

Ana's team keeps a folder called **Hiring.** Bo is on the team and can read it.

**10:00:00.** Bo is moved to a different team, on bad terms. Ana removes their access:

```
remove  folder:hiring#viewer@user:bo
```

**10:00:05.** With Bo gone, Ana adds a new document to the folder: **"Performance concerns: Bo."** She wrote it now precisely *because* Bo can no longer see the folder.

**10:00:06.** Bo, still logged in, refreshes the folder. The check for the new document is served by a check server **whose copy of the permission data is ten seconds behind.**

On that server, it is still 09:59:56. **On that server, Bo is a viewer of the folder.**

> **Allowed.** Bo reads the document that was written about them after they were removed.

### Look at what kind of failure that is

No component malfunctioned. The replica was behind by an ordinary amount. The check was evaluated correctly, **against data that was true ten seconds ago.**

And notice that it is worse than "Bo kept access a little too long". **Bo gained access to content that never existed while they had access.** At no moment in the history of the world was it true both that Bo was a viewer and that this document existed.

The Zanzibar paper calls this the **new enemy problem.** It has two classic forms:

| Form | Sequence | Result |
|---|---|---|
| **Old permissions applied to new content** | Remove Bo, **then** add the secret | Bo reads the secret |
| **Updates seen out of order** | Remove Bo from the folder, **then** move a secret document into it | A server that has seen the move and not the removal lets Bo in |

Both are about **order.** Ana did two things in a sequence that mattered, and the system evaluated them as if the sequence had not happened.

### Why the ordinary fixes fail

It is worth trying the obvious ones, because an interviewer will suggest them.

**"Invalidate the caches when permissions change."** Invalidations take time to propagate. There is a window, and Bo's refresh can land in it. A lost invalidation makes the window infinite.

**"Use a short TTL, say five seconds."** It bounds how long the bug can happen. **The story above took six seconds.** Make it one second and it still happens to whoever refreshes within one second, and you have thrown away most of the cache.

**"Read from the primary for every check."** **This one is correct.** It is also a cross-continent round trip on every click in the company, at ten million checks a second, through one region. It fails the latency, throughput and availability requirements at once.

### State the requirement precisely

The way through is to notice that we have been asking for too much. **We do not need every check to use the very latest data.** Most checks are about documents whose permissions have not changed in months, and a ten-second-old snapshot is perfectly fine for them.

What we need is narrower:

> **A check on a piece of content must be evaluated against permission data at least as new as that content.**

Test it on the story. The document was created at 10:00:05. So a check on it must use a snapshot **from 10:00:05 or later.** Any such snapshot includes the removal at 10:00:00. **Bo is refused.** A replica that is ten seconds behind is simply not eligible to answer this particular question.

And a check on a spreadsheet last modified in March can happily use that same lagging replica.

### The sentence to remember

The callout puts it well: **"eventually consistent permissions" is a security bug unless you bound what stale means.** The bound we have just found is not a number of seconds. **It is causal: no older than the thing being protected.** How to implement that cheaply is the next step.

### Reading the diagram

No new boxes, because this step adds a problem and not a component. Run Ana's six seconds through the picture as it stands: her write along the bottom arrow, then Bo's check through the check server and its **result cache.** Find the two different places where an old answer could come from.

### What an interviewer will push on

*"You cache permission checks and replicate them to every region. Any correctness problem?"* Yes: the new enemy problem. If a user is removed and then protected content is added, a check against a stale snapshot can grant them access to it. Walk the timeline. The fix is to require a snapshot at least as fresh as the content, using a token stored with it.

> **New words**
> - **New enemy problem:** granting access to content based on permission data that predates a revocation which happened before the content was created or shared.
> - **Causal ordering:** ordering in which an effect is never observed before the events that led to it.

### Check yourself

**1. Bo is removed from a folder at 10:00 and a file is added at 10:05. A check for the file uses a snapshot from 09:58. What is the answer, and why is it wrong?**
Allowed, because at 09:58 Bo was a viewer. It is wrong because Bo had been removed before the file existed.

**2. Why doesn't a short cache TTL solve the problem?**
It shrinks the window and does not close it. A check made within the window still returns the unsafe answer.

## 5
### A timestamp in the document's pocket

The requirement from the previous step: **check against permission data at least as new as the content.** To do that, a check server needs to know how new the content is. So tell it.

### The token

When a product saves content, it asks the authorization service for a **consistency token**, and **stores the token beside the content.** Zanzibar calls it a **zookie.**

```
documents
  id            title                          auth_token
  doc:offsite   "Offsite agenda"               zk_88412
  doc:concerns  "Performance concerns: Bo"     zk_99107   ← saved 10:00:05
```

The token is opaque to the product. Inside, it is essentially **a timestamp from the permission database**: *the state of the world as of at least this moment.*

Later, when checking access to that document, the product **passes the token along.**

```python
# when saving
token = authz.content_change_check(doc, user=ana, permission="edit")
db.save(doc, auth_token=token)

# when reading
doc = db.get("doc:concerns")
allowed = authz.check(doc.id, "view", user=bo,
                      at_least=doc.auth_token)
```

`at_least` means: **evaluate this against a snapshot no older than this token.**

### Replay the story

```
10:00:00   remove Bo from folder:hiring        committed at  t = 99102
10:00:05   Ana saves "Performance concerns"    token         t = 99107

10:00:06   Bo refreshes.
           check(doc:concerns, view, bo, at_least = 99107)

           check server's replica is at 99095.
           99095 < 99107.  NOT FRESH ENOUGH
           → wait for replication, or ask a fresher replica

           at 99107:  is Bo a viewer of folder:hiring?  no
           → DENIED
```

The lagging replica **declined to answer from what it had.** The removal at 99102 is before 99107, so any snapshot that satisfies the token necessarily includes it. **The bug is not unlikely now. It is impossible**, for this document.

### And the cheap case stays cheap

The elegance is in what happens to everybody else. Meera opens **Offsite agenda**, last saved in March, token `88412`.

```
check(doc:offsite, view, meera, at_least = 88412)

local replica is at 99095.
99095 ≥ 88412.  fresh enough
→ answer locally, from cache, in 2 ms
```

**The same replica, ten seconds behind, is completely adequate**, because nothing about this document has happened recently. No waiting, no cross-region call, full use of the cache.

That is the whole trade, and it is a very good one:

| | Every check reads the latest | Every check reads whatever is local | **Token on each check** |
|---|---|---|---|
| Safe against new enemy | Yes | **No** | **Yes** |
| Served from a local replica | **No** | Yes | **Almost always** |
| Cache usable | Barely | Yes | **Yes** |
| Cost falls on | Everyone | Nobody, until the leak | **Only checks on very fresh content** |

### The check server's logic

It is a few lines:

```python
def pick_snapshot(at_least):
    t = local_replica.safe_time
    if t >= at_least:
        return t                          # the common case
    if wait_for(at_least, timeout=0.05):
        return local_replica.safe_time    # caught up in a moment
    return primary.read_time(at_least)    # rare: go further away
```

And the chosen snapshot is what goes into the cache key from step 3, which is why that key had a time in it. In practice snapshots are **rounded to coarse steps**, say a few seconds, so that many checks share a snapshot and therefore share cache entries.

### Where does the time come from?

The scheme depends on timestamps that **mean the same thing everywhere**: if the removal committed before the token was issued, the removal's timestamp must be smaller. That is external consistency, from the previous lesson, and it is why Zanzibar is built on Spanner and its TrueTime. **It is a nice example of one system's guarantee being the foundation of another's.**

### The responsibility this places on products

One honest cost. **The product must store the token and pass it back.** A team that forgets, and calls `check` with no token, has silently opted out of the protection. So the client library should make the safe path the easy one: tokens attached to content automatically, and a lint or a review rule for checks without them.

And for a few actions, such as deleting an account or reading salary data, it is reasonable to skip the question and **demand a fully fresh check.** They are rare enough to afford it.

### Reading the diagram

The change is marked **+ consistency tokens**, and it is a parameter on an arrow and not a box: the *check* arrow now carries `at_least`. Send Bo's check and Meera's check down it, to the same replica, and explain why one waits and one does not.

### What an interviewer will push on

*"How do you fix the new enemy problem without sending every check to the leader?"* Store a consistency token, an encoded commit timestamp, with each piece of content when it is written. Checks on that content require a snapshot at least that new. Old content is checked on local replicas and caches, and only checks on very recent content may wait.

> **New words**
> - **Consistency token (zookie):** an opaque value encoding a point in time, used to require that a later read reflects at least that state.
> - **Snapshot:** the state of the data as of a single moment.

### Check yourself

**1. A document's token is t=500 and the local replica is complete up to t=480. What does the check server do?**
It does not answer from that snapshot. It waits for the replica to reach 500, or reads from a replica that has.

**2. Why are most checks still served locally in this scheme?**
Most content was last modified long before now, so its token is older than what the local replica already has.

## 6
### The group called "everyone"

The check algorithm walks the graph. That is fast when groups are small and shallow. Then there is this:

```
group:all-staff
  └── group:engineering           contains
        └── group:infrastructure      contains
              └── group:storage           contains
                    └── group:databases       contains
                          └── group:db-oncall-apac
                                └── user:bo
```

**Six levels deep**, and `all-staff` has, once flattened, **140,000 people in it, via 9,000 nested groups.** A document is shared with `all-staff`. Bo clicks it.

### Cost of walking

*Is Bo in all-staff?* The algorithm reads all-staff's members: dozens of groups. For each, its members: hundreds of groups. And down.

Even in parallel, **each level of nesting is a round trip that cannot start until the previous one returns**, so six levels is six sequential reads at least. And the number of groups examined before finding Bo can be **thousands.** For a user who is **not** in the group, every single branch must be explored before the answer can be no.

A check that should take 5 ms takes 800, **and it is for the most commonly shared-with group in the company.**

### Precompute the answer

The question "is Bo transitively in all-staff?" has an answer that changes rarely and is asked constantly. **That is the profile of something to compute in advance.**

So a separate system, which the Zanzibar paper calls **Leopard**, maintains a **flattened index**: for each large group, the complete set of who is in it, however deep.

```
index
  group:all-staff       → { ana, bo, chen, … 140,000 users }
  group:engineering     → { ana, bo, … 31,000 users }
  group:storage         → { bo, … 420 users }
```

The check becomes:

```python
def is_member(group, user, snapshot):
    if index.covers(group, snapshot):
        return user in index.members(group, snapshot)   # one lookup
    return walk(group, user, snapshot)                  # fall back
```

**Six levels and thousands of reads become one set lookup**, in well under a millisecond, and a "no" is exactly as fast as a "yes".

(A refinement used in practice: store two sets, *the groups that Bo is in* and *the groups beneath all-staff*, and check whether they intersect. It keeps the index smaller and updates cheaper.)

### Keeping it current

The index is derived data, so the question is how it learns of changes. **It reads the tuple store's changelog**: the ordered stream of every write.

```
tuple store ──commit──▶ changelog ──▶ indexer ──▶ group index
                          t=99102  remove group:platform#member@user:bo
                          t=99103  add    group:storage#member@user:dev
```

```python
for change in changelog.follow():
    if change.relation == "member":
        for g in ancestors_of(change.object):   # every group above it
            index.apply(g, change)
    index.watermark = change.ts
```

It is the same pattern as cache invalidation from the commit log, and as search indexing: **one source of truth, a log of its changes and derived structures that follow the log.**

### It lags, so it must know that it lags

Now the question that connects this to the previous two steps. **The index is behind the tuple store.** If Bo is removed at 99102 and the index has processed up to 99090, **the index still says Bo is in all-staff.** Used naively, we have rebuilt the new enemy problem.

So the index carries a **watermark**, *"I am complete up to t"*, and the check compares it with the snapshot it needs. There are two correct responses when the index is too old:

- **Combine**: take the index as of 99090, and apply the handful of changelog entries between 99090 and the required time, on top. This is what keeps it usable in practice
- **Fall back** to walking the live tuples for this check

That is what `index.covers(group, snapshot)` in the code is deciding. **The index is an accelerator. It is never allowed to answer for a time it does not know about.**

### The hard case in updates

One subtlety worth a sentence if asked. A single write can have an enormous effect on the index: **adding the group `engineering` into `all-staff` adds 31,000 members at once**, and removing a nested group may or may not remove a user, who might still be a member by another path. So deletions cannot simply subtract. The index keeps enough information, such as a count of paths, to get that right, and large recomputations happen offline.

### Reading the diagram

Two new boxes: **changelog**, fed by the tuple store, and **group index**, fed by the changelog and serving the check servers. Trace Bo's removal from the write to the index. Then check Bo against all-staff **in the second before the index has caught up**, and say what stops the wrong answer.

### What an interviewer will push on

*"A check against a group with deep nesting and 100k members is slow. What do you do?"* Maintain a denormalised index of transitive membership, updated from the changelog, so the check is a set lookup. Track the index's watermark and, when it is older than the snapshot a check requires, apply newer changes on top or fall back to the live graph.

> **New words**
> - **Denormalised index:** a derived structure that stores precomputed results to make reads fast.
> - **Watermark:** the point up to which a derived system has processed all changes.

### Check yourself

**1. Why is a negative answer especially expensive without the index?**
To conclude that a user is not a member, every nested group must be explored. A positive answer can stop at the first path found.

**2. The group index is complete to t=200 and a check requires a snapshot of t=215. Can the index answer alone?**
No. The changes between 200 and 215 must be applied on top, or the check must read the live tuples.

## 7
### The question backwards

So far, every question has had the form: *may Bo view **this** document?* Then Bo opens the search box, types **budget**, and the product needs something different:

> **Which documents may Bo view that mention "budget"?**

It is the same permission model, asked in reverse, and it is much harder.

### Why it is hard

Consider the two obvious approaches.

**Search first, then filter.** The search index finds **2 million** documents containing "budget", across the company. Check each one for Bo.

> 2,000,000 checks × 2 ms. **Over an hour, for one search.**

**Permissions first, then search.** Compute the set of all documents Bo can view, and search within it. Bo is in all-staff. **They can view 9 million documents**, and working out which means expanding every group they are in, every folder those groups can see and every document in each folder. **Also impossible per query.**

### Let the search index carry an approximation

The workable design splits the job between two systems, each doing what it is good at.

**Step 1: index who can probably see each document.** When a document is indexed for search, store alongside it the principals that have access to it at a coarse level:

```
doc:q3-budget
  text:     "quarterly budget for infrastructure…"
  viewable: [ group:engineering, group:finance, user:ana ]
```

**Step 2: at query time, filter by the caller's groups.** We know, or can quickly look up, the groups Bo belongs to. That becomes an ordinary filter in the search query:

```
match "budget"
AND viewable IN [ user:bo, group:platform,
                  group:engineering, group:all-staff, … ]
ORDER BY relevance
LIMIT 40
```

In milliseconds, we have **40 good candidates that Bo can very probably see**, out of 2 million matches.

**Step 3: check the ones about to be shown.** Run a real, authoritative check on those 40, in parallel, with their tokens. Drop any that fail. **Display 20.**

```python
def search(user, query, want=20):
    candidates = index.search(query,
                              principals=principals_of(user),
                              limit=want * 2)
    allowed = authz.check_many(
        [(d.id, "view", d.auth_token) for d in candidates],
        user=user,
    )
    return [d for d, ok in zip(candidates, allowed) if ok][:want]
```

The expensive, exact operation now runs on **dozens of items and not millions.** It is the same funnel as ranking in search and dispatch in ride hailing.

### Why step 3 is not optional

It is tempting to drop it, since the index already filtered by permission. Think about what the index is: **a copy, updated asynchronously from the changelog, seconds or minutes behind.**

- Bo was removed from the finance folder two minutes ago. **The index still lists them**
- A document was made private a moment ago. **The index still says all-staff**

Without the final check, search results would show Bo titles and snippets of documents they have lost access to. And **a title is often the secret**: "Redundancy plan, March" needs no body text.

Hence the callout, which is a rule worth carrying into any design: **never let an index be the authority on access.** The index decides what is *worth checking.* The authorization service decides what is *shown.*

### The two directions of error

It is useful to see that the index can be wrong in two ways, and that they are very different:

| The index is stale because | Effect | Caught by the final check? |
|---|---|---|
| Access was **revoked** | A document Bo may not see is a candidate | **Yes.** It is dropped. Safe |
| Access was **granted** | A document Bo may see is **not** a candidate | No. **It is missing from results for a while** |

The first is a security problem and is fully handled. The second is a freshness problem and is merely annoying: a document shared with you a minute ago may take a moment to appear in search. **That asymmetry is exactly what you want.**

### The same leak in smaller places

Once you are thinking this way, look for the other places that reveal things:

- **Result counts.** "About 2,341 results" computed before filtering tells Bo how many documents mention a term, including ones they cannot open
- **Autocomplete**, suggesting the titles of private documents
- **Notifications and email digests**, generated minutes before they are read
- **Previews and thumbnails** served from a CDN by URL

Each needs the check at the point of display. Listing two of these unprompted is a strong signal.

### Reading the diagram

A new box: **search index**, fed by the changelog. Trace Bo's search for "budget" through the diagram: the index first, then the check servers. Then revoke their access one second before they press Enter, and say which of the two boxes is wrong and which saves the day.

### What an interviewer will push on

*"How do you implement search that only returns documents the user can see?"* Index coarse principals with each document and filter by the user's groups to get candidates, then run authoritative checks on the small set about to be displayed, because the index lags behind revocations. Mention leaks through counts and snippets.

> **New words**
> - **Principal:** an identity that can be granted access, such as a user or a group.
> - **Post-filtering:** applying an exact check to a small set of candidates produced by a faster, approximate step.

### Check yourself

**1. A search index includes permission information and is updated within a minute. Can results be shown without a further check?**
No. In that minute it can list documents whose access has been revoked. Displayed results must be checked against the authorization service.

**2. Name one way a permission system can leak information without ever showing a document's body.**
Result counts computed before filtering, or titles appearing in autocomplete or notifications.

## 8
### The most dangerous dependency in the company

Draw the architecture diagram of every product the company has. **Every one of them now has an arrow to this service, on the path of every request.**

So consider the sentence in the step's title, literally. **If authorization is down, nobody can open a document, watch a video, see a calendar or load an admin page.** We have built something whose outage is the outage of everything. The last step is about deserving that position.

### Run it everywhere

- **Check servers and read replicas of the tuple data in every region**, several zones in each. A check must never need another region in the normal case, and losing a region must leave the others fully working
- **Writes are less critical.** If sharing a document fails for ten minutes, that is an incident. If *opening* documents fails for ten minutes, that is a headline. **So design for reads to survive the loss of the write path**
- Capacity for a region's traffic **plus a neighbour's**, because failover sends it there

The paper reports more than three years of operation at **availability above 99.999%**, which is under six minutes of failure a year. That is the class of target.

### Contain the expensive questions

A service used by hundreds of teams will receive every kind of query, including terrible ones. One team ships a feature that checks **a 2-million-member group, with no index, on every keystroke.** It must not take out checks for everybody else.

| Protection | Stops |
|---|---|
| **A deadline on every check** | One slow graph walk holding resources indefinitely |
| **Depth and fan-out limits** | Pathological group structures |
| **Per-client quotas** | One product's bug consuming the fleet |
| **Hot-spot caching and coalescing** | A viral document causing a storm of identical checks |
| **Isolated pools for batch callers** | An overnight audit job delaying interactive clicks |

### Decide how to fail, in advance

Sometimes a check will not complete: a timeout, a partition. **The calling code gets an exception, and it has to do something.** If that is not decided deliberately, it is decided by whichever `except` block a developer wrote at 6 pm.

The two options are to **fail closed**, deny, or to **fail open**, allow. And the right answer depends on the action:

| Action | If the check cannot be completed |
|---|---|
| View payroll data | **Deny** |
| Delete a project | **Deny** |
| Change who has access | **Deny** |
| Show a public help page | Allow. It did not need a check at all |
| Keep playing a video already playing | **Continue**, and re-check shortly |

The default is **closed.** Anything looser is an explicit, reviewed decision for a specific action.

```python
def require(user, perm, obj):
    try:
        ok = authz.check(obj, perm, user, timeout=0.2)
    except (Timeout, Unavailable):
        metrics.incr("authz.unavailable", perm=perm)
        raise Forbidden("Can't verify access right now")
    if not ok:
        raise Forbidden()
```

Note that the metric distinguishes **"we said no"** from **"we could not tell."** On a dashboard, a spike in the second is an incident and a spike in the first might be an attack. They should not be one number.

### The change that keeps engineers awake

And now the callout, which is about the most likely way for this system to cause a disaster. It is not a machine failing. **It is somebody editing the schema.**

```diff
  definition doc {
-   permission view = owner + viewer + parent->view
+   permission view = owner + viewer
  }
```

One deleted clause. It deploys in seconds, and **millions of people lose access to every document they could see only through a folder.** The opposite typo, a clause added that is too broad, is worse: **it silently grants access to millions of documents, and produces no error of any kind.** Nobody files a ticket saying "I can suddenly read the CEO's notes."

So a rule change is treated as the riskiest kind of deploy:

1. **Tests**: assertions that live with the schema. *Bo can view X. Bo cannot view Y*
2. **Shadow it.** Evaluate real production checks against **both** the old and the new rules, serve the old answer and **record every check where they differ**
3. **Read the differences.** *"0.3% of checks flip from deny to allow"* is a sentence that stops a launch
4. **Roll out gradually**, to a small share of traffic, then more
5. **Keep revert to one action**, taking effect in seconds

Shadow comparison is the one to emphasise. **For a system whose worst bugs are silent, the only way to know what a change does is to measure it on real questions before it answers any.**

### And be able to say why

A last requirement that appears the first week it is live. Support asks: *"why can Bo see this?"* An auditor asks: *"who could read this file on 3 March?"* So the service offers an **explain** operation, which returns the path of tuples that produced a yes, and keeps a **history of tuple changes**, which answers questions about the past.

### The whole answer, in one minute

> "Permissions are relationship tuples in a globally consistent store, with a per-type schema for inheritance. A check is a parallel, short-circuiting graph evaluation, cached per snapshot, with large groups flattened into an index maintained from the changelog. To avoid the new enemy problem, content stores a consistency token and checks require a snapshot at least that fresh. Listing uses a search index for candidates and re-checks what's displayed. It runs in every region, fails closed, and schema changes are shadowed against production traffic before rollout."

### Reading the diagram

The complete system. Cross out one region and narrate a click. Cross out the changelog and narrate a click. Cross out the check servers everywhere and narrate a click. **The three answers should be very different**, and the third is why this step exists.

### What an interviewer will push on

*"This service is on the critical path of every request. How do you keep it from taking down the company?"* Regional read replicas so checks don't depend on the write path or other regions, deadlines, limits and per-client quotas, a deliberate fail-closed policy and shadow testing for rule changes, since a bad rule is more likely than a bad machine and can fail silently.

> **New words**
> - **Fail closed / fail open:** denying / allowing when a decision cannot be made.
> - **Shadow evaluation:** running a new version on real traffic alongside the current one and comparing results without using them.

### Check yourself

**1. A check for "may this user delete the production project?" times out. What should happen?**
The action is denied, and the failure is recorded as an availability problem, distinct from a normal denial.

**2. Why is a rule change that accidentally grants too much access especially dangerous?**
It produces no errors and no complaints. It may go unnoticed for a long time, so it has to be caught before rollout by comparing its decisions with the old ones.

**3. Which should keep working if the tuple store cannot accept writes for an hour?**
Permission checks, served from replicas and caches. Sharing and revoking are unavailable until writes return.
