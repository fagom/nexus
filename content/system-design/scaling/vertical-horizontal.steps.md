## 1
### The situation

You built an app where people book badminton courts. You rented one server for about $150 a month and put everything on it: the web server, your code and the database. It has 4 CPU cores and 16 GB of memory.

For a year this was a perfectly good decision. Then more clubs signed up and traffic doubled every six months. Now, every evening at 7 pm when people book for the weekend, pages take eight seconds and some bookings fail.

### First, understand what has actually run out

"The server is overloaded" is not a diagnosis. A server has four things it can run out of, and they feel different:

| Resource | What it is | How you know it has run out | Typical culprit |
|---|---|---|---|
| **CPU** | The ability to compute | Processor near 100%, everything slow together | Rendering, encryption, expensive queries |
| **Memory** | Working space for running programs | Processes get killed, or the machine swaps to disk and crawls | Big caches, too many processes, leaks |
| **Disk I/O** | How fast it can read and write storage | CPU looks fine but queries hang | A database without enough memory or an index |
| **Network** | How much it can send and receive | Downloads crawl, small requests are fine | Serving images or video |

This matters because **the fix depends on which one it is.** Adding cores to a machine that is waiting on its disk buys you nothing. In our story it is the CPU.

### Before spending anything, look for something stupid

A surprising number of "we need to scale" moments are one bad query. If the booking page scans a table of two million old bookings because nobody added an index, a ten-minute fix gives you more headroom than a month of infrastructure work. Profile first. In an interview, "I'd check what the CPU is doing before adding hardware" is a good sentence to have said.

Let us assume you checked, and the app is simply busy doing legitimate work.

### There are exactly two ways to get more capacity

Think of a restaurant with one cook who cannot keep up.

- You can get **a faster cook.** Same kitchen, same process, more output. This is **vertical scaling**: replace the machine with a bigger one.
- Or you can get **more cooks.** Now you need someone at the door handing out orders, and the cooks must not keep important things in their heads that the others need. This is **horizontal scaling**: add more machines.

Everything in this lesson is the consequences of those two choices. Real systems use both, for different parts.

### Reading the diagram

One box, holding both the app and the database, taking 3,000 requests a second at peak. At the top, note **blast radius: 100%**. That means if this machine fails, all of your users are affected. Watch that number as we go. It is as important as the capacity.

> **New words**
> - **Core:** one processing unit inside a CPU. Four cores can do about four things truly at once.
> - **Swapping:** using disk as overflow when memory is full. It is thousands of times slower than memory.
> - **Profile:** measure where a program spends its time or resources.
> - **Blast radius:** how much is affected when one component fails.

### Check yourself

**1. Your server's CPU sits at 15% and pages take 6 seconds. Would a machine with four times the cores help?**
Almost certainly not. CPU is not what has run out. Look at the disk, at slow queries, and at calls to other services.

**2. Name the two basic ways to add capacity.**
Make the machine bigger (vertical) or add more machines (horizontal).

## 2
### The idea: change nothing but the machine

You go to your cloud provider's console and change the server from 4 cores and 16 GB to **32 cores and 256 GB**. You stop the machine, start it on the new hardware, and go to lunch.

That is the whole procedure. It is called **scaling up**.

### Why this is underrated

It is easy to read this as the unsophisticated option. Look at what you *did not* have to do:

- You did not change any code.
- You did not add a load balancer.
- You did not have to work out how two servers share user sessions.
- You did not split your database, so every query, join and transaction still works.
- You did not create any new way for the system to fail.

It took an afternoon. The horizontal version of the same upgrade might take a month of engineering. **If an engineer's month costs more than a year of the bigger machine, and it usually does, the bigger machine is the better engineering decision.**

### The arithmetic

| | Before | After |
|---|---|---|
| Cores | 4 | 32 |
| Memory | 16 GB | 256 GB |
| Cost per month | about $150 | about $1,400 |
| Machines to look after | 1 | 1 |
| Users affected if it dies | 100% | **100%** |

About nine times the money for eight times the cores and sixteen times the memory. The last row did not move at all. Remember that, because it is the problem the next step is about.

### Why databases especially love this

For a database, memory is worth a great deal. If the data people actually query fits in memory, reads take microseconds. If it does not, they go to disk and take far longer. So moving a database from 16 GB to 256 GB can make it dramatically faster for reasons that have nothing to do with the core count, simply because **the working data now fits.**

And splitting a database across machines is one of the hardest things in this course. So for databases in particular, "buy a bigger one" is very often right for *years*. Single machines with over a hundred cores and terabytes of memory are ordinary things to rent.

