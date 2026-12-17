## 1
### Why this is the first lesson

Almost every system design question eventually becomes "a request comes in, what happens to it?" If you can narrate that journey confidently, you have a skeleton to hang everything else on. Caches, load balancers, CDNs and databases are all answers to "this part of the journey is too slow, or too fragile".

So we will follow one request, very slowly, and time every part of it.

### The situation

You work on an online shop. Support keeps forwarding the same complaint: *"the site feels slow."* A colleague says the database needs tuning. Another says you need bigger servers. A third wants to rewrite the backend in Go.

All three are guessing. Suppose a page takes 200 milliseconds, and the database accounts for 20 of them. You could make the database **infinitely fast** and the page would still take 180. You would have spent a month and nobody would notice.

That is the lesson in one sentence: **find out where the time goes before you try to save any of it.**

### What a millisecond feels like

It helps to have a feel for the units, because everything from here on is measured in them.

| Time | What it feels like to a person |
|---|---|
| Under 100 ms | Instant. It feels like the page reacted to you. |
| 100 ms to 1 s | A noticeable beat, but your train of thought survives. |
| 1 to 3 s | "This is slow." |
| Over 10 s | They have opened another tab. |

And for scale: a blink of an eye takes about 150 ms. Everything we are about to walk through happens in roughly one blink.

### The cast

There are only four characters in this story, and we will introduce them one at a time:

1. **You**, or more precisely your browser, on your laptop.
2. **A directory service**, which knows where `shop.example` lives.
3. **A web server**, a computer in a data centre running the shop's code.
4. **A database**, another computer, which holds the products.

### Reading the diagram

Right now there is one box, you, and every number at the top is empty. As you step forward, boxes will appear and the numbers will fill in, one part of the journey at a time. Watch the **total**. By the end you will be able to say which piece contributed what, which is the actual skill.

> **New words**
> - **Request:** a message from your browser asking a server for something.
> - **Response:** the server's answer.
> - **Server:** a computer that waits for requests and answers them. Also used for the program doing it.
> - **Data centre:** a building full of servers.
> - **ms:** millisecond, one thousandth of a second.

### Check yourself

**1. A page takes 2 seconds, of which your database queries take 100 ms. You halve the query time. How much faster is the page?**
50 ms faster, or 2.5%. Nobody will notice. The other 1.9 seconds is where the problem is.

## 2
### The problem: names are for people

You typed `shop.example`. But the internet does not deliver messages to names. It delivers them to numbers, called IP addresses, such as `203.0.113.7`.

It is the same as your phone. You tap "Mum", but the phone network has no idea who that is. Your contacts list turns "Mum" into a number, and the network routes the number. **DNS is the contacts list of the internet.**

### Follow the lookup

Your browser does not ask straight away. It checks the nearest places first, and stops at the first one that knows:

1. **The browser's own memory.** "Did I look this up in the last few minutes?"
2. **The operating system's memory.** "Did any program on this laptop?"
3. **A DNS resolver**, usually run by your internet provider or by someone like Cloudflare or Google. "Did *anyone* using me look this up recently?"
4. If even the resolver does not know, it goes and finds out, by asking a chain of servers: one that knows who is in charge of `.example`, then the one in charge of `shop.example`, which finally gives the number.

In our story, the browser and the laptop have never seen this name, and the resolver has. It answers `203.0.113.7` in **25 ms**. A lookup that has to go the whole way down the chain can take 100 ms or more.

### Why the answer comes with an expiry date

Every DNS answer says how long it may be remembered, for example "good for 300 seconds". That is its TTL, time to live.

This creates a trade-off you will meet again and again in system design:

- **A long TTL** means fewer lookups and faster visits. But if you move the shop to a new server, people keep knocking on the old door until their copy expires. With a TTL of 24 hours, that can be a day.
- **A short TTL** means changes take effect quickly, but there are more lookups.

This is why, before a planned migration, experienced teams **lower the TTL a day in advance**, make the move, and raise it again afterwards. It is a nice detail to mention in an interview.

### "Why not just put the IP address in the link?"

