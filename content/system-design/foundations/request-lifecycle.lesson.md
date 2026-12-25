---
title: How a request travels
level: beginner
minutes: 13
summary: Follow one click from the browser to the database and back, and find out where the time really goes.
outcomes:
  - Name every stop between a click and a finished page
  - Estimate how long each stop takes
  - Find the slow part before you change anything
key_points:
  - A request passes through a chain of names, connections, servers and data. Any link can be the slow one.
  - Over long distances most of the time is travel, and each round trip costs it again.
  - Reuse connections and move answers closer to the user before you make code faster.
  - Find the stop at which the time disappears. The part that complains is often not the part that's broken.
references:
  - {kind: article, title: What happens when, url: "https://github.com/alex/what-happens-when", source: GitHub, minutes: 40, why: "A community effort to answer this very interview question in full, down to the key press."}
  - {kind: docs, title: "Populating the page: how browsers work", url: "https://developer.mozilla.org/en-US/docs/Web/Performance/Guides/How_browsers_work", source: MDN, minutes: 20, why: "What the browser does before and after your server has its turn."}
  - {kind: article, title: Primer on latency and bandwidth, url: "https://hpbn.co/primer-on-latency-and-bandwidth/", source: High Performance Browser Networking, minutes: 20, why: "Why distance costs time, and why a faster line doesn't help."}
interview:
  - q: What happens when you type a URL into a browser and press Enter?
    level: beginner
    a: The browser looks for the address of the name, first in its own cache and then through DNS. It opens a connection to that address and agrees on encryption. It sends an HTTP request, which usually meets a CDN or load balancer first and is then passed to an application server. The server reads from a cache or database and builds a response. The browser reads the HTML, finds more files in it, fetches those as well and draws the page. I'd then offer to go deeper at one stop, because the interviewer usually has one in mind.
  - q: Users in Sydney say that your site is slow, and users in Frankfurt, where the servers are, don't. Where do you look?
    level: intermediate
    a: The difference is distance, so I look at round trips. A round trip between the two takes around a quarter of a second, and a new secure connection needs several before the first byte arrives. I'd measure how many connections and requests in sequence a page needs. The first remedies are a CDN that ends the connection nearby and holds static files, connections that stay open, and fewer requests that wait for each other. Faster code on the server would hardly be noticed in Sydney.
---
Somebody in Sydney taps on a product in your shop. The server is in Frankfurt. After 1.3 seconds, the page is there.

Your server needed 60 milliseconds. **Where did the rest go?**

Anyone who can answer that question will find most performance problems. So let's go along with the request.

## Six stops

:::slides
title: From the tap to the page
nodes:
  c: client 0,1.6 Browser | Sydney
  d: server 3.6,0 DNS
  l: lb 5.2,2.6 Load balancer | Frankfurt
  s: server 8.4,1.6 Shop
  b: db 11.4,1.6 Database
frames:
  - title: "Find the address"
    text: Computers don't know "shop.example", only numbers. DNS is the phone book. The answer is remembered, so this step is usually free the second time.
    links: ["c ~> d: where is it?"]
  - title: "Open a connection"
    text: Browser and server greet each other (TCP) and agree on encryption (TLS). No useful data has been sent yet, and the message has already made two return trips around the world.
    links: ["c <-> l: hello, and keys"]
  - title: "Send the request"
    text: "GET /products/42. Often it's less than a kilobyte. The load balancer picks a server that has time."
    links: ["c ~> l: GET", "l ~> s"]
  - title: "Fetch the data"
    text: The shop asks the database for product, price and stock. In the same building, that takes about a millisecond for each question.
    links: ["s ~> b: product 42?"]
  - title: "Reply"
    text: The finished page travels back. Large responses arrive in several waves, because the connection starts carefully.
    links: ["b -> s", "s -> l", "l ~> c: HTML"]
  - title: "Draw"
    text: The browser reads the HTML and discovers that it also needs styles, scripts and pictures. For those the whole journey starts again.
    links: ["c ~> l: 30 more files"]
:::

## The bill

The light in a glass fibre is fast, but it isn't infinitely fast. From Sydney to Frankfurt and back takes around **250 milliseconds**, and no money in the world can change much about it. This is called a **round trip**.

Now count how often our page needs one.

:::bars
title: The first visit from Sydney (an example)
unit: ms
caption: "Rounded values for illustration. Four trips across the world, and one short piece of work."
items:
  - {label: "DNS (nearby)", value: 40}
  - {label: "TCP greeting", value: 250}
  - {label: "TLS keys", value: 250}
  - {label: "Request and reply", value: 250}
  - {label: "Work in Frankfurt", value: 60}
  - {label: "Rest of the page", value: 450}
