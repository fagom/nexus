---
title: What they listen for
level: beginner
minutes: 12
summary: The behavioural round has a marking scheme, like any other. Once you can see it, the questions stop feeling personal.
outcomes:
  - Name the signals behind a behavioural question
  - Tell a claim from evidence, in your own answers
  - Explain how this round affects your level and not only the yes or no
key_points:
  - Interviewers collect evidence about a few signals and write it down. They aren't judging whether you're likeable.
  - A question is a door to a signal. Many different questions open the same door.
  - Evidence is something you did, in a real situation, with a result. A claim is an opinion about yourself.
  - The size of your stories often decides the level you're offered.
references:
  - {kind: course, title: Why the behavioral matters, url: "https://www.hellointerview.com/learn/behavioral/course/why-the-behavioral-matters", source: Hello Interview, why: "The opening chapter of a course co-written by a former hiring-committee member."}
  - {kind: video, title: Behavioral Interview Discussion with Ex-Meta Hiring Committee Member, url: "https://www.youtube.com/watch?v=bBvPQZmPXwQ", source: Hello Interview, minutes: 40, why: "How the round looks from the side of the people who decide."}
  - {kind: docs, title: Structured interviews, url: "https://www.opm.gov/policy-data-oversight/assessment-and-selection/structured-interviews/", source: US Office of Personnel Management, minutes: 7, why: "Why employers ask everyone the same questions and mark against a scale."}
  - {kind: article, title: "Behavioral interviews for software engineers: how to prepare", url: "https://www.techinterviewhandbook.org/behavioral-interview/", source: Tech Interview Handbook, minutes: 10, why: "A compact overview of the format at large companies."}
interview:
  - q: Why do you think we ask about past situations and not only about technical knowledge?
    level: beginner
    a: Because knowing how something should be done and doing it under pressure are different things. A past situation shows what I did when the deadline was close or people disagreed. It isn't a perfect prediction, but it's better evidence than asking what I would do in theory.
  - q: How would you describe yourself as a colleague?
    level: beginner
    a: I'd pick one trait and prove it. For example, "I tell people early when something is slipping. In March I saw that our import job would miss its date by a week. I told the product manager the same day, with two options, and we shipped the smaller one on time." One proven trait is worth more than five adjectives.
---
Two people apply for the same job. Both write good code. In the last conversation of the day each is asked: "Tell me about a disagreement with a colleague."

The first says: "I'm a very collaborative person. I always listen to both sides." The second says: "In May a colleague wanted to rewrite our payment service, and I didn't. Here's what we did." Only one of them has given the interviewer something to write down.

## There's a form on the other side

In most larger companies the interviewer isn't having a chat. They have a short list of **signals** to look for, and afterwards they write a report with evidence for each. Someone who never met you may read that report and decide.

The names differ from company to company. The ideas hardly do:

:::cards
title: Six signals you'll meet almost everywhere
items:
  - {front: "Ownership", back: "Do you take care of a problem until it's solved, even when part of it isn't your job?"}
  - {front: "Dealing with people", back: "Can you disagree, help and be helped, without leaving damage behind?"}
  - {front: "Judgement", back: "When you couldn't have everything, how did you choose, and what did you give up?"}
  - {front: "Working without a map", back: "What do you do when nobody can tell you exactly what's needed?"}
  - {front: "Growth", back: "Do you notice your own mistakes, and does something change afterwards?"}
  - {front: "Reach", back: "How far does your work spread: one task, a team, several teams?"}
:::

This helps you more than any list of a hundred questions. There are endless questions and only a handful of signals.

## A question is a door

"Tell me about a conflict." "Tell me about a decision you disagreed with." "When did you last change your mind?" Those are three doors into the same room. All of them lead to how you deal with people and with being wrong.

So when you hear a question, ask yourself quietly: *what do they want to learn?* Then choose a story that shows exactly that.

:::sort
prompt: Which signal is the question mainly after?
buckets: [Ownership, Dealing with people, Judgement, Growth]
items:
  - {text: "Tell me about something you built that you'd do differently today", into: Growth, why: "They want to hear what you learned, and whether it changed what you do."}
  - {text: "When did you do something nobody had asked you to do?", into: Ownership, why: "You saw a gap and closed it."}
  - {text: "Tell me about a time you had to cut scope", into: Judgement, why: "They want your reasons for keeping one thing and dropping another."}
  - {text: "How did you work with someone you found difficult?", into: Dealing with people, why: "The other person matters less than how you behaved."}
  - {text: "Tell me about a problem that came back after it was fixed", into: Ownership, why: "Did you stop at the symptom, or stay until the cause was gone?"}
