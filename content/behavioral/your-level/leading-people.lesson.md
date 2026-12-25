---
title: When you lead people
level: advanced
minutes: 13
summary: For management roles the question changes from "what did you do?" to "what became possible because of you?" The hardest conversations are the most important stories.
outcomes:
  - Tell stories in which the team is the hero and your part is still clear
  - Describe poor performance and dismissals with respect
  - Explain how you hire, develop people and set priorities
key_points:
  - The result of your work is what others achieve. Say what you did so that they could.
  - Everyone will ask about poor performance. Show early clarity, real help and a fair end.
  - Protect people's privacy in your stories, always.
  - Stay close enough to the technology to judge it, and don't tell stories in which you did the work yourself.
references:
  - {kind: video, title: "Manager Behavioral Interviews at FAANG+", url: "https://www.youtube.com/watch?v=rEqc4_nbpvo", source: Austen McDonald, minutes: 36, why: "What's different about this round for managers."}
  - {kind: video, title: "Engineering Manager Mock Interview | Behavioral Round", url: "https://www.youtube.com/watch?v=yJBXunVOWC4", source: Aced (formerly Exponent), minutes: 38, why: "A full practice round to watch."}
  - {kind: article, title: The engineer/manager pendulum, url: "https://charity.wtf/2017/05/11/the-engineer-manager-pendulum/", source: Charity Majors, minutes: 14, why: "Why moving back and forth between the two roles isn't a step backwards. Good for the question of why you want to lead."}
  - {kind: video, title: "Facebook Engineering Manager Mock Interview: How do you Manage Team Performance?", url: "https://www.youtube.com/watch?v=AlfkKhf_j5I", source: Aced (formerly Exponent), minutes: 15, why: "One question, answered in full."}
interview:
  - q: Tell me about someone in your team who wasn't meeting expectations.
    level: advanced
    a: Leave out anything that would identify them. Say how early you noticed and what exactly was missing. Then the first clear conversation, the reason you found, the help you gave, and the time frame you both agreed on. Then the outcome, good or bad. If it ended in parting, say how you handled it decently, and what the team noticed.
  - q: How do you keep strong people?
    level: advanced
    a: By knowing what they want next, and asking before they have an offer. Name a case. "She wanted to move towards architecture. I gave her the design of the search, and took over her on-call planning myself." Add a case in which somebody left all the same, and what you took from it.
---
A developer solves a problem and says: "I did that." An engineering manager solves a problem and says… what, exactly? The work was done by others. If they say "I", it sounds like boasting. If they say "we", the interviewer still doesn't know what they're for.

This lesson is for people who lead a team, or would like to.

## Your part is what you made possible

:::compare
title: A team delivers late, again and again
tabs:
  - label: Too much I
    text: |
      "I stepped in and wrote the critical part myself. We were on time."

      Good developer. But the next time they'd need you again, and nobody learned anything.
  - label: Too much we
    text: |
      "The team really pulled together, I'm proud of them."

      Nice to hear. What was your job in it?
  - label: What you made possible
    text: |
      "We'd been late three times. I sat with each person individually and heard the same thing four times: nobody knew what they were allowed to leave out. So every Monday I agreed with the product manager on what we'd drop if things got tight, and wrote it where everybody could see it. The team did the rest. We've been on time for five releases, and I haven't written a line of it."

      Clear what you did. Clear who did the work.
:::

The question behind every management question is: **what became better because you were there, and would it still be if you were on holiday?**

## Poor performance

It will be asked. Not because they want to catch you out, but because avoiding it is the most common mistake managers make. And it's unfair to everyone: to the person, who doesn't know, and to the others, who carry the load.

:::slides
title: How a fair process looks
nodes:
  m: user 0,1.5 You
  p: user 4,1.5 Your report
  n: note 4,3.3 What's expected | in writing
  h: service 7.6,0.2 Help | time, pairing, training
  o1: note 10.6,0.8 Back on track
  o2: note 10.6,2.6 Part ways | with respect
