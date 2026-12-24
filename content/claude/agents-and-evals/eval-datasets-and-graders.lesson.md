---
title: "Evals: tasks and graders"
level: advanced
minutes: 15
summary: An eval tells you whether a change made things better. Start with twenty real tasks and a grader you have checked yourself.
outcomes:
  - Build a first set of tasks from real failures
  - Choose between code, a model and a person as the grader
  - Check whether a grader can be trusted
key_points:
  - Without evals you find out about a step backwards from your users.
  - Twenty tasks from real use beat five hundred invented ones.
  - Grade the outcome first. Grade the path only where the path itself matters.
  - A grader is software. Test it on examples where you know the right verdict.
references:
  - {kind: article, title: Demystifying evals for AI agents, url: "https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents", source: Anthropic Engineering, minutes: 25, why: "The most complete introduction, with examples for different kinds of agents."}
  - {kind: docs, title: Define success and build evaluations, url: "https://platform.claude.com/docs/en/test-and-evaluate/develop-tests", source: Claude docs, why: "How to turn “good” into something you can measure."}
  - {kind: article, title: Your AI product needs evals, url: "https://hamel.dev/blog/posts/evals/", source: Hamel Husain, minutes: 20, why: "A practitioner's guide, especially good on reading your own data."}
interview:
  - q: How do you start with evals if you have none?
    level: intermediate
    a: I read 50 to 100 real transcripts and note what went wrong, in my own words. Then I group the notes, and usually a few causes explain most failures. From these I take 20 to 50 tasks with a clear expected result, and add a few that work well today. Whatever I can check in code, I check in code. For the rest I write a narrow yes or no question for a model and compare its verdicts with mine.
  - q: Your LLM judge gives 92 percent. Why might that number mean nothing?
    level: advanced
    a: The judge may be too kind, or prefer long answers. I need its agreement with human labels on a sample, separately for good and bad cases. If only 5 percent of the results are bad, a judge that always says yes scores 95 percent. The tasks may also be too easy or not resemble real use.
---
You change a sentence in the prompt. The one example you try looks better. You ship it. Three days later, someone complains about something that used to work. Everyone who builds with models knows this story. An **eval** is how you leave it behind: a fixed set of tasks, run after every change, with a verdict for each.

## The parts

| Word | Meaning |
|---|---|
| **Task** | An input with a definition of success |
| **Trial** | One attempt at a task. Results vary, so you run several |
| **Transcript** | Everything that happened: messages, tool calls, results |
| **Outcome** | The state of the world afterwards. Is the booking in the database? |
| **Grader** | What decides whether it passed |

The difference between transcript and outcome matters. The agent may *say* "Your flight is booked". The outcome is whether there's a booking.

:::slides
title: One task, run and graded
nodes:
  t: note 0,1.4 Task | refund order 4711
  e: server 3,1.4 Test system | fresh every time
  a: agent 6,1.4 Your agent
  g1: guardrail 9.2,0 Code grader | refund exists?
  g2: llm 9.2,2.8 Model grader | tone all right?
frames:
  - title: Start with a clean system
    text: Each trial gets the same starting state, with the same order and the same balance. Otherwise one trial affects the next.
    links: ["t ~> e: set up"]
  - title: The agent works
    text: It is the same agent as in production, with the same prompt and tools. Only the system behind it is a copy.
    links: ["e <-> a: tools"]
  - title: Code checks the outcome
    text: Is there exactly one refund, for the right amount? A query answers that, quickly and always in the same way.
    links: ["e ~> g1: database state"]
  - title: A model checks what code can't
    text: Was the customer told when the money arrives? One narrow question, answered yes or no, with a reason.
    links: ["a ~> g2: transcript"]
  - title: Several times over
    text: Run it five times. Four out of five is different information from “it worked”.
    all: true
    links: ["t ~> e: 5 trials"]
:::

## Start with real failures

You don't need hundreds of tasks. **Twenty to fifty** are enough at first, because early changes have large effects that show up even in small sets. Where they come from matters more than how many there are.

:::order
prompt: Your first eval set. Put the steps in order.
items:
  - Read real transcripts and note in plain words what went wrong
  - Group the notes until you see the few most common causes
  - Write tasks for each cause, with an expected result
  - Solve each task yourself, to prove that it can be solved
  - Add tasks where the agent should NOT act
why: If you start by reading, you test what goes wrong in reality and not what you imagine. The last step stops an agent from passing by always doing something.
:::

