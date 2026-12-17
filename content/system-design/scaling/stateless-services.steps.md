## 1
### The support ticket that makes no sense

You added two more servers last week, and since then support has been collecting messages like these:

- *"I added three things to my cart and now it's empty."*
- *"It keeps logging me out. Then I refresh and I'm logged in again."*
- *"I can't reproduce it. It works about one time in three."*

That last one is the clue. **One time in three**, and you have three servers.

### Follow Alice

1. Alice logs in. The load balancer sends that request to **app-1**. app-1 checks her password and writes down, in its own memory: *session `x7k2` is Alice.* It gives her browser a cookie containing `x7k2`.
2. She opens her cart. Round robin sends this to **app-2**. Her browser presents `x7k2`. app-2 looks in *its* memory. It has never seen `x7k2`. **"Please log in."**
3. Confused, she presses refresh. This one goes to **app-3**. Never heard of her.
4. She presses refresh again. This one goes to **app-1**. *"Welcome back, Alice!"*

From her side the site is haunted. From each server's side, everything is working perfectly.

### The code that does it

It is completely ordinary code, which is why it is so easy to ship:

```python
sessions = {}

def login(user):
    sid = secrets.token_urlsafe()
    sessions[sid] = user.id
    return sid

def current_user(sid):
    return sessions.get(sid)   # None on other servers
```

`sessions` is a dictionary. A dictionary lives in the memory of **one running process on one machine**. app-2 has a variable with the same name and completely different contents.

### Why it never appeared before

For two years there was one server, so "the memory of this process" and "the memory of the system" were the same thing. The bug was always there. **Adding the second server is what revealed it.** It also did not appear on your laptop, where there is one server, and probably not in staging, for the same reason.

### State, the word this lesson is about

**State** is anything the program remembers from one request to use in a later one. Who is logged in is state. What is in the cart is state. The result of `2 + 2` is not.

The whole lesson is one question: **where should state live, so that it does not matter which server answers?**

### Reading the diagram

Alice on the left, a load balancer doing round robin, three app servers on the right. Only one of them knows who she is. At the top, **logouts** is 1,400 and **deploy** says no, meaning you cannot safely restart a server right now, because restarting one logs out everybody whose session is inside it.

> **New words**
> - **State:** information remembered between requests.
> - **Session:** the server's record of a logged-in user.
> - **Session id:** the random value in the user's cookie that points at that record.
> - **In memory:** held in a running program's RAM. It is gone when the program stops.

### Check yourself

**1. A bug appears only in production, on roughly half of requests, and production has two servers. What do you suspect first?**
Something is being kept in one server's memory or on its disk, so it exists for the requests that land there and not for the others.

**2. Would restarting all three servers fix Alice's problem?**
No. It would log everybody out at once, and the same thing would start again with their next login.

## 2
### Sessions are the one you notice

Sessions get found quickly because users complain. The more dangerous kinds of state are the ones that fail quietly. This step is a tour of the hiding places, and it is worth being able to list them, because "how would you make this service stateless?" is a real interview question.

### 1. Files on the local disk

```python
def upload_avatar(user, image):
    path = f"/var/app/avatars/{user.id}.jpg"
    save(image, path)
```

The photo is now on app-2's disk. The next time the profile page is served by app-1, the image is missing. Worse, the day app-2 is replaced by a new machine, **the file is gone for ever.**

### 2. A cache inside the process

```python
@functools.lru_cache
def price_of(product_id):
    return db.price(product_id)
```

You change a price. app-1 restarted an hour ago and shows the new one. app-3 has been up for a week and shows the old one. **The price of the product now depends on which server you hit.** An in-process cache is fine for things that may be a little different for a little while, and it needs an expiry. It is not fine for anything that must agree.

### 3. Work that assumes it is alone

```python
@scheduler.every_day_at("09:00")
def send_reminders():
    for booking in todays_bookings():
        email(booking.user)
```

On one server, every customer got one reminder. On three servers, **all three wake up at 09:00 and every customer gets three emails.** Nothing errored.

### 4. Counters and limits

```python
failed_logins[ip] += 1
if failed_logins[ip] > 5:
    block(ip)
```

This was supposed to stop someone guessing passwords after 5 tries. With three servers, each keeps its own count, so the attacker gets **15 tries**. With thirty servers, 150. A security control got weaker every time you scaled.

### 5. Connections

