---
title: Consensus
level: advanced
minutes: 16
summary: Five machines are to agree on one thing, although any of them may fail or fall silent at any time. Raft does it with a surprisingly simple idea, the majority.
outcomes:
  - Explain why a majority prevents two truths
  - Follow an election and a write in Raft
  - Say when you need consensus and when it's too much
key_points:
  - Two majorities always share at least one member. That's what the whole thing rests on.
  - "Raft: elect a leader, the leader keeps the list, and an entry counts as soon as a majority has it."
  - Five nodes survive two failures. A minority would rather say nothing than something wrong.
  - Don't build it yourself. And don't put it in the path of every request if it isn't needed.
references:
  - {kind: article, title: The secret lives of data, url: "https://thesecretlivesofdata.com/raft/", source: Ben Johnson, minutes: 15, why: "An animation that explains Raft step by step. If you open only one link here, take this one."}
  - {kind: article, title: The Raft consensus algorithm, url: "https://raft.github.io/", source: Diego Ongaro and others, minutes: 15, why: "The home page, with a simulation in which you can switch off servers, plus the paper."}
  - {kind: article, title: Leader election in distributed systems, url: "https://aws.amazon.com/builders-library/leader-election-in-distributed-systems/", source: Amazon Builders' Library, minutes: 20, why: "The practical view: when you need a leader, and when it's better without."}
interview:
  - q: Why do consensus clusters have three or five nodes, and not four?
    level: advanced
    a: What counts is how many may fail while a majority remains. With three it's one, with four it's also only one, because a majority of four is three. So the fourth costs money and time and gains nothing. With five, two may fail, so you can update one while another breaks. More than that is seldom worth it, because the leader has to wait for more confirmations.
  - q: What happens in Raft if the leader is cut off from the others together with one follower?
    level: advanced
    a: There are two of five on one side and three on the other. The three no longer hear a leader, elect a new one with a higher term and carry on. The old leader still accepts requests but can't reach a majority, so it doesn't confirm anything. When the connection comes back, it sees the higher term, steps down and replaces its unconfirmed entries with those of the new leader. Nothing that was confirmed is lost.
---
Five friends want to decide by text message where to eat. Messages can arrive late or never. Phones may run out of battery at any time. And in the end **all of them must have the same restaurant in mind**, or two groups will be standing in different places.

Exactly this task is called **consensus**. It's behind every serious cluster: which database is the primary? Which server is allowed to do the nightly job? What's the current configuration?

## The one idea

The solution rests on a simple observation:

> In a group of five, any two majorities share **at least one person**.

Three and three are six, but there are only five. So one is in both. If the first majority has decided "Italian", someone in every later majority knows about it. A second, contradictory decision is impossible.

:::diagram
title: Two majorities, one witness
nodes:
  a: server 0,1.5 A
  b: server 2.8,1.5 B
  c: server 5.6,1.5 C
  d: server 8.4,1.5 D
  e: server 11.2,1.5 E
  x: doc 2.8,-0.7 First decision | A, B, C
  y: doc 8.4,3.8 Later majority | C, D, E
links: ["x -> a", "x -> b", "x -> c", "y -> c", "y -> d", "y -> e"]
hot: [c]
caption: "Whichever three you choose, there's always at least one who was there the first time."
:::

From this follows how many failures a group can cope with: with three nodes one, with five two. If only a minority can be reached, it **keeps quiet**. It would rather give no answer than a wrong one.

:::quiz
questions:
  - q: "A cluster has 4 nodes. How many may fail?"
    options: ["None", "One", "Two", "Three"]
    answer: 2
    why: "A majority of four is three. So no more than with three nodes, which is why you nearly always see odd numbers."
  - q: "Of five nodes, two are separated from the others by a cut line. What may these two do?"
    options: ["Accept nothing new, since they aren't a majority", "Go on working normally", "Elect a leader of their own", "Switch off"]
    answer: 1
    why: "If they were allowed to, there would be two truths. The other three can go on working, because they know that there can be no second majority."
:::

## Raft: a boss and a list

There are several methods. The best known today is called **Raft**, and it was designed explicitly to be understandable. It keeps an identical list on all the nodes, the log. Everyone who carries out the same steps in the same order ends up in the same state.

:::slides
title: Electing a leader, and saving something
nodes:
  c: client 0,1.6 App
  l: server 4.6,1.6 A | leader
  b: server 10.4,0 B
  d: server 10.4,1.6 C
  e: server 10.4,3.2 D and E
frames:
  - title: "The leader sends signs of life"
    text: Several times a second, "I'm still here". As long as that comes, everything's calm.
    links: ["l ~> b", "l ~> d", "l ~> e"]
  - title: "Silence, then an election"
    text: "B hears nothing for a while. It starts term 2 and asks everyone for their vote. Each node has only one vote per term."
    links: ["b ~> d: vote for me", "b ~> e: vote for me"]
    hot: [l]
  - title: "With a majority, B is the leader"
    text: "B, C and D make three votes. If two run at the same time and nobody gets a majority, they try again after a random pause."
    links: ["d -> b: yes", "e -> b: yes"]
  - title: "Saving, step 1"
    text: "(A is the leader again here.) The app wants to save x = 5. The leader writes it into its list and sends it round. It isn't valid yet."
    links: ["c ~> l: x = 5", "l ~> b", "l ~> d", "l ..> e"]
  - title: "Saving, step 2"
    text: As soon as three of five have the entry, it's **valid**. Only now does the app get its answer. The slow ones catch up later.
    links: ["b -> l: have it", "d -> l: have it", "l ~> c: saved"]
:::

One detail holds it all together: nobody votes for a candidate whose list is more out of date than their own. So only someone who has all the valid entries can become the leader. That's how a confirmed value survives every change of leader.

:::order
prompt: "A write in Raft. In which order?"
items:
  - The app sends the change to the leader
  - The leader writes it into its own list
  - It sends the entry to the others
  - A majority confirms
  - The leader carries out the change and answers the app
  - The others learn that the entry is valid
why: "The answer to the app may only come after the majority. Otherwise, something confirmed could disappear if the leader fails."
:::

## What it costs

Every write waits for a majority, and they have to answer. In one data centre, that's one or two milliseconds. Across continents it's a hundred. In addition, all writes pass through a **single** leader.

That's why large databases don't have one big consensus group but thousands of small ones, one for each part of the data. Google Spanner and CockroachDB do it this way.

:::sort
prompt: Does this need consensus?
buckets: [Needs it, Too much]
items:
  - {text: "Which database is the primary at the moment?", into: Needs it, why: "Two answers would mean split brain."}
  - {text: "Counting page views", into: Too much, why: "A few too many or too few harm nobody. Count locally and add up later."}
  - {text: "The configuration that all servers must follow", into: Needs it, why: "Small, rarely changed and important. That's what etcd and ZooKeeper were built for."}
  - {text: "Storing user photos", into: Too much, why: "Large and never changed. Only the note about where they are needs to be reliable."}
:::

A pattern becomes visible: consensus for the **small, important** things (who's the boss, what's where), and simpler procedures for the bulk.

## In practice

You hardly ever build it, and please don't. The published algorithm fits on two pages, and the errors in home-made implementations fill whole blogs. Use something that exists:

:::cards
title: Where it's already in there
items:
  - {front: "etcd", back: "Keeps the entire state of a Kubernetes cluster. Raft."}
  - {front: "ZooKeeper", back: "The veteran, with a related method. Used by many older systems."}
  - {front: "Kafka", back: "Has kept its own metadata with Raft since it did away with ZooKeeper."}
  - {front: "CockroachDB, Spanner and others", back: "One group for each part of the data. Spanner uses Paxos, the older relative of Raft."}
:::

:::note
kind: warning
title: Same rack, same fate
text: "Three nodes on the same rack survive a broken computer but not a broken power strip. Spread them over three data centres of a region. With only **two** data centres it doesn't work out: one of them always has the majority, and if exactly that one fails, everything's at a standstill."
:::

:::video
youtube_id: uXEYuDwm7e4
title: "Distributed Systems 6.2: Raft"
channel: Martin Kleppmann
minutes: 38
why: "From the lecture series at Cambridge. Goes through the algorithm line by line, for those who want to know precisely."
:::

:::think
prompt: |
  A colleague suggests writing every order through etcd, "because it's guaranteed to be consistent there". You have 3,000 orders a second. What do you say?
answer: |
  The colleague is right that etcd is strict. But it's made for something else: a few gigabytes of configuration, changed rarely. All writes pass through a single leader and have to be flushed to disk by a majority. Thousands of orders a second would push it to its limit, and if your Kubernetes is on the same etcd, you'd bring that down too.

  Then ask what "consistent" is needed for. An order has to be complete, not lost, and visible to the customer at once. An ordinary database with a transaction and a synchronous replica can do that. The strictness of a consensus over all the orders isn't needed, since order 1 and order 2 of different customers have nothing to do with each other.

  If one machine is no longer enough some day, you split by customer. Or you take a distributed database, which contains consensus, but in thousands of small groups instead of one.
:::