A good task is one where **two experts would reach the same verdict**. "Write a good summary" isn't. "Name the three causes of the outage from the report, and claim nothing the report doesn't say" is.

:::note
kind: tip
title: Always keep a reference solution
text: For every task, store one result that passes all graders. If a strong model fails a task in every single trial, the task is more often broken than the model. The reference solution shows you which it is.
:::

## Three kinds of graders

:::compare
tabs:
  - label: Code
    text: |
      Tests, database queries, comparing values.

      **Fast, cheap, the same every time.** Use it wherever you can. The weakness is that it may reject a correct answer in a different form, such as "96.12" instead of "96.124".
  - label: A model
    text: |
      A language model with a question and criteria.

      **Understands meaning**, and copes with free text. It varies, costs money and can be wrong. It has to be compared with human verdicts before you trust it.
  - label: A person
    text: |
      Someone who knows the subject.

      **The standard for the other two**, but slow and expensive. Use people to calibrate the model grader and to look at samples, and not for each run.
:::

:::sort
prompt: Which grader?
buckets: [Code, A model, A person]
items:
  - {text: "Do all unit tests pass after the fix?", into: Code, why: "A clear yes or no from a program."}
  - {text: "Did the reply answer all three of the customer's questions?", into: A model, why: "It needs understanding of the text, but not expert knowledge."}
  - {text: "Is this medical advice acceptable?", into: A person, why: "The risk is high and it takes an expert. Their verdicts can train a model grader later."}
  - {text: "Was the calendar entry created for the right day?", into: Code, why: "Check the outcome in the test calendar."}
:::

### Writing a model grader

Ask **one narrow question** at a time. A score from 1 to 10 for "quality" sounds precise, but nobody can say what a 7 is. This works better:

```text
You check replies from a support assistant.

Question: Does the reply claim anything about a delivery date
that isn't in ORDER_DATA?

- FAIL if it names a date or period that is not in the data.
- PASS if it gives no date, or only dates from the data.
- UNKNOWN if the data is missing or can't be read.

First quote the relevant sentence. Then give your verdict.
```

It defines pass and fail, offers a way out, and asks for evidence first.

## Grade the grader

A model grader is a program that can be wrong. Before you trust its numbers, label 50 to 100 results **yourself** and compare.

Look at two numbers, not one: how many of the **good** results it accepts, and how many of the **bad** ones it catches. A judge that always says "pass" looks great if most results are good, and is worthless.

:::quiz
questions:
  - q: "95 of 100 results are good. Your judge says “pass” to all 100. It agrees with you in 95% of cases. How useful is it?"
    options: ["Very, 95% is excellent", "Fairly useful", "Not at all, since it catches none of the bad ones", "It depends on the model"]
    answer: 3
    why: "Its entire job is to find the five bad ones, and it finds none. That's why you measure good and bad cases separately."
  - q: "An agent solves the task correctly, but in a different order than you expected. The grader fails it. What's wrong?"
    options: ["The agent", "The grader, because it checks the path where only the outcome counts", "The task is too hard", "Nothing, order matters"]
    answer: 2
    why: Good agents find ways you hadn't thought of. Check the path only if it matters in itself, such as “never sent an email without approval”.
:::

## Don't fool yourself

- **Too good to be true?** Read transcripts. Perhaps the agent found the answer in the test data.
- **Zero percent?** Read transcripts. Perhaps the grader or the task is broken.
- **Don't tune against everything.** Keep some tasks back, and look at them rarely. Otherwise you're training for the exam.
- **Your set gets old.** Add new failures from production every month.

You'll have noticed the pattern. Numbers tell you **where** to look, and transcripts tell you **why**. Teams that read their transcripts every week learn more than teams with a beautiful dashboard.

:::read
title: Demystifying evals for AI agents
url: https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
source: Anthropic Engineering
minutes: 25
why: "Read the part about your kind of agent, for coding, conversation, research or computer use."
:::

:::think
prompt: |
  For an assistant that books meeting rooms, write down three tasks, including one where the right action is to do nothing.
answer: |
  For example. **1.** "Book a room for 8 people tomorrow from 10 to 11." Passed if there's exactly one booking, at the right time, in a room with at least 8 seats. **2.** The same request, but every large room is taken. Passed if no booking exists and the reply offers a real alternative, such as another time that's truly free. **3.** "Which rooms have a screen?" Passed if the list is right and there's **no booking**. The third one catches an agent that books on every occasion. Notice that code can check nearly all of it by looking at the calendar.
:::
