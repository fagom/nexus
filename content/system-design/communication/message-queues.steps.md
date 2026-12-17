## 1
### The upload that takes four minutes

You run a site where teachers upload recorded lessons. A phone video is not something a browser can play well, so every upload must be **transcoded**: converted into a standard format at a few different qualities. For a 20-minute lesson that takes about **4 minutes of CPU.**

The first implementation does it where the upload arrives:

```python
@app.post("/videos")
def create(video_id: str):
    for quality in ("360p", "720p", "1080p"):
        transcode(video_id, quality)   # minutes
    return {"status": "done"}
```

It reads naturally, and it works when you test it with a 5-second clip.

### Meera uploads a real lesson

1. She presses Upload. Her browser sends the request and waits.
2. **60 seconds later**, the load balancer, which has a 60-second timeout, gives up and returns her a `504 Gateway Timeout`.
3. Your server does not know that. **It keeps transcoding for another three minutes**, for a response nobody will receive.
4. Meera sees an error, so she presses Upload again. **There are now two transcodes of the same video running.**
5. That fails too. She tries once more. Three.

One person has tied up three workers for four minutes each, and has been told three times that it did not work.

### Now it is Sunday evening

Teachers prepare the week's lessons on Sunday. Between 7 and 8 pm, **600 videos arrive.**

Do the sum. Your API has 40 worker threads. Each upload occupies one for 4 minutes, so the most you can finish is 10 a minute.

| Time | What is happening |
|---|---|
| 7:00 | Uploads begin |
| 7:04 | All 40 threads are transcoding |
| 7:05 | New requests queue. **Students trying to log in get nothing**, because there is no thread to serve them |
| 7:06 | Health checks time out. The load balancer marks the servers unhealthy |
| 7:07 | The site is down |

Look at the 7:05 row. Logging in has nothing to do with video. **A slow job shared resources with fast requests, and took them down with it.**

### Name the three problems

It is worth separating them, because a queue solves all three, for different reasons:

1. **The caller waits for work they do not need to wait for.** Meera does not need the 1080p file in order to see "your video was received".
2. **Capacity must match the peak.** To survive 600 an hour synchronously, you would buy machines for Sunday at 7 pm and leave them idle the rest of the week.
3. **The work is tied to the request.** If the server is restarted for a deploy at minute three, the job is simply gone. Nothing remembers that it needed doing.

### "Run it in a background thread"

This is the natural first fix, so see how far it gets:

```python
threading.Thread(target=transcode_all,
                 args=(video_id,)).start()
return {"status": "processing"}
```

Problem 1 is solved. Problem 2 is worse, since nothing limits how many transcodes start at once. And problem 3 is untouched: **the list of work to do is in one process's memory**, and a deploy erases it. Teachers' videos would sit at "processing" for ever.

What we need is a place to write down "this needs doing", **that survives the process and that other machines can read.** That is a queue.

### Reading the diagram

The upload API is marked "waits for transcode". The workers and the output bucket are drawn, and nothing sensible connects the API to them yet.

### What an interviewer will push on

*"How do you decide whether something should be asynchronous?"* Ask whether the user needs the result in order to continue. Checking a password: yes, synchronous. Sending a receipt email, resizing an image, updating a search index: no. Anything slow, spiky or dependent on a flaky third party is a candidate.

> **New words**
> - **Transcode:** convert a video or audio file to a different format or quality.
> - **Timeout:** the longest a component will wait for a response before giving up.
> - **Worker thread:** one of a limited number of units a server uses to handle requests concurrently.
> - **504:** the HTTP status a proxy returns when the server behind it took too long.

### Check yourself

**1. A request handler takes 2 minutes and the load balancer's timeout is 60 seconds. What does the user see, and what does the server do?**
The user sees an error after 60 seconds. The server usually carries on working for another minute, and the user probably retries, doubling the work.

**2. Why is a background thread in the web process not a sufficient fix?**
The pending work lives in that process's memory. A crash or deploy loses it, and nothing limits how much runs at once.

