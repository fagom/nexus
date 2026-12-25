---
title: When it's burning
level: advanced
minutes: 13
summary: Outages happen to everyone. Good teams differ in that they repair first and explain afterwards, that one person leads, and that nobody's put in the dock.
outcomes:
  - Take part in an incident with clear roles
  - Write an update that customers and management can use
  - Hold a review that leads to real changes
key_points:
  - First stop the damage, then look for the cause.
  - One person leads and doesn't repair at the same time.
  - The most frequent repair is taking back the last change.
  - Ask how it could happen, not who did it.
references:
  - {kind: article, title: "Postmortem culture: learning from failure", url: "https://sre.google/sre-book/postmortem-culture/", source: Google SRE Book, minutes: 10, why: "Why reviews without blame bring more, and how Google does it."}
  - {kind: docs, title: Incident response guide, url: "https://docs.pagerduty.com/ops-guides/incident-response-guide", source: PagerDuty, minutes: 9, why: "PagerDuty's own procedure, free to copy. With roles and sample sentences."}
  - {kind: article, title: A collection of postmortems, url: "https://github.com/danluu/post-mortems", source: Dan Luu and contributors, why: "Hundreds of published reviews. Read one each Friday."}
  - {kind: video, title: Blameless Postmortem Culture In Software Engineering, url: "https://www.youtube.com/watch?v=Fv0nwb1Qn6A", source: Clément Mihailescu, minutes: 9, why: "What it feels like from the inside."}
interview:
  - q: Tell me what you do in the first ten minutes of an outage.
    level: advanced
    a: I open a channel, say what we see and since when, and make sure that somebody takes the lead. Then we ask what's changed. If there was a deployment, we take it back before we understand why it's broken. At the same time, somebody informs support and the status page. Only when users can work again do we look for the cause.
  - q: What makes a review blameless, and isn't that just an excuse?
    level: advanced
    a: It assumes that everyone acted sensibly with what they knew at the time, and asks why it looked sensible. So people tell what really happened. It isn't an excuse, since there are concrete measures at the end with a name and date. If a single command can delete production, that's the fault, and not the person who typed it.
---
A fire at a neighbour's house. Nobody asks at that moment who left the candle burning. You ask: is anybody still inside? Where's the water?

With an outage at work, the first question is surprisingly often: "Who was that?"

## First the water

:::order
prompt: The shop is answering with errors. What happens in which order?
items:
  - "Declare the incident: a channel, a call, a name"
  - "Somebody takes the lead"
  - "How bad is it? Who's affected, since when?"
  - "Stop the damage: roll back, switch off, redirect"
  - "Watch whether it really gets better"
  - "Only now look for the cause"
  - "Review in the following days"
why: Many people jump straight to the cause, because it's more interesting. But every minute that you spend understanding is a minute in which nobody can order.
:::

The most useful question in the first five minutes is: **"What's changed?"** A deployment, a switch, a certificate, a campaign by the marketing department. If there was a deployment shortly before, take it back. Without proof. If you were wrong, you've lost two minutes and ruled out a cause.

:::slides
title: 14:03 to 14:31
frames:
  - title: Noticed
    text: "The alarm rings. The first four minutes go by before somebody says: this is an incident."
    viz:
      - type: table
        cols: [time, what happens]
        cells: [["14:03", Alarm - 5 percent errors], ["14:07", Incident declared]]
        tones: {"0,1": bad}
  - title: Repaired
    text: "\"What's changed?\" A deployment at 14:01. It's taken back, though nobody knows yet what's wrong with it."
    viz:
      - type: table
        cols: [time, what happens]
        cells: [["14:03", Alarm - 5 percent errors], ["14:07", Incident declared], ["14:10", Deployment from 14:01 found], ["14:14", Rolled back], ["14:18", Errors at zero]]
        tones: {"3,1": active, "4,1": found}
  - title: Understood
    text: "In peace. The new version opened twice as many connections to the database. Users have long been ordering again."
    viz:
      - type: table
        cols: [time, what happens]
        cells: [["14:03", Alarm - 5 percent errors], ["14:07", Incident declared], ["14:10", Deployment from 14:01 found], ["14:14", Rolled back], ["14:18", Errors at zero], ["14:31", Cause found]]
        tones: {"4,1": found, "5,1": blue}
:::

## Who does what?

With two people, everyone does everything. From about four on, you get in each other's way without roles:

:::cards
title: Roles in an incident
items:
  - {front: "Incident lead", back: "Keeps track, decides, asks who's doing what. **Doesn't type along.** The most experienced engineer isn't always the best choice, since they're needed for the repair."}
  - {front: "Repairers", back: "Investigate and act. Say aloud **before** they change something: \"I'm restarting the search service now.\""}
  - {front: "Communication", back: "Writes to support, management and the status page, so that nobody asks the repairers."}
  - {front: "Scribe", back: "Notes times and decisions. Worth gold two days later. A bot can help."}
