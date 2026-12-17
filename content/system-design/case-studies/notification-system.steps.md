## 1
### How it starts

At the beginning, a company sends notifications like this. The orders team needs to email a receipt, so they write:

```python
sendgrid.send(to=user.email, subject="Your receipt", ...)
```

The payments team needs to text a code, so they integrate an SMS provider. The social team wants push notifications, so they integrate Apple's and Google's services. It takes each team a week.

### How it looks three years later

There are 25 services, each sending its own messages, and the problems have become product problems:

- A user **turned off marketing emails** and still gets them, because one team never checked the setting
- A customer received **eleven notifications in four minutes**, from six teams, none of whom knew about the others
- A retry bug sent **the same "payment failed" SMS 40 times**
- At 3 am, a job sent **"you left something in your cart"** push notifications to 2 million sleeping people
- The email provider had an outage, and **no team had a fallback**
- Legal asks *"show me every message we sent this person last year"*, and **nobody can**

None of these is a bug in one service. They come from there being no single place responsible for talking to users. So the company builds one: a **notification system** that other services call.

### Requirements

| Functional | Non-functional |
|---|---|
| Internal services request a notification to a user | **Never send the same one twice** |
| Channels: push, email, SMS | **Do not lose** an accepted notification |
| Users control what they receive | **A login code arrives in seconds**, even during a campaign |
| Content comes from templates | A provider outage must not stop everything |
| | Every send is recorded |

Out of scope unless asked: an in-app inbox, A/B testing of copy and the campaign editor.

### Numbers

```
notifications   200 million a day  ≈  2,300 per second
peak            a campaign to 20M users in 30 minutes
                                   ≈ 11,000 per second extra

mix             push 70% · email 25% · SMS 5%
rough price     push ~free · email ~₹0.01 · SMS ~₹0.20
```

What these say:

- **The average is modest and the peaks are violent**, because campaigns are sudden. That points at queues
- **SMS costs real money per message.** A bug that loops is a financial incident, which raises the importance of deduplication
- **The slow parts are all external.** We do not control how fast Apple, the email provider or a telecom operator respond

### The shape of the answer

Before the details, the pipeline in one line:

```
accept  →  decide  →  queue  →  send
(store     (may we?   (per       (call the
 it once)   which     channel)   provider)
            channel?)
```

Each of the next steps takes one stage. It is a good thing to draw in the first five minutes, because it gives the interviewer a map.

### The request from a caller's point of view

Design the interface early, since it encodes several decisions:

```http
POST /v1/notifications
Idempotency-Key: order-8812-receipt

{
  "user_id": "u_4411",
  "template": "order_receipt",
  "data": { "order_id": 8812, "total": "₹1,240" },
  "category": "transactional"
}
```

Look at what is **not** in it: no email address, no phone number, no message text and no choice of provider. **The caller says what happened and to whom.** This system decides how to tell them. That is what allows preferences, channels and wording to change without touching 25 services.

### Reading the diagram

Internal services on the left, a notification API with "idempotency key" on it and, on the far right, three groups of external providers. Nothing connects the middle to the right yet. The steps ahead fill that gap, one box at a time.

### What an interviewer will push on

*"Design a notification service."* Frame it as a pipeline: accept idempotently, check preferences, queue per channel and priority, send through providers with retries. Name the two requirements that drive the design early: no duplicates, and urgent messages must not wait behind bulk ones.

> **New words**
> - **Channel:** a means of reaching a user, such as push, email or SMS.
> - **Transactional notification:** a message triggered by the user's own activity, such as a receipt or a login code, as opposed to marketing.
> - **Provider:** an external service that performs the actual delivery.

### Check yourself

**1. Why should calling services not pass the user's email address and message text?**
The notification system needs to own channel choice, preferences and wording. If callers decide those, each must re-implement the rules and they drift.

**2. Which number in the estimates suggests putting queues in the design?**
The campaign peak: a sudden burst far above the average, sent to external providers that have their own limits.

## 2
### Accept first

The orders service calls us: *send user 4411 their receipt for order 8812.* The first stage has a narrow job. **Take responsibility for this notification, exactly once, and answer quickly.**

### Why not just send it now?

The tempting handler does everything inline:

```python
def notify(req):
    prefs = load_prefs(req.user_id)
    html = render(req.template, req.data)
    email_provider.send(req.user_id, html)   # 300 ms? 30 s?
    return ok()
```

The orders service is now waiting for an email provider. **If the provider takes 30 seconds, so does checkout's receipt call.** If it times out, the caller does not know whether the email went, so it retries, **and the customer may get two.** And if our process dies halfway, the request exists nowhere at all.

