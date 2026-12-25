---
title: Shaping a story
level: beginner
minutes: 13
summary: Situation, task, action, result. A simple frame, if you put the weight in the right place and leave out most of what you know.
outcomes:
  - Tell a story in two to three minutes with STAR
  - Put most of the time on your actions and your reasons
  - Finish with a result, even when you have no number
key_points:
  - STAR stands for situation, task, action and result. The action should get more than half of the time.
  - Start with one sentence that says what the story is about.
  - Give your reasons. "I did X because Y, though Z would have been quicker" shows judgement.
  - Learn the beats and not the words. A memorised text sounds like one.
references:
  - {kind: video, title: "Don't Get Down-Leveled or How to Tell a Good Story (From a Principal at Amazon)", url: "https://www.youtube.com/watch?v=hU6BVxtGd5g", source: A Life Engineered, minutes: 16, why: "A former principal engineer on why the way you tell it changes the level."}
  - {kind: article, title: "Behavioral interviews for software engineers: how to prepare", url: "https://www.techinterviewhandbook.org/behavioral-interview/", source: Tech Interview Handbook, minutes: 10, why: "STAR with examples from software."}
  - {kind: video, title: Master Behavioral Interviews (for Software Engineers), url: "https://www.youtube.com/watch?v=8hpSMnCwCxY", source: freeCodeCamp.org, minutes: 133, why: "A long, free course. Use it to look things up more than to watch in one go."}
  - {kind: docs, title: How we hire, url: "https://www.google.com/about/careers/applications/how-we-hire/", source: Google Careers, why: "What a large employer itself tells candidates about its interviews."}
interview:
  - q: Tell me about a technical decision you made with incomplete information.
    level: intermediate
    a: Name the decision, what you knew and what you didn't, and how you kept the risk small. For example, choosing a managed queue because the load was unknown and it could be replaced later behind one interface. Say what would have changed your mind. Finish with what happened, including anything you'd misjudged.
  - q: Walk me through a time you improved something that already worked.
    level: beginner
    a: Say why "working" wasn't good enough and how you knew. Then the one or two changes that mattered most, and what you left alone on purpose. Close with the difference, measured the same way before and after.
---
Think of the last time a friend told you a film. Either you wanted to see it afterwards, or you were lost after two minutes, because they kept saying "oh wait, before that". Same film. The difference was in the order and in what was left out.

## Four parts

The usual frame is called **STAR**:

| Part | Question it answers | Share of the time |
|---|---|---|
| **S**ituation | Where are we, and why does it matter? | a short start |
| **T**ask | What was your job in it? | one or two sentences |
| **A**ction | What did you do, and why that way? | more than half |
| **R**esult | What came of it, and what did you take away? | a clear ending |

Some people use CARL (context, action, result, learning) or something similar. It makes no difference. What counts is that nobody has to ask what the problem was, and that your actions take up the most room.

:::bars
title: "Where three minutes go"
unit: "s"
caption: "A rough guide for a three-minute answer. Many first attempts look the other way round, with two minutes of background."
items:
  - {label: Situation, value: 30}
  - {label: Task, value: 15}
  - {label: Action, value: 100}
  - {label: Result, value: 35}
:::

## Start with a headline

Before the situation comes one sentence: what's this story about? "I'd like to tell you how I talked two teams into sharing a login service, when both wanted their own."

Now the listener knows what to listen for. And if they wanted something else, they can say so after five seconds and not after five minutes.

