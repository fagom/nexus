## 1
### You did everything right

You run a help desk product. Companies use it to answer their customers' emails, and each company is a **workspace.** There are 10,000 of them.

The system is well built. Forty application servers behind a load balancer, so a server can die unnoticed. A database with a replica, so the primary can fail over. A cache cluster. Three availability zones. If someone asked whether it has a single point of failure, you would say no.

Now three ordinary days.

### Tuesday: a deploy

An engineer ships a change to how email signatures are parsed. It passed review and tests. It has a bug: a certain malformed signature sends the parser into an infinite loop.

The deploy rolls out to all 40 servers in eleven minutes. **All 40 now have the bug.** Redundancy protects you when one server differs from the others by being broken. Here they are all identically broken.

**10,000 workspaces are down.**

### Friday: one customer

A retailer, one workspace out of 10,000, misconfigures an auto-responder. It replies to an auto-responder at their supplier, which replies back. **Within an hour they have generated 6 million tickets.**

All workspaces share one database. Its CPU goes to 100% and stays there. A dentist in Pune, with three staff and forty emails a day, **cannot open the product because of a retailer they have never heard of.**

**10,000 workspaces are down**, because of one.

### Sunday: a migration

A schema change takes an unexpected lock on the `tickets` table for 25 minutes.

There is one `tickets` table. **10,000 workspaces are down.**

### See what they have in common

Three completely different causes: code, a customer's behaviour and an operator's action. **The same outcome, to the digit.** And none of the redundancy helped with any of them, because redundancy addresses a different question:

| Question | Answered by |
|---|---|
| What if a **machine** fails? | Redundant servers, replicas |
| What if a **building** fails? | Multiple availability zones |
| What if **our code, our config or one customer's data** is the problem? | **Nothing we have built so far** |

The third row is, at most companies, **the cause of the majority of serious outages.** A bad deploy or a bad config change is far more common than a data centre catching fire.

### The name for the thing that is too big

The useful concept is **blast radius**: when something goes wrong, what fraction of your customers does it reach?

In this architecture the answer is **100%, for almost any cause**, because everything is shared by everyone. So the question of the lesson is not "how do we prevent failures?", which we try to do and will never finish. It is:

> **How do we make it so that when something goes wrong, it goes wrong for only a few?**

Ships have faced the same problem for a long time. A hull is divided by watertight walls into compartments, so that a hole floods one compartment and not the ship. **The builders do not know where the hole will be.** That is the property we want: containment that works for causes we have not thought of.

### Reading the diagram

About as simple as a diagram gets: workspaces on one side and one stack on the other, app plus database plus cache. Inside that box it is all redundant. Draw a circle around what a bad deploy on Tuesday reaches. The circle is the whole box.

### What an interviewer will push on

*"Your service runs in three zones with replicas everywhere. What can still take down all customers at once?"* A bad deploy or config push, a poison request or a runaway tenant on shared infrastructure, a bad migration and an expired certificate. These are correlated failures, and replicas do not help because every replica shares the cause.

> **New words**
> - **Blast radius:** the share of users or systems affected by a single failure.
> - **Correlated failure:** a failure that hits many components at once because they share a cause.
> - **Poison request:** a request that triggers a bug and harms whatever processes it.
> - **Noisy neighbour:** one tenant whose usage degrades the service for others sharing its resources.

### Check yourself

**1. Why doesn't running 40 identical servers protect against a bug in today's release?**
All 40 run the same release, so all 40 have the bug. Redundancy helps with independent failures and this one is shared.

**2. One customer's runaway integration saturates a shared database. What is the blast radius?**
Every customer on that database.

## 2
### Build it fifty times

The solution is almost blunt. If one stack shared by 10,000 workspaces means every failure reaches 10,000 workspaces, then **have 50 stacks, each serving 200.**

Each one is called a **cell.**

### What is in a cell

Everything needed to serve its customers:

```
cell 07                              serves 200 workspaces
├── app servers        × 4
├── Postgres           primary + replica
├── Redis
├── search index
├── job queue + workers
└── its own dashboards and alerts
```

Cell 8 contains the same things, separately. **Its own database, its own cache, its own queue.** It has never heard of cell 7.

This is the part that must not be compromised, so it is worth stating as a test:

> **If cell 7 vanished completely, would cell 8 notice?** The answer must be no.

Fifty sets of app servers in front of one shared database are not cells. They are one system with extra steps, and Friday's retailer would still take out everybody.

### A useful picture

