## 1
### Two questions that lead to the same answer

You run an app on one database server. One morning you ask yourself two questions.

**"What happens if this machine's disk dies?"** Every customer record is on it. The honest answer is that you restore last night's backup, which takes four hours, and everything since midnight is gone.

**"What happens when reads triple?"** It is already at 70% CPU serving pages. One machine can only answer so many questions a second.

Both problems have the same solution: **keep a second and third copy of the database, on other machines, continuously up to date.** That is replication.

### How it works: a stream of changes

The naive idea is to copy the whole database across every few minutes. That would be hopeless for a 500 GB database. The real idea is much cheaper.

Every serious database already keeps a log of each change it makes, for crash recovery:

```
#88101  insert orders id=5512 total=4000
#88102  update products id=42 stock=6
#88103  update users id=7 city='Pune'
```

So one machine is made the **leader**. All writes go to it. And it streams that log, line by line, to the other machines, the **followers**. Each follower starts from a copy of the data and then **applies the same changes in the same order.**

If you and I start with identical notebooks, and I read you every edit I make, in order, and you make each one, our notebooks stay identical. That is the whole mechanism.

### Follow a write and a read

1. Priya changes her city to Pune. The app sends the write to the **leader**.
2. The leader applies it, appends `#88103` to its log, and replies "saved".
3. Within milliseconds, `#88103` arrives at followers 1, 2 and 3. Each applies it.
4. A minute later, Rahul views Priya's profile. The app sends this read to **follower 2**, which answers "Pune". The leader was not involved.

So the rule for the app is simple: **writes go to the leader, reads can go anywhere.**

### What this bought

- **Read capacity.** If each machine can serve 10,000 reads a second, three followers give you 30,000, without touching the leader.
- **Survival.** If the leader's disk dies, three machines hold the data, one of which can take over in seconds or minutes and not four hours.
- **A safe place for heavy work.** The analyst's 20-minute report can run against a follower without slowing checkout.
- **Closeness.** A follower in Singapore can answer reads for users in Singapore.

### What it did not buy

Two things, and both are common interview traps.

- **It does not scale writes.** Every follower applies every write. If the leader takes 8,000 writes a second, so does each follower. Adding followers does nothing for write load. That needs sharding, a later lesson.
- **It is not a backup.** If someone runs `DELETE FROM users` with no `WHERE`, that change is faithfully streamed to every follower within milliseconds. **You now have four empty copies.** You still need backups you can restore from a point in the past.

### This shape has a name

One leader, many followers: **leader-follower** replication, also called primary-replica. It is what Postgres and MySQL do by default, and it is the one to assume in an interview unless there is a reason not to. There are two others worth recognising: **multi-leader**, where several machines accept writes and must resolve conflicts, and **leaderless**, where the client writes to several machines at once, as in Cassandra.

### Reading the diagram

The app on the left sends writes to the leader and reads to the followers. The leader sends its change log to all three. At the top: 30,000 reads a second, and a **lag** of 20 ms. That small number, how far behind the followers are, causes most of the trouble in this lesson.

> **New words**
> - **Replication:** keeping copies of the same data on several machines.
> - **Leader (primary):** the machine that accepts writes.
> - **Follower (replica):** a machine that applies the leader's changes and can serve reads.
> - **Change log:** the ordered record of every modification, which is streamed to followers.
> - **Lag:** how far behind the leader a follower currently is.

### Check yourself

**1. Your leader is at 95% CPU because of writes. Will adding two read replicas help?**
Hardly. Every replica applies every write, and the leader still takes them all. Replicas help when reads are the load.

**2. Why is a replica not a substitute for a backup?**
Mistakes and corruption replicate too. A bad `DELETE` reaches every replica in milliseconds. A backup lets you go back to before it.

## 2
### A bug report

> *"I changed my display name from 'priya_123' to 'Priya F.' and hit Save. It said saved. The page reloaded and it still says priya_123. I did it again, same thing. Then I made tea, came back, and it's right. Is your site broken?"*

Nothing is broken. Every component did its job. Let us see how.

### Frame by frame

The key word is **asynchronous**. When the leader receives a write, it commits it and replies "saved" **immediately**, and sends the change to followers **afterwards**. It does not wait for them.

