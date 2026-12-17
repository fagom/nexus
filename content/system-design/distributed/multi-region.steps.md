## 1
### A region is a place

When a cloud provider says `us-east-1`, it means a group of data centres in Virginia. A **region** is a physical location, and everything you deploy "in the cloud" is in one of them.

Say you build an invoicing product for small businesses and, like most companies at the start, you put all of it in one region, in Virginia. It works beautifully for years. Then two different things happen.

### Problem 1: distance

You sign your first large customer in Singapore, and they say the product feels slow. You test it from your desk and it is fast. They are not imagining it.

Light in an optical fibre travels about 200,000 km a second. Singapore to Virginia is roughly 15,500 km in a straight line, and cables do not run straight. **A round trip takes around 230 ms, before your server has done any work at all.**

Now count round trips for loading the invoices page on a fresh connection:

| Step | Round trips | Time from Singapore |
|---|---|---|
| Open the TCP connection | 1 | 230 ms |
| TLS 1.3 handshake | 1 | 230 ms |
| Load the page shell | 1 | 230 ms |
| Fetch the signed-in user | 1 | 230 ms |
| Fetch the invoices, which needs the user first | 1 | 230 ms |
| **Total** | **5** | **1.15 seconds** |

The same page from New York takes perhaps 100 ms. **No amount of code optimisation touches this.** You can make the query infinitely fast and the page still takes over a second. The only fixes are fewer round trips or less distance.

### Problem 2: everything is in one place

The second thing arrives as a page at 2 am. A serious incident at the provider has taken out core services in that region for five hours.

You did everything right at a smaller scale. You ran in three **availability zones**, which are separate buildings with their own power within the region, so a fire in one building would not have mattered. **But all three are in the same region**, and they share things: regional control systems, regional configuration, a regional network. When the failure is regional, all three go together.

For five hours, every customer on earth cannot send an invoice.

### And often a third: the law

Then a German customer's lawyer asks where their data is stored, and the answer "Virginia" ends the sales call. Many countries and industries have **data residency** requirements, or customers who behave as if they do.

### Three problems, three different fixes

This is the most useful thing to get straight at the outset, because "go multi-region" sounds like one project and is really several.

| Problem | Cheapest thing that may fix it |
|---|---|
| Pages are slow far away | **A CDN** for static files and fewer sequential API calls. Possibly read replicas nearby |
| A regional outage takes us down | **A standby copy in a second region** that we can switch to |
| Data must stay in the EU | **EU customers' data lives in an EU region** |

A company with only the second problem does not need servers answering users on three continents. **Ask which problem you have before drawing three regions.**

### What it costs to be in two places

So that the attraction is balanced from the start:

- Roughly double the infrastructure bill, sometimes more
- Data transfer between regions is billed
- Every deploy, migration and runbook now happens in several places
- And the hard one: **data that exists in two places can disagree.** Most of this lesson is about arranging matters so that it rarely can

### Reading the diagram

Users worldwide on the left, a geo routing box with a tenant directory and, for now, one set of tenants' data in the US. Every arrow from a user in Tokyo or Berlin crosses an ocean to reach that one box.

### What an interviewer will push on

*"Our app is slow for users in Australia. Should we go multi-region?"* Ask what is slow first. If it is static assets, a CDN fixes it in a week. If it is chains of API calls, collapse them into fewer round trips. If dynamic reads still dominate, a regional read replica. A full second writing region comes last, because it is by far the most expensive.

> **New words**
> - **Region:** a geographic location where a cloud provider runs a cluster of data centres.
> - **Availability zone:** an isolated data centre, or group of them, within a region.
> - **Round-trip time (RTT):** the time for a message to reach a server and for the reply to come back.
> - **Data residency:** a requirement that certain data be stored in a particular country or area.

### Check yourself

**1. A page makes four sequential API calls from a client with a 250 ms round trip. What is the minimum load time from network alone, and what is the cheapest improvement?**
One second. Combine the calls into one, or make them in parallel, which takes it towards 250 ms without any new region.