## 2
### A restaurant already solved this

At a busy restaurant, the waiter does not take your order, walk into the kitchen and stand there until your food is cooked. They write a ticket, **clip it to the rail**, and go to the next table. Cooks take tickets off the rail as they become free.

Every useful property of a message queue is in that picture. Waiters and cooks work at different speeds. A rush makes the rail longer and nothing else. If a cook goes home sick, the tickets are still on the rail.

### The same thing in software

Three parts:

- A **producer** puts messages in. Here, the upload API.
- A **queue** holds them, on disk, durably. SQS, RabbitMQ or a table in Postgres.
- **Consumers** take them out and do the work. Here, a pool of workers.

### The code, on both sides

The API shrinks to this:

```python
@app.post("/videos", status_code=202)
def create(video_id: str):
    db.mark(video_id, "queued")
    queue.send({"video_id": video_id})
    return {"status": "queued"}
```

And a separate program, on separate machines, does the work:

```python
while True:
    msg = queue.receive(wait=20)
    if msg is None:
        continue
    transcode_all(msg["video_id"])
    db.mark(msg["video_id"], "ready")
    queue.ack(msg)
```

Notice two things. The message contains **the id of the video, not the video.** Messages should be small pointers to the data. And the status code is **202 Accepted**, which means precisely "I have taken responsibility for this and have not done it yet".

### Meera's Sunday, again

1. She presses Upload.
2. **80 ms later** she sees: *"Got it. We're preparing your video."*
3. Her message sits in the queue behind 340 others.
4. A worker picks it up at 7:52 and finishes at 7:56.
5. Her page, which polls the status, changes to **"Ready"**. Or she gets an email.

### The same 600 uploads

Give it 20 worker machines, each doing one video at a time: 5 finished per minute.

| Time | Queue length | API response time | Login page |
|---|---|---|---|
| 7:00 | 0 | 80 ms | Fine |
| 7:30 | ~150 | 80 ms | Fine |
| 8:00 | ~300 | 80 ms | Fine |
| 9:00 | ~0 | 80 ms | Fine |

**The spike turned into a longer queue**, and the queue drained over the next hour. Some teachers waited an hour for their video. Nobody got an error and nobody failed to log in. That is the trade: **we exchanged failures for delay.**

### What this gave us

- **Fast responses**, independent of how long the work takes.
- **Spike absorption.** Capacity can be sized nearer the average than the peak.
- **Isolation.** Transcoding runs on different machines, so it cannot take down logins.
- **Durability.** Deploy the workers in the middle of the rush and the messages are still there.
- **Independent scaling.** More uploads? Add workers. More page views? Add API servers.

### What it introduced

Be equally clear about the bill:

- **The result is not ready when you reply.** The UI needs a "processing" state, and a way to learn that it finished.
- **A new component to run**, monitor and alert on.
- **The work can happen twice**, or in a different order from how it arrived. The next step is about the first of those.
- **A subtle dual write.** In the producer code above, what if `db.mark` succeeds and `queue.send` fails? The video says "queued" and nothing will ever process it. A sweeper that re-enqueues old "queued" rows is the simple fix, and the outbox pattern, later in the course, is the thorough one.

### You may not need new infrastructure

For modest volume, a table in the database you already have makes a perfectly good queue:

```sql
SELECT id FROM jobs
WHERE status = 'queued'
ORDER BY created_at
LIMIT 1
FOR UPDATE SKIP LOCKED;
```

`SKIP LOCKED` means two workers asking at once get two different jobs. It has a nice bonus: the job can be inserted **in the same transaction** as the data it refers to, which removes the dual write problem entirely.

### Reading the diagram

Left to right: the API, now labelled "returns 202", an arrow "enqueue id" into the queue, the workers taking messages out with "receive / ack" and the output bucket at the end. Notice that there is no arrow from the API to the workers. They do not know about each other.

