---
title: Many teams, one frontend
level: staff
minutes: 12
summary: When 80 people build on one page, code is no longer the bottleneck, coordination is. A tidy monolith, a monorepo, or micro-frontends, and why the last one is usually too early.
outcomes:
  - Name the real reason for dividing up a frontend
  - Compare the ways of splitting, with their price
  - Move an old frontend over step by step
key_points:
  - Micro-frontends solve a problem of organisation, not of technology.
  - Users pay with load time and inconsistencies.
  - First clear borders within one repository. That's enough for most.
  - Cut by business area, never by layer.
references:
  - {kind: article, title: Micro Frontends, url: "https://martinfowler.com/articles/micro-frontends.html", source: "Cam Jackson, martinfowler.com", minutes: 38, why: "The standard article, with an example that runs, and with the disadvantages."}
  - {kind: article, title: "Micro Frontends: extending the microservice idea to frontend development", url: "https://micro-frontends.org/", source: Michael Geers, minutes: 17, why: "The basic ideas, and how the pieces talk to each other."}
  - {kind: docs, title: Module Federation, url: "https://module-federation.io/", source: Module Federation, why: "The most widespread technique for loading parts at run time."}
  - {kind: video, title: Micro-Frontends Explained in 10 Minutes, url: "https://www.youtube.com/watch?v=fkgQtEAZw4M", source: ByteMonk, minutes: 11, why: "The variants at a glance."}
interview:
  - q: When would you introduce micro-frontends?
    level: staff
    a: When several teams have to deliver independently of one another and are demonstrably waiting for each other, and when borders in a shared repository, code owners and quick pipelines are no longer enough. As a rule of thumb, more likely from five or more teams on one surface. With one or two teams I advise against it, since you'd pay for the disadvantages without having the problem.
  - q: How do you replace an old frontend without stopping for a year?
    level: staff
    a: Page by page. I put a proxy or router in front that leads each path either to the old or the new. I begin with a small but genuine page, then I know what login, navigation and measuring need. The old one gets no new features in the areas that are moving. Each step goes live and can be taken back. And I plan the end, the deleting of the old one, as a task of its own with a date.
---
A kitchen with two cooks: they call out to each other. With twenty in the same kitchen, everyone's standing in somebody's way.

You can organise the kitchen better: stations, clear responsibilities. Or you can build five kitchens. Then nobody's in the way any more, but there are five ovens, five refrigerators, and the meal arrives from five doors at different times.

## What's the problem really?

People say "we need micro-frontends" and mean one of these things:

:::sort
prompt: What helps?
buckets: [Order in one repository, Really splitting up]
items:
  - {text: "The build takes 25 minutes", into: Order in one repository, why: "Cache, build only what's been affected (Nx, Turborepo), better tools."}
  - {text: "Nobody knows whose code this is", into: Order in one repository, why: "CODEOWNERS and directories by business area."}
  - {text: "Changes here break something over there", into: Order in one repository, why: "Enforced import borders and tests."}
  - {text: "Six teams wait for one shared release each week, though they have nothing to do with one another", into: Really splitting up, why: "Independent delivery is the genuine reason. But first try whether the shared release can't simply go out ten times a day."}
  - {text: "A company was bought, with its own frontend in a different framework", into: Really splitting up, why: "Otherwise somebody would have to rewrite it first."}
:::

## The staircase

:::slides
title: Four steps, go no further than necessary
nodes:
  a: doc 0,1.5 A monolith | by layers
  b: service 5,1.5 Modules | by area
  c: blob 10,1.5 Monorepo | packages
  d: server 15,1.5 Separate | own releases
frames:
  - title: Where many begin
    text: "components/, hooks/, utils/. For every feature, you touch five directories, and everyone touches the same ones."
    hot: [a]
  - title: Cut by area
    text: "catalogue/, basket/, account/. Each with its own components, hooks and tests, and **one** public file. A linter rule forbids reaching past it."
    links: ["a ~> b"]
    hot: [b]
  - title: Packages in a monorepo
    text: "Each area a package, with its own tests. Only what's been affected is built. Still **one** release, one version of React. Enough for most companies."
    links: ["b ~> c"]
    hot: [c]
  - title: Micro-frontends
    text: "Each team delivers itself, whenever it wants to. From here on, the user pays along."
    links: ["c ~> d"]
    hot: [d]
:::

Meta, Google and many others work with very large shared repositories. "We've got too many people for a monorepo" is therefore seldom the reason.

## If you do split

