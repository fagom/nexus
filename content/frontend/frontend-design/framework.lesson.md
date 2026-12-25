---
title: How a frontend design interview works
level: advanced
minutes: 12
summary: "\"Design a news feed\" means something different here from the backend round. A plan with six steps that gets you through 45 minutes, and the questions that show experience."
outcomes:
  - Lead through a frontend design interview with a fixed plan
  - Ask the questions that alter the design
  - Set the focus where a frontend is really difficult
key_points:
  - The server is a given. You're designing what happens in the browser.
  - First clarify what it's for, who for, on which devices.
  - Data model and API before components.
  - Choose two difficult points and go into depth there.
references:
  - {kind: video, title: Front End System Design Fundamentals, url: "https://www.youtube.com/watch?v=NEzu4FD25KM", source: Shivam Bhalla, minutes: 38, why: "Goes through all the building blocks that can come up."}
  - {kind: video, title: "14 Front End System Design Concepts", url: "https://www.youtube.com/watch?v=YO7R0rYWDl8", source: Eric Tech, minutes: 13, why: "A quick list for revising before the day."}
  - {kind: article, title: Tech stack rebuild for a new Facebook.com, url: "https://engineering.fb.com/2020/05/08/web/facebook-redesign/", source: Engineering at Meta, minutes: 21, why: "A real design at the largest scale, with reasons for each decision."}
  - {kind: article, title: "Response Times: The 3 Important Limits", url: "https://www.nngroup.com/articles/response-times-3-important-limits/", source: Nielsen Norman Group, minutes: 8, why: "0.1, 1 and 10 seconds. The numbers behind nearly every decision about waiting."}
interview:
  - q: How do you structure a frontend system design interview?
    level: advanced
    a: Requirements first, so users, devices, the most important action, and what isn't included. Then the data and the API between browser and server. Then the big parts on the page and where state lives. After that I follow one action through the whole thing. Then I go into depth in two difficult places, for example loading while scrolling or errors in the network. Finally performance, accessibility, monitoring and what I'd do next.
  - q: How does it differ from a backend design interview?
    level: advanced
    a: The scale isn't millions of requests on one machine but one user on many different devices. So the difficult points are slow networks, weak phones, state that gets old, focus and keyboard, and how much JavaScript gets loaded. Databases and queues I only mention in passing, unless they affect the API.
---
An architect gets the order: "Design a kitchen." The beginner immediately draws cupboards. The experienced one asks: "For whom? How many people cook at the same time? Is anyone in a wheelchair? Where's the water?"

After five minutes of questions, half of the drawing is done.

## What's meant

In a frontend round, it's: "Design the search field of a shop", "a news feed", "a chat", "a table with 100,000 rows". The server exists already or is only sketched. What's of interest is what happens **between the finger and the network**.

:::slides
title: 45 minutes
frames:
  - title: Requirements
    text: "What does the user want to do? On which devices? How much data? What's **not** included? Write it down, and have it confirmed."
    viz:
      - type: table
        cols: [step, minutes]
        cells: [["Requirements", "6"]]
        tones: {"0,1": active}
  - title: Data and API
    text: "Which things exist, and what do the requests look like? Paging, errors, updates. This is what everything else hangs on."
    viz:
      - type: table
        cols: [step, minutes]
        cells: [["Requirements", "6"], ["Data and API", "7"]]
        tones: {"1,1": active}
  - title: Parts and state
    text: "The large components, and for each piece of state: whose is it, and where does it live?"
    viz:
      - type: table
        cols: [step, minutes]
        cells: [["Requirements", "6"], ["Data and API", "7"], ["Parts and state", "7"]]
        tones: {"2,1": active}
  - title: One action all the way through
    text: "\"Ada types 'ass'. Then this happens ...\" Finds gaps before the interviewer does."
    viz:
      - type: table
        cols: [step, minutes]
        cells: [["Requirements", "6"], ["Data and API", "7"], ["Parts and state", "7"], ["One action", "5"]]
        tones: {"3,1": active}
  - title: Two places in depth
    text: "Say which ones you find most difficult, and ask whether that suits them. This is where the level is decided."
    viz:
      - type: table
        cols: [step, minutes]
        cells: [["Requirements", "6"], ["Data and API", "7"], ["Parts and state", "7"], ["One action", "5"], ["Two places in depth", "15"]]
        tones: {"4,1": found}
  - title: Round off
    text: "Performance, accessibility, monitoring, roll-out. And what you'd do with another week."
    viz:
      - type: table
        cols: [step, minutes]
        cells: [["Requirements", "6"], ["Data and API", "7"], ["Parts and state", "7"], ["One action", "5"], ["Two places in depth", "15"], ["Round off", "5"]]
        tones: {"5,1": active}
:::

## Questions that change something

"How many users are there?" helps little in the frontend. These help:

