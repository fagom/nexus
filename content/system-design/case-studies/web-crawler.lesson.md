---
title: "Design: a web crawler"
level: advanced
minutes: 16
summary: Read a billion pages without annoying a single website. The bottleneck isn't your computer but politeness.
outcomes:
  - Build a queue that's both fast and considerate
  - Recognise what's already been seen, among billions
  - Avoid the traps that the web sets for a robot
key_points:
  - The heart is the list of addresses still to be visited, sorted by website and by importance.
  - Be polite to each individual site, and be fast through many sites at once.
  - A Bloom filter remembers billions of addresses in a few gigabytes, with a small error rate.
  - The web is infinite. Without limits, you'll get stuck in a calendar that goes on for ever.
references:
  - {kind: article, title: Crawling a billion web pages in just over 24 hours, url: "https://andrewkchan.dev/posts/crawler.html", source: Andrew Chan, minutes: 30, why: "One person builds this design in 2025 and measures everything. It shows where the textbook is out of date."}
  - {kind: docs, title: "RFC 9309: Robots Exclusion Protocol", url: "https://www.rfc-editor.org/rfc/rfc9309.html", source: IETF, minutes: 12, why: "The rules of politeness, as a standard since 2022."}
  - {kind: article, title: Building a web search engine from scratch in two months, url: "https://blog.wilsonl.in/search-engine/", source: Wilson Lin, minutes: 35, why: "What comes after crawling. Contains a good chapter on real obstacles."}
interview:
  - q: How do you crawl a billion pages a month without burdening any one site?
    level: advanced
    a: A billion a month is about 400 a second on average. Spread over many thousands of sites, each gets only a fraction. I keep a separate queue for each host and a time before which it mustn't be visited again. A worker is responsible for a fixed set of hosts, so that nobody has to agree with anyone about the pauses. The waiting time depends on robots.txt and on how quickly the site responds. If it becomes slower or reports errors, I become slower too.
  - q: How do you recognise that you've already seen an address or a text?
    level: advanced
    a: I first normalise addresses, that is, I remove tracking parameters and order the rest. Then I ask a Bloom filter. If it says "no", it's certainly new. If it says "perhaps", I either accept a small number of missed pages or check in a store. For contents, I calculate a fingerprint of the text. An exact hash finds identical copies, and a method such as SimHash finds nearly identical ones, for example the same article with different advertising.
---
Somebody is to visit every house in a country and note who lives there. They've got a very fast car.

The car isn't the problem. The problem is **manners**. If they ring at the same house a thousand times a second, they'll be thrown out, quite rightly. And there are houses with corridors that go on for ever.

A **web crawler** fetches a page, finds the links in it, and fetches those too. That's twenty lines. The rest of this design deals with the manners and the corridors.

## The numbers

One billion pages a month.

- 1,000,000,000 ÷ 2.6 million seconds ≈ **400 pages per second**.
- At 100 KB per page: 100 TB a month, 40 MB per second.

Four hundred a second is not a lot for a computer. A single good server can do more. In 2025, a developer showed on a dozen rented machines that a billion pages can be done in about a day. So the machine power isn't what's scarce.

:::quiz
questions:
  - q: "Fetching one page takes 1 second on average, nearly all of it waiting. How many have to run at the same time for 400 a second?"
    options: ["400", "1", "40", "400,000"]
    answer: 1
    why: "Little's law: 400 per second × 1 second = 400 at a time. With asynchronous programming, one process does that easily. Most of the time you're only waiting."
:::

## The heart: who's next?

The list of open addresses is called the **frontier**. It has to do two things that contradict each other: visit **important** pages first, and **never** burden one website too much.

:::slides
title: Two sorting stages
nodes:
  n: stream 0,1.5 New addresses
  p: queue 4,0 Important
  q: queue 4,3 Less important
  a: queue 8.2,0 news.example
  b: queue 8.2,1.5 shop.example
  c: queue 8.2,3 blog.example
  w: worker 12,1.5 Fetcher
frames:
  - title: "First by importance"
    text: How many point there? How often does it change? A newspaper's front page is urgent, and page 900 of a forum isn't.
    links: ["n ~> p", "n ~> q"]
  - title: "Then by house"
    text: Each website gets its own queue. So everything that has to wait for politeness is in one place.
    links: ["p ~> a", "p ~> b", "q ~> c"]
  - title: "One waits, the others don't"
    text: "news.example was just visited and has a break until 12:00:05. Meanwhile, the fetcher takes something from the other two."
    links: ["b ~> w", "c ~> w"]
    hot: [a]
  - title: "One responsible"
    text: Each website belongs to exactly one worker. So nobody has to ask anybody else whether the break is over.
    links: ["a -> w: from 12:00:05", "b ~> w", "c ~> w"]