| Time | What happens | Leader says | Follower 2 says |
|---|---|---|---|
| 0 ms | Priya clicks Save | priya_123 | priya_123 |
| 5 ms | Leader commits and replies "saved" | **Priya F.** | priya_123 |
| 40 ms | Her page reloads. The read goes to follower 2 | Priya F. | priya_123 ← **she sees this** |
| 2,500 ms | The change finally reaches follower 2 | Priya F. | **Priya F.** |

At 40 ms, she asked a question of a machine that had not heard the news yet. This gap is called **replication lag**.

### How big is the gap, really?

Usually tiny: a few milliseconds to a few tens of milliseconds. Which is exactly what makes it treacherous, because **it works every time you test it.** Then one of these happens:

- **A burst of writes.** The follower applies changes as fast as it can and falls behind for a while.
- **One huge operation.** A migration updates 20 million rows on the leader. Followers may be minutes behind while they chew through it.
- **A slow query on the follower.** The analyst's report is hogging its disk, so applying changes slows down.
- **A network hiccup** between the machines.

In the step's numbers, lag has gone from 20 ms to **2,500 ms**. Two and a half seconds is an eternity for someone who just clicked Save.

### The three ways users experience it

These have names, and being able to name them is useful in an interview.

**1. "I can't see my own change."** You write, then read from a lagging follower. That is Priya.

**2. "Time went backwards."** You refresh and see a new comment, served by follower 1, which is caught up. You refresh again and the comment is *gone*, because this time follower 3 answered and it is behind. You refresh again and it is back. Users find this far more alarming than plain staleness.

**3. "The answer arrived before the question."** Aisha posts "Anyone free Saturday?" and Rahul replies "Me!". A third person, reading from followers that lag differently, sees "Me!" with no question above it. Effects appear before their causes.

### The dangerous version

Staleness in a display name is embarrassing. Now put a decision on top of the stale read:

```python
balance = replica.query("SELECT balance ...")  # stale!
if balance >= amount:
    leader.execute("UPDATE ... withdraw")
```

The replica says the balance is ₹5,000. The leader knows the user withdrew ₹5,000 half a second ago. **The check passes and they withdraw it twice.** The rule that follows: **a read that decides whether a write is allowed must go to the leader**, ideally inside the same transaction as the write.

### "Why not just wait for the followers before replying?"

It is the obvious fix, and it has a price: every write would be as slow as your slowest follower, and if one follower hangs, all writes hang. That trade-off is real and gets a step of its own, step 5. The next step shows cheaper fixes that target the actual complaint.

### Reading the diagram

Alice, or Priya, on the left with two arrows: 1, her update to the leader, and 2, her reload to the follower. The link from leader to follower is marked as lagging. At the top, lag reads 2,500 ms.

### What an interviewer will push on

*"A user pays for premium and is shown the upgrade page again, so they pay a second time."* Recognise it as read-after-write on a lagging replica. Then give two fixes at different levels: read that user's entitlement from the leader after a purchase, and make the payment endpoint idempotent so that a second attempt cannot charge twice even if the UI is wrong.

> **New words**
> - **Asynchronous replication:** the leader confirms a write before followers have received it.
> - **Replication lag:** the delay between a change on the leader and that change being visible on a follower.
> - **Stale read:** a read that returns a value older than the latest write.
> - **Idempotent:** safe to perform more than once, with the same effect as doing it once.

### Check yourself

**1. A test creates a record through the API and immediately fetches it. It fails about one run in twenty. Why might that be?**
The write goes to the leader and the fetch to a replica that sometimes has not received it yet.

**2. Which read must never go to a replica: the list of products on the home page, or the stock check immediately before selling the last item?**
The stock check. A decision to write is being made from it.

## 3
### Look at the complaints precisely

It is tempting to conclude that replicas are broken and everything should read from the leader. That would throw away the read capacity we built them for.

Look again at what people actually complained about. Nobody minded that *someone else's* display name was two seconds old. **They minded not seeing their own change, and they minded time going backwards.** Those are narrow problems, and each has a narrow fix.

### Fix 1: read your own writes

The promise: **after you change something, you will see your change.** Other people may see it a moment later, which is fine.

The simplest implementation is a timer. When a user writes, remember it, and send that user's reads to the leader for a few seconds.

```python
def save_profile(user, data):
    leader.update(user.id, data)
    redis.set(f"wrote:{user.id}", 1, ex=5)

def db_for_reading(user):
    if redis.exists(f"wrote:{user.id}"):
        return leader
    return random.choice(replicas)
```

