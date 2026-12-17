## 1
### Start with the situation, and leave the theorem for later

CAP is often taught as three letters to memorise, which is why so many people can recite it and so few can use it. We will do it the other way round: build a small system, break it, and notice what we are forced to decide. The theorem will turn out to be a description of that moment.

### The system

An online shop has customers in Europe and support staff in the United States. Waiting for a transatlantic round trip on every click would be miserable, so the shop keeps **a copy of its customer records in both places.**

- Priya, in Berlin, talks to the **EU replica**, a few milliseconds away.
- Sam, on the support team in New York, talks to the **US replica**, a few milliseconds away.
- A link between the two regions carries every change from one copy to the other.

### A normal day

Priya is moving house. Follow her change.

1. At 10:00:00 she sets her delivery address to **Munich**. The EU replica stores it.
2. The change is sent across the Atlantic. That takes about 80 ms.
3. At 10:00:00.080 the US replica stores it too.
4. At 10:00:05 Sam opens her record in New York and sees **Munich**.

Everybody is happy. There are two copies, they agree, and both users got fast responses. **Nothing in this lesson is a problem yet.**

### Name the two things we are enjoying

There are two properties here that feel like one thing, because today we have both.

**Consistency.** Whichever copy you ask, you get the same, latest answer. Sam sees Munich because Priya wrote Munich. In other words, the system behaves *as if there were only one copy.*

**Availability.** Every request gets a real answer. Sam opened the record and got the record. He was not told "try again later".

Both sound like things you would simply always want. The lesson is that **there is a situation in which you cannot have both**, and the next step creates it.

### A warning about the word "consistency"

It is one of the most overloaded words in computing. The C in **ACID** means that a transaction leaves the data satisfying your rules, such as no negative stock. The C in **CAP** means that replicas appear as a single up-to-date copy. They are unrelated ideas that share a word. In this lesson it always means the second.

### Why have two copies at all?

It is worth asking, since the trouble is caused by the second copy. Two reasons:

- **Latency.** Light takes time. A user near their data is served in milliseconds.
- **Survival.** If one region loses power, the other still has the records.

These are good reasons, and they mean that for many systems "just keep one copy" is not on the table. So the problem that follows is one you accept on purpose.

### Reading the diagram

Two regions, each with a replica and a local user. Between the replicas is the link that keeps them in step. Every interesting thing in this lesson happens to that one line.

### What an interviewer will push on

*"What does consistency mean in CAP?"* Answer in one plain sentence: every read sees the most recent completed write, as though there were a single copy of the data. The formal name is linearizability. Then, if it helps, distinguish it from the C in ACID.

> **New words**
> - **Replica:** a copy of the same data held on another machine or in another place.
> - **Region:** a geographic location where a company runs its servers.
> - **Consistency (in CAP):** all clients see the same, most recent value, as if there were one copy.
> - **Availability (in CAP):** every request to a working node receives a non-error response.
> - **Linearizability:** the formal name for that "as if one copy" behaviour.

### Check yourself

**1. A user writes a value in region A and immediately reads the old value in region B. Which property is being violated?**
Consistency. The system did answer, so it was available. The answer was not the latest.

**2. A request to region B returns "service unavailable, please retry". Which property is being given up?**
Availability.

## 2
### 14:05, a cable is cut

A fishing trawler drags its anchor over an undersea cable. Or, far more often, something mundane: someone pushes a bad router configuration, a certificate expires, a switch fails. The result is the same.

**The EU region is up. The US region is up. They cannot talk to each other.**

This is called a **network partition**, and it is worth being precise about how odd it is. Nothing has crashed. Both databases are healthy. Both can reach their own users perfectly. The only thing missing is the line between them.

### Now Priya changes her address

At 14:06 she realises she typed the wrong city. She changes it from Munich to **Hamburg**.

1. Her request reaches the EU replica, which is working fine.
2. The EU replica would normally send the change to the US.
3. **It cannot.**

And at 14:07, Sam in New York opens her record, because a parcel is about to be dispatched and he needs to print the label. The US replica is also working fine. It has her address. **It has Munich.**

### Stop and take the machine's point of view

You are the US replica. A request has arrived asking for Priya's address. What do you know?

- You have the value Munich.
- You have not heard from the EU for two minutes.

