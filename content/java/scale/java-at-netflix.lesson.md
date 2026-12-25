---
title: One kitchen, thousands of diners
level: advanced
minutes: 10
summary: "TV, phone, games console: each wants something different, all come from the same kitchen. How Netflix builds its Java services, what a JDK upgrade brought them, and which of it applies to a team of five."
outcomes:
  - Explain federated GraphQL in front of Java services
  - Say what a platform team does
  - Judge the benefit of a JDK upgrade
  - Decide what you don't adopt
key_points:
  - Clients ask for exactly what they need, one schema, many owners.
  - The simplest way must be the right one. That's what a platform team is for.
  - An upgrade of the JDK can pay for itself in CPU.
  - New features are measured and not believed.
  - Copy the reasons, not the architecture.
references:
  - {kind: article, title: "How Netflix Really Uses Java", url: "https://www.infoq.com/news/2023/10/java-at-netflix-bakker/", source: InfoQ, minutes: 5, why: "Report on the 2023 talk that the numbers here come from."}
  - {kind: article, title: "Bending Pause Times to Your Will with Generational ZGC", url: "https://inside.java/2024/03/06/generational-zgc-netflix", source: "Netflix, inside.java", minutes: 10, why: "Why they changed the default collector, with a link to the full text."}
  - {kind: docs, title: "JEP 439: Generational ZGC", url: "https://openjdk.org/jeps/439", source: OpenJDK, minutes: 15, why: "The technology behind it."}
  - {kind: docs, title: "JEP 444: Virtual Threads", url: "https://openjdk.org/jeps/444", source: OpenJDK, minutes: 20, why: "Why simple blocking code can replace reactive code."}
interview:
  - q: Why does Netflix use GraphQL instead of REST for its apps?
    level: intermediate
    a: "Very different devices need different data for the same screen. With REST you either make an endpoint per device or many calls. With GraphQL the client describes what it needs, and with federation each team owns its part of the schema in its own service, the gateway puts it together. Between the services they use gRPC. For a single web app, that would mostly be too much."
  - q: What do you learn from such a case study, and what don't you?
    level: advanced
    a: "Reasons and measurements transfer, for example that a JDK upgrade saved CPU without changing code. The architecture doesn't, because it solves an organisational problem with hundreds of teams. I ask which problem they had, whether I've got it too, and what it costs me. And I check the date, large companies rebuild all the time."
---
A kitchen cooks for thousands of guests. The child wants only rice. The diabetic diner no sugar. The food blogger everything, with a photo. If there were only three set menus, most would get too much or the wrong thing.

Netflix has the same problem with **devices**. The TV shows large pictures and rows, the phone a small list, the console something in between. All from the same data.

*(The numbers come from a talk in 2023 and a report in 2024. Details will have changed since then.)*

## One order, many cooks

:::slides
title: From the TV to the data
nodes:
  t: client 0,0 TV
  p: client 0,2.8 Phone
  g: gateway 4.6,1.4 GraphQL gateway | federated
  a: service 9.6,0 Films | team A
  b: service 9.6,1.4 Artwork | team B
  c: service 9.6,2.8 Recommendations | team C
frames:
  - title: "The client says what it wants"
    text: "TV: title, large picture, 40 rows. Phone: title, small picture, 10 rows. One question each, and exactly the right answer."
    links: ["t ~> g", "p ~> g"]
    hot: [g]
  - title: "The gateway shares it out"
    text: "It knows who owns which part of the schema: titles from A, pictures from B, the order from C."
    links: ["g ~> a", "g ~> b", "g ~> c"]
    hot: [a, b, c]
  - title: "Federated"
    text: "There isn't one team that owns the whole schema. Each adds its fields in its **own** service, and the gateway composes them."
    links: ["t -> g", "p -> g", "g -> a", "g -> b", "g -> c"]
    hot: [g]
:::

Behind it are Java services with Spring Boot, which talk to one another via gRPC. No secret technology. In 2023 it was about **2,800 Java applications** and some 1,500 libraries of their own.

It wasn't always like this. Before, each screen had its own script on a central server, with a lot of reactive code (RxJava). It worked, but was difficult to read and to debug.

:::quiz
questions:
  - q: "Which problem does **federation** solve above all?"
    options: ["Speed", "Security", "Memory", "Organisation: hundreds of teams can work on one schema without waiting for each other"]
    answer: 4
    why: "If you've got one team, you don't have the problem. Then a single server is simpler."
  - q: "2,800 applications. Who makes sure that a security update gets into all of them?"
    options: ["A platform team: common base, common build, automatic pull requests", "Each team by itself", "Nobody", "The vendor"]
    answer: 1
    why: "The freedom of the teams only works because there's a common floor under it."