Replay Priya's afternoon. She saves. For the next 5 seconds *her* reads go to the leader, so the reload says "Priya F.". Everybody else keeps reading from replicas. After 5 seconds she rejoins them.

What does it cost the leader? Only reads from people who wrote in the last 5 seconds, typically a small share. In the step's numbers, replica reads dropped from 30,000 to 29,000.

The weakness: 5 seconds is a guess. If lag is ever 8 seconds, the bug is back.

### Fix 2: read your own writes, precisely

The more exact version does not guess. Remember that every change has a position in the log. So:

1. When the leader commits Priya's write, it returns the position: **#88103**.
2. The app keeps that in her session.
3. On her next read, the app asks a replica: **"have you applied up to #88103?"**
4. If yes, read from it. If not, try another replica, wait a moment, or fall back to the leader.

This is correct however bad the lag gets, and it uses replicas the instant they are safe to use. It costs more plumbing. Postgres exposes these positions as LSNs, log sequence numbers.

### Fix 3: monotonic reads

Now the other complaint, the comment that appears, disappears and reappears. That happened because consecutive refreshes hit **different** replicas with different amounts of lag.

The promise here: **you will never see older data than you have already seen.** And the fix is almost embarrassingly simple. **Always send the same user to the same replica.**

```python
def replica_for(user):
    return replicas[hash(user.id) % len(replicas)]
```

That replica may be behind. But it only ever moves forward, so what this user sees only ever moves forward. (If that replica dies, they are moved to another, and might jump once.)

### Fix 4: keep related things together

For "the reply appeared before the question", the fix is to make sure both are read from the same place, so that both reflect the same moment. A conversation is read from one replica, or one partition, so its messages arrive in order.

### Match the fix to the screen

The real skill is noticing that **different screens need different guarantees.**

| Screen | How stale may it be? | Read from |
|---|---|---|
| Home page best sellers | A minute is fine | Any replica, or a cache |
| My profile, just after I edited it | Not at all, for me | Leader, or a caught-up replica |
| Comments under a post | A little, but never backwards | The same replica each time |
| "Is this seat still free?" before booking | **Not at all** | Leader, inside the transaction |
| Yesterday's sales report | Hours are fine | A dedicated replica |

In an interview, walking through two or three rows of a table like this is far stronger than saying "I'd use read replicas".

### Reading the diagram

Alice, who wrote two seconds ago, is now routed to the leader. Other users continue to read from the follower, lag and all. The change at the bottom says it in one line: route a user's reads to the leader for 5 seconds after their write.

### What an interviewer will push on

*"Your read-your-writes fix works on the website. A user edits on their laptop and looks at their phone. Now what?"* If the marker was stored in a browser cookie, the phone does not have it. It has to be keyed by **user** and kept server-side, as in the Redis example. Spotting that the guarantee is about a person and not about a device is the point.

> **New words**
> - **Read-your-writes consistency:** a guarantee that a user sees the effects of their own earlier writes.
> - **Monotonic reads:** a guarantee that successive reads by a user never return older data than a previous read.
> - **Log sequence number (LSN):** the position of a change in the database's log, usable to check how far a replica has caught up.

### Check yourself

**1. A user sees 12 likes, refreshes and sees 9, refreshes and sees 12. Which guarantee is missing and what is a cheap fix?**
Monotonic reads. Pin the user to one replica.

**2. Why not simply send all reads from logged-in users to the leader?**
Logged-in users may be most of your traffic, so you would lose the read scaling the replicas exist to provide. Only the users who wrote recently need it.

## 4
### 2:47 am

The leader's disk controller fails. The machine is gone. Writes are failing, and customers are seeing errors at checkout.

We have three followers with copies of the data. It feels as though the hard part is done. This step is about why it is not: **promoting a follower safely involves four decisions, and each can go wrong.**

### Decision 1: is it actually dead?

The first evidence is that the leader has stopped responding. But "not responding" is also what a leader looks like when it is busy for 20 seconds, or when a network cable to *it* is faulty.

- **Declare it dead too quickly**, and a brief hiccup triggers a disruptive failover that was not needed.
- **Wait too long**, and customers cannot check out for that whole time.

A typical setting is somewhere around 10 to 30 seconds of failed checks, ideally confirmed from more than one place.

### Decision 2: who takes over?