So split it. **Accepting and sending are different operations**, with a durable record between them.

### What accepting does

1. **Validate**: does the template exist, is the data for it present, is the caller allowed to send this category?
2. **Record it**, durably, with its idempotency key
3. **Answer `202 Accepted`** with an id
4. Leave the rest to the stages behind

`202` is the right status: *I have your request and will process it.* It takes about 10 ms, whatever Apple is doing today.

### The idempotency key, in detail

The caller's request carries `Idempotency-Key: order-8812-receipt`. Follow why.

1. The orders service calls us
2. We record the notification and reply
3. **The reply is lost.** A connection reset
4. The orders service retries, as it should, **with the same key**

The database has a unique constraint, so the second attempt finds the first:

```sql
CREATE TABLE notifications (
  id        uuid        PRIMARY KEY,
  caller    text        NOT NULL,
  idem_key  text        NOT NULL,
  user_id   text        NOT NULL,
  template  text        NOT NULL,
  data      jsonb       NOT NULL,
  status    text        NOT NULL DEFAULT 'accepted',
  UNIQUE (caller, idem_key)
);
```

```python
def accept(caller, key, req):
    row = db.fetch_one("""
        INSERT INTO notifications (...)
        VALUES (...)
        ON CONFLICT (caller, idem_key) DO NOTHING
        RETURNING id""")
    if row is None:
        row = db.find(caller, key)     # seen before
    return Accepted(id=row.id)
```

**Both calls receive the same id, and one notification exists.** The insert and the check are one atomic statement, so two retries arriving together are also safe.

### A good key describes the intent

This is a detail that separates answers. Compare:

- `Idempotency-Key: 7f3a-random` generated **afresh on each attempt.** Useless: each retry looks new
- `Idempotency-Key: order-8812-receipt`. **Derived from the thing being announced.** However many times any code path tries to send the receipt for order 8812, there is one

So document for callers: **the key should identify the business event.**

### Then route

Once recorded, a notification is picked up by the **router**, the component that will decide what to do with it. The handoff from database to queue is the dual write problem from the sagas lesson, and the same answer applies: **an outbox.** The row is inserted with status `accepted` and a relay publishes it, so a crash between the two cannot lose it.

### The record is also the history

A side benefit of having one row per notification: its `status` can move through its life.

```
accepted → suppressed            user opted out
accepted → queued → sent → delivered
accepted → queued → failed       all retries used
```

Support's question, *"did we email this person their receipt?"*, and legal's, *"what did we send them last year?"*, are now queries. So is the engineer's: *"why didn't this arrive?"*

### Bulk requests

One thing the API should not be used for: a campaign to 20 million users as 20 million calls. Offer a separate endpoint that takes **an audience**, stores one campaign record and expands it into individual notifications in the background, at a controlled rate. The idempotency key for each is derived: `campaign-55:u_4411`.

### Reading the diagram

The API now has an arrow to a new box: **router, prefs · caps · templates.** Three words on one box, and they are the next step. Note that the caller's arrow ends at the API: **once it has its 202, it is no longer involved.**

### What an interviewer will push on

*"How do you make sure a user doesn't get the same SMS twice?"* A caller-supplied idempotency key derived from the business event, with a unique constraint at acceptance. Then add that this covers duplicate requests, and that retries to the provider need their own care, which comes later.

> **New words**
> - **202 Accepted:** an HTTP status meaning the request has been received for later processing.
> - **Idempotency key:** an identifier that lets a server recognise repeated submissions of the same operation.

### Check yourself

**1. A caller generates a new UUID as the idempotency key on every retry. What happens?**
Each retry is treated as a new notification, so the user can receive duplicates. The key must be the same across retries.

**2. Why reply 202 and not wait until the email is sent?**
Sending depends on external providers that may be slow or down. The caller should not wait for them, and the durable record guarantees the work will be done.

## 3
### Should we send this at all?

The notification is recorded. Before anything is rendered or queued for delivery, the router asks a question that the 25 separate integrations kept forgetting: **does this user want this message, on this channel, right now?**

It is easiest to see as a series of gates, with one real message going through.

### A message arrives at 11:40 pm

*Template: `price_drop`. User: Meera. "The headphones you saved are 20% off."*

**Gate 1. What kind of message is it?**

Categories are the foundation, because the rules differ completely:

| Category | Example | Can the user turn it off? |
|---|---|---|
| **Critical** | Login code, "new sign-in from Jakarta" | **No** |
| **Transactional** | Receipt, "your parcel is out for delivery" | Partly: channel choice |
| **Product** | "Ravi commented on your review" | Yes |
| **Marketing** | **"Headphones are 20% off"** | **Yes, and in many places they must have opted in** |