**2. You run in three availability zones. Are you protected against a regional outage?**
No. Zones protect against the loss of a data centre. A failure of the region affects all of its zones.

## 2
### Get the user to the right building

Suppose we have decided: the invoicing product will run in three regions, Virginia, Frankfurt and Singapore. Each has the application servers and a database. The first practical question is mundane. **A person in Jakarta types `app.invoicely.example`. How do their packets end up in Singapore?**

### Option 1: DNS that answers differently

Before a browser can connect, it asks DNS for the IP address of the name. **Nothing says DNS must give everyone the same answer.** A geo-aware DNS service looks at where the query comes from:

```
query from Jakarta   →  app.invoicely.example  =  Singapore's address
query from Munich    →  app.invoicely.example  =  Frankfurt's address
query from Chicago   →  app.invoicely.example  =  Virginia's address
```

Simple, cheap and widely used. It has two rough edges:

- **DNS sees the resolver, which may not be where the user is.** Someone in Jakarta using a resolver elsewhere may be sent to the wrong continent.
- **Answers are cached.** If Singapore fails and you change the answer, clients keep using the old one until their cached copy expires. With a TTL of 60 seconds most move within a minute or two, **and some ignore the TTL entirely.**

### Option 2: anycast

The other common technique announces **the same IP address from many places at once.** Internet routing naturally delivers each packet to the nearest location announcing it. This is how CDNs and services such as AWS Global Accelerator work.

The user connects to an edge location a few milliseconds away, and the provider carries the traffic over its own network to a healthy region. **Failover does not wait for anyone's DNS cache**, because the address never changes.

### Health is part of routing

Either way, "nearest" is only half the rule. The full rule is **the nearest region that is working.** The router checks each region continuously:

```
check every 10 s:  GET https://<region>/healthz

virginia    200  ✓  ✓  ✓
frankfurt   200  ✓  ✓  ✓
singapore   503  ✗  ✗  ✗   → three failures: stop routing here
```

Two details in that small block matter:

- **Require several failures in a row.** One dropped check should not move a continent's traffic.
- **Make the health check mean something.** If `/healthz` returns 200 while the region's database is unreachable, you will route users to a region that cannot serve them.

### The capacity trap

Now play the failure through. Singapore goes unhealthy and its users are sent to Frankfurt. Frankfurt was running at 70% of its capacity. **It has just received another 40% of its normal load.**

It falls over. Its health check fails. Both regions' users are sent to Virginia, **which also falls over.** A one-region outage has been converted into a global one by the failover mechanism.

So a failover plan includes a capacity plan: either each region keeps enough headroom to absorb a neighbour, or the system can scale up quickly enough and sheds load until it has. **"Where does the traffic go, and can that place take it?"** is a question worth asking out loud.

### But nearest is not always correct

There is a subtlety that leads into the next step. A German company's accountant is travelling in Singapore this week and opens the app. Geo-routing sends her to the Singapore region, **and her company's invoices are in Frankfurt.**

Location tells you where the *person* is. It does not tell you where their *data* is. So the routing layer needs one more piece of information: a small **tenant directory** that says which region each customer organisation belongs to.

```
tenant directory
acme-gmbh      → eu
bright-co      → us
lion-pte       → apac
```

The request lands at the nearest entry point, is identified as `acme-gmbh` and is forwarded to Frankfurt. The directory is tiny and changes rarely, so every region can hold a cached copy of all of it.

### Reading the diagram

Geo routing, now labelled with a tenant directory, fans out to three boxes: US, EU and APAC tenants. Trace the travelling accountant: she enters on the APAC side of the map and her request leaves the routing box towards the EU.

### What an interviewer will push on