:::

## The upgrade that paid for itself

From Java 8 to 17: about **20% less CPU**, mainly because of the improved G1. Without rewriting the applications.

:::bars
title: The same work, relative CPU
unit: "%"
caption: "According to the 2023 talk. With thousands of machines, 20% is a great deal of money."
items:
  - {label: "Java 8", value: 100}
  - {label: "Java 17", value: 80}
:::

Later, with JDK 21, came the change of the default collector from G1 to **Generational ZGC**. In 2024, more than half of the critical streaming services were running with it. The reason was the pauses: if a service pauses for 200 ms, its callers run into their time limits, repeat, and create extra load.

And with virtual threads, they were careful: "not a free lunch", so switched on where measurements showed a benefit, and not everywhere at once.

:::sort
prompt: How did they proceed?
buckets: [Common default, Measured per service]
items:
  - {text: "The version of the JDK", into: Common default, why: "Supporting five versions at the same time is expensive."}
  - {text: "Generational ZGC", into: Common default, why: "After it had proved itself in many. Whoever has a reason may deviate."}
  - {text: "Virtual threads", into: Measured per service, why: "The effect depends greatly on what the service does."}
  - {text: "Spring Boot with their own additions", into: Common default, why: "Logging, metrics, security are already in it."}
:::

## The paved road

:::compare
title: What a platform team delivers
tabs:
  - label: A starting point
    text: |
      A new service in ten minutes: with logs, metrics, traces, login, deployment. Whoever takes the paved road gets everything for free.
  - label: Freedom with a price
    text: |
      You may leave the road. But then you look after it all yourself. Most stay, and not because they've got to.
  - label: Changes for all
    text: |
      When the base improves, it improves 2,800 times. Automatic pull requests, tests, step by step.
:::

:::order
prompt: "Introduce something new for many services"
items:
  - "Try it in a few services that would benefit most"
  - "Measure under real load, against the old one"
  - "Write down the traps"
  - "Make it the default for new services"
  - "Convert the old ones automatically"
  - "Remove the old way"
why: "The last step is forgotten most often. Then there are two ways for years, and everybody has to know both."
:::

:::note
kind: warning
title: "You aren't Netflix"
text: "2,800 applications are an answer to hundreds of teams and hundreds of millions of viewers. With five people, one well-structured application is the better architecture. What does transfer: a current JDK, one common template, simple blocking code, and measuring before switching something on."
:::

:::cards
title: What you can do on Monday
items:
  - {front: "Which JDK are we running?", back: "If it's older than 21: plan the upgrade. It's the cheapest performance measure there is."}
  - {front: "How long does a new service take?", back: "If more than a day: write a template."}
  - {front: "What do we have twice?", back: "Two logging formats, three HTTP clients. Agree on one."}
:::

:::video
youtube_id: ucJTPda_zx0
title: "How Netflix Uses Java - 2026 Edition"
channel: Java
minutes: 53
why: "The current state, directly from the platform team. Compare it with the numbers from 2023 here."
:::

:::think
prompt: |
  Your start-up has 8 developers, one Spring Boot application on Java 17, a web app and a mobile app. In the meeting somebody says: "Netflix does GraphQL federation with microservices. We should too." What do you answer, and what would you take from Netflix instead?
answer: |
  Ask first: **which problem are we solving?**

  - "The mobile app loads too much." Then a leaner endpoint for this one screen. An afternoon.
  - "We get in each other's way in the code." With 8 people? Then clearer modules within the application, by subject.
  - "It's modern." That's not a problem.

  What federation would cost us: a gateway that somebody operates, a schema that's composed, distributed traces, five deployments instead of one, network errors where there used to be method calls. With 8 people, perhaps a third of the working time goes on that.

  What I'd take over:

  1. **Java 17 → 25.** Netflix's 20% came from an upgrade, and not from GraphQL. For us it's perhaps a week.
  2. **A paved road in miniature**: a template with logs, metrics, traces and tests, so that the second service, if it comes, doesn't start from zero.
  3. **Measuring first.** They tried virtual threads and ZGC, instead of switching them on because of a blog article.
  4. **The courage to simplify.** They got rid of their complicated reactive layer once there was something simpler. Hardly anybody tells that part of the story.
:::
