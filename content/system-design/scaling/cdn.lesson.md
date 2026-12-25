---
title: Content delivery networks
level: beginner
minutes: 12
summary: Your files in hundreds of cities at once. What belongs there, how to get updates out, and what a CDN does besides.
outcomes:
  - Explain how a CDN shortens distances and relieves your servers
  - Set up caching headers for files that change and files that don't
  - Know what must never be in a shared cache
key_points:
  - A CDN is a cache near the user. It saves distance, and it saves your server the work.
  - Give files a fingerprint in their name, and they may be kept for a year. An update is simply a new name.
  - Without a middle layer, every city asks your server separately.
  - Personal answers don't belong in a shared cache. One wrong header is enough for a data leak.
references:
  - {kind: docs, title: HTTP caching, url: "https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching", source: MDN, minutes: 20, why: "All the headers, with recipes for common cases. Worth a bookmark."}
  - {kind: article, title: Prevent unnecessary network requests with the HTTP cache, url: "https://web.dev/articles/http-cache", source: web.dev, minutes: 10, why: "Which header for which file? With a simple decision tree."}
  - {kind: docs, title: Tiered cache, url: "https://developers.cloudflare.com/cache/how-to/tiered-cache/", source: Cloudflare, minutes: 8, why: "How a middle layer reduces the number of requests to your server."}
interview:
  - q: How do you update a CSS file that has been cached by users for a year?
    level: beginner
    a: I don't change it. The build gives each version a name with a fingerprint of its content, such as app.3f9c.css. The HTML page refers to the current name and is itself kept only briefly or always checked. A new version is a new address, so nobody can have an old copy of it. The old file stays for a while, because some users still have the old page open.
  - q: After introducing a CDN, a user sees someone else's account page. How could that happen?
    level: intermediate
    a: The response was stored in the shared cache under an address that's the same for everyone. Probably a rule cached everything, or the server didn't mark the response as private. As an immediate measure I'd switch off the rule and purge the cache. After that, personal pages get "private, no-store", and the CDN gets a positive list of paths that may be cached, instead of a list of exceptions. It's also a reportable data breach in many places, so I'd inform those responsible straight away.
---
A bakery in Hamburg makes the best rolls in the country. Customers in Munich have to drive for eight hours.

It could bake faster. That would save them five minutes. Or it opens shops in every city and has them delivered in the mornings.

That's a **content delivery network**, or CDN: hundreds of small branches around the world, holding copies of what people keep asking for.

## Two gains for the price of one

:::slides
title: A picture travels to Sydney
nodes:
  a: crowd 0,0 Sydney
  b: crowd 0,3 Melbourne
  e: cdn 4.4,1.5 Branch | Sydney
  s: cdn 8.2,1.5 Middle layer
  o: server 11.6,1.5 Your server | Frankfurt
frames:
  - title: "The first visitor"
    text: The branch doesn't know the picture yet. It fetches it once from far away. This visitor waits almost as long as without a CDN.
    links: ["a ~> e: picture?", "e -> s", "s -> o"]
  - title: "All the others"
    text: The branch has a copy. The answer takes 10 milliseconds instead of 300, and your server hears nothing of it.
    links: ["a ~> e", "e ~> b"]
  - title: "300 branches, one question"
    text: Each branch has its own copy, so each would ask in Frankfurt once. A middle layer collects these questions and passes on only one.
    links: ["e -> s: from 300 branches", "s -> o: once"]
  - title: "Your server is down"
    text: Many CDNs can go on serving old copies in that case. The page is still there, though perhaps no longer quite fresh.
    links: ["a ~> e", "e ..> o: no answer"]
    hot: [o]
:::

The first gain is **distance**. The second is often worth more: **your server has less to do**. If the CDN answers 95 of 100 requests, one server is enough where you'd have needed twenty.

A CDN also helps with things it can't store at all. Users open the connection to the branch around the corner, greetings and all, and from there an open line leads to your server.

## The trick with the fingerprint

You want files to be kept for as long as possible. You also want an update to be seen at once. That sounds like a contradiction, and there's an elegant way out: **never change a file. Give it a new name.**