:::

## Claims and evidence

"I'm good under pressure" is a claim. The interviewer can't write it down, because anyone could say it. Evidence has three parts: a **real situation**, something **you did**, and **what came of it**.

:::compare
title: The same person, twice
tabs:
  - label: Claim
    text: |
      "I'm quite a proactive person. I like to take initiative, and quality is important to me. My team would say that too."

      The interviewer writes: *says they're proactive.* That's no evidence, so it counts for almost nothing.
  - label: Evidence
    text: |
      "Our nightly export failed about once a week, and whoever was on call restarted it by hand. Nobody owned it. I spent two afternoons going through a month of failures and found that they all came from one slow customer. I moved that customer into a run of its own. Since then we've had one failure in four months."

      The interviewer writes: *found an unowned problem, looked at data first, fixed the cause, can name the effect.*
:::

The second answer doesn't contain a single flattering word about the speaker. It doesn't need one.

:::note
kind: insight
title: Say "I" where it was you
text: |
  Teams do things together, and it's decent to say so. But a report can't hire a team. "**We** decided to split the service, and **I** designed the migration and ran it" is fair to your colleagues and clear about you. If every sentence starts with "we", the interviewer has to ask, and sometimes they don't.
:::

## It decides the level too

Many people think of this round as a hurdle: be friendly, don't say anything silly, and you're through. That's expensive, because the round has a second job. It helps to decide **which level** you're offered.

Suppose you say you fixed a bug in your component. That's a good story for someone at the start. If you're applying as a senior engineer, the listener wonders where the larger story is. Was there none, or did you forget to tell it? Either way, the report says "worked on well-defined tasks".

:::slides
title: How one answer becomes a decision
nodes:
  you: user 0,1 You
  int: user 3,1 Interviewer
  rep: doc 6,1 Report | evidence per signal
  com: crowd 9,1 Committee | never met you
  dec: note 9,3 Decision | yes or no, and level
frames:
  - title: You tell a story
    text: For five minutes the interviewer hears a situation, your actions and a result.
    links: ["you ~> int: story"]
  - title: They write down evidence
    text: "Only what can be pinned to a signal ends up in the report. Tone and charm hardly do."
    links: ["int ~> rep: notes"]
  - title: Others read it
    text: The people who decide often have nothing but the text. What you didn't say doesn't exist for them.
    links: ["rep ~> com: reads"]
  - title: Two decisions
    text: Is there enough for a yes? And how big were the problems this person handled? The second answer sets the level.
    links: ["com ~> dec: decides"]
:::

The process isn't the same everywhere. In a small company the person across from you may decide alone, and right away. Clear evidence helps there as well.

:::quiz
questions:
  - q: "You're asked about a conflict, and the only good story you have is one where you were wrong. What do you do?"
    options: ["Tell a different, weaker story in which you were right", "Say you rarely have conflicts", "Tell it, including the moment you noticed you were wrong", "Turn it round so that the other person was wrong"]
    answer: 3
    why: Noticing a mistake and acting on it is strong evidence for growth and for dealing with people. "I rarely have conflicts" gives them nothing to write.
  - q: "Which sentence is evidence?"
    options: ["I cut our release time from two days to three hours by automating the checks", "I'm passionate about developer experience", "Everyone knows I care about quality", "I always go the extra mile"]
    answer: 1
    why: It has an action, a method and a result. The others are opinions about yourself.
:::

:::video
youtube_id: bBvPQZmPXwQ
title: Behavioral Interview Discussion with Ex-Meta Hiring Committee Member
channel: Hello Interview
minutes: 40
why: "Listen for what gets written down and what doesn't. It's the best preparation for the next two lessons."
:::

:::think
prompt: |
  Take the sentence you most like to say about yourself at work, such as "I'm thorough". When was that last true in a way that cost you something?
answer: |
  The cost is what makes it believable. "I'm thorough" becomes "I held back a release by a day because the numbers in the test report didn't add up, and we found a currency error." If nothing comes to mind, it may be a wish more than a trait. Then look for what you **really** did last year, and see which trait that shows. The next lesson does exactly that.
:::