A user's WebSocket is open to app-2. A message for that user arrives at app-1. app-1 has no way to deliver it, because **the open connection is state, and it lives on app-2.** This one cannot be moved out, so it is handled differently: you keep a shared record of who is connected where, or broadcast through something all servers subscribe to.

### The test

For any line of code, ask: **"If the next request from this user went to a machine that was created one second ago, would this still work?"**

If yes, it is stateless. If no, you have found state.

An even more vivid version, which is the one operations people use: *"If I pulled the power cable out of this server right now, what would we lose?"* The right answer is "the requests it was in the middle of, and nothing else."

### "Stateless" does not mean "no data"

This trips people up. A stateless service reads and writes data all day long. It just keeps that data **somewhere else**, in a database, a shared cache or object storage. The claim is only that the server itself is disposable.

### Reading the diagram

This is a look inside app-1, at the things it is holding that nobody else has. Go through them and, for each, imagine app-1 being deleted. That is the list of work to do.

### What an interviewer will push on

*"You're asked to move a ten-year-old app onto Kubernetes, where pods are restarted whenever it likes. What do you check first?"* Walk the list above: sessions, local files, in-process caches, scheduled jobs, in-memory counters, long-lived connections. Naming the scheduled jobs tends to impress, because it is the one people discover in production.

> **New words**
> - **Process:** one running instance of a program, with its own memory.
> - **Object storage:** a shared service for storing files, such as Amazon S3.
> - **Cron / scheduled job:** code that runs at set times and not in response to a request.
> - **Pod:** Kubernetes' word for a running copy of your app.

### Check yourself

**1. After scaling from 1 to 4 servers, customers receive four copies of the weekly newsletter. What is the hidden state?**
The assumption that there is one scheduler. Each copy of the app runs the job. Move it to a single scheduler or guard it with a shared lock.

**2. A rate limiter allows 100 requests a minute per user, kept in memory. You run 10 servers. What is the real limit?**
Up to about 1,000 a minute, because each server counts separately. The count needs to be shared.

## 3
### The tempting fix

Alice's problem is that her requests go to different servers. So the obvious idea: **make her requests always go to the same server.**

Load balancers support this directly. On her first request, the balancer picks app-1 and sets a cookie of its own, `server=app-1`. On every later request it reads the cookie and sends her there. It is called **sticky sessions**, or session affinity.

It takes ten minutes to turn on, and the support tickets stop the same afternoon. It is important to understand why it is still the wrong answer.

### Now live with it for a month

**Tuesday: a deploy.** You restart app-1 to ship a new version. Everyone stuck to app-1, a third of your logged-in users, has their session in the memory that just got wiped. **They are all logged out**, in the middle of the day. You start deploying at night. Then you start deploying less.

**Friday: a traffic spike.** The autoscaler adds app-4 and app-5 to help. But every existing user already has a cookie pointing at app-1, 2 or 3. **The new servers sit idle while the old ones drown.** Only brand new visitors reach them.

**Sunday: a crash.** app-2 dies. The balancer moves its users elsewhere, correctly. Their sessions died with it. Carts emptied.

**All month: uneven load.** One office of 400 people all arrived in the same minute and got stuck to app-3, and they use the app eight hours a day. app-3 runs at 90% while app-1 is at 40%, and the balancer is not allowed to fix it.

### Look at what those four have in common

Every one of them is a moment when you want to **move a user to a different server**: to deploy, to add capacity, to survive a failure, to even out load. Those are the four reasons you wanted several servers in the first place. **Sticky sessions gives you several servers and takes away most of the benefit of having them.**

The underlying state never went anywhere. It is still in one machine's memory. We just arranged for nobody to notice, until that machine changes.

### When stickiness is legitimate

It is not always wrong, and saying so is part of a good answer. The distinction is whether it is needed for **correctness** or used for **speed**.

- **For speed: fine.** Sending the same user to the same server because that server has their data cached locally. If they land elsewhere, it is a bit slower and still right.
- **For correctness: a problem.** Sending them to the same server because nobody else can serve them at all. If they land elsewhere, it is broken.

A good test: *"If I turned stickiness off for an hour, would anything be wrong, or just slower?"*

There is also a practical middle case: you inherit an app that keeps sessions in memory, and it is falling over today. Turning on stickiness this afternoon to stop the bleeding, while you do the real fix over the next month, is a perfectly reasonable decision. Call it what it is.

### Reading the diagram