What you do **not** know:

- Whether Priya has changed anything in those two minutes.
- Whether the EU region has burned down, or is perfectly fine and serving her right now.
- Whether this will last three seconds or three hours.

**And you have no way to find out.** Any method of checking would use the link that is broken. This is the heart of the problem: from inside, "the other side is dead" and "the other side is fine but unreachable" look identical. Both are silence.

### You have exactly two moves

Sam is waiting. You must do something.

**Move 1: answer "Munich".**
Sam gets a fast reply and prints the label. The parcel goes to Munich. Priya lives in Hamburg now. You were **available**, and you were **not consistent**.

**Move 2: answer "I can't safely tell you that right now."**
Sam gets an error. He cannot dispatch the parcel until the link is back. You told him nothing false. You were **consistent**, and you were **not available**.

Try to invent a third move. Wait for the link to return? That is move 2, more slowly. Guess? That is move 1. Ask another machine? Which one, over what? **There is no third move.**

### That is the CAP theorem

You have just derived it. In words:

> When a network **P**artition happens, a replicated system must give up either **C**onsistency or **A**vailability for some requests.

Eric Brewer proposed it in 2000, and Gilbert and Lynch proved it in 2002. The proof is essentially the paragraph you just read.

### "Then design a system with no partitions"

You cannot. Networks between machines fail, and between continents they fail regularly. Even inside one data centre, a switch can fail, and a machine that freezes for 30 seconds in a garbage collection pause is, to everyone else, indistinguishable from a partition.

This is why the common phrasing "pick two of the three" is misleading. **P is not something you pick.** It happens to you. The choice is only between C and A, and only when it does.

### Reading the diagram

The same two regions, with a cross through the link between them. The EU replica and the US replica hold different values for the same record. Neither box is red: both are healthy. That is what makes a partition different from a crash.

### What an interviewer will push on

*"Can't a system be CA?"* Only if it is not distributed, or if you are willing to say nothing about what it does during a partition. A single Postgres on one machine has no replica link to lose. The moment data is replicated over a network, the choice exists.

> **New words**
> - **Network partition:** a failure in which groups of machines are running but cannot communicate with each other.
> - **CAP theorem:** during a network partition, a replicated system cannot provide both consistency and availability.

### Check yourself

**1. A replica has received nothing from its peer for 60 seconds. Can it conclude that the peer has crashed?**
No. The peer may be healthy and serving users. A crash and a broken link look the same from outside.

**2. Why is "pick any two of C, A and P" a misleading summary?**
Partitions are not optional. The actual choice is between consistency and availability while a partition is happening.

## 3
### Two reasonable companies, two opposite choices

Since there are two moves, systems divide by which one they make. Both choices are correct, for somebody. Let us see each at its best and at its worst.

### CP: rather silent than wrong

A CP system, during a partition, **refuses requests it cannot answer safely.** Typically the side that can still reach a majority of replicas carries on, and the other side stops.

Play the afternoon again:

- The EU side holds the majority. Priya changes her address to Hamburg. **It works.**
- Sam in the US asks for her address. The US side knows it is cut off from the majority. It replies: **"temporarily unavailable."**
- At 15:20 the link returns. The US replica catches up. Sam asks again and gets **Hamburg**.

**What it cost:** Sam could not work for 75 minutes. **What it saved:** a parcel was not sent to the wrong city, and there is nothing to clean up.

*Examples of this behaviour:* etcd and ZooKeeper, Google Spanner, most systems built on Raft.

### AP: rather wrong than silent

An AP system, during a partition, **keeps answering on both sides** and sorts out the differences afterwards.

The same afternoon:

- Priya changes her address to Hamburg in the EU. **It works.**
- Sam asks in the US. **He gets Munich**, instantly. He prints the label.
- Sam, noticing a typo in her surname while he is there, fixes that. **That works too**, on the US copy.
- At 15:20 the link returns, and the two copies have to be merged.

**What it bought:** nobody was blocked for a second. **What it cost:** a parcel is on its way to Munich, and now there is a second problem.

*Examples of this behaviour:* Cassandra and DynamoDB in their default read modes, DNS.

### The part AP beginners forget: merging

"Reconcile later" hides real work. When the link returns, the system is holding:

```
EU copy:  name = "Priya Sharma"   address = Hamburg
US copy:  name = "Priya Sharmaa"  address = Munich
```

Well, what is the answer? Common strategies:

| Strategy | What it does | What can go wrong |
|---|---|---|
| Last write wins | Keep the whole record with the newest timestamp | **One of the two edits silently disappears.** And clocks disagree about "newest" |
| Merge per field | Newest value for each field separately | Works here. Fails when fields depend on each other, like city and postcode |
| Data types that merge | Counters and sets designed so that any merge order gives the same result (CRDTs) | Only fits certain kinds of data |
| Ask the application or the user | Keep both and let someone decide | More code, and a worse experience |

If you choose AP, **choosing how conflicts are resolved is part of the design.** Saying "it's eventually consistent" and stopping there is the classic incomplete answer.

### How to choose

One question settles most cases:

> **Which is worse here: an error message, or a wrong answer?**

| Feature | Error message means | Wrong answer means | Choose |
|---|---|---|---|
| Withdraw money | "Try again later" | The same ₹10,000 is withdrawn twice | **CP** |
| Book seat 14C | "Try again later" | Two passengers, one seat | **CP** |
| Show like count | A broken-looking page | It says 4,812 and not 4,815 | **AP** |
| Add item to cart | **A lost sale** | An item they removed reappears | **AP** |
| Who holds this lock? | A job waits | Two jobs both run | **CP** |

A useful pattern in the table: **if the wrong answer can be apologised for later, lean AP. If it cannot be undone, lean CP.**

### CAP is a behaviour, not a brand

People label databases "a CP database" or "an AP database". It is a rough shorthand. Many stores let you choose per request, and behaviour depends on configuration. DynamoDB offers strongly consistent and eventually consistent reads. Cassandra lets each query say how many replicas must answer. What matters is **what your system does, for this operation, while the link is down.**

### Reading the diagram

The partition again, with a new box: what each choice does during it. Point at Sam and say what appears on his screen under CP, then under AP. If you can do that, you understand the theorem.

### What an interviewer will push on

*"You chose AP for the shopping cart. Priya deletes an item during the partition and after the merge it is back. Explain."* The merge combined the items from both copies, and one copy had never heard of the delete, so from its point of view the item still belonged. The fix is to record deletions explicitly, as tombstones, so that a merge can tell "removed" apart from "never seen".

> **New words**
> - **CP:** a system that, during a partition, refuses some requests to keep answers correct.
> - **AP:** a system that, during a partition, keeps answering and may return stale or conflicting data.
> - **Eventual consistency:** replicas may differ for a while and will converge once they can communicate and writes stop.
> - **Last write wins:** resolving a conflict by keeping the version with the latest timestamp.
> - **Majority (quorum):** more than half of the replicas.

### Check yourself

**1. A ticketing system must never sell one seat twice. During a partition, should the cut-off region keep selling?**
No. That is a CP case. A double sale cannot be quietly undone.

**2. Two replicas accepted different edits to the same record and the system uses last write wins. What is the risk?**
One of the edits is discarded without anyone being told.

## 4
### The part of the story CAP leaves out

CAP tells you what happens when the link is broken. But on most days, for most hours, **the link is fine.** Does that mean that on those days we get consistency for free?

Do the arithmetic and see.

### A perfectly healthy Tuesday

No partition. EU and US, connected, 80 ms apart. Priya saves her new address, and we want a guarantee: **the moment she is told "saved", anyone anywhere will see Hamburg.**

What must happen?

1. The EU replica receives her change. **2 ms.**
2. It sends it to the US replica. **40 ms** to get there.
3. The US replica stores it and confirms. **40 ms** to come back.
4. **Only now** can we tell Priya "saved".

Her Save button took **82 ms**. Nothing is broken. That is simply what the guarantee costs, because we could not answer her until the far side had the data.

The alternative:

1. The EU replica receives her change and tells her **"saved"**. **2 ms.**
2. It sends the change to the US in the background.
3. For the next 40 ms or so, Sam can read Munich.

Forty times faster, and briefly inconsistent. **Both options exist on a day when nothing is wrong.**

### That is PACELC

Daniel Abadi gave this observation a name in 2010. Read it as a sentence:

> **If** there is a **P**artition, choose between **A**vailability and **C**onsistency. **E**lse, choose between **L**atency and **C**onsistency.

The first half is CAP. The second half is the trade you are making **every second of every ordinary day**, which is why it usually matters more.

### Put numbers on it

The price of the strong guarantee is one round trip to wherever the other copies are. So it is set by geography:

| Other copy is | Round trip | Write without waiting | Write that waits |
|---|---|---|---|
| Same data centre | 0.5 ms | 2 ms | 2.5 ms |
| Another zone, same city | 2 ms | 2 ms | 4 ms |
| Across the Atlantic | 80 ms | 2 ms | **82 ms** |
| Europe to Australia | 280 ms | 2 ms | **282 ms** |

Read down the last column. **Between zones, strong consistency is nearly free. Between continents, it is very expensive.** That single observation explains a lot of real architecture: companies replicate synchronously across zones in one region and asynchronously to other regions.

### It compounds

One write at 82 ms sounds survivable. But a checkout might do six dependent writes: reserve stock, create the order, record payment, and so on. **6 × 82 ms is half a second**, spent purely on waiting for another continent. So a design decision made per write shows up as a product problem per page.

### Four combinations

PACELC gives a system two letters for each half:

| | Partition: | Otherwise: | Example of the style |
|---|---|---|---|
| **PA/EL** | Stay available | Stay fast | Cassandra or DynamoDB with default settings |
| **PC/EC** | Stay consistent | Stay consistent, pay the latency | Spanner, etcd |
| **PA/EC** | Stay available | Consistent while healthy | Some configurations of MongoDB are described this way |
| **PC/EL** | Stay consistent | Fast while healthy | Rarer, used in a few research and specialised systems |

Do not memorise the table. Remember the first two rows as the two personalities, and that you can mix.

### Ways to pay less

Once the trade is visible, there are some good engineering moves:

- **Wait for a majority and not for everyone.** With replicas in Frankfurt, Paris and Virginia, a write can commit as soon as Frankfurt and Paris have it, about 10 ms, without waiting for Virginia.
- **Give each record a home region.** Priya's data is led from Europe, so her writes are local. Only the occasional read from far away pays.
- **Be strong only where it matters.** The payment waits. The "recently viewed" list does not.

### Reading the diagram

Same two regions, no partition this time in your imagination, and the same arrow between them. Now read that arrow as a price tag: it is 80 ms long, and every write that insists on consistency has to travel along it and back before the user sees "saved".

### What an interviewer will push on

*"Your multi-region design is strongly consistent. Product complains that saving a draft takes 300 ms."* Name the cause, a cross-region round trip in the write path, and separate the requirements: a draft only needs to be durable locally and visible to its author, so it can commit in the home region and replicate asynchronously. Publishing can keep the stronger guarantee.

> **New words**
> - **PACELC:** if partitioned, choose availability or consistency. Else, choose latency or consistency.
> - **Synchronous replication:** waiting for other replicas to confirm before acknowledging a write.
> - **Asynchronous replication:** acknowledging first and sending to other replicas afterwards.
> - **Home region:** the region that leads writes for a particular piece of data.

### Check yourself

**1. Replicas are in two regions 150 ms apart. A write must be on both before it is acknowledged. What is the minimum write latency?**
About 150 ms, one round trip, even with no failures at all.

**2. In PACELC, what is traded when the network is healthy?**
Latency against consistency.

## 5
### The mistake is choosing once

After four steps it is tempting to ask: so, is our shop CP or AP? That question has no good answer, because **the shop is not one thing.** Look at what it stores.

### Go through one product page

Priya opens a pair of headphones and buys them. Count the different pieces of data involved, and ask of each: *what would the user experience if this were a few seconds stale?*

| Data | If it is 5 seconds stale | Needs | 
|---|---|---|
| Product photos and description | Nobody will ever know | Fast, stale is fine |
| Review count, 2,318 | It should say 2,319. Who cares | Fast, stale is fine |
| "Only 3 left!" on the page | It might say 3 when there are 2. Acceptable for display | Fast, stale is fine |
| Priya's own cart | **She adds an item and it is missing.** Annoying | Read your own writes |
| The stock check when she presses Buy | **We sell the last pair twice** | Strong |
| Her payment | **She is charged twice** | Strong |
| Her order history afterwards | **She paid and sees no order, so she orders again** | Read your own writes |