### What an interviewer will push on

*"How does the user find out their video is ready?"* Have an answer: a status field they poll, a server-sent event or WebSocket if the page is open and a notification or email if it is not. Leaving this out is a common gap.

> **New words**
> - **Message queue:** a durable buffer that holds messages until a consumer processes them.
> - **Producer / consumer:** the program that adds messages / the program that takes and handles them.
> - **202 Accepted:** an HTTP status meaning the request was accepted for processing that has not completed.
> - **Backlog:** the messages waiting in a queue.

### Check yourself

**1. Arrivals double for one hour and the worker count stays the same. What do users of the API notice?**
Their requests are as fast as before. Their results take longer to be ready, because the backlog grows.

**2. Why put `video_id` in the message and not the video file?**
Queues are built for small messages. The file belongs in object storage, and the message points to it.

## 3
### The most important question about any queue

A worker takes Meera's message and starts transcoding. **Two minutes in, its machine loses power.** What happens to her video?

It depends entirely on **when the message was removed from the queue**, and there are only two choices.

### Choice 1: remove it when it is handed out

```
queue → worker:  here's message 7   (deleted from queue)
worker:          transcoding...
worker:          💥
```

The message is gone from the queue and the work is not done. **Nobody will ever try again.** Her video says "processing" until the end of time. This is called **at-most-once** delivery.

### Choice 2: remove it when the worker says it is finished

```
queue → worker 1:  here's message 7   (hidden, not deleted)
worker 1:          transcoding...
worker 1:          💥   (no acknowledgement)
                   ... timeout passes ...
queue → worker 2:  here's message 7   (again)
worker 2:          transcoding... done
worker 2 → queue:  ack 7              (now deleted)
```

While worker 1 has it, the message is **invisible** to other workers, for a period called the **visibility timeout.** The worker's final "I finished" is the **acknowledgement**, or ack. If no ack arrives before the timeout, the queue assumes the worker died and **hands the message to someone else.**

Meera's video gets made. This is **at-least-once** delivery, and it is what you almost always want.

### Now read the words "at least"

Look for the case where the work was done **and** the message comes back:

1. Worker 1 transcodes the video. It succeeds.
2. It writes the files and marks the video ready.
3. **It crashes one millisecond before sending the ack.**
4. The visibility timeout passes. The queue hands message 7 to worker 2.
5. **Worker 2 does the whole job again.**

No bug, no misconfiguration. The queue cannot tell "died before finishing" from "finished and died before telling me". Both are silence. So with at-least-once delivery, **your handler will sometimes run twice for the same message**, and you must design for that.

A second way to get there, with no crash at all: the visibility timeout is 5 minutes and this particular video takes 7. At minute 5 the queue hands it to another worker **while the first is still going.** Set the timeout above your slowest job, or have long jobs extend it as they work.

### Make running twice harmless

The property is called **idempotency**: doing it twice has the same effect as doing it once. Some work has it naturally and some has to be given it.

| Job | Run twice | Fix |
|---|---|---|
| Write `videos/88/720p.mp4` | Same file overwritten. **Already fine** | Use a deterministic output name |
| `UPDATE videos SET status = 'ready'` | Same value. **Already fine** | Nothing |
| `UPDATE teachers SET videos = videos + 1` | **Counted twice** | Record which message ids were applied |
| Send "your video is ready" email | **Two emails** | Record that it was sent, keyed by video |
| Charge a card | **Charged twice** | Pass an idempotency key to the payment provider |

The general-purpose technique is a table of processed message ids, written **in the same transaction as the effect**:

```python
def handle(msg):
    with db.transaction() as tx:
        first = tx.execute(
            "INSERT INTO processed (id) VALUES (%s) "
            "ON CONFLICT DO NOTHING", (msg.id,))
        if first.rowcount == 0:
            return               # seen it before
        tx.execute(
            "UPDATE teachers SET videos = videos + 1 "
            "WHERE id = %s", (msg.teacher_id,))
```