The followers are not necessarily equal. Look at how far each had got when the leader died:

```
follower 1   applied up to #88,190
follower 2   applied up to #88,204   ← most up to date
follower 3   applied up to #87,950
```

Promote **follower 2**. Promoting follower 3 would throw away 254 changes that the others have.

### Decision 3: what about the writes nobody received?

Now the uncomfortable one. Suppose the old leader had committed up to **#88,220** before it died. Changes 88,205 to 88,220 had not been sent to *any* follower yet.

Those 16 changes are **lost.** And for every one of them, the leader had already replied "saved". Somewhere there is a customer with an order confirmation on their screen, for an order that does not exist.

This is the real price of asynchronous replication, and it has a name: the **RPO**, recovery point objective, meaning *how much recent data you can afford to lose.* At the top of this step it says about one second of writes. Whether that is acceptable is a business question: for likes, obviously. For payments, no.

### Decision 4: how do we stop the old leader coming back?

This is the one that causes the worst incidents. Follow it.

1. The old leader was not dead. It had frozen for 40 seconds.
2. In that time, we promoted follower 2. It is now accepting orders.
3. **The old leader unfreezes.** Nobody told it anything. As far as it knows, it is the leader.
4. Some app servers still have connections to it. **It accepts their writes.**

There are now two leaders, each accepting different orders, each handing out order number 5513 to a different customer. This is **split brain**, and untangling two diverged databases by hand can take days.

The defence is called **fencing**: before or while promoting, make it impossible for the old leader to do harm. That might mean cutting its power, revoking its access to storage, or giving each leadership term a number and having everything reject writes from an older number.

```
if request.term < current_term:
    reject("you are not the leader any more")
```

### Putting it in order

A safe failover, start to finish:

1. Detect: several failed checks, from more than one observer
2. **Fence** the old leader
3. Choose the most up-to-date follower
4. Promote it
5. Point the app at it
6. Point the other followers at it
7. Later: investigate, and rebuild the old machine as a follower

And the time it takes, start to finish, is the other number to know: the **RTO**, recovery time objective, meaning *how long you can be down.*

### Automate it or not?

Automatic failover gets you back in a minute at 2:47 am, and can, when it misjudges, cause a split brain by itself. Manual failover is safer and means someone must wake up. Most teams use a **well-tested tool or a managed database** that does this for them. Writing your own failover logic is almost always a mistake.

### Reading the diagram

The old leader is out. The app now sends writes to what was follower 1, promoted, and the remaining follower replicates from it. At the top, read capacity has dropped to 20,000, because one replica became the leader, and RPO reads about one second of writes.

### What an interviewer will push on

*"How do you know your failover works?"* Because you do it on purpose, regularly, in working hours. A failover that has never been exercised usually has something wrong with it: a replica that silently stopped replicating in March, or an app that caches the old address. Teams that take this seriously schedule failover drills.

> **New words**
> - **Failover:** promoting a replica to leader after the leader fails.
> - **Fencing:** preventing a former leader from accepting writes or touching shared data.
> - **Split brain:** two nodes both acting as leader at the same time.
> - **RPO (recovery point objective):** the maximum amount of recent data it is acceptable to lose.
> - **RTO (recovery time objective):** the maximum time it is acceptable to be down.

### Check yourself

**1. After a failover, support finds 40 customers with payment confirmations and no orders in the database. Explain.**
Replication was asynchronous. Those writes were confirmed by the old leader and had not reached the promoted follower when it died.

**2. Why is promoting a new leader without fencing the old one dangerous?**
The old leader may only have been slow. When it recovers it can keep accepting writes, giving two leaders with diverging data.

## 5
### The knob

Everything painful in the last three steps came from one decision: **the leader replies "saved" before any follower has the change.** We can move that decision. There are three settings.

### Setting 1: asynchronous

```
app ── write ──▶ leader
app ◀── saved ── leader          (3 ms)
                 leader ── later ──▶ followers
```

- Writes are fast: about 3 ms.
- A dead or slow follower affects nobody.
- **If the leader dies, recently confirmed writes can be lost.**

### Setting 2: fully synchronous

The leader waits until **every** follower has the change.

```
app ── write ──▶ leader ──▶ follower 1 ✓
                        ──▶ follower 2 ✓
                        ──▶ follower 3 ... (rebooting)
app     (waiting)
```

