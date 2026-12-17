## 1
### Two ways to organise the same code

You are building software for a chain of clinics. It books appointments, sends invoices, generates PDF prescriptions and lets staff search patient records. There are two ways to package that.

**One program** containing all four, deployed together, talking to one database. This is a **monolith.**

**Four programs**, one per area, each deployed on its own, each with its own database, talking to each other over the network. These are **microservices.**

Microservices have the better reputation, so it is worth looking carefully at how good the first option actually is.

### Book an appointment, in a monolith

A patient books and is invoiced a deposit. The code:

```python
def book(patient, slot):
    with db.transaction():
        appt = appointments.create(patient, slot)
        invoicing.create_deposit(appt)
        slots.mark_taken(slot)
    return appt
```

Look at what you got without asking for it:

- **Calling invoicing is a function call.** It takes microseconds, and it cannot fail because a network is slow.
- **It is all one transaction.** If marking the slot fails, the appointment and the invoice are undone. There is no state in which a patient was charged for an appointment that does not exist.
- **You can read the whole flow** in one file, click through it in your editor and see one stack trace when it breaks.
- **Renaming a field** in invoicing is one pull request. The compiler or the tests find every caller.

### The same thing, in microservices

Appointments and invoicing are now separate services. Ask each of those four points again:

- Calling invoicing is an **HTTP request.** It takes milliseconds and it can time out.
- There is **no shared transaction.** If the invoice is created and marking the slot fails, you must write code that notices and refunds.
- The flow is spread over **three repositories**, and following it needs distributed tracing.
- Renaming a field is a **coordinated change**: support both names, deploy one service, then the other, then remove the old name.

**Nothing about the feature got better.** You took on four new problems. So microservices must be buying something else, and the rest of the lesson is about what, and when it is worth the price.

### A monolith can still be well organised

"Monolith" is often used to mean "mess", and they are different. A good one has clear modules inside it:

```
clinic/
  appointments/    public functions + private internals
  invoicing/       owns the invoice tables
  prescriptions/
  search/
```

with a rule that modules use each other's public functions and do not reach into each other's tables. This is called a **modular monolith**, and it gets most of the design benefit of services at almost none of the cost. It also makes splitting a module out later much easier, because the boundary already exists.

### The default

For a new product, and for most teams under a few dozen engineers: **start with a modular monolith.** At the beginning you do not know where the right boundaries are, and moving a boundary inside one program is an afternoon, while moving one between two services is a quarter.

Very large companies have run this way for a long time. Shopify's main application is a well known example of a big modular monolith.

### Reading the diagram

A routing layer, one box labelled monolith and one database. It is the least impressive diagram in the course. Keep it in mind as the baseline that every extra box from here on has to justify itself against.

### What an interviewer will push on

*"You're designing a new product with a team of six. Microservices?"* Say no, with reasons: boundaries are unknown, six people cannot staff the operational overhead and transactions are valuable early. Then add what you would do to keep the option open: modules with owned tables and async events for side effects.

> **New words**
> - **Monolith:** an application built and deployed as a single unit.
> - **Microservices:** an application split into several services that are deployed independently and communicate over the network.
> - **Modular monolith:** a single deployable whose code is divided into modules with enforced boundaries.

### Check yourself

**1. Name two things you get for free in a monolith that need explicit engineering across services.**
Any two of: transactions across modules, calls that do not fail from network problems, single stack traces, atomic refactoring.

**2. Is a tangled codebase fixed by splitting it into services?**
No. Tangled dependencies become tangled network calls, which are harder to change and fail in more ways. Untangle the modules first.

## 2
### Four years later

The clinic software worked. It now serves 900 clinics, there are 70 engineers in eight teams and it is still one program. Some things have started to hurt, and it is worth being precise about each, **because different pains have different cures and only some of them are cured by services.**

### Pain 1: one feature starves the others

At 9 am every Monday, clinics generate the week's prescriptions as PDFs. PDF rendering is heavy on CPU. For fifteen minutes, **every web server is at 100% rendering documents, and receptionists cannot book appointments.**

Booking is a 40 ms request. It is failing because it shares a process with a 6-second one.

