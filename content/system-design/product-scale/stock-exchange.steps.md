## 1
### A vegetable market with rules

Start away from computers. In a wholesale market, five farmers have tomatoes to sell and want different prices. Six traders want to buy and will pay different prices. **Who trades with whom?**

An exchange is a set of rules that answers that question. It has two rules, and you already agree with both:

1. **The best price goes first.** If you will sell at ₹100 and I will sell at ₹102, a buyer deals with you
2. **At the same price, whoever came first goes first.** If we both ask ₹100 and you asked before I did, the buyer deals with you

This is called **price-time priority**, and nearly the whole lesson is about implementing those two sentences **very quickly and with no exceptions at all.**

### Orders

Participants send **orders.** The basic kind is a **limit order**: a side, a quantity and the worst price they will accept.

```
Asha:  BUY  100 shares of INFY at ₹1,500 or less
Vik:   SELL  60 shares of INFY at ₹1,498 or more
```

Asha will pay up to 1,500. Vik will take as little as 1,498. **They can trade.** The exchange **matches** them: 60 shares change hands, and each side is told. That report is called a **fill.**

Asha wanted 100 and got 60. **Her remaining 40 wait**, as an open offer to buy at 1,500, until a seller arrives or she cancels.

(The other common kind is a **market order**, *buy 100 at whatever the best price is.*)

### Which price did they trade at?

A small rule that interviewers like. **The price of the order that was already waiting.** If Vik's sell at 1,498 was resting in the market when Asha arrived, the trade happens at 1,498, and Asha pays less than she was prepared to. If Asha had been waiting at 1,500 and Vik arrived, it happens at 1,500.

### Why this is different from other systems

You have designed payment systems and feeds. Four properties here are unusual, and they will drive every decision:

| Property | What it means | Consequence |
|---|---|---|
| **Fairness is the product** | If my order arrived 3 µs before yours, I trade first. **Regulators check** | **There must be one, total order of all events** |
| **Latency is measured in microseconds** | Professional participants notice 50 µs | **No database, no network hop, no disk wait in the matching path** |
| **It must be deterministic** | The same orders must always produce the same trades | **No clocks, no randomness, no thread scheduling in the logic** |
| **It cannot lose anything** | An acknowledged order is a legal obligation | **Every input is recorded before it is acted on** |

At first sight the second and fourth look contradictory: record everything durably, and do it in microseconds. Resolving that is step 4.

### Numbers

```
orders, cancels, changes        1 million a second at peak
                                (most are cancels and re-prices)
listed stocks                   ~5,000
time from order in to ack out   target < 100 µs
availability                    every second of market hours
```

For a sense of scale on the latency: **a read from an SSD takes about 100 µs.** The entire budget is one disk read. A round trip to a database is ten or more of them.

### What is in scope

Matching orders for listed stocks during continuous trading. **Out of scope**, and worth naming: opening auctions, derivatives, clearing and settlement (the movement of money and shares, which happens afterwards in other systems) and the broker's app that a retail investor taps.

### The problems, in order

| Problem | Step |
|---|---|
| A data structure for waiting orders | 2 |
| Stopping orders that must not get in | 3 |
| **Deciding who was first, and not forgetting** | 4 |
| Being fast enough | 5 |
| Telling the world what happened | 6 |
| The machine dies at 11:42 am | 7 |
| The software has a bug | 8 |

### Reading the diagram

Three boxes: **traders**, **gateways** and a **matching engine** with a note that says *1 thread.* There is an arrow from the trader in and an arrow labelled **fills** back out. **The "1 thread" should look wrong to you.** Keep that reaction until step 5, which is about why it is right.

### What an interviewer will push on

*"Design a stock exchange."* State price-time priority and the unusual requirements: a total order for fairness, microsecond latency, determinism and no lost orders. Then propose the standard shape: gateways, a sequencer that journals every input and a single-threaded in-memory matching engine per instrument group.

> **New words**
> - **Limit order:** an order to buy or sell a quantity at a specified price or better.
> - **Market order:** an order to buy or sell immediately at the best available price.
> - **Fill:** a report that all or part of an order has traded.
> - **Price-time priority:** matching the best-priced orders first and, at equal prices, the earliest first.

### Check yourself

**1. Three sellers are waiting: A at ₹51 since 10:00, B at ₹50 since 10:05 and C at ₹50 since 10:02. A buyer arrives for the best price. In what order do they trade?**
C, then B, then A. Price first, and between the two at ₹50, the earlier one.

**2. A sell order at ₹200 is resting. A buy order arrives at ₹205. At what price do they trade?**
₹200, the price of the order that was already waiting.

## 2
### The order book

All the orders that are waiting to trade in one stock are kept in a structure called the **order book.** It is worth drawing by hand once, because after that the data structure chooses itself.

```
                    INFY

        SELLERS (asks)
  price     quantity   orders, oldest first
  ₹1,503      300      [ Jai 300 ]
  ₹1,502      150      [ Meera 100, Raj 50 ]
  ₹1,501       80      [ Vik 80 ]                ◀── best ask
  ─────────────────────────────────────────
  ₹1,499      120      [ Asha 40, Tara 80 ]      ◀── best bid
  ₹1,498      500      [ Om 500 ]
  ₹1,497      200      [ Lata 200 ]
        BUYERS (bids)
```

Read it:

- **Sellers above, buyers below.** The lowest asking price and the highest bid meet in the middle
- **The gap between them, 1,499 to 1,501, is the spread.** No trade is possible right now: nobody will sell as low as anybody will buy
- **At each price there is a queue**, in order of arrival. At 1,499, Asha is ahead of Tara

That is price-time priority, drawn. **The vertical axis is price and the horizontal is time.**

