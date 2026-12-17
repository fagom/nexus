## 1
### What broke?

The site goes down at 3:12 pm on a Tuesday. An experienced on-call engineer opens the incident channel, and before looking at a single graph types one question:

> **"What changed?"**

It is the right first question, because of a fact that holds across the industry: **most outages are caused by a change that somebody made.** Google's site reliability engineers put the share at roughly **70%.** A new release, a configuration edit, a database migration, a certificate rotation, a flag flipped.

Systems that nobody touches mostly keep working. **The dangerous moment is the moment you alter them.**

### And you must alter them

The naive response would be to change less. It does not work. A company that deploys once a quarter **saves up three months of changes and releases them together**: thousands of commits at once. When that breaks, any of a thousand things could be responsible, rolling back undoes three months and everybody is out of practice.

So the answer is the opposite. **Change often, in small pieces, in a way that limits how much damage any one change can do.**

### The formula behind the lesson

The damage done by a bad change is roughly three numbers multiplied together:

```
damage  =   how many users see it
          × how bad it is for each of them
          × how long it lasts
```

We cannot reliably control the middle one: a bug is as bad as it is. **But the other two are engineering decisions.** Every technique in this lesson attacks one of them:

| Technique | Step | Reduces |
|---|---|---|
| Canary release | 2, 3 | **How many** see it, and how long, by detecting early |
| Staged waves | 4 | **How many** |
| Reversible changes | 5 | **How long**, because undoing is possible |
| Feature flags | 6 | **How long**, because undoing takes seconds |
| Incident practice | 7 | **How long** |

### Feel it with numbers

The same bug, a checkout error that affects anyone who uses a coupon, released in two ways. The site has a million users an hour, and 10% use coupons.

**Release A:** deploy to all servers at once. An engineer notices from customer complaints after 40 minutes, and a rollback takes 20.

```
1,000,000/h × 10% × 1 hour      =  100,000 failed checkouts
```

**Release B:** deploy to 5% of servers. An automated comparison flags the error rate after 10 minutes and reverts.

```
1,000,000/h × 5% × 10% × 10 min =      833 failed checkouts
```

**Same bug. Same code. Same engineer. A hundred and twenty times less damage.** Nothing about that required writing better software, which is the central idea: **you design for the change to be wrong.**

### The starting point

At the beginning of the lesson, the process is the simple one:

```
engineer merges  ──▶  pipeline builds and tests  ──▶  every server gets it
```

A **pipeline** is the automated path from merged code to running servers: compile, run tests, package and deploy. Tests are essential, and it is worth being clear about their limit. **They catch what somebody thought to test, on data somebody made up.** They do not know that 3% of real coupons have an emoji in the name. Some bugs can only be found in production, so the question is **how many customers we use to find them.**

### Reading the diagram

Three boxes in a line: a **release**, a **pipeline** and the **rest of fleet.** It is release A from the example above. Put a bug in the first box and follow it: **there is nothing between it and every customer.** Each later step puts something in the way.

### What an interviewer will push on

*"How would you make deployments safe for a service with millions of users?"* Frame it as limiting the product of exposure and duration: canary with automated comparison against a control, staged waves with soak time, changes that can be rolled back, flags to separate release from deploy and a practised incident process.

> **New words**
> - **Deploy:** putting a new version of software onto the servers that run it.
> - **Rollback:** returning to the previous version.
> - **Pipeline:** the automated sequence that builds, tests and deploys changes.

### Check yourself

**1. Why is "deploy less often" usually the wrong response to deploy-related outages?**
Changes accumulate into large releases, which are more likely to break, harder to diagnose and harder to roll back.

**2. Which two factors in the damage of a bad release can engineering most directly reduce?**
How many users are exposed to it and how long it lasts.

## 2
### Send a few first

Coal miners once carried a caged canary underground. It was more sensitive to poisonous gas than they were, **so if it fell silent, they had a warning while there was still time to leave.**

A **canary release** borrows the name and the logic. **Before every server gets the new version, a small group gets it, and we watch them.**

### How it looks

The service runs on 200 servers, behind a load balancer. We deploy version 43 to **10 of them.**