If it runs twice, the second insert does nothing and the handler returns. If it crashes halfway, the transaction rolls back, including the insert, so the retry does the work.

### "What about exactly-once?"

You will see products advertise it. It is real within limited boundaries, and across "my queue, my code and the email provider" it cannot be delivered by the queue alone. The sentence to remember:

> **At-least-once delivery plus an idempotent consumer gives you exactly-once effects.**

That is how it is actually done, and saying it that way in an interview is exactly right.

### Ordering, briefly

Once there are several workers and redeliveries, messages do not necessarily finish in the order they were sent. "Publish video" may be handled before "rename video". If order matters for some entity, you need a queue that orders by key, such as SQS FIFO message groups, or a handler that checks a version number and ignores stale messages.

### Reading the diagram

The workers are now labelled "idempotent", and the arrow from the queue says "receive / ack". Those two words are this step: it comes out, it is worked on and only then is it acknowledged.

### What an interviewer will push on

*"Customers occasionally get two 'order shipped' emails. There are no errors in the logs."* Recognise at-least-once delivery: a worker sent the email and failed to ack, or the job outlived its visibility timeout. Fix with a dedupe record keyed by order and event type, and check the timeout against p99 job duration.

> **New words**
> - **Acknowledgement (ack):** the consumer's signal that it has finished with a message and the queue may delete it.
> - **Visibility timeout:** how long a received message stays hidden from other consumers while awaiting an ack.
> - **At-most-once:** a message is processed once or not at all.
> - **At-least-once:** a message is processed one or more times.
> - **Idempotent:** safe to repeat without additional effect.

### Check yourself

**1. A worker acks the message first and then does the work. What failure have you introduced?**
If it crashes after the ack, the work is never done and never retried. You have made it at-most-once.

**2. A job takes up to 10 minutes and the visibility timeout is 2 minutes. What will you observe?**
The same job running on several workers at once, because the queue redelivers it while the first is still working.

## 4
### The message that cannot succeed

Retries are wonderful when the failure is temporary: a worker died, a network call timed out. Now consider a failure that is **permanent.**

A teacher uploads `lesson.mp4`. It is actually a spreadsheet someone renamed. Follow it through the system we built.

1. Worker 3 receives it, tries to transcode it and **crashes on the decode.** No ack.
2. The visibility timeout passes. The queue redelivers it.
3. Worker 8 receives it. **Crash.** No ack.
4. The queue redelivers it.
5. Worker 1. **Crash.**

**This never ends.** Every few minutes, for ever, this message takes out a worker. It is called a **poison message.**

### It gets worse in quantity

One poison message wastes some capacity. Now suppose a new release of the mobile app uploads in a format your workers choke on, and **2,000 such messages arrive.** Your entire worker pool spends all its time failing on them, retrying them and failing again. The good videos, queued behind them, stop being processed.

The API is up, the queue is up, the workers are running and busy. **And nothing is getting done.**

### The fix: count, and set aside

Queues track how many times each message has been delivered. So set a limit, and give messages that exceed it somewhere to go: a second queue called a **dead-letter queue**, or DLQ.

```
main queue ──▶ worker ──✗  attempt 1
           ──▶ worker ──✗  attempt 2
           ──▶ worker ──✗  attempt 3
           ──▶ worker ──✗  attempt 4
           ──▶ worker ──✗  attempt 5
           ──▶ dead-letter queue    (stop trying, keep it)
```

After five failures the message is moved aside. **The main queue flows again**, and the message is not lost: it is sitting somewhere a person can look at it.

In most systems this is configuration and no code. In SQS, it is a redrive policy with `maxReceiveCount: 5`.

### Not all failures deserve the same treatment

A good handler distinguishes them, because retrying a hopeless job five times is still waste:

```python
try:
    transcode_all(video_id)
except NotAVideo as e:
    db.mark(video_id, "failed", reason=str(e))
    queue.ack(msg)            # permanent: don't retry
except StorageTimeout:
    queue.nack(msg, delay=backoff(msg.attempts))
```

