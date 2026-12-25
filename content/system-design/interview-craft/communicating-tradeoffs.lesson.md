---
title: Putting trade-offs into words
level: intermediate
minutes: 13
summary: "\"It depends\" is the right answer, and it's worth nothing if you stop there. How to justify a decision so that others can follow it, in an interview and at work."
outcomes:
  - Express a decision in four sentences
  - React to an objection without giving in or getting stubborn
  - Record a decision so that it's still understandable in two years
key_points:
  - Two options, one yardstick, one choice, and what would change your mind.
  - Name the disadvantage of your own choice yourself, before somebody else does.
  - Say how much. "Slower" is an opinion, and "80 ms slower" is an argument.
  - An objection is information. Check it out loud.
references:
  - {kind: article, title: Design docs at Google, url: "https://www.industrialempathy.com/posts/design-docs-at-google/", source: Malte Ubl, minutes: 15, why: "Why the section on rejected alternatives is the most important one in any design."}
  - {kind: article, title: Architectural decision records, url: "https://adr.github.io/", source: ADR GitHub organization, minutes: 10, why: "Templates for recording decisions on a single page."}
  - {kind: article, title: How Figma's multiplayer technology works, url: "https://www.figma.com/blog/how-figmas-multiplayer-technology-works/", source: Figma, minutes: 25, why: "Read it as an example of style. Two well-known methods are rejected, with reasons that anyone can follow."}
interview:
  - q: '"Why not just use Kafka here?"'
    level: intermediate
    a: I'd say what Kafka would bring, namely many readers, a long history and very high throughput. Then I'd compare that with what we've got, 50 messages a second and a single receiver. For that, a table in the database that we already run is enough, and it saves us a second system that somebody has to operate. I'd change my mind if a second and third team wanted to read the same events, or if we had to be able to replay weeks of them. Then Kafka would be a good choice.
  - q: The interviewer isn't convinced by your choice. How do you react?
    level: intermediate
    a: First I make sure that I understand the objection, and repeat it in my own words. Then I think out loud about whether it changes anything. If yes, I change the design and say why. If no, I explain which assumption my choice rests on, and offer to look at what would happen if that assumption didn't hold. What I avoid is giving in immediately without a reason, because that shows I didn't have one in the first place.
---
You ask two doctors whether you should have an operation.

The first one says: *"Yes."*

The second says: *"There are two ways. With an operation you'd be pain-free after six weeks, with a small risk. With physiotherapy it takes six months, without that risk. Because you want to run a marathon in autumn, I'd advise the operation. If you had more time, I'd say the opposite."*

Whom do you trust more? The second **said the same thing**. But you were able to think along.

## Four sentences

:::slides
title: The shape of a good reason
nodes:
  o: note 0,1.5 1 Two options
  k: note 4.6,1.5 2 The yardstick
  w: note 9.2,1.5 3 The choice and its price
  c: note 13.8,1.5 4 What would change it
frames:
  - title: "Two options"
    text: "\"We could prepare the feed when posting, or put it together when reading.\""
    links: ["o ~> k"]
    hot: [o]
  - title: "The yardstick"
    text: "\"What matters here is how fast the app opens, and we read a hundred times as often as we write.\""
    links: ["k ~> w"]
    hot: [k]
  - title: "The choice and its price"
    text: "\"So prepare it. The price is that a post by someone with many followers triggers very many writes.\""
    links: ["w ~> c"]
    hot: [w]
  - title: "What would change it"
    text: "\"If we had many accounts with over 100,000 followers, I'd switch to the other way for those.\""
    links: ["c ..> o"]
    hot: [c]
:::

The third sentence requires courage. You're naming the weak point of your own idea. That doesn't make you weaker. Whoever names the disadvantage **before the other person does** shows that they've seen it, and takes the wind out of the objection.

The fourth is the one that nearly everybody forgets. It shows that you're not in love with your choice but have a reason for it.

:::quiz
questions:
  - q: "Which sentence is the best reason?"
    options: ["\"Everyone uses NoSQL for this.\"", "\"NoSQL scales better.\"", "\"I have good experience with NoSQL.\"", "\"We only ever read by customer number and write 30,000 a second. That's why I'm giving up joins and taking a key-value store.\""]
    answer: 4
    why: "It contains the need, a number and the price. The other three would fit any system, and so they say nothing about this one."
:::

## How much?

Adjectives are opinions. Numbers are arguments.

:::cards
title: Make it concrete
items:
  - {front: "\"That's slower.\"", back: "\"That costs one more round trip to the USA, so about 90 ms per save.\""}
  - {front: "\"That's expensive.\"", back: "\"Three copies instead of one, so about 4,000 a month more.\""}
  - {front: "\"That's complicated.\"", back: "\"We'd have to operate a second system, and nobody in the team knows it.\""}
  - {front: "\"That's unsafe.\"", back: "\"If the server dies in that second, we lose up to 5 seconds of clicks.\""}
:::

The last one is especially valuable. "We lose five seconds of clicks" can be **decided** by someone, for example the head of the product. "Unsafe" can't.

## When someone disagrees

*"I don't know … wouldn't that be a problem with the cache?"*

:::compare
title: Three reactions
tabs:
  - label: Give in
    text: |
      "Oh yes, right, then without the cache."

      So why was it there? The next question will be precisely that.
  - label: Dig in
    text: |
      "No, that's fine. That's how it's done."

      Possibly you're even right. But nobody wants to work with someone like that.
  - label: Check
    text: |
      "You mean that somebody sees an old price? Let me think … Yes, for up to 60 seconds. On the product page I'd accept that. At the checkout I wouldn't, so I'd read directly from the database there. Good point, I'll put it in."
:::

The third way takes 20 seconds longer. It shows you're listening, that you can think while someone's watching, and that the matter is more important to you than being right.

:::sort
prompt: Change your mind or stick with it?
buckets: [Reconsider, Stick with it kindly]
items:
  - {text: "\"By the way, there are also customers in China.\"", into: Reconsider, why: "New information. It would be strange if nothing changed."}
  - {text: "\"Google does it differently.\"", into: Stick with it kindly, why: "\"Google has other numbers. What would be the reason for us?\""}
  - {text: "\"What if both write at the same time?\"", into: Reconsider, why: "Go through it out loud. Either it's covered, or you've just found a hole."}
  - {text: "\"Hm, are you sure?\"", into: Stick with it kindly, why: "That's a question and not a counter-argument. Repeat the reason briefly, and ask what's bothering them."}
:::

## Weighing up without getting lost

Not every decision deserves four sentences. The name of a field: just decide. How data is divided up across a hundred machines: take your time. The question for sorting them is, **how hard is it to go back?**

:::order
prompt: How much discussion does it deserve? From little to a lot.
items:
  - "The name of an internal function"
  - "Which library for date formats"
  - "The structure of a public API"
  - "What the data is divided by"
why: "The first two you can change in an hour. The third is used by people you don't know. The last means moving terabytes."
:::

:::note
kind: tip
title: One page for later
text: "After an important decision, write one page: the situation, the options, the choice, the consequences. This is called an *architecture decision record*. In two years somebody will ask \"why on earth did they do that?\", and that somebody is often you. The most valuable part is what you did **not** choose, and why. It prevents the same discussion from being held for a third time."
:::

:::think
prompt: |
  Your boss wants to split the application into microservices. You think it's too early: 6 developers, one database, one release a day without problems. Formulate your answer in four sentences, and then a fifth in case the boss insists.
answer: |
  1. "We could divide it into services, or tidy up the application inside, with clear borders between the parts."
  2. "What matters to us at the moment is getting new things to customers quickly, with six people."
  3. "For this I'd do the second. Services would mean that we'd spend, at a guess, two to three months on operation, network errors and monitoring without a customer noticing anything. The price of my suggestion is that all parts continue to be released together."
  4. "If we become 25 people and teams get in each other's way when releasing, or if one part needs a completely different size of machine, I'd split it, and along those same borders."

  And the fifth: "If it's important to you, let's take one part out that really stands alone, such as creating PDFs. Then after six weeks we'll know what it costs us and decide the rest with real numbers."

  The fifth sentence isn't a defeat. It turns a matter of opinion into a small, reversible experiment. And perhaps the boss knows something you don't, such as that a company's about to be bought and three teams will be added. So ask beforehand: *"What's the reason you're thinking about it now?"* This one question often changes the entire conversation.
:::
