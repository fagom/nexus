---
title: A store for the social graph
level: staff
minutes: 14
summary: Who's friends with whom, who likes what, who commented on what. A few simple building blocks answer nearly every question, a billion times a second.
outcomes:
  - Model a social network with objects and edges
  - Explain why one leader per area makes the cache simple
  - Recognise what becomes difficult with celebrities
key_points:
  - Two kinds of things suffice, objects and directed edges with a time.
  - Nearly every question is "the latest edges of this kind from here". The data is stored in just this way.
  - All writes for an area go through one leader cache. That gives order and prevents stampedes.
  - Those who've just written see it. Everybody else sees it a moment later.
references:
  - {kind: article, title: "TAO: the power of the graph", url: "https://engineering.fb.com/2013/06/25/core-infra/tao-the-power-of-the-graph/", source: Meta, minutes: 12, why: "The easily understandable version, with the example of a check-in."}
  - {kind: paper, title: "TAO: Facebook's distributed data store for the social graph", url: "https://www.usenix.org/conference/atc13/technical-sessions/presentation/bronson", source: USENIX ATC 2013, minutes: 40, why: "The full version, including the honest section on failures."}
  - {kind: paper, title: Scaling Memcache at Facebook, url: "https://www.usenix.org/conference/nsdi13/technical-sessions/presentation/nishtala", source: USENIX NSDI 2013, minutes: 45, why: "What came before it. It shows which problems TAO solved by its structure."}
interview:
  - q: Why a leader tier instead of an ordinary cache next to the database?
    level: staff
    a: With an ordinary cache, thousands of application servers decide on their own when to read, write and delete, and each has to follow the same delicate rules. If all writes and all misses for an area go through one responsible leader, it can put them in order, combine identical questions and send the changes to the followers itself. The rules are then in one place. Also, the cache understands lists. It can add a new edge to a list, instead of throwing the entire list away.
  - q: Are an edge and its opposite written atomically?
    level: staff
    a: No. "Mia follows Ben" and "Ben is followed by Mia" lie with different owners, so usually on different machines. One is written first and then the other. If it breaks off in between, one direction is missing for a while. A repair job finds that and adds it. An atomic transaction across two shards would cost noticeably more on every single write, for an error that hardly anybody notices.
---
Draw a circle for Mia. One for Ben. An arrow between them: *follows*. A circle for a photo. An arrow from Mia to the photo: *likes*. An arrow from the photo to Ben: *was taken by*.

If you go on like this, after a while you've got a complete social network. There's nothing in it but **circles and arrows**.

## Two tables, and that's it

- **Objects:** Mia, a photo, a comment. Each has an ID, a type and a few fields.
- **Edges:** from – kind – to, plus the time.

`(mia, likes, photo7, 14:03)`

It sounds almost too simple. But look at which questions a page asks:

:::cards
title: The whole page in four questions
items:
  - {front: "The latest 20 comments on this photo", back: "Edges from `photo7` of the kind `has_comment`, sorted by time, the first 20."}
  - {front: "How many people like it?", back: "The **number** of edges of the kind `liked_by`. It's kept up to date and not counted anew each time."}
  - {front: "Has Mia liked it herself?", back: "Is there exactly this edge? A single lookup."}
  - {front: "Who took it?", back: "The one edge `taken_by`, and then the object behind it."}
:::

Four kinds of access, always starting from one known point. No complicated queries. At Facebook, this store is called **TAO**, and in 2013 it answered over a billion reads a second.

:::diagram
title: One photo in the graph
nodes:
  m: user 0,0 Mia
  b: user 0,3 Ben
  p: doc 5.4,1.5 Photo 7
  c: note 10.8,0 "Nice!" | comment
  d: note 10.8,3 "Where's that?" | comment
links: ["m ~> p: likes", "p ~> b: taken by", "p -> c: has comment", "p -> d: has comment"]
caption: "Every arrow has a time. That's why \"the latest first\" is simply the order in which they lie on the disk."
:::

Each edge exists **twice**: "Mia likes photo 7" and "photo 7 is liked by Mia". Otherwise you could only ask the question in one direction. All edges starting from the same point lie on the same machine, one after another, sorted by time.

