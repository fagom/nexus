---
title: "Design: a news feed"
level: advanced
minutes: 18
summary: Everyone sees the posts of the people they follow. Do you work it out when somebody posts, or when somebody looks? The answer is "it depends who's posting".
outcomes:
  - Compare fan-out on write with fan-out on read, using numbers
  - Solve the problem of the very famous
  - Page through a list that keeps changing
key_points:
  - Prepare when somebody posts, and reading is cheap. Put it together when reading, and posting is cheap.
  - "Mixed is best: distribute the posts of ordinary people, fetch those of the famous when reading."
  - A feed contains only IDs, and only the last few hundred. It can be rebuilt at any time.
  - A feed doesn't have to be perfect. It has to be there quickly.
references:
  - {kind: article, title: "When imperfect systems are good, actually: Bluesky's lossy timelines", url: "https://jazco.dev/2025/02/19/imperfection/", source: Jaz, minutes: 12, why: "A real account of the hardest case, from 2025. Bluesky deliberately throws away part of the work."}
  - {kind: code, title: The For You feed algorithm on X, url: "https://github.com/xai-org/x-algorithm", source: xAI, minutes: 25, why: "The public code of a large feed. The README explains the parts from candidates to ranking."}
  - {kind: video, title: "Scaling Instagram Infrastructure", url: "https://www.youtube.com/watch?v=hnpzNAPiC0E", source: InfoQ, minutes: 51, why: "Lisa Guo on how Instagram scales across several data centres."}
interview:
  - q: Someone with 50 million followers posts. What happens in your design?
    level: advanced
    a: Nothing is distributed. The post is saved once, in the author's own list, and this list is kept in several copies in the cache. When a follower opens their feed, it's merged with the few famous accounts they follow. Above a certain number of followers, an account counts as famous, for example 100,000. The threshold is a trade-off between the effort of writing and of reading, so I'd make it adjustable and measure it.
  - q: How do you page through a ranked feed without repeating anything?
    level: advanced
    a: With a cursor on the time or on the rank and the ID, never with a page number, because new entries come in at the top all the time. If the ranking is newly calculated on every request, even that isn't enough. Then I calculate a longer list once per visit, say 500 entries, keep it for a few minutes under a session ID, and page through that. New posts are announced at the top and only sorted in when the user wants it.
---
Mia follows 300 people. She opens the app. Within a fifth of a second, the latest posts of those 300 should be there, sorted.

Now there are two kinds of newspaper.

One **prints** a personal copy for everybody at night and puts it in the letterbox. In the morning, you only have to pick it up. The other writes nothing in advance: you come into the office, and somebody collects **your** articles for you while you wait.

The whole design is about the choice between these two.

## The numbers

200 million people a day, and each opens the feed 10 times. One in ten posts something. On average everyone has 200 followers.

- **Reading:** 2 billion a day ≈ 23,000 per second, at the peak perhaps 60,000.
- **Posting:** 20 million a day ≈ 230 per second.

A hundred times as much reading as writing. You'd think: work it out **when posting**, since it happens so rarely.

:::slides
title: Two ways to a feed
nodes:
  a: user 0,1.5 Author
  s: service 3.8,1.5 Post
  p: db 7.4,0 Posts
  f: cache 7.4,3 Feeds | one list each
  m: client 11.4,1.5 Mia
frames:
  - title: "Distribute when posting"
    text: The author posts. The ID of the post is written into the lists of all 200 followers. That's called fan-out on write.
    links: ["a ~> s", "s -> p: save", "s ~> f: 200 × ID"]
  - title: "Reading is a gift"
    text: Mia's list is finished. One access, then fetch the contents for 20 IDs. A few milliseconds.
    links: ["m ~> f: my list", "f ~> m"]
  - title: "Or collect when reading"
    text: "On posting, only save it. When Mia opens the app: the latest posts of 300 people, merged and sorted. That's fan-out on read."
    links: ["a -> s", "s -> p", "m ~> p: 300 × latest?"]
  - title: "Someone famous"
    text: "50 million followers. Distributing would mean 50 million writes for **one** post. It'd take minutes, and the reply would arrive before the post."
    links: ["a ~> s", "s ~> f: 50 million ×"]
    hot: [f]
:::