*The shape of this problem:* **different workloads competing for the same resources.**

### Pain 2: one feature needs different machines

Staff search patient records by partial name, phone number and misspelled surname. Good search wants a search index held in memory, on **machines with 64 GB of RAM.** Everything else in the application is happy with 4 GB.

Because it is one program, you have two choices: put every server on 64 GB machines, or have bad search.

*The shape:* **different scaling requirements in one deployable.**

### Pain 3: everyone waits for the same release

There is one release train, on Wednesdays. The invoicing team finished a tax change on Thursday and it waits six days. Last Wednesday, a bug in the prescriptions code meant **the whole release was rolled back, including the work of seven teams that had nothing to do with it.** The test suite takes 50 minutes.

*The shape:* **teams that cannot ship independently.**

### Pain 4: one failure is everyone's failure

A memory leak in a rarely used reporting screen kills the process. **Booking goes down with it.**

*The shape:* **no fault isolation.**

### Now match each pain to the cheapest cure

This is the step that matters, because "split into microservices" is one answer to some of these and the expensive answer to others.

| Pain | Cheapest thing that fixes it | Needs a separate service? |
|---|---|---|
| PDFs starve booking | **A queue and separate worker processes**, same codebase | **No** |
| Search needs big machines | A search service with its own machines | **Yes, this is a good case** |
| Slow, shared releases | Faster tests, feature flags, deploying several times a day | Often not. At large team counts, yes |
| A leak takes down everything | Run the same code as **separate deployments** for reporting and for booking | **No** |

Look at how often the answer was no. **You can run one codebase as several kinds of process**: web, workers, reports, each scaled and restarted separately. Many "we need microservices" problems are solved by that.

### The organisational reason is the big one

Of the four, the pain that most consistently justifies services at scale is the third. With 70 engineers, and more so with 700, **the bottleneck becomes coordination between people.** A team that owns a service can decide what to build, test it and ship it at 3 pm without asking anyone.

There is an old observation about this, **Conway's Law**: systems come to mirror the communication structure of the organisation that builds them. Its practical reading: **a service boundary works well when it matches a team boundary**, and badly when it cuts across one.

### Measure before moving

Each pain above was stated with evidence: CPU at 100% on Mondays, a 50-minute test suite, a release rolled back. That is the standard. **"It feels monolithic" is not a pain.** If you cannot name what hurts and how much, you cannot tell afterwards whether the migration helped.

### Reading the diagram

The picture has not changed: still one monolith and one database. What has changed is what you know about it. Before the next step adds a box, decide which of the four pains you would spend a new service on.

### What an interviewer will push on

*"Our monolith's deploys take an hour and teams block each other. Should we move to microservices?"* Separate the two complaints. An hour-long deploy is a pipeline problem, fixable in place and it would follow you into services. Teams blocking each other may justify extraction, so ask how often changes by different teams touch the same code. If constantly, the boundaries are not clear yet and services would make it worse.

> **New words**
> - **Fault isolation:** containing a failure so that it does not affect unrelated parts of the system.
> - **Release train:** shipping all teams' finished work together on a fixed schedule.
> - **Conway's Law:** the observation that a system's structure tends to mirror the structure of the organisation that builds it.

### Check yourself

**1. Nightly report generation slows the website down. Is a microservice required?**
No. Run the reports in separate worker processes on their own machines, from the same codebase.

**2. Which is the stronger argument for extracting a service: "the codebase is big" or "this component needs GPUs and nothing else does"?**
The second. It names a concrete difference in resource needs that a separate deployment addresses.

## 3
### We decide to extract search

It passed the test from the previous step: it needs different machines, the pain is measurable and the boundary is fairly clean, since search mostly reads. Now, how do you take a feature out of a system that 900 clinics are using today?

### The way that fails

Start a branch. Spend eight months building the new search service and a new everything around it. **Switch over one weekend.**

On Monday you discover the old search silently handled accented names, that it hid records of patients who had withdrawn consent and that a billing report depended on its sort order. You roll back eight months of work. **Big rewrites fail because all of the risk arrives at once, at the end.**

