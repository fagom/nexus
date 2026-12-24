---
title: A framework for any AI design question
level: beginner
minutes: 13
summary: Six steps that work in an interview and on a real project, with a worked example from start to finish.
outcomes:
  - Lead a design discussion in a clear order
  - Turn “make it good” into something you can measure
  - Say what happens when the model is wrong, slow or down
key_points:
  - Begin with the job and the cost of a mistake, and not with a model.
  - Say how you'll measure quality before you draw boxes.
  - Draw the simplest system that could work. Then find what breaks it.
  - Keep time for failure, safety and cost. That's where senior answers differ.
references:
  - {kind: article, title: How to answer AI system design interview questions, url: "https://www.kdnuggets.com/how-to-answer-ai-system-design-interview-questions", source: KDnuggets, minutes: 10, why: "A second view on the structure of a good answer."}
  - {kind: article, title: "45+ AI engineer interview questions and answers", url: "https://careerservices.upenn.edu/blog/2026/06/25/45-ai-engineer-interview-questions-answers-2026-guide/", source: Penn Career Services, minutes: 25, why: "A list from 2026 to practise with. Cover the answers first."}
  - {kind: article, title: A field guide to rapidly improving AI products, url: "https://hamel.dev/blog/posts/field-guide/", source: Hamel Husain, minutes: 30, why: "What experienced teams do after the first version. It gives your last steps substance."}
interview:
  - q: You have 45 minutes to design an AI feature. How do you spend them?
    level: intermediate
    a: About five minutes on the job, the users and the cost of a mistake. Five on how quality is measured and on rough numbers for traffic, latency and cost. Ten on the simplest design from end to end. Fifteen on the one or two hard parts, such as retrieval or permissions. The last ten on failure, abuse, monitoring and what I'd do next. I say this plan aloud, so the interviewer can steer me.
  - q: What do weak answers to AI design questions have in common?
    level: advanced
    a: They start with a list of products, such as a vector database and an agent framework, before anyone has said what the feature must do. They treat quality as something the model provides, so there is no measurement. They assume that the model is right, fast and available. And they add several agents where a single call would do, without a reason.
---
"Design an assistant that answers employees' questions about company documents."

The blank whiteboard is where people lose. Some start with a vector database, some with a favourite model. After ten minutes they're deep in a detail, and nobody has asked who the users are.

A fixed order protects you. Use the same six steps in an interview and in a real project.

## The six steps

:::order
prompt: Before you read on, put the steps in the order that you'd choose.
items:
  - "The job: who needs what, and what does a mistake cost?"
  - "The measure: how will we know that it's good?"
  - "The numbers: how much traffic, how fast, how expensive?"
  - "The simple design: one path from question to answer"
  - "The hard part: go deep where this problem is difficult"
  - "The bad day: wrong, slow, abused, down, and how we'd notice"
why: "Each step limits the next. Without the job you can't choose a measure, and without numbers you can't tell whether a design is too simple."
:::

Now let's walk through the example.

## 1. The job

Ask before you design. Four questions are enough for most cases:

- **Who** uses it, and in what situation? *3,000 employees, usually in the middle of a task.*
- **What** do they do with the answer? *Act on it: book a trip, follow a process.*
- **What does a mistake cost?** *Some embarrassment for travel rules, real trouble for legal ones.*
- **What isn't allowed?** *Nobody may see documents they couldn't open themselves.*

The last answer has just shaped the design more than any choice of model will.

## 2. The measure

This is the step that people skip and good interviewers wait for. Say what "good" means and how you'd check it:

> "I'd collect 100 real questions with the right document for each. I'd measure how often we find that document, and how often the answer is fully supported by it. Before launch I want 90% and 95%."

The exact numbers are up for discussion. What counts is that you have numbers and a way to get them. After launch, watch what people do: do they click the source, ask again, or give up and write to a colleague?

## 3. The numbers

Rough figures, spoken aloud. 3,000 people with 5 questions each is 15,000 a day, or about one per second in the busy hours. That's **small**. One well-kept database will do, and you don't need a cluster. The next lesson shows how to estimate tokens and money.

