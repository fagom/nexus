---
title: Context engineering for long tasks
level: intermediate
minutes: 13
summary: An agent's attention is limited. How to decide what it sees at each step, and what it's better off forgetting.
outcomes:
  - Explain why more context can make an agent worse
  - Use four techniques to keep a long task on track
  - Find out what is filling a context
key_points:
  - The context is the agent's desk. What isn't on it doesn't exist, and what lies around distracts.
  - Quality falls as the context fills, even far below the limit.
  - Keep pointers and not contents. Load what you need, when you need it.
  - Notes, summaries and separate helpers let a task outlive a single context.
references:
  - {kind: article, title: Effective context engineering for AI agents, url: "https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents", source: Anthropic Engineering, minutes: 15, why: "Defines the idea and compares the techniques."}
  - {kind: article, title: Context rot, url: "https://www.trychroma.com/research/context-rot", source: Chroma, minutes: 25, why: "Tests 18 models. All of them get worse as the input grows, and not evenly."}
  - {kind: video, title: "Context Engineering in 2026", url: "https://www.youtube.com/watch?v=WP3hjUXd918", source: AI Engineer, minutes: 63, why: "A long workshop on compaction, memory and cost. August 2026."}
interview:
  - q: Your agent works well for 15 steps and then starts to repeat itself. What do you suspect, and what do you do?
    level: intermediate
    a: The context is probably full of old tool results, and the goal and the earlier findings get lost among them. I'd look at what takes up the space. Then I'd shorten large results before they go in, keep a short progress file that is read again and again, and compact the history at a natural break. If a part of the work needs a lot of reading, a sub-agent does it and returns ten lines.
  - q: What's the difference between prompt engineering and context engineering?
    level: beginner
    a: Prompt engineering is about how I word the instructions. Context engineering is about everything the model sees at each step, meaning instructions, tools, documents, history and results, and how that changes during a long task. For one question the wording matters most. For an agent with a hundred steps, the instructions are a small part, and the selection of the rest decides.
deeper: [llms/context-windows, llm-platform/context-engineering]
---
Picture your desk while you work on something difficult. In the morning there's one sheet with the task. By the afternoon there are forty printouts, three cold coffees and a note you can't find any more. You haven't become less intelligent. You just can't see the important things.

An agent has a desk too. It's called the **context**, and after fifty steps it looks just like yours.

## Why more isn't better

At each step, the model reads everything from the beginning: instructions, tools, the conversation, every file it has opened, every result. Only what's in there exists for it. So the obvious thought is to put in as much as possible.

That doesn't work, for three reasons:

- **Attention is spread thin.** Researchers tested 18 models with simple tasks and made only the input longer. *All* of them got worse, some of them long before the official limit.
- **Similar things confuse.** Three versions of the same file from different steps are worse than none.
- **It costs.** The whole desk is paid for with each step.

:::bars
title: What fills an agent's context after 40 steps (an example)
unit: tokens
caption: "Typical proportions. The task itself is tiny. Most of it consists of old results that nobody needs any more."
items:
  - {label: "Old tool results", value: 92000}
  - {label: "The agent's own text", value: 21000}
  - {label: "Tools and instructions", value: 14000}
  - {label: "The task", value: 300}
:::

**Context engineering** means choosing, at each step, the smallest amount of information with which the next step succeeds.

## Four techniques

:::compare
title: Keeping the desk tidy
tabs:
  - label: Point, don't copy
    text: |
      Keep a **reference** in the context and not the content: file names, links, ticket numbers. The agent opens what it needs, and only then.

      *Not the 300-page manual, but its table of contents and a tool to open a page.*
  - label: Tidy up
    text: |
      Remove results that have done their job. The log from step 4 was read, and the finding is noted. Its 8,000 lines can go.

      When the context gets full, **compact** it: replace the history with a summary, and keep the goal, the decisions, the open points and the last few steps.
  - label: Take notes
    text: |
      The agent keeps a file with the plan and its progress, and reads it again from time to time.

      What's written down survives any tidying up. And reading the plan again brings the goal back into view.
  - label: Share out
    text: |
      A **sub-agent** gets a clean desk for one part of the work. It reads 60 files and returns ten lines.

      The mess stays on its desk.