### The way that works

There is a tree in the rainforest, the strangler fig, that grows around an existing tree, gradually, until it can stand on its own. The migration technique is named after it.

**Put something in front that can route requests. Then move traffic across, one piece at a time, with the old system running throughout.**

**Stage 0.** Add a routing layer. It sends 100% of traffic to the monolith. Nothing has changed, and you have proved the router works.

```
clinic app ──▶ router ──▶ monolith        (all of it)
```

**Stage 1.** Build the search service and fill its index by copying patient data into it, then keep it up to date from change events. Serve nothing from it yet.

**Stage 2. Shadow.** For each search, the router asks the monolith as before **and** sends a copy to the new service. Users see only the old answer. You compare the two.

```
query "D'Souza"   old: 14 results   new: 11 results   ✗
```

That mismatch is the accented-names bug, **found in week three with no user affected.** Fix, repeat, until the answers agree.

**Stage 3. Move a little.** Route search for **one friendly clinic** to the new service. Then 5% of clinics. Then 25%. At each stage, watch latency and error rate. **If anything is wrong, change one routing rule and they are back on the old path in seconds.**

**Stage 4.** At 100%, wait a few weeks. **Then delete the search code from the monolith.** This step is often skipped, and a company ends up maintaining both for years.

### The router is a few lines of configuration

```nginx
location /api/search {
    proxy_pass http://search_service;
}
location / {
    proxy_pass http://monolith;
}
```

In practice it is your existing load balancer or gateway, plus a flag for the percentage.

### The data has to move too

This is the harder half, and the diagram's label "owns its index" is pointing at it. **A service that reads the monolith's tables directly has not been extracted.** If the monolith renames a column, the service breaks, and the two teams are as coupled as before, with a network hop added.

So the service gets its own store, fed by events or change data capture:

```
monolith DB ──▶ change events ──▶ search service ──▶ search index
```

The consequence to state out loud: **the index is a little behind.** A patient registered one second ago may not be searchable for another second or two. For search that is almost always acceptable. For booking a slot it would not be, which is part of why search was a good first extraction and booking would be a bad one.

### How to pick the first piece

- It has a **clear, measurable pain**
- It has **few dependencies** on the rest
- **Stale data is tolerable**
- It is **not the thing that takes the money**

Make the first extraction boring. You are also building the router, the deploy pipeline, the dashboards and the team's skill, and you want to learn those on something forgiving.

### Reading the diagram

The routing layer is now labelled strangler fig, and it has two arrows out: most traffic to the monolith and search to a new service that owns its own index. Everything else is exactly where it was. That is what a healthy migration looks like halfway through.

### What an interviewer will push on

*"How would you migrate payments out of the monolith without downtime?"* Walk the stages: facade, build alongside, sync data, shadow and compare, move a small percentage, increase, delete the old path. Then adjust for the domain: you cannot shadow a charge by executing it twice, so shadow the decision without the side effect and use idempotency keys throughout.

> **New words**
> - **Strangler fig pattern:** replacing parts of a system incrementally behind a routing layer until the old part can be removed.
> - **Shadow traffic:** sending a copy of real requests to a new system and comparing its answers, without serving them to users.
> - **Change data capture (CDC):** turning a database's changes into a stream of events.

### Check yourself

**1. Why shadow before moving any users?**
It reveals behaviour differences using real traffic while no user depends on the new system.

**2. A new service reads and writes the monolith's tables directly. What has been gained?**
Very little. The two remain coupled through the schema and cannot change independently, and there is now a network hop as well.

## 4
### The other pain, the other cure

Search needed its own service. The Monday-morning PDFs do not, and the contrast between the two is worth a step of its own, because **choosing a queue where a service was proposed is one of the most useful moves in architecture.**

### Look at the request again

A doctor finishes a consultation and clicks "Issue prescription". Today:

```python
def issue(rx):
    db.save(rx)
    pdf = render_pdf(rx)            # 6 seconds, heavy CPU
    storage.put(rx.id, pdf)
    return {"url": url_for(rx.id)}
```

### The tempting design: a PDF service

"PDF generation is heavy, so make it a microservice." That gives:

```python
def issue(rx):
    db.save(rx)
    url = pdf_service.render(rx)    # HTTP call, 6 seconds
    return {"url": url}
```

Look closely at what improved. The CPU moved to other machines, which is good. But **the doctor's request still waits 6 seconds**, a web worker is still tied up for all of them and **you have added a new way for issuing a prescription to fail: the PDF service being down.**

We created a synchronous dependency. Availability went down.

### The better design: a queue and workers

Ask the question from the message queues lesson. **Does the doctor need the PDF in order for the prescription to be issued?** No. The prescription is the database row. The PDF is a printout of it, and it can arrive a few seconds later.

```python
def issue(rx):
    with db.transaction():
        db.save(rx)
        db.enqueue("render_pdf", {"rx_id": rx.id})
    return {"id": rx.id, "pdf": "preparing"}
```

And separately:

```python
@worker.job("render_pdf")
def handle(rx_id):
    rx = db.get_prescription(rx_id)
    storage.put(f"rx/{rx_id}.pdf", render_pdf(rx))
    db.mark_pdf_ready(rx_id)
```

### Compare all three

| | In the request | PDF microservice | **Queue + workers** |
|---|---|---|---|
| Doctor waits | 6 s | 6 s | **100 ms** |
| Monday spike slows booking | **Yes** | No | **No** |
| PDF code crashes | Web process suffers | **Issuing fails** | **Job retries later** |
| New service to run, version, secure | No | **Yes** | No. Same codebase |
| Scale rendering separately | No | Yes | **Yes** |

The last column wins on every row. And notice the second-to-last row: **the workers are the same application, started in a different mode.** Same repository, same tests, same deploy, run as `clinic worker` and not `clinic web`.

### The general rule

> **If the caller needs the answer to continue, it is a call. If it only needs the work to happen, it is a message.**

Apply it around the clinic system:

| Work | Call or message? |
|---|---|
| Is this slot free? | Call. The answer decides what happens next |
| Send the appointment reminder SMS | Message |
| Update the search index | Message |
| Check the patient's insurance is valid before booking | Call |
| Sync the day's figures to accounting | Message |

In most systems, a large share of what people propose as service-to-service calls turns out to be in the message rows. **Each one you move there is a dependency that can be down without taking you down.**

### What the queue asks of you

The bill, from the queues lesson, in brief: the handler must be **idempotent** because jobs can run twice, failures need a **dead-letter** path and someone must watch the **age of the oldest job.** And the UI needs a "preparing" state.

### Reading the diagram

A new branch: the monolith emits an event onto a jobs queue, and PDF workers, marked async, consume it. Compare the two extractions in the picture. To search, there is a solid request path. To PDFs, there is no request path at all.

### What an interviewer will push on

*"In your design, service A calls B, which calls C, which calls D, synchronously. Concerns?"* Latency adds up, availabilities multiply and a slow D can exhaust threads all the way back to A. Ask which hops are needed to answer the user and move the rest behind a queue or events. For those that remain, add timeouts and consider whether they should be one service.

> **New words**
> - **Synchronous dependency:** another component that must respond before a request can complete.
> - **Worker process:** a process that performs background jobs taken from a queue.

### Check yourself

**1. "Send a welcome email after signup" is implemented as an HTTP call to an email service inside the signup request. What would you change?**
Put it on a queue. Signup does not need the email to have been sent, and should not fail or wait because the email service is slow.

**2. Does separating web and worker processes require separate repositories?**
No. The same codebase can be started in different modes and scaled independently.

## 5
### The bill

You have split things, for good reasons. This step is the list of what you now own for every service boundary you create, **because an interview answer that proposes services without this list sounds like reading and not experience.**

### What one boundary costs

| Before (a function call) | After (a service boundary) | What you now need |
|---|---|---|
| Call takes microseconds | Call takes milliseconds | **Timeouts, retries, circuit breakers** |
| Call always reaches the code | The other side may be down | **A fallback or a queue** |
| One transaction | Two databases | **Sagas, idempotency, reconciliation** |
| `JOIN` across tables | Data in another service | **API calls or a local copy kept by events** |
| Change both sides in one PR | Independent deploys | **Versioned, backward compatible APIs** |
| One stack trace | A request crosses processes | **Distributed tracing** |
| One pipeline | One per service | **CI, deploys, dashboards, alerts, on call, per service** |
| Trusted caller | A network caller | **Service authentication and authorisation** |