:::

The server's work is less than 5% of the total. If your team spent a month making it twice as fast, the user would gain 30 milliseconds out of 1,300. **Nobody would notice.**

:::quiz
questions:
  - q: "In this example, what would help the user in Sydney most?"
    options: ["A database that's twice as fast", "More servers in Frankfurt", "Ending the connection at a server in Sydney", "A connection with more bandwidth"]
    answer: 3
    why: "Then the greetings travel a few kilometres and only the request itself has to cross the world, on a line that's already open."
  - q: "Why doesn't more bandwidth help much here?"
    options: ["Bandwidth only matters for videos", "Browsers don't use it", "It does help, a lot", "Bandwidth is how much fits through at once. The delay comes from the distance"]
    answer: 4
    why: "A wider motorway doesn't make the journey to the next city shorter. It only lets more cars travel at the same time."
:::

## Two cheap remedies

**Reuse.** A connection that's open doesn't have to be opened again. Browsers do this by themselves. But look at the inside too: a shop that opens a new connection for every question to the database pays for the greeting every time. The solution there is a **connection pool**, a small stock of open connections.

**Move closer.** What's the same for everybody, such as pictures and styles, can wait in a data centre near the user. That's a CDN, and it has a lesson of its own.

:::compare
title: The same page, three ways
tabs:
  - label: First visit
    text: |
      Everything is new: name, connection, keys, files.

      **About 1,300 ms.**
  - label: Second click
    text: |
      The name is known, the connection is open, styles and scripts are in the cache.

      One round trip and the work: **about 310 ms.**
  - label: With a server nearby
    text: |
      The connection ends in Sydney. Files come from there. Only the product data comes from Frankfurt.

      **About 400 ms, on the first visit.**
:::

:::sort
prompt: Which remedy helps against which problem?
buckets: [Reuse, Move closer, Neither]
items:
  - {text: "Each API call opens a new connection to the database", into: Reuse, why: "A pool saves the greeting."}
  - {text: "Product pictures load slowly in Brazil", into: Move closer, why: "They're the same for everybody, so a CDN can hold them."}
  - {text: "A report calculates for 20 seconds", into: Neither, why: "The time is spent in the work itself. Look at the query, or do it in advance."}
  - {text: "Two services greet each other anew a thousand times a second", into: Reuse, why: "Keep the connections open."}
:::

## Where chains break

Every stop can fail in its own way, and the message often comes from the wrong place.

:::cards
title: What's behind it? Think first, then turn over.
items:
  - {front: "Every browser suddenly warns of an insecure site. Nobody has deployed anything.", back: "The certificate has expired. Renew it automatically, and raise the alarm weeks before."}
  - {front: "You've moved to a new server. Some users still land on the old one, hours later.", back: "DNS answers are remembered. How long is set by a value called TTL. Lower it *before* a move."}
  - {front: "The web servers don't answer, but their processors are idle.", back: "They're all waiting for something, usually a slow database. The web server complains, and the database is the cause."}
:::

The last case is the most instructive. Restarting the web servers is the obvious reflex and changes nothing. Always look for **the stop at which the time disappears**. For that, every request gets a number that travels with it through all the services, so that you can put its story back together. This is called **tracing**.

:::order
prompt: "\"The page is slow.\" In which order do you look?"
items:
  - "Ask who it's slow for: everybody, or only some?"
  - Open the browser's network view and see which part takes the time
  - "If it's the server's part, follow one request through your services"
  - Look closely at the one slow stop
  - Change one thing and measure again
why: "From the outside in. If you start with the database, you might spend a week on something that takes 5% of the time."
:::

:::video
youtube_id: AlkDbnbv7dk
title: "What happens when you type a URL into your browser?"
channel: ByteByteGo
minutes: 5
why: "The same journey in animated pictures. Good for repeating it before an interview."
:::

:::think
prompt: |
  Your app's start screen makes eight requests, each of which waits for the one before. The server answers each in 20 ms. In your office it's fast. What will a user with a round trip of 200 ms experience, and what would you change?
answer: |
  Eight times 220 ms is almost 1.8 seconds, before anything is drawn. In the office a round trip takes 5 ms, so the same screen needs 0.2 seconds there. That's why nobody has noticed.

  Ask first which requests really depend on each other. Those that don't can run at the same time, and then together they cost about one round trip. For those that do, let the server collect the data: one request to a dedicated endpoint, which makes the eight calls inside the data centre, where a round trip takes under a millisecond. And test with an artificial delay from now on. Every browser can simulate one.
:::
