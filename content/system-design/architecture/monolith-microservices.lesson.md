---
title: Monolith or microservices
level: advanced
minutes: 15
summary: One program or forty? It's mostly a question of how many people are working on it, and much less one of load.
outcomes:
  - Give good and bad reasons for splitting
  - Draw boundaries that hold
  - Move out one piece without stopping the rest
key_points:
  - Microservices solve a problem between teams. If you've only got one team, you've probably not got the problem.
  - Clean boundaries within one program are worth more than bad ones between forty.
  - Whoever shares a database has not been separated.
  - Move out one piece at a time, and always keep the way back open.
references:
  - {kind: article, title: "Under deconstruction: the state of Shopify's monolith", url: "https://shopify.engineering/shopify-monolith", source: Shopify, minutes: 15, why: "A huge company that stayed with one program on purpose and put its boundaries inside it."}
  - {kind: video, title: "Mastering Chaos - A Netflix Guide to Microservices", url: "https://www.youtube.com/watch?v=CZ3wIuvmHeM", source: InfoQ, minutes: 53, why: "The other extreme, and everything that has to be there for it to work."}
  - {kind: article, title: "Pattern: saga", url: "https://microservices.io/patterns/data/saga.html", source: microservices.io, minutes: 8, why: "What you need as soon as a transaction would have to cross a service boundary. Read it before you split."}
interview:
  - q: A start-up with eight developers asks whether it should begin with microservices.
    level: advanced
    a: I'd advise against it. With eight people, one deployment is no obstacle, and they'd pay the costs of distribution from the first day, that is, network errors, no simple transactions and more to operate. Above all, they don't yet know their boundaries. In one program a wrong boundary is moved in an afternoon, and between services it takes months. I'd build one program with clearly separated modules, each with its own tables. Then one can be taken out later, if there's a reason for it.
  - q: How do you recognise a distributed monolith?
    level: advanced
    a: Several services have to be released together and in a certain order. A change to a feature touches four of them. Several write to the same tables. If one fails, all of them stand still. You then have the disadvantages of both worlds. I'd look at which services are always changed together and merge them again, because that's a sign that the boundary runs through the middle of something that belongs together.
---
A small restaurant has one kitchen. Four cooks, everybody sees everything, somebody calls out "salt!" and it comes flying.

With forty cooks this doesn't work any more. They're standing in each other's way. So you build several kitchens: one for starters, one for pastry. Now each can work in peace. In return, someone has to **carry plates back and forth**, and "salt!" becomes a delivery note.

Nobody builds eight kitchens for four cooks.

## What it's really about

It's often said that microservices "scale better". That's seldom the reason. You can run one program on a hundred servers too.

What doesn't scale is **people**. If 200 developers are releasing one program, everybody waits for everybody. One team's bug blocks another team's release. Splitting means that each team can work and release **without asking**.

:::compare
title: What you gain and what you pay
tabs:
  - label: One program
    text: |
      A call takes nanoseconds and can't get lost. One transaction covers everything. One place to look for errors.

      **It becomes difficult** when many teams want to release at the same time.
  - label: Many services
    text: |
      Each team releases when it wants. Different parts can grow separately and use different technology.

      **In return**, every call can fail, take time or arrive twice. There are no more simple transactions. And someone has to operate all of it.
  - label: Modular monolith
    text: |
      One program with walls inside. Each module has its own tables and an official entrance.

      **Often the best place to be.** The order of the big world, and the calm of the small one.
:::

:::sort
prompt: A good reason for a service of its own?
buckets: [Good reason, Not a reason]
items:
  - {text: "Six teams are waiting for each other with every release", into: Good reason, why: "That's precisely the problem it solves."}
  - {text: "Converting videos needs GPUs and everything else doesn't", into: Good reason, why: "Quite different machines and different rhythms."}
  - {text: "The code has become messy", into: Not a reason, why: "Afterwards it's messy *and* distributed. Tidy up first."}
  - {text: "Card data may only be touched by a few", into: Good reason, why: "A small, strictly guarded service makes audits much easier."}
  - {text: "Netflix does it", into: Not a reason, why: "Netflix has thousands of developers."}
:::

## Where does the boundary run?

The most expensive mistake is a wrong cut. A useful test: **what changes together belongs together.**

:::slides
title: The same shop, cut in two ways
nodes:
  a: service 0,0 Interface
  b: service 0,1.6 Logic
  c: service 0,3.2 Data
  x: service 8,0 Catalogue
  y: service 8,1.6 Orders
  z: service 8,3.2 Delivery
