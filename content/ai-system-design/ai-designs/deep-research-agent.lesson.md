---
title: "Design: a deep research agent"
level: staff
minutes: 14
summary: One question, two hundred sources, a report with evidence after fifteen minutes. The best example of when several agents are worth it.
outcomes:
  - Divide a large research question into parts
  - Make sure that each statement in the report is supported
  - Design for long waits, high costs and unreliable sources
key_points:
  - Plan, search in parallel, bring together, check. In that order.
  - Helpers return findings with sources, and never whole pages.
  - One agent writes the report, so that it's of one piece.
  - The number of sources isn't proof. Many copy from the same one.
references:
  - {kind: article, title: How we built our multi-agent research system, url: "https://www.anthropic.com/engineering/multi-agent-research-system", source: Anthropic Engineering, minutes: 20, why: "The architecture of this lesson, described by people who operate it."}
  - {kind: article, title: Introducing deep research, url: "https://openai.com/index/introducing-deep-research/", source: OpenAI, minutes: 10, why: "The announcement that made the category known. Look at the examples and the listed weaknesses."}
  - {kind: video, title: "How Deep Research Works", url: "https://www.youtube.com/watch?v=eJOjdjO45Sc", source: AI Engineer, minutes: 15, why: "Mukund Sridhar and Aarush Selvan of Google DeepMind on the product decisions behind it."}
interview:
  - q: Design a system that writes researched reports with sources, on any question.
    level: staff
    a: It's a job in the background and not a chat answer. A lead agent clarifies the question, makes a plan and shows it to the user. Then it hands out independent parts to three to ten helpers, each with a clear border and a budget. They search, read and return short findings with quote and link into a shared store. The lead looks at the gaps and sends out a second round if necessary. A single writer produces the report from the findings only. At the end, a check goes through each statement and looks for support in the stored quote. The state is saved after each step, and there's a hard limit on cost.
  - q: How do you evaluate such a system when there's no single right answer?
    level: staff
    a: On several levels. Facts within it can be checked, so I use questions with known partial answers and look at how many were found. For each citation I check whether the source supports the statement. For completeness, experts write a list of points that a good report must contain. And for the overall impression I compare two versions blind. The final report alone isn't enough either. I read the paths to see whether good sources were overlooked.
---
*"Which European cities have introduced a subsidy for cargo bikes, how much did they pay, and did it achieve anything?"*

You could look into that yourself. It would take two days: forty city websites in ten languages, studies, newspaper articles, contradictions. Or you ask a research agent, get a coffee and come back to a report of six pages with 45 sources.

How do you build something like that? And how do you make sure that the six pages are *true*?

## The goal

- A well-structured report in **10 to 20 minutes**
- **Every** statement with a source that really supports it
- An honest section on what couldn't be found
- Cost of at most a few dollars for each report

This changes the design from the start. Nobody waits 15 minutes in front of a blinking cursor. So it's a **job in the background**, with a progress display and a notification at the end. The user can close the window.

## The flow

Here several agents are the right choice, and you know the reason from the previous module: the parts are **independent**, it's mostly about **reading**, and a single context would overflow after thirty web pages.

:::slides
title: From the question to the report
nodes:
  u: user 0,1.8 Question
  l: agent 4.2,1.8 Lead agent
  a: agent 8.8,0 Helper A | North
  b: agent 8.8,1.8 Helper B | South
  c: agent 8.8,3.6 Helper C | Studies
  s: db 13.4,1.8 Findings
frames:
  - title: "1. Clarify and plan"
    text: "It asks one question: “Purchase subsidies only, or rental schemes too?” Then it shows a plan. A correction now takes ten seconds, and after 15 minutes it's expensive."
    links: ["u ~> l: question", "l ~> u: plan, OK?"]
  - title: "2. Hand out the work"
    text: Each helper gets a border, a goal and a budget. “Northern Europe, only official sources, at most 20 searches.”
    links: ["l ~> a: North", "l ~> b: South", "l ~> c: effects"]
  - title: "3. Search and record"
    text: The helpers read 180 pages in total. What they store are short findings, each with statement, quote, link and date.
    links: ["a ~> s: 14 findings", "b ~> s: 11", "c ~> s: 8"]
  - title: "4. Look for gaps"
    text: The lead agent sees that there's nothing on Poland, and that two sources on Oslo contradict each other. It sends out a second, small round.
    links: ["s ~> l: 33 findings", "l ~> a: Oslo? Poland?"]
  - title: "5. Write"
    text: One agent writes the whole report, from the findings only. After that, a check goes through each statement.
    links: ["s ~> l: all findings", "l ~> u: report, 45 sources"]
:::

Three decisions deserve a closer look.

**The findings are a store of their own.** Helpers don't return long reports that the lead agent has to read. They write structured entries. So nothing gets lost when passing it on, and each quote is still there word for word at the end.

**Only one writes.** If five agents write a chapter each, you get five styles, repetitions and contradictions.

