---
title: Getting others on board without being the boss
level: intermediate
minutes: 13
summary: Influence without authority is slow craft, made of listening, small proof and other people's names on the result.
outcomes:
  - Explain why a good argument alone rarely changes anything
  - Tell the story of a change that others now carry on
  - Recognise glue work, and tell it as leadership
key_points:
  - Speak to people one by one before the big meeting. Then the meeting confirms and doesn't fight.
  - Show something small that works. It beats the best slide.
  - Make it easier for others to join in than to stay away.
  - The proof of influence is that it goes on without you.
references:
  - {kind: article, title: Being glue, url: "https://www.noidea.dog/glue", source: Tanya Reilly, minutes: 25, why: "The well-known talk on the invisible work that holds projects together, and when it helps your career."}
  - {kind: video, title: Technical leadership and glue work, url: "https://www.youtube.com/watch?v=KClAPipnKqw", source: "LeadDev, Tanya Reilly", minutes: 28, why: "The same talk to watch."}
  - {kind: video, title: "Leadership and Persuasion: Influencing Without Authority", url: "https://www.youtube.com/watch?v=26YI1ctY6eY", source: Columbia Business School, minutes: 36, why: "A broader look at the subject, outside software."}
interview:
  - q: Tell me about a time you got another team to change something.
    level: advanced
    a: Start with why the change mattered to you and why it was no priority for them. Then what you learned about their goals, and how you made the change useful or at least cheap for them. For example, "I wrote the first pull request in their code myself, and they only had to review it". End with who does it today.
  - q: What do you do when everyone agrees but nothing happens?
    level: advanced
    a: Agreement often means "good idea, someone should do it". I look for what the first step costs and take that cost away, for example with a template or a finished example. Then I ask one person for one thing by one date. If it still doesn't move, it's probably not a priority for them, and I ask openly whether that's so.
---
You've found out that three teams each solve the same problem. You've written a document: four pages, clear, with a diagram. In the meeting everyone nods. "Good point." Six weeks later nothing's changed.

You weren't wrong. You had an argument. What was missing was a reason for each of them, in their own week, to do something different.

## Why good arguments fizzle out

For you it's *the* problem. For the others it's number eleven on a list of ten. They aren't against it. They just have no time, and nobody asks them about it.

Without authority you can't change their list. You can only do two things: make the **benefit** bigger for them, or the **cost** smaller. The cost is usually easier.

:::compare
title: The same request, with different costs
tabs:
  - label: Expensive
    text: |
      "Please switch to the new logging format by the end of the quarter. The documentation is here."

      Every team has to read, understand, change, test. A day or two, for something that others benefit from.
  - label: Cheap
    text: |
      "I've opened a pull request in your repository that switches the format. Four lines, tests are green. Can you have a look by Thursday?"

      Fifteen minutes. And saying no takes more effort than saying yes.
:::

## How it spreads

:::slides
title: From an idea to a habit
nodes:
  you: user 0,2 You
  a: user 3,0 Marek | hit hardest
  b: user 3,2 Team B
  c: user 3,4 Team C | sceptical
  ex: service 6.2,0 Example | that works
  std: doc 8.6,2 The usual way
frames:
  - title: Listen first
    text: "Three conversations, one at a time. Not to convince, but to ask: what bothers you about it, and what would worry you if it changed?"
    links: ["you <-> a", "you <-> b", "you <-> c"]
  - title: Start where it hurts
    text: "Marek suffers most from the old way. With him you build a small version that really runs. You don't need all three. You need one."
    links: ["you ~> ex", "a ~> ex: uses"]
    hot: [ex]
  - title: Let others tell it
    text: "Now it isn't you who's praising the idea. Marek says to Team B: \"That's saved us two hours a week.\" He's more believable than you are, since it isn't his idea."
    links: ["a ~> b"]
  - title: Take the sceptic seriously
    text: "Team C had an objection: what about old data? You've put that in, and you say whose point it was. A sceptic whose objection has been built in often turns into the best supporter."
    links: ["c ~> ex: objection", "b -> ex"]
  - title: Let it go
    text: "It's in the template for new services now. Newcomers think it was always like that. Your name isn't on it any more, and that's the sign that it worked."
    links: ["a -> std", "b -> std", "c -> std"]
    hot: [std]
:::

You can tell your story along these five frames. The third and the fifth are the ones most people forget.

:::note
kind: tip
title: No surprises in the big meeting
text: |
  If you want a decision in a meeting, speak to the most important people **beforehand**, one by one. They'll tell you their doubts more openly there, and you can include them. In the meeting itself nobody has to lose face.
:::

## The work nobody sees

Keeping the minutes. Noticing that two teams are planning past each other. Showing the newcomer who knows what. Nudging the decision that everyone's waiting for. Tanya Reilly calls this **glue work**, because it holds projects together.

In an interview it's often told badly, or not at all: "Oh, I also did a bit of organising." Yet it can be the strongest part, if you say what would have fallen apart without it.

:::sort
prompt: How does it come across?
buckets: [Shows influence, Undersells it]
items:
  - {text: "\"I also took the notes in the meetings.\"", into: Undersells it, why: "What for? What changed because of them?"}
  - {text: "\"Two teams were building against different versions of the plan. I noticed, got them together, and since then there's been one list of open decisions.\"", into: Shows influence, why: "A problem, an action, something that stays."}
  - {text: "\"I helped the new colleague a bit.\"", into: Undersells it, why: "With what, and what can they do today?"}
  - {text: "\"I wrote the template that all new services now start from.\"", into: Shows influence, why: "Others work differently today, without you in the room."}
:::

A caution about it: if you did **only** this, the interviewer will ask about your technical share. Tell at least one story in which both come together, as with Asha's login service.

## Pressure from above

Sometimes the only thing that helps is taking it to someone higher up. That's no defeat, if it's done in the right way: first together, then openly. "I suggested to Marek that we both go to our lead, each with our own view, and ask for a decision." Going behind someone's back sometimes wins the point and always costs the relationship. The listener will wonder which you did, so say it.

:::quiz
questions:
  - q: "Everyone liked your proposal in the meeting. Four weeks later nobody has done anything. What helps most?"
    options: ["Send the document again", "Ask their managers to insist on it", "Find the team that would benefit most, and do the first step with them", "Look for a better argument"]
    answer: 3
    why: They were convinced already. What's missing is a first step that costs little, and an example that others can see.
  - q: "What's the best evidence of influence?"
    options: ["It goes on, even though you've been on another project for months", "You held the presentation", "Nobody objected", "Your manager praised the idea"]
    answer: 1
    why: If it only works while you push, it was your effort. If it carries on without you, you've changed something.
:::

:::video
youtube_id: KClAPipnKqw
title: "Technical leadership and glue work - Tanya Reilly | #LeadDevNewYork"
channel: LeadDev
minutes: 28
why: "Watch how work that nobody sees is described in words that let you see what it's worth."
:::

:::think
prompt: |
  What do people in your team do differently today because of you, even when you're not there?
answer: |
  Perhaps a check in the build, a template, a question that's always asked in reviews now, or a meeting that no longer exists. Small is fine. If you find something, work backwards: who was against it at first, and what won them over? There's your story. If you find nothing, a small habit is a good project for the next quarter.
:::