The category comes from the **template's definition**, reviewed once, and not from whatever a caller passes. Otherwise every marketing message will discover that it is critical.

**Gate 2. What are Meera's preferences?**

```
user u_4411
  marketing   push: on    email: off   sms: off
  product     push: on    email: on    sms: off
  timezone    Asia/Kolkata
  quiet hours 22:00 – 08:00
```

Marketing is allowed, **by push only.** So the email version dies here, and the push continues.

**Gate 3. What time is it for her?**

It is 11:40 pm in Kolkata, inside her quiet hours. A sale can wait. **Schedule it for 8 am her time.** (A login code would pass straight through: critical messages ignore quiet hours.)

Note that this needs her **time zone.** "Don't send at night" implemented in server time sends at night to half the world.

**Gate 4. How much have we already bothered her?**

A **frequency cap**: at most, say, 2 marketing pushes a day. Meera has had two today, from the travel team and the electronics team. **Suppressed.**

It is a counter with an expiry:

```python
def under_cap(user, category, limit=2):
    key = f"cap:{user}:{category}:{local_date(user)}"
    n = redis.incr(key)
    if n == 1:
        redis.expire(key, 2 * 86_400)
    return n <= limit
```

This gate is the one that fixes "eleven notifications in four minutes", and it can **only** exist in a central system, because no single team can count the others' messages.

**Gate 5. Is it still true?**

For delayed messages, check again at send time. By 8 am the headphones may be sold out, or Meera may have bought them last night. **A message scheduled hours ago should carry an expiry**, and ideally a condition.

### Record the no

When a gate stops a message, set the notification's status and the reason:

```
ntf_93a1   suppressed   reason: frequency_cap (2/2 marketing today)
```

Otherwise "why didn't I get the email?" becomes an afternoon of log reading. **Suppressions are also a useful metric**: if 40% of a team's messages are being capped, that is worth a conversation.

### Then render

Only a message that survived the gates is turned into words: pick the template for the channel and the user's language, fill in the data.

```
push.en   "{{product}} is {{discount}} off"
push.hi   "{{product}} पर {{discount}} की छूट"
```

Keeping templates here, versioned, means a typo in a receipt is fixed without deploying the orders service. **Escape the data**, since a user-supplied name is going into an HTML email.

### Unsubscribing must work, fast

A detail with legal weight. The unsubscribe link in an email writes to this same preferences store, **without requiring a login**, using a signed token. And the check happens at send time, so a message already queued when she unsubscribed is still stopped. Marketing email also needs the standard one-click unsubscribe header, which large mailbox providers now require of bulk senders.

### Where preferences live

Read on every notification and changed rarely, so: a database, with a cache in front, invalidated on change. If it is unreachable, **fail closed for marketing and open for critical.** Sending a login code without reading preferences is correct. Sending an advert without reading them is not.

### Reading the diagram

A new box under the router: **preferences.** Put three messages through the router and say which gate, if any, stops each: a login code at 3 am, a receipt to someone who opted out of marketing and a sale alert to Meera at 11:40 pm.

### What an interviewer will push on

*"Where do you check user preferences?"* Centrally, in the router, before queueing for a channel, along with quiet hours in the user's time zone and frequency caps across all teams. Categories decide which rules apply, so critical messages bypass them.

> **New words**
> - **Quiet hours:** a period during which non-urgent notifications are held back.
> - **Frequency cap:** a limit on how many messages of a kind a user may receive in a period.
> - **Suppression:** a decision not to send a message, recorded with its reason.

### Check yourself

**1. Why can't a frequency cap be implemented separately by each team that sends notifications?**
The cap is about the total a user receives. Each team sees only its own messages.

**2. A one-time login code arrives for a user whose quiet hours have started. What should happen?**
It is sent immediately. It is critical and the user is actively waiting for it.

## 4
### One queue, one bad afternoon

Messages that passed the gates now need to go out. The first design puts them all on a single queue, with a pool of workers that take the next message and call the right provider. It works well for months.

Then, on a Thursday, **the email provider slows down.** Calls that took 200 ms take 30 seconds.

### Follow the workers

We have 50 workers.

- **14:00:00.** A worker takes an email and begins a 30-second call
- **14:00:05.** More emails come up. More workers are stuck
- **14:00:40.** **All 50 workers are waiting on the email provider**
- **14:00:41.** A push notification arrives: *"Your cab is here."* Apple's service is perfectly healthy and would take it in 100 ms. **It sits in the queue, because there is no worker free to send it**
- **14:02:10.** A login code by SMS. The SMS provider is fine. **It waits too.** A user stares at "enter the code we sent you"