It would work until the day you change servers, and then every link to you in the world is broken. The name is a level of indirection: it lets you change *where* something is without changing *what it is called*. DNS can also give different answers to different people, such as a server in Singapore to someone in Jakarta and one in Frankfurt to someone in Berlin.

### Reading the diagram

A second box has appeared, the resolver. The arrow is the question going out. The **DNS** number at the top now says 25 ms, and because nothing else has happened yet, the total is 25 ms too. Notice that we have not contacted the shop at all.

### What goes wrong

If DNS fails, it does not matter that your servers are perfectly healthy: nobody can find them. Several of the largest outages in internet history were DNS problems, and they are confusing to debug because every dashboard of the service itself looks fine.

### What an interviewer will push on

*"You changed a DNS record to fail over to a backup server. How long until users reach it?"* The trap is to say "immediately". The answer is: up to the TTL, and some clients hold answers even longer than they should. That is why DNS is a poor tool for failing over in seconds, and why a load balancer in front is used for that.

> **New words**
> - **IP address:** the numeric address of a machine on a network.
> - **DNS (Domain Name System):** the system that turns names into IP addresses.
> - **Resolver:** the server your device asks, which either knows the answer or goes and finds it.
> - **TTL (time to live):** how long an answer may be reused before it must be looked up again.
> - **Failover:** switching traffic to a backup when the main one breaks.

### Check yourself

**1. You move your site to a new server at noon. Some users see the new site and some see the old one until evening. Why?**
They cached the old DNS answer at different times and each keeps it until its TTL runs out.

**2. All your servers are green on the dashboard, and no user can load the site. Name one thing to check.**
DNS. If the name does not resolve, requests never arrive, so the servers have nothing to complain about.

## 3
### The problem: the internet loses things

We have the address. It seems we should just send our request. But the network between you and that address makes no promises at all. Messages can be lost, arrive twice, or arrive in the wrong order. And anyone along the way, such as the owner of the café Wi-Fi you are on, can read them.

So before the real request, two short conversations happen. One makes the channel **reliable**. The other makes it **private**.

### Conversation one: the TCP handshake

It goes like a phone call:

1. You: *"Can you hear me?"*
2. Server: *"I can hear you. Can you hear me?"*
3. You: *"Yes."*

After this, both sides have agreed to talk and agreed how to number their messages, so that anything lost can be spotted and sent again. You cannot say anything useful until message 2 has come back, so this costs **one round trip**.

### Conversation two: the TLS handshake

This is the S in HTTPS.

1. You: *"I'd like to talk privately. Here is my half of a secret."*
2. Server: *"Here is my half. And here is my certificate, which proves I really am shop.example."*

Your browser checks that the certificate was signed by an authority it trusts. Both sides combine the two halves into a key that nobody listening can work out. From here on, everything is encrypted. With TLS 1.3, this is **one more round trip**.

### Why 70 milliseconds

The server is 35 ms away, measured there and back. That is called the round-trip time.

- TCP handshake: 1 round trip = 35 ms
- TLS handshake: 1 round trip = 35 ms
- **Total: 70 ms, and we have not asked for the page yet.**

Add the 25 ms of DNS and we are at 95 ms. Nearly half of the eventual 200 has gone on saying hello.

### Why distance matters so much

Light in an optical fibre travels about 200,000 km a second. That sounds like enough, until you do the arithmetic:

| From a user in Mumbai to a server in | Distance, roughly | Best possible round trip | Typical real round trip | Two handshakes |
|---|---|---|---|---|
| Mumbai | 30 km | under 1 ms | 5 ms | 10 ms |
| Singapore | 3,900 km | 39 ms | 60 ms | 120 ms |
| Virginia, USA | 13,000 km | 130 ms | 220 ms | 440 ms |

The "best possible" column is **physics**. No amount of money or clever code makes a round trip from Mumbai to Virginia take 50 ms. If your users are far from your servers, the only fixes are to move something closer or to make fewer trips.

### Reading the diagram

The web server has appeared, with its address under it, and the DNS box is now marked as cached: we will not pay those 25 ms again for a while. The arrow between you and the server is the handshake. The **connect** number has become 70.

### What an interviewer will push on