:::compare
tabs:
  - label: By route
    text: |
      `/account/*` is one app, `/shop/*` another. A proxy shares it out. Between them there's an ordinary page load.

      **The simplest and most robust way.** Start here. Good if people rarely move between the areas.
  - label: At run time
    text: |
      A **shell** loads pieces from different teams into the same page, for example with Module Federation. React is shared.

      Feels like one app. In return: versions must fit each other, errors only appear when everything comes together, and local development becomes hard work.
  - label: On the server
    text: |
      The HTML pieces are put together on the server or at the edge.

      Quick to see. Complicated to run.
  - label: iframe
    text: |
      Completely separate, even against malicious code. Clumsy with height, focus and links.

      Right for **foreign** content: payment fields, widgets from others.
:::

## The bill

:::cards
title: What it costs, and who has to look after it
items:
  - {front: "Weight", back: "Three teams, three versions of React, four date libraries. The user downloads them all. Somebody has to enforce sharing."}
  - {front: "Unity", back: "The button looks a little different on each part. Without a design system, don't begin."}
  - {front: "Communication", back: "As little as possible. Through the URL and a few defined events. If two parts constantly have to talk, the cut's in the wrong place."}
  - {front: "Errors", back: "If one part fails to load, the rest has to live on: an error boundary round each, and a monitor that says whose part it was."}
  - {front: "Shared things", back: "Login, navigation, analytics, languages. A platform team is needed, for good."}
:::

**Never cut by layer** ("the header team", "the forms team"). Then each feature needs three teams again. Cut by what the user's doing: searching, buying, managing. It's best if the backend has the same borders.

## Out of the old

:::order
prompt: Replacing an old frontend. In which order?
items:
  - Put a proxy in front that passes everything on to the old one
  - Make login and navigation work in both
  - Move one small, genuine page, and send 5 percent of visitors there
  - Compare numbers, then 100 percent
  - Page by page, the most frequently changed first
  - Delete the old one, on a date that's in the calendar
why: Each step is live, useful and can be taken back. The large rewrite over 18 months is the variant that's most often broken off.
:::

This is called the **strangler fig**, after a plant that grows round a tree. The last step is the one that gets forgotten: if the final 10 percent stay for ever, you've got two systems and not one.

:::note
kind: insight
title: Conway's law
text: |
  Systems end up looking like the communication of the organisation that builds them. So don't ask first how the code should be cut, but how the teams are. If you draw borders in the code that don't exist between the teams, they'll soon be full of holes.
:::

:::quiz
questions:
  - q: "What's the best reason for micro-frontends?"
    options: ["React's too big", "The code's untidy", "Several teams have to deliver independently, and are really getting in each other's way", "It's modern"]
    answer: 3
    why: Independence of teams is the only thing that you can't have more cheaply.
  - q: "Two micro-frontends exchange 15 different events. What does that tell you?"
    options: ["They belong together, the cut's in the wrong place", "It needs a faster bus", "It's going well", "It needs 15 more"]
    answer: 1
    why: Parts that constantly talk are one part.
  - q: "Your team of six has a build of 20 minutes. What do you do?"
    options: ["Introduce Module Federation", "Six repositories", "iframes", "A build cache, and only build what's been affected"]
    answer: 4
    why: That solves exactly this problem, and the users don't notice anything of it.
:::

:::video
youtube_id: fkgQtEAZw4M
title: Micro-Frontends Explained in 10 Minutes | System Design
channel: ByteMonk
minutes: 11
why: "For the vocabulary. For the decision, read the article by Cam Jackson with the downsides."
:::

:::think
prompt: |
  You start as a staff engineer. Five teams, one React monolith, a release every Thursday that takes the whole day and is often called off. The management has already announced: "We're going over to micro-frontends." What do you do in the first four weeks?
answer: |
  Take the **aim** seriously, and test the solution. Behind the announcement there's a genuine pain, Thursday. In week 1 I go along to the release and write down where the time goes. Typical: manual testing for six hours, somebody else's half-finished feature that blocks everything, a pipeline of 50 minutes. In week 2 I put numbers on it: how often is it really a **different team's** change that's holding things up? In weeks 3 and 4 I take away the largest piece: feature flags, so that unfinished things can go along switched off. The five most important journeys as automatic tests. A faster pipeline. Aim: release daily, then with each merge. If that succeeds, the reason for the announcement has gone. If one area remains that has nothing to do with the rest (an admin area, say), then I cut out precisely this one, by route. To the management I say: "We're getting what you want, independent teams, in eight weeks rather than eighteen months. Here are the numbers. The split remains possible, and the borders that we're drawing now are the preparation for it." Nobody has to lose face, and that's often half the job.
:::
