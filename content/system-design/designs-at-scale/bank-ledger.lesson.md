---
title: "Design: a bank's ledger across several regions"
level: staff
minutes: 31
summary: "A thousand transfers a second. That's nothing. And yet it's one of the hardest designs there is, because not a single cent may appear or disappear, not even while a data centre is burning."
outcomes:
  - Build a ledger with double entries, and explain why nothing's ever changed in it
  - Calculate why a popular account slows down an entire bank
  - Decide what happens when a region fails, and what it costs per transfer
  - Reconcile, so that you find errors before others do
key_points:
  - The balance is a calculation and not a fact. The facts are the entries.
  - Every movement has two sides, and the sum is always zero.
  - The quantity isn't the difficulty. The popular account is.
  - Between losing nothing and answering quickly lie a few tens of milliseconds. Decide that deliberately.
  - Two truths are worse than a brief standstill.
references:
  - {kind: article, title: October 21 post-incident analysis, url: "https://github.blog/news-insights/company-news/oct21-post-incident-analysis/", source: GitHub, minutes: 14, why: "The bad day of this lesson. 43 seconds of broken network, 24 hours of clearing up."}
  - {kind: docs, title: "TigerBeetle: performance", url: "https://docs.tigerbeetle.com/concepts/performance/", source: TigerBeetle, minutes: 5, why: "Why a database for bookings works through batches on a single core."}
  - {kind: docs, title: "TigerBeetle: two-phase transfers", url: "https://docs.tigerbeetle.com/coding/two-phase-transfers/", source: TigerBeetle, minutes: 5, why: "Reserve, then complete or release. The pattern behind every card payment."}
  - {kind: article, title: "Speeding up our balance read time", url: "https://monzo.com/blog/2023/04/28/speeding-up-our-balance-read-time-the-planning-phase", source: Monzo, minutes: 7, why: "What happens if you calculate the balance from the entries, and there are more and more of them."}
  - {kind: article, title: Tolerating full cloud outages with Monzo Stand-in, url: "https://monzo.com/blog/tolerating-full-cloud-outages-with-monzo-stand-in", source: Monzo, minutes: 10, why: "A second, much smaller bank for the worst day, at one percent of the cost."}
  - {kind: video, title: How Monzo tolerates full cloud outages, url: "https://www.youtube.com/watch?v=R79IRXLS0JY", source: LeadDev, minutes: 21, why: "The same thing as a talk, with the considerations behind it."}
interview:
  - q: Do you store the balance or calculate it?
    level: staff
    a: Both, with a clear hierarchy. The entries are the truth, and they're never changed. The balance is a stored intermediate result that's updated in the same transaction, because otherwise each check for sufficient funds would have to add up years of entries. It always says up to which entry it's valid. So it can be recalculated at any time, and a job does exactly that every night for all accounts. If the two differ, the entries are right, and I have a bug that I want to know about.
  - q: A company pays 200,000 salaries at 8 o'clock. What happens?
    level: staff
    a: One account is debited 200,000 times. If each transfer locks the row for that account and has to wait for a confirmation from another region, that's perhaps 20 a second, so nearly three hours. I'd do the debit once as a total into an intermediate account, and then credit in batches of thousands. If that isn't possible, I'd process the account's bookings in groups, so many in one transaction with one confirmation. The recipients aren't a problem, since they're all different.
  - q: Active in one region or in all?
    level: staff
    a: For each account, exactly one region decides at any one time, otherwise two people could spend the same money in two places. Different accounts may live in different regions, so all of them are working. Each entry is only confirmed when a second region has it, which costs a few tens of milliseconds and means that nothing's lost if a region fails. If a region goes, a majority of the others decides who takes over. A region that's lost contact with the majority stops accepting, even though that hurts.
---
You give me ten euros. How many things have happened?

**Two.** You've got ten less, and I've got ten more. If you only write down one of them, ten euros have been created out of nothing, or destroyed.

Merchants worked this out more than five hundred years ago, and called it double-entry bookkeeping. It's perhaps the oldest consistency rule in computer science, only without a computer.