Every row is solvable, and there are lessons in this course on most of them. The point is that **the total is a lot of work, and it is paid continuously.**

### A worked example of one row

Take the join, because it surprises teams most. A manager wants: *appointments this week, with the patient's name and whether their invoice is paid.*

In the monolith:

```sql
SELECT a.starts_at, p.name, i.status
FROM appointments a
JOIN patients p ON p.id = a.patient_id
JOIN invoices i ON i.appointment_id = a.id
WHERE a.starts_at >= now();
```

One query, 15 ms. Now appointments, patients and invoicing are three services. The same screen needs: fetch appointments, then batch-fetch 200 patients from one API, then batch-fetch 200 invoices from another, merge in code and decide what to show when one of them is down. Or build a fourth thing that listens to events from all three and maintains a table for this screen.

**A query became a project.** If your features constantly need data from both sides of a boundary, the boundary is in the wrong place.

### The worst of both: the distributed monolith

This is the failure mode to be able to name. A team splits into eight services, and:

- they all read and write **the same database**
- a typical feature requires **changing four of them**
- they must be **deployed together**, in a particular order
- if **any one is down**, nothing works

They have kept every disadvantage of the monolith, the coupling, and added every disadvantage of services, the network. A simple test detects it: **can this team deploy this service on a Tuesday afternoon without telling anyone?** If not, it is not really a separate service.

### How to draw a boundary that works

- **It owns its data.** Nobody else touches its tables.
- **It matches a team** that can own it end to end.
- **Things that change together stay together.** Look at your git history: files that are modified in the same pull requests belong on the same side.
- **Things that must be transactional stay together.** If two writes must succeed or fail as one, splitting them buys you a saga.
- **The API between them is narrow.** If two services need to chat constantly to do anything, they are one service.

### When the answer is yes

To be fair to microservices, there are clear cases:

- Many teams that are measurably blocked on each other
- A component with very different resources, such as GPUs for inference
- A component with a different reliability or compliance requirement, such as card handling kept small for PCI
- A component in a different language for a real reason

### When the answer is no

- A small team
- A product still finding its shape
- "For scalability", with no number
- To fix messy code
- Because it will look good on an architecture diagram

### The answer in thirty seconds

> "I'd start as a modular monolith and move side effects like emails and PDFs onto a queue, which removes most of the early pain. I'd extract a service when there's a specific reason: different scaling needs, like search, or a team that's blocked on the shared release. I'd do it with a strangler fig, the service owning its data. The costs I'd be accepting are network failures, no cross-service transactions and per-service operations, so I wouldn't split anything that needs to be transactional with the core."

### Reading the diagram

The end state: a monolith that still does most things, one extracted service and a set of workers. This is what a sensible architecture often looks like, and it is worth noticing how little like a microservices conference slide it is.

### What an interviewer will push on

*"You inherit 40 microservices owned by 8 engineers. What do you do?"* That is five services per person, so operations is probably eating the team. Look for services that always change and deploy together and merge them back, starting with the chattiest pairs. Consolidating is a legitimate direction, and saying so shows judgement.

> **New words**
> - **Distributed monolith:** a system split into services that remain tightly coupled and must change and deploy together.
> - **Bounded context:** an area of the business with its own model and language, often a good candidate for a service boundary.

### Check yourself

**1. Five services share one Postgres schema and are released together every other week. What is this called, and what is the main problem?**
A distributed monolith. They pay for network calls and extra operations without getting independent changes or deploys.

**2. A proposal splits "orders" and "order line items" into two services. Comment.**
They change together and must be written in one transaction. The boundary would create constant cross-service calls and a saga for something that was one insert. Keep them together.

**3. What is a one-question test for whether a service is really independent?**
Can its team deploy it on an ordinary afternoon without coordinating with any other team?