### Matching, by hand

Now an order arrives: **Sam: BUY 200 at ₹1,502.**

Walk it through:

```
1. best ask is 1,501. Sam will pay 1,502. match
     Vik, 80 shares at 1,501                     Sam needs 120 more
     level 1,501 is empty → remove it

2. best ask is now 1,502. Sam will pay 1,502. match
     Meera first: 100 shares at 1,502            Sam needs 20 more
     then Raj: 20 of their 50, at 1,502          Sam needs 0. done
     Raj stays at the front, with 30 left

3. three fills are reported
```

One incoming order produced three trades at two prices. **That loop is the matching engine.**

```python
def match_buy(book, order):
    while order.qty > 0:
        level = book.best_ask()
        if level is None or level.price > order.limit:
            break
        resting = level.head()              # oldest at this price
        qty = min(order.qty, resting.qty)
        emit_fill(order, resting, qty, level.price)
        order.qty -= qty
        resting.qty -= qty
        if resting.qty == 0:
            book.remove(resting)
    if order.qty > 0:
        book.add(order)                     # the rest waits
```

Fifteen lines. **That is genuinely the heart of a stock exchange.**

### Choosing the data structures

List the operations and how often they happen:

| Operation | How often | Needs to be |
|---|---|---|
| Find the best price on a side | Every order | **O(1)** |
| Take the oldest order at a price | Every match | **O(1)** |
| Add an order to the back of a price | Very often | **O(1)** |
| **Cancel an order, by its id** | **Most messages are cancels** | **O(1)** |

The last row decides the design, and it is the one people miss. Market makers place and withdraw orders constantly. **If cancelling meant searching a queue for the order, the engine would spend its life searching.**

So, three structures together:

```
1. levels:   price → PriceLevel          an array indexed by price tick,
                                         or a hash map
2. a level:  a DOUBLY LINKED LIST        push to the back, pop from the front,
             of orders                   unlink from the middle
3. by_id:    order id → list node        a hash map. this is for cancels
```

```python
def cancel(book, order_id):
    node = book.by_id.pop(order_id)     # O(1) find it
    node.level.unlink(node)             # O(1) remove it
    node.level.qty -= node.qty
    if node.level.empty():
        book.remove_level(node.level)
```

**The hash map takes you straight to the node, and because the list is doubly linked, the node can remove itself** by joining its two neighbours. No search anywhere.

```
before   Meera ⇄ Raj ⇄ Kiran          cancel(Raj)
after    Meera ⇄ Kiran                by_id gave us Raj directly
```

If you have done the LRU cache problem, this is the same pair: **hash map plus doubly linked list.**

### Keeping track of the best price

Prices move in fixed steps called **ticks**, say 5 paise, and a stock trades in a bounded range on a given day. **So the levels can simply be an array**, indexed by tick, with two integers holding the index of the best bid and the best ask. When a level empties, move to the next non-empty one, which is nearly always a step or two away.

A balanced tree of prices, at O(log n), is a perfectly good interview answer too. The array is what a performance-obsessed implementation does, because it is one memory access.

### Never use floating point

A one-line point that you should make without being asked. **Prices are integers.** ₹1,499.35 is stored as `149935` paise.

```python
>>> 0.1 + 0.2 == 0.3
False
```

A matching engine compares prices for equality millions of times a second. It cannot do that with floats.

### It is all in memory

How big is this? A busy stock might have 100,000 resting orders at 100 bytes: **10 MB.** All 5,000 stocks together fit in a few gigabytes. **There is no reason for any of it to be in a database**, and given a 100 µs budget, every reason for it not to be.

That raises an obvious worry about what happens when the power fails. It is answered in step 4.

### Reading the diagram

The boxes do not change. **This step is the inside of the matching engine box.** Draw the book above next to it, send in *Sam: BUY 200 at 1,502* and write down what travels back along the arrow labelled *fills.*

### What an interviewer will push on

*"What data structures would you use for the order book?"* Per side, price levels indexed by tick or kept in a sorted structure, each holding a doubly linked list of orders in arrival order, plus a hash map from order id to list node. That gives O(1) add, match and, importantly, cancel, since most messages are cancels. Prices are integers.

> **New words**
> - **Order book:** the set of unfilled orders for an instrument, organised by side, price and arrival time.
> - **Bid / ask:** an offer to buy / an offer to sell.
> - **Spread:** the difference between the best ask and the best bid.
> - **Tick:** the minimum price increment.

### Check yourself

**1. The asks are 40 shares at ₹90 and 100 at ₹91. A buy for 70 at ₹91 arrives. What trades, and what remains?**
40 at ₹90 and 30 at ₹91. 70 shares remain for sale at ₹91, and nothing remains of the buy.

**2. Why keep a hash map from order id to list node?**
So a cancel can find the order immediately and unlink it in constant time, without searching through price levels.

## 3
### 1 August 2012

A true story to begin with. A large American trading firm, Knight Capital, deployed new software, and a configuration mistake left old code active on one server. **When the market opened, that code started sending orders in a loop.**

In **45 minutes** it executed millions of trades that nobody intended. The loss was about **$440 million**, and the firm did not survive as an independent company.

Every one of those orders was syntactically valid. **The matching engine did exactly what it was told.** This step is about the thing that stands in front of it.

### Matched means done

It helps to be clear about why the check must be **before.** In most systems, a bad write can be corrected afterwards. **Here, the instant two orders match, there is a binding trade with a second party**, who has done nothing wrong, is told about it in microseconds and may have traded again on the strength of it.

**There is no undo.** So anything that must not happen has to be stopped before the order reaches the book.

### What is checked

Four families, each answering one question:

| Check | Question | Example |
|---|---|---|
| **Format** | Is this a sensible order at all? | Known symbol, quantity above zero, price on a valid tick |
| **Price bounds** | Is this price plausible? | INFY is at ₹1,500. **A sell at ₹15.00 is a misplaced decimal point.** Reject anything outside ±10% |
| **Funds and limits** | **Can they afford it?** | A buy for ₹40 lakh from an account with ₹25 lakh of buying power |
| **Rate** | **Is this client behaving like a human or a sane program?** | More than 5,000 orders a second from one session: throttle, then cut off |

The second is called a *fat-finger check*, and the fourth is the one that would have mattered in the story.

### From memory, in microseconds

Now the engineering constraint. **These checks are in the path of every order, and the whole budget is 100 µs.**

The natural implementation of the funds check would be:

```python
balance = db.query(
    "SELECT buying_power FROM accounts WHERE id = %s", id)
```

**That is half a millisecond on a good day.** Five times the entire budget, spent on one check.

So **the state needed for the checks is held in memory, in the process that performs them.** Loaded before the market opens and updated as orders and fills happen.

```python
def check(order, acct, ref):
    if order.qty <= 0 or order.price % ref.tick:
        return Reject.BAD_FORMAT
    if not ref.low <= order.price <= ref.high:
        return Reject.PRICE_BAND
    if not acct.rate.allow():
        return Reject.THROTTLED
    if order.side is BUY:
        need = order.qty * order.price
        if need > acct.available:
            return Reject.INSUFFICIENT_FUNDS
        acct.available -= need          # reserve it now
    elif order.qty > acct.holdings[order.symbol]:
        return Reject.INSUFFICIENT_SHARES
    return None
```

A handful of comparisons on values already in cache. **Well under a microsecond.**

### Reserve, don't just look

One line in that code deserves attention: `acct.available -= need`. **The money is set aside at the moment the order is accepted**, and not when it trades.

Without that:

```
Asha has ₹25 lakh

order 1: BUY for ₹25 lakh   check: ₹25L available ✓   rests in the book
order 2: BUY for ₹25 lakh   check: ₹25L available ✓   rests in the book
order 3: BUY for ₹25 lakh   check: ₹25L available ✓   rests in the book

a seller arrives. all three fill. Asha owes ₹75 lakh and has ₹25 lakh
```

With it, the second order is rejected. When an order is cancelled, the reservation is released. When it fills at a better price, the difference is released. **It is the hold from the ticket booking lesson.**

### Who owns an account's state?

The follow-up: there are many gateways. **If Asha sends one order through each of two gateways at once, and each gateway checks her balance in its own memory, she has spent it twice.**

So all of one account's orders must pass through **one owner** of that account's state: risk checking is partitioned by account. Again, one writer per key, which needs no locks and gives an unambiguous answer.

### The big red button

Two controls complete the step, and both are required by regulators in most markets:

- **A kill switch per participant.** One command cancels all of a firm's open orders and refuses new ones. **It must work when the firm's own systems are the problem**
- **Circuit breakers per stock.** If the price moves more than a set percentage in a short time, **trading in that stock halts automatically** for some minutes, so that humans can find out whether the news is real

And **cancel on disconnect**: if a market maker's connection drops, their resting orders are pulled, since they can no longer manage them.

### Self-trades

One more rule that is cheap to mention. **A participant must not trade with themselves**, which can be used to fake activity and move a price. If an incoming order would match a resting order from the same owner, the engine cancels one of them. This one lives in the engine, since it needs the book.

### Reading the diagram

A new box: **risk checks**, between the gateways and the engine. Send three orders at it: *sell INFY at ₹15*, *buy ₹40 lakh with ₹25 lakh available* and *buy 10 at ₹1,499.* **Say which reaches the engine, and what the other two senders receive.**

### What an interviewer will push on

*"What has to happen before an order reaches the matching engine?"* Validation, price bands, rate limits and a funds or position check that reserves the amount, all from in-memory state partitioned by account so it takes about a microsecond. It has to be before matching because a match is a binding trade. I'd add kill switches and per-stock circuit breakers.

> **New words**
> - **Pre-trade risk check:** validation performed on an order before it can match.
> - **Circuit breaker (market):** an automatic trading halt triggered by a large price move.
> - **Kill switch:** a control that immediately cancels a participant's orders and blocks new ones.

### Check yourself

**1. An account has ₹10 lakh available. It sends a buy for ₹7 lakh that rests unfilled, then a buy for ₹6 lakh. What happens to the second?**
It is rejected. The first reserved ₹7 lakh, leaving ₹3 lakh available.

**2. Why can't the funds check query a database?**
A database round trip takes hundreds of microseconds or more, which exceeds the latency budget for the entire order path.

## 4
### Who was first?

Asha and Vik both want the last 100 shares offered at ₹1,501. **Asha's order arrives at gateway 3. Vik's arrives at gateway 7, at nearly the same moment.** One of them gets the shares and the other does not.

Who?

### Not the clocks

The tempting answer is to timestamp each order at its gateway and let the earlier timestamp win.

```
gateway 3   Asha   10:42:07.441 892
gateway 7   Vik    10:42:07.441 889     ◀── 3 µs earlier. Vik wins?
```

**Two different machines, two different clocks.** Even with very good synchronisation, they disagree by more than 3 µs. Vik may have won because gateway 7's clock is slow. **That is not a ruling you can defend to a regulator**, and you have seen the underlying problem in the globally consistent SQL lesson.

### Make one place decide

So do what the collaborative editor did with concurrent keystrokes: **send everything through a single point, and let the order of arrival there be the order.**