**The effort fits the question.** *"When was the Eiffel Tower built?"* doesn't need any helpers. The lead agent gets clear rules: simple facts itself, comparisons with two to four helpers, large topics with up to ten. Early versions of such systems sent out fifty for trivial questions.

:::quiz
questions:
  - q: "Why do helpers store a verbatim quote with each statement?"
    options: ["So that it can be checked later whether the source really supports the statement, without opening the page again", "To make the report longer", "For copyright reasons", "Because models can't summarise"]
    answer: 1
    why: "The page may have changed or be offline, and the check needs exactly the passage on which the statement is based."
  - q: "The report says that 12 sources confirm a number. Why is that perhaps only *one* piece of evidence?"
    options: ["12 is too few", "Links can be broken", "Sources in other languages don't count", "All 12 may have copied from the same press release"]
    answer: 4
    why: "Look for the origin. One study that did the measuring is worth more than eleven articles that quote it."
:::

## Good and bad sources

The internet is full of texts written for search engines and, increasingly, by models. An agent that takes the first ten hits will build on sand.

:::sort
prompt: “The city of Lyon paid 400 euros for each bike.” How good is the source?
buckets: [Good evidence, Only a lead]
items:
  - {text: "The decision of the city council as a PDF", into: Good evidence, why: "The origin. It doesn't get any better."}
  - {text: "“The 10 best cargo bike cities”, no author or date", into: Only a lead, why: "It may point the way to the origin, nothing more."}
  - {text: "A study by a university that evaluated the programme", into: Good evidence, why: "With method and figures that can be checked."}
  - {text: "A forum post: “I got 400 back then”", into: Only a lead, why: "Perhaps true. But which year, which programme?"}
:::

Put this into the instructions for the helpers: look for the origin, note the date, prefer official and scientific sources, and **write down contradictions rather than smoothing them over**.

## Quality

A report can sound excellent and be wrong. So you check several things separately:

:::compare
title: Four questions for a report
tabs:
  - label: Supported?
    text: "For each statement: does the stored quote support it? A judge can do this well, since it has both in front of it."
  - label: Complete?
    text: "Experts write down beforehand which points must be included. How many of them are there?"
  - label: Good sources?
    text: "What share comes from primary sources? How many different *origins* are there?"
  - label: Useful?
    text: "Does it answer the question that was asked? Two versions, compared blind by people who need such reports."
:::

The first check doesn't only run in the test but **with every report**, before the user sees it. Statements without support are removed or marked.

## Cost and time

You know the factor from the lesson on several agents: such systems used about **15 times** as many tokens as a chat in Anthropic's measurements. So plan for it:

:::bars
title: Where the tokens of a report go (an example)
unit: thousand
caption: "Nearly everything is reading. So helpers may use a cheaper model, while planning and writing get the best one."
items:
  - {label: "Helpers read pages", value: 820}
  - {label: "Lead agent", value: 140}
  - {label: "Checking the statements", value: 70}
  - {label: "Writing the report", value: 40}
:::

The levers are clear from this. A cheaper model for reading. Pages are shortened before the model sees them. Each web page is stored once, even if three helpers want to read it. And a hard limit: if the budget is nearly used up, it writes with what it has and says so.

:::order
prompt: The user presses “Stop” after eight minutes. What does a good system do?
items:
  - Stop all helpers immediately
  - Keep the findings that have been saved so far
  - Write a short report from them
  - Mark clearly what's still missing
  - Offer to continue later
why: "Because every step was saved, nothing's lost. Eight minutes of work are still worth something."
:::

## Weak points

- **Manipulated pages.** The agent reads any amount of foreign text. So the helpers have no access to private data and no tools that send anything. If it should also search internal documents, that becomes a separate, isolated step.
- **Paywalls and blocks.** Many pages refuse automatic access. Respect that, and write in the report which sources couldn't be opened.
- **False balance.** One study says yes, one blog says no, and the report writes "opinions differ". The instructions have to demand weighting.
- **Old findings.** Each figure needs its date. A subsidy from 2021 may have ended long ago.

:::video
youtube_id: eJOjdjO45Sc
title: "How Deep Research Works"
channel: AI Engineer
minutes: 15
why: "Why they show the plan first, how they deal with waiting, and what users really do with the reports."
:::

:::think
prompt: |
  Your report on cargo bike subsidies contains a wrong number. A city used it in a decision, and now it's embarrassing. The source says 40%, and the report 14%. What do you change in the system?
answer: |
  First find out where it went wrong, since the state is saved. Is the finding already wrong, or was it only mistyped when writing? If the finding's quote contains 40%, the writer made the mistake. Then a very simple check would have caught it: each number in the report must occur in the quote belonging to it. That's code, not a judge, and it costs nothing. Judges tend to overlook precisely such swapped digits. If the finding was already wrong, the helper should have copied the number directly from the page, with the same check there. In addition, the display can help: whoever clicks on a figure sees the original quote right next to it. Then the city's employee would have noticed in two seconds. And in the report, important figures are listed once more in a table with their source, because that's what gets copied.
:::