:::quiz
questions:
  - q: "230 posts a second, 200 followers each. How many list entries are written per second when distributing?"
    options: ["230", "About 4,600", "About 4.6 million", "About 46,000"]
    answer: 4
    why: "230 × 200. A lot, but feasible, because each is tiny and they can go in batches. The average isn't the problem, but the outliers are."
  - q: "Why does collecting when reading become slow for people who follow thousands of accounts?"
    options: ["The posts are longer", "For each view, the lists of all these accounts have to be asked and merged, and the slowest one decides", "They post more", "The network is slower"]
    answer: 2
    why: "You know this as the long tail. 3,000 questions, one of which is always slow."
:::

## Both

You don't have to decide for everybody.

:::compare
title: Who's treated how?
tabs:
  - label: Ordinary people
    text: |
      Under, say, 100,000 followers: **distribute**. The effort is bearable, and it makes reading fast.
  - label: The famous
    text: |
      Above that: **don't distribute**. Their latest posts are kept in many copies in the cache. When Mia reads, the two or three famous people she follows are mixed in.
  - label: Sleepers
    text: |
      Somebody hasn't been here for 30 days. **Distribute nothing.** If they come back, their feed is put together once. This often saves half of all the writes.
:::

The third point is easily overlooked, although it's the most effective. Most accounts on a large network are inactive.

## Only IDs, and not many

In Mia's list are no posts but only their numbers, for the last 800, say. No one scrolls further than that, and whoever does gets the older ones collected.

That has two pleasant consequences. If somebody deletes a post, you delete it in **one** place. When the feed is displayed, its content is missing, and it's skipped. You don't have to search through 200 lists. And if a feed is lost, it's put together again. It's only a prepared intermediate result and not the truth.

:::order
prompt: "Mia opens the app. In which order?"
items:
  - Fetch her prepared list of IDs
  - Mix in the latest posts of the famous people she follows
  - Filter out what's blocked, muted or already seen
  - Rank by what's likely to interest her
  - Fetch the contents and counts for the first 20
why: "Filtering before ranking saves calculating, and contents are only fetched for what's really shown."
:::

Hardly any feed today is sorted by time alone. A model estimates for each post how likely Mia is to read, like or hide it. Besides, there are posts from strangers that might suit her. That's a separate design, and you'll find it in *The For You timeline*.

## Paging in a list that's alive

While Mia's scrolling, new posts come in at the top. With "page 2" she'd see some twice (you know this from the lesson on APIs). So use a bookmark: "everything older than this".

And don't insert anything while she's reading. A small button, "12 new posts", is better than text that jumps away under her thumb.

## Good enough

:::note
kind: example
title: Throwing work away on purpose
text: "At Bluesky, a few accounts follow hundreds of thousands of others. Their lists were written to so often that they slowed everybody down. The solution, published in 2025: whoever follows more than a certain number simply no longer gets some of the posts into their list, at random. With so many, nobody notices that some are missing. Other people's feeds became faster."
:::

This is a pattern for experienced designers. **Ask what happens if something's missing.** In a bank statement, a missing row is a scandal. In a feed with 10,000 entries a day, it's nothing.

:::sort
prompt: How bad is it?
buckets: [Bearable, Not acceptable]
items:
  - {text: "A post appears for some followers 10 seconds later", into: Bearable, why: "Nobody knows when it was written."}
  - {text: "Your own post doesn't appear for you", into: Not acceptable, why: "People post it again. So your own ones are always mixed in directly."}
  - {text: "The like count is 1,203 instead of 1,207", into: Bearable, why: "In a moment it'll be different anyway."}
  - {text: "A post from someone you've blocked is shown", into: Not acceptable, why: "That's about safety. It's filtered on every read, however the list came about."}
:::

:::think
prompt: |
  Mia unfollows someone. And she follows someone new. What has to happen to her prepared feed, and how quickly?
answer: |
  **Unfollow.** The posts of this person are already in her list. Searching through and tidying up would be possible, but unnecessary: when reading, you filter anyway, and "do I still follow this person?" is simply one more filter. It takes effect at once, and no list has to be touched. The old entries disappear by themselves as new ones come in.

  **Follow.** Now the opposite is true: the older posts are missing, and only new ones will be distributed. Mia expects to see something straight away. So fetch the last 20 or so from this person, and merge them into her list by time. That can happen in the background and take a second or two.

  You see the pattern: **removing is best done when reading, adding when writing.** And if somebody follows 100 people in one go at the start, don't merge 100 times but throw the list away and put it together from scratch once. That's always allowed, because it's only an intermediate result.
:::
