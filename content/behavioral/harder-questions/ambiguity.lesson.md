---
title: When nobody knows exactly
level: intermediate
minutes: 12
summary: "\"Tell me about an unclear task\" asks how you make fog smaller, step by step, without waiting for the sun."
outcomes:
  - Tell apart what was unclear, the goal, the way or the responsibility
  - Show how you got to a first decision with small, cheap steps
  - Explain when you asked and when you simply began
key_points:
  - Say precisely what was unclear. "Everything" isn't an answer.
  - Good stories shrink the uncertainty with cheap steps before anything expensive is built.
  - Decide quickly what can be undone, and slowly what can't.
  - Write down assumptions and show them to people. That turns silent guesses into decisions.
references:
  - {kind: article, title: 2016 letter to shareholders, url: "https://www.aboutamazon.com/news/company-news/2016-letter-to-shareholders", source: "Amazon, Jeff Bezos", minutes: 23, why: "On decisions with about 70 percent of the information, and those you can take back."}
  - {kind: article, title: Staff archetypes, url: "https://staffeng.com/guides/staff-archetypes/", source: Will Larson, minutes: 8, why: "The more senior the role, the less clear the task. This shows what that looks like."}
  - {kind: video, title: "\"Tell Me About A Time You Had to Deal With Ambiguity\"", url: "https://www.youtube.com/watch?v=Fwsc5Hm6AIA", source: CareerVidz, minutes: 9, why: "A complete sample answer, not specific to software."}
interview:
  - q: Tell me about a project whose requirements were unclear.
    level: intermediate
    a: Say what exactly was missing, for example the goal ("make onboarding better") while the deadline was fixed. Then your first cheap steps, such as talking to five users and looking at where they gave up. Then the point at which you narrowed it down and had someone confirm it. Close with the result, and with one assumption that turned out wrong.
  - q: How do you decide when you have enough information?
    level: advanced
    a: I ask what a wrong decision would cost and whether it can be undone. If it can be undone cheaply, I decide soon and watch. If it can't, such as a public API or a data format, I spend more time and get a second opinion. And I ask whether further research could still change my decision at all. If not, I'm only putting it off.
---
"Make sign-up better." That was the whole assignment. No figure, no date, nobody to ask, because the person who'd written it was on holiday.

Some people wait two weeks at this point. Others start building at once. The question about unclear tasks is after those who do something third.

## What exactly is unclear?

"It was all very vague" is weak, because it doesn't show that you saw through the fog. There are usually three kinds, and each needs something different:

:::cards
title: Three kinds of fog
items:
  - {front: "The goal is unclear", back: "What does \"better\" mean? It helps to talk to those affected, look at the data, and suggest a definition that somebody can say yes or no to."}
  - {front: "The way is unclear", back: "The goal is fixed, but nobody has done this before. A small experiment helps, one that settles the riskiest question first."}
  - {front: "The responsibility is unclear", back: "Everyone thinks someone else is doing it. It helps to say aloud: \"I'll take this on until Friday, unless someone objects.\""}
:::

If you say in your answer *which* kind it was, you've already shown judgement before the story really gets going.

## Making the fog smaller

:::slides
title: Asha's sign-up assignment
frames:
  - title: What is known?
    text: "\"Make sign-up better.\" Asha writes down what's known, what's assumed and what's open. That takes half an hour."
    viz:
      - type: table
        cols: [Known, Assumed, Open]
        cells: [["There's a sign-up", "It loses people", "Where exactly?"], ["It has 5 steps", "It's too long", "How many?"], ["", "", "What's better?"]]
        tones: {"0,2": amber, "1,2": amber, "2,2": amber}
  - title: Look at the cheapest source first
    text: "Before talking to anyone: the numbers are already there. Out of 100 people, 38 give up at step 4. That's where the phone number is asked for."
    viz:
      - type: array
        title: "Still there after each step, of 100"
        values: [100, 94, 90, 52, 49]
        tones: {3: bad}
        index: false
  - title: Ask a handful of people
    text: "Five short conversations. Three say the same: \"I didn't know what you wanted my number for.\" So length wasn't the problem. An assumption has fallen."
    viz:
      - type: table
        cols: [Known, Assumed, Open]
        cells: [["It loses 38 at step 4", "", "What's better?"], ["The number feels odd", "", ""]]
        tones: {"0,0": found, "1,0": found, "0,2": amber}
  - title: Offer a definition
    text: "Asha writes to the manager: \"I take 'better' to mean that fewer than 20 give up at step 4. I'd start by making the number optional. Is that what you meant?\" A yes is easy now."
    viz:
      - type: lines
        values: ["Goal: fewer than 20 of 100 give up at step 4", "First step: phone number optional", "Not now: redesign all five steps"]
        tones: {0: done, 1: done, 2: dim}