**One provider's bad day has become an outage of all three channels.** This is head-of-line blocking, through a shared resource.

It is a supermarket with one queue for all tills, where the customer at the front is disputing a refund.

### Separate them

Give each channel **its own queue and its own workers.**

```
                  ┌──▶ [ push queue  ] ──▶ push workers  ──▶ APNs / FCM
router ───────────┼──▶ [ email queue ] ──▶ email workers ──▶ email provider
                  └──▶ [ SMS queue   ] ──▶ SMS workers   ──▶ SMS provider
```

Replay Thursday. All the **email** workers get stuck. The email queue grows to 400,000. **Push and SMS do not notice anything.** At 14:40 the provider recovers and the email queue drains. Receipts were 40 minutes late, which is a minor incident.

This is the **bulkhead** pattern: separate resources, so that exhaustion in one does not spread.

### What else the split gives you

Once the channels are separate, each can be tuned for what it actually is:

| | Push | Email | SMS |
|---|---|---|---|
| Typical call | 100 ms | 300 ms | 500 ms |
| Provider limit | Very high | By your plan and reputation | **Low, and per country** |
| Cost of a duplicate | Annoying | Annoying | **Money, and very annoying** |
| Batching | Over one HTTP/2 connection | Often batch APIs | One by one |
| Workers | Many, async | Moderate | **Few, with a strict rate limit** |

With one shared pool, the SMS provider's limit of, say, 300 a second would have had to be enforced inside generic workers. Now it is simply **the rate at which the SMS workers run.**

### The worker

Each is small, and the shape is the same for all three:

```python
def run_email_worker():
    for msg in email_queue.consume():
        if already_sent(msg.id):
            msg.ack()
            continue

        rate_limiter.wait()
        result = provider.send(msg, timeout=10)

        record(msg.id, result)
        msg.ack()
```

Three lines carry weight:

- **`already_sent`**: queues deliver at least once, so a worker may see a message a second time after a crash
- **`timeout=10`**: without it, a hung provider holds the worker for ever
- **`ack` last**: if the worker dies before it, the message is redelivered and not lost

### What to watch

With queues between stages, the system can fail quietly. The one graph per channel that matters most is **the age of the oldest message waiting.** Depth alone misleads: 100,000 queued during a campaign is normal, **and one login code waiting 90 seconds is an incident.**

### Channel fallback

A product question that fits here. If a push notification for *"your flight is delayed"* cannot be delivered, should we send an SMS? Perhaps, for important categories: the template can declare an ordered list, `push, then sms after 5 minutes if not delivered`. It is implemented as a new message onto the other queue.

### Is splitting by channel enough?

Not quite, and it is worth leaving the thread visible. Inside the SMS queue right now there might be **a campaign of 2 million messages**, and behind it, **a login code.** Same channel, same queue. We have solved "email blocks SMS" and not "marketing blocks security". That is step 6.

### Reading the diagram

The middle has filled in: three queues between the router and the three providers. Choose a provider and imagine it on fire. **Trace which boxes are affected.** If the answer is one row of the diagram and nothing else, the step has done its job.

### What an interviewer will push on

*"Your email provider becomes very slow. What happens to push notifications?"* Nothing, because each channel has its own queue and worker pool. With a shared pool, slow email calls would occupy every worker and block all channels. Name it as bulkheading.

> **New words**
> - **Bulkhead:** isolating resources per workload so that one failing workload cannot exhaust resources needed by others.
> - **Head-of-line blocking:** work waiting because slower work ahead of it occupies the shared resource.

### Check yourself

**1. Why acknowledge a queue message after sending and not before?**
If it were acknowledged first and the worker crashed during the send, the message would be lost. Acknowledging after means a crash leads to redelivery.

**2. Which metric best tells you that SMS delivery is in trouble: queue depth, or age of the oldest message?**
Age of the oldest message. It directly measures how long users are waiting.

## 5
### Everything past this line is somebody else's computer

The last stage is a call to a company we do not control. It will fail in every way there is, and the worker's quality is mostly in how it handles those ways. It helps to sort failures into three kinds, because **each needs a different response.**

### Kind 1: it failed, and trying again may work

A 500, a 503, a connection refused, a 429 saying slow down. **Retry, but not immediately.**

```
attempt 1   fails
  wait ~2 s
attempt 2   fails
  wait ~8 s
attempt 3   fails
  wait ~30 s
attempt 4   succeeds
```

Increasing gaps, **exponential backoff**, give the provider time to recover. Randomness in each gap, **jitter**, stops ten thousand failed messages from returning in the same second. And if the response has `Retry-After`, obey it.

Do not sleep in the worker for this. **Put the message back with a delay**, so the worker can get on with others.