frames:
  - title: Early and clear
    text: "After weeks and not after a year. \"The last three tasks took twice as long as agreed, and I heard about it each time only at the end.\" No hints."
    links: ["m ~> p: says it clearly"]
  - title: Look for the reason
    text: "Is it something they can't do, don't know, or don't want? Or is it something outside work? Sometimes the reason is you: the task was never clear."
    links: ["p ~> m: explains"]
  - title: Agree on it
    text: "What exactly should be different, and by when? Written down, so that neither of you remembers it differently later."
    links: ["m -> n", "p -> n"]
    hot: [n]
  - title: Really help
    text: "Something you also do: a weekly conversation, a colleague to work with, smaller tasks. If you only wait, the outcome is fixed from the start."
    links: ["m ~> h: organises", "h ~> p: helps"]
  - title: A fair end
    text: "Often it works out. If it doesn't, nobody should be surprised. And how you part is seen by everyone who stays."
    links: ["p ..> o1", "p ..> o2"]
:::

For the story, choose either outcome. An honest parting is no weaker than a happy ending. A story in which you knew for eight months and said nothing is weak, unless you tell it as **your** mistake.

:::note
kind: warning
title: Protect the person
text: |
  No name, no team, no health details, nothing that could identify them. "Someone in my team was going through a hard time privately" is enough. The interviewer also hears how you'd speak about *their* people.
:::

## The other four subjects

:::cards
title: What else you'll be asked
items:
  - {front: "Hiring", back: "Whom did you hire, and what did you see in them that others missed? And: when were you wrong?"}
  - {front: "Developing people", back: "Who's further along today because of you? What did you give them, and what did you hold back from doing yourself?"}
  - {front: "Priorities against pressure", back: "When did you say no to somebody above you? What did you offer in place of it?"}
  - {front: "Change", back: "A reorganisation, a stopped project, bad news. What did you say to the team, when, and what couldn't you say?"}
:::

The last one deserves an extra thought. Sometimes you know something that you're not allowed to say. "I can't tell you about that yet. I'll tell you as soon as I can, and by Friday at the latest you'll know when" is honest. "Everything will stay as it is" wasn't, and people remember it.

## How technical should it be?

It depends on the role. A team lead with five people is often expected to join in design discussions. Someone who leads several teams must be able to judge whether a plan holds, without being able to write it. Ask beforehand.

In your stories, show technical judgement through **questions**: "I asked what happens if the second data centre fails. Nobody knew. So we tried it out." You didn't build anything there. You made the solution better.

:::sort
prompt: What does the sentence show an interviewer?
buckets: [Good leadership, Doing it yourself, Avoiding it]
items:
  - {text: "\"I took over the hard part so that it would be done.\"", into: Doing it yourself, why: "Sometimes right in an emergency. As a pattern, it keeps the team small."}
  - {text: "\"I told him after the second time, and we agreed on what I'd expect in four weeks.\"", into: Good leadership, why: "Early, clear, with a time frame."}
  - {text: "\"I hoped it would sort itself out.\"", into: Avoiding it, why: "Everyone knows the hope. Tell it as a mistake, or not at all."}
  - {text: "\"She gave the presentation to the board. I sat at the back.\"", into: Good leadership, why: "Visibility passed on. You barely have to add anything."}
:::

:::quiz
questions:
  - q: "What should an interviewer know after your team story?"
    options: ["How many hours you worked", "What you did that made the team's success possible", "That the team likes you", "Which part of the code was yours"]
    answer: 2
    why: The team did the work. Your part is the condition you created for it.
  - q: "When do you raise poor performance with someone?"
    options: ["At the yearly review, with all examples", "As soon as three colleagues have complained", "As soon as you see a pattern, clearly and in private", "Once HR has prepared a process"]
    answer: 3
    why: Early on, it's a conversation. Later it's a file. The person deserves the chance to change something.
:::

:::video
youtube_id: rEqc4_nbpvo
title: "Manager Behavioral Interviews at FAANG+"
channel: Austen McDonald
minutes: 36
why: "Good for checking which of the subjects above you don't have a story for yet."
:::

:::think
prompt: |
  You want to lead for the first time, and you've never had a team. What do you tell when you're asked about leadership?
answer: |
  You've probably led already, without the title: looked after an intern, run a project with three people, said the uncomfortable thing that everyone was thinking. Tell that, and be open about it: "I haven't had formal responsibility for people yet. This comes closest." Then say **why** you want it. "I noticed that I was prouder of her first release than of my own" is a better reason than "it's the next step".
:::
