---
title: Fast, and staying fast
level: staff
minutes: 12
summary: Getting a page fast once is a project. Keeping it fast is a system. With three numbers from real users, a budget in the pipeline and a clear order when searching.
outcomes:
  - Explain LCP, INP and CLS, with limits and typical causes
  - Distinguish field data from laboratory data
  - Introduce a budget that holds
key_points:
  - What counts is what real users experience, at the 75th percentile.
  - LCP says when you see something, INP whether it reacts, CLS whether it jumps.
  - Every page gets heavier by itself. Only a limit prevents that.
  - First take away, then divide up, then optimise.
references:
  - {kind: article, title: Web Vitals, url: "https://web.dev/articles/vitals", source: web.dev, minutes: 12, why: "The three numbers and their limits, from the source."}
  - {kind: article, title: Optimize Largest Contentful Paint, url: "https://web.dev/articles/optimize-lcp", source: web.dev, minutes: 25, why: "Divides LCP into four parts. You'll then know where to start."}
  - {kind: article, title: Optimize Interaction to Next Paint, url: "https://web.dev/articles/optimize-inp", source: web.dev, minutes: 15, why: "The same for sluggish clicks."}
  - {kind: article, title: Performance budgets 101, url: "https://web.dev/articles/performance-budgets-101", source: web.dev, minutes: 8, why: "How to come up with sensible numbers."}
  - {kind: video, title: "Core Web Vitals Explained: LCP, INP & CLS", url: "https://www.youtube.com/watch?v=cGiSr0MilsI", source: I Code It, minutes: 15, why: "All three with visible examples."}
interview:
  - q: The page is slow. How do you go about it?
    level: advanced
    a: First ask what's slow and for whom, that's the first view, a click or jumping, and look at field data by page and device. Then I reproduce it with throttled CPU and network. For LCP I divide up the time into server, discovering, loading and painting, and work on the largest part. Afterwards I measure in the field again, and set a limit in the pipeline so that it doesn't come back.
  - q: Lighthouse says 98, and users complain. How does that fit together?
    level: advanced
    a: Lighthouse is one load on one simulated device, without a login, usually without clicks. Real users have old phones, full caches of extensions, a login, a long basket. And it doesn't measure how the page reacts while being used. So I collect real numbers with the web-vitals library and look at the 75th percentile, separated by device and page.
---
A suitcase for a weekend. Every time you put something in, it's only a small thing. A charger. A second jumper. In the end you can't lift it, and nobody can say **which** thing it was.

That's how each web page gets heavy. The home page of the median website weighed 845 KB on mobile in 2015, and 2.4 MB in 2025. Nobody decided that.

## Three numbers

:::cards
title: Core Web Vitals
items:
  - {front: "LCP: when do I see the main thing?", back: "Largest Contentful Paint. The largest picture or block of text. Good: up to **2.5 s**. Bad: over 4 s."}
  - {front: "INP: does it react when I tap?", back: "Interaction to Next Paint. From tapping to the next picture, nearly the slowest of the visit. Good: up to **200 ms**. Bad: over 500."}
  - {front: "CLS: does it jump?", back: "Cumulative Layout Shift. How much things move without the user having done anything. Good: up to **0.1**. Bad: over 0.25."}
:::

Each at the **75th percentile**: three out of four visits have to be at least this good. An average would hide the people with the old phones.

## Field and laboratory

:::compare
tabs:
  - label: In the field
    text: |
      Real visits. With the `web-vitals` library you send the numbers to your own analytics. For large sites there's also Google's public data set (CrUX).

      Says **that** something's slow, and for whom. This is the truth.
  - label: In the laboratory
    text: |
      Lighthouse, WebPageTest, the developer tools. One load, fixed conditions.

      Says **why**, and can be repeated in the pipeline. But it's only a model.
:::

In practice: the field tells you **where**, the laboratory **why**, and the field whether it's helped.

## LCP, taken apart

:::slides
title: 3.8 seconds to the main picture
nodes:
  a: server 0,1.4 Server | 0.6 s
  b: search 4.8,1.4 Discover | 1.5 s
  c: cdn 9.6,1.4 Load | 1.2 s
  d: client 14.4,1.4 Paint | 0.5 s
frames:
  - title: The server answers
    text: "0.6 s to the first byte. Remedies: CDN, cache, streaming. Good, but not the largest part."
    links: ["a -> b"]
    hot: [a]
  - title: The picture's discovered
    text: "**1.5 s** in which the browser doesn't know that there's a picture. It's in a React component that first has to load. Remedy: put it in the HTML, or announce it with preload."
    links: ["a -> b", "b -> c"]
    hot: [b]
  - title: The picture's loaded
    text: "1.2 s for 900 KB. AVIF, the right size with srcset, fetchpriority high. Then it's 120 KB."
    links: ["b -> c", "c -> d"]
    hot: [c]
  - title: The picture's painted
    text: "0.5 s, since the main thread's busy with JavaScript. Or since there's loading=lazy on it, the classic own goal."
    links: ["c -> d"]
    hot: [d]