### Kind 2: it failed, and trying again never will

The phone number does not exist. The email address bounced permanently. Apple says the device token is no longer registered, because the app was uninstalled. **Retrying is pointless, and sometimes harmful**: mailbox providers penalise senders who keep mailing dead addresses.

So: **stop, record why and fix the data.**

```python
def classify(result):
    if result.status in (429, 500, 502, 503):
        return "retry"
    if result.code in ("invalid_number", "hard_bounce",
                       "unregistered_token"):
        return "permanent"
    return "retry" if result.timed_out else "permanent"

def on_permanent(msg, result):
    record(msg.id, "failed", reason=result.code)
    if result.code == "unregistered_token":
        devices.delete_token(msg.token)
    if result.code == "hard_bounce":
        users.mark_email_invalid(msg.user_id)
```

### Kind 3: we do not know

This is the hard one. We called the SMS provider and, after 10 seconds, **the call timed out.**

What happened? Possibly the request never arrived. Possibly it arrived, **the SMS was sent and only the response was lost.** From where we sit, the two are identical.

- Retry, and **the user may get two texts**
- Do not retry, and **the user may get none**

There is no way to make this disappear. There are ways to handle it well:

1. **Send the provider an idempotency key**, our notification id, if their API supports one. Then a retry is safe, and this is the best case
2. **Ask.** Many providers let you query for a message by your reference before retrying
3. **Decide by cost.** For a login code, retry: two codes are much better than none. For a marketing SMS, do not: a missing advert harms nobody

Stating that **exactly-once delivery to an external system is not achievable in general**, and then showing these three, is a strong moment in an interview.

### After enough tries: the dead letter queue

A message that has failed five times should stop occupying the pipeline. Move it to a **dead letter queue**, a separate place for messages that need attention, with its error attached.

That queue needs an owner and an alert. **A sudden rise usually means a bug**, such as a template that renders invalid HTML, and after the fix the messages can be replayed. Before replaying, check that they are still worth sending.

### When the provider itself is down

If every call to provider A has failed for two minutes, retrying each message individually is the wrong response. A **circuit breaker** notices the pattern, stops calling A and, for channels where we have one, **routes to provider B.**

```
error rate to A > 50% for 60 s
  → open the circuit
  → critical SMS go via B
  → marketing SMS wait
  → every 30 s, try one message on A. If it works, close
```

Having a second provider costs money and some integration work. For login codes, where no SMS means nobody can sign in, it is usually worth it. And it must **carry some traffic in normal times**, or you will discover on the day that its credentials expired.

### "Sent" is not "delivered"

A last distinction. A `200` from the provider means *they accepted it.* Delivery is reported later, **by a webhook**: delivered, bounced, marked as spam. So the system has a small endpoint that receives these, verifies their signature and updates the notification's status. Delivery rate per provider and per country is then a dashboard, and a drop in it is an early alarm.

### Reading the diagram

No new boxes. The step lives on the three arrows on the right, from workers to providers. Take one of them and say what happens for each response: 200, 503, "invalid number" and no response at all.

### What an interviewer will push on

*"The call to the SMS provider timed out. Do you retry?"* It may have been sent already. If the provider supports idempotency keys, retry with one. Otherwise check status by reference if possible, and if not, decide by the cost of a duplicate against the cost of a miss, which differs for a login code and an advert.

> **New words**
> - **Permanent failure:** an error that will recur on every retry, such as an invalid address.
> - **Dead letter queue:** a queue holding messages that could not be processed after several attempts, for inspection.
> - **Circuit breaker:** a mechanism that stops calls to a failing dependency for a time and probes for recovery.

### Check yourself

**1. A push send fails with "device token unregistered". What should the worker do?**
Not retry. Record the failure and delete the token, since the app has been uninstalled or the token replaced.

**2. A campaign email call times out and the provider has no idempotency support or status lookup. Retry?**
Probably not. A missed marketing email is less harmful than a duplicate.

## 6
### 10:02 on a Friday

At 10:00, marketing launched the festive sale: an SMS to **2 million customers.** The messages passed their checks and are in the SMS queue. Our provider accepts 500 a second, so they will take **a little over an hour** to send. All fine.

At 10:02, Arjun tries to log in to move money for his mother's surgery. The bank-grade part of our app texts him a six-digit code, **valid for 5 minutes.**

**His code joins the SMS queue at position 1,940,001.**

It will be sent at about 11:06. It will have been invalid for an hour.

### Nothing is broken

That is what makes this a design problem and not a bug. The queue is working. The workers are working. The provider is healthy. Every dashboard that measures throughput looks excellent. **We simply treated a login code and an advert as the same kind of thing.**