That component is the **sequencer.** It does almost nothing: **it takes each incoming message and stamps it with the next integer.**

```
from gateway 7:  Vik   BUY 100 @ 1501   ─┐
from gateway 3:  Asha  BUY 100 @ 1501   ─┼──▶  SEQUENCER  ──▶  #88,104,221  Vik   BUY 100
from gateway 1:  Jai   CANCEL o_5512    ─┘                    #88,104,222  Asha  BUY 100
                                                              #88,104,223  Jai   CANCEL
```

Vik is 221 and Asha is 222. **Vik was first, by definition.** There is nothing to argue about, because "first" now has exactly one meaning in the system.

This is called a **total order**: for any two events, one is definitely before the other.

### Then write it down

Now the other requirement: nothing may be lost. The sequencer's second job is to **append each numbered message to a journal before the engine is allowed to see it.**

```python
def on_message(msg):
    seq = next_seq()
    record = encode(seq, now_ns(), msg)
    journal.append(record)          # 1. it is safe
    engine_queue.publish(record)    # 2. only now may it be acted on
```

The order of those two lines is the whole guarantee. **If the machine dies after line 1, the order is in the journal and will be processed on recovery. If it dies before line 1, the order was never accepted and was never acknowledged**, and the trader knows to resend.

It is a **write-ahead log**, the same idea that databases use internally.

### But disks are slow

Here is the contradiction from step 1. **Flushing to an SSD takes 50 µs to a few milliseconds, and the whole budget is 100 µs.**

Three techniques resolve it:

- **The journal is append-only and sequential**, which is the fastest thing storage does
- **Batch.** While one write is in flight, more messages arrive. Write them all in the next one. At a million messages a second, each write carries hundreds
- **Make it durable by replication.** Send the record to **two or three other machines over the local network and wait until they have it in memory**, which takes around 10 to 20 µs with good hardware. Three machines losing power in the same instant is far less likely than one disk stalling. They write to disk asynchronously

That third one is the move to know. **"Durable" can mean "in the memory of several independent machines", and that is much faster than "on one disk".**

### Look at what the journal is

Stop and consider what we now have. **A numbered list of every input the exchange has ever received, in order.**

```
#1            market open
#2            Jai    SELL 300 INFY @ 1503
#3            Om     BUY  500 INFY @ 1498
...
#88,104,221   Vik    BUY  100 INFY @ 1501
#88,104,222   Asha   BUY  100 INFY @ 1501
```

Now suppose that the matching engine is **deterministic**: given the same inputs in the same order, it always does exactly the same thing. Then:

> **The order book, at any moment in history, is a pure function of this journal.**

You do not need to save the book. **You can compute it.** And that one property pays for an astonishing amount:

| Need | Answer |
|---|---|
| The engine crashed | **Replay the journal** into a new one |
| A hot standby | **Feed it the same journal** (step 7) |
| A regulator asks what the book looked like at 10:42:07 | **Replay up to that number** |
| A trader disputes a fill | Replay, and show them |
| **Is the new release safe?** | **Replay yesterday through it and compare** (step 8) |

This pattern, a logged total order of inputs driving a deterministic program, is called **state machine replication**, or event sourcing. **It is the central idea of the design.**

### Journal the inputs, and not the outputs

A distinction worth making. We record *"Asha wants to buy 100 at 1,501"*, and **not** *"Asha bought 100 from Meera".* The trade is a consequence, and it can be recomputed. **The input is the fact.**

### Isn't the sequencer a single point of failure?

Yes, and say so. It has a standby that receives the same stream and can take over, with an epoch number so that a revived old sequencer cannot issue numbers, which is the fencing you have seen before. **And it isn't a throughput bottleneck**: assigning integers and copying bytes, it handles millions a second. Exchanges also run one per group of stocks, since INFY and TCS orders never need to be ordered relative to each other.

### Reading the diagram

Two new boxes: **sequencer** and **input journal**, and the change reads **+ sequenced input journal.** Send Asha and Vik in through different gateways and write the numbers on their messages. **Then unplug the matching engine and say what you would need from this diagram to get the order book back.**

### What an interviewer will push on

*"Two orders arrive at different gateways at nearly the same time. How do you decide which is first, and how do you avoid losing orders?"* A single sequencer assigns each input a number, which defines the order, and journals it, replicated, before the engine sees it. Because the engine is deterministic, that journal is enough to rebuild state, run replicas and answer audits.

> **New words**
> - **Sequencer:** a component that assigns a single global order to incoming messages.
> - **Total order:** an ordering in which any two events are comparable.
> - **Deterministic state machine:** a program whose state and outputs depend only on its sequence of inputs.

### Check yourself

**1. Why not order trades by the timestamps assigned at the gateways?**
The gateways' clocks differ by more than the gaps between orders, so the earlier timestamp may belong to the order that arrived later.

**2. The engine crashes after processing message 5 million. How is its order book recovered?**
Start an empty engine and replay the journalled inputs from the beginning, or from a snapshot, through message 5 million. Determinism gives the identical book.

## 5
### "One thread? For a stock exchange?"

This is the reaction that the diagram invited in step 1. A million messages a second, on servers with 128 cores, **and the matching logic runs on one of them.**

It is deliberate, and being able to explain why is probably the most valuable thing in this lesson. **The callout asks you to explain why adding threads would make it slower and unfair.** Take the two claims separately.

### Why it would be unfair

Give the engine two threads. Vik's order is #221 and Asha's is #222, and both want the same 100 shares.

```
thread A picks up #221  (Vik)
thread B picks up #222  (Asha)

thread A is delayed for 4 µs by a cache miss
thread B reaches the book first

→ Asha gets the shares. Vik, who was first, gets nothing
```