*"We doubled the CPU on our servers and users in Australia see no improvement. Why?"* Because their time is going on round trips, which depend on distance. The CPU was never the constraint. Saying "I would measure the round-trip time for those users first" is a strong answer.

> **New words**
> - **TCP:** the protocol that turns an unreliable network into a reliable, in-order stream of data.
> - **TLS:** the protocol that encrypts the connection and verifies who the server is. HTTPS is HTTP over TLS.
> - **Handshake:** the opening exchange of messages in which two sides agree how they will talk.
> - **Round trip:** one message there and its reply back. **RTT** is the time it takes.
> - **Certificate:** a signed document proving that a server is allowed to answer for a domain name.

### Check yourself

**1. The round-trip time to a user is 150 ms. How long do TCP and TLS 1.3 take before the request can be sent?**
300 ms: one round trip each.

**2. Would a faster database reduce the 70 ms?**
No. The database has not been involved yet. That time is pure network distance.

## 4
### Finally, we ask for the page

The connection is open and private. Now, at last, the browser sends the actual request. It is plain text, and much less mysterious than people expect:

```
GET /products HTTP/1.1
Host: shop.example
Cookie: session=k3j9x2
Accept: text/html
```

Line by line:

- `GET /products` says what we want: to read the products page. `GET` is the verb for reading. `POST` is the usual verb for submitting something.
- `Host` says which site. One server often hosts many.
- `Cookie` says who we are. The shop gave us this value when we logged in, and the browser sends it back on every request.
- `Accept` says what format we can use.

### What the server does with it

On the other end, your code wakes up. A typical handler does something like this:

```python
def products(request):
    user = sessions.lookup(request.cookie)  # who?
    if not user.can_browse():               # allowed?
        return Response(403)
    items = db.top_products(user.country)   # get data
    html = render("products.html", items)   # build page
    return Response(200, html)
```

Read it as four questions: *who is this, are they allowed, what data do I need, and what do I send back?* Nearly every web endpoint ever written has this shape.

### Why the server has to ask who you are every time

HTTP is **stateless**. Each request arrives as if the server had never met you. It has no memory of the page you loaded ten seconds ago. That is why the cookie is on every request.

This sounds like a limitation and is actually one of the most useful properties on the web. Because no request depends on the server remembering the last one, **request 1 can go to server A and request 2 to server B**. That is what will later let you run fifty identical servers behind a load balancer.

### Status codes, the ones worth knowing

The response starts with a number saying how it went:

| Code | Meaning | Whose problem |
|---|---|---|
| 200 | Here you go | Nobody's |
| 301 / 302 | It's over there instead | Nobody's |
| 304 | You already have the latest copy | Nobody's |
| 401 / 403 | Who are you? / You're not allowed | The client's |
| 404 | No such thing | The client's |
| 429 | You're asking too often | The client's |
| 500 | I crashed | The server's |
| 503 / 504 | I'm overloaded / Something behind me didn't answer | The server's |

The first digit is the useful part. **4xx means the request is wrong, 5xx means the server failed.** That matters in practice: retrying a 503 in a moment might work, while retrying a 404 never will.

### The timing

Sending the request and hearing back costs another round trip, 35 ms, plus roughly 10 ms of the server reading the request, checking the session and running code. That is the 45 ms now showing under **server**. Running total: **140 ms**.

### What an interviewer will push on

*"Where would you put authentication?"* A good answer notices the shape above: check who the caller is at the edge, before any expensive work, so that an unauthenticated flood costs you almost nothing. Then check what they are allowed to do close to the data, where you know what is being touched.

> **New words**
> - **HTTP:** the protocol browsers and servers use to phrase requests and responses.
> - **Header:** a `Name: value` line carrying extra information about a request or response.
> - **Cookie:** a small value a site stores in your browser and receives back on every request.
> - **Session:** the server's record of who a cookie belongs to.
> - **Stateless:** each request carries everything needed to handle it; the server need not remember earlier ones.

### Check yourself

**1. A user reports they are logged out every time the load balancer sends them to a different server. What is probably wrong?**
Sessions are being kept in one server's memory. They need to live somewhere all servers can read, such as a database or Redis.