In this lesson, it gets three data centres, fifty million customers, and a digger that cuts through a cable. Ten minutes for you: what may **never** happen in this system? Write that down before you draw a single box.

## 1. What are we building?

The ledger of a bank. The place where it says who owns what.

- **50 million customers**, around two bookings each a day
- Transfer between accounts, reserve an amount (card payment), complete or release it
- Current balance in under **50 ms**
- Every booking can still be traced after ten years
- If a whole region fails: **no confirmed booking is lost**, and it carries on within a minute or two

We leave out interest, the app, fraud detection and connections to other banks.

And the list of things that may never happen:

1. Money appears or disappears.
2. A confirmed booking is gone.
3. The same transfer is executed twice.
4. An account goes below its limit without permission.

These four sentences **are** the design. Everything else is about implementing them.

## 2. The calculation

50 million × 2 = 100 million bookings a day. That's **1,160 a second**, perhaps 10,000 at peak. One good database server can handle that.

Storage: 100 million bookings, two entries each, 200 bytes. 40 GB a day, 15 TB a year, 150 TB in ten years. Large, but not frightening.

So why is it hard? Look at **one** account. A booking has to check and change the balance, and in doing so it locks the account. Until when? Until the booking's safe in a second region:

:::bars
title: How many bookings a second can a single account manage?
unit: "/s"
caption: "If they're processed strictly one after another. 1 second divided by the time for which the account's locked. Own calculation."
items:
  - {label: "Same data centre (1 ms)", value: 1000}
  - {label: "Neighbouring region (20 ms)", value: 50}
  - {label: "Other side of the continent (60 ms)", value: 16}
:::

Sixteen a second. For your account, that's plenty. For the account of a supermarket chain, an online shop or the tax office, it's a catastrophe. And **every** payment by card in that shop touches this one account.

:::note
kind: insight
title: The shape of the problem
text: |
  In total little, in one place far too much. Distributing the accounts over 100 servers doesn't help, since the popular account is still on **one** of them. The makers of TigerBeetle put it like this: in financial systems, a few hot accounts are involved in a large part of all bookings.
:::

## 3. The entries

:::slides
title: How money moves
frames:
  - title: One transfer, two entries
    text: "Ana sends Ben 30. Both entries are created in the same transaction. Their sum is zero. If it isn't, the database refuses."
    viz:
      - {type: table, title: Entries, cols: [Booking, Account, Amount], cells: [["T1", "Ana", "-30"], ["T1", "Ben", "+30"]], tones: {"0,2": blue, "1,2": done}}
  - title: Ana complains
    text: "The transfer was a mistake. It isn't deleted. There's a **third and fourth entry** that reverses it. The history remains complete."
    viz:
      - {type: table, title: Entries, cols: [Booking, Account, Amount], cells: [["T1", "Ana", "-30"], ["T1", "Ben", "+30"], ["T2 reverses T1", "Ben", "-30"], ["T2 reverses T1", "Ana", "+30"]], tones: {"2,2": blue, "3,2": done}}
  - title: The balance is a sum
    text: "It's stored so that you needn't add up ten years. It says up to which entry it's valid. If in doubt, the entries are right."
    viz:
      - {type: table, title: Balances, cols: [Account, Balance, Valid up to], cells: [["Ana", "500", "T2"], ["Ben", "120", "T2"]], tones: {"0,1": active, "1,1": active}}
  - title: And the bank itself?
    text: "Money from outside comes from somewhere too. There's an account for that. So the sum over **all** accounts in the world of this ledger is always zero. One line of code checks the entire bank."
    viz:
      - {type: table, title: All balances, cols: [Account, Balance], cells: [["Ana", "500"], ["Ben", "120"], ["Outside world", "-620"], ["Sum", "0"]], tones: {"3,1": found}}
:::

And the card payment? At the petrol station, 100 euros are **reserved** first, although nobody knows how much is going to be filled up. So there are two numbers: what you *own*, and what's *available*. The reservation is a booking with an expiry date. It's completed (with 62 euros), released, or it expires by itself.

## 4. The simple design