:::

:::slides
title: A long migration in one context, tidied up
nodes:
  a: agent 0,1.5 Agent
  c: doc 5.4,0 Context
  n: note 0,4.6 PROGRESS.md
  s: agent 5.4,3.2 Sub-agent
frames:
  - title: Steps 1 to 20
    text: The agent reads, tries and changes. Each result lands in the context. After each finished table it adds a line to its progress file.
    links: ["a ~> c: results", "a ~> n: orders table done"]
  - title: A big search is handed over
    text: “Find all places that still use the old name.” The sub-agent reads 80 files and returns a list of 11 lines.
    links: ["a ~> s: find the old name", "s ~> a: 11 places"]
  - title: The context is nearly full
    text: Before anything gets lost, the history is replaced with a summary. What was decided, what's still open, what didn't work.
    links: ["c ~> a: summary, 2,000 tokens"]
  - title: It continues with a clean desk
    text: The agent reads its progress file and the current state of the files. It carries on as if nothing had happened.
    links: ["n ~> a: 4 of 9 done", "a ~> c: next step"]
:::

:::quiz
questions:
  - q: "What belongs in a good summary when a context is compacted?"
    options: ["All results, in smaller type", "The goal, decisions with reasons, open points, and dead ends", "Only the last message", "The complete list of tools"]
    answer: 2
    why: "Dead ends are often forgotten. Without them the agent will try the same thing again."
  - q: "An agent should know a 200-page style guide. What's the best way?"
    options: ["Paste it all in at the start", "Leave it out", "Give it the table of contents and let it open the chapter that it needs", "Fine-tune the model on it"]
    answer: 3
    why: "At each step it sees only what matters now, and everything else is one call away."
:::

## Results are where the space goes

The example above shows it: tool results are the largest item by far. That's where you save the most, and with little effort:

- **Shorten at the source.** Return 20 lines of a log and not 8,000. The rest is in a file whose name you give.
- **Filter before returning.** Only the failing tests and not the 900 that pass.
- **Don't store the same thing twice.** If a file is read again, the old copy is worthless.

:::sort
prompt: Keep it in the context, or put it elsewhere?
buckets: [Keep it, Put it elsewhere]
items:
  - {text: "The goal and the conditions", into: Keep it, why: "Needed in every single step."}
  - {text: "The full output of a successful build", into: Put it elsewhere, why: "“Build successful” says it all."}
  - {text: "“We tried approach B, and it fails with old data”", into: Keep it, why: "A dead end in one line. It saves an hour."}
  - {text: "The text of a web page that turned out to be useless", into: Put it elsewhere, why: "Keep the address with the note “nothing useful”."}
:::

## A trade-off you should know

Tidying has a price. From the lesson on caching you know that anything you change in the middle makes everything after it new, and therefore expensive. So don't tidy a little at each step. Do it **rarely and thoroughly**: at a natural break, when a part is finished.

:::order
prompt: Your agent's context fills up too fast. In which order do you proceed?
items:
  - Measure what takes up the space
  - Shorten the largest tool results
  - Move heavy reading to a sub-agent
  - Add a progress file
  - Compact the history at natural breaks
why: "Measuring first shows where the space goes. Compacting comes last, because it can lose something, and the others can't."
:::

:::video
youtube_id: esY99nYXxR4
title: "How we solved Context Management in Agents"
channel: AI Engineer
minutes: 16
why: "A report from practice, including what didn't work the first time. May 2026."
:::

:::note
kind: insight
title: The question for every token
text: "“Would the next step go worse without this?” If not, it's in the way. Good agents seem focused mainly because someone has kept their desk tidy."
:::

:::think
prompt: |
  After compaction, your agent forgets that the customer said at the beginning: “Don't touch the archive table under any circumstances.” It gets deleted. How do you prevent this for good?
answer: |
  On two levels. First, hard conditions don't belong in the history, where they can be summarised away. When the task begins, write them into a separate part that's never compacted, or into the progress file under “Must not happen”, and have it read after each compaction. Second, and more important: a rule whose violation does so much damage shouldn't depend on memory at all. The agent's database access gets no right to delete that table. Then the summary can be as bad as it likes. The first measure makes a mistake rare, and the second one makes it impossible.
:::