**The outcome was decided by a cache miss.** The sequencer established an order, and the threads threw it away. Run it again and Vik might win, **so determinism is gone as well**, and with it replay, replicas and audits.

You can prevent this, by making thread B wait until thread A has finished with #221. **But now they run one after the other, which is one thread with extra steps.**

Price-time priority is an inherently sequential rule. **Whether #222 can trade depends on what #221 did to the book.**

### Why it would be slower

This is the more surprising claim. Put numbers on the work for one order, with the book in CPU cache:

```
the actual matching work             ~200 ns
```

Now the cost of coordination between threads:

```
acquire a contended lock             ~100 ns – several µs
move a cache line between cores      ~100 ns, per line
context switch                       ~2–5 µs
```

**The coordination costs more than the work, often by ten times.** With several threads fighting over one book, its memory bounces from core to core and the locks are always contended. Throughput goes down, and worse, **latency becomes unpredictable.**

A single thread has none of it. No locks. No atomics. **The book stays in one core's cache all day.**

### So how fast is one core?

```
200 ns per message  →  5,000,000 messages per second
```

**Five million a second, on one core.** The requirement was one million. The LMAX exchange in London published a design along these lines, with a single business-logic thread processing millions of orders a second.

The intuition that needs adjusting: **a modern core doing only in-memory work on data already in its cache is enormously fast.** Most programs are slow because they are waiting.

### Nothing may make it wait

So the discipline of the matching thread is a list of things it never does:

| Never | Because | Instead |
|---|---|---|
| **Disk I/O**, including logging | 100 µs or more: 500 orders' worth | The journal was written **before** it. Logs go to another thread |
| **Network calls** | Same | Inputs arrive on an in-memory queue, outputs leave on one |
| **Take a lock** | It might wait | It is the only writer. **There is nothing to lock** |
| **Allocate memory** | It can trigger a pause, above all with a garbage collector | **Preallocate** order objects in a pool |
| **Let the OS schedule it away** | A context switch is 25 orders long | **Pin it to a core** that runs nothing else. It spins while idle |

The loop, then, looks like this:

```python
def run(inbox, outbox, books):
    while True:
        msg = inbox.poll()              # spin. never block
        if msg is None:
            continue
        for event in books[msg.symbol].apply(msg):
            outbox.push(event)          # another thread does the I/O
```

(A real one is in C++ or carefully written Java. The shape is the same.)

The hand-off queues are typically **ring buffers**: fixed-size arrays with a read index and a write index, shared between exactly one producer and one consumer, needing no locks.

### Other threads are welcome, elsewhere

It is not that the system is single-threaded. **The matching decision is.** Around it, everything parallelises:

```
gateways, parsing           many threads, many machines
risk checks                 partitioned by account
sequencer                   one, per group of stocks
MATCHING                    ONE THREAD                  ◀──
publishing market data      many threads
journal replication, disk   separate threads
```

### And when one core really isn't enough

**Partition by symbol.** An order for INFY can never match an order for TCS. They share nothing at all. So run one engine thread for stocks A to F, another for G to M and so on, **each with its own sequencer and journal.**

```
engine 1   INFY, HDFC, ...     one thread
engine 2   RELIANCE, TCS, ...  one thread
engine 3   everything else     one thread
```

Parallelism **across** books and never **within** one. The rule generalises far beyond exchanges: **find the unit inside which order matters, make that single-threaded and scale by the number of units.** It is the same rule as one consumer per Kafka partition and one session server per document.

### Measure the tail

A closing point. In this domain, an average latency is nearly meaningless. **What participants experience, and what causes incidents, is the 99.99th percentile**: at a million messages a second, that is a hundred orders every second. A design that averages 20 µs and pauses for 10 ms once a minute is a bad exchange. **Predictability is the feature.**

### Reading the diagram

The boxes do not change from the previous step. Look at the arrows on either side of the **matching engine**: one in from the sequencer and one out with fills. **Confirm that there is no arrow from the engine to any disk or database.** Its absence is this step.

### What an interviewer will push on

*"Why is the matching engine single-threaded? Wouldn't more threads be faster?"* Matching is inherently sequential per book, so threads would either reorder orders, which is unfair and non-deterministic, or serialise on locks. The work is a couple of hundred nanoseconds in cache, so coordination would cost more than it saves. One pinned thread does millions a second, and you scale by partitioning symbols.

> **New words**
> - **Cache line transfer:** the movement of a block of memory between the caches of different CPU cores, a hidden cost of sharing data between threads.
> - **Ring buffer:** a fixed-size circular queue, often used for lock-free hand-off between threads.
> - **Tail latency:** the latency of the slowest small fraction of requests.

### Check yourself

**1. Matching one order takes 250 ns. What is the throughput of a single thread doing nothing else?**
Four million orders a second.

**2. An exchange needs more throughput than one core provides. How should it scale?**
Partition by symbol, giving each group of instruments its own single-threaded engine. Orders for different stocks never interact.

## 6
### Everyone wants to know

A trade just happened: **100 INFY at ₹1,501.** Within microseconds, several very different parties need to hear about it.

| Who | What they need |
|---|---|
| **Asha and Meera**, the two sides | *You bought 100. You sold 100.* **Privately**, on their own connections |
| **Every participant** | *INFY traded at 1,501, and there are now 30 left at that price.* **Publicly, and all at the same time** |
| Clearing | Who owes whom what |
| Surveillance | Everything, to look for manipulation |

The first is straightforward. **The second is the interesting one, and it is called market data.**

### The fairness problem, again

Suppose we publish the way a web service would: loop over the 2,000 subscribed firms and write to each one's TCP connection.