### But more cores does not mean proportionally more speed

Going from 4 to 32 cores does not automatically give you 8 times the throughput, for two reasons.

1. **Your program has to be able to use them.** A Node.js process runs your JavaScript on one core. On a 32-core machine it will use one and leave 31 idle, unless you run many processes.
2. **Some work cannot be parallel.** If every booking takes a lock on the same row, those bookings happen one at a time no matter how many cores are available.

So after scaling up, check that all the cores are actually busy.

### How to say this in an interview

Candidates often reach for microservices and sharding in the first five minutes, because it sounds senior. It usually has the opposite effect. Something like this lands much better:

> "At this scale a single Postgres on a large machine, with a standby for failover, is comfortable. I'd scale that up first because it keeps transactions and joins. The signal to do something more complicated would be writes approaching what one primary can take, and we're nowhere near that."

That answer contains a choice, a reason, and the condition under which you would change your mind.

### Reading the diagram

It is the same single box, with bigger numbers on it. **Cost** jumped from 150 to 1,400. **Machines** is still 1, and **blast radius** is still 100%.

### What an interviewer will push on

*"What downtime does the upgrade cause?"* Resizing usually means a restart, so minutes. You can reduce that to seconds by preparing a bigger replica, letting it catch up with the data, and then failing over to it.

> **New words**
> - **Vertical scaling (scaling up):** getting more capacity by using a bigger machine.
> - **Working set:** the part of the data that is being actively used.
> - **Lock:** a mechanism that lets only one operation touch something at a time.
> - **Standby:** a second copy of a system, ready to take over if the first fails.

### Check yourself

**1. You move a Python web app from 2 cores to 16 and throughput does not change. Give a likely reason.**
It is running as a single process that can only use about one core. Run more worker processes so the other cores have something to do.

**2. Why is scaling up particularly attractive for a relational database?**
Because splitting a database across machines is hard and gives up easy joins and transactions, while more memory and cores speed it up with no change at all.

## 3
### If it is so easy, why ever stop?

A year later the app has grown again. You can keep going up. Here is what that path looks like, with illustrative prices:

| Cores | Cost per month | Cost per core |
|---|---|---|
| 4 | $150 | $38 |
| 32 | $1,400 | $44 |
| 96 | $5,500 | $57 |
| 224 | $20,000 | $89 |
| 448 | $55,000 | $123 |
| Bigger than that | Not on the menu | |

There are four separate problems in and around that table.

### Problem 1: the price curve bends

In the middle of the range, doubling the machine roughly doubles the price. At the top, you are buying exotic hardware that few customers need, and each extra core costs several times what it did. The last factor of two can be the most expensive thing on your bill.

### Problem 2: there is a ceiling

At some point there is no bigger machine. If your only plan was "scale up", then on the day you outgrow the largest one **you have no next move**, and the alternative is a redesign that takes a year, performed under pressure, on a system that is already failing. That is why you want to know roughly how far away the ceiling is.

### Problem 3: you pay for the peak, all the time

Your app is busy from 6 pm to 10 pm and nearly idle at 4 am. A single big machine has to be sized for 7 pm on a Saturday, and then you pay for that size at 4 am on a Tuesday. You cannot make it smaller for the night without restarting it.

### Problem 4: one machine is one failure

This is the one that usually forces the change, long before the ceiling does.

Machines fail: a disk dies, the power supply goes, the operating system crashes, the provider retires the hardware. Suppose your one machine is down for a total of **three days a year**, over a few incidents. During each one, **every user is down, completely.** No bookings, no logins, no page.

And notice that a bigger machine does nothing for this. A $55,000 server has a power supply too. **Vertical scaling buys capacity. It buys no availability at all.**

It also makes ordinary work frightening. An operating system update needs a reboot, so it needs downtime. A bad deploy takes out everyone at once, because there is nowhere to try it first.

### "Can't I just have two big machines, one as a backup?"

Yes, and for a database that is exactly what people do: a primary and a standby. It solves much of problem 4. It does not solve 1, 2 or 3, and it doubles the bill while the standby mostly sits there. For the stateless part of the app, the next step offers a much better deal.

### A way to decide

Keep scaling up while **all** of these are true:

- You are comfortably below the largest machine, say under a quarter of it.
- The price per unit of capacity is still reasonable.
- Some downtime in a bad month is acceptable to the business.

When one of them stops being true, it is time to scale out, at least for the part of the system where that hurts.

### Reading the diagram