```
                         ┌──────────────────────────────┐
                    5%   │ 10 servers      version 43   │  ◀── canary
  users ──▶ load   ────▶ └──────────────────────────────┘
            balancer     ┌──────────────────────────────┐
                   95%   │ 190 servers     version 42   │  ◀── everyone else
                    ────▶└──────────────────────────────┘
```

About one request in twenty is now handled by new code, **on real traffic, with real data and real users.** If v43 is fine, we continue. If it is not, we take 10 servers back to v42.

### Do the arithmetic

The step's summary has the number in it. Suppose v43 is badly broken: **20% of the requests it handles fail.**

```
deployed to everything:   20% of 100% of requests  =  20%  of users see errors
deployed to the canary:   20% of   5% of requests  =   1%  of users see errors
```

**A catastrophic release has become a minor one.** A 20% error rate across the site is a headline. 1% for ten minutes is a line in a weekly report.

### How big should it be?

There is a tension, and it is a good thing to reason aloud.

- **Smaller is safer.** At 0.1%, almost nobody is hurt
- **Smaller is also blinder.** You need enough requests to tell a real problem from luck

Work it through for a service handling **1,000 requests a second**, with a normal error rate of 0.1%, watched for 10 minutes:

| Canary | Requests seen | Normal errors expected | Can we notice errors **doubling**? |
|---:|---:|---:|---|
| 0.1% | 600 | **0.6** | **No.** One or two errors could be chance |
| 1% | 6,000 | 6 | Weakly |
| **5%** | 30,000 | 30 | **Yes.** 60 against 30 is obvious |
| 25% | 150,000 | 150 | Easily, **and a quarter of users were exposed** |

For a service of this size, around **5%** is a sensible answer. For one doing a million requests a second, 0.5% already gives plenty of signal. **The right size comes from traffic volume**, and saying that is better than quoting a number.

### Who is in the canary?

A few choices that matter more than they first appear:

- **Route stickily where it matters.** If a user's requests alternate between v42 and v43, they may see a form rendered by one version and submitted to the other. Hashing on user id keeps a person on one side
- **Make it representative.** If all 10 canary servers are in Frankfurt and the bug only appears with Indian phone numbers, the canary will pass
- **Start with yourselves.** Many companies put employees on the new version first, a stage before the canary, sometimes called dogfooding

### Keep a control

Notice one more box in the diagram for this step: a **control**, marked *old version.* It is a group of servers **the same size as the canary, restarted at the same time, still running v42.**

It looks redundant, since 190 servers are running v42 already. The reason is subtle and good. **Freshly started servers behave differently from servers that have been up for a week**: cold caches, unwarmed connection pools and JIT compilers that have not warmed up. Compare a fresh v43 with a week-old v42 and v43 will look slower, for reasons that have nothing to do with the code.

So restart 10 servers on v42 as the control. **Then the only difference between the two groups is the version.** It is the placebo in a drug trial.

### What a canary does not catch

To be fair to it, and because it will be asked:

- **Problems that appear only at full scale.** A query that is fine at 5% of traffic may flatten the database at 100%
- **Slow problems.** A memory leak that needs six hours
- **Problems in what was already written.** If v43 writes bad rows to a shared database, rolling back the code does not remove the rows
- **Rare paths.** Code that runs on the first of the month

Steps 4 and 5 exist for these.

### Reading the diagram

Two new boxes: **canary 5%** and **control, old version**, with the change marked **+ canary stage.** Put the coupon bug from step 1 into the release and follow it. Which box does it reach, which box does it not reach and who has a bad ten minutes?

### What an interviewer will push on

*"What is a canary deployment and how big should the canary be?"* Release to a small share of traffic first and compare it with a control group on the old version. Size it so there are enough requests to detect the regression you care about within the observation window, often around 1 to 5%, and keep it representative.

> **New words**
> - **Canary:** a small subset of servers or users that receives a new version first.
> - **Control:** an otherwise identical group that stays on the old version, used as the baseline for comparison.

### Check yourself

**1. A new version fails 30% of the requests it serves and is running on a 2% canary. What share of all requests fail because of it?**
0.6%.

**2. Why restart a set of servers on the old version to act as the control?**
Fresh servers behave differently from long-running ones. Restarting both groups makes the version the only difference between them.

## 3
### Is the canary healthy?

The canary has been running for ten minutes. **Somebody, or something, now has to decide: continue or revert?**