Think of an apartment building against a chain of small hotels. In the building, everyone shares one water tank: if it is contaminated, every flat is affected. In the chain, **each hotel has its own tank, kitchen and generator.** The hotels are identical, run from the same manual and completely indifferent to each other's plumbing.

### Replay the three days

Put the same three events into the new arrangement.

**Tuesday, the signature bug.** Deploys no longer go to everything at once. The change goes to **cell 1 first.** Cell 1's parser starts looping, its alerts fire in six minutes and the rollout stops.

- Before: 10,000 workspaces. **After: 200**

**Friday, the retailer.** They are in cell 23. Their 6 million tickets saturate **cell 23's database.** The dentist in Pune is in cell 41, and has an ordinary Friday.

- Before: 10,000. **After: 200**

**Sunday, the migration.** Migrations run cell by cell. The unexpected lock appears on **the first cell's** `tickets` table, someone sees it and the other 49 are never touched.

- Before: 10,000. **After: 200**

**Each of the three incidents still happened.** Nothing was prevented. Each was reduced from everybody to 2% of customers, and nobody had to predict which incident it would be.

### How big should a cell be?

It is the main design parameter, and it is a trade:

| Cells | Customers per cell | Blast radius | Overhead |
|---:|---:|---:|---|
| 5 | 2,000 | 20% | Low |
| **50** | **200** | **2%** | **Moderate** |
| 500 | 20 | 0.2% | High: 500 databases to run |

Two things bound it in practice. A cell must be **big enough to hold your largest customer comfortably.** And it should be **small enough that you have load-tested a full one**, which is a quietly excellent property: a cell has a known maximum size, and you grow by adding cells, so you never run a configuration larger than one you have tested. The single big stack, by contrast, is at a size nobody has ever seen before, every day.

### Very large customers

Real customer sizes are not even. If one customer is 15% of your traffic, give them **a cell of their own.** It protects others from them and them from others, and it is often something they will pay for.

### How do you run fifty of anything?

The natural objection, and the answer is a requirement: **cells must be identical and created by code.** One infrastructure template, one deploy pipeline and a cell is an argument to it:

```
terraform apply -var cell=51
```

If building a cell involves a person following a wiki page, fifty cells will drift into fifty slightly different systems and you will have made operations much worse. **Automation is the entry fee.**

### Reading the diagram

Cells 1, 2 and "3 … 50", each with its own app, database and cache, and a box marked bad deploy. Note that there are no lines *between* the cells. That absence is the architecture.

One question is left open by the picture. A request arrives from the dentist in Pune. **How does it find cell 41?** That is the next step.

### What an interviewer will push on

*"What's the difference between sharding the database and cell-based architecture?"* Sharding splits the data, while app servers, caches and deploys usually remain shared, so a bad release or a shared cache still affects everyone. A cell partitions the whole stack, including deploys, so it bounds failures from code and config as well as from data.

> **New words**
> - **Cell:** an independent, complete instance of a system's stack that serves a subset of customers.
> - **Infrastructure as code:** defining infrastructure in version-controlled files that tools apply, so environments can be reproduced exactly.

### Check yourself

**1. A company runs 20 groups of app servers, all using one shared Postgres. Are these cells?**
No. A database failure or a runaway tenant still affects all 20. Cells do not share stateful dependencies.

**2. With 25 cells of equal size, what is the expected blast radius of a bug that is caught in the first cell it is deployed to?**
One cell: 4% of customers.

## 3
### Finding your cell

The dentist in Pune types `smile.helpdesk.example` and presses enter. Their tickets exist in cell 41's database and nowhere else. **If this request goes to any other cell, the product is empty.**

So something in front of all the cells must answer one question: **which cell is this workspace in?** That something is the **cell router.**

### It is a lookup

The entire logic:

```python
def route(request):
    workspace = request.host.split(".")[0]   # "smile"
    cell = mapping[workspace]                # "cell-41"
    return forward(request, to=cell)
```

And `mapping` is a small table:

```
workspace     cell
smile         41
bigretail     23
acme          07
lion-travel   41
```

10,000 rows of two short strings. **A few hundred kilobytes.** It fits in the memory of every router instance with room to spare.

### Why assign, and not hash?

A natural instinct is to skip the table and compute `hash(workspace) % 50`. It routes fine and it takes away things you will want:

- *Move `bigretail` to a cell of its own.* **With a hash you cannot.** With a table, you change one row
- *Cell 23 is full, so put new signups elsewhere.* A hash does not care that it is full
- *Add cell 51.* With modulo, **almost every workspace's answer changes**, which means moving almost all data

An explicit table gives you **placement as a decision.** At this size it costs nothing.