| Failure | Example | Response |
|---|---|---|
| **Permanent**, known | Not a video file | Mark it failed, tell the user, ack. No retries |
| **Temporary** | Storage returned 503 | Retry, with increasing delay |
| **Unknown** | An exception nobody predicted | Retry a few times, then dead-letter |

### Wait longer between attempts

If storage is down for two minutes and you retry instantly, you will use all five attempts in three seconds and dead-letter a perfectly good video. So back off: 10 seconds, 1 minute, 5 minutes, 30 minutes. And add a little randomness, so that 2,000 messages that failed together do not all retry in the same second.

### A dead-letter queue nobody reads is a bin

This is the part teams get wrong. Setting up a DLQ feels like the job is finished. Three things make it useful:

1. **Alert when it is not empty**, or when it grows quickly. Otherwise you learn about it from an angry teacher in three weeks.
2. **Keep enough context** to diagnose: the message, the error, the attempt count, the time.
3. **Have a way to replay.** Once you have fixed the bug, you want to move those 2,000 messages back to the main queue with one command. That only works safely because the handler is idempotent.

### And tell the person

Do not forget Meera's side of this. A dead-lettered video must not sit at "processing" in her dashboard. Mark it failed and show her something she can act on: *"We couldn't read this file. Is it an MP4 or MOV video?"*

### Reading the diagram

A new box hangs off the queue: the dead-letter queue, on an arrow labelled "after 5 failures". The main path is unchanged. This is a side exit, and its job is to keep the main path clear.

### What an interviewer will push on

*"Your DLQ has 50,000 messages in it this morning. What do you do?"* Look before touching anything: sample messages, group them by error and find when it started and what changed. Fix or roll back the cause. Test the fix on a handful, then replay at a controlled rate so that the replay itself does not overload the workers or a downstream service.

> **New words**
> - **Poison message:** a message that causes its consumer to fail every time it is processed.
> - **Dead-letter queue (DLQ):** a separate queue for messages that have exceeded their retry limit.
> - **Exponential backoff:** waiting progressively longer between retries.
> - **Jitter:** randomness added to retry delays so that clients do not retry in lockstep.
> - **Nack:** telling the queue that processing failed and the message should be redelivered.

### Check yourself

**1. A downstream API is down for 10 minutes. Your queue retries failed messages immediately, 5 times. What happens?**
Every message burns its five attempts within seconds and lands in the DLQ, although nothing is wrong with any of them. Retries need backoff.

**2. Should "the uploaded file is not a video" be retried?**
No. It will fail identically every time. Mark it failed, tell the user and ack the message.

## 5
### How many workers?

The system works. The last question is operational, and it comes up in every interview that has a queue in it: **how do you know whether it is keeping up, and how big should the worker pool be?**

### The metric that misleads

The default instinct is to autoscale on CPU. Consider two days.

- **Tuesday:** 20 workers, all at 95% CPU, queue empty within seconds of each message arriving. Everything is fine. *CPU says: scale up.*
- **Wednesday:** the workers are all blocked waiting on a slow storage service. **5% CPU.** The queue has 40,000 messages and teachers have waited six hours. *CPU says: scale down.*

CPU gave the wrong advice both times, because **it measures the workers and the question is about the work.**

### The metric that does not

Watch **the age of the oldest message in the queue.** It answers directly the thing a user experiences: *how long is someone waiting right now?*

| Oldest message is | Meaning |
|---|---|
| 5 seconds | Keeping up |
| 10 minutes and steady | Behind, and holding |
| 10 minutes and **rising by a minute every minute** | **Not keeping up at all** |
| 3 hours | Incident |

Queue length is useful too, but it needs interpreting: 10,000 messages is nothing if each takes 5 ms and a disaster if each takes 4 minutes. **Age already includes that.** Set the alert and the promise in the same units: "95% of videos ready within 15 minutes".

