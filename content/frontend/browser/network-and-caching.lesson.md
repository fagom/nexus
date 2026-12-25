---
title: Loading and not loading again
level: beginner
minutes: 12
summary: The fastest request is the one that never happens. How the browser decides what it keeps, and three settings that are right for almost every application.
outcomes:
  - Choose the right Cache-Control header for each kind of file
  - Follow what happens with ETag and 304
  - Read the network tab and find waterfalls
key_points:
  - Files with a hash in their name may be kept for ever. HTML always gets checked.
  - no-cache means ask first. no-store means don't keep.
  - A waterfall costs one round trip per step.
  - Something in the cache of other people can't be called back. So change the name.
references:
  - {kind: article, title: Prevent unnecessary network requests with the HTTP Cache, url: "https://web.dev/articles/http-cache", source: web.dev, minutes: 12, why: "With a decision tree for which header fits."}
  - {kind: docs, title: HTTP caching, url: "https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching", source: MDN, minutes: 28, why: "The precise rules, for when something behaves strangely."}
  - {kind: video, title: "Cache-Control Headers: Browser Caching Explained", url: "https://www.youtube.com/watch?v=Leack-toB4c", source: DebugBear, minutes: 11, why: "Shown in the network tab, so you see where to look."}
interview:
  - q: What's the difference between no-cache and no-store?
    level: beginner
    a: no-cache may be stored, but has to be checked with the server before every use, usually with an ETag, and then a small 304 comes back. no-store must never be stored at all. That belongs on personal or secret answers. The names are misleading, so it's asked a lot.
  - q: How do you deploy a single-page app so that nobody sees an old version, and everything's still fast?
    level: intermediate
    a: Files get a hash of their contents in the name, and are served with max-age of one year and immutable. index.html gets no-cache, so it's checked on every visit. A new version has new file names, and the fresh HTML points to them. Old files stay there for some days for tabs that are still open.
---
You need milk. You look in the fridge. There's some, use-by date tomorrow: take it. Without a date? You'd phone the shop: "Is the milk I've got still all right?" And only if they say no do you go there.

The browser's fridge works just like that, only that the **server** writes the use-by date.

## Three situations

:::slides
title: The second visit
nodes:
  b: client 0,1.4 Browser
  c: cache 5.4,1.4 Browser's cache
  s: server 11,1.4 Server
frames:
  - title: Still good
    text: "max-age hasn't run out. The browser asks **nobody**. 0 ms network. In the network tab it says \"from disk cache\"."
    links: ["b ~> c", "c -> b"]
    hot: [c]
  - title: Run out, but unchanged
    text: "It asks with If-None-Match and the old ETag. The server: **304**, nothing new. One round trip, but hardly any bytes."
    links: ["b -> c", "c ~> s: ETag abc?", "s ..> c: 304"]
    hot: [s]
  - title: Run out and changed
    text: "**200** with the new contents and a new ETag. Everything over the line."
    links: ["b -> c", "c ~> s: ETag abc?", "s ~> c: 200 + data"]
    hot: [s]
:::

An **ETag** is a fingerprint of the contents. The server works it out, and the browser just shows it again later.

Note the second case: 304 saves bytes, but no **round trip**. On a train with 300 ms delay, 40 such questions are noticeable. So for unchanging files, the first case is the aim.

## Three settings, and you're nearly done

:::cards
title: Cache-Control for your application
items:
  - {front: "index-B7fK2x.js, main-a81c.css (with a hash)", back: "public, max-age=31536000, immutable. One year. The contents under this name **never** change."}
  - {front: "index.html", back: "no-cache. May be kept, but gets checked before every use. That way everyone sees the new version straight away."}
  - {front: "/api/me, /api/orders (personal)", back: "private, no-store. Never in a shared cache, and not on the hard disk of the library computer."}
  - {front: "/api/teas (public, changes rarely)", back: "public, max-age=60, stale-while-revalidate=600. Fresh for a minute. After that show the old one immediately, and fetch the new one in the background."}
:::

The most frequent mistake is `max-age=3600` on `index.html`. Then for an hour after each deployment, some users have old HTML that points to files which perhaps no longer exist. And you can't call it back, since it's **on their computers**.

If the header is missing completely, the browser guesses: it takes around 10 percent of the file's age. That's worse than any clear decision.