Nothing has been added. This step is here to make you look at two numbers together: **machines: 1** and **blast radius: 100%**. Those two are the same fact.

### What an interviewer will push on

*"Your design has one database server. Isn't that a single point of failure?"* Do not defend it as it is, and do not jump to sharding. Separate the two problems: "For availability I'd add a standby in another zone with automatic failover. For capacity it's fine for now. Those are different problems with different fixes."

> **New words**
> - **Single point of failure:** a component whose failure takes down the whole system.
> - **Availability:** the share of time a system is working for its users.
> - **Failover:** switching to a backup when the main component fails.

### Check yourself

**1. A company responds to repeated outages by moving to a server twice as large. Will it help?**
Only if the outages were caused by running out of capacity. If they were hardware failures, deploys or crashes, a bigger single machine fails just as completely.

**2. Traffic at peak is 10 times traffic at night. Which approach can save money from that fact?**
Horizontal, because you can run fewer machines at night. One big machine costs the same all day.

## 4
### The idea: several ordinary machines

Instead of one huge machine, run four modest ones, all with identical copies of your code. Put something in front that hands each incoming request to one of them. That something is a **load balancer**, and it gets a lesson of its own next.

The database moves to its own machine, since we do not want four of those. So the picture becomes:

```
            users
              |
        load balancer
        /    |   |   \
     app-1 app-2 app-3 app-4
        \    |   |   /
           database
```

### Follow two requests

1. Arjun opens the booking page. The load balancer gives his request to **app-2**. app-2 reads the free slots from the database and answers.
2. Arjun taps "Book 7 pm". The load balancer gives *this* request to **app-4**, which has never heard of him. app-4 checks his session, writes the booking to the database and answers.

Arjun noticed nothing. **That is the goal: it should not matter which machine answers.**

### What you just bought

- **Capacity.** If each machine handles 3,000 requests a second, four handle about 12,000. Need more, add a fifth.
- **Availability.** app-3's disk dies. The load balancer stops sending it traffic. Three machines carry on. Blast radius has gone from 100% to **25%**, and if the balancer notices quickly, most users see nothing.
- **Safe deploys.** Update app-1, watch it for ten minutes, then do the other three. A bad release is caught while it affects a quarter of traffic.
- **A flexible bill.** Run eight in the evening and two at night.

### What it asks of your code

Here is the catch, and it is a real one. Look at what would have happened to Arjun if the app had been written like this:

```python
sessions = {}   # lives in this process's memory

def login(user):
    sid = new_id()
    sessions[sid] = user    # only THIS server knows
    return sid
```

He logs in on app-2, which remembers him. His next request lands on app-4, whose `sessions` dictionary is empty. **He is logged out.** On one server this code worked perfectly for years. On two it is broken.

The same is true of a profile photo saved to the local disk, a counter kept in a variable, and a "run this every night" timer inside the app (now four of them run it, and everyone gets four reminder emails).

The rule: **nothing that must survive the request may live only on one machine.** Servers that obey this are called stateless, and making them so is the subject of a lesson of its own.

### New costs, stated honestly

- You have a **new component**, the load balancer, which can itself fail.
- There are **network calls** where there used to be none. The app and the database now talk over the network.
- **Debugging is harder.** "Check the logs" now means logs from four machines, so you need them collected in one place.
- **The database is still one machine.** You have scaled the app tier. If the database was the bottleneck, adding app servers can make things *worse*, by sending it more simultaneous queries.

That last one catches people. Scaling out one tier moves the bottleneck to the next.

### Reading the diagram

Requests arrive at the load balancer and fan out to four app servers, which all talk to one database, itself scaled up. Look at the top: capacity is 12,000 requests a second, four times before, cost is about 1,100, and blast radius is 25%.

### What an interviewer will push on

*"You went from 1 app server to 10 and throughput only doubled. Why?"* Something shared is now the limit. The usual suspects are the database, its connection limit, or a lock. Say how you would confirm it: look at database CPU and at how long requests spend waiting for a connection.

> **New words**
> - **Horizontal scaling (scaling out):** getting more capacity by adding more machines.
> - **Load balancer:** a component that receives requests and spreads them across several servers.
> - **App tier:** the layer of servers running your application code.
> - **Stateless:** a server that keeps nothing between requests that another server would need.
> - **Bottleneck:** the part of a system that limits the capacity of the whole.

### Check yourself

**1. After going from one server to three, users receive every reminder email three times. Why?**
The scheduled job lives inside the app, so each copy of the app runs it. Move it to one scheduler, or have the copies take a lock so only one runs it.