*"A region fails. Walk me through what happens to a user's requests."* Health checks fail and the router stops choosing that region. With DNS, clients move as caches expire, with anycast almost at once. Then volunteer the two follow-ups: does the receiving region have capacity, and is the user's data available there? Routing traffic to a region without the data fixes nothing.

> **New words**
> - **GeoDNS:** DNS that returns different addresses depending on where the query comes from.
> - **Anycast:** announcing one IP address from many locations so traffic reaches the nearest.
> - **Health check:** an automated probe that decides whether a target should receive traffic.
> - **Tenant directory:** a lookup from a customer organisation to the region that holds its data.

### Check yourself

**1. You change a DNS record to move traffic away from a failed region, with a TTL of 300 seconds. When has all traffic moved?**
Not at any guaranteed time. Most clients move within about five minutes, and some cache for longer. This is one reason to use anycast for fast failover.

**2. Why can automatic failover make an outage worse?**
The surviving regions receive the failed region's traffic. If they lack the capacity, they fail too.

## 3
### Now the hard part: the data

Three regions, each with a database. It is tempting to say each database has a copy of everything and any region can accept any write. Before building that, watch it go wrong once.

### Invoice number 1,042

Acme's invoices must be numbered in sequence, with no gaps or repeats, because tax law says so. The next number is 1,042.

At the same instant:

1. An employee in Munich creates an invoice. **Frankfurt** reads the counter, sees 1,041 and issues **invoice 1,042.**
2. A colleague visiting Singapore creates one. **Singapore** reads its copy of the counter, sees 1,041 and issues **invoice 1,042.**
3. A fifth of a second later, each region hears about the other's write.

Acme has sent two different customers invoice 1,042. **Both regions behaved correctly on the information they had.** There is no clever merge: the PDFs are in two inboxes.

To prevent it, Frankfurt would have to check with Singapore before issuing a number, which puts a 160 ms or longer round trip into every write and means Frankfurt cannot issue invoices when the link is down. That is the CAP trade, in an invoicing app.

### Step around the problem

Look again at the data. **Does Acme's counter ever need to be touched by Bright Co's users?** No. Does Bright Co ever read Acme's invoices? Never.

In a B2B product, almost all data belongs to exactly one customer organisation. So:

> **Give each tenant a home region. All of that tenant's writes happen there.**

```
acme-gmbh   home: Frankfurt   all reads and writes for Acme
bright-co   home: Virginia    all reads and writes for Bright
lion-pte    home: Singapore   all reads and writes for Lion
```

Replay the incident. The colleague in Singapore creates an invoice for Acme. The router sees the tenant and **forwards the request to Frankfurt.** Both invoices are created by the same database, one after the other: 1,042 and 1,043.

There are still three regions writing data, all day. **But any given row is only ever written in one of them.** The conflict is not resolved. It is made impossible.

### What you get

- **Strong consistency within a tenant**, with ordinary transactions in one Postgres
- **Low latency for almost everyone**, since most of a German company's staff are near Frankfurt
- **Data residency**, nearly for free: Acme's data is in the EU because Acme's home is
- **A smaller blast radius**: if Singapore fails, Acme does not notice

### What it costs

- **The travelling user is slow.** Their writes cross the world. That is a small share of requests and an acceptable price.
- **A tenant spread evenly across the globe** has no good home. Some of their staff will always be far away.
- **Moving a tenant is a real operation**: copy the data, catch up, briefly pause their writes, switch the directory entry, verify. You will need tooling for it.
- **Cross-tenant features get harder.** "Total invoices issued today across all customers" now needs data from three regions, usually by shipping events to a central warehouse.

### Some data has no tenant

A few things are global, and each needs a decision:

| Data | Reasonable handling |
|---|---|
| Tax rate tables, feature flags | Written rarely in one place, **replicated read-only** everywhere |
| Login by email, before we know the tenant | A small global index of email → tenant |
| Uniqueness of a company's subdomain | One home region arbitrates signups. A signup taking 300 ms is fine |

The pattern in all three: **keep the globally coordinated data small and rarely written.**