`app.3f9c.css` contains a fingerprint of its content. If the content changes, so does the name. The old name will always mean the old file, so it may be kept for ever.

:::compare
title: Which header for what?
tabs:
  - label: Files with a fingerprint
    text: |
      `Cache-Control: public, max-age=31536000, immutable`

      A year, no questions asked. For scripts, styles, fonts and pictures from the build.
  - label: The HTML page
    text: |
      `Cache-Control: no-cache`

      Contrary to its name, this means: keep it, but **ask every time** whether it's still right. The answer is usually a short "unchanged".
  - label: News, lists
    text: |
      `Cache-Control: public, max-age=60, stale-while-revalidate=300`

      Fresh for a minute. After that the old copy may be served while a new one is being fetched.
  - label: Personal things
    text: |
      `Cache-Control: private, no-store`

      Nobody keeps this, neither the CDN nor the browser.
:::

:::quiz
questions:
  - q: "What does `no-cache` mean?"
    options: ["Don't store it", "Store it, but check before every use whether it's still right", "Store it for one minute", "Only for pictures"]
    answer: 2
    why: "One of the unluckiest names in web technology. If nothing may be stored, it's called `no-store`."
  - q: "Your logo is at `/logo.png` with a validity of one year. You have a new logo. What now?"
    options: ["Purge the CDN, then everybody will see it", "Wait a year", "Restart the server", "Refer to a new address, such as `/logo.v2.png`"]
    answer: 4
    why: "You can purge the CDN, but not the copies in the visitors' browsers. A new address gets around both."
:::

## What must not go in

The CDN is a **shared** store. What's in it can be seen by anyone who asks for the address. If a page such as `/account` ends up in it, the next visitor sees another person's data. This has happened to well-known companies, usually through a well-meant rule along the lines of "cache everything".

:::sort
prompt: Into the CDN?
buckets: [Into the CDN, Keep out]
items:
  - {text: "Product pictures", into: Into the CDN, why: "The same for everybody and rarely changed."}
  - {text: "\"My orders\"", into: Keep out, why: "Different for each person, and none of the others' business."}
  - {text: "The public price list as JSON", into: Into the CDN, why: "APIs can be cached too. Even ten seconds help at high load."}
  - {text: "The response to a payment", into: Keep out, why: "Changes something and is personal."}
:::

Work with a **positive list**: nothing is stored unless you've explicitly allowed it. With exceptions, somebody will forget one some day.

:::note
kind: tip
title: Private files via the CDN
text: "Paid videos or invoices can be served by a CDN too, with **signed addresses**. Your server checks the permission and hands out a link that's valid for ten minutes. The branch checks only the signature. The large files never pass through your server."
:::

## More than a store

CDNs stand in front of everything, so they've taken on other jobs: they fend off attacks that flood you with traffic, block known patterns of abuse, convert pictures to smaller formats and run small programs right at the branch, for example for redirects.

That's practical. It also means that a large part of the web depends on a few providers. When one of them has a bad day, thousands of sites disappear at once. For most, that's still a better deal than doing without. But write down how you'd get around it in an emergency, and whether your server could withstand the load.

:::video
youtube_id: RI9np1LWzqw
title: "What Is A CDN? How Does It Work?"
channel: ByteByteGo
minutes: 4
why: "Also shows how a request finds the nearest branch, via DNS or via a shared address."
:::

:::think
prompt: |
  Your hit rate at the CDN is only 40%, although nearly all requests are for product pictures. What might be the cause, and how do you find out?
answer: |
  Look at the addresses that miss. Often there's something in them that makes each one unique, although the picture is the same: `?session=…`, a tracking parameter or the time. Each variation counts as its own file. The remedy is to ignore such parameters in the key.

  The second suspect is the headers. Does the server send a short validity, or even a cookie with each picture? Many CDNs don't store responses that set cookies.

  Third, it might be the assortment. If there are millions of pictures, of which each is seldom seen, copies are thrown out of the small branches before a second visitor comes. That's when a middle layer helps, because the requests of all branches come together there. And too many size variants act like more pictures. Five fixed sizes are better than any number of pixels.
:::
