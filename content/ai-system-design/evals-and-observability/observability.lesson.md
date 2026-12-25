---
title: Traces, cost and drift in production
level: advanced
minutes: 12
summary: Being able to explain yesterday's strange answer today. What to record, which numbers to watch, and how to notice a slow decline.
outcomes:
  - Record a trace that explains an answer
  - Choose a handful of numbers for quality, speed and cost
  - Notice a gradual decline before customers do
key_points:
  - A trace shows every step of a request, with inputs, outputs, versions, time and cost.
  - Ordinary monitoring sees errors and not wrong answers. Sample and grade live traffic.
  - Quality changes without a release, because users, data and models change.
  - Logs contain what users wrote. Protect them like the database.
references:
  - {kind: docs, title: Semantic conventions for generative AI, url: "https://github.com/open-telemetry/semantic-conventions-genai", source: OpenTelemetry, minutes: 12, why: "The common names for model calls, tokens and tools. Use them, and you can change your tools later."}
  - {kind: article, title: "AI agent observability", url: "https://opentelemetry.io/blog/2025/ai-agent-observability/", source: OpenTelemetry, minutes: 8, why: "Why a standard for this matters, in a few minutes."}
  - {kind: video, title: "Everything You Need To Know About Agent Observability", url: "https://www.youtube.com/watch?v=-aM2EDTiaMs", source: AI Engineer, minutes: 50, why: "A thorough session from May 2026, with many real examples of silent failures."}
interview:
  - q: What's different about observability for an LLM application?
    level: intermediate
    a: The classic signals still matter, meaning errors, latency and traffic, but they stay green when the answers get worse. So I add three things. Traces that hold the content of each step, so I can explain a single answer. Token and cost figures for each feature and customer. And a measure of quality, from a sample that is graded automatically and in part by people, along with signals from users such as asking again or giving up.
  - q: Quality has been falling for two weeks and nobody has released anything. What do you check?
    level: advanced
    a: What changed without a release. Has the provider updated the model behind an alias? Has the mix of questions changed, for example because of a new campaign or a new country? Were documents added or removed, or is the sync stuck? Is a tool returning errors that the agent politely hides? I split the quality by topic, language and version. If only one group has got worse, I'm nearly there.
deeper: [llm-platform/eval-platform]
---
A customer writes: *"On Tuesday your assistant said my bike would arrive on Friday. It didn't."* You open the logs and find:

```text
2026-12-08 14:02:11  POST /chat  200  2.4s
```

Everything was fine, says the log. Why it said Friday, nobody will ever know.

For ordinary software, "what happened and how long did it take" is often enough. Here you also need **what was said, and on what basis**.

## A trace tells the story

A **trace** records everything that belongs to one request, step by step and nested. For Kite's Tuesday it could look like this:

:::slides
title: The trace of one answer
nodes:
  r: user 0,1.5 “When will it arrive?”
  s: search 4.4,0 Search
  t: tool 4.4,3 Delivery tool
  m: llm 9,1.5 Model
  a: doc 13,1.5 “On Friday”
frames:
  - title: The request
    text: "Question, user (as an ID), time. Prompt version 41, model and its version."
    links: ["r ~> s: 180 ms", "r ~> t: 5,000 ms"]
  - title: The delivery tool
    text: "Here it is. The tool ran into its time limit after 5 seconds and returned: “timeout”. The ordinary log had no line about this."
    links: ["r -> t"]
    hot: [t]
  - title: The search
    text: It found a help page that says “We usually deliver within 3 working days”.
    links: ["s ~> m: usually 3 days"]
  - title: The model
    text: It had no delivery date, only the general sentence. So it calculated. Tuesday plus three is Friday.
    links: ["t ~> m: timeout", "m ~> a: 2,900 tokens, 0.9 cents"]
:::

In two minutes you know the cause, and you see that it isn't a "hallucination". It's a tool that fails silently. The repair: a clear error message for the model, and an alert when the tool runs into its limit.

For each step, record: **input, output, version** (of prompt, model and index), **duration, tokens, cost, errors**. All with a common number for the request, and one for the conversation. There's an open standard for this, OpenTelemetry, with agreed names for model calls. Use it, and you're not tied to one tool.