The arrow from the load balancer now always goes to app-1 for Alice. At the top, logouts have dropped from 1,400 to 80. They have not reached zero: those 80 are restarts and crashes. And **deploy** still says no.

### What an interviewer will push on

*"Why not just use sticky sessions?"* Give one concrete scenario rather than an adjective: "Because when I deploy, I restart servers, and every user pinned to a restarted server loses their session. It couples user sessions to the lifetime of a machine." Then offer the alternative.

> **New words**
> - **Sticky sessions (session affinity):** a load balancer setting that sends all of a user's requests to the same server.
> - **Pinned:** fixed to one particular server.

### Check yourself

**1. With sticky sessions on, you double the number of servers during a spike and response times do not improve. Why?**
Existing users remain pinned to the old servers. Only new sessions reach the new ones.

**2. Is it wrong to route a user to the same server so that a local cache hits more often?**
No. That is stickiness for speed. If they land on another server they still get a correct answer, just a slower one.

## 4
### The real fix, in one sentence

If the problem is that the session is inside one server, **take it out of the server.**

### Option A: a shared session store

Put sessions in a store that every app server can reach. Redis is the usual choice, because it is fast and supports expiry. Compare with the broken version from step 1. It is nearly the same code:

```python
def login(user):
    sid = secrets.token_urlsafe()
    redis.set(f"session:{sid}", user.id, ex=86400)
    return sid

def current_user(sid):
    return redis.get(f"session:{sid}")
```

The dictionary became Redis, and `ex=86400` says forget it after a day. Now replay Alice's evening:

1. She logs in via **app-1**, which writes `session:x7k2 → alice` into Redis.
2. She opens her cart via **app-2**. app-2 asks Redis who `x7k2` is. *Alice.*
3. You deploy and restart all three servers. Redis is untouched. **She does not notice.**

The price is one lookup per request, about a millisecond, and one new component that must be highly available, since if Redis is down nobody is logged in.

### Option B: put the answer in the cookie

There is a cleverer idea. Why look anything up at all? Give Alice a cookie that says:

```
user=alice; expires=18:30
```

The obvious objection: she will edit it to say `user=admin`. So the server **signs** it. It computes a code from the contents plus a secret key only the servers know, and attaches it:

```
user=alice; expires=18:30; sig=9f2c41...
```

Any server can recompute the signature and check that it matches. If Alice changes `alice` to `admin`, the signature no longer matches and the request is refused. **No database, no Redis, no lookup.** This is what a JWT (JSON Web Token) is.

It has one real weakness, and interviewers love it. **You cannot easily take it back.** Alice's laptop is stolen and she clicks "log out all devices". But the thief's token is still correctly signed and still says it is valid until 18:30. Nothing consults anything, so nothing can say no.

The standard mitigation is to make tokens short-lived, 15 minutes or so, and pair them with a longer-lived refresh token that *is* checked against a store.

### Choosing between them

| | Shared store | Signed token |
|---|---|---|
| Lookup per request | Yes, about 1 ms | No |
| Log someone out right now | Delete one key | Hard, wait for expiry |
| If the store is down | Nobody is logged in | Existing tokens keep working |
| Size of the cookie | Tiny | Larger |
| Good default for | Most web apps | APIs, many services verifying the same user |

If you have no strong reason, **the shared store is the simpler and safer default.**

### And the other hiding places from step 2

| State | Move it to |
|---|---|
| Uploaded files | Object storage. Better still, have the browser upload there directly. |
| Cache that must agree | A shared cache such as Redis |
| Scheduled jobs | One scheduler, or a lock that only one server can take |
| Rate-limit counters | Redis, which can increment atomically |
| WebSocket connections | They stay put. Use pub/sub so any server can reach them. |

### Reading the diagram

Alice's request lands on app-2 this time, and app-2 loads her session from the session store. Uploads go to object storage. None of the three app servers is holding anything of hers. At the top, **logouts: 0** and **deploy: yes.**

### What an interviewer will push on

*"Now Redis is a single point of failure."* Agree, and answer it: run it with a replica and automatic failover, or use a managed version that does. And decide the behaviour when it is unreachable, because "every request hangs for 30 seconds waiting for Redis" is much worse than "you are asked to log in again". Put a short timeout on the call.

> **New words**
> - **Redis:** an in-memory key-value store, often used for sessions and caches.
> - **Signature:** a code computed from data plus a secret, which changes if the data is altered.
> - **JWT:** JSON Web Token. A signed token that carries claims such as the user id and an expiry time.
> - **Revoke:** make a credential stop working before it would have expired.
> - **Atomically:** as a single step that cannot be interleaved with anyone else's.

