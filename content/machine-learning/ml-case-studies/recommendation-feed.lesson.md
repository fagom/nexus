---
title: "Case study: a video feed"
level: advanced
minutes: 16
summary: "Design the feed of a short-video app from the first question to operation. With numbers, a funnel, variety, reactions within seconds, and responsibility for what someone sees at 2 in the morning."
outcomes:
  - Turn an open task into requirements and numbers
  - Lay out sources, pre-ranking and ranking within a time budget
  - Put variety and trying out into the list on purpose
  - Recognise feedback loops and narrowing, and work against them
key_points:
  - Clarify first what "good" means. Then calculate how much time each stage gets.
  - Several sources, then a funnel that becomes more exact from stage to stage.
  - Reorder at the end, because ten good videos on the same topic aren't a good feed.
  - Three skipped videos should change the next page, not tomorrow's.
  - A few percent of places for trying out keep the data honest.
references:
  - {kind: article, title: "News Feed ranking, powered by machine learning", url: "https://engineering.fb.com/2021/01/26/core-infra/news-feed-ranking/", source: Meta, minutes: 12, why: "The stages of a real feed, described by the team."}
  - {kind: docs, title: "Our approach to explaining ranking", url: "https://transparency.meta.com/features/explaining-ranking/", source: Meta, minutes: 15, why: "Lists for each area which signals and predictions go into it. Useful for collecting ideas."}
  - {kind: article, title: "How does Twitter recommend tweets?", url: "https://bytebytego.com/guides/how-does-twitter-recommend-tweets", source: ByteByteGo, minutes: 4, why: "The published pipeline in one picture."}
  - {kind: paper, title: "Monolith: Real Time Recommendation System", url: "https://arxiv.org/abs/2209.07663", source: ByteDance, minutes: 30, why: "How a system learns from behaviour within minutes."}
interview:
  - q: How do you keep a feed from becoming more and more narrow?
    level: advanced
    a: "At several points. A few percent of places go to videos the model is unsure about, and are logged separately. A step after the ranking limits how many come from the same creator or topic. For training, I weight examples by how likely they were to be shown. And I measure it, so how many topics someone sees per week, and whether that number is falling. Without the measurement, you only notice it when people are bored."
  - q: Someone only sees sad videos, and all metrics are good. Is that the ranking's problem?
    level: staff
    a: "Yes. The ranking does what it was built for, and that's why it won't solve it by itself. For sensitive topics, I set limits outside the model, such as at most one in ten, and offers of help. I don't count watching to the end as a wish for these topics. And I include a long-term measure, such as whether people say in a survey that the time was well spent. It's a product decision, so I'd bring in people from safety and psychology."
---
Imran drives an auto in Bengaluru. Between two rides, they open a video app: someone restores a rusty scooter. They watch it to the end. A cricket clip, skipped. A man explains how a clutch works, **they watch it twice and send it to their brother.**

Imran never searched for anything. The app chose from 80 million videos. How do you build that?

## Ask first

"Design a recommendation feed" isn't a task yet. In five minutes, clear up what everything else depends on:

:::cards
title: Four questions and their consequences
items:
  - {front: "What's success?", back: "Not \"watch time\" alone, that rewards a trap. Say: **people come back after four weeks and find the time well spent.** For the model, you need a stand-in for that which is visible today."}
  - {front: "How many?", back: "40 million people a day, 10 pages each = 400 million requests. ÷ 86,400 = **4,600 a second**, about 15,000 in the evening."}
  - {front: "How fast?", back: "The next page must be there while someone is swiping. **200 ms**, and the app loads ahead."}
  - {front: "What's new?", back: "2 million videos a day. A video that's a week old is often no longer worth anything. So freshness is a requirement."}
:::

## The funnel, with a time budget

:::slides
title: 80 million → 10 in 200 milliseconds
nodes:
  a: dataset 0,1.5 80 million
  s: search 4.2,1.5 Sources | 35 ms
  p: model 8.4,1.5 Pre-rank | 15 ms
  r: gpu 12.6,1.5 Rank | 80 ms
  m: gateway 16.8,1.5 Mix | 5 ms
frames:
  - title: "Sources: miss nothing"
    text: "Five to eight searches in parallel. Together 1,500 videos. It's fine if unsuitable ones are among them, but what Imran would love **must** be there."
    links: ["a ~> s: 1,500"]
    hot: [s]
  - title: "Pre-ranking: leave out the hopeless"
    text: "A tiny model with a few features that are already in memory. The only question: which thousand can safely go?"
    links: ["s ~> p: 500"]
    hot: [p]
  - title: "Ranking: look closely"
    text: "Here the money is spent. Hundreds of features per video, several predictions: watches to the end, shares, skips, reports."
    links: ["p ~> r: 100 in order"]
    hot: [r]
  - title: "Mix: make a list"
    text: "Until now each video was judged on its own. Here for the first time it's about **the page**."
    links: ["r ~> m: 10"]
    hot: [m]
:::

That's 135 ms. The rest is for the network and for fetching features. **Every stage has a time limit and a plan B.** If a source doesn't answer in 35 ms, it goes on without it. If ranking fails, the pre-ranking's order applies. An OK feed beats an empty one.