### The router is the one shared thing

Now look at what we have created. We went to great lengths so that no component is shared by all customers, **and then put one in front of all of them.** If the router fails, all 50 healthy cells are unreachable. If a bad change to it ships, the blast radius is 100% again.

You cannot avoid having it. So the design goal is to make it **so simple that it almost never needs to change and almost cannot fail.** The callout on the step says exactly this: it must be very simple.

Concretely:

| Property | How |
|---|---|
| **No business logic** | It maps a name to a cell. No parsing of email signatures |
| **No database on the request path** | The table is held **in memory** in each instance, refreshed in the background |
| **Stateless** | Any instance can serve any request. Run many, across zones |
| **Survives its control plane** | If the service that edits the table is down, routers **keep using the last copy they have** |
| **Changed rarely, deployed slowly** | New router code goes out to a small share of traffic first, over days |

The fourth row deserves a moment. There are two different systems here: the **control plane**, which creates cells and edits the mapping, and the **data plane**, which routes and serves requests. **The data plane must keep working when the control plane is broken.** Signups and migrations can wait an hour. Customers reading their tickets cannot. AWS calls this property static stability.

### How does it know the workspace?

It has to be able to tell from the request, **cheaply, before any real work.** Common choices:

- the **subdomain**: `smile.helpdesk.example`
- a **path prefix**: `/w/smile/tickets`
- a claim in the **signed session token**
- a header, on internal API calls

This is worth deciding early in a product's life. **If the tenant can only be identified by looking something up in the tenant's own database, you cannot route at all.** A related consequence: ids that embed the tenant or cell, so that an incoming webhook for ticket `c41_t_88213` can be routed without searching 50 databases.

### The awkward requests

A few things do not arrive with a workspace attached, and each needs an answer:

| Request | Handling |
|---|---|
| Signup, workspace does not exist yet | Control plane picks a cell with room and writes the row |
| "Log in", user typed only their email | A small global index of email → workspace |
| Inbound customer email to `support@smile.example` | Mail ingestion resolves the domain through the same mapping |
| A link in an old email | Keep the workspace in the URL |

### And check on the inside

A last safeguard that is cheap and valuable: **each cell verifies that a request is for one of its own workspaces** and refuses otherwise. If a routing bug ever sends Acme's traffic to cell 41, you want a loud error and not a quiet cross-customer incident.

### Reading the diagram

The missing box has arrived: **cell router, workspace → cell**, with an arrow to each cell. Trace the dentist's request through it. Then do the uncomfortable exercise: cross out the router and describe what customers see.

### What an interviewer will push on

*"Isn't the router a single point of failure?"* It is shared, so it is kept minimal: a stateless lookup with the mapping in memory, many instances across zones, no dependency on the control plane to serve traffic and very conservative deploys. You reduce the shared part to something simple enough to trust.

> **New words**
> - **Cell router:** the thin layer that maps each request to the cell responsible for it.
> - **Control plane / data plane:** the systems that configure and manage / the systems that serve live requests.
> - **Static stability:** the property that a system keeps serving with its existing state when the systems that change that state are unavailable.

### Check yourself

**1. The service that manages the workspace-to-cell mapping is down for 40 minutes. Should customers notice?**
Existing customers should not. Routers keep serving from their in-memory copy. New signups and migrations wait.

**2. Why use a lookup table and not `hash(workspace) % number_of_cells`?**
A table lets you choose placement, move a single customer and add cells without reshuffling everyone.

## 4
### Deploy like you expect to be wrong

Cells limit how far a failure spreads **in space.** To get the full benefit against the most common cause of outages, your own releases, you have to also limit how fast a change spreads **in time.**

Consider a company that built 50 perfect cells and kept its old deploy script, which updates all of them in parallel. Tuesday's signature bug reaches all 50 in eleven minutes. **Blast radius: 100%.** They have paid for watertight compartments and left every door open.

### Waves

So a release travels in stages, each larger than the last, with a pause to look before continuing:

| Wave | Cells | Customers exposed | Then wait |
|---|---|---:|---|
| 0 | An internal cell, used by your own staff | **0** | 2 hours |
| 1 | **One cell** | **2%** | 6 hours |
| 2 | 5 cells | 12% | 6 hours |
| 3 | 15 cells | 42% | 12 hours |
| 4 | The rest | 100% | |

A release takes a day or so to reach everyone. **That is the price, and it is a good one.**

The wait in each row is called **bake time**, and it is not ceremony. Many bugs take a while to show: a memory leak needs hours, and a bug in the invoice job needs the invoice job to run.

