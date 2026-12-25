---
title: What happens when you type in a URL?
level: advanced
minutes: 14
summary: The most famous interview question of all, and the best revision of this course. Every step is a lesson that you've already read.
outcomes:
  - Tell the whole path in two minutes, and go deeper anywhere
  - Say at each step what can go wrong and how you'd see it
  - Estimate where the time goes
key_points:
  - First tell the outline, then offer depth. Not the other way round.
  - Each step has a cache, and most of the time one of them answers.
  - Distance costs a round trip per handshake. The rest is usually the server.
  - Knowing a step means knowing how it breaks.
references:
  - {kind: article, title: What happens when..., url: "https://github.com/alex/what-happens-when", source: Alex Gaynor and others, why: "The attempt to answer the question completely, starting with the key on the keyboard."}
  - {kind: video, title: "What happens when you type a URL into your browser?", url: "https://www.youtube.com/watch?v=AlkDbnbv7dk", source: ByteByteGo, minutes: 5, why: "The short version. A good template for your own two minutes."}
  - {kind: article, title: High Performance Browser Networking, url: "https://hpbn.co/", source: Ilya Grigorik, why: "For depth on every network step."}
interview:
  - q: What happens when you type https://shop.example.com into your browser and press Enter?
    level: beginner
    a: The browser checks its cache and looks up the address by DNS. It connects by TCP or QUIC, negotiates TLS and checks the certificate, and sends an HTTP request. A CDN or load balancer answers itself or passes it on to an application, which asks a cache or database. The answer comes back, and the browser builds the page from it, fetching more files on the way. I can go into any of these, where would you like to start?
  - q: The page loads in one second in Mumbai and in four in São Paulo. Where do you look?
    level: advanced
    a: At the round trips. With curl's timings from both places I see whether each step is longer in proportion, which would be distance. Then I'd terminate TLS near the users through a CDN, cache what can be cached, reduce requests that depend on each other and use HTTP/3. If only the time to the first byte is longer, it's the server, for instance because there it's querying a database on another continent.
---
Somebody asks you: "What do you do in the mornings?" You wouldn't start with how an alarm clock works. You say: "Get up, shower, coffee, off to work." If they ask about the coffee, you've got plenty to tell.

This question works in the same way. It isn't testing whether you know everything. It tests whether you have **order** in it, and whether you know a couple of places really well.

## The two-minute version

:::slides
title: From Enter to the page
nodes:
  b: client 0,1.6 Browser
  d: dns 4.4,0 DNS
  c: cdn 4.4,3.2 CDN
  l: lb 8.8,3.2 Load balancer
  a: server 13.2,3.2 App
  q: db 13.2,0 Database
frames:
  - title: Do I already have it?
    text: "The browser takes the URL apart, and looks in its own cache. If the page is in there and still fresh, the story ends here."
    hot: [b]
  - title: Where is it?
    text: "It asks for the address. Browser, operating system and resolver all have a memory, so it's usually there in a few milliseconds."
    links: ["b <-> d: address"]
  - title: Connect and encrypt
    text: "TCP and TLS, or both together with QUIC. One to three round trips, and so it's good if the other side is **close**. The certificate is checked."
    links: ["b <-> c: handshake"]
  - title: The request
    text: "\"GET /\", with cookies and headers. Pictures, scripts and styles usually come straight from the CDN's cache. The page itself often has to come from the source."
    links: ["b -> c", "c ~> l"]
  - title: Working it out
    text: "The load balancer chooses a server. The app checks who you are, asks a cache or database and builds the answer."
    links: ["l ~> a", "a <-> q"]
    hot: [a]
  - title: Back, and building
    text: "The browser reads HTML and at once finds another forty things it needs. It fetches them, works out the layout and paints."
    links: ["a ~> l", "l ~> c", "c ~> b"]
    hot: [b]
:::

That's your answer. Say it in under two minutes, and then: "Where would you like me to go deeper?"

## In real milliseconds

This is what I measured on a first visit, with a CDN nearby:

:::bars
title: Time until the first byte
unit: " ms"
caption: "304 ms in total. On a second request over the same connection, only the last bar's left. That's why all the caches and open connections are worth so much."
items:
  - {label: DNS, value: 53}
  - {label: TCP, value: 67}
  - {label: TLS, value: 110}
  - {label: Request and answer, value: 74}
:::

Until something's **visible** often takes another second or more, because now the browser starts loading and computing. Users wait for the picture, and not for the first byte.

## What can go wrong at each step

This is the part that sets you apart from someone who's learnt it by heart:

| Step | How it breaks | How you see it |
|---|---|---|
| DNS | Old address, provider down | `dig`, `NXDOMAIN` |
| TCP | Firewall, nobody listening | Timeout or "refused" |
| TLS | Certificate expired, chain incomplete | `openssl s_client` |
| CDN | Old version in the cache | `Age` and `X-Cache` headers |
| Load balancer | No healthy server | 502, 503 |
| App | Bug, connection pool empty | 500, or it takes for ever |
| Database | Missing index, locks | `EXPLAIN`, slow query log |
| Browser | Too much JavaScript | Developer tools |

:::sort
prompt: Which step do you suspect?
buckets: [DNS, TLS, CDN, App or database]
items:
  - {text: "After the deployment, some users still see the old design", into: CDN, why: "Or the browser's cache. Give files a new name with every change."}
  - {text: "Since midnight, all browsers show a security warning", into: TLS, why: "Midnight is when certificates like to expire."}
  - {text: "By IP address it works, by name it doesn't", into: DNS, why: "The cleanest proof."}
  - {text: "Pictures load immediately, but the page takes 6 seconds", into: App or database, why: "Pictures come from the CDN. The page has to be worked out."}
:::

## Choose your depths

Prepare **two** places in which you can go down three levels. Which ones is up to you:

:::cards
title: Offers for depth
items:
  - {front: "Network", back: "Why two round trips became one with TLS 1.3, and none with QUIC and a server you know. What a lost packet does in HTTP/2."}
  - {front: "Operating system", back: "How the packet gets into the app: network card, kernel, socket, epoll wakes the event loop. Where it waits if the app's too slow."}
  - {front: "Distributed systems", back: "What the load balancer does when a server's dying. What the app does if the database doesn't answer: timeout, retry, circuit breaker."}
  - {front: "Browser", back: "HTML becomes a tree, CSS another one, together they give layout and paint. What a script in the head holds up."}
  - {front: "Security", back: "Cookies with HttpOnly and SameSite. Why the certificate protects against listeners and not against fraudsters."}
:::

:::compare
tabs:
  - label: A weak answer
    text: |
      "First the browser sends an interrupt when I press the key, then ..." Seven minutes later you're at ARP, and the interviewer's looking at the clock.

      Much knowledge, no order.
  - label: Also weak
    text: |
      "It asks DNS, gets the page and displays it."

      Order, but nothing to hold on to.
  - label: Good
    text: |
      Six steps in ninety seconds. Then: "Most of the time on a first visit goes on round trips, and I can show you how to save some. Or would you rather hear what happens on the server?"

      You lead, and leave the choice to them.
:::

:::note
kind: tip
title: If you don't know something
text: |
  "I know that the browser checks whether a certificate's been revoked, but I'm not certain how it's done these days." That's a perfectly good answer. It shows that you know where your knowledge ends. Making something up shows the opposite.
:::

:::quiz
questions:
  - q: "How do you begin your answer in an interview?"
    options: ["With the keyboard interrupt", "With the most difficult detail", "With an outline of the whole path, then an offer to go deeper", "With the question of which browser it is"]
    answer: 3
    why: The interviewer sees at once that you have an overview, and can choose.
  - q: "Second click on the same website, a new page. What's normally no longer needed?"
    options: ["DNS, TCP and TLS", "The request", "The work in the app", "The painting"]
    answer: 1
    why: The connection's still open. That's why the second page usually feels much faster.
  - q: "A page is fast in the browser's cache, but slow for new visitors far away. What helps most?"
    options: ["A larger database", "More RAM in the server", "Longer cookies", "A CDN near them, and fewer requests that depend on each other"]
    answer: 4
    why: It's round trips that cost the time. Make them shorter, and make fewer of them.
:::

:::video
youtube_id: AlkDbnbv7dk
title: What happens when you type a URL into your browser?
channel: ByteByteGo
minutes: 5
why: "Watch it, then switch it off and say it yourself aloud. Then again, until you're under two minutes."
:::

:::think
prompt: |
  Practise it backwards: you see a blank white page. The network tab says that the HTML came with status 200 in 80 ms. Which steps can you rule out, and what's left?
answer: |
  DNS, TCP, TLS, CDN and load balancer have worked, and the app has answered. (Look at whether the HTML has the right content. An empty shell with 200 is also possible.) So what's left is the **browser**. Usually the page is only a shell that JavaScript is meant to fill. So: does the script load at all (404 after a deployment, because the old HTML refers to a file that no longer exists)? Is there an error in the console, right at the start? Is a call to the API failing, and nobody's displaying it? Is a security policy (CSP) blocking the script? A single glance at the console mostly answers all four. And that's what the whole course was about: ruling out half of it with every look.
:::
