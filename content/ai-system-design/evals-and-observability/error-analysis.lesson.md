---
title: Error analysis and datasets
level: intermediate
minutes: 13
summary: Before you measure anything, read. How a hundred transcripts become a list of real problems, and then a test set.
outcomes:
  - Analyse failures in a way that leads to priorities
  - Build a test set that finds real problems
  - Avoid the usual mistakes with scores
key_points:
  - Read a hundred real examples before you choose a metric.
  - Note the first thing that went wrong, in plain words. Sort the notes afterwards.
  - A test set comes from real failures, normal cases and awkward ones.
  - Two answers are enough, good or not good. A scale from 1 to 5 hides the disagreement.
references:
  - {kind: article, title: "AI evals: everything you need to know", url: "https://hamel.dev/blog/posts/evals-faq/", source: Hamel Husain and Shreya Shankar, minutes: 60, why: "Answers the questions that come up in every team. Use it as a reference."}
  - {kind: video, title: Why AI evals are the hottest new skill, url: "https://www.youtube.com/watch?v=BsWxPI9UM4c", source: "Lenny's Podcast", minutes: 106, why: "They do a complete error analysis live on a real product. The first forty minutes are the best introduction there is."}
  - {kind: article, title: A field guide to rapidly improving AI products, url: "https://hamel.dev/blog/posts/field-guide/", source: Hamel Husain, minutes: 30, why: "Why the teams that look at their data overtake the ones that collect tools."}
interview:
  - q: How do you start with evals for a product that's already live?
    level: intermediate
    a: By reading. I take about a hundred real conversations and write one sentence for each about the first thing that went wrong, if anything did. Then I group the notes and count. Usually three or four groups explain most of the trouble. For those I write tests, simple checks in code where possible. A general score such as "helpfulness 4.2" comes much later or not at all, because it doesn't tell me what to do.
  - q: How large should an eval set be?
    level: intermediate
    a: Large enough that the decision I want to make isn't an accident. To find gross problems, 30 to 50 good cases are enough. If I want to tell 90% from 93%, I need several hundred, because with 50 cases one single case is already two points. I start small and let real failures add to it. Which cases are in it matters more than how many.
deeper: [evals-safety/llm-evals]
---
A team has a dashboard. It shows "helpfulness 4.3", "coherence 4.6" and "relevance 4.1", all in green. The customers complain.

Someone asks: "What exactly goes wrong?" Silence. Nobody has read a conversation for weeks. That's what the dashboard was for.

The most valuable method in this module needs no tool. It's called **error analysis**, and it's mostly reading.

## Read a hundred

Take a hundred real conversations, at random and not only the ones that were complained about. Read each, and write one sentence on the **first thing that went wrong**. In plain words, without categories.

> - *Asked for the order number, although it was in the first message.*
> - *Fine.*
> - *Promised delivery tomorrow. There's no such information anywhere.*
> - *Correct, but five paragraphs for a yes/no question.*
> - *Fine.*

Why only the first? Because one mistake causes others. If it misunderstood the question, everything after that is wrong too, and you'd count the same cause five times.

After about thirty you'll notice that things repeat. After a hundred, hardly anything new appears. **Then** you sort the notes into groups and count.

:::slides
title: From reading to a list
nodes:
  l: dataset 0,1.5 100 conversations
  n: note 4.4,1.5 100 notes
  g: doc 8.8,1.5 5 groups
  t: guardrail 13.2,1.5 Tests
frames:
  - title: Read
    text: One person who knows what customers need reads and writes a sentence each time. That takes half a day.
    links: ["l ~> n: read"]
  - title: Sort
    text: Now the notes are grouped. A model can suggest groups here, but the reading before it can't be delegated.
    links: ["n ~> g: group"]
  - title: Count
    text: “Makes promises without evidence” 14 times. “Asks for things it already knows” 9 times. “Too long” 7 times. Suddenly the discussion about priorities is over.
    links: ["n -> g"]
    hot: [g]
  - title: Now you know what to test
    text: Each large group gets a test that recognises exactly this mistake.
    links: ["g ~> t: 3 tests"]
:::

:::bars
title: What went wrong in 100 conversations (an example)
unit: times
caption: "62 were fine. The other 38 fall into a few groups. The first two are more than half of them."
items:
  - {label: "Unsupported promise", value: 14}
  - {label: "Asked for known facts", value: 9}
  - {label: "Too long", value: 7}
  - {label: "Wrong product", value: 5}
  - {label: "Other", value: 3}
:::