:::slides
title: The path of a transfer
nodes:
  a: client 0,1.6 App
  s: service 4.4,1.6 Transfer service
  l: db 9.2,1.6 Ledger region A | decides
  b: db 14,0 Region B
  c: db 14,3.2 Region C
  e: stream 4.4,4.4 Events
frames:
  - title: With a number from the app
    text: "The app gives the transfer an ID **before** sending it. If the network breaks and the app tries again, the same ID comes."
    links: ["a ~> s: ID 7f3"]
    hot: [a]
  - title: One transaction
    text: "Do I know 7f3 already? Then the old answer. Is there enough money? Two entries, two balances, one ID. All or nothing."
    links: ["s ~> l"]
    hot: [l]
  - title: Safe in a second place
    text: "Region A sends the entries to B and C. As soon as **one** of the two confirms, two out of three have it. That's a majority."
    links: ["l ~> b", "l ~> c", "b ..> l: ok"]
    hot: [b]
  - title: Only now “done”
    text: "The app hears yes. From now on, the booking survives the loss of any single region."
    links: ["l ~> s", "s ~> a: done"]
    hot: [a]
  - title: Everyone else finds out later
    text: "Notification, statistics and statements read from the event stream. They may be late. They never decide on anything."
    links: ["l ~> e"]
    hot: [e]
:::

## 5. Deep dive 1: the popular account

Sixteen bookings a second, and the supermarket has 5,000. What now?

:::compare
title: Four ways, from good to clever
tabs:
  - label: Divide the account
    text: |
      One account becomes 100 sub-accounts. Every payment **in** goes into a random one. The balance is the sum.

      Excellent for collecting money. Hard for spending it: *are there 1 million in it?* To know that, you have to look at all 100.
  - label: Batches
    text: |
      Don't confirm each booking on its own. Collect for 5 ms, take everything that's there, and send **one** packet to the other region.

      60 ms for one booking or for 1,000, that makes no difference to the network. So 16 packets a second, but with a thousand bookings in each.
  - label: One after another, but quickly
    text: |
      A single core works through all bookings in a fixed order, entirely in memory. No locks, as nobody else is there.

      TigerBeetle works like this, with up to 8,190 bookings per batch. It sounds old-fashioned. It's so quick because waiting for locks costs far more than calculating.
  - label: Later
    text: |
      Does the supermarket have to see its balance to the second? No. So credit the customer payments to an intermediate account, and book the total every minute.

      It's a **business** decision. Ask for it. Usually it's allowed.
:::

If you only remember one: **batches.** They solve the problem at its root, because they separate the number of bookings from the number of round trips.

:::quiz
questions:
  - q: "Region A sends a packet to region B every 60 ms. How many bookings per second does one account manage if each packet contains 500 for it?"
    options: ["16", "500", "Around 8,000", "Unlimited"]
    answer: 3
    why: "16 packets × 500. The time for one round trip stays the same, but it's shared by many."
  - q: "Why does the app create the ID of the transfer, and not the server?"
    options: ["So that a repeated attempt is recognised as the same transfer", "To take load off the server", "Because it's more secret", "So that the numbers are consecutive"]
    answer: 1
    why: "If the answer gets lost, the app doesn't know whether it worked. With the same ID, it can simply ask again without any danger."
:::

## 6. Deep dive 2: when a region goes

Three regions, and a majority decides. Let's go through it.

**Region C fails.** Nothing happens. A and B are two out of three.

**Region A fails, and it was the leader.** B and C notice after a few seconds, agree on a new leader, and it carries on. Nothing's lost, as every confirmed booking was already in B or C.

**The cable to A breaks, but A is still running.** Now it gets interesting. Cash machines in A are still talking to A. B and C elect a new leader. Are there now two?

No, because A **can't get a majority any more**. It has to stop confirming. Customers in A see an error, although their data centre's in the best of health. That's the price, and it's the right one. A standstill is annoying. Two truths about the same account are a catastrophe.