**2. Your client gets a 500, then a 403. Which is worth retrying automatically?**
The 500 might succeed on retry, if the request is safe to repeat. The 403 will keep failing until something about the permission changes.

## 5
### The server does not have the answer

Look back at this line of the handler:

```python
items = db.top_products(user.country)
```

The products do not live in the web server. They live in a database, which is **a different program, usually on a different machine**. So our server now has to do to the database what the browser did to it: send a request and wait.

### What happens in those 20 ms

The query is something like:

```sql
SELECT name, price, image
FROM products
WHERE country = 'IN'
ORDER BY sales DESC
LIMIT 24;
```

In English: find the products sold in India, put the best sellers first, give me 24. Roughly where the time goes:

- about **1 ms** for the query to cross the data centre network
- about **18 ms** for the database to find the rows and sort them
- about **1 ms** for the rows to come back

Notice how cheap the network hop is here, about 1 ms, compared with 35 ms between the browser and the server. They are in the same building. **The same operation, "send a message and get a reply", differs in cost by a factor of 35 or more depending on distance.**

Notice also what is *not* in the list: a handshake. A web server keeps a handful of connections to the database open all the time and reuses them. That is a connection pool.

### Why not keep the products in the web server's memory?

This is a good question, and it would be faster. It fails for three reasons:

1. **You will have more than one web server.** With ten, you have ten copies of the price of headphones. Change it, and you must change it in ten places at once.
2. **Servers restart.** Deploy new code and the memory is wiped.
3. **Memory is small and expensive** compared with the size of a real catalogue.

Keeping the data in one shared place and keeping the web servers empty-headed is one of the foundational decisions of web architecture. (And once the database is too busy, you put a *copy* of the hot answers in a cache, which is its own lesson.)

### The trap: one query that is secretly fifty

Suppose the page also shows each product's rating, and someone writes:

```python
items = db.top_products(country)
for item in items:                  # 24 items
    item.rating = db.rating(item.id)  # 24 queries!
```

This looks harmless and works fine on a laptop. In production it is 25 round trips instead of one. If each takes 3 ms, the page just gained 72 ms. It is called the **N+1 problem**, and it is one of the most common causes of slow pages. The fix is to fetch all the ratings in one query.

### Reading the diagram

The database has appeared on the far right. Follow a dot: it travels from you to the server, **on** to the database, back to the server, and only then back to you. The server cannot answer you until the database has answered it. The waits are nested. The **server** number has grown from 45 to 65, and the total is **160 ms**.

### What an interviewer will push on

*"The page is slow only for users with many orders. What do you suspect?"* The words "only for users with many" point at work that grows with the data: an N+1 query, or a query with no index that scans more rows as the account grows.

> **New words**
> - **Database:** a program whose job is to store data safely and answer questions about it.
> - **Query:** one question or command sent to a database. **SQL** is the language most of them speak.
> - **Row:** one record, such as a single product.
> - **Connection pool:** a set of already-open connections that are reused, so each query skips the setup cost.
> - **N+1 problem:** one query to get a list, then one more query per item in it.

### Check yourself

**1. A page runs 40 queries of 2 ms each, one after another. How much time is that, and what would you try first?**
80 ms. Try to turn them into one or two queries. Cutting the number of round trips beats making each one slightly faster.

**2. Why does a query to the database cost about 1 ms of network time when a request from a user costs 35 ms?**
Distance. The database is in the same data centre as the server. The user is not.

## 6
### The journey back

The rows arrive. The server pours them into a template, producing an HTML document of about 60 KB, and starts sending it to the browser.

You might expect this to take as long as "60 KB divided by the speed of the connection". On a 50 Mbit/s connection that would be about 10 ms. It takes **40 ms**, and the reason is worth understanding.

### Slow start

TCP does not know how fast the path to you is. If it blasted everything at once and the path was slow, routers along the way would overflow and drop packets. So it feels its way, like merging onto an unfamiliar road:

1. It sends a small burst, about **14 KB**.
2. It waits to hear that the burst arrived.
3. That worked, so it sends twice as much: **28 KB**.
4. That worked too, so twice as much again: **56 KB**.

