---
title: The same story, one level up
level: advanced
minutes: 13
summary: Junior, senior and staff engineers get the same questions. The answers differ in who found the problem, how many people it touched, and what's still there afterwards.
outcomes:
  - Recognise what makes an answer senior or staff
  - Tell your story at the size it really had
  - Prevent being offered a level below your experience
key_points:
  - Level shows in scope, in who set the goal, and in how long the effect lasts.
  - At senior level you solve a problem from start to finish. At staff level you find the right problem and get others to solve it.
  - Many people tell their stories a size too small, because they leave out the context.
  - Don't inflate. Three follow-up questions are enough to find the true size.
references:
  - {kind: article, title: Staff archetypes, url: "https://staffeng.com/guides/staff-archetypes/", source: Will Larson, minutes: 8, why: "Four different ways of being a staff engineer. Find out which one your stories tell of."}
  - {kind: video, title: I Coached an AWS Engineer Senior to Staff (Live), url: "https://www.youtube.com/watch?v=QbFgSk70Or0", source: A Life Engineered, minutes: 50, why: "A real coaching session about exactly this step."}
  - {kind: video, title: "What is a Principal Engineer at Amazon? With Steve Huynh", url: "https://www.youtube.com/watch?v=vZGycBUc1vM", source: The Pragmatic Engineer, minutes: 73, why: "What the work looks like two levels up."}
  - {kind: video, title: Behavioral Mock Interview with Staff ML Engineer, url: "https://www.youtube.com/watch?v=sa41eWwM7iI", source: Andrey Tech, minutes: 45, why: "A full practice interview at staff level."}
interview:
  - q: What's the most important thing you've worked on in the last two years, and why that?
    level: staff
    a: The "why that" is the real question. Say how you came to the problem, what else you could have done, and why this mattered more. Then the effect beyond your team, and what's still in place. If the problem was given to you, say so, and say what you changed about the assignment.
  - q: Tell me about a technical direction you set.
    level: staff
    a: Describe the state before, for example five services with five ways of handling errors. Then how you found out what the teams needed, what you deliberately left open, and how it was introduced without a command. Name someone who was against it and what you learned from them. Close with how it's going without you.
---
Three people answer the question "Tell me about a hard problem". All three worked on the same outage.

The first found the bug and fixed it. The second found the bug, and built an alarm and a test so that it can't come back. The third noticed that it was the fourth outage of this kind, asked why, and got three teams to change how they release.

Same outage, three levels. None of the answers is wrong. But if the third person tells only the first story, they'll be offered the first person's job.

## Four scales

:::slides
title: What grows from level to level
frames:
  - title: Who found the problem?
    text: "At the start, somebody gives you a problem. Later you're given a goal. Later still you find out which goal is worth having."
    viz:
      - type: table
        cols: [Mid-level, Senior, Staff]
        rows: [Problem, Reach, Way, Remains]
        cells: [[given, goal given, found it], ["", "", ""], ["", "", ""], ["", "", ""]]
        tones: {"0,0": active, "0,1": active, "0,2": active}
  - title: How far does it reach?
    text: "A part of a system, a whole system, several teams. It isn't about the number of users. It's about how many people work differently because of it."
    viz:
      - type: table
        cols: [Mid-level, Senior, Staff]
        rows: [Problem, Reach, Way, Remains]
        cells: [[given, goal given, found it], [a component, a system, several teams], ["", "", ""], ["", "", ""]]
        tones: {"1,0": active, "1,1": active, "1,2": active}
  - title: Who does the work?
    text: "First you do. Then you, together with others. Then mostly others, and you make sure that it fits together."
    viz:
      - type: table
        cols: [Mid-level, Senior, Staff]
        rows: [Problem, Reach, Way, Remains]
        cells: [[given, goal given, found it], [a component, a system, several teams], [does it, leads it, enables it], ["", "", ""]]
        tones: {"2,0": active, "2,1": active, "2,2": active}
  - title: What remains?
    text: "A solution, a solution that stays solved, or a way of working that prevents the next ten problems."
    viz:
      - type: table
        cols: [Mid-level, Senior, Staff]
        rows: [Problem, Reach, Way, Remains]
        cells: [[given, goal given, found it], [a component, a system, several teams], [does it, leads it, enables it], [a fix, no repeat, a new habit]]
        tones: {"3,0": active, "3,1": active, "3,2": active}