```python
for firm in subscribers:        # 2,000 of them
    firm.connection.send(update)
```

At 2 µs per send, **the first firm hears about the trade 4 milliseconds before the last.** In this world, 4 ms is an age. The first firm can re-price all of its orders, and trade against the last firm, **before the last firm knows that anything has happened.** Being early in that list would be worth millions of rupees a day.

So the requirement in the step's title is literal: **tell everyone at once.**

### Multicast

The network has a feature for this. With **UDP multicast**, the publisher sends **one packet**, addressed to a group, and **the switches make the copies**, delivering it to every subscribed port at essentially the same moment.

```
   with TCP                          with multicast

   publisher ──▶ firm 1   t+2µs                        ┌──▶ firm 1     t
   publisher ──▶ firm 2   t+4µs      publisher ─▶ switch├──▶ firm 2     t
   publisher ──▶ firm 3   t+6µs        one packet      ├──▶ firm 3     t
       ⋮                                                  ⋮
   publisher ──▶ firm N   t+4ms                        └──▶ firm N     t
```

The cost to the publisher is the same for 2,000 subscribers as for one. **And nobody's position in a loop matters, because there is no loop.**

(Exchanges take this very seriously: firms that co-locate in the same building are given cables of equal length.)

### But UDP loses packets

Multicast is UDP, and UDP makes no promises. **If firm 812 misses the packet that says an order was cancelled, their picture of the book now contains an order that does not exist, and every decision they make is wrong.**

So, the second half of the step. **Every update carries a sequence number.**

```
#55,010   INFY  add     SELL 200 @ 1502
#55,011   INFY  trade        100 @ 1501
#55,012   INFY  cancel  SELL  50 @ 1503
```

A receiver keeps track of the last number it applied, and **a gap is immediately obvious.**

```python
def on_update(u):
    global expected
    if u.seq == expected:
        book.apply(u)
        expected += 1
    elif u.seq < expected:
        pass                             # a duplicate. ignore
    else:
        missing = range(expected, u.seq)
        buffer.hold(u)
        recovery.request(missing)        # "send me 55,011 again"
```

Firm 812 receives 55,010 and then 55,012. **It knows at once that it is missing 55,011**, holds 55,012 aside, asks a **retransmission server** for the missing one over TCP and then applies both in order.

The important property: **a receiver can never be silently wrong.** It is either up to date or it knows that it isn't.

### And if it is very far behind

A firm's machine restarts at 11:30. It has missed four hundred million updates, and asking for them one by one is absurd. **So it takes a snapshot**: the complete current state of the book, labelled with the sequence number it corresponds to.

```
1. subscribe to the live feed. buffer what arrives
2. fetch the snapshot:   "INFY book as of #402,118,554"
3. load it
4. discard buffered updates up to #402,118,554
5. apply the rest. now live
```

Subscribing **before** fetching the snapshot is the detail that matters, or updates published during the download would fall into a hole. **A snapshot plus the changes since it** is the same recipe as loading a document in the collaborative editor and bootstrapping a database replica.

Summarised as a ladder:

| Situation | Remedy |
|---|---|
| Nothing missed | Apply as they come |
| **A few packets missed** | **Ask for those numbers again** |
| Far behind, or just started | **Snapshot, then the live feed** |

### Redundant feeds

One refinement to mention. Exchanges usually publish **the same feed twice, over two independent networks**, called A and B. A receiver listens to both and takes whichever copy of each number arrives first. **A packet has to be lost on both to be noticed at all.** The sequence numbers make merging them trivial: the second copy of 55,011 is a duplicate and is ignored.

### Who is told first?

A subtle ordering question. Asha's private fill and the public trade message describe the same event. **The exchange must have a consistent policy for their relative timing**, since a firm that learned of trades from its private fills before the market saw them would have an edge. It is worth raising as a question even if you do not resolve it.

### Don't let publishing slow matching

And the architectural rule, following from step 5. **The engine does not publish anything.** It pushes events to a ring buffer and goes on to the next order. Separate threads encode and send. A slow subscriber, a retransmission storm or a snapshot request **cannot touch the matching path.**

### Reading the diagram

A new box: **market data**, fed from the engine, with an arrow back to the traders. So there are now **two paths from the engine to a trader**: the private *fills* and the public feed. Send one trade through and say what Asha receives on each, and what a firm that had nothing to do with it receives.

### What an interviewer will push on

*"How do you distribute market data fairly and reliably?"* UDP multicast so all subscribers receive each update at about the same time, with a sequence number on every message. Receivers detect gaps and request retransmission, and late joiners take a snapshot with a sequence number and apply the live feed from there. Publishing runs off the matching thread.

> **New words**
> - **Market data:** the public stream of orders, trades and prices from an exchange.
> - **Multicast:** sending one packet that the network delivers to all members of a group.
> - **Gap detection:** noticing a lost message because a sequence number was skipped.

### Check yourself

**1. A receiver has applied update 900 and then receives update 904. What does it do?**
Hold 904, request 901 to 903 from the retransmission service and apply all four in order once they arrive.

**2. Why is sending market data over a TCP connection per subscriber unfair?**
The publisher has to write to each connection in turn, so subscribers later in the loop receive the same information measurably later.

## 7
### 11:42 am

The server running the INFY matching engine suffers a memory fault and halts.

At that instant there are 80,000 resting orders in its book, belonging to hundreds of firms, representing hundreds of crores. **It was all in RAM.**

### The slow way back

From step 4, we know that nothing is lost. The journal has every input since the market opened. **Start a new engine and replay.**

```
messages since 9:15 am         ~900 million
replay speed                   ~5 million per second
                               ──────────
time to rebuild                ~3 minutes
```

