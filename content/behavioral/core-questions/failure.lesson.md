---
title: Failure and mistakes
level: beginner
minutes: 12
summary: Choose a real mistake, own it in one sentence, and spend the rest of the time on what changed.
outcomes:
  - Pick a mistake that's real, yours and over
  - Take responsibility without beating yourself up
  - Show a change that somebody else could check
key_points:
  - A strength in disguise isn't a mistake. Everyone sees through it.
  - Say what you did wrong in one plain sentence, early on.
  - The lesson only counts if something is different now, such as a check, a habit or a rule.
  - Answer the weakness question in the same way, with a real one and what you do about it.
references:
  - {kind: docs, title: "Postmortem culture: learning from failure", url: "https://sre.google/sre-book/postmortem-culture/", source: Google SRE Book, minutes: 10, why: "How to describe a failure without blame and without hiding anything. The same tone works in an interview."}
  - {kind: video, title: "Tell Me About a Time You Failed (Sample Answer included)", url: "https://www.youtube.com/watch?v=yidXECtZCOg", source: Jeff Su, minutes: 6, why: "A short example with a structure."}
  - {kind: video, title: Blameless Postmortem Culture In Software Engineering, url: "https://www.youtube.com/watch?v=Fv0nwb1Qn6A", source: Clément Mihailescu, minutes: 9, why: "Why good teams talk about mistakes this way."}
interview:
  - q: Tell me about a mistake that affected other people.
    level: intermediate
    a: State the mistake and its effect in two sentences, with no excuses. Then the first hour, who you told and how you limited the damage. Then the cause beneath the mistake, and what's been different since. Finish with evidence that the change works, for example that the new check has caught something twice.
  - q: What's your greatest weakness?
    level: beginner
    a: Name a real one that isn't at the heart of the job, and what you do about it. "I tend to go quiet when I'm stuck, and used to lose a day that way. Now I set a timer for an hour and then ask, with a note on what I've tried." It's honest and shows that you manage yourself. "I'm a perfectionist" has worn out.
---
"What was your biggest failure?"

"I once worked too hard on a project, because quality is so important to me."

Everyone in the room knows what just happened. The question was a chance to win trust, and it was used to hide. A real, moderately embarrassing mistake would have been worth more.

## Why they ask

Anybody who does things makes mistakes. The interviewer knows that, and has a few of their own. What they don't know is what happens **after** yours:

- Do you notice it yourself, or do others have to tell you?
- Do you say it right away, or once it can't be hidden?
- Does it happen to you again?

:::sort
prompt: Is this mistake a good choice?
buckets: [Good choice, A dodge, Too risky]
items:
  - {text: "Deleted a table because you thought you were on the test system", into: Good choice, why: "Real, yours, and with a clear lesson that can be built in."}
  - {text: "\"I care too much\"", into: A dodge, why: "A compliment with a sad face."}
  - {text: "Built a feature for three months that nobody used, without asking users first", into: Good choice, why: "A mistake of judgement. For experienced people it's often more interesting than a technical one."}
  - {text: "\"The project failed because the other team was late\"", into: A dodge, why: "It may be true. It just isn't your mistake."}
  - {text: "Knowingly covered up a security problem", into: Too risky, why: "That's a question of honesty. No lesson learned makes up for it here."}
:::

## One sentence, no fog

The hardest part of the answer is also the shortest: saying what **you** did wrong. Say it early and plainly. Then breathe.

:::compare
title: Asha's feature that nobody used
tabs:
  - label: Fog
    text: |
      "There were some misunderstandings about the requirements, and it turned out that the feature wasn't accepted as hoped. Communication could have been better."

      Nobody has done anything here. Mistakes "were made". The listener notices, and starts to dig.
  - label: Self-punishment
    text: |
      "It was terrible, I felt awful, I'd wasted everybody's time, I still think about it…"

      Now the interviewer has to comfort you. And they still don't know what changed.
  - label: Clear
    text: |
      "I spent three months building a report that hardly anybody opened. **I'd never asked a single user whether they needed it.** The request came from sales, and I took it as given."

      One sentence about the mistake, without an excuse and without drama.
:::

## What changed

Now comes the part you should spend most of the time on. "I learned to communicate better" is a wish. A lesson that counts is **built in**, so that it works even on a bad day.

:::slides
title: From the mistake to a change that lasts
frames:
  - title: What happened
    text: "Facts first. No adjectives."
    viz:
      - type: lines
        values: ["Three months of work", "Four users in the first quarter"]
        tones: {1: bad}
  - title: The cause under the cause
    text: "Not \"I wasn't careful\". Ask what made the mistake easy to make."
    viz:
      - type: lines
        values: ["Three months of work", "Four users in the first quarter", "Nobody had spoken to a user", "Our template for new work never asks who it's for"]
        tones: {2: amber, 3: active}
  - title: What's different now
    text: "Something that others can see and check. Here: a line in the template, and a rough version after a week."
    viz:
      - type: lines
        values: ["The template now asks: which three users have we talked to?", "I show a rough version after one week"]
        tones: {0: found, 1: found}
  - title: The proof
    text: "The best ending: it has already worked once."
    viz:
      - type: lines
        values: ["The template now asks: which three users have we talked to?", "I show a rough version after one week", "In autumn we dropped an idea after four days, because none of the three wanted it"]
        tones: {2: done}
:::

That last line turns a three-month failure into a good ending. Four days are much cheaper than three months.

:::note
kind: tip
title: What if it was an outage?
text: |
  Tell the first hour too: when you noticed, whom you told, how you stopped the damage before you looked for the cause. "I reported it myself after ten minutes, before I knew what it was" is a sentence people remember.
:::

## The weakness question

"What's your greatest weakness?" is the same question in a different coat. The recipe is the same too: a real weakness, and what you **do** about it.

It should be true, and it shouldn't be the core of the job. Someone who looks after databases and says they're careless with data has a problem. "I find it hard to speak up in large groups" is something almost anyone can live with. Particularly if you add: "So I write my point down beforehand and send it round before the meeting."

:::quiz
questions:
  - q: "What should take up the most time in your answer?"
    options: ["The background, so that the mistake becomes understandable", "How bad you felt", "Who else was involved", "What changed afterwards, and how you know it works"]
    answer: 4
    why: The mistake is the ticket. The change is what gets written down.
  - q: "Which lesson is the most convincing?"
    options: ["\"The script now shows the server's name in red and asks for it to be typed in\"", "\"I'm more careful now\"", "\"I learned how important communication is\"", "\"I'd never do that again\""]
    answer: 1
    why: It works even when you're tired, and for your colleagues as well. Good intentions don't last until Friday evening.
  - q: "What do you do if you can't think of a real mistake?"
    options: ["Say that you haven't made any big ones", "Tell a success story with a small hitch", "Look at incident reports, reverted changes and projects that faded away, before the interview", "Take one from a colleague"]
    answer: 3
    why: Everyone has some. Memory is just good at hiding them. Your traces aren't.
:::

:::read
title: "Postmortem culture: learning from failure"
url: https://sre.google/sre-book/postmortem-culture/
source: Google SRE Book
minutes: 10
why: "Read it for the tone. It names what went wrong without looking for a culprit, and always ends with something that gets changed."
:::

:::think
prompt: |
  Take a mistake from the last two years. If a new colleague were in the same position tomorrow, would it happen to them too?
answer: |
  If **yes**, only you have learned something, and the trap's still there. Perhaps you can still remove it this week: a check, a warning, a line in the instructions. Then you've got a much better ending, and one that's true. If **no**, that is your ending. Say precisely what would stop them today.
:::