The first version of this decision is an engineer looking at a dashboard and saying "looks okay". That fails in predictable ways. It is 6 pm and they want to go home. The graph is noisy. The bug is in a metric that is not on the dashboard. **So the judgement should be made by code, with rules agreed in advance.**

### Compare, side by side

The core idea: **measure the canary and the control over the same minutes, and compare them.**

It is tempting to use fixed thresholds instead, such as *revert if errors exceed 1%.* See what happens on two different days:

- **A payment provider is having a bad day**, and errors are 2% on every server, old and new. A threshold **reverts a perfectly good release**
- **A quiet Sunday**, when errors are normally 0.05%. The new version has pushed them to 0.6%, **twelve times worse.** A 1% threshold **approves a broken release**

A comparison gets both right. On the first day, canary and control are both at 2%: **no difference, continue.** On the second, 0.6% against 0.05%: **revert.** Whatever is happening to the world is happening to both groups, **so it cancels out.**

### What to compare

A handful of signals, because a bug can hide from any single one:

| Signal | Catches |
|---|---|
| **Error rate** | Exceptions, 500s |
| **Latency**, p50 and p99 | A new slow query. Something that only hurts some requests |
| **Crashes and restarts** | A process that dies and comes back before anyone notices |
| **Memory and CPU** | Leaks, an accidental O(n²) |
| **A business metric**: orders completed, messages sent | **A broken Pay button, which produces no errors at all** |

The last row deserves emphasis. If v43 renders the checkout button off-screen, error rate is perfect, latency is excellent **and nobody buys anything.** Every technical metric says ship it.

### Plus absolute limits

Comparison has one blind spot of its own: **both groups can be broken together**, because of something released yesterday. So the rule is *comparable to control, **and** within the service's absolute SLOs.* An **SLO**, service level objective, is the standing promise, such as *99.9% of requests succeed.*

### The decision, as code

```python
def judge(canary, control, slo) -> str:
    if canary.requests < MIN_SAMPLE:
        return "wait"                                  # not enough evidence

    for m in [canary.errors, canary.p99_ms, canary.orders]:
        if m is None:
            return "revert"                            # no data is a failure

    if canary.errors  > max(control.errors * 1.5, 0.001):
        return "revert"
    if canary.p99_ms  > control.p99_ms * 1.25:
        return "revert"
    if canary.orders  < control.orders * 0.95:
        return "revert"
    if canary.errors  > slo.max_error_rate:
        return "revert"

    return "promote"
```

It is short enough to read aloud in an interview. Production systems, such as Kayenta at Netflix, use proper statistical tests in place of fixed ratios. **The shape is the same.**

### Missing data is a failure

Look at the second check in that code, because it is the callout and it is the bug that bites real teams.

Suppose v43 **crashes on startup.** What is its error rate? **There is none.** It never served a request. It never reported a metric. Now imagine a naive comparison:

```python
if canary.error_rate > control.error_rate * 1.5:   # None, or 0
    revert()
else:
    promote()      # ← a version that cannot start is now going everywhere
```

With no data, the canary's error rate is zero or null, **which compares as excellent.** The most broken possible release is promoted to the whole fleet, by the system built to prevent that.

The same happens if the release **breaks the metrics library**, or the logging agent or the dashboard query.

> **Missing metrics must count as failure.** A safety check that cannot see must answer "stop".

It is the same principle as failing closed in the authorization lesson.

### False alarms have a cost too

One balancing thought. If the judge reverts good releases one time in three, **engineers will learn to override it**, and then it protects nothing. So it needs a minimum sample size before it decides, thresholds tuned on real history and a revert message that shows the evidence: *"reverted: p99 on canary 940 ms against 310 ms on control, for 8 minutes. Slowest endpoint: /coupons/apply."* A judge that explains itself is one that people trust.

### Reading the diagram

A new box: **analysis**, with *metrics* arriving from both the canary and the control and an arrow back to the pipeline labelled *promote / revert.* Run three releases through it: one that is fine, one that hides the Pay button and one that crashes on boot. Say which line of the code decides each.

### What an interviewer will push on

*"How do you decide automatically whether a canary is healthy?"* Compare it with a control group over the same window on error rate, tail latency, crashes and a business metric, plus absolute SLO checks. Require a minimum sample size, and treat missing metrics as a failure, since a version that crashes on boot reports nothing.