It works, and it is correct. **But it is three minutes during which a major stock cannot trade**, while prices move on other venues and participants cannot cancel orders that are now badly priced. For an exchange, that is a serious incident with a regulatory report attached.

### The fast way: it is already done

Look again at the property from step 4. **The book is a pure function of the journal.**

So there is nothing special about the primary engine. **Run a second copy of the same program on another machine, and feed it the same journal, continuously, all day.**

```
                              ┌──▶  PRIMARY engine   ──▶  book   ──▶  fills, market data
sequencer ──▶  input journal ─┤
                              └──▶  REPLICA engine   ──▶  book   ──▶  (output discarded)

                                    same inputs, same code
                                    → byte-for-byte the same book
```

The replica matches every order, exactly as the primary does, and computes exactly the same trades. **It simply doesn't tell anybody.** This is a **hot replica.**

Note what is *not* happening. **No state is being copied between them.** Nobody synchronises the book. They arrive at the same book independently, because they are doing the same arithmetic on the same numbers. That is state machine replication.

### The takeover

```
11:42:00.000   primary halts, after publishing output for #88,104,221
11:42:00.005   heartbeats stop. failure detected
11:42:00.010   epoch is incremented. the old primary is fenced off
11:42:00.015   replica checks: "I have applied through #88,104,229.
               last output that left the building was for #88,104,221"
11:42:00.020   replica publishes its outputs for 222 … 229
11:42:00.025   replica is the primary. trading continues
```

**Tens of milliseconds.** Participants see a brief stutter.

Three details in that timeline are the substance of the step.

### Detail 1: fence the old primary

A machine that has "halted" may only have paused. **If it wakes up and resumes publishing fills, there are two engines issuing trades**, which is about the worst thing that can happen to an exchange. So the takeover increments an epoch, and everything downstream rejects output marked with the old one. It is the same fencing as in the locks lesson and the collaborative editor.

### Detail 2: no gaps and no duplicates in the output

The primary had processed some messages whose results had not left yet, and had published some whose results had. **The replica has to work out where the line is.**

It can, because **every output is labelled with the input number that caused it.**

```python
def become_primary(last_published: int):
    for seq, events in pending:
        if seq <= last_published:
            continue                 # already sent. don't repeat it
        publish(events)
    publishing = True
```

Without the label, the choice would be between telling Asha about a fill twice and never telling her at all.

### Detail 3: the code must really be deterministic

Everything here assumes that two copies given the same input do the same thing. **That is easier to break than it sounds.**

```python
# each of these makes primary and replica disagree

order.accepted_at = time.time()      # two machines, two clocks
if random.random() < 0.5: ...        # two different coin flips
for o in set_of_orders: ...          # iteration order may differ
if queue_depth() > 1000: ...         # depends on local load
```

One such line, and the replica's book drifts from the primary's, **silently, and you discover it at 11:42 when you fail over to it.** The rule is the callout on the last step: anything like a clock or a random number **arrives as input**, stamped by the sequencer, so both copies see the same value.

And it is verified continuously. **Both engines compute a hash of their book every few thousand messages, and the hashes are compared.**

```
#88,100,000   primary 7f3a91   replica 7f3a91   ✓
#88,104,000   primary c22e08   replica c22e08   ✓
```

A mismatch is paged immediately, while the primary is still healthy and there is time to find out why.

### Snapshots, for the replica of the replica

After the takeover, there is one engine and no standby, which is not a state to stay in. A new replica has to be created, and replaying from 9:15 gets slower as the day goes on. So **engines periodically save a snapshot of the book with its sequence number**, and a new replica loads the latest and replays only what follows. Seconds.

### And the whole building

Finally, the data centre itself can be lost. A third copy consumes the journal in **another site.** It is usually a deliberate, human-approved decision to fail over to it, since a mistaken automatic switch between sites during a network partition could leave two exchanges running.

### Reading the diagram

A new box: **hot replica**, with its arrow coming **from the input journal**, and not from the matching engine. **That choice of source is the entire idea.** Cross out the matching engine and narrate the next 25 milliseconds.

### What an interviewer will push on

*"The matching engine crashes during trading hours. What happens?"* A hot replica has been consuming the same sequenced journal and, being deterministic, holds an identical book. It takes over in milliseconds: increment the epoch to fence the old primary, publish only outputs after the last one that was sent and continue. State hashes are compared continuously to catch divergence.

> **New words**
> - **State machine replication:** keeping replicas identical by feeding deterministic copies of a program the same inputs in the same order.
> - **Hot replica:** a standby that is running and fully up to date, ready to take over at once.

### Check yourself

**1. Why is the replica fed from the input journal and not sent the primary's order book?**
A deterministic engine reaches the same book by itself from the same inputs, so no state transfer is needed, and the replica doesn't depend on the primary being alive or correct at the moment of failure.

**2. During takeover, the replica has results for inputs up to 500, and results up to 495 had been published. What does it publish?**
The results for 496 to 500.

## 8
### The failure that the replica cannot help with

We now have an impressive answer to hardware failure. Consider a different one.

On a Tuesday, a new release of the matching engine goes live. It contains a bug: **an order with a quantity of exactly zero after a partial cancel is not removed from the book, and the next order to reach it divides by it.**

```
11:42:07.114   primary:  processes #88,104,221 ... ZeroDivisionError. crash
11:42:07.139   replica:  takes over. processes #88,104,221 ...
11:42:07.139   replica:  ZeroDivisionError. crash
11:42:07.160   restart:  replays the journal ... reaches #88,104,221
11:42:41.882   restart:  ZeroDivisionError. crash
```