:::note
kind: insight
title: Why nobody does it
text: "It feels like dull work that a tool should do for you. In truth it's the moment when you understand your product. Teams that do this for an hour each week improve faster than those with the more beautiful dashboard."
:::

## One person decides

What's a "good" answer? Three people will give you three opinions, and an average of them is worthless. Appoint **one person** who knows the subject and the customers. For a medical product that's a doctor, and not the engineer.

And let them decide only **good or not good**, with a sentence giving the reason. A scale from 1 to 5 sounds more precise and is less so. What's the difference between a 3 and a 4? Everybody has their own, and it changes in the course of the afternoon. With yes or no, you have to take a position, and the sentence says why.

:::quiz
questions:
  - q: "Why do you only note the first mistake in a conversation?"
    options: ["To save time", "Later mistakes often follow from it, and you'd count one cause several times", "The first is always the worst", "Models only make one mistake"]
    answer: 2
    why: "If you fix the first, the others often disappear by themselves."
  - q: "Your score has gone from 4.1 to 4.2 on a scale of 5. What can you tell your team?"
    options: ["Practically nothing, without knowing what changed and whether it was chance", "The product has got 2% better", "Customers are more satisfied", "The new model is better"]
    answer: 1
    why: "“Unsupported promises fell from 14 to 3 in 100” is a statement someone can work with."
:::

## The test set

From this grows a collection of cases that you can run again and again. A good one has three kinds:

:::compare
title: What belongs in it
tabs:
  - label: Normal cases
    text: |
      What most people ask. They protect you from breaking the ordinary while improving the unusual.

      **About half.**
  - label: Known failures
    text: |
      Every mistake that really happened becomes a case. So it can't come back unnoticed.

      **Grows by itself.**
  - label: Awkward cases
    text: |
      Vague questions, two problems in one message, another language, an attempt at trickery, and questions **without an answer**.

      **Deliberately collected.**
:::

For each case you need an input and a way to recognise a good result. That needn't be a perfect model answer. Often a few conditions are enough: *mentions the 30-day limit; doesn't promise a date; at most four sentences.*

**No real data yet?** Then let a model write questions, but with a plan. List a few characteristics, such as the kind of customer, the topic and the mood, and combine them: *angry, about delivery, in broken English*. Without a plan you'll get fifty polite variations of the same question.

:::sort
prompt: Is this a good case for the test set?
buckets: [Good, Not so good]
items:
  - {text: "A real message with typos, about which a customer complained", into: Good, why: "It has already gone wrong once."}
  - {text: "“Hello”, forty times in slightly different ways", into: Not so good, why: "All of them pass, always. You learn nothing and the average looks better."}
  - {text: "A question that isn't answered in your documents", into: Good, why: "Does it admit that? Here's how you find out."}
  - {text: "A case on which your two experts disagree", into: Not so good, why: "Clarify what's right first. Until then it only measures your indecision."}
:::

## How many?

It depends on what you want to see. With **50 cases**, one case is two percentage points. If the result goes from 88% to 90%, that's a single case and probably chance. To see large problems, 50 are plenty. To compare two good versions, you need several hundred.

A simple rule: don't look only at the two totals, but at the **cases that changed**. "Six got better, five got worse" is a completely different message from "one better, none worse", even if the total is the same.

:::order
prompt: You're starting from scratch. What's the order?
items:
  - Collect a hundred real conversations
  - Read them and note the first mistake
  - Group and count
  - Turn the largest groups into tests
  - Run them with every change
why: "Many start with step four and choose metrics from a catalogue. Then they measure things that weren't a problem."
:::

:::video
youtube_id: BsWxPI9UM4c
title: "Why AI evals are the hottest new skill for product builders"
channel: "Lenny's Podcast"
minutes: 106
why: "Hamel Husain and Shreya Shankar read real transcripts aloud and take notes. You'll see how simple it is, and how much it reveals."
:::

:::think
prompt: |
  Your error analysis shows that 40% of all mistakes come from a single cause: customers ask about delivery times, and the assistant doesn't have that information. What do you do, and which test do you write?
answer: |
  The best reaction isn't a test but a repair: give it a tool that looks up the delivery time. Many things that look like a quality problem of the model are simply missing information. Then write two tests, since things can go wrong in two ways. If the tool returns a time, that time must be in the answer. That can be checked in code. And if the tool returns nothing, the answer mustn't name a time. That's the more important one, because it's here that the assistant used to invent. After the repair, read another fifty conversations. When the biggest group is gone, you'll see the next one.
:::