:::

The names of the levels differ between companies, and so do the boundaries. The direction is the same everywhere.

## Told a size too small

Most people who are placed too low didn't do too little. They left things out that seemed obvious to them.

:::compare
title: Asha's login service, three times
tabs:
  - label: As a task
    text: |
      "I built a login service that two products use. It issues tokens, has a rate limit, and runs on three servers."

      Sounds like good, solid work on an assignment.
  - label: As a senior
    text: |
      "We needed a secure login before an audit in ten weeks. I designed it, divided it up among three people, and dropped part of the scope in week five, so that we'd be on time. We passed, and in the first year it was down for eleven minutes in total."

      Start to finish, with decisions and a result that lasts.
  - label: As a step towards staff
    text: |
      "Two teams were about to build the same thing. **Nobody had noticed**, because they report to different managers. I found out that the real problem was waiting for changes. I suggested a model in which one team looks after a shared service and others may change it. Login was the first case. **Since then billing and search have adopted the same model**, without my being involved."

      The service itself is hardly mentioned any more. The story is about how the teams work.
:::

It's three times the same work, and each version is **true**. Which one you tell depends on the level you're applying for. If you don't know it, ask the recruiter beforehand: "What level is this interview for, and what do you look for there?" That's a perfectly normal question.

:::note
kind: warning
title: Don't inflate
text: |
  "I set the direction for the whole company" can be checked with three questions: Who was against it? What did you leave open? What happened in the team that didn't join in? If you were there, you'll have answers at once. If not, you lose the credibility of your real stories too.
:::

## What gets asked additionally

The higher the level, the less often there's one right answer. Expect questions such as:

- **What did you decide against, and why?** Anyone who sets priorities has turned something down.
- **Where were you wrong about the direction?** After a few years in a role with influence, everybody has such a case.
- **How did you know that it was worth it?** Not only that it worked.
- **What would have happened without you?** An uncomfortable question, and a fair one.

:::sort
prompt: Which level does the sentence suggest?
buckets: [Solid work on a task, Senior, Staff]
items:
  - {text: "\"I got the ticket on Monday, and it was live on Thursday.\"", into: Solid work on a task, why: "Reliable. The problem and its size were given."}
  - {text: "\"I noticed that we'd solved the same problem for the fourth time, and asked why.\"", into: Staff, why: "Looks for the pattern behind the cases."}
  - {text: "\"I took it from the first idea to running it, including what we left out.\"", into: Senior, why: "Whole responsibility for a whole problem."}
  - {text: "\"I advised against the project. We stopped it, and two teams had time for something else.\"", into: Staff, why: "Preventing the wrong thing often has more effect than building the right one."}
:::

:::quiz
questions:
  - q: "What moves a story most clearly towards staff level?"
    options: ["More technologies", "More users", "A longer project", "That you recognised a problem nobody had named, and others solve it differently today"]
    answer: 4
    why: Finding the problem and a lasting effect on others are the clearest signs. Size and duration alone aren't.
  - q: "Your strongest work was on an assignment, but you'd questioned and changed the assignment. How do you tell it?"
    options: ["Mention that you questioned it, and what changed because of that", "Claim that the idea was yours", "Leave the assignment out", "Choose another story"]
    answer: 1
    why: It's true, and it's exactly the kind of judgement they're looking for.
:::

:::video
youtube_id: QbFgSk70Or0
title: I Coached an AWS Engineer Senior to Staff (Live)
channel: A Life Engineered
minutes: 50
why: "Listen to how the coach asks for the reach and the reason, again and again, until the story has its proper size."
:::

:::think
prompt: |
  Take your main story and answer in one sentence each: Who noticed the problem? Who works differently today? What would have happened if you'd done nothing?
answer: |
  If you've never said one of the three answers aloud before, that's probably the piece you leave out. Work it into the first thirty seconds. And if the honest answers are "my lead", "nobody" and "somebody else would've done it", it's a good story for a task, but choose another for the level above.
:::