Our 60 KB page needs most of three bursts. So its download time is governed less by bandwidth and more by **how many times we have to wait for an acknowledgement**. Round trips, again.

This has a practical consequence that front-end engineers know well: if the critical part of a page fits in the first 14 KB, it can arrive in the very first burst.

### "Latency and bandwidth are different things"

This distinction is worth making very solid.

- **Bandwidth** is how wide the pipe is: how much data per second.
- **Latency** is how long the pipe is: how long before the first of it arrives.

A truck full of hard drives driving from Mumbai to Pune has enormous bandwidth and terrible latency. For a 60 KB web page, latency dominates almost completely. For a 4 GB film, bandwidth does. Upgrading someone from 50 to 500 Mbit/s makes their film download ten times faster and their page load barely faster at all.

### The full bill

| Part | Time | Running total |
|---|---|---|
| DNS lookup | 25 ms | 25 ms |
| TCP handshake | 35 ms | 60 ms |
| TLS handshake | 35 ms | 95 ms |
| Request there and back, plus server code | 45 ms | 140 ms |
| Database query | 20 ms | 160 ms |
| Downloading the page | 40 ms | **200 ms** |

Every row of that table is something you can now explain.

### And then it is not over

The browser reads the HTML and discovers that it needs a stylesheet, two scripts and 24 product images. Each of those is **another request**, going through much of this again. This is why a page whose HTML arrives in 200 ms can take two seconds to look finished, and why the tools in your browser's Network tab show a waterfall of dozens of bars.

Try it: open any site, open developer tools, click Network and reload. You will see everything in this lesson, with real numbers.

### What an interviewer will push on

*"Our API response grew from 20 KB to 800 KB and mobile users complain, but office users don't. Why?"* On a high-latency mobile connection, a bigger response needs more slow-start round trips, each of them expensive, and the bandwidth is lower too. Good fixes: compress the response, paginate it, and stop returning fields the screen does not show.

> **New words**
> - **HTML:** the text format a web page is written in.
> - **Bandwidth:** how much data a connection can carry per second.
> - **Packet:** one chunk of data as it travels over the network, typically up to about 1.5 KB.
> - **Slow start:** TCP's habit of sending a little first and doubling while things go well.
> - **Acknowledgement:** a message saying "I received that".

### Check yourself

**1. You upgrade a user's connection from 100 Mbit/s to 1 Gbit/s. Which gets much faster: loading a 30 KB page or downloading a 2 GB file?**
The file. The page's time is mostly round trips, which did not change.

## 7
### Now, add it up differently

We have the total. The useful move is to re-sort it by a different question: **how much of this was anybody doing work, and how much was waiting for messages to travel?**

| | Time spent travelling | Time spent working |
|---|---|---|
| DNS lookup | ~25 ms | ~0 |
| TCP handshake | 35 ms | ~0 |
| TLS handshake | ~34 ms | ~1 ms |
| Request and response trip | 35 ms | ~10 ms (our code) |
| Database query | ~2 ms | ~18 ms |
| Page download | ~39 ms | ~1 ms |
| **Total** | **~170 ms** | **~30 ms** |

About **85% of the time, a message was in transit.** The servers and the database, the things everybody wanted to optimise at the start of the lesson, worked for about 30 ms.

### Go back to the three suggestions

Remember your three colleagues. We can now price each idea before anyone spends a day on it.

- *"Tune the database."* Suppose it gets twice as fast. 18 ms becomes 9. The page goes from 200 ms to 191. **4.5% better.**
- *"Buy bigger servers."* Suppose our code runs twice as fast. 10 ms becomes 5. **2.5% better.**
- *"Rewrite it in Go."* Suppose, generously, the code becomes five times faster. 10 ms becomes 2. **4% better**, after six months.
- *"Reuse the connection."* Both handshakes disappear. 70 ms saved. **35% better**, probably with a config change.

This way of thinking has a name, **Amdahl's law**: speeding up one part of a job can only save as much time as that part was taking.

### A method you can reuse

When anyone says something is slow, in production or in an interview, do this:

1. **Measure** the end-to-end time, for real users.
2. **Break it into hops.** Where does the request go, in order?
3. **Put a number on each hop.** Even rough ones.
4. **Attack the biggest number first.**
5. **Measure again**, because the biggest number is now a different one.

Step 5 matters. Once we remove the handshakes, the server's 65 ms is suddenly half the page, and tuning the database may *become* the right call.

### When this conclusion is wrong

"It's mostly network" is typical for an ordinary page, but do not turn it into a rule. If the page runs a report over ten million orders and takes 6 seconds, then the database is the problem and no CDN will help. If it calls a language model that takes 4 seconds to respond, same thing. **The method generalises. The answer does not.**

### Reading the diagram

Everything is on screen at once now, along with where the 200 ms went. Compare the size of the travelling parts with the working parts. That picture is worth carrying into an interview.

### What an interviewer will push on

*"How would you find out where the time goes in a real system?"* Name actual tools: the browser's Network tab for one page load, real-user monitoring for what customers experience, and distributed tracing for the server side, which records how long each internal call took for a single request.

> **New words**
> - **Amdahl's law:** the speed-up you get from improving one part is limited by how much of the total that part takes.
> - **End-to-end:** from the moment the user acts to the moment they see the result.
> - **Tracing:** recording the path of one request through a system, with the time spent in each part.

### Check yourself

**1. A request takes 500 ms: 400 ms calling a payment provider, 60 ms in your code, 40 ms in the database. Your team wants to cache database queries. Your view?**
It can save at most 40 ms, or 8%. The payment call is 80% of the time. Ask whether it must happen during the request at all.

**2. You fixed the biggest hop. What do you do next?**
Measure again. The proportions have changed, so the next best thing to work on may be different.

## 8
### Fix one: stop saying hello

We paid 70 ms for two handshakes. But once a connection is open, **there is no reason to close it.** The browser can send its next request down the same connection.

Compare loading a second page:

| | New connection each time | Reused connection |
|---|---|---|
| DNS | 25 ms (or 0 if cached) | 0 |
| TCP handshake | 35 ms | 0 |
| TLS handshake | 35 ms | 0 |
| Request, work, query | 65 ms | 65 ms |

This is called **keep-alive**, and it has been the default since HTTP/1.1. You mostly get it by not breaking it. It matters just as much between your own services: an internal client that opens a new connection per call pays the handshake thousands of times a second.

HTTP/2 goes a step further. With HTTP/1.1, a connection handles one request at a time, so 24 images queue up behind each other. HTTP/2 sends all 24 requests down one connection at once and the answers come back interleaved.

### Fix two: move the bytes closer

The other large cost was distance. We cannot make light faster, but **we can make the trip shorter.**

A CDN is a company that runs servers in hundreds of cities and keeps copies of your files in them. When someone in Chennai asks for your logo, a server in Chennai answers.

- Round trip to our server: **35 ms**
- Round trip to a CDN server nearby: **5 ms**

Every round trip that goes to the CDN instead becomes seven times cheaper, including handshakes and slow-start bursts, which is why the gain compounds.

### What can and cannot go on a CDN

The test is: **would two different people get the same bytes?**

- Logo, product photos, stylesheets, scripts: **yes.** Put them on the CDN.
- The product listing for logged-out visitors: **usually**, for a minute or so.
- "Hi Priya, you have 3 items in your basket": **no.** It is different for every person, and caching it risks showing one person another's basket. That still comes from your servers.

### The new totals

- DNS: cached, **0 ms**
- Connection: reused, **0 ms**
- Server and database: unchanged, **65 ms**
- Transfer: from nearby, **15 ms**
- **Total: 80 ms**, down from 200.

We made the page **2.5 times faster without changing a single line of application code.** And notice what happened to the proportions: the server's 65 ms is now 80% of the page. *Now* it would be reasonable to go and tune the database.

### What each fix costs you

Nothing is free, and saying so is part of a good answer.

- **Open connections use memory** on the server. A million idle connections is a real capacity problem.
- **A CDN is another cache**, so it has the cache problem: you change a file and people keep seeing the old one. The standard fix is to put a fingerprint in the filename, `app.3f9a1c.js`, so a new version has a new name.
- **A CDN is another dependency.** When a large one has an outage, many well-known sites go down together.