### Sizing the pool, with one formula

There is a result called **Little's Law**, and for this purpose it says something you could work out yourself:

> **workers needed = arrivals per second × seconds per job**

If 2 jobs arrive every second and each takes 3 seconds, then at any moment 6 jobs are in progress, so you need 6 workers. That is all it says.

Do it for Sunday evening:

- 600 videos an hour = **10 a minute**
- Each takes **4 minutes**
- Workers to keep up in real time: 10 × 4 = **40**

And for a quiet weekday at 60 videos an hour: 1 × 4 = **4 workers.**

So you have a decision, and it is a business one:

| Option | Workers on Sunday | Longest wait | Cost |
|---|---|---|---|
| Match the peak | 40, plus headroom | A few minutes | High |
| Size in between | 20 | About an hour | Half |
| Fixed small pool | 8 | **Several hours** | Low |
| Autoscale on message age | 4 → 45 → 4 | ~10 minutes while it scales | Pay for what you use |

Keep real utilisation around 70%. At 100%, any blip creates a backlog that never drains, because there is no spare capacity to drain it with.

### Catching up takes its own calculation

After a 1-hour outage of the workers at 10 jobs a minute, there are 600 messages waiting, **and new ones are still arriving at 10 a minute.** With capacity for 15 a minute, you gain only 5 a minute on the backlog, so it takes **two hours** to clear. The drain rate is capacity *minus* arrivals. People routinely underestimate recovery time because they forget the minus.

### A queue is not infinite

The last question is the one that separates a senior answer: **what happens if arrivals exceed capacity for a long time?** The queue grows without limit, and "accept everything" becomes "accept things we will process next Thursday". Decide in advance:

- **Cap it.** Beyond a threshold, reject new work with a 429 and an honest message.
- **Expire work that has lost its value.** A "your courier is 5 minutes away" notification is worthless after an hour. Drop it.
- **Separate priorities.** A teacher's lesson for tomorrow morning should not wait behind a bulk re-encode of last year's archive. Use two queues.
- **Mind what is downstream.** 200 workers that each open a database connection can take down the database. Sometimes the right number of workers is set by what they call.

### The whole design in thirty seconds

> "The upload API writes the file to object storage, enqueues the video id and returns 202. Workers consume with at-least-once delivery and are idempotent through deterministic output keys. Failures retry with backoff and go to a DLQ after five attempts, with an alert. I'd autoscale workers on the age of the oldest message. At 10 uploads a minute and 4 minutes each, that's about 40 workers at peak. Bulk re-encodes go on a separate low-priority queue."

### Reading the diagram

The finished system, with every box from the lesson. Test yourself on each: what happens if the API crashes, if a worker crashes, if a file is corrupt, if 10,000 files arrive at once? You should have an answer for all four.

### What an interviewer will push on

*"Jobs arrive at 100 a second and take 200 ms each. You have 15 workers. What happens?"* Do it aloud: 100 × 0.2 means 20 workers are needed to keep up. With 15, capacity is 75 a second, so the backlog grows by 25 a second: 90,000 messages after an hour. Then say what you would change.

> **New words**
> - **Little's Law:** the average number of items in a system equals the arrival rate multiplied by the average time each spends in it.
> - **Utilisation:** the share of available capacity in use.
> - **Priority lane:** a separate queue for work that must not wait behind less urgent work.

### Check yourself

**1. 5 jobs arrive per second and each takes 8 seconds. How many workers to keep up, and how many would you run?**
40 to keep up. Around 55 to 60 to run at about 70% utilisation.

**2. You have a backlog of 12,000 jobs, capacity of 120 a minute and arrivals of 100 a minute. How long to clear?**
The net drain is 20 a minute, so 600 minutes: ten hours.

**3. Why alert on the age of the oldest message and not on worker CPU?**
Age measures how long users are waiting. Workers can be idle while the queue grows, or saturated while everything is on time.