> **New words**
> - **SLO:** service level objective. A target for a measure of service quality, such as the share of requests that succeed.
> - **p99 latency:** the response time that 99% of requests are faster than.

### Check yourself

**1. Error rates are 3% on both the canary and the control. Does this suggest the new version is at fault?**
No. The control has the same rate, so the cause is probably shared. It may still breach the absolute SLO and deserve attention.

**2. The canary reports no metrics at all for ten minutes. Promote or revert?**
Revert. Absence of data may mean the new version is not running at all.

## 4
### It passed. Now what?

The canary at 5% looked good for fifteen minutes. The temptation is to deploy to the remaining 95% immediately. **That would throw away most of what we built.**

### Waves

Continue in stages, each larger than the last, with a check between each. These are **waves.**

```
wave   scope                  share of users   watch for   if it goes wrong
────   ─────────────────────  ──────────────   ─────────   ──────────────────
  0    canary                        1%          15 min    tiny
  1    one zone, Mumbai-a            5%          30 min    small
  2    one region, Mumbai           20%           1 hour   one region hurts
  3    two more regions             55%           2 hours  serious
  4    everywhere                  100%            done
```

The same judge from step 3 runs at every wave. **Any failure stops the rollout and reverts what has been done.**

### Why does anything fail at wave 2 that passed wave 0?

It is a fair question, and the answers are the justification for the whole step.

- **Load.** The new version makes one extra database query per request. At 1% of traffic the database doesn't notice. **At 20%, its connections run out**
- **Variety.** Mumbai has users whose names are in Devanagari. The canary happened not to meet one in fifteen minutes
- **Local differences.** A firewall rule, an older kernel or a config value that exists in one region and not another
- **Interactions.** At 1%, almost no request from a new server is answered by another new server. At 55%, most are, **and two new versions may disagree with each other**

Each wave is a chance to discover one of these **while most users are still on the old version.**

### Why zones and regions, specifically

Waves follow the boundaries that already exist for failure. A **zone** is one data centre or so. A **region** is a city or area with several zones.

If wave 2 goes badly wrong, to the point where rollback is slow, **the damage is confined to Mumbai, and there is a well-understood response: send Mumbai's traffic to another region** while it is fixed. Had the wave been "a random 20% of servers everywhere", every region would be sick at once and there would be nowhere healthy to go.

### Soak time

The "watch for" column is as important as the "share" column. This waiting is called **baking**, or soak time, and it exists because **some failures take time to appear.**

Take a memory leak of 50 MB an hour, on servers with 4 GB free:

```
after 15 minutes     +12 MB     completely invisible
after 1 hour         +50 MB     noise
after 6 hours       +300 MB     a clear upward line, against a flat control
after 3 days         +3.6 GB    every server crashes, at about the same time
```

A pipeline that reached 100% in 40 minutes would ship this to everyone, **and the crash would arrive on Friday night, on every server simultaneously.** A rollout that spends a day in the middle waves sees the line.

Other slow ones: a cache whose entries expire after six hours, a certificate that is checked daily, a queue that grows slightly faster than it drains and a job that runs at midnight. **A good rule is that a full rollout should span at least one daily peak and one night.**

### In a pipeline definition

It is configuration, which makes it reviewable:

```yaml
rollout:
  - name: canary
    target: { percent: 1 }
    bake: 15m
  - name: zone
    target: { zone: ap-south-1a }
    bake: 30m
  - name: region
    target: { region: ap-south-1 }
    bake: 1h
  - name: wide
    target: { regions: [ap-southeast-1, eu-west-1] }
    bake: 2h
  - name: all
    target: { all: true }
on_failure: revert_all
```

### "But I need this fix out now"

The objection always comes. **A security patch cannot wait a day.** So there is more than one speed, decided in advance:

- **Normal**: the full schedule
- **Urgent**: the same waves with shorter bakes, needing a second person's approval
- **Rolling back**: **immediate, everywhere.** The old version is already known to work, so returning to it does not need waves

What should not exist is a button that sends a new, untested version to the whole world at once. A surprising number of the largest outages on record are that button being pressed, **in a hurry, to fix something smaller.**

### The cost, stated