:::quiz
questions:
  - q: "Which detail is most often missing when you want to explain an old answer?"
    options: ["The time", "The user's browser", "The length of the answer", "The version of the prompt and the passages that were found"]
    answer: 4
    why: "Both change constantly. If you don't store them, you can't reconstruct last Tuesday."
  - q: "The error rate is 0.1%, and latency is normal. The assistant has been giving wrong prices since yesterday. Which alert goes off?"
    options: ["The one for errors", "The one for latency", "None, unless you measure quality", "All of them"]
    answer: 3
    why: "The system is technically healthy. Only a look at the content finds that."
:::

## Few numbers, but the right ones

:::compare
title: What belongs on the dashboard
tabs:
  - label: Quality
    text: |
      - Share of good answers in a graded **sample**
      - How often people **ask again**, give up or want a human
      - How often it says "I don't know"

      Thumbs up and down are nice, but few people click, and mostly the angry ones.
  - label: Speed
    text: |
      - Time to the first word
      - Total time

      Look at the **slowest 5%** as well. The average hides them.
  - label: Cost
    text: |
      - For each solved case, and not only for each call
      - By feature and by customer
      - Share of tokens from the cache
  - label: Behaviour
    text: |
      - Steps for each agent run
      - Error rate for each tool
      - How often a limit was reached
:::

Cost deserves an alert of its own. A loop that never ends or a customer who sends in books can use up a month's budget in one night. So: a daily limit, a limit for each customer, and a message at half of it.

:::bars
title: Cost for each feature last week (an example)
unit: $
caption: "Without this breakdown you'd only know the total. The largest item is a feature that hardly anyone knows."
items:
  - {label: "Nightly summaries", value: 1840, note: "Used by 12 people"}
  - {label: "Chat", value: 960}
  - {label: "Search", value: 310}
  - {label: "Sorting tickets", value: 45}
:::

## Quality without a release

Ordinary software stays as it is until somebody changes it. Your system changes by itself:

- **The users change.** A campaign brings beginners who ask different things.
- **The data changes.** Documents become outdated. A sync gets stuck.
- **The model changes**, if you use a name that always points to the latest version.
- **The tools change.** Another team renames a field.

This slow slide is called **drift**. You find it by grading a small random sample of live answers every day, always with the same criteria, and watching the line over time.

:::sort
prompt: Where would you notice this first?
buckets: [Technical monitoring, Graded sample, Cost]
items:
  - {text: "The provider is down", into: Technical monitoring, why: "Errors and timeouts. The classic case."}
  - {text: "The assistant recommends a product that's no longer sold", into: Graded sample, why: "Technically everything is fine."}
  - {text: "An agent takes 40 steps where it used to take 8", into: Cost, why: "The bill rises, and nobody has complained yet."}
  - {text: "Since the new document upload, answers are vaguer", into: Graded sample, why: "No error message, only a slow decline."}
:::

## Read, don't only measure

Take an hour each week with the team, and read **twenty random conversations** together, plus the ten strangest. Which ones are strange? The longest, the most expensive, those with many errors, those that broke off.

This habit costs little and finds things no dashboard shows. A good conversation goes into your test set, and so the circle closes: **operation → failures → tests → improvement → operation**.

:::order
prompt: A complaint about a wrong answer comes in. How do you work through it?
items:
  - Find the trace by conversation and time
  - Look for the first step where something went wrong
  - Check how often the same thing happened to others
  - Fix the cause
  - Add the case to the test set
why: "The third step decides on the urgency. One case is an annoyance. Four hundred since Monday are an incident."
:::

:::note
kind: warning
title: Your logs are a treasure, for others too
text: "Traces contain what people have written to you: names, addresses, illnesses, sometimes passwords. Remove or mask what you don't need before storing it. Restrict who can read them, delete them after a fixed time, and say in your privacy notice that you do this."
:::

:::video
youtube_id: -aM2EDTiaMs
title: "Everything You Need To Know About Agent Observability"
channel: AI Engineer
minutes: 50
why: "Especially good on silent failures, the ones that don't raise an error anywhere."
:::

:::think
prompt: |
  You have 200,000 conversations a day. You can't store everything in full for ever, nor grade everything. What do you keep, and what do you grade?
answer: |
  Keep the numbers for all of them: duration, tokens, cost, versions, errors. They're small and contain no personal content. Keep the full content for a short time, say 14 days, so that you can follow up complaints. Longer than that, keep only a selection: a random sample of about 1%, plus everything unusual, such as errors, complaints, very long or very expensive runs. The random sample is important, because only it tells you how the *normal* conversation is doing. If you keep only the bad ones, you'll believe that everything is bad. Of the 2,000 in the sample, an automatic judge grades all, and a person reads thirty a week. The person checks the judge at the same time.
:::