### Lanes

A hospital does not see patients strictly in order of arrival. An airport has a lane for people whose flight leaves in ten minutes. **The fix is separate queues by priority**, inside each channel.

| Lane | Examples | Target | Volume |
|---|---|---|---|
| **Critical** | Login codes, fraud alerts, password reset | **Seconds** | Small |
| **Transactional** | Receipts, delivery updates | A minute or two | Medium |
| **Bulk** | Campaigns, digests | **Hours are fine** | Enormous |

So the SMS channel has three queues. Arjun's code goes into `sms.critical`, **which contains four other messages**, and is sent in under a second.

### Priority alone is not enough

There is a second resource to think about, and candidates who stop at "separate queues" miss it. **All three lanes share the provider's limit of 500 a second.**

If the bulk workers are sending at 500 a second, then a critical worker that picks up Arjun's code instantly **is told 429 by the provider.** The lane was free and the road was not.

So the capacity has to be divided too:

```
provider limit: 500 SMS/s

  critical       reserved 150/s   can borrow up to 500
  transactional  reserved 100/s   can borrow up to 350
  bulk           gets what is left, at most 250/s
```

**Bulk is capped below the total, permanently.** The campaign now takes two hours and not one, and nobody cares. There is always room for the next login code.

```python
def bulk_worker():
    for msg in queues.sms_bulk:
        bulk_budget.wait()           # 250/s, never more
        send(msg)
```

For critical traffic, many companies go one step further and use **a separate provider account or sender id altogether**, which also protects its reputation from whatever marketing does.

### Who decides the lane?

The template's definition, as with categories in step 3. `login_code` is critical because it was reviewed and marked so. **If the caller could pass `"priority": "high"`, within a quarter everything would be high**, and we would be back to one queue.

### Delivery tracking

The callout mentions two more things, and the first is tracking. For critical messages especially, "we sent it" is not good enough. Providers report delivery by webhook, so measure **time from accepted to delivered, at p95, per lane and per country.**

That metric catches problems nothing else does. If login codes to one mobile operator suddenly take 90 seconds, **no error is raised anywhere.** Users of that operator simply cannot log in, and the graph is how you find out before they tell you.

### Invalid device tokens

The second. Push tokens go stale continuously: people uninstall the app, reset phones, buy new ones. If nothing cleans them, after a couple of years **a large share of every push campaign is addressed to devices that no longer exist**, wasting capacity and skewing every delivery statistic.

So:

- When APNs or FCM reports a token as unregistered, **delete it**
- When the app starts, have it **re-register its token**, and record `last_seen`
- Periodically drop tokens not seen for many months

### Reading the diagram

The diagram has not changed, which is slightly deceptive: each queue box is now really three. Narrate Arjun's code from the API to his phone at 10:02, during the campaign, and name the two separate reasons it is not delayed: **its own queue** and **its own share of the provider's rate.**

### What an interviewer will push on

*"Marketing is sending 10 million messages. How do you keep OTPs fast?"* Separate priority lanes with their own queues and workers, and reserve part of the provider's rate limit for critical traffic, since a free worker is no use if the provider quota is consumed. Measure time to delivery per lane.

> **New words**
> - **Priority lane:** a separate queue and resource allocation for messages of a given urgency.
> - **Reserved capacity:** a share of a limited resource set aside for one class of work.
> - **OTP:** one-time password. A short-lived code used to verify a user.

### Check yourself

**1. A team adds a high-priority queue with its own workers, and login codes are still delayed during campaigns. What might they have missed?**
The shared provider rate limit. Bulk workers can consume it all, so capacity must also be reserved for the critical lane.

**2. Why should the priority of a message come from its template and not from the calling service?**
Callers have every incentive to mark their messages urgent. A reviewed, central classification keeps the critical lane small.

## 7
### A message can be delivered too late to be worth delivering

The previous step made urgent messages fast. This one is about a complementary idea, which is easy to state and surprisingly often absent: **every notification has a time after which it should not be sent at all.**

### Go back to Arjun

Suppose the SMS provider had an outage from 10:00 to 10:40. Arjun tried to log in at 10:02, gave up at 10:06 and called the bank.

At 10:40 the provider recovers. Our system, reliable as designed, **retries his message and it succeeds.** At 10:40:12 his phone buzzes:

> *Your login code is 481 920. Valid for 5 minutes.*

He did not just try to log in. **As far as he can tell, somebody else is trying to get into his bank account.** He panics, locks the account and spends an hour with fraud support. During the recovery, 30,000 other people receive the same message.

**The callout says it: a late one-time code is worse than none.** Our reliability machinery, which worked hard never to lose a message, produced the harm.