Waves are not free. A release takes most of a day to finish. **Two versions run side by side for hours**, so they must be compatible with each other, in their APIs and in the data they share. That requirement is strong enough to be the next step.

### Reading the diagram

The same boxes. The arrow from the pipeline to **rest of fleet** used to be one jump, and is now four, with the judge consulted before each. Introduce the 50 MB an hour leak and say **at which wave it is caught, and what share of users have it at that moment.**

### What an interviewer will push on

*"The canary passed. Do you deploy to everyone?"* No. Expand in waves along failure boundaries, a zone, then a region, then more regions, re-running the comparison and baking at each stage, because load-related bugs, regional differences and slow leaks don't show in fifteen minutes at 1%. Rollback, unlike rollout, should be immediate.

> **New words**
> - **Wave:** one stage of a staged rollout.
> - **Bake (soak) time:** the period spent observing a stage before expanding further.
> - **Zone / region:** an isolated data centre or group of them / a geographic area containing several zones.

### Check yourself

**1. A release increases database queries per request by 30%. Why might it pass a 1% canary and fail at 50%?**
At 1% the extra load on the shared database is negligible. At 50% it may exceed the database's capacity.

**2. Why bake for hours if all the metrics look good after ten minutes?**
Some failures, such as memory leaks and expiry-related bugs, only become visible after hours.

## 5
### The rollback that made it worse

Version 43 renames a database column. In the `users` table, `phone` becomes `mobile`. The deploy runs the migration and ships the new code:

```sql
ALTER TABLE users RENAME COLUMN phone TO mobile;
```

Twenty minutes later, the canary shows an unrelated bug. **Revert!** The pipeline puts v42 back on the servers.

And v42 starts up and runs:

```sql
SELECT phone FROM users WHERE id = 42;
-- ERROR: column "phone" does not exist
```

**Every request now fails. The rollback has turned a minor bug into a total outage.**

In fact it was broken before the rollback. **The moment the column was renamed, the 190 servers still running v42 broke**, because during a staged rollout, old and new code run at the same time, against one database.

### The rule

Code can be rolled back in a minute. **Data cannot**: it is shared, and it has already changed. So:

> **Every change must be safe for the previous version of the code to live with.**

And the callout gives the question that enforces it, to be asked of any plan: **"how do we undo this at step three?"**

### Expand, migrate, contract

So the rename is done in five separate releases, each of them safe. The pattern is called **expand and contract.**

**1. Add.** Create the new column, alongside the old one. Nothing reads or writes it yet.

```sql
ALTER TABLE users ADD COLUMN mobile text;
```

*Undo: drop it. Nobody would notice.*

**2. Dual-write.** Deploy code that **writes both** columns and still reads the old one.

```python
def set_phone(user_id, number):
    db.execute(
        "UPDATE users SET phone = %s, mobile = %s WHERE id = %s",
        number, number, user_id)
```

*Undo: deploy the previous code. `phone` is still complete and correct.*

**3. Backfill.** Rows written before step 2 have nothing in `mobile`. Copy them across, **in small batches**, so as not to lock the table.

```python
last = 0
while True:
    ids = db.execute("""
        UPDATE users SET mobile = phone
        WHERE  id IN (SELECT id FROM users
                      WHERE id > %s AND mobile IS DISTINCT FROM phone
                      ORDER BY id LIMIT 5000)
        RETURNING id""", last)
    if not ids:
        break
    last = max(ids)
    time.sleep(0.2)              # leave room for real traffic
```

*Undo: stop the script. Reads are still from `phone`.*

**4. Switch.** Deploy code that **reads from `mobile`**, and keeps writing both.

*Undo: deploy the previous code. **`phone` has been kept up to date the whole time, so it works immediately.***

**5. Contract.** After a week or two with no problems, stop writing `phone`, and later drop the column.

*Undo: this is the only step that is hard to undo, **which is why it is last, separate and unhurried.***

### See it as a table

| | Writes | Reads | Old code works? | New code works? |
|---|---|---|:---:|:---:|
| 1. Add | `phone` | `phone` | Yes | Yes |
| 2. Dual-write | **both** | `phone` | Yes | Yes |
| 3. Backfill | both | `phone` | Yes | Yes |
| 4. Switch | both | **`mobile`** | **Yes** | Yes |
| 5. Contract | `mobile` | `mobile` | No | Yes |