:::quiz
questions:
  - q: "You estimate one question per second at peak. What does that tell you about the architecture?"
    options: ["You need several GPU clusters", "Scale isn't the hard part, so spend your time on quality and permissions", "You need a message queue", "Nothing"]
    answer: 2
    why: "Numbers tell you where *not* to spend time. Most internal tools are easy on load and hard on quality."
  - q: "The interviewer asks: “How do you know it works?” Which answer is strongest?"
    options: ["“We measure it on 100 real questions before each change and sample live answers each week.”", "“We use the newest model.”", "“Users will tell us.”", "“The demo looked good.”"]
    answer: 1
    why: "It names a method, the data and a rhythm. That's a process, and not a hope."
:::

## 4. The simple design

Draw one path and talk along it.

:::slides
title: The simplest system that could work
nodes:
  u: user 0,1.5 Employee
  s: service 3.4,1.5 Assistant
  r: search 7,0 Search | with rights
  d: db 11,0 Documents
  m: llm 7,3.2 Model
frames:
  - title: A question arrives
    text: The service knows who is asking. That identity travels with the request all the way.
    links: ["u ~> s: how do I book a train?"]
  - title: Find the right passages
    text: The search returns only documents that this person may open. The filter is part of the search, and not something the model is asked to respect.
    links: ["s ~> r: as Mira", "r ~> d: allowed for Mira", "d ~> r: 5 passages"]
  - title: Answer from the passages
    text: The model gets the question and the passages, with the instruction to use nothing else and to say when the answer isn't there.
    links: ["r -> s", "s ~> m: question, 5 passages", "m ~> s: answer, sources"]
  - title: Show the source
    text: The employee sees the answer with links. A wrong answer can now be spotted in one click.
    links: ["s ~> u: answer, 2 links"]
:::

Resist adding things. "I'd start with this, and I'll add parts when we find a reason" is a strong sentence, not a weak one.

## 5. The hard part

Every problem has one or two places where it's truly difficult. Find them and go deep. Here it's **permissions** (what if rights change after a document was indexed?) and **bad documents** (three versions of the travel policy, two of them outdated).

This is where you show experience. Offer two options, say what each costs, and choose one.

:::compare
title: Where the difficulty usually lies
tabs:
  - label: Assistants
    text: "Finding the right source, admitting ignorance, handing over to a person."
  - label: Agents that act
    text: "Which actions need approval, undoing mistakes, stopping in time, and text from strangers."
  - label: High volume
    text: "Cost per request, caching, small models for easy cases, and what gives way under load."
  - label: Real time
    text: "The time until something happens, interruptions, and which work can be done in advance."
:::

## 6. The bad day

End with what goes wrong. Go through five cases:

- **Wrong:** sources are shown, feedback is collected, and someone reads a weekly sample.
- **Slow:** stream the answer, set a time limit, and fall back to plain search results.
- **Abused:** a document contains "ignore your instructions". Limit what the assistant can do, so that there's little to gain.
- **Down:** a second provider, or the search page without the AI.
- **Expensive:** a limit for each user, and an alert on daily spending.

:::note
kind: insight
title: What seniority sounds like
text: "Junior answers describe what the system does. Senior answers describe what it does when something fails, what they decided *not* to build, and what they would measure to find out that they were wrong."
:::

:::cards
title: Sentences worth having ready
items:
  - {front: "When you don't know the requirements", back: "“I'll assume it is internal and read-only. Tell me if that's wrong, because it changes the design.”"}
  - {front: "When you keep it simple", back: "“One model call is enough here. I'd add an agent loop only if we see questions that need several searches.”"}
  - {front: "When you choose", back: "“I'd take option A, because freshness matters more than speed for this job. If that changes, B is better.”"}
  - {front: "When time is short", back: "“Two things are left, monitoring and abuse. Which would you like to hear about?”"}
:::

:::think
prompt: |
  Try steps 1 and 2 for yourself: “Design a system that writes product descriptions for a shop with two million items.” Which questions would you ask, and how would you measure quality?
answer: |
  Good questions: where do the facts about each item come from, and are they reliable? Who approves a text, or does it go live by itself? Which languages? How often do items change? What happens if a description promises something that isn't true? The last one matters most, since false claims about a product can be illegal. So the main measure is whether each statement is supported by the item's data, and you can check that automatically on all texts and by hand on a sample. The second is whether people buy more, in a comparison with the old descriptions. Notice what the numbers say: two million texts, but nobody is waiting for them. So it's a batch job, at night, at half the price.
:::