### Other messages rot too

Once you look for it, most notifications have a shelf life:

| Message | Worthless after |
|---|---|
| "Your login code is 481920" | **5 minutes** |
| "Your cab is arriving" | **10 minutes** |
| "Flash sale ends at 6 pm" | 6 pm |
| "Ravi invited you to a call now" | 1 minute |
| "Your parcel is out for delivery" | The end of the day |
| "Your receipt" | **Days. Send it whenever** |

It is the best-before date on milk. A receipt is tinned food.

### Put the expiry on the message

Each template declares a time to live. At acceptance, it becomes an absolute deadline on the notification:

```python
def accept(req):
    tpl = templates[req.template]
    return store.insert(
        ...,
        lane=tpl.lane,
        expires_at=now() + tpl.ttl,      # e.g. 5 minutes
    )
```

### Check it at the last moment

And the worker looks at the clock **immediately before calling the provider**:

```python
def handle(msg):
    if now() >= msg.expires_at:
        record(msg.id, "expired")
        msg.ack()
        return

    result = provider.send(msg)
    ...
```

The placement matters. A check at enqueue time is useless, since the delay we fear happens **while the message waits.** It must be at the point of sending, and it applies equally to:

- the first attempt, after a long wait in a backlog
- **every retry**
- messages replayed from the dead letter queue after an incident
- messages released at 8 am after quiet hours

Replay Arjun's outage. At 10:40 the worker picks up his message, sees that it expired at 10:07 and **marks it expired.** His phone stays quiet.

### It also makes recovery much faster

A second benefit, which is easy to miss. After a 40-minute outage, the critical queue holds perhaps 90,000 messages. **Nearly all of them have expired.** Without the check, the workers would spend minutes sending dead codes, **and new logins would wait behind them.** With it, the backlog is discarded in seconds and the person logging in at 10:40:05 gets their code at 10:40:06.

This is the same idea as dropping expired requests in the backpressure lesson: **do not do work whose answer nobody wants.**

### A newer message can make an older one stale

A related refinement. Arjun taps "resend code" three times. There are now three messages, and **only the last code works.** Similarly, "your cab is 8 minutes away" is replaced by "2 minutes away".

So a template can declare a **collapse key**: a newer message with the same key supersedes any unsent older one.

```
collapse_key: otp:u_4411:login
```

APNs and FCM support the same idea for push, replacing a notification already sitting on the lock screen.

### Choose what happens instead

Expiring silently is not always the end of the story. Per template:

- **Login code**: nothing. The user will request another
- **Cab arriving**: nothing
- **Flight gate change**: if push expired undelivered, **escalate to SMS**
- **Payment failed**: keep trying for days, and **alert** if it ultimately fails

And expiries are a metric. A spike in expired critical messages is a loud signal that a lane is unhealthy.

### Reading the diagram

Still the same boxes. Put your finger on the SMS workers, the last box before the provider, because that is where this step lives. Then tell Arjun's morning twice: once without the check and once with it.

### What an interviewer will push on

*"Your SMS provider was down for an hour and has just recovered. What do your workers do?"* Check each message's expiry before sending, so stale codes are dropped and not delivered late, and new critical messages are served first. Mention that sending an hour of old OTPs would alarm users and delay current ones.

> **New words**
> - **TTL (time to live):** how long a message remains worth delivering.
> - **Collapse key:** an identifier that lets a newer message replace an older one that has not been delivered or read.

### Check yourself

**1. Where should a message's expiry be checked: when it is queued, or when it is sent?**
When it is sent, including on every retry. The delay that makes it stale happens after queueing.

**2. A user presses "resend code" four times in a minute while the queue is slow. What mechanism avoids sending four texts?**
A collapse key per user and purpose, so a newer code supersedes the unsent older ones.

## 8
### "429 Too Many Requests", from your own supplier

The last scenario puts most of the lesson together. It is Diwali morning. Traffic is three times normal, and at 9:15 the primary SMS provider begins answering a large share of our calls with:

```http
HTTP/1.1 429 Too Many Requests
Retry-After: 20
```

They are throttling us. What does a well-designed system do over the next half hour?

### First, what it must not do

The naive worker treats the 429 as a failure and retries at once. **Our 500 attempts a second become 3,000.** The provider throttles harder, everything fails and some providers will suspend an account that behaves this way. We would have turned a slowdown into an outage, ourselves.

### Response 1: slow down, together

A 429 is backpressure, and the right response is to **reduce the send rate**, across all workers, and not only to retry one message later.

A simple and effective rule is the one TCP uses: **cut sharply on trouble, recover gently.**

