---
title: The For You timeline
level: staff
minutes: 17
summary: From half a billion posts to the twenty you see. A pipeline of simple stages, and the question of what you're actually optimising for.
outcomes:
  - Name the stages of a ranked feed and say what each is for
  - Explain how posts from strangers are found
  - Discuss what a points formula does to people
key_points:
  - "The way is always the same, namely collect candidates, filter, rate, mix and display."
  - Two towers turn people and posts into points in space. What's close together fits together.
  - The rating predicts many individual actions, including the bad ones, such as "hide".
  - Every stage has a deadline and a simpler replacement.
references:
  - {kind: code, title: The For You feed algorithm on X, url: "https://github.com/xai-org/x-algorithm", source: xAI, minutes: 30, why: "The real thing, publicly. The README describes each stage by name, from Thunder to Phoenix."}
  - {kind: code, title: The algorithm, url: "https://github.com/twitter/the-algorithm", source: Twitter, minutes: 25, why: "The previous version from 2023. Comparing the two shows how much hand-made logic has disappeared."}
  - {kind: article, title: "When imperfect systems are good, actually", url: "https://jazco.dev/2025/02/19/imperfection/", source: Jaz, minutes: 12, why: "The other half of the problem, the feed of the accounts you follow, at Bluesky."}
interview:
  - q: Why do you predict many actions instead of one number for "interest"?
    level: staff
    a: Because actions mean different things. A like, a long read and an angry comment are all "engagement", but not equally good for the person or for us. If the model predicts each one separately, I can weight them, and give "hide" or "report" a strongly negative weight. If the company wants to change its aim, only the weights change, and the model stays the same. With a single number, this decision would be buried in the training data, and nobody could discuss it.
  - q: The ranking model is down. What do people see?
    level: staff
    a: Not an empty page. The stage has a time limit, and if it's exceeded, a simple formula takes over, based on recency, popularity and how often the person interacts with the author. If the candidates from strangers are missing as well, only the posts of those they follow are shown, sorted by time. It's a worse feed, but a working one. I practise this regularly with a small share of the traffic, and count how often it happens unintentionally.
---
You come home, and a friend has put twenty newspaper cuttings on the table. They read **half a billion** articles today and picked out these twenty for you.

How would they do that? Certainly not by reading each one and thinking about you. They'd first roughly gather a pile that might suit you, throw out what you already know, take a closer look at the rest, and make sure that it isn't all about the same thing.

That's precisely how a *For You* feed works.

## The pipeline

:::slides
title: From half a billion to twenty
nodes:
  u: user 0,1.5 Mia
  a: cache 3.6,0 From those she follows
  b: vectordb 3.6,3 From strangers
  f: guardrail 7.2,1.5 Filter
  r: model 10.4,1.5 Rate
  m: service 13.6,1.5 Mix
frames:
  - title: "Who's asking?"
    text: Mia opens the app. What has she looked at lately, whom does she follow, whom has she blocked? This is fetched once and used in every stage.
    links: ["u ~> a", "u ~> b"]
  - title: "Collect candidates"
    text: "Half from people she follows, half from strangers. Together perhaps 1,500. **Half a billion is never rated.** That would be hopeless."
    links: ["a ~> f: ~750", "b ~> f: ~750"]
  - title: "Filter"
    text: Already seen, deleted, blocked, muted, too old. Everything that must never appear goes out before it costs computing time.
    links: ["f ~> r: ~1,000"]
  - title: "Rate"
    text: A large model estimates for each post what Mia would do with it. This is the expensive stage, which is why only a thousand get this far.
    links: ["r ~> m: points"]
  - title: "Mix and display"
    text: Not five from the same author in a row. A last check for prohibited things. Then 20 go to Mia, and it's noted that she's seen them.
    links: ["m ~> u: 20 posts"]
:::

All that in a few hundred milliseconds. You know the pattern from the search engine: **from cheap to expensive, from many to few.** (The numbers here are examples. The order of magnitude is typical.)

## Those you follow

In the lesson on the news feed, you distributed posts into prepared lists when someone posted. There's another way, if memory is cheap enough: keep **all posts of the last few days in memory**, sorted by author.

If Mia follows 500 people, take the latest from each of the 500 short lists. That takes about a millisecond. Nothing has to be distributed, and a star with a hundred million followers is no special case. X describes such a component, called *Thunder*, in its published code.

## The strangers

More difficult: which of half a billion posts from strangers would suit Mia?