frames:
  - title: "Cut by technology"
    text: "\"Customers should be able to add a gift message.\" That affects the interface, the logic and the data. Three teams, three releases, one queue."
    links: ["a -> b", "b -> c"]
    hot: [a, b, c]
  - title: "Cut by subject"
    text: "The same request: it only affects orders. One team decides, builds and releases it."
    links: ["x -> y", "y -> z"]
    hot: [y]
  - title: "The database is part of it"
    text: If Delivery reads directly from the tables of Orders, that team can no longer rename a column without breaking something. Whoever shares tables isn't separated.
    links: ["z ..> y: reads the tables"]
    hot: [y, z]
  - title: "Through the official entrance"
    text: Delivery asks through the API, or listens to the event "order paid". What it looks like inside is nobody else's business.
    links: ["y ~> z: order paid"]
:::

:::quiz
questions:
  - q: "Four services always have to be released together. What does that tell you?"
    options: ["Four isn't enough", "The boundaries run through the middle of something that belongs together", "The deployment needs automating", "That's normal"]
    answer: 2
    why: "It's called a distributed monolith: all the effort of many services and none of the freedom. Merging them again is no disgrace."
  - q: "A page now needs calls to five services in a row, each at 99.9% and 20 ms. What have you got?"
    options: ["99.9% and 20 ms", "99.99%, because it's distributed", "About 99.5% and 100 ms", "It makes no difference"]
    answer: 3
    why: "In one program these were five function calls. Now the error rates and waiting times add up."
:::

## Moving out, one room at a time

Some day there's a good reason, and then the temptation is great to rewrite everything. **Don't do it.** Big rewrites take twice as long as planned, and during that time the old one stands still.

Instead, let the new thing grow around the old one until nothing is left of it, like a strangler fig around a tree.

:::order
prompt: How do you take one piece out of a large program?
items:
  - Draw the boundary inside the program first, with one official entrance
  - Give the module its own tables that nobody else touches
  - Build the service, and copy its data continuously
  - Send 1% of the calls to the service and compare the results
  - Increase step by step to 100%
  - Delete the old code
why: "After the first two steps you often find that the problem is already solved. And until the last step, going back is a switch and not a project."
:::

Which piece first? Not the most important one. Take something with few ties and a clear benefit, such as sending notifications. Your team has a lot to learn, and that goes better with something that's allowed to go wrong.

## What has to be there beforehand

:::cards
title: Do you have this?
items:
  - {front: "A new service is live within a day, with monitoring and logs.", back: "If it takes two weeks, people will pack new things into existing services, and soon you'll have three large lumps."}
  - {front: "You can follow a request through all the services.", back: "Without tracing, looking for errors becomes a tour of the departments."}
  - {front: "Every service has exactly one team.", back: "If it belongs to everybody, nobody's there when it breaks at night."}
  - {front: "Every call has timeouts, retries and a plan for failure.", back: "What was a function is now a network. The lesson on that was no exercise."}
:::

:::note
kind: insight
title: The way back is allowed
text: "Several well-known companies have merged services again, including a team at Amazon Prime Video, which in 2023 moved one monitoring tool from many small parts into one process and said it saved around 90% of the cost. It wasn't a verdict on microservices. That job consisted of passing large amounts of data from step to step, and that's cheapest within one memory."
:::

:::video
youtube_id: qYhRvH9tJKw
title: "What is a MICROSERVICE ARCHITECTURE and what are its advantages?"
channel: Gaurav Sen
minutes: 8
why: "Goes through the arguments of both sides one after another, the way an interviewer would like to hear them."
:::

:::think
prompt: |
  A company with 60 developers has a ten-year-old program. Every release takes two days, because everything has to be tested, and there's one every three weeks. Management has decided: "microservices, in 12 months". What do you suggest?
answer: |
  Ask what's to get better. Probably: "we want to release every day without fear". For that, a large part of the solution has nothing to do with services: automatic tests, one-click deployment, release to a few users first, switches for new features. Shopify releases a huge program many times a day. That could take effect within three months and is needed anyway, because forty services with two days of manual testing would be a catastrophe.

  At the same time, draw boundaries inside the program: who owns what, which module may call which, and a check that prevents violations. That shows where the real joints are.

  After that, take out one or two pieces for which there's a clear reason, and measure whether the teams concerned get faster. So I'd replace the target "microservices in 12 months" with "every team can release daily in 12 months". How many services come out of it is a result and not a goal.
:::