:::

The lead sets a rhythm: "In ten minutes we'll look again. If the rollback hasn't helped by then, we'll redirect the traffic."

## A message people can use

:::compare
tabs:
  - label: Not like this
    text: |
      > We're currently experiencing issues with a subset of our upstream connectivity layer. Our engineers are investigating.

      What does that mean for me? Can I order or not?
  - label: Like this
    text: |
      > **Orders are failing for about one in twenty customers since 14:03.** Baskets are kept. We've taken back the change that caused it, and the errors are already falling. Next update at 14:30.

      Who's affected, how, since when, what's being done, when there's more.
:::

Give the time of the next message, and keep to it, even if there's nothing new. "Still looking, next update at 15:00" is far better than silence.

## The review

After two or three days, when everybody has slept. The aim: **the next one will be different.**

The most important rule is that it's done without blame. That isn't kindness. It's a method. As soon as people fear for their job, they leave out exactly the detail you need.

:::sort
prompt: Which question leads further?
buckets: [Leads further, Leads nowhere]
items:
  - {text: "\"Why did that look like the right command at that moment?\"", into: Leads further, why: "The answer's often: because both terminals look the same. That can be changed."}
  - {text: "\"Who approved that?\"", into: Leads nowhere, why: "It gives a name, and no measure."}
  - {text: "\"Why did it take 40 minutes until we noticed?\"", into: Leads further, why: "There's an alarm missing, or one that nobody believes any more."}
  - {text: "\"Why weren't you more careful?\"", into: Leads nowhere, why: "\"Be more careful\" has never prevented an outage."}
  - {text: "\"What went well, by luck?\"", into: Leads further, why: "Next time the luck will be missing. GitLab's database was saved by a copy that somebody had happened to make."}
:::

There's hardly ever **one** cause. The deployment was faulty, **and** the test didn't have enough data, **and** the alarm was slow, **and** the way back wasn't practised. Each "and" is a place at which you can step in.

:::note
kind: tip
title: Measures that get done
text: |
  Three with a name and a date are better than fifteen without. The best make the mistake **impossible**, the second best make it harmless, the third best show it sooner. "Write documentation" is in fourth place.
:::

## Practising before it's serious

- **A game day.** Switch something off on purpose in the test environment, and see whether the alarm rings and the instructions are right.
- **A wheel of misfortune.** Someone plays through an old incident as a role play. Excellent for new colleagues.
- **A humane rota.** At least four or five people, so that nobody's on duty every other week. Time off after a bad night. If somebody's woken up more than about twice per shift, that isn't bad luck but a task.

:::quiz
questions:
  - q: "Errors have been rising for five minutes. There was a deployment seven minutes ago, but nobody can explain a connection. What do you do?"
    options: ["Look for the connection first", "Wait to see whether it settles down", "Take it back now, and look for the connection afterwards", "Restart all the servers"]
    answer: 3
    why: Going back is cheap, and the timing is a strong clue. Understanding can wait, and users can't.
  - q: "Why shouldn't the incident lead repair at the same time?"
    options: ["Whoever's deep in a log loses the overview", "They don't have the permissions", "It's forbidden by the SLA", "Repairing is less important"]
    answer: 1
    why: Someone has to know what's being tried, who's been informed and when to change course.
  - q: "Which measure from a review is the strongest?"
    options: ["\"Everybody pays more attention when deleting\"", "\"We'll add a warning to the wiki\"", "\"We'll have a training course\"", "\"Production can only be deleted with a second person's approval\""]
    answer: 4
    why: It doesn't depend on anyone remembering something at three in the morning.
:::

:::video
youtube_id: Fv0nwb1Qn6A
title: Blameless Postmortem Culture In Software Engineering
channel: Clément Mihailescu
minutes: 9
why: "Short and from experience. A good start for a conversation in your team."
:::

:::think
prompt: |
  You've caused an outage yourself. You typed the command. The review's tomorrow. How do you go into it?
answer: |
  With the facts, first and unprompted: "I ran the command at 14:01. I thought I was on the test server. Both windows looked the same to me." That's the most useful sentence in the whole meeting, and nobody else can say it. Don't make yourself smaller ("I'm so stupid"), since then everybody has to comfort you instead of thinking. And don't make excuses. Then bring a suggestion: production in red in the prompt, a second confirmation for deleting. The team will remember how you dealt with it, long after the outage has been forgotten. You'll even be able to tell it in your next interview.
:::