**The replica died of the same thing, 25 milliseconds later.** Of course it did. It is the same code, given the same input, and we worked hard to guarantee that it would do exactly the same thing. **And replaying the journal, our recovery plan, reproduces the crash perfectly, for ever.**

> **Bugs replicate too.**

Redundancy protects against failures that are **independent**: this disk, that power supply. **A bug is perfectly correlated across every copy.** The input that triggers it is sometimes called a *poison message.*

This is the last step because it is the thing that separates an answer which lists mechanisms from one which understands their limits.

### So the defences are different

Since redundancy does not help, the effort goes into **not having the bug, and limiting it when you do.**

### 1. Validate strictly, at the edge

Most poison messages are inputs that should never have been let in. **Reject anything unexpected before it is sequenced**, since once it is in the journal it will be fed to every engine, today and on every replay.

Inside the engine, check invariants, and **when one fails, fail small**: halt trading in that one stock, and keep the others running.

```python
def apply(book, msg):
    events = book.match(msg)
    if not book.invariants_hold():      # no negative qty, bids < asks
        book.halt("invariant violated", at=msg.seq)
        return [TradingHalted(book.symbol)]
    return events
```

A stock that halts for ten minutes is a bad morning. **A stock that trades incorrectly for ten minutes is a catastrophe.** For an exchange, stopping is very often the safe action.

### 2. Test against reality

Here the journal becomes something wonderful. **We have a recording of every input the exchange has ever received, and every output it produced.** That is the best test suite imaginable.

Before any release: **replay real trading days through the new build, and compare its output with what production did, byte for byte.**

```
release candidate 4.19, replaying 17 Dec 2026

inputs replayed        1,104,882,310
fills produced            41,203,887
production fills          41,203,887
first difference                none     ✓
```

And on a bad one:

```
release candidate 4.20

first difference at #88,104,221
  production:  FILL  Vik   100 @ 1501
  candidate:   FILL  Asha  100 @ 1501
  → time priority changed at this price level. BLOCKED
```

**That bug would have given somebody else's shares to Asha.** No unit test was written for it, and none was needed. The diff found it, with the exact message number, before release. Teams replay their worst days on purpose: crash days, budget days, the day of an election result.

### 3. Which is why determinism must be absolute

That comparison only means anything if **the same code on the same journal gives the same output.** If the engine read the clock, today's replay of last March would differ from last March for reasons that have nothing to do with the change.

So the rule, which is the callout:

> **No clocks or randomness inside the engine. They arrive as input.**

Concretely:

| The logic needs | Wrong | **Right** |
|---|---|---|
| The time of an order | `time.now()` in the engine | **The sequencer stamps it** into the message |
| "It's 15:30, close the market" | A timer in the engine | **A `MARKET_CLOSE` message**, sequenced like any other |
| An order expires at 14:00 | A background sweep | Expiry is evaluated against **the time on incoming messages** |
| A random tie-break in an auction | `random.choice()` | **A seed, delivered as input** |
| Today's price bands | A call to a config service | **A sequenced configuration message** |

Read the last row twice. **Even configuration is an input**, or a replay would use today's limits for last March's orders.

### 4. Release slowly, and keep a way back

Even after replay, a new build goes to **a few quiet stocks first**, for some days, and then to more. The previous build stays ready, and since both read the same journal, going back is possible. Releases happen outside market hours. (Remember the story from step 3: **the Knight incident was a deployment**, in which one server of eight did not get the new code. Verifying that every machine runs what you think it runs belongs on this list.)

### 5. Have the procedure for when it happens anyway

A poison message is in the journal and every engine dies on it. What does the person on call do?

- **Halt the affected symbol** and announce it
- **Keep the other partitions trading**, which the split by symbol gives you
- With a fixed build, verified by replay, **resume**. Or, under a documented and audited procedure, skip the message and reject that order back to its sender
- **Tell participants and the regulator exactly what happened**, with sequence numbers

### The whole answer, in one minute

> "Orders come in through gateways and pass in-memory risk checks. A sequencer assigns every input a number, which defines fairness, and journals it with replication before anything acts on it. A single-threaded, in-memory, deterministic engine per group of symbols matches using price-time priority and does millions of orders a second. Fills go back privately, and market data goes out by multicast with sequence numbers for gap recovery. A hot replica consumes the same journal for failover. Because bugs replicate, every release is tested by replaying real days and diffing the output, and all time and randomness enter as sequenced input."

### Reading the diagram

The complete system. Put a skull on one message in the **input journal** and follow it: **which boxes does it reach, and which of them survive?** Then point to the two places where you could have stopped it: one before it was sequenced, and one before the code that mishandles it was ever released.

### What an interviewer will push on

*"You have a hot replica. What failures doesn't that cover?"* Software bugs, since the replica runs the same code on the same input and crashes identically, and replay reproduces it. I'd validate before sequencing, halt a symbol when an invariant fails, gate releases on replaying production journals and diffing outputs and keep the engine fully deterministic so those diffs are meaningful.

> **New words**
> - **Poison message:** an input that causes every consumer that processes it to fail.
> - **Correlated failure:** a failure that affects several redundant components at once for a shared reason.
> - **Invariant:** a condition that must always be true of a system's state.

### Check yourself

**1. A primary and its replica both crash on the same order. Would adding a third replica have helped?**
No. It would run the same code on the same input and crash too. Redundancy doesn't protect against correlated failures.

**2. How can an exchange test a new matching engine build before it touches real orders?**
Replay recorded input journals from real trading days through the build and compare its outputs with those production produced. Any difference is investigated.

**3. The engine needs to close trading at 15:30. Why shouldn't it check the system clock?**
Its behaviour would then depend on when and where it runs, so a replica or a replay could act differently. The close should arrive as a sequenced message.