:::note
kind: warning
title: private and public
text: |
  Between you and the server there may be a CDN that keeps answers for **everyone**. If `/api/me` goes through it as `public`, the next person sees somebody else's data. That's really happened, to big names too. Everything that depends on the person who's logged in: `private` or `no-store`.
:::

## Stairs in the network tab

Open the developer tools, tab "Network", tick "Disable cache" and choose a slower connection such as "Slow 4G". Then reload. Look for **stairs**:

```text
index.html   ████
app.js           ██████
/api/me                 ███
/api/teas                  ███
tea-1.jpg                     ████
```

Each step only begins when the one before is finished. At 150 ms round trip, five steps are already 750 ms, just for waiting. That's called a **waterfall**.

What helps:

- **Say earlier what's coming.** `<link rel="preload">` or `modulepreload` in the HTML.
- **Side by side.** `/api/me` and `/api/teas` with `Promise.all`, instead of one after another in nested components.
- **Put it together on the server.** If the HTML already contains the data, two steps disappear completely. Server rendering lives off this.

:::bars
title: The same five files, 150 ms round trip
unit: " ms"
caption: "A calculation, only the waiting, without the time for transferring. Fewer steps help more than smaller files here."
items:
  - {label: Five steps, value: 750}
  - {label: "Three steps (data side by side, picture announced)", value: 450}
  - {label: "Two steps (data in the HTML)", value: 300}
:::

## Pictures and fonts

They're usually the biggest files. Three habits: a modern format (AVIF or WebP), the **right size** for the device with `srcset` and `sizes`, and `width` and `height` in the HTML so that nothing jumps. With fonts, `font-display: swap` shows the text at once in a substitute font, and only the letters needed belong in the file (a subset).

## Service workers

A **service worker** is a script between your page and the network. It can answer requests from its own cache, and so make a page work offline. Strong, and with a trap: a badly written one keeps serving the old version to users, and with its help your repair doesn't reach them either. Only take one if offline is a real requirement, and then use a library such as Workbox.

:::sort
prompt: Which header?
buckets: [One year, no-cache, no-store]
items:
  - {text: "logo.3f9a.svg", into: One year, why: "With a hash. New contents mean a new name."}
  - {text: "index.html", into: no-cache, why: "Has to know the newest file names."}
  - {text: "The invoice of a customer as a PDF", into: no-store, why: "Personal. It shouldn't be lying around anywhere."}
  - {text: "/logo.svg without a hash", into: no-cache, why: "The name stays the same, so the browser has to ask."}
:::

:::quiz
questions:
  - q: "What does a 304 say?"
    options: ["Page moved", "Not found", "Your copy is still right, take that", "No access"]
    answer: 3
    why: The server doesn't send the contents again. But the round trip has been made.
  - q: "Which setting for index.html?"
    options: ["max-age=31536000", "no-cache", "immutable", "None, the browser knows best"]
    answer: 2
    why: It's checked every time, and usually answered with a tiny 304.
  - q: "Three requests in nested components, each starts after the one before. What's the biggest gain?"
    options: ["Starting them side by side or fetching them together on the server", "Compressing the JSON better", "A larger server", "max-age=5"]
    answer: 1
    why: The waiting time is in the steps, not in the bytes.
:::

:::video
youtube_id: Leack-toB4c
title: "Cache-Control Headers: Browser Caching Explained"
channel: DebugBear
minutes: 11
why: "Follows the headers in the browser's tools. Afterwards look at your own page in the same way."
:::

:::think
prompt: |
  Someone replaced the price list `prices.pdf` on the web server yesterday. Some customers still see the old one. The file was delivered with `max-age=604800`. What can you do now, and what in future?
answer: |
  With those who've already loaded it, it's in **their** cache for up to seven days, and no server in the world can reach it. Emptying the CDN's cache only helps those who come freshly. What works **now**: change the **link**, as the page with the link is hopefully not cached for as long, `prices-2026-12.pdf` or at least `prices.pdf?v=2`. To the browser, that's a new address. Direct bookmarks stay old until they've run out. In future, either a new name per version with a long time, or a fixed name with `no-cache`. The mixture, a fixed name with a long time, is the one combination that's always wrong. And for prices with legal weight: write the date in the document.
:::