One page. Seven pieces of data. **Three different answers.** Notice in particular rows 3 and 5: it is *the same number*, stock, and it needs weak consistency when displayed and strong consistency when it is used to make a decision.

### There is a spectrum, not a switch

That table used a phrase from between the two extremes. It is worth knowing the handful of useful points on the line:

| Guarantee | The promise | Costs |
|---|---|---|
| **Eventual** | Copies will agree at some point | Almost nothing |
| **Monotonic reads** | You will not see time go backwards | Very little, e.g. pinning a user to a replica |
| **Read your own writes** | You see your own changes immediately | A little routing |
| **Causal** | You never see a reply before the message it answers | Tracking dependencies |
| **Strong (linearizable)** | Everyone sees the latest write, immediately | A coordination round trip, and unavailability in a partition |

Most "we need consistency" complaints from users are really requests for **read your own writes**, which is far cheaper than making everything strong.

### One system, several paths

So a realistic design routes by operation:

```python
def product_page(pid):
    return replica.get_product(pid)         # eventual

def my_orders(user):
    return read_your_writes(user)           # session

def buy(user, pid):
    with leader.transaction() as tx:        # strong
        stock = tx.lock_stock(pid)
        if stock < 1:
            raise SoldOut()
        tx.decrement(pid)
        tx.create_order(user, pid)
```

Three functions in the same service, each with the guarantee its job requires. The first can survive a partition untouched. The last will refuse to run if it cannot reach the leader, **which is exactly what you want it to do.**

### The sentence that scores points

In an interview, avoid announcing letters. *"I'd choose AP"* tells the interviewer almost nothing. **Describe the anomaly and who sees it.**

Compare:

> Weak: "This needs to be highly available so I'll use an AP database."

> Strong: "Browsing can read from a local replica. The cost is that a price change takes a second or two to appear, which is fine. Checkout takes a lock on the leader, so during a regional partition, users in the cut-off region can browse and not buy. I think that's the right failure, because the alternative is overselling."

The second answer names the operation, the guarantee, what a user will experience, and why that is acceptable. It also shows you have decided **how the system fails**, which is the real content of CAP.

### A four-step method you can reuse

1. **List the operations**, not the tables.
2. **For each, ask what breaks if the answer is stale**, or if two copies both accept a write.
3. **Give it the weakest guarantee that avoids the unacceptable outcome.**
4. **Say what the user sees during a partition**, for the important ones.

### Where even this is not enough

Some rules span regions and admit no local shortcut: "this username is unique worldwide" needs coordination at the moment of claiming it. And some are better solved by changing the product: an airline overbooks on purpose and compensates the occasional passenger, which is an AP choice made by the business and paid for with vouchers. **Sometimes the best consistency mechanism is an apology policy.** It is worth raising in a senior interview.

### Reading the diagram

The same two regions for the last time. In your head, send three requests at it: view a product, view my orders, press Buy. Decide for each whether the arrow between regions needs to be used before answering. You should get no, sort of, and yes.

### What an interviewer will push on

*"Design the consistency model for a chat app."* Apply the method aloud: sending a message needs read-your-writes for the sender, messages within one conversation need a consistent order, typing indicators and online status can be eventual and even lost, and unread counts can lag. Four guarantees in one product, each with a reason.

> **New words**
> - **Causal consistency:** operations that depend on each other are seen by everyone in the same order.
> - **Session guarantee:** a promise made to one user's session, such as read-your-writes, and not to all clients.
> - **Anomaly:** an outcome a user can observe that would be impossible if there were one up-to-date copy.

### Check yourself

**1. A social app must show your own new post to you immediately and may show it to others a few seconds later. What is the guarantee called?**
Read-your-writes consistency.

**2. Why can the same stock number be read from a replica on the product page and not at checkout?**
On the page it is only displayed, so staleness is harmless. At checkout it decides whether a write is allowed, and a stale value can oversell.

**3. Improve this interview answer: "I'll make it eventually consistent."**
Name the operation, the anomaly and why it is acceptable. For example: "Like counts are read from local replicas, so two users may see numbers a few apart for a second or two, which nobody is harmed by."
