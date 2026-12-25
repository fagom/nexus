---
title: The questions you ask
level: advanced
minutes: 11
summary: The last ten minutes belong to you. Use them to find out what the job is really like, since nobody will tell you unasked.
outcomes:
  - Ask questions that can't be answered with a slogan
  - Choose the right question for the person in front of you
  - Read the answers, including what isn't said
key_points:
  - Ask for the last time something happened, and not how it is in general.
  - Ask different people the same question and compare.
  - Choose two or three questions about what you can't live with.
  - Your questions are remembered, and they show how you think.
references:
  - {kind: article, title: Questions I'm asking in interviews, url: "https://jvns.ca/blog/2013/12/30/questions-im-asking-in-interviews/", source: Julia Evans, minutes: 5, why: "A list that many people have been borrowing from for years."}
  - {kind: code, title: Reverse interview, url: "https://github.com/viraptor/reverse-interview", source: viraptor on GitHub, why: "A long collection, sorted by subject and translated into many languages. Pick three."}
  - {kind: article, title: Best end-of-interview questions to ask, url: "https://www.techinterviewhandbook.org/final-questions/", source: Tech Interview Handbook, minutes: 6, why: "Short, with a hint of what each question reveals."}
interview:
  - q: Do you have any questions for me?
    level: beginner
    a: Yes, always. Ask something this person in particular can answer, about their last week, their last disagreement, or what surprised them after they joined. If everything really has been covered, say so and build on something. "You mentioned the move to the new platform. What's the hardest part of it at the moment?"
  - q: What would make you turn down an offer from us?
    level: advanced
    a: Name one real condition calmly, with the reason. For instance, being on call every other week, or no contact with the people who use the product. It isn't a threat. It helps both sides to find out early, and shows that you're choosing too.
---
"So, do you have any questions for me?"

"No, I think everything's been covered, thank you!"

It sounds polite. And you've just given away the only ten minutes of the day in which **you** get to look. You may be spending forty hours a week here for the next few years. You'd ask more questions about a used bicycle.

## Slogan or story

A question can be good and still get you nothing. "How's the culture here?" always brings the same reply: "Great, very open, we support one another." It's probably even meant. You just don't know anything afterwards.

The trick is the same one they used on you: ask for **the last time**.

:::compare
title: The same subject, asked twice
tabs:
  - label: Gets a slogan
    text: |
      - How's the work-life balance?
      - Do you value quality?
      - Is there room to grow?
      - How do you deal with mistakes?
  - label: Gets a story
    text: |
      - When did somebody last get called at night, and what for?
      - What did you last hold back because it wasn't good enough?
      - Who was last promoted in your team, and what had they done?
      - What changed after the last big outage?
:::

If the reply comes promptly and with details, there's something to it. If the person says "hmm, good question", looks at the ceiling and then tells you something general, you've learned something too.

## Who can tell you what?

:::sort
prompt: Whom do you ask?
buckets: [Recruiter, Future colleague, Future manager]
items:
  - {text: "What's the pay range for this level?", into: Recruiter, why: "That's their field, and they expect the question."}
  - {text: "What annoyed you last week?", into: Future colleague, why: "Nobody else can say it so honestly."}
  - {text: "What should I have achieved after six months, so that you'd say it was a good choice?", into: Future manager, why: "They'll be judging you by it. Best to know now."}
  - {text: "How long does it take from finished code to users?", into: Future colleague, why: "The people who release every week know the real answer."}
  - {text: "How did you handle it the last time somebody in your team disagreed with you?", into: Future manager, why: "You'll disagree with them at some point."}
  - {text: "How many more rounds are there, and when will I hear from you?", into: Recruiter, why: "Interviewers often don't know."}
:::

If you're meeting several people, ask **two of them the same question**, for example: "What's the team's most important goal at the moment?" If you get two quite different answers, that's perhaps the most important information of the day.

## Find out about your deal-breakers

You can't ask everything. So think beforehand: what would make me leave within a year? For one person it's being on call, for another a manager who has to approve every line. Take those **two or three** and find out about them.

:::cards
title: If this matters to you, ask that
items:
  - {front: "Sleep", back: "\"How often is one person on call, and how often did the phone really ring last month?\""}
  - {front: "Learning", back: "\"What have you learned here in the last six months that you didn't know before?\""}
  - {front: "Good engineering", back: "\"If you could fix one thing in the code, what would it be? Why hasn't it been done yet?\""}
  - {front: "Stability", back: "\"How has the team changed in the past year?\" Ask calmly about departures. It's a fair question."}
  - {front: "Influence", back: "\"Tell me about the last idea that came from the team and was built.\""}
:::

:::note
kind: insight
title: The second half of the reply
text: |
  The first half is what people always say. Then wait two seconds before you go on. Very often a second half follows, starting with "though, to be honest…". That's what you came for.
:::

## Reading the answers

Not every grumble is a warning sign. Every team has old code and too little time. It's worth listening for how they speak about it:

- **Good:** "Our tests are slow. Two people are working on it at the moment, and it's gone from forty minutes to twenty-five." They know the problem and are doing something.
- **Careful:** "Yes, the tests are slow, it's always been like that here." Nobody expects it to change any more.
- **Bad:** "We have no problems." Either that isn't true, or people aren't allowed to say so.

:::quiz
questions:
  - q: "Which question tells you the most about how a team deals with mistakes?"
    options: ["Do you have a good culture around mistakes?", "Are your postmortems blameless?", "How important is quality to you?", "What did you change after your last outage?"]
    answer: 4
    why: It asks about something that happened. The first two can be answered with "yes".
  - q: "Your future manager says the main goal is stability. A developer says it's new features at any price. What do you do?"
    options: ["Ignore it, since everyone sees things differently", "Ask about it openly, for example how they decide when the two collide", "Turn the job down at once", "Believe the manager, since they decide"]
    answer: 2
    why: The contradiction is a gift. How they react to it tells you how such things are settled there.
:::

:::read
title: Questions I'm asking in interviews
url: https://jvns.ca/blog/2013/12/30/questions-im-asking-in-interviews/
source: Julia Evans
minutes: 5
why: "Copy out the three that apply to you. More than that won't fit into ten minutes."
:::

:::diagram
title: What you know after a good day of interviews
caption: "Every person sees a different part. Only together do they make a picture."
nodes:
  you: user 4,1.5 You
  r: user 0,0 Recruiter | pay, process
  m: user 8,0 Manager | expectations
  c1: user 0,3 Developer | everyday life
  c2: user 8,3 Neighbouring team | reputation
links: ["r -> you: range, dates", "m -> you: after 6 months", "c1 -> you: last week", "c2 -> you: how it is to work with them"]
hot: [you]
:::

:::think
prompt: |
  What bothered you most in your last job? Turn it into a question that nobody can answer with "yes, of course".
answer: |
  Start with "When did you last…", "Tell me about the last…" or "What happened after…". For example, "decisions took for ever" becomes: "What was the last decision that took you longer than a month, and what was it stuck on?" Ask it in **every** interview from now on. After three companies you'll have something to compare.
:::