### Watch what residency really covers

One caution. Putting the primary database in Frankfurt does not make the system EU-resident if the logs go to Virginia, the search index is global or the support tool caches customer names in the US. When residency is a requirement, **trace every copy**, including backups and analytics.

### Reading the diagram

The boxes look like the previous step and their meaning has changed. They are not three copies of one database. **They are three databases, each the only writer for its own tenants.** Read the labels as ownership: US tenants, EU tenants, APAC tenants.

### What an interviewer will push on

*"Design this product to run in three regions. How do you handle write conflicts?"* Avoid them: home each tenant, or each user for a consumer app, in one region and route their writes there. Name the data for which that does not work and how you handle it. Reaching for partitioning before conflict resolution is the senior move.

> **New words**
> - **Home region:** the single region responsible for all writes to a given tenant's or user's data.
> - **Write conflict:** two locations accepting incompatible changes to the same data before learning of each other.
> - **Blast radius:** the portion of users or data affected by one failure.

### Check yourself

**1. Two regions both accept bookings for the same hotel room. How would homing fix it?**
Give each hotel a home region and route all bookings for it there. One database then serialises the two requests and refuses the second.

**2. An EU-homed tenant's database is in Frankfurt and application logs containing customer names go to a US log service. Is residency satisfied?**
Very likely not. Residency applies to every copy of the data, including logs.

## 4
### Frankfurt is gone

Homing solved conflicts and introduced a sharp edge. Acme's data is in Frankfurt. **If Frankfurt has a five-hour outage, Acme has a five-hour outage**, and if something worse happens to Frankfurt, Acme's data may be gone.

So each home database needs a copy in another region. This is **disaster recovery**, DR, and it is described with two numbers that you should be able to use fluently.

### The two numbers

Set them on a timeline. The region fails at 14:00.

```
          last copied                  service is
          write                        back
             │         disaster            │
─────────────●────────────╳────────────────●──────▶
          13:59:55      14:00            14:25
             └────┬─────┘ └───────┬────────┘
                RPO               RTO
              5 seconds        25 minutes
```

- **RPO**, recovery point objective: **how much data can we lose?** Measured backwards from the failure. Here, the last 5 seconds of invoices.
- **RTO**, recovery time objective: **how long can we be down?** Measured forwards. Here, 25 minutes.

They are independent. A system can lose no data and take a day to come back, or come back in a minute having lost an hour.

### How the copy is made, and why it is asynchronous

Every write in Frankfurt is streamed to a replica in another EU region, say Ireland.

It could be done **synchronously**: do not tell the user "saved" until Ireland confirms. RPO would be zero. And every save would now wait for a cross-region round trip, and **if Ireland is unreachable, Frankfurt cannot accept invoices.** The standby would have become a second way to have an outage.

So it is normally **asynchronous**: Frankfurt confirms immediately and ships the change a moment later. Writes stay fast. **The price is the RPO**: whatever had not been shipped when Frankfurt died is missing.

### Choosing how ready the standby is

RTO is mostly bought with money. There is a ladder:

| Strategy | What exists in the second region | Typical RTO | Rough extra cost |
|---|---|---|---|
| **Backup and restore** | Backups only | Hours to a day | Small |
| **Pilot light** | Live database replica, no app servers running | Tens of minutes | Moderate |
| **Warm standby** | Replica and a small running copy of the app | Minutes | Significant |
| **Hot standby** | Full-size copy, ready for traffic | A minute or so | **Close to double** |

The right rung comes from asking the business what an hour of downtime costs. For an internal tool, backups are fine. For a payments product, they are not.

### Walk through the failover

It is worth being able to narrate, because the dangerous step is in the middle.