- No confirmed write can be lost.
- But every write is as slow as the **slowest** follower.
- And look at the picture: follower 3 is rebooting for a routine update, **so no write in the company can complete.** We added machines for availability and made availability worse.

Almost nobody runs this.

### Setting 3: wait for one, or for a majority

The leader waits until **at least one** follower has the change, then replies. The others catch up in their own time.

```
app ── write ──▶ leader ──▶ follower 1 ✓   (+2 ms)
app ◀── saved ── leader
                        ──▶ follower 2     later
                        ──▶ follower 3     later
```

- A confirmed write now exists on **two machines**, so the leader can die without losing it.
- If follower 1 is slow or down, the leader uses another follower's confirmation.
- The cost is one short round trip: writes go from about 3 ms to **5 ms.**

This is **semi-synchronous** replication, and it is the usual answer for data you cannot lose. Its close relative is what systems built on Raft do: wait for a **majority** of nodes, say 2 of 3 or 3 of 5.

### Side by side

| | Write latency | Confirmed writes lost if leader dies | One follower down |
|---|---|---|---|
| Asynchronous | ~3 ms | Possibly seconds' worth | No effect |
| Wait for all | Slowest follower | None | **Writes stop** |
| Wait for one of several | ~5 ms | None | No effect |

Read the bottom row twice. It gets nearly the best of both, which is why it is the default choice.

### Where you put that follower matters enormously

The extra latency is one round trip to whichever follower confirms. So it depends on geography:

| The synchronous follower is in | Extra time per write | Survives |
|---|---|---|
| The same rack | < 1 ms | A disk or machine failing |
| Another zone in the same city | 1 to 2 ms | **A whole data centre failing** |
| Another continent | 100 to 250 ms | A whole region failing |

The middle row is the sweet spot: a separate building with its own power, close enough that nobody notices the wait. Putting the synchronous follower on another continent would add a fifth of a second to **every order your customers place.** A far-away copy for disaster recovery is normally kept **asynchronously**, in addition.

### How to decide, in an interview

Do not start from the technology. Start from two sentences:

1. **"How much data can we lose?"** That is the RPO.
2. **"How long can we be down?"** That is the RTO.

Then the design follows:

> "For payments the RPO is zero, so I'd wait for one replica in another zone before confirming. That adds a couple of milliseconds. The RTO is about a minute, so I'd use automated failover with fencing. For the activity feed, losing a few seconds is fine, so that can replicate asynchronously."

That is a complete answer: two datasets, two requirements, two choices, each with its price.

### A production checklist

Whatever you choose, these are the things that bite:

- [ ] **Alert on replication lag.** A follower that silently stopped replicating a month ago is not a backup plan.
- [ ] **Practise failover.**
- [ ] **Keep real backups** as well, and practise restoring them.
- [ ] **Make sure the followers can carry the load** if one of them becomes the leader and stops serving reads.

### Reading the diagram

Two zones now. The leader is in zone A, and its synchronous follower is in zone B, with the arrow marked "wait for ack". A further follower replicates asynchronously. At the top: lag is back to 20 ms, **RPO is 0**, and write latency has gone from 3 ms to 5 ms. That 2 ms is the price of never losing a confirmed order.

### What an interviewer will push on

*"You wait for one synchronous follower. That follower dies. What should the database do?"* This is the real trade-off with nowhere to hide. Either it picks another follower and continues, or, if none is available, it must choose between **stopping writes**, keeping the zero-loss promise, and **continuing without the promise**, keeping the service up. For payments you may choose to stop. Say which you would pick and why.

> **New words**
> - **Synchronous replication:** the leader waits for a follower to confirm a change before confirming it to the client.
> - **Semi-synchronous replication:** the leader waits for at least one of several followers.
> - **Quorum:** the minimum number of nodes that must agree, often a majority.
> - **Raft:** a widely used algorithm for keeping replicated logs consistent, which commits a change once a majority has it.

### Check yourself

**1. Writes take 4 ms. You make one follower in a region 180 ms away synchronous. What do writes take now?**
About 184 ms, one long round trip added to every write.

**2. Why is "wait for any one of three followers" more available than "wait for all three"?**
With the first, a single slow or dead follower is routed around. With the second, that one follower stops all writes.

**3. State the two questions that decide a replication setup.**
How much recent data can we afford to lose (RPO), and how long can we afford to be down (RTO).