:::sort
prompt: The connection between the regions is broken. What may the cut-off region still do?
buckets: [Allowed, Not allowed]
items:
  - {text: "Display the balance, with the note “as of 14:02”", into: Allowed, why: "Honestly labelled, and much better than nothing."}
  - {text: "Confirm a transfer", into: Not allowed, why: "The other side might be spending the same money right now."}
  - {text: "Accept a transfer request, “we'll execute it later”", into: Allowed, why: "It's an intention and not a booking. It's checked when the connection's back."}
  - {text: "Allow small card payments up to a limit", into: Allowed, why: "A deliberate risk with a known maximum. Many banks do precisely that. The money's booked later, and the account might go below zero."}
  - {text: "Release a credit limit", into: Not allowed, why: "It needs the current overall picture."}
:::

The fourth is instructive. A supermarket queue mustn't stop because of a cable. So a **much simpler system** steps in, which only knows: account's fine, up to 50 euros. Monzo has built this as a completely separate small bank, in a different cloud, with its own code. According to them, it costs about one percent of the main system.

## 7. Deep dive 3: trust nobody, not even yourself

You've done everything right. Then a developer introduces a bug that forgets the second entry in one of 100,000 cases. How long until somebody notices?

:::order
prompt: "Five nets, from the finest to the coarsest. What catches the error first?"
items:
  - The database refuses a transaction whose sum isn't zero
  - After every booking, the balance is compared with the limit
  - Every hour, the sum over all accounts is calculated and has to be zero
  - Every night, all balances are recalculated from the entries
  - Each day, the external accounts are compared with what the other bank says
why: "The first prevents, all the others discover. You need both, since the first net was written by people too."
:::

The last one is called **reconciliation**, and it's the only one that also finds errors in your *thinking*. Your ledger can be perfectly consistent, and still be wrong, because a file from the central bank was read in twice.

Differences land on a separate account, with a name and an age. "3 cents, open for 40 days" is a question that somebody has to answer. A bank that has no open differences usually isn't looking.

## 8. The bad day

It wasn't at a bank. But read it as if it had been one.

21 October 2018, 22:52 UTC. During maintenance work, GitHub loses the connection between the network on the US East Coast and its main data centre there. **For 43 seconds.**

Within that time, an automatic system acts. It sees that the main databases in the East can't be reached, gathers a majority in the West, and appoints new main databases there. It does precisely what it was built for.

But some writes that had been made in the East in the last seconds **hadn't been copied to the West yet**. And now new ones came in the West. When the connection was back, there were two histories. Neither was a continuation of the other.

Nobody could go back, as in the West almost 40 minutes of new data had been written. Nobody could simply go on, since there was some missing. The decision was: data before speed. Restore, synchronise, check. The service was degraded for **24 hours and 11 minutes**. For one of the busiest databases, 954 writes were left to be sorted out by hand.

:::think
prompt: |
  Imagine it's 954 **transfers**. First: which single property of our design prevents this? Second: what does this property cost on each normal day? Third: assume it's happened all the same. How do you bring two histories together if each entry is money?
answer: |
  **First.** A booking is only confirmed once it's in a second region. At GitHub, copying was *asynchronous*: confirm first, copy shortly afterwards. The gap between the two is precisely what was missing in the West. With a majority, the new leader is always someone who's seen every confirmed entry.

  **Second.** The round trip, on every booking: 20 to 60 milliseconds, every day, for the sake of one day every few years. For code comments, that may be too expensive, and GitHub had reasons for its choice. For money, it isn't. That's the trade in one sentence, and you should say it out loud.

  **Third.** The ledger has an advantage here that ordinary tables don't have. **Entries are additions.** "Set the balance to 70" from two sides can't be merged. "Minus 30" and "minus 50" can: both happened, so both are booked. It can turn out that an account goes below its limit. That's then a case for people, with a list and a rule about who bears the loss. But no money has disappeared, and nothing has to be guessed. This is a further reason for storing movements instead of states.

  And a lesson about automation: moving across a continent is a big step. After 43 seconds, waiting would have been the better choice. Ask how long your system should hesitate before it does something that takes a day to undo.
:::

## 9. The interviewer changes the task