:::compare
title: Asha tells of the shared login service
tabs:
  - label: First attempt
    text: |
      "So, we have this platform, it started as a monolith, in 2019 I think, and then there was a reorganisation and we got two products, and the other team is in Pune, and they used a different framework, which was a bit of a problem. And there was this audit. Well, and then we had meetings, and in the end we agreed on one service, and that worked quite well."

      Lots of history, and one sentence about what was done. Who did it? Unclear.
  - label: Second attempt
    text: |
      "**Two teams were about to build the same login service twice, and I got them to share one.**

      We had an audit in ten weeks, and each separate login would have been checked separately. I was the developer responsible for ours.

      First I asked the other team why they wanted their own. They'd once waited three weeks for a change from us. So the argument wasn't about technology, it was about waiting. I proposed that they'd have write access to the shared service, and a reviewer of their own. Then I built the smallest version that both products could use, so that we'd be arguing about something real. A fuller version would have been nicer, but the audit wouldn't wait.

      We passed with one service. The other team has shipped eleven changes to it since then, without once waiting for us."
:::

Read the second one again and look for the reasons: *so the argument wasn't about technology… so that we'd be arguing about something real… but the audit wouldn't wait.* Those half-sentences are the most valuable thing in the story. An action shows what you did. The reason shows how you **think**.

## Results without a number

"I don't have any numbers" is the most common worry. Numbers are good, but you have other endings:

- **A before and after.** "Previously somebody had to restart it every Monday. Now nobody thinks about it."
- **A behaviour.** "Two other teams adopted the template without being asked."
- **A decision.** "We stopped the project, and that saved the team a quarter."
- **An honest estimate.** "I'd guess about an hour a week per person. We never measured it."

Never invent a number. The next question is "how did you measure that?", and then the whole story collapses, including the parts that were true.

:::note
kind: tip
title: Add what you took away
text: |
  One sentence is enough: "Since then I ask why somebody wants something before I argue about what they want." It shows growth, and it gives the story a natural ending. Otherwise many answers simply trickle out with "…yes, so that was that."
:::

## Cut, then cut again

You know a hundred details. The listener needs about six. For every name, every year and every product, ask: *would the story be hard to follow without this?* If not, it goes.

Replace internal names with what they do. "Phoenix" says nothing. "Our payment service" does.

:::order
prompt: Put Asha's story into an order that a stranger can follow.
items:
  - "Two teams were about to build the same service twice, and I got them to share one"
  - "An audit was due in ten weeks, and each login would have been checked separately"
  - "I was responsible for our side"
  - "I asked the other team why they wanted their own"
  - "I offered them write access and built the smallest version that would do"
  - "We passed the audit, and they've shipped eleven changes without waiting"
why: Headline, situation, task, two actions, result. The listener always knows why they're hearing the next sentence.
:::

## Practise the beats

Don't write a script. If you memorise sentences, you'll sound like a train announcement, and one interruption throws you off. Write down **five or six key words** for each story. For Asha: *twice — audit — why? — write access — smallest version — eleven changes.*

Then tell it aloud. To a friend, or to your phone. Three times, using different words each time. Stop the time: if it's more than three minutes, the situation is nearly always too long.

:::quiz
questions:
  - q: "Your answer takes six minutes. Where do you cut first?"
    options: ["The reasons for your decisions", "The result", "The background before your first action", "The headline"]
    answer: 3
    why: The background grows most easily and is worth the least. Reasons and results are what gets written down.
  - q: "You don't know how much time your change saved. What do you say?"
    options: ["\"It saved 40 percent\", because that sounds realistic", "\"Unfortunately I can't say anything about the result\"", "Nothing, and hope they don't ask", "\"We didn't measure it. Before, someone restarted it every week, and that has stopped\""]
    answer: 4
    why: An honest before and after is a full result. An invented number falls apart at the first follow-up question.
:::

:::video
youtube_id: hU6BVxtGd5g
title: "Don't Get Down-Leveled or How to Tell a Good Story (From a Principal at Amazon)"
channel: A Life Engineered
minutes: 16
why: "Watch how the same experience sounds bigger or smaller, depending on how it's told."
:::

:::think
prompt: |
  Tell your best story aloud now, with a timer. How many seconds passed before the first sentence that starts with "I" and a verb of action?
answer: |
  If it's more than forty-five seconds, your situation is too long. A trick: start with your first **action**, and see what the listener fails to understand. Add only that. Usually two sentences of background are left over from ten.
:::