```python
def on_result(result):
    if result.status == 429:
        rate.set(max(MIN, rate.value * 0.5))   # halve
    elif window_is_clean(seconds=30):
        rate.set(min(MAX, rate.value + 20))    # creep up
```

500 a second becomes 250, the 429s stop and the rate climbs back over ten minutes. Individual messages are rescheduled with **backoff and jitter**, respecting `Retry-After`.

### Response 2: spend the reduced capacity on what matters

At 250 a second, something has to wait. **The lanes from step 6 decide what.**

| Lane | At 9:15 |
|---|---|
| Critical | **Unaffected.** Its 150/s reservation fits within 250 |
| Transactional | Slowed. Delivery updates arrive some minutes late |
| Bulk | **Paused entirely.** The Diwali offer can go at noon |

And the expiry from step 7 is quietly discarding anything that became pointless while waiting.

### Response 3: switch provider, for critical messages only

If the throttling deepens until even login codes are delayed, **send them through the secondary provider.** Only them: moving 2 million marketing messages to a backup that is sized for emergencies would knock that over too.

```python
def choose_provider(msg):
    if msg.lane == "critical" and primary.circuit.is_open:
        return secondary
    return primary
```

### Response 4: recognise what will never work

Mixed into the failures are responses such as *invalid number* and *recipient has blocked messages*. **Those are not capacity problems and are not retried**, not now and not when the provider recovers. During an incident it is especially important that permanent errors leave the pipeline and do not consume the reduced rate over and over.

### Deliverability is part of the design

That is the callout, and it is what experienced people add. Whether our messages arrive at all depends on **our reputation with systems we do not own**, and our own behaviour builds or destroys it.

- **Email.** Mailbox providers score senders. Mailing dead addresses, a high rate of "report spam" and sudden huge volumes from a new IP address all push our mail into spam folders, **including our receipts.** So: authenticate mail with SPF, DKIM and DMARC, suppress hard bounces and complaints, warm up new IPs gradually and **send marketing from a different subdomain than transactional mail**
- **SMS.** Operators filter traffic that looks like spam, and several countries require **registered sender ids and pre-approved templates.** In India, that is the DLT registration that TRAI requires for commercial SMS. An unregistered template is silently dropped
- **Push.** Users who get too much turn notifications off for the whole app, **and that is usually permanent.** The frequency caps from step 3 are protecting a channel we can lose

A system that is technically perfect and has a burned sending domain delivers nothing.

### What the on-call engineer sees

Everything above is automatic, and someone should still know. The dashboard for this system, in the order it is read during an incident:

1. **Time to delivery, p95, critical lane**
2. Send rate and 429 rate per provider
3. Age of the oldest message, per lane
4. Failures by reason: throttled, permanent, expired
5. Money spent on SMS today, **because a loop shows up here first**

And two switches: **pause a campaign**, and **pause a template.** When some team's bug starts sending nonsense to a million people, the ability to stop it in ten seconds is worth more than anything else in the design.

### The whole answer, in one minute

> "Services call one API with a business-event idempotency key and get a 202. A router checks category, preferences, quiet hours and frequency caps, renders the template and puts the message on a queue per channel and priority, with part of each provider's rate reserved for critical traffic. Every message has an expiry, checked just before sending. Workers retry transient errors with backoff and jitter, stop on permanent ones and fail over to a second provider for critical messages. I'd track time to delivery per lane, and treat sender reputation as a resource to protect."

### Reading the diagram

The finished system. Run Diwali morning through it from left to right for three messages: a login code, a delivery update and a festive offer. Each should meet a different fate, and for each you should be able to name the box that decided it.

### What an interviewer will push on

*"Your SMS provider starts returning 429 during peak. Walk me through it."* Reduce the send rate adaptively and retry with backoff, keep the reserved rate for critical messages, pause bulk, fail over critical traffic if needed and drop anything past its expiry. Not retrying permanent errors is the detail to add.

> **New words**
> - **Throttling:** a provider deliberately limiting how fast it accepts requests from you.
> - **Deliverability:** the likelihood that messages actually reach recipients and are not filtered or blocked.
> - **SPF / DKIM / DMARC:** email authentication standards that let receiving servers verify a sender.

### Check yourself

**1. A provider returns 429 to 30% of calls. Should the workers add more capacity to get through the backlog?**
No. More workers increase the request rate and the throttling. Reduce the rate and let lower-priority messages wait.

**2. Why send marketing email and password reset email from different subdomains?**
Reputation is tracked per sending identity. Spam complaints about marketing would otherwise push password resets into spam folders.

**3. Which single operational control would you want first when a bug starts sending wrong messages to users?**
A switch that pauses a template or campaign immediately.