:::quiz
questions:
  - q: "Why is the number of likes stored instead of counted?"
    options: ["For a photo with 4 million likes, each view would otherwise have to look at 4 million rows", "Counting is inaccurate", "It saves storage", "Databases can't count"]
    answer: 1
    why: "Reading happens a thousand times more often than liking. So pay a little when writing."
:::

## The cache with a boss

Nearly everything's read, hardly anything's written: at Facebook it was about 500 to 1. So almost all of it comes from memory. In the last lesson you saw how delicate that is when every server deletes and fills for itself.

TAO turns it round. **No one may go past the cache.** And each area has a responsible one, the *leader*.

:::slides
title: Follower, leader, database
nodes:
  s: server 0,1.5 Application
  f: cache 4.2,0 Follower 1
  g: cache 4.2,3 Follower 2
  l: cache 8.6,1.5 Leader
  d: db 12.4,1.5 Database
frames:
  - title: "Read"
    text: The application asks a follower nearby. In well over 90% of cases, it has the answer.
    links: ["s ~> f", "f ~> s"]
  - title: "Not there"
    text: The follower asks the leader and not the database. If a hundred followers ask for the same thing, the leader only asks **once**.
    links: ["f ~> l", "g ~> l", "l ~> d: once"]
  - title: "Write"
    text: Every write goes through the leader. It changes the database and then its own copy. Everything's in order there, since there's only one.
    links: ["s ~> f: like!", "f ~> l", "l ~> d"]
  - title: "Tell the others"
    text: The follower that Mia wrote through gets the new state straight away. **She sees her like.** The others hear about it a moment later.
    links: ["l ~> f: new", "l ..> g: in a moment"]
:::

That's a deliberate decision: Mia sees her own like at once, and Ben on the other side of the world a second later. Nobody has ever noticed.

## One with a hundred million

Most people have a few hundred edges. A few have a hundred million. The two need different treatment.

:::sort
prompt: "\"Does Mia follow the star?\" Where do you look?"
buckets: [With Mia, With the star]
items:
  - {text: "Mia follows 300 people, and the star has 100 million followers", into: With Mia, why: "Look through 300 instead of 100 million. Always ask from the smaller side."}
  - {text: "\"Who are the star's latest 20 followers?\"", into: With the star, why: "The list is sorted by time there, and you only need its beginning."}
  - {text: "\"Which of my friends follow the star?\"", into: With Mia, why: "Ask one question for each of her 300 friends, in parallel."}
:::

And of the star's list, only the beginning is kept in memory, a few thousand of the latest. Hardly anyone scrolls further, and whoever does waits for the database.

:::compare
title: Why not a graph database?
tabs:
  - label: This store
    text: |
      One step at a time: "the edges from here".

      Easy to divide by starting point, and extremely fast.
  - label: Graph database
    text: |
      "Who knows someone who knows someone who works at company X?" Many steps in one question.

      Wonderful, but each step can lead to any machine. Hard to divide.
  - label: Two tables in Postgres
    text: |
      `objects` and `edges`, with an index on (from, kind, time).

      **For most products, exactly right.** It's the same model without the thousand servers.
:::

:::note
kind: tip
title: Take the model, not the system
text: "The idea of \"objects and edges\" can be used in an ordinary database this very day. A new feature is then usually not a new table but only a new **kind of edge**: *has saved*, *has pinned*, *has invited*. The code for reading, counting and paging already exists."
:::

:::think
prompt: |
  Mia blocks Ben. From that moment on, he mustn't see anything of hers any more. In your design, the followers of the cache are updated "in a moment". Is that all right?
answer: |
  With likes, a second is irrelevant. With a block it's something else. It's about safety, and Mia may just have been threatened. "In a moment" isn't good enough if a follower happens to have been disconnected and "in a moment" is two minutes.

  So you need a stricter path for this kind of edge. The simplest: for blocks and visibility, ask the **leader** and not the nearest follower. It costs a little more, but it's only a few checks per page, and the answer is reliable. That's a common pattern: not the entire system is strict, but it allows **individual questions** to be asked strictly.

  Then consider which direction. When Ben looks at something, "has the author blocked me?" is checked, and that at display time, always, no matter which prepared list the post came from. So the block also takes effect in places where old copies are lying around.

  And what about what's already on Ben's phone? You can't get that back. But the app can empty its memory the next time it hears of the block. Anyone who promises more than that is not being honest.
:::
