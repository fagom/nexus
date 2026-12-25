---
title: Too much work, too little time
level: intermediate
minutes: 12
summary: Anyone can work late. They want to hear what you left out, who knew about it, and when.
outcomes:
  - Tell a deadline story whose hero is a decision
  - Raise bad news early and with options
  - Explain a shortcut and how you made up for it
key_points:
  - Something always gives way, scope, time, people or quality. Say which you chose and why.
  - Bad news is worth most early. Bring two options and a recommendation with it.
  - Technical debt is a loan. Say what you borrowed, and when you paid it back.
  - Working weekends is a warning sign and no solution.
references:
  - {kind: article, title: Work on what matters, url: "https://staffeng.com/guides/work-on-what-matters/", source: Will Larson, minutes: 10, why: "Why busy and useful aren't the same thing."}
  - {kind: article, title: The 30 most common behavioral questions, url: "https://www.techinterviewhandbook.org/behavioral-interview-questions/", source: Tech Interview Handbook, minutes: 8, why: "Several of them are this question in different clothes."}
  - {kind: video, title: "Behavioral Interview: Common Questions Broken Down by Ex-Meta & Amazon Senior Managers", url: "https://www.youtube.com/watch?v=CAda15Tawlg", source: Hello Interview, minutes: 67, why: "Look for the parts on prioritising and delivering under pressure."}
interview:
  - q: Tell me about a deadline you couldn't keep.
    level: intermediate
    a: Say when you first knew, and how soon afterwards others knew. Then the options you offered and what was decided. End with what was delivered on the original date, what came later, and what you've estimated differently since. It isn't the missed date that costs you, but the silence before it.
  - q: Three people each want something urgent from you. What do you do?
    level: beginner
    a: I ask each of them what happens if it comes on Friday, because "urgent" can mean many things. Then I put it in order by damage and by who's waiting. If I can't decide it alone, I show all three the same list and have it decided by whoever's responsible. Then I tell everyone when they'll get theirs.
---
"The date was impossible, but we pulled together, worked two weekends, and made it!"

The teller beams. The interviewer thinks: *So the plan was wrong, nobody spoke up, and people paid for it.* The story was meant to show commitment. It shows a team that noticed too late.

## Something has to give

If there's too much work for the time, there are exactly four screws you can turn:

:::cards
title: The four screws
items:
  - {front: "Scope", back: "Deliver less. Often the best choice, because half of the wishes aren't urgent once you ask."}
  - {front: "Time", back: "Deliver later. Fine if nobody's harmed by it and they hear of it early."}
  - {front: "People", back: "Get help. Works for work that can be divided, but newcomers first cost time. Late in a project it often makes things slower."}
  - {front: "Quality", back: "Take a shortcut. Allowed if you know exactly which one, and when you'll make up for it. Not allowed for security or people's data."}
:::

If you don't turn any of them, one turns by itself, and usually it's quality, in secret. A good deadline story says: *we turned **this** screw, on purpose, because…*

## Bad news early

:::bars
title: "What the same bad news costs"
unit: ""
caption: "An illustration and not a measurement. The later others find out, the fewer options they have left."
items:
  - {label: "6 weeks before", value: 1, note: "re-plan"}
  - {label: "2 weeks before", value: 3, note: "drop something"}
  - {label: "The day before", value: 8, note: "apologise to customers"}
  - {label: "The day after", value: 13, note: "lose trust"}
:::

Asha notices five weeks before the audit that the login service won't be finished with everything that was promised. It would be tempting to wait: perhaps it'll go faster next week. Asha writes the same day:

:::compare
tabs:
  - label: Asha's message
    text: |
      "We won't manage everything by the 14th. At the current pace we'd need until about the 28th.

      **Option A:** On the 14th we have login and password reset. Signing in with Google follows two weeks later. The audit doesn't check that part.

      **Option B:** We move the audit. That costs a fee, and the next free date is in six weeks.

      I recommend A. Can you decide by Thursday? After that we'll have built too much of B."
  - label: What's in it
    text: |
      - The news in the **first sentence**, without a run-up
      - A number and not a feeling
      - Two real options with their price
      - A **recommendation**, so that the other person doesn't start from zero
      - A date by which it has to be decided, with the reason
  - label: The usual version
    text: |
      "Just a heads-up, things are a bit tight at the moment, but we're doing our best!"

      The reader thinks everything's fine. In four weeks they'll quote this message back at you, or not believe the next one.
:::

If you can tell a message like this in an interview, you've answered three questions at once: judgement, communication and ownership.

## Cutting well

"We reduced the scope" isn't a story yet. **How** did you find out what could go? Two questions nearly always work:

- *What's the smallest thing that already helps someone?*
- *What would go wrong if this part came four weeks later?*

:::sort
prompt: "The date is fixed, and a shop is opening its online store. What goes?"
buckets: [Must be there, Can come later]
items:
  - {text: "Customers can pay", into: Must be there, why: "Without it there's no shop."}
  - {text: "Customers get a confirmation by email", into: Must be there, why: "Otherwise they order twice, or ring up."}
  - {text: "Filter products by colour", into: Can come later, why: "Nice, but nobody's stopped from buying."}
  - {text: "Refunds at the click of a button", into: Can come later, why: "In the first weeks somebody can do that by hand. Say so openly, and to the people who'll be doing it."}
  - {text: "Passwords are stored safely", into: Must be there, why: "This isn't a screw you may turn."}
:::

The fourth card shows the trick: later doesn't mean never. Often there's a **manual way** for a while. That's no shame, if somebody knows about it.

## Shortcuts are loans

Under pressure you take shortcuts. Everyone does. The difference lies in whether you know what you've borrowed. A strong sentence goes: "We'd fixed the limit in the code. I wrote a ticket for it straight away, with the date from which it would become a problem, and we paid it off in the second sprint after that."

If you never paid it back, say that too: "It's still there today. So far it hasn't hurt, and I'd make the same choice again." That's also judgement.

:::quiz
questions:
  - q: "You notice in week two of eight that the date can't be kept. When do you say so?"
    options: ["In week seven, when it's certain", "At the next retrospective", "Now, with a number, two options and a recommendation", "Only when somebody asks"]
    answer: 3
    why: In week two there are still plenty of options. In week seven, only apologies.
  - q: "What's the weak spot of \"we worked through the weekends and made it\"?"
    options: ["It's too short", "It shows effort but no decision, and suggests the problem was seen late", "Weekend work is forbidden", "It lacks technical detail"]
    answer: 2
    why: The interviewer looks for judgement. If a weekend really was needed once, say what you changed so that it wouldn't happen again.
:::

:::read
title: Work on what matters
url: https://staffeng.com/guides/work-on-what-matters/
source: Will Larson
minutes: 10
why: "On the trap of doing quick, visible things and calling that prioritising."
:::

:::think
prompt: |
  What have you deliberately **not** done in the last six months? And who knew about it?
answer: |
  If something comes to mind along with a reason, you've got an excellent story, and a rarer one than any about hard work. If nothing comes to mind, some things surely fell by the wayside, only without a decision. Pick one, and tell the person who's waiting for it today. That's how the habit begins.
:::