### What an interviewer will push on

*"Users in Brazil say the app is slow. Your servers are in Ireland. Options?"* Walk up the cost ladder: CDN for static files first, since it takes a day. Then terminate TLS at the edge so handshakes are short. Then cut the number of sequential requests the app makes. Only after that consider running servers in Brazil, because then you have to work out where the data lives, which is a much bigger project.

> **New words**
> - **Keep-alive:** leaving a connection open so later requests can reuse it.
> - **HTTP/2:** a version of HTTP that carries many requests over one connection at the same time.
> - **CDN (content delivery network):** servers in many locations that serve copies of your files from near the user.
> - **Edge:** the CDN server closest to a user.
> - **Terminate TLS:** to be the machine that completes the TLS handshake and decrypts the traffic.

### Check yourself

**1. You put your site behind a CDN, deploy a new stylesheet, and users see a broken page for an hour. Why, and what is the usual fix?**
The CDN is still serving the old stylesheet with your new HTML. Put a content fingerprint in the filename so every version has its own URL.

**2. Which belongs on a CDN: a user's invoice PDF, or your company logo?**
The logo. It is identical for everyone. The invoice is private to one person.

## 9
### The whole story in one breath

Try to say this out loud without looking. If you can, you have the lesson.

> You press Enter. The browser asks **DNS** for the server's address. It opens a **TCP** connection, then does a **TLS** handshake to make it private. It sends an **HTTP request** with your cookie. The server works out who you are, asks the **database** for the data over a connection it already had open, builds the page, and sends it back, ramping up with **slow start**. Then the browser asks for the images, scripts and styles, ideally from a **CDN** nearby.

### The five ideas that will keep coming back

1. **Every hop costs time, and you can put a number on it.** System design is largely the practice of knowing those numbers.
2. **Round trips are priced by distance.** 1 ms inside a data centre, tens of milliseconds across a country, hundreds across the world. When something is slow, count the trips.
3. **The big wins are usually: do it fewer times, or do it closer.** Keep-alive is *fewer*. A CDN is *closer*. Caching is both. A surprising amount of the rest of this course is one of those two.
4. **Waiting nests.** The user waits for the server, which waits for the database. A slow thing at the bottom is slow for everyone above it.
5. **Measure, then optimise, then measure again.** The bottleneck moves as you fix things.

### Where each thread is picked up later

| If this made you wonder... | The lesson that answers it |
|---|---|
| What if there are too many requests for one server? | Load Balancing |
| What if the database is asked the same thing constantly? | Caching |
| How does a CDN decide what to keep? | CDN |
| What is TCP really promising me? | TCP, UDP, HTTP and DNS |
| Why does everything slow down at once under load? | Latency vs Throughput |

### How this shows up in an interview

*"What happens when you type a URL and press Enter?"* is a real and very common question, and it is really a test of **how you choose depth**. There is an hour's worth of material in it.

A good way to handle it: give the whole journey in about 60 seconds, at the level of the paragraph above. Then offer a choice: *"I can go deeper on any of that. Would the networking side or the server side be more useful?"* That shows you see the whole path, and that you can manage a conversation, which is most of what a senior interview is assessing.

If they pick a part, go down one level and use numbers. "There's a TLS handshake" is fine. "There's a TLS handshake, which is another round trip, so for a user 200 ms away that alone is 200 ms, which is why we terminate TLS at the edge" is a much stronger sentence.

### Check yourself

**1. A user 200 ms away (round trip) loads a page over a brand new connection. Ignoring DNS and server work, what is the minimum time before the first byte of the response?**
600 ms: one round trip for TCP, one for TLS, one for the request and the start of the response.

**2. Name two ways to reduce that without touching the application code.**
Reuse an existing connection, which removes the first two round trips. Terminate TLS at a CDN edge near the user, which makes the handshake round trips much shorter.

**3. A colleague says "let's add a cache, the page is slow". What is the single question you ask first?**
"Where is the time going?" If it is network round trips to a far-away user, a database cache will change almost nothing.