1. **14:00** Alerts: Frankfurt is not responding.
2. **14:06** A human confirms it is a regional failure and decides to fail over.
3. **14:08** **Fence Frankfurt.** Make certain that it cannot accept writes, even if it comes back in two minutes.
4. **14:10** Promote the Irish replica to primary. Note the last change it received: 13:59:55.
5. **14:15** Scale up the app servers in Ireland and check that they are healthy.
6. **14:20** Update the tenant directory: EU tenants → Ireland.
7. **14:25** Verify with a real test invoice. Open the doors.

Step 3 is the one that prevents the worst outcome. If Frankfurt was only cut off and not dead, and it recovers while Ireland is also accepting writes, **you have two primaries for Acme and invoice 1,042 is issued twice again.** This is split brain, from the consensus lesson.

And step 2 is deliberately a person, in many organisations. Automatic regional failover triggered by a false alarm is its own outage.

### The five seconds

Then there is the clean-up that candidates rarely mention. Invoices created between 13:59:55 and 14:00 were confirmed to users and are not in Ireland. You need a plan: tell affected customers, and when Frankfurt's disk becomes readable again, **reconcile the orphaned writes deliberately.** They must not be merged back in automatically.

For an invoicing app there is an extra twist. Ireland's counter does not know that numbers were used in those five seconds, so it may reuse them. Skipping the counter ahead by a safe margin on promotion is the kind of detail that only comes from thinking it through.

### An untested failover does not work

The last point, and the most true one. A failover that has never been run will fail on the day: a secret missing in Ireland, a quota too low, a runbook naming a server that no longer exists. **Run it on purpose, on a schedule**, and measure the RTO you actually get.

And keep **backups as well as replicas.** If someone runs `DELETE FROM invoices`, the replica faithfully deletes them too, within 5 seconds.

### Reading the diagram

A new box: DR replicas, labelled "async · RPO 5 s", with arrows from the regional databases into it. Both words in that label are decisions: asynchronous, so writes stay fast, and five seconds, which is what we have accepted losing to get that.

### What an interviewer will push on

*"What are the RPO and RTO of your design?"* Have numbers. "Async cross-region replication gives an RPO of seconds. A warm standby with a human-approved failover gives an RTO of about 15 minutes. If we needed RPO zero I'd replicate synchronously and accept the extra write latency." Numbers with the price of improving them is the whole answer.

> **New words**
> - **Disaster recovery (DR):** the means of restoring service after the loss of a site or region.
> - **RPO:** recovery point objective. The maximum acceptable data loss, measured in time.
> - **RTO:** recovery time objective. The maximum acceptable time to restore service.
> - **Fencing:** preventing a former primary from accepting writes after another has taken over.

### Check yourself

**1. Backups are taken nightly at 2 am and the region is lost at 6 pm. What is the data loss?**
Up to 16 hours. With nightly backups as the only copy, the RPO is a day.

**2. You have a cross-region replica with 2 seconds of lag. Do you still need backups?**
Yes. Bad writes and accidental deletes replicate within seconds. Backups let you return to a point before the mistake.

## 5
### The question that always comes

Someone, in the design review or the interview, will ask: **"Why not active-active? Let every region accept every write, and then there's no failover at all."**

It is a fair question, and the answer should be better than "it's hard".

### What it would take

If two regions can write the same row, then for every pair of simultaneous writes you need one of two things.

**Option 1: agree before answering.** Every write goes through consensus across regions, as in Spanner or CockroachDB. No conflicts and no data loss when a region dies. The price is paid on every write:

```
write in Frankfurt, regions in Frankfurt, Ireland, Virginia

local work                      5 ms
wait for a majority (Ireland)  25 ms
                              ──────
                               30 ms   per commit, at best
```

Thirty milliseconds with a nearby majority. With replicas on three continents it is 150 ms or more, **per transaction**, and a transaction that reads and writes several times pays more than once.

**Option 2: answer first and reconcile later.** Each region accepts writes locally and they are merged afterwards. Fast. And now you need an answer for every kind of conflict:

| Data | Two regions changed it at once. Then what? |
|---|---|
| A "last seen" timestamp | Take the later one. **Fine** |
| A set of tags on an invoice | Take the union. **Probably fine** |
| A customer's address | Last write wins. **Someone's edit silently disappears** |
| Stock: 1 left, sold in both regions | **No merge exists.** You have sold it twice |
| Account balance | **No safe merge exists** |

The bottom rows are the point. **Conflict resolution works where the data's meaning permits it, and not otherwise.**

### So split the data by what it needs

This is how mature systems end up, and it makes a strong interview answer: not one strategy for the system, but one per kind of data.

| Data in our invoicing product | Strategy | Why |
|---|---|---|
| Invoices, numbering, payments | **Home region**, async DR | Must be correct. Naturally belongs to one tenant |
| Tenant directory, plan and billing status | **Globally consistent**, small | Rarely written. Slow writes are fine |
| Feature flags, tax tables | **Replicated read-only** | One writer, everyone reads |
| "Who is viewing this invoice now" | **Active-active** | Conflicts are harmless |
| Product analytics | **Active-active**, merged later | Counting events commutes |

Most of the value, at a fraction of the cost and risk.

### A consumer product changes the answer

It is worth seeing that the reasoning, and not the conclusion, is what transfers. Netflix serves members from several regions at once, and can, because much of the data, such as viewing history, tolerates brief disagreement. A bank's ledger would make a very different table. **Fill in the table for the product in front of you.**

### Questions to ask before drawing anything

The callout on this step says to ask which failures and which latency targets justify the cost. In practice that is four questions:

1. **What does an hour of downtime cost?** It sets the RTO, and so the budget.
2. **How much data can we lose?** It decides async or synchronous replication.
3. **Where are the users, and what is slow for them today?** It may turn out that a CDN is the project.
4. **Is there a legal requirement on location?** It can force regions regardless of everything else.

### And mind the hidden single region

A trap worth naming. A system can be deployed in three regions and still depend on one: the login service that only runs in Virginia, the deploy pipeline, the feature flag service or the secrets store. When Virginia fails, Frankfurt's servers are healthy and nobody can log in. **List what each region needs in order to serve a request, and check that none of it lives elsewhere.**

### The answer in thirty seconds

> "I'd give each tenant a home region and route their writes there, which avoids cross-region conflicts and handles EU residency. Each home database replicates asynchronously to a second region in the same jurisdiction, so RPO is seconds, with a warm standby and a rehearsed, human-approved failover for an RTO around 15 minutes. Global data is kept small and rarely written. I wouldn't do active-active for invoices, because there's no safe merge for numbering or payments, and I would for things like presence."

### Reading the diagram

The full design. Put three events through it: a user in Tokyo opens the app, Frankfurt loses power and two people at Acme create invoices in the same second from different continents. For each, point at the box that decides what happens.

### What an interviewer will push on

*"The CEO says we can never be down again. Respond as the staff engineer."* Translate it into numbers and prices: what 99.9, 99.99 and a regional-failure-proof design each cost in money, latency and team time. Point out that most outages are caused by our own deploys and config changes, which multi-region does not prevent, so staged rollouts may buy more reliability per rupee.

> **New words**
> - **Active-passive:** one location serves writes and another stands by to take over.
> - **Active-active:** several locations accept writes for the same data at the same time.
> - **Conflict resolution:** the rule for combining incompatible concurrent writes.

### Check yourself

**1. Would you make "number of likes on a post" active-active? Would you make "seats remaining on a flight" active-active?**
Likes, yes: increments from different regions can be added together. Seats, no: two regions can each sell the last one and no merge undoes it.

**2. An app runs in two regions, and its only identity provider runs in one. What is its availability when that region fails?**
New sessions fail everywhere. The hidden dependency makes the system effectively single-region for login.

**3. Why doesn't multi-region protect against a bug in today's release?**
The same code is deployed to every region, so the bug is in all of them. That needs staged rollouts and fast rollback.