:::compare
title: Two towers
tabs:
  - label: The idea
    text: |
      Two models. One turns **Mia** (what has she liked lately?) into a point in space. The other turns each **post** into a point in the same space.

      They were trained so that people lie near the posts they like.
  - label: The trick
    text: |
      The points of the posts can be calculated **beforehand**, once each. When Mia comes, only her point is calculated, and then you search for the nearest ones.

      A vector index finds the nearest thousand among hundreds of millions in a few milliseconds.
  - label: The limit
    text: |
      The two towers never see each other. So the model can't notice that *this* post contradicts *precisely what Mia read yesterday*.

      Good enough for a rough selection. The accurate comparison comes later.
:::

:::quiz
questions:
  - q: "Why isn't the large, accurate model used for selecting the candidates straight away?"
    options: ["It's worse", "It isn't allowed", "It would have to calculate anew for each pair of person and post. With half a billion posts per request, that's impossible", "It only knows friends"]
    answer: 3
    why: "The two towers work because one half can be calculated in advance. With the accurate model, nothing can be calculated beforehand, so it only gets the best thousand."
:::

## What's a good post?

Now the most important stage. The model doesn't say "7 out of 10". It predicts many **individual actions**:

| Mia will … | Probability | Weight (an example) |
|---|---|---|
| like it | 12% | +1 |
| reply | 3% | +10 |
| spend over 20 seconds with it | 25% | +2 |
| hide it | 2% | −40 |
| report it | 0.1% | −300 |

Multiply, add up, done: 0.12 + 0.30 + 0.50 − 0.80 − 0.30 = −0.18. This post won't be shown, **although** Mia would probably engage with it.

And here you leave engineering. **The weights are a decision about what's good for people.** If replies count a great deal, arguments win, because nothing gets as many replies as something outrageous. If only viewing time counts, whatever you can't look away from wins.

:::note
kind: warning
title: Whoever chooses the weights chooses the content
text: "The system finds with astonishing reliability what you reward it for, and not what you meant. So measure more than clicks. Are people still here after three months? What do they say when you ask them directly whether the time was well spent? Many large services have such surveys, and use the answers as one of the predicted actions."
:::

:::sort
prompt: How would you weight this action?
buckets: [Positive, Negative, Careful]
items:
  - {text: "Shares it with a friend by direct message", into: Positive, why: "One of the most honest signals. You don't do that with rubbish."}
  - {text: "Blocks the author", into: Negative, why: "Strongly. One of these outweighs many likes."}
  - {text: "Writes a reply", into: Careful, why: "Could be thanks or an insult."}
  - {text: "Watches for a long time", into: Careful, why: "People also look at accidents for a long time."}
:::

## Not the same thing twenty times

If you simply took the twenty highest scores, you'd often get five from the same author or eight on the same topic. Each would be good in itself, and together they'd be dull. So afterwards: every further post by the same author gets fewer points. Something new is mixed in deliberately, as otherwise the system will only ever learn about what it already shows.

:::order
prompt: "The clock's ticking. 300 ms are up and the rating is stuck. What falls away first?"
items:
  - "Extras, such as the reason \"because you follow X\""
  - "Candidates from strangers"
  - "The large model, replaced by a simple formula"
  - "All ranking. Simply show the latest from those she follows"
why: "Every level is a worse feed, but it's a feed. Each stage needs a deadline and a replacement prepared beforehand."
:::

:::cards
title: Difficult questions, briefly
items:
  - {front: "Mia is brand new.", back: "Nothing is known. Ask for interests, show what's popular where she lives, and learn from the first ten taps."}
  - {front: "A new author without followers", back: "Never gets a chance if only what's proven is shown. So test each new post with a few hundred people."}
  - {front: "Mia clicks on an accident once.", back: "Don't draw conclusions from one tap. And give her a button, \"less of this\", that really has an effect."}
  - {front: "She'd rather have the old order.", back: "Offer it, \"Following\", sorted by time. In the EU, large platforms have to offer a feed without profiling."}
:::

:::think
prompt: |
  After a change to the weights, the time spent in the app rises by 8%. The team wants to celebrate. Which questions do you ask first?
answer: |
  **More of what?** Eight per cent more time may mean that people find better things, or that they have to scroll further to find something good. So look at posts read per minute, at likes and shares per hundred posts displayed, and at "hide" and "report". If those last two have risen, it's not a success.

  **Who?** An average hides a lot. Perhaps a small group is now spending hours, while the majority stays for less time. Are there young people among them, in the middle of the night? That's exactly where an increase would be a warning and not a celebration.

  **For how long?** Many changes work for two weeks because they're new. Keep a small group on the old version for three months, and compare how many are still there in the end. It's not uncommon for more time today to mean fewer people tomorrow.

  **At whose expense?** Which content has won? Take a hundred posts that now appear far more often, and read them yourself. This simple step takes one hour, and hardly anyone does it. If after reading you aren't proud of what your system is recommending, the 8% are a number to be ashamed of.
:::
