---
title: The design interview, step by step
level: beginner
minutes: 15
summary: 45 minutes, an empty board and "design Twitter". A route that holds even when you're nervous, and what the person opposite is really looking for.
outcomes:
  - Divide 45 minutes into six steps
  - Ask questions that really change the design
  - Notice when you're getting lost, and find your way back
key_points:
  - The task is vague on purpose. The first minutes belong to questions and not to drawing.
  - First one simple, complete path from the user to the data. Only then go deep.
  - Say what you're thinking. A silent, brilliant design can't be assessed.
  - There's no perfect answer. What's being assessed is how you weigh things up.
references:
  - {kind: article, title: Delivery framework, url: "https://www.hellointerview.com/learn/system-design/in-a-hurry/delivery", source: Hello Interview, minutes: 15, why: "Written by former interviewers. Shows how much time each part may take."}
  - {kind: article, title: A senior engineer's guide to the system design interview, url: "https://interviewing.io/guides/system-design-interview", source: interviewing.io, minutes: 60, why: "Thorough, and with practice tasks that are discussed step by step."}
  - {kind: code, title: System design primer, url: "https://github.com/donnemartin/system-design-primer", source: Donne Martin, minutes: 60, why: "A reference work with sketches and sample solutions. Good for looking things up, less for memorising."}
  - {kind: video, title: "System Design Interview – Step By Step Guide", url: "https://www.youtube.com/watch?v=bUHFg8CZFws", source: System Design Interview, minutes: 83, why: "One task played through completely, namely counting views."}
interview:
  - q: The interviewer says "design Twitter". What are your first two minutes?
    level: beginner
    a: I don't draw anything yet. I say, "Twitter has many parts. I'd concentrate on posting and the home feed, and leave out search, messages and ads for now. Does that suit you?" Then I ask about size, how many people a day, and whether reading or writing dominates. And about what matters most, for instance whether a post may appear a few seconds late. I write the answers in a corner of the board, because I'll refer to them again later when making decisions.
  - q: What do you do if you don't know a technology that the interviewer mentions?
    level: beginner
    a: I say so. "I haven't worked with it. If I understand correctly, it's a kind of X. Is that right?" Then I describe the property I need, for example ordered storage with quick lookup by key. That's more convincing than guessing, because what's being tested is whether I understand the problem. Pretending is noticed at the first follow-up question.
---
Someone rings an architect: "Build me a house."

A bad one begins to draw. A good one asks: *For how many people? Where? How long do you want to live in it? Is there anyone who can't climb stairs?*

A design interview is this telephone call. "Design Twitter" is **intentionally** incomplete. People want to see whether you ask.

## The route

:::slides
title: 45 minutes
nodes:
  a: note 0,0 1 Clarify | 5 min
  b: note 5.2,0 2 Estimate | 3 min
  c: note 10.4,0 3 Interface and data | 5 min
  d: note 0,3 4 The simple picture | 10 min
  e: note 5.2,3 5 Go deep | 15 min
  f: note 10.4,3 6 Look back | 5 min
frames:
  - title: "What exactly?"
    text: What should it be able to do, what not? What matters most? Write down three to five points and agree on them.
    links: ["a ~> b"]
    hot: [a]
  - title: "How much?"
    text: Two or three numbers which decide something. Not ten.
    links: ["b ~> c"]
    hot: [b]
  - title: "What goes in, what comes out?"
    text: Three or four calls. What does a row in the database look like? This makes everything after it concrete.
    links: ["c ~> d"]
    hot: [c]
  - title: "Once all the way through"
    text: Boxes and arrows, from user to storage and back. Simple. **It must work before it may become clever.**
    links: ["d ~> e"]
    hot: [d]
  - title: "Now where it's hard"
    text: "One or two places. Suggest one: \"The most interesting thing here is the feed of famous people. Shall I start there?\""
    links: ["e ~> f"]
    hot: [e]
  - title: "What if?"
    text: What breaks first? How would you notice it? What would you do next with more time?
    links: ["a -> f"]
    hot: [f]
:::

The times are a guide and not a law. The two missing minutes are for saying hello. But if you're still estimating after 20 minutes, something's wrong.

:::quiz
questions:
  - q: "After four minutes, you've got an idea for an ingenious cache. The simple picture isn't on the board yet. What do you do?"
    options: ["Explain the cache in detail, before you forget it", "Forget the idea", "Write \"cache?\" in the corner, and first draw the simple path to the end", "Ask whether caches are allowed"]
    answer: 3
    why: "A brilliant detail in a design that isn't complete is worth little. Parking ideas in a corner looks tidy, and you'll come back to it."
:::

## Questions worth asking

Not every question is a good one. A good one has **two answers that lead to two different designs.**

:::sort
prompt: Good question, or a waste of time?
buckets: [Good question, Waste of time]
items:
  - {text: "\"May a post appear a few seconds late?\"", into: Good question, why: "It decides on copies, caches and queues."}
  - {text: "\"Which programming language do we use?\"", into: Waste of time, why: "It hardly changes anything in the picture."}
  - {text: "\"Are there people with millions of followers?\"", into: Good question, why: "The whole feed depends on it."}
  - {text: "\"Should it be scalable?\"", into: Waste of time, why: "The answer is always yes. Better: \"how many people a day?\""}
:::

And if the answer is "you decide", then decide out loud: *"I'll assume 100 million a day. If it were 100,000, I'd do it more simply."*

## Thinking out loud

The person opposite can't look into your head. If you're silent for three minutes and then draw something great, they've got nothing to write down.

:::compare
title: The same decision, said in three ways
tabs:
  - label: Silent
    text: |
      *(draws a box labelled "Cassandra")*
  - label: Buzzword
    text: |
      "I'll take Cassandra here, because it's scalable."
  - label: Good
    text: |
      "We write 50,000 messages a second, and always read by conversation. Relationships between tables aren't needed. So a store sorted by key, such as Cassandra. What we give up are transactions across conversations, and we don't need those here."
:::

The third contains everything: a number, a reason, and **what it costs**. More about this in the lesson on trade-offs.

## If you get stuck

:::cards
title: First aid
items:
  - {front: "\"I don't know what to do next.\"", back: "Go along the path of one request, out loud: \"Mia presses send. The request goes to … then …\". The gap shows itself."}
  - {front: "The interviewer asks: \"And if this server fails?\"", back: "That's not an attack, it's a **hint**. They're showing you where the points are. Go there."}
  - {front: "You notice that something earlier was wrong.", back: "Say so. \"I just see that this doesn't fit with the 50,000 writes. I'd change that.\" It's one of the best things you can do."}
  - {front: "Only five minutes left, and a lot's missing.", back: "\"I'd briefly say what I'd do with the rest.\" One sentence each. Better than half a detail."}
:::

:::order
prompt: What are the commonest reasons for a no? In order of frequency, as interviewers describe them.
items:
  - "Began drawing without clarifying anything"
  - "Never finished a complete picture"
  - "Named technologies without giving a reason"
  - "Ignored hints"
  - "Didn't know one particular technology"
why: "The order is a rule of thumb from many accounts and not a statistic. But the last place is certain. Hardly anyone fails because they didn't know Kafka."
:::

:::note
kind: tip
title: How to practise
text: "Not by reading sample solutions. Take a task from the case-studies module, set the clock to 40 minutes, and **speak out loud**, even alone. Then compare. After six or seven of these the route will be second nature, and your head is free for the actual problem. A friend who only asks \"why?\" is worth more than any book."
:::

:::think
prompt: |
  "Design a car park with an app that shows free spaces." You've got 40 minutes. Write down your first five questions and what each would change.
answer: |
  1. **One car park, or thousands in a city?** With one, a small server is enough, perhaps even on site. With thousands, I need a shared system with a map and search.

  2. **How do we know that a space is taken?** Sensors, cameras or only a barrier that counts? With the barrier I only know "41 free" and not *which*. That changes the entire data model.

  3. **Can people reserve a space?** If so, we have the problem of "sold exactly once", with an expiry time, as with concert tickets. If not, it's a pure display, and it may be a few seconds out of date.

  4. **Is payment included?** Then a provider, a ledger and idempotency are added. I'd suggest leaving it out at first.

  5. **What happens if the internet at the car park fails?** The barrier must open all the same. So part of the logic belongs on site.

  You see, none of them is about technology, and each splits the design in two. Numbers next: even 2,000 car parks with 500 spaces each, which change ten times a day, are only about 115 events a second. So this isn't a question of size. That insight alone, said out loud, saves you ten minutes of sharding.
:::