:::

Look at the last frame. Asha doesn't ask "what do you want?", which only hands the fog back. Asha suggests something **that can be wrong**. People find it much easier to correct a suggestion than to answer an open question.

:::note
kind: insight
title: Written assumptions
text: |
  An assumption in your head is a guess. An assumption in a message is an offer: "I'm working on the basis that we only need this for Europe. If that's wrong, tell me by Thursday." Nobody has to reply, and still everyone had the chance.
:::

## Decide now or keep looking?

Not every open question deserves the same care. Two questions help:

1. **Can I take it back?** An optional field on a form can be turned back within an hour. A data format that three partners have built in stays for years.
2. **Would more information change my decision?** If you'd do the same thing in any case, stop researching.

:::sort
prompt: Decide quickly, or take your time?
buckets: [Decide quickly, Take your time]
items:
  - {text: "The wording of a button", into: Decide quickly, why: "Can be changed in minutes, and you learn more from real use."}
  - {text: "The names in an API that customers will build against", into: Take your time, why: "Once others depend on it, every change is expensive."}
  - {text: "Which of two libraries for an internal tool, behind an interface of your own", into: Decide quickly, why: "Your interface makes the choice reversible."}
  - {text: "Deleting old customer data", into: Take your time, why: "What's gone is gone. Move it somewhere first, and delete later."}
  - {text: "Trying the feature with five percent of users", into: Decide quickly, why: "Small and easy to turn off. That's what such trials are for."}
:::

Say this difference aloud in your story: "We could've undone it in an hour, so I didn't wait for the third opinion." That's a sentence experienced interviewers underline.

## Asking isn't weakness

Some people tell this story so that they come out as lone heroes: no information, no help, and it still worked. It sounds brave, but it makes people nervous. What if the lone hero had run in the wrong direction?

:::compare
tabs:
  - label: Waited
    text: "\"I asked for clearer requirements and started when I got them.\" Two weeks passed. That's no evidence that you can handle uncertainty."
  - label: Charged ahead
    text: "\"I just got going and rebuilt the whole sign-up.\" Perhaps it was good. Perhaps it was three months for the wrong thing."
  - label: Felt the way forward
    text: "\"I looked at the numbers, spoke to five people, and suggested a goal. After a day I had a yes, and after a week a first version for a tenth of users.\" Small steps, each with something learned."
:::

:::quiz
questions:
  - q: "You get a vague assignment, and the person who wrote it can't be reached for two weeks. What's the best first step?"
    options: ["Wait, so as not to do anything wrong", "Collect what's known, take a small step that can be undone, and share your assumptions in writing", "Build the largest version, so that everything's covered", "Pass the assignment on to someone else"]
    answer: 2
    why: It moves things forward, costs little if you were wrong, and gives others the chance to correct you.
  - q: "Which sentence shows the best judgement?"
    options: ["\"We discussed it until everyone agreed.\"", "\"I always decide by gut feeling.\"", "\"The data format couldn't be changed later, so I took a week for it. The rest I decided the same day.\"", "\"I researched every option thoroughly.\""]
    answer: 3
    why: It adapts the effort to what a mistake would cost.
:::

:::think
prompt: |
  Which piece of work from last year began with a sentence of fewer than ten words? What was unclear about it: the goal, the way or the responsibility?
answer: |
  That's probably your story for this question. Look for the **first cheap step** that made things clearer, and for an **assumption that was wrong**. The wrong assumption makes the story credible, since in real fog nobody guesses everything right.
:::