:::

Most teams immediately start compressing the picture. Here, that would have been only the second-largest piece.

**INP** is nearly always JavaScript: long tasks. Show something immediately (a pressed button), break up the rest or move it back. **CLS** is nearly always something without a reserved space: pictures, advertising, banners, late fonts.

## The order

1. **Take away.** The third analytics script. The carousel nobody clicks on. A library for one function. Costs nothing, brings the most, and is a conversation instead of code.
2. **Later.** Chat widget after the first interaction. Whatever's below the visible area, only when it gets near.
3. **Make smaller.** Formats, compression, tree shaking.
4. **Faster.** Cache, CDN, server.

:::sort
prompt: Which number gets better?
buckets: [LCP, INP, CLS]
items:
  - {text: "Give width and height to all the pictures", into: CLS, why: "The space is reserved."}
  - {text: "Announce the main picture with preload", into: LCP, why: "It's discovered earlier."}
  - {text: "Break up a click handler of 400 ms", into: INP, why: "The next picture comes sooner."}
  - {text: "Reserve the space for the cookie banner, or lay it over the page", into: CLS, why: "Nothing gets pushed away."}
  - {text: "HTML from the CDN instead of from the other side of the world", into: LCP, why: "Everything begins earlier."}
:::

## The budget

A limit that **somebody** has to feel:

```text
JavaScript, start page:  ≤ 170 KB (compressed)
Main picture:            ≤ 150 KB
Third-party scripts:     ≤ 3
LCP in the laboratory:   ≤ 2.5 s (slow phone, 4G)
```

It's checked in the **pipeline**. If a pull request exceeds it, it goes red: "+48 KB, because of `moment`." At that moment the change is fresh and the author's present. Three months later nobody knows any more.

:::note
kind: tip
title: Where to get the numbers from
text: |
  Not from a blog. Take today's value as the ceiling, so that nothing gets worse. Then lower it with each improvement. That's more honest than an ideal that's red from the first day, and that everybody therefore ignores.
:::

And if it's exceeded for a good reason? Then somebody decides that **visibly**, with a name and an exchange: what goes out for it? A budget that can't ever be exceeded gets switched off. One that's exceeded silently isn't one.

Third-party scripts need an owner and an expiry date. Marketing adds a tag "for the campaign", the campaign ends, and the tag stays for four years. That's the most common cause of slow pages, and has nothing to do with your code.

:::quiz
questions:
  - q: "Lighthouse is green, users complain about sluggish buttons. Which number do you look at?"
    options: ["CLS in the laboratory", "INP from real users", "The number of files", "LCP on your laptop"]
    answer: 2
    why: Lighthouse hardly clicks. INP from the field shows how it reacts in use.
  - q: "LCP is 3.8 s, of which 1.5 s pass before the picture's discovered. What brings the most?"
    options: ["Better compression", "A faster server", "The picture in the HTML or as preload", "Fewer colours"]
    answer: 3
    why: Work on the largest part. Before the browser knows about it, compression is no use.
  - q: "Where does a performance budget take effect?"
    options: ["In the pipeline, with each pull request", "In a document", "In an annual review", "In the browser of the user"]
    answer: 1
    why: Only there is it noticed as long as the change can easily be undone.
:::

:::video
youtube_id: cGiSr0MilsI
title: "Core Web Vitals Explained: LCP, INP & CLS"
channel: I Code It
minutes: 15
why: "Then open your own page and look at the three numbers in the Performance panel of the developer tools."
:::

:::think
prompt: |
  You've brought LCP from 4.1 down to 2.2 seconds. Four months later it's 3.6 again. There's no single change that's to blame. How do you prevent the third round?
answer: |
  "Nobody's to blame" is the diagnosis: 40 small things of 20 to 50 ms each. A clean-up campaign doesn't change that, since the **mechanism** still exists. So build three things. **Visible per change**: the pipeline writes into each pull request "JavaScript +12 KB, now 168 of 170". That alone changes behaviour, because the author sees it before anyone else. **An alarm from the field**: if the 75th percentile rises by 10 percent within a week, somebody gets a message with the list of deployments. Then you're searching in 7 days, not in 120. **Someone it belongs to**: a person or a rotation per month who looks at it, with the right to say no. And translate it for the management: compare the conversion of fast and slow visits in your **own** data. "Each half-second costs us so much" makes performance into an ordinary business figure, instead of a hobby of the frontend team.
:::