Read the fourth column. **Until the last row, you can go back one step at any moment.** That is the property that was bought, with a few extra deploys.

### It is not only columns

Once you have the pattern, it applies wherever two versions share something:

- **An API field being renamed.** Return both, move the clients, then remove the old one. Mobile apps may take a year to update
- **A message format on a queue.** **Teach consumers to read the new format before any producer writes it.** Otherwise old consumers crash on new messages
- **A new value in an enum.** `status = 'refund_pending'` is harmless until old code, with an exhaustive `switch`, reads it
- **A cache entry's shape.** Old servers read what new servers cached. Put a version in the key

The general form: **readers learn first, writers change second and the old way is removed last.**

### Why this is worth the tedium

It feels like a lot of work for a rename, and for a rename alone it is. The payoff is that **the decision to roll back becomes easy.** At 3 am, an on-call engineer who knows that reverting is always safe will revert in thirty seconds. One who suspects that reverting might corrupt data will spend forty minutes thinking about it, **with the site down.**

### Reading the diagram

No new boxes. Look at **canary** and **control** again and notice something that was true all along: **they are two versions of the code, running at once, against the same database.** Put the naive rename into the release and say what happens to the control group at the instant the migration runs.

### What an interviewer will push on

*"How do you rename a column in a live system with zero downtime?"* Expand and contract: add the new column, dual-write, backfill in batches, switch reads while still writing both and drop the old column only later. Each step is compatible with the previous version of the code, so any step before the last can be rolled back.

> **New words**
> - **Expand and contract:** changing a schema or interface by first adding the new form, migrating to it and only then removing the old form.
> - **Backfill:** populating a new column or store with existing data.
> - **Backward compatible:** a change that the previous version of the code continues to work with.

### Check yourself

**1. During the dual-write phase, a serious bug is found and the code is rolled back. Is any data lost?**
No. The old column was still being written and is still what the old code reads.

**2. A producer is about to start emitting events in a new format. What should be deployed first?**
Consumers that can read both the old and the new format.

## 6
### Two decisions that look like one

A team has built a new recommendations carousel for the home page. Marketing wants it live at **10 am on Friday**, with a press release.

The obvious plan: **deploy it at 10 am on Friday.** Think about what that does. The riskiest technical operation has been scheduled for a fixed, public moment. If the deploy is slow, it is late. If it is broken, it is broken in front of journalists, and undoing it means a rollback that takes twenty minutes.

The mistake is treating two different decisions as one:

- **Deploy**: *is this code running on our servers?* A technical decision
- **Release**: *can users see this feature?* A product decision

**Separate them, and both get easier.**

### A feature flag

The new code is wrapped in a condition whose value is read at runtime, from a flag service.

```python
def home_page(user):
    sections = [hero(), recent_orders(user)]

    if flags.enabled("new_recs", user=user):
        sections.append(recommendations_v2(user))
    else:
        sections.append(recommendations_v1(user))

    return render(sections)
```

With the flag off, **the new code is on every server and runs for nobody.** This is called **deploying dark.**

### Now replay the launch

| When | What happens | If something is wrong |
|---|---|---|
| **Monday** | Code deployed through the normal waves, flag **off** | No user has seen anything |
| **Tuesday** | Flag on for **employees** | Colleagues find the typo |
| **Wednesday** | Flag on for **1% of users** | **Flip it off. Seconds** |
| **Thursday** | **10%.** Load on the recommendation service looks fine | Flip it off |
| **Friday, 10:00** | **100%.** Marketing sends the press release | **Flip it off** |

The exciting moment on Friday is **changing a number.** No build, no deploy, no servers restarting. The code has been in production for four days and has already served a few hundred thousand people.

### The comparison that matters

Look at the right-hand column of that table against the alternative:

```
something is wrong. how long until users stop seeing it?

  roll back a deploy     find the commit, run the pipeline,
                         replace 200 servers              ~20 minutes

  turn off a flag        change a value                   ~5 seconds
```

In the damage formula from step 1, **duration has just fallen by two orders of magnitude.** And the person doing it needs no knowledge of the code, which matters at 3 am.

### Percentages that behave

"10% of users" must mean **the same 10% on every request**, or the carousel appears and disappears as someone browses. So the flag service hashes the flag name and user id into a bucket:

```python
def enabled(flag, user_id, percent):
    bucket = stable_hash(f"{flag}:{user_id}") % 100
    return bucket < percent
```

Raising 10 to 25 keeps the original people in and adds new ones. (The config rollout lesson goes through why the flag's name is part of the hash.) And flag values are cached in each server's memory, **so checking one costs nothing and keeps working if the flag service is down.**

### Kill switches

A close relative. A flag that exists **in order to be turned off in an emergency**, for a feature that is already fully launched:

```python
if flags.enabled("search_suggestions", default=True):
    suggestions = suggest(query)
```

When the suggestion service is melting during a sale, on-call turns it off, **and search keeps working without it.** Deciding in advance which features can be sacrificed to protect the important ones is called planning for **graceful degradation.**

### What flags do not do

Three cautions, because flags get oversold:

- **A flag does not undo data.** If the new feature spent Wednesday writing malformed rows, turning it off stops new ones and the rows remain. Step 5's rules still apply
- **A flag flip is a production change.** Setting it to 100% can melt a backend as surely as a deploy can. **Ramp it, and watch it**, as you would a rollout
- **Flags accumulate.** Each one doubles the paths through that code. Give each an owner and a date, and **delete the flag and the old branch a few weeks after launch**

### Reading the diagram

A new box: **flag service**, with an arrow into the fleet that **does not pass through the pipeline.** That is the whole step, drawn. Trace two ways to stop users from seeing a broken carousel: one through the pipeline and one through the flag service, and put a time on each.

### What an interviewer will push on

*"How would you launch a risky feature on a fixed date?"* Deploy the code earlier behind a flag that's off, validate with staff and then a small percentage and on the day only change the flag. That separates deploy risk from release timing and gives a rollback measured in seconds. Add that flags don't undo data and need cleaning up.

> **New words**
> - **Dark deploy:** deploying code to production with the feature disabled.
> - **Release:** making a feature visible to users.
> - **Graceful degradation:** turning off less important features so that essential ones keep working.

### Check yourself

**1. A feature behind a flag is causing errors. What is the fastest mitigation?**
Turn the flag off. It takes effect in seconds, without a build or deploy.

**2. A flagged feature wrote incorrect prices to the database for an hour. Does turning the flag off fix the problem?**
No. It stops further bad writes. The incorrect rows still have to be found and corrected.

## 7
### It got through anyway

Canary, judge, waves, reversible migrations, flags. **And at 3:12 pm on a Tuesday, checkout is failing for everyone**, because of something that none of them caught.

This always eventually happens. The last step is what to do then, and it is as much a part of the design as the pipeline.

### Two different goals

An engineer with a broken system feels a strong pull towards one question: **why is this happening?** It is the interesting question. They open the code, form a theory and start reading.

**Meanwhile customers cannot pay.** The first goal of an incident is different:

> **Mitigate first. Diagnose later.** Make the users okay, by the fastest safe means. Understanding can wait until they are.

A doctor with a bleeding patient stops the bleeding before establishing how the accident happened.

### The mitigations, in order of speed

Have these as a ladder and try them from the top:

| | Action | Takes | Use when |
|---|---|---:|---|
| 1 | **Turn off the flag** | Seconds | The problem is in a flagged feature |
| 2 | **Revert the last change**, code or config | Minutes | Something was released recently |
| 3 | **Drain the region or zone** | Minutes | The problem is confined to one place |
| 4 | **Shed load**, or disable a non-essential feature | Minutes | It is an overload |
| 5 | Scale up | Minutes to tens of minutes | It is a capacity shortfall |
| 6 | **Write a fix and deploy it** | An hour, if lucky | **Nothing above applies** |

Notice where "fix the bug" sits. **Last.** A fix written under pressure, in a hurry and deployed with the safeguards skipped, is one of the most reliable ways to start a second incident.

And the trigger for number 2 does not need proof. **"A deploy went out at 2:58 and this started at 3:12" is enough.** Reverting an innocent deploy costs twenty minutes. Debating it costs much more.

### Give people roles

The second failure mode is social. Within five minutes there are fourteen people in a call. Three are changing things at once without telling each other. A director asks for an update every ninety seconds. **Nobody is in charge.**

So, from the first minutes:

- **The incident commander** coordinates and decides. **They do not debug.** Their job is to know what is happening and who is doing what
- **One or two responders** have their hands on the system. **One change at a time, announced before it is made**
- **A communications lead** writes the updates to support, leadership and the status page, so that nobody interrupts the responders
- **Someone keeps the timeline**

On a small team, one person may hold two roles. **Naming the commander out loud, "I'm running this", is the part that matters.**

### Keep a timeline

A running log, in the incident channel, of what was seen and done, with times:

```
15:12  alert: checkout error rate 34%
15:14  Meera is incident commander
15:15  deploy 8812 (payments) went out at 14:58. suspect
15:16  Dev reverting 8812
15:24  revert complete. errors 34% → 2%
15:27  errors at baseline. status page updated
15:41  closed. 29 minutes of impact
```

It takes seconds per line. It stops two people trying the same thing, lets someone who joins at 15:20 catch up without asking and **becomes the raw material for the review**, when nobody will remember the order of events.

### Say what you know

Updates have a simple shape, and it is worth having ready: **impact, what we are doing, when the next update will be.**

> "About a third of checkouts have been failing since 15:12. We are reverting a payments release from 14:58. Next update at 15:30."

It contains no speculation about the cause, and it tells the reader when they can stop refreshing.

### Afterwards

Two days later, when everyone has slept, there is a review. Suppose the cause was this: an engineer ran the deploy tool with the production flag set, believing it was pointed at staging.

One version of the review concludes: **"the engineer should be more careful."** Consider what that achieves. The engineer already wishes they had been. **The tool is exactly as dangerous as it was on Monday, and the next person is exactly as likely to do it.**

The other version asks **what made the mistake possible**:

- Why do staging and production look identical in this tool?
- Why was there no confirmation step for production?
- Why did the canary not run for a deploy made this way?
- Why did the alert take 14 minutes to fire?

and ends with a list:

| Action | Owner | By |
|---|---|---|
| Production deploys go only through the pipeline, with a canary | Dev | 15 Jan |
| Alert on checkout success rate, firing within 3 minutes | Meera | 8 Jan |
| Red banner in the deploy tool when targeting production | Arjun | 22 Dec |

This is a **blameless review**, and the callout states its test: **it ends in a system change with an owner, and not in "be more careful."** Blameless is not about being kind, though it is that too. **It is that people who expect to be punished hide what happened**, and then you cannot fix it.

### The whole answer, in one minute

> "Most outages start with a change, so I limit how many users a bad change reaches and for how long. Releases go to a small canary compared automatically against a control, with missing metrics counted as failure, then expand by zone and region with bake time. Schema changes use expand and contract so rollback is always safe, and features ship dark behind flags so release is separate from deploy. When something gets through, I mitigate before diagnosing, with a named incident commander, and the blameless review ends in system changes with owners."

### Reading the diagram

The complete system, with the last box: **on-call**, on an arrow from the analysis labelled *page.* It is now 3:12 pm. Start at that box, and narrate the next fifteen minutes using only things that are in this diagram. **You should have a way to stop the damage well before you have a theory about its cause.**

### What an interviewer will push on

*"You're on call. Error rate jumped to 30% ten minutes after a deploy. What do you do?"* Declare it, take or assign incident command and revert the deploy immediately, without waiting to prove it's the cause. Confirm recovery on the metrics, communicate impact and next update time and keep a timeline. Diagnose after users are fine and finish with a blameless review that has owned actions.

> **New words**
> - **Mitigation:** an action that reduces or stops the impact of an incident, whether or not the cause is known.
> - **Incident commander:** the person who coordinates the response and makes decisions during an incident.
> - **Blameless review:** an analysis of an incident that looks for systemic causes and does not assign personal fault.

### Check yourself

**1. An outage began shortly after a release, and nobody is yet sure the release is the cause. Should you revert?**
Yes, if the revert is safe. It is fast and cheap compared with continuing the outage while investigating.

**2. Why shouldn't the incident commander also be the person debugging?**
Someone absorbed in debugging loses track of the overall situation, so coordination, decisions and communication stop happening.

**3. A review concludes "the engineer will double-check the environment next time". What is wrong with this as an outcome?**
Nothing in the system has changed, so the same mistake is as likely as before. The outcome should be a change that prevents or catches it, with an owner and a date.