:::cards
title: And what depends on them
items:
  - {front: "Public or behind a login?", back: "Public: server rendering, search engines, first impression. Behind a login: client rendering is often enough."}
  - {front: "Which devices and networks?", back: "A cheap phone on mobile data changes every decision about JavaScript and pictures."}
  - {front: "How fresh do the data have to be?", back: "Decides between loading once, asking regularly, and a standing connection."}
  - {front: "Is there writing going on, and by several people at once?", back: "Brings in conflicts, optimistic updates, drafts."}
  - {front: "Does it have to work offline?", back: "If yes, that's **the** subject of the interview. If no, you've gained ten minutes."}
  - {front: "One team or many?", back: "Decides about design systems and splitting."}
:::

## The API is part of it

Many candidates pass over it. But precisely here you show that you've built things:

```text
GET /api/feed?cursor=eyJ0Ijo...&limit=20
→ { items: Post[], nextCursor: string | null }

Post = { id, author: { id, name, avatarUrl }, text, media: Media[],
         likeCount, likedByMe, createdAt }
```

Three decisions are in this: a **cursor** instead of page numbers (if something new comes in at the top, nothing's shown twice). `likedByMe` comes along, so not 20 additional requests. And the pictures have width and height, so that nothing jumps.

## State: whose is it?

:::sort
prompt: Where does it live?
buckets: [URL, Component, Cache of server data]
items:
  - {text: "Search text and filter", into: URL, why: "Can be shared, and survives reloading and the back button."}
  - {text: "The posts that have been loaded", into: Cache of server data, why: "A copy with an age."}
  - {text: "Whether the menu of a post is open", into: Component, why: "Nobody else is interested."}
  - {text: "Which tab of the profile is showing", into: URL, why: "It's an address."}
:::

If you say this table out loud, you've already answered the question about Redux before it's been asked.

## The difficult points

A frontend is seldom difficult because of the drawing. Choose your two from these:

- **Races.** Answers overtaking one another, double clicks.
- **Slow and broken networks.** What does one see after 100 ms, 1 s, 10 s? What if it fails halfway through?
- **Many elements.** Long lists, large tables.
- **Freshness.** Changes by others while I'm looking.
- **Operation without a mouse.** Focus, keyboard, screen reader.
- **Weight.** How much JavaScript before the first useful click?

As a guide for waiting: up to **0.1 s** feels immediate. Up to **1 s** the train of thought isn't broken. From **10 s** on, people do something else.

:::compare
tabs:
  - label: Sounds junior
    text: |
      "I'll take React, Redux, Tailwind and Next.js."

      Tools, before anyone knows what they're for.
  - label: Sounds senior
    text: |
      "The page is public, and half of the visitors come by phone. So I want the first view as finished HTML. The feed itself loads on in the browser. I'd use a framework that can do both. Is there one in place already?"

      Requirement, consequence, tool. In this order.
:::

:::note
kind: tip
title: Draw
text: |
  A rough sketch of the page, with boxes round the components and arrows for data. It takes a minute, and from then on you're both talking about the same thing. Say at every point what you're leaving out: "Notifications I'm ignoring for now."
:::

:::quiz
questions:
  - q: "What do you do in the first five minutes?"
    options: ["Choose the framework", "Clarify user, device, main action and limits", "Draw the database", "Write the CSS"]
    answer: 2
    why: Every later decision refers back to these.
  - q: "Which question alters a frontend design the most?"
    options: ["Which database do you use?", "How many servers are there?", "Which colour is the logo?", "Is the page public, and which devices do people use?"]
    answer: 4
    why: Rendering, weight and pictures depend on it.
  - q: "Why cursor paging in a feed?"
    options: ["New posts at the top don't shift the next page", "It's shorter", "Page numbers are out of date", "Because of accessibility"]
    answer: 1
    why: With page numbers, the last item of page 1 would slide on to page 2 and appear twice.
:::

:::video
youtube_id: NEzu4FD25KM
title: Front End System Design Fundamentals (All In One Comprehensive Guide)
channel: Shivam Bhalla
minutes: 38
why: "Make a list as you watch, of what you couldn't explain straight away. That's your study plan."
:::

:::think
prompt: |
  The interviewer says: "Design Google Docs, frontend only, 45 minutes." What do you do with a task that's obviously far too big?
answer: |
  Make it smaller, out loud and with a reason. "The document editor with text, for several people at once. I'm leaving out tables, comments, printing and permissions. Is that all right?" That's not evasion but exactly what's being tested, as everyday work also begins with too much. Then name the **core**, which is different from all other pages here: two people are typing at the same place, and nobody may lose anything. So depth goes to: how is a change described (as an operation, not as the entire text), what happens immediately on the screen (it appears straight away), how's it reconciled (the server gives an order, with OT or a CRDT, and you take a library such as Yjs for that), and what happens when offline. The rest (toolbar, file list) gets one sentence. If you treat everything equally, you'll get no further than the surface anywhere.
:::
