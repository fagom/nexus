---
title: Finding your stories
level: beginner
minutes: 13
summary: You've done more than you remember. Collect it first, then pick eight stories that cover almost any question.
outcomes:
  - Recover forgotten work from traces you left behind
  - Choose a small set of stories that covers all the signals
  - Judge whether a story is big and recent enough
key_points:
  - Search your traces first. Memory gives you last month and the disasters.
  - Six to eight good stories cover nearly every question, because each one shows several signals.
  - Put the stories in a grid against the signals, and look for the empty columns.
  - Prefer stories in which something was hard, you made a choice, and you know how it ended.
references:
  - {kind: article, title: "Get your work recognized: write a brag document", url: "https://jvns.ca/blog/brag-documents/", source: Julia Evans, minutes: 13, why: "The best-known argument for writing down what you did, with a template."}
  - {kind: article, title: The 30 most common behavioral questions, url: "https://www.techinterviewhandbook.org/behavioral-interview-questions/", source: Tech Interview Handbook, minutes: 8, why: "Use it as a test: which of your stories would answer each one?"}
  - {kind: video, title: "Behavioral Interview: Common Questions Broken Down by Ex-Meta & Amazon Senior Managers", url: "https://www.youtube.com/watch?v=CAda15Tawlg", source: Hello Interview, minutes: 67, why: "Goes through the usual questions and what each one is looking for."}
interview:
  - q: Tell me about something you've done that you're proud of but that nobody noticed.
    level: beginner
    a: A good answer names quiet, useful work and why it mattered. For example, writing the restore instructions nobody had tested, trying them out, and finding that the backup was missing a table. It shows ownership without an audience. End with what it prevented, or made possible.
  - q: What have you worked on in the last six months?
    level: beginner
    a: Give two or three pieces of work, each with its purpose and your part, and say which you'd like to go into. That lets the interviewer choose, and leads the conversation to stories you've prepared. Avoid a list of ticket titles.
---
"Tell me about a time when…" And suddenly your head is empty. Three years of work, and all you can think of is last Tuesday.

That isn't a lack of experience. Memory isn't sorted by interview question. So do the sorting beforehand, at home, with a cup of tea.

## Follow your traces

Don't start by thinking. Start by looking. You've left traces everywhere:

- your merged pull requests, sorted by the longest discussions
- design documents and the comments beneath them
- your calendar: what was that weekly meeting in spring about?
- incident reports with your name in them
- feedback, performance reviews, thank-you messages
- tickets that stayed open for a very long time

Write one line for each thing you find. No polishing and no judging yet. After an hour most people have thirty to fifty lines, and are surprised by ten of them.

:::note
kind: tip
title: Mind what belongs to your employer
text: |
  Collect in your own words, on your own device, and leave out customer names, internal figures and code. "A large retail customer" and "about a third faster" are quite enough for an interview. If you can't tell a story without a secret, choose a different one.
:::

## What makes a line a story

Most of the lines are tasks: "Upgraded the library." A story needs a bit more. Ask of each line:

1. **Was it hard?** Technically, or between people, or because time was short.
2. **Did I choose something?** If there was only one way, it says nothing about your judgement.
3. **Do I know how it ended?** Ideally with a number, but at least with a difference somebody noticed.

:::sort
prompt: Is it a story yet?
buckets: [Good story, Only a task, Needs its ending]
items:
  - {text: "Upgraded the framework from version 4 to 5 following the guide", into: Only a task, why: "No choice and no difficulty. It becomes a story if the guide was wrong and you had to decide something."}
  - {text: "Convinced two teams to share one login service, which saved us a second audit", into: Good story, why: "People, a decision and a result."}
  - {text: "Rewrote the search page to make it faster, then changed teams", into: Needs its ending, why: "Ask a former colleague what happened. One message can save a good story."}
  - {text: "Found out why invoices were sometimes sent twice, and stopped it", into: Good story, why: "A hard problem, and an ending that anyone understands."}
  - {text: "Attended the weekly planning meeting", into: Only a task, why: "Being there isn't doing something."}
:::

## Eight are enough

You don't need a story for each question. You need a few that are **rich**. One good story about a difficult migration can answer questions on planning, conflict, mistakes and results, depending on which part you put first.

Lay out a grid: stories down the side, signals along the top.