### Stop on evidence, automatically

"Pause to look" must not mean that a tired person glances at a graph. After each wave, the pipeline compares the cells that have the new version against those that do not:

```python
def safe_to_continue(new_cells, old_cells):
    checks = [
        error_rate(new_cells) < 1.5 * error_rate(old_cells),
        p99(new_cells)        < 1.3 * p99(old_cells),
        tickets_sent(new_cells) > 0.9 * expected(new_cells),
    ]
    return all(checks)
```

Three things to notice in it:

- **It compares with cells still on the old version**, at the same moment. Monday morning is busier than Sunday night, and a control group cancels that out
- **It measures per cell.** If cell 1's error rate triples and you look at the global average across 50 cells, **the graph moves by 4% and nobody notices.** Every dashboard and alert needs a cell dimension
- **The last check is a business signal.** A bug that silently stops emails from being sent produces no errors at all. "Are customers still doing the main thing?" catches it

### Play Tuesday again, with times

- **10:00** New parser deployed to the internal cell. Staff emails happen not to include the malformed signature. All green
- **12:00** Wave 1: cell 1, 200 workspaces
- **12:06** Cell 1's CPU pins. p99 is 8× that of the other cells
- **12:07** The check fails. **The pipeline halts and rolls cell 1 back**
- **12:11** Cell 1 is healthy
- **12:12** The engineer gets a message with the graph attached

**200 workspaces had a bad eleven minutes. 9,800 never knew.** No one was paged to make a decision.

### It is not only code

This is where teams get caught after they have done the above. **Anything that changes production behaviour must travel in waves**, or it is a door through every wall:

- **Feature flags**, which can flip for everyone in one second
- **Configuration** changes
- **Database migrations**
- **Infrastructure** changes
- **Scheduled jobs**: if all 50 cells run the new report at midnight on the 1st, a bug in it hits all 50 at midnight on the 1st

A number of the largest public outages in the industry have been a configuration change pushed globally, in seconds, by a system built to push things globally in seconds.

### Emergencies

A fair question: a security hole must be closed now, and the pipeline takes a day. You want **a faster path, defined in advance**, with shorter bakes, the same order and the same automated checks. What you do not want is a button that deploys to everything at once, because it will be used on the worst day, under stress, with a change written in a hurry.

### Where the walls leak

To be complete, some failures cross cells anyway, and naming them is a good interview moment:

- **The router**, as discussed
- **Shared external dependencies**: your one email provider goes down
- **Anything global**: the identity service, DNS, a certificate that expires on the same day in every cell
- **A poison input that reaches many cells**: a spam campaign that sends the malformed signature to customers in all 50 at once. **If the bug is already everywhere, waves do not help**

Cells reduce correlated failure a great deal. They do not abolish it.

### Reading the diagram

A new box: **only 2% of customers hit.** That is the payoff of everything so far, and it is a number. Trace how it is earned: the bad deploy touches one cell, that cell shares nothing with the others and the rollout had not yet gone further.

### What an interviewer will push on

*"How do you deploy safely to a service with 50 cells?"* In waves with bake time: internal, one cell, a few, then the rest, with automated comparison of new against old cells on errors, latency and a business metric, and automatic rollback. Add that config and flags go through the same process, which is the part people miss.

> **New words**
> - **Wave deployment:** releasing a change to progressively larger groups with checks between them.
> - **Bake time:** the period a change is observed in production before it is rolled out further.
> - **Automated rollback:** reverting a change without human action when health checks fail.

### Check yourself

**1. You have 40 cells and deploy code in waves. A config change is pushed to all cells in 30 seconds. What is the blast radius of a bad config value?**
100%. Config must be rolled out in waves too.

**2. Why compare the new cells with cells on the old version, and not with the same cells yesterday?**
Traffic and behaviour vary by time. A control group at the same moment isolates the effect of the change.

## 5
### What you have signed up for

Cells are a genuinely strong architecture, used by AWS for many of its services and by Slack and others in various forms. They are also a large commitment, and the last step is the bill, followed by when not to pay it.

### Cost 1: idle capacity, fifty times

One big stack needs headroom for its peak. **Fifty small ones each need their own headroom**, because a quiet cell cannot lend its spare CPU to a busy one.

```
one stack:   peak 400 cores  → provision 520

50 cells:    each peaks at 8 cores on average,
             but not at the same time, and each
             needs room for its own bad day
             → 50 × 14 = 700 cores
```

Add 50 databases with replicas, 50 caches and 50 sets of monitoring. **A bill 20 to 40% higher for the same customers is a reasonable expectation.**