**2. You have 5 servers and one fails. What is the blast radius, and what else should you check?**
About 20%. Check that the remaining four can carry the full peak traffic, or the failure will spread.

## 5
### The last piece: let the number of servers change by itself

Once any server can handle any request, a new possibility opens. **If servers are interchangeable, a program can add and remove them.**

Look at a day of traffic for the booking app:

| Time | Requests a second | Servers needed, at 1,500 each |
|---|---|---|
| 4 am | 800 | 1, but keep 2 for safety |
| 11 am | 4,500 | 3 |
| 7 pm | 12,000 | 8, plus one spare: 9 |
| 11 pm | 3,000 | 2 |

Sized for 7 pm all day, you run 9 servers for 24 hours: **216 server-hours.** Following the curve, it might be closer to **100.** That is roughly half the bill, for the same experience.

### How it works

An autoscaler is a loop:

```python
while True:
    cpu = average_cpu(servers)
    if cpu > 65 and len(servers) < 20:
        servers.add()
    elif cpu < 35 and len(servers) > 2:
        servers.remove_one()   # drain it first
    sleep(60)
```

Four decisions are hiding in those lines, and each is worth being able to explain.

- **Add at 65%, not at 95%**, because latency has already exploded by 95%, and the new server will take minutes to arrive.
- **Remove at 35%, well below the add threshold.** If both were 65%, adding a server would drop the average below the line, which would remove it, which would raise the average again. That oscillation is called flapping.
- **A minimum of 2**, so a single failure at 4 am is not an outage.
- **A maximum of 20**, so a bug or an attack cannot spend your month's budget overnight.

### Choosing what to scale on

CPU is the usual default, and it is sometimes the wrong signal. A server that spends its time waiting on a slow API can be completely stuck at 20% CPU. For web requests, **requests in flight per server** is often better. For workers processing a queue, **how long the oldest job has been waiting** is usually best, because it is nearly a direct measure of the pain.

### Why it does not save you from spikes

Time how long it takes to get a new server helping:

1. The metric has to rise and be noticed: **about 60 seconds**
2. The machine has to be provisioned and boot: **60 to 180 seconds**
3. Your app has to start and pass its health check: **about 30 seconds**
4. Caches and connection pools have to warm up: **perhaps another minute**

That is **three to six minutes.** Now a popular club opens tournament bookings at exactly 7:00:00 and traffic goes up five times in ten seconds. The autoscaler will help at around 7:05, by which time the site has been down for five minutes.

So the full answer has three parts: **autoscaling for the daily curve, headroom for sudden spikes, and scheduled scaling for spikes you know about.** If you know about 7 pm, add the servers at 6:45.

### The rule of thumb to leave with

> **Scale stateless things out. Scale stateful things up, until you can't.**

App servers are cheap to multiply, so multiply them. Databases are hard to split, so give them a bigger machine, a replica and a cache, and postpone splitting them until the numbers force it.

### Reading the diagram

The app servers have become a pool that can be anywhere from 2 to 20 instances, with an autoscaler watching it and adjusting the size. The database stays as one component behind them. **Blast radius** is now about 12%, because with more servers, each failure matters less.

### What an interviewer will push on

*"Your autoscaler added 15 servers during a spike and then the database fell over. What happened?"* Each app server opens a pool of database connections. Fifteen new servers with 20 connections each is 300 new connections, arriving at the worst moment. The fixes: cap connections, put a connection pooler in front of the database, and set the autoscaler's maximum with the database's limits in mind.

> **New words**
> - **Autoscaler:** a system that adds or removes servers automatically based on measurements.
> - **Instance:** one running server, usually a virtual machine or container.
> - **Flapping:** rapidly switching back and forth between two states.
> - **Warm up:** the period in which a new server fills its caches and opens its connections before it performs normally.
> - **Stateful:** holding data that must not be lost, such as a database.

### Check yourself

**1. Why set the scale-down threshold much lower than the scale-up threshold?**
To avoid flapping. If they are close, adding a server immediately makes it look right to remove one, and the system oscillates.

**2. A sale starts at noon tomorrow and you expect 8 times normal traffic. Your autoscaler is well tuned. Is that enough?**
No. It reacts in minutes and the spike arrives in seconds. Scale up in advance on a schedule, and load test at that level first.

**3. Which is harder to autoscale, a web tier or a primary database, and why?**
The database. It holds state, so a new node needs a copy of the data and a way to share writes. A web server can be created from nothing in minutes.