:::slides
title: Asha fills in the grid
frames:
  - title: Three stories straight away
    text: "Asha is a backend developer with four years of experience. Three stories come at once. All three are technical."
    viz:
      - type: table
        cols: [Owner, People, Judge, Unclear, Growth, Reach]
        rows: [Double invoices, Slow export, Migration]
        cells: [["●", "", "●", "", "", ""], ["●", "", "●", "", "", ""], ["●", "", "●", "", "", "●"]]
  - title: Look at the empty columns
    text: "Nothing on people, nothing on unclear tasks, nothing on growth. Those are exactly the questions that would have caught Asha out."
    viz:
      - type: table
        cols: [Owner, People, Judge, Unclear, Growth, Reach]
        rows: [Double invoices, Slow export, Migration]
        cells: [["●", "", "●", "", "", ""], ["●", "", "●", "", "", ""], ["●", "", "●", "", "", "●"]]
        tones: {"0,1": bad, "1,1": bad, "2,1": bad, "0,3": bad, "1,3": bad, "2,3": bad, "0,4": bad, "1,4": bad, "2,4": bad}
  - title: Search with a purpose
    text: "Now Asha goes back to the traces with a clear question. The argument about the shared login service. The feature that nobody used. The new colleague who had been stuck for weeks."
    viz:
      - type: table
        cols: [Owner, People, Judge, Unclear, Growth, Reach]
        rows: [Double invoices, Slow export, Migration, Shared login, Unused feature, New colleague]
        cells: [["●", "", "●", "", "", ""], ["●", "", "●", "", "", ""], ["●", "", "●", "", "", "●"], ["", "●", "●", "", "", "●"], ["●", "", "", "●", "●", ""], ["", "●", "", "", "●", ""]]
        tones: {"3,1": found, "3,5": found, "4,3": found, "4,4": found, "5,1": found, "5,4": found}
  - title: Drop the double
    text: "Double invoices and slow export show the same thing. Asha keeps the stronger one ready and the other in reserve. Five or six stories, and every column has at least one."
    viz:
      - type: table
        cols: [Owner, People, Judge, Unclear, Growth, Reach]
        rows: [Double invoices, Migration, Shared login, Unused feature, New colleague]
        cells: [["●", "", "●", "", "", ""], ["●", "", "●", "", "", "●"], ["", "●", "●", "", "", "●"], ["●", "", "", "●", "●", ""], ["", "●", "", "", "●", ""]]
        tones: {"0,0": done, "1,5": done, "2,1": done, "3,3": done, "4,4": done}
:::

We'll meet Asha and the shared login service again. The story runs through this whole course.

## Recent, large, and yours

When you can choose, three things tip the scales:

- **Recent.** The last two or three years. Older is fine for something exceptional, but then the listener wonders what has happened since.
- **Large enough for your level.** A senior engineer with only small bug stories undersells themselves, as we saw.
- **Really yours.** The most impressive project is no use if you only watched. The first follow-up question exposes it.

What if you've only just started? Then stories from a degree, an internship, volunteering or an open-source project are perfectly good. "Four of us had to hand in on Friday, and one person had stopped answering" is a real conflict with a real deadline.

:::quiz
questions:
  - q: "You have six stories. All of them are about technical problems you solved alone. What's your next step?"
    options: ["Add a seventh that's even harder technically", "Look specifically for situations with other people in them", "Learn standard answers for the people questions", "Mention in each story that you're a team player"]
    answer: 2
    why: The empty columns are where questions will catch you. Learned answers fall apart at the first follow-up.
  - q: "Your best story is seven years old. What do you do with it?"
    options: ["Tell it, and leave out when it was", "Move it to last year", "Prefer a newer one, and keep the old one for when nothing else fits", "Never tell it"]
    answer: 3
    why: Changing the date is a lie, and it tends to come out. An old story isn't forbidden, it's just weaker evidence of how you work today.
:::

## Keep the list alive

The hour of digging gets shorter if you do it four times a year. Put a reminder in your calendar, and add three lines a quarter. That helps with your next review as well, and not only with interviews.

:::read
title: "Get your work recognized: write a brag document"
url: https://jvns.ca/blog/brag-documents/
source: Julia Evans
minutes: 13
why: "A friendly template for exactly this list. It also explains why it's fine to write down your own successes."
:::

:::think
prompt: |
  Write down five lines from the past twelve months now. Which signal is missing?
answer: |
  For most engineers it's **dealing with people** or **growth**, because technical work leaves more traces than conversations do. Look for them in places without code: a meeting that got loud, a review with forty comments, a decision that went against you, someone you helped. If you still find nothing, ask a colleague: "What do you remember of me last year?" They often name the thing you'd filed under "obvious".
:::