:::

**Be polite to each one, and fast through many.** With 5,000 websites at the same time and a pause of 10 seconds each, that's 500 pages a second, and nobody feels disturbed.

How long should the pause be? In `robots.txt`, sites state what's off limits. Many give no waiting time. A good rule of thumb is to wait ten times as long as the last answer took. If the site's struggling, it'll be slower, and you'll automatically leave it in peace.

:::note
kind: warning
title: Manners have become more important
text: "Since AI companies began collecting text on a large scale, many operators have been angry, and for good reasons: some small sites have been overrun by robots. Many now block everything they don't know. Give yourself an honest name with a contact address, follow `robots.txt`, fetch nothing twice, and respect a no. It's not only decent. Those who don't are locked out."
:::

## Have I been here before?

Every page has around fifty links, and most of them you already know. So you need a quick answer to "known already?", with billions of addresses.

One billion addresses of 80 characters each take up 80 GB. A **Bloom filter** needs only about 1.2 GB for it. It gives one of two answers:

- *"No, never seen."* That's certain.
- *"Probably seen."* In 1% of cases, that's wrong.

If it's mistaken, you miss a page. With a billion, that's bearable.

:::compare
title: The same page, many faces
tabs:
  - label: Address
    text: |
      `/shoes?id=7&utm_source=mail` and `/shoes?id=7` are the same thing.

      Tidy up first: remove tracking parameters, sort the rest, standardise upper and lower case in the host name.
  - label: Exact copy
    text: |
      The same text under two addresses. A **hash** of the content finds it.
  - label: Nearly the same
    text: |
      The same press release on 300 newspaper sites, with different advertising around it.

      Methods such as **SimHash** give similar texts similar fingerprints. It's enough to save one of them.
:::

## The endless corridors

:::cards
title: Traps, usually not intentional
items:
  - {front: "A calendar with a \"next month\" link", back: "Leads to the year 9999. Set an upper limit per website and on the depth."}
  - {front: "A shop with 12 filters that can be combined", back: "Millions of addresses for the same 200 products. Recognise that the contents repeat themselves, and stop."}
  - {front: "A session ID in the address", back: "Every page exists infinitely often. Tidying up the address helps."}
  - {front: "A page that sends 40 GB and never ends", back: "Limit size and time. After 5 MB, that's it."}
:::

## Coming back

Pages change. A newspaper every few minutes, an imprint never. Visiting everything once a month is too rare for the one and pointless for the other.

So learn from experience: has something changed since last time? Then come sooner next time. If not, wait twice as long. And ask politely with `If-Modified-Since`: *"Has anything changed since Tuesday?"* If the answer is 304, neither of you has had to send the page.

:::sort
prompt: How soon again?
buckets: [Soon, Later, Hardly ever]
items:
  - {text: "Front page of a newspaper", into: Soon, why: "Changed on every visit so far."}
  - {text: "A product page with a price", into: Later, why: "Changes now and then."}
  - {text: "An archived article from 2009", into: Hardly ever, why: "Unchanged ten times in a row."}
:::

## The bad day

A worker dies. Its websites are given to another one, and the frontier was saved, so you lose a few seconds. DNS is slow: with 400 pages a second, you ask for so many names that your provider throttles you, so remember the answers yourself. And a page contains something that crashes your parser. It comes back after the restart, and crashes the next one. You know this from the lesson on queues: after three attempts, into the side tray.

An astonishing amount of time today goes into something else: many pages are empty until a script has built them. A real browser in the background helps, but costs perhaps a hundred times as much computing. So use it only where the plain page has nothing to offer.

:::think
prompt: |
  A price-comparison site wants to know the prices of 200 shops, 50,000 products each, "always up to date". What do you suggest, and what would you ask the boss?
answer: |
  Do the sums: 10 million product pages. At one page per second and shop, visiting a shop takes 50,000 seconds, so nearly 14 hours. Faster isn't polite. So "always up to date" isn't possible by crawling. At best it's "up to twice a day".

  Then distribute the effort better. Most prices don't change for weeks. Popular products and those whose price often moves come every hour, and all the others once a week. This way, what people really look at is fresh, with the same number of requests. And when a user opens a product, you can check exactly this price at that moment.

  Ask the boss: have you asked the shops? Many **want** to be listed, because it brings them customers, and offer a file with all the prices. This is a single request a day instead of 50,000, is always complete and doesn't break with every redesign of their page. It also clears up the legal question, which is by no means trivial when collecting other people's data systematically. The best crawler is often a phone call.
:::