### Cost 2: moving customers

Cells do not stay balanced. A startup in cell 12 goes from 5 agents to 900 and is crowding its neighbours. **You need to move it to another cell, while it is using the product.** That is a piece of engineering in itself:

1. Copy the workspace's data to the new cell, while it stays live
2. Stream the changes made since the copy began, until the new cell is seconds behind
3. **Pause the workspace's writes** briefly
4. Apply the last changes and verify counts
5. **Flip its row in the mapping table**
6. Resume. Keep the old copy for a while in case, then delete it

It must be automated, repeatable and reversible, because it will be run at unfortunate times. Teams often underestimate this and discover it the first time a cell fills up.

### Cost 3: questions about everybody

This used to be one line:

```sql
SELECT count(*) FROM tickets
WHERE created_at > now() - interval '1 day';
```

Now the tickets are in **50 databases.** Every company-wide question, from the CEO's dashboard to fraud detection to "which workspaces are affected by this bug?", needs either a query fanned out to all cells or, more usually, **events streamed from every cell into a central warehouse.** That pipeline is another system to own.

And any **feature** that spans customers, such as sharing a ticket with another company, becomes a cross-cell feature. A product whose value is in connections between users, a social network for example, is a poor fit for cells for this reason.

### Cost 4: fifty of every chore

Certificates, version upgrades, schema migrations, backups and restore tests: each happens 50 times. With automation this is fine. **Without it, it is unworkable.**

### So, when?

| Your situation | Cells? |
|---|---|
| A startup with 40 customers | **No.** Build a good single stack |
| Customers are deeply interconnected, a social app or marketplace | **Usually no.** The boundaries would be crossed constantly |
| B2B product, data naturally separated by customer, outages are costly | **Yes, this is the sweet spot** |
| You have hit the ceiling of your largest database and are going to shard anyway | **Worth considering now.** Shard the whole stack and not only the data |
| Contracts require isolation for large customers | **Yes**, at least for them |

### Cheaper steps on the way

Most of the value of containment can be had incrementally, and offering these before the full architecture is good judgement:

1. **Staged rollouts and fast rollback** on the existing stack. Addresses Tuesday, for very little money
2. **Per-tenant rate limits and quotas.** Addresses Friday's retailer
3. **A dedicated stack for the two or three largest customers.** Addresses the worst noisy neighbours
4. **A tenant id in every table, key and event, and in the URL.** Costs nearly nothing now, and is what makes cells possible later
5. **Then cells**, when the numbers justify them

### State the number

The callout on this step is advice for how to talk about it, and it generalises to any reliability discussion. Weak: *"we'd use cells to improve fault isolation."* Strong:

> "With 50 cells and staged deploys, a bad release or a runaway tenant affects one cell, about 2% of customers, and is rolled back automatically in around ten minutes."

**A blast radius is a number.** Saying the number is what turns an architecture into a claim someone can evaluate and fund.

### The answer in thirty seconds

> "I'd partition by workspace into cells, each with its own app tier, database and cache, behind a thin router that maps workspace to cell from an in-memory table. Code, config and migrations roll out cell by cell with automated checks, so the blast radius of a bad change is about 2%. The costs are perhaps 30% more infrastructure, tooling to move tenants and a warehouse for cross-cell queries, so I wouldn't start here. I'd start with staged rollouts and per-tenant limits."

### Reading the diagram

The complete picture. Play the three days from step 1 against it: Tuesday's bug, Friday's retailer and Sunday's migration. For each, say which part of the picture limits it and what the number is. Then find a fourth incident that this picture does **not** contain.

### What an interviewer will push on

*"Would you use a cell-based architecture for a chat app like WhatsApp?"* Explain why it fits poorly in the naive form: any user can message any other, so conversations would constantly cross cells. Partitioning is still needed, and failure containment can come from staged rollouts and sharding by conversation. Declining a pattern for a structural reason is a strong answer.

> **New words**
> - **Tenant migration:** moving one customer's data and traffic from one cell or shard to another.
> - **Cross-cell query:** a query that needs data from more than one cell.

### Check yourself

**1. Why does splitting one stack into 50 cells increase the total capacity you must provision?**
Spare capacity cannot be shared between cells, so each needs its own headroom for its own peaks.

**2. You cannot afford cells this year. Name one inexpensive change that reduces the blast radius of bad deploys.**
Staged rollouts with automated health checks and rollback.

**3. Give a failure that cells do not contain.**
Any of: a router failure, an outage of a shared external provider, a global configuration push or a poison input that reaches every cell at once.