### Check yourself

**1. A security requirement says a fired employee must lose access within seconds. Shared store or long-lived signed tokens?**
Shared store. You delete their session and the next request fails. A long-lived token keeps working until it expires.

**2. Why can a user not edit their signed token to make themselves an admin?**
The signature is computed with a secret key only the servers have. Changing the contents makes the signature wrong, and the server rejects it.

## 5
### What you can do now that you could not before

The work in the last step is unglamorous. This step is why it is worth it. Once a server holds nothing, **you are allowed to destroy it at any moment**, and a surprising number of hard operational problems turn into easy ones.

### Deploys at 2 pm on a weekday

Before: a deploy logs people out, so it happens at midnight, with someone nervous watching. Now:

1. Start a new server on the new version.
2. When it is healthy, start sending it traffic.
3. Drain an old server and delete it.
4. Repeat until all are new.

No user notices. If the new version is bad, you run the same procedure backwards. Teams that can do this deploy many times a day, and **small frequent deploys are far safer than large rare ones.**

### Autoscaling that works

A new server is useful one second after it passes its health check, because it needs nothing that the others have built up. A server can be removed without asking who was using it.

### Failures that are boring

app-2's hardware dies at 3 am. The load balancer stops using it, a replacement is created automatically, and you read about it in the morning. **Nobody is paged, because nothing was lost.**

### Cheaper machines

Cloud providers sell spare capacity at discounts of often 60 to 90%, on the condition that they may take the machine back with about two minutes' or less warning. For a stateful server that is unthinkable. For a stateless one it is a routine event.

### The phrase you will hear

Operations people say *"cattle, not pets"*. A pet server has a name, and when it is ill you nurse it back to health. Cattle servers have numbers, and when one is ill you replace it. The diagram uses this phrase. Statelessness is what makes a server cattle.

### But be clear about what did not happen

**The state did not disappear.** It is all still there: every session, every file, every order. We moved it out of thirty app servers and concentrated it in three systems: the database, the session store and object storage.

That is the actual trade, and it is a good one for a specific reason. **It is much easier to do the hard work of protecting data three times than thirty times.** Those three systems get replication, backups, careful upgrades and alerts. The app servers get none of that, because they do not need it.

It also tells you where your next problems will be. When you scale the app tier from 6 to 60, all 60 are now leaning on the same database and the same Redis. **Those shared systems become the bottleneck**, and most of the rest of this course is about scaling them: replication, sharding, caching.

### A checklist you can reuse

A service is properly stateless when all of these are true:

- [ ] Any request can go to any instance
- [ ] Killing an instance loses only the requests in flight
- [ ] A brand new instance can serve traffic without copying anything from another
- [ ] Nothing important is written to local disk
- [ ] Scheduled work runs once however many instances there are
- [ ] Logs are shipped off the machine, since the machine may not exist tomorrow

The last one is easy to forget, and you will want those logs precisely when the server has crashed.

### Reading the diagram

A pool of interchangeable app servers, six of them now, in front of the three places where state actually lives. Try the test on each box: could I delete this right now? For every server in the pool, yes. For the three on the right, very much no.

### What an interviewer will push on

*"Is there anything you would deliberately keep stateful?"* A good answer has an example and a reason: a game server holding a live match in memory, because consulting a database on every frame would be far too slow, or a WebSocket gateway, because connections are inherently tied to a machine. Then say what you do about it: keep the stateful part small and separate, checkpoint what matters, and plan how clients reconnect.

> **New words**
> - **Spot instance:** a discounted cloud machine that the provider may reclaim at short notice.
> - **Rolling deploy:** replacing servers a few at a time so that the service stays up.
> - **Cattle, not pets:** treating servers as interchangeable and replaceable, not as individuals to be maintained.

### Check yourself

**1. A team wants to move its app servers to spot instances to save money. What is the one question to ask first?**
"What do we lose if one of these disappears with two minutes' notice?" If the answer is only in-flight requests, go ahead.

**2. You made the app tier stateless and scaled it from 5 to 50 servers. What is likely to break next?**
The shared systems behind it, usually the database: its CPU or its connection limit.

**3. In one sentence, what did we actually do with the state?**
We moved it out of many disposable machines into a few systems that are built to hold it safely.