:::cards
title: Think first, then turn over
items:
  - {front: "\"A customer in Singapore and an account in Frankfurt.\"", back: "Accounts have a home region, near their owner. The transfer from Singapore to Frankfurt takes 200 ms longer, and nobody minds that with a transfer. If someone moves, the account moves too, in a quiet moment, with a short lock. Legal rules about where data may be stored often decide this for you."}
  - {front: "\"Sender and recipient are on two different databases.\"", back: "Either a transaction across both, which is slow and fragile. Or two steps through an intermediate account: debit here and credit \"in transit\", then debit \"in transit\" there and credit the recipient. If the second step fails, it's repeated until it works. The money's always in exactly one place, and you can see where."}
  - {front: "\"Several currencies.\"", back: "The sum has to be zero **per currency**. An exchange is four entries: euros away from the customer to the bank, dollars from the bank to the customer. The rate is written down with it. And amounts are whole numbers in the smallest unit, never floating point. The yen has no cents, and some currencies have three decimal places."}
  - {front: "\"The auditor wants proof that nobody has changed anything.\"", back: "Each block of entries contains the fingerprint of the previous one. If somebody changes an old one, nothing after it matches. Give the latest fingerprint to an outsider every day. And separate the rights: whoever may operate the database mustn't be able to delete backups."}
  - {front: "\"Reading balances is 100 times as frequent as writing.\"", back: "Read from copies, with a statement of how old it is. For *displaying*, that's fine. For *deciding* (is there enough?), always ask the leader. And after a transfer of your own, the app has to show you the new balance, otherwise you'll send it a second time. So send along the number of your last booking, and wait until the copy's that far."}
:::

## 10. What does each level sound like?

:::compare
title: "\"How do you make sure that no money is lost?\""
tabs:
  - label: Senior
    text: |
      "Everything in one database transaction, double entries, and an idempotency key against duplicates. Replication into a second region."

      Very good. What happens in between if the first region dies?
  - label: Staff
    text: |
      "Confirmed means: written in two of three regions. That costs us 20 ms and gives us zero data loss. A region without a majority stops. For the hot accounts I use batches, so that the 20 ms aren't incurred per booking. And every hour, I check that the sum over everything is zero."

      Each guarantee has a mechanism, a price and a check.
  - label: Principal
    text: |
      "I distinguish between losing and not knowing. We won't lose anything technically. But we'll have cases in which for a few hours nobody can say where an amount is. For this I want an account called 'unclear', with an owner, an age limit and a report to management. The auditors don't ask whether we make mistakes. They ask whether we can find them, and how quickly."

      Plans for mistakes as a normal state, along with the organisation for it.
:::

:::quiz
questions:
  - q: "Region A loses contact with B and C, but is otherwise healthy. What does it do?"
    options: ["Carry on as if nothing had happened", "Delete its data", "Stop confirming bookings, since it has no majority", "Ask the customers"]
    answer: 3
    why: "B and C may already have a new leader. Two leaders would be two truths about the same money."
  - q: "Why is a mistaken booking reversed, and not deleted?"
    options: ["Deleting is technically impossible", "So that the history remains complete and every balance can be recalculated at any time", "It saves storage", "Because the customer wants to see it"]
    answer: 2
    why: "What's happened has happened. The correction's an event in its own right, with a time and a reason."
  - q: "What can reconciliation with another bank find that internal checks can't?"
    options: ["Slow requests", "Accounts without an owner", "Expired reservations", "Errors that are consistent internally, for example a file that's been read in twice"]
    answer: 4
    why: "If both entries have been booked twice, everything adds up. Only someone outside knows a different number."
:::

## 11. Now you

45 minutes, aloud. Then tick off:

- Did I first say what may never happen?
- Did I calculate how much **one** account can manage?
- When exactly is a booking "confirmed"?
- What does a region do that's cut off?
- How does a payment at the till work while the ledger's unreachable?
- Who finds out that I've got a bug, and after how many hours?

:::video
youtube_id: R79IRXLS0JY
title: "How Monzo tolerates full cloud outages | Andrew Lawson & Daniel Chatfield | LDX3 London 2025"
channel: LeadDev
minutes: 21
why: "A small second bank for the worst day. Pay attention to what they deliberately left out."
:::