:::quiz
questions:
  - q: "Why isn't one source enough, even if it's the best?"
    options: ["For reliability only", "Because one source is too slow", "Reasons for liking something are very different, such as taste, people followed, something new nearby, the last video", "Because the ranking needs at least five"]
    answer: 3
    why: "What no source finds, no ranking can put at the top. So sources with different blind spots."
  - q: "The pre-ranking throws out a video that the ranking would have put first. How do you notice?"
    options: ["Now and then rank all 1,500 with the strong model and compare", "Not at all", "By errors in the log", "By falling computing costs"]
    answer: 1
    why: "Offline, on a sample, there's time for that. The share of the top 10 that survived the pre-ranking is its most important metric."
:::

## A good ten

The ranking delivers the best for Imran:

> 1 engine · 2 carburettor · 3 clutch · 4 brakes · 5 scooter · 6 chain · 7 spark plug …

Six of them by the same creator. **Each choice is right, and the list is a catastrophe.** Nobody wants to see ten workshop videos in a row.

:::compare
title: How do you bring in variety?
tabs:
  - label: Fixed limits
    text: |
      At most 2 per creator and 3 per topic in 10. Quickly built, easily explained, a bit rough.

      Start with that.
  - label: Deduction for similarity
    text: |
      Choose one after another. Each time, deduct from the value how similar the video is to the ones already chosen:

      `value − λ × similarity to the most similar already chosen`

      It's called **MMR**. A single dial λ between "best" and "most varied".
  - label: Places for the unknown
    text: |
      1 or 2 of 10 places go to videos the model knows little about: new creators, a topic Imran has never seen.

      They cost a bit today. Without them, the app would never find out that Imran likes **woodcarving**.
:::

## Three skipped

At 9 p.m., Imran's daughter borrows the phone for ten minutes and watches horses. Imran gets it back. Horse, skip. Horse, skip. Horse, skip. **Six seconds.** If a fourth horse comes now, the app feels stupid.

So what just happened has to be in the features before the next page is computed:

:::order
prompt: From the skipped video to the changed page
items:
  - "The app sends 'skipped after 2 seconds'"
  - "The event lands in a stream"
  - "A job updates 'last 50 actions' in the online store"
  - "On the next request, sources and ranking read this list"
  - "Horses fall in value, workshops rise again"
why: "Aim for under ten seconds. The model stays the same, only its **inputs** are fresh. That's far easier than learning a model anew within minutes, and gives most of the effect."
:::

And because the app loads ahead: throw away pages that were loaded but not yet shown if something like that happens. Otherwise it reacts perfectly, only two pages too late.

## The model writes its own textbook

Every night, yesterday's logs become the next training. **What did people see? What yesterday's model chose.** If it shows Imran only workshops, the logs only contain reactions to workshops, and the next model is even surer.

This is called a **feedback loop**. What helps:

- The places for the unknown, clearly marked in the log. They're the only examples the model didn't choose itself.
- Log with each video how likely it was to be shown there. Rarely shown, and yet liked: count it more.
- Take out position, as always.

:::sort
prompt: What signal does this really give?
buckets: [Liked it, Unclear, Didn't like it]
items:
  - {text: "Watched twice and sent to their brother", into: Liked it, why: "Costs effort. It's the strongest sign there is."}
  - {text: "Watched a 6-second video to the end", into: Unclear, why: "Many short ones simply run through. Compare with how long others watch videos of this length."}
  - {text: "Skipped after 1 second", into: Didn't like it, why: "Quite clear, and there's a lot of it."}
  - {text: "Not seen, because the app was closed before", into: Unclear, why: "That isn't a no. It doesn't belong in the training as a negative example."}
  - {text: "Tapped \"not interested\"", into: Didn't like it, why: "Rare and very clear. Has to work immediately."}
:::

## 2 a.m.

Rohan is 19, and a relationship ended three weeks ago. One night, they watched a sad video to the end. The app noticed. It showed another one. And more.

Three weeks later, nine out of ten videos are about being alone. **Every part of this system is working as designed.** Watched to the end, high value, more of it.

That can't be repaired with a better model, because the model isn't mistaken. It takes decisions that stand **above** the value:

- A list of sensitive topics that are limited, no matter how high the score. At most one in ten, never two in a row.
- For these topics, watching to the end does **not** count as a wish.
- A visible way out: "Reset my feed". And for certain topics, offers of help.
- A measure for it: how narrow are feeds after three weeks? For how many people is a sensitive topic more than half?

:::video
youtube_id: QRis9HgyuR0
title: "Personalized Newsfeed system: ML System Design Interview with a Google Engineer"
channel: interviewing.io
minutes: 67
why: "A whole interview with feedback at the end. Stop after the question and first sketch your own design."
:::

:::think
prompt: |
  Design a feed for a learning app: short explanatory videos for pupils aged 12 to 16. What's success here? Go through the funnel and say what you'd do differently from Imran's app.
answer: |
  **Success** isn't watch time but **being able to do something**: does someone solve a task on the topic a week later? Stand-in for today: answered correctly in the small quiz after the video.

  **Sources:** what comes next in the subject (from a map of prerequisites), what someone got wrong last week and should repeat, what helped others at the same place. Popularity only for new pupils. The amount is small, perhaps 20,000 videos, so I can leave out the index and the pre-ranking.

  **Ranking:** predict "solves it afterwards" and "gives up". The best video isn't the one with the highest chance of solving, or it'd always be too easy. Aim for somewhere around 70 to 85%.

  **Mixing:** repetition and new things alternately, several explanations by different people.

  **Different from Imran's:**

  - **An end.** After 20 minutes: "Done for today." An endless feed is a mistake here.
  - Few personal data, no advertising, and parents and school can see what's stored. Depending on the country, stricter rules apply to minors.
  - Everything is checked before it appears. With 20,000 videos, that can be done.
:::
