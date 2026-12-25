---
title: Durable runs, retries and human approval
level: advanced
minutes: 13
summary: An agent that works for an hour will be interrupted. How it survives that, doesn't do things twice, and can wait for a person.
outcomes:
  - Make a long run survive a crash
  - Prevent an action from happening twice
  - Build in an approval that can take days
key_points:
  - Save progress after each step, outside the process that does the work.
  - Retries are normal, so each action with an effect needs a key that prevents doubles.
  - Waiting for a person is a state and not a process that sits there.
  - Limits for steps, time and money belong in the code around the agent.
references:
  - {kind: video, title: "Two Roads to Durable Agents: Replay vs. Snapshot", url: "https://www.youtube.com/watch?v=svCnShDvgQg", source: AI Engineer, minutes: 16, why: "Compares the two technical approaches clearly. May 2026."}
  - {kind: docs, title: Persistence, url: "https://docs.langchain.com/oss/python/langgraph/persistence", source: LangChain, minutes: 15, why: "How one popular framework saves the state after each step, and how it waits for people."}
  - {kind: article, title: Effective harnesses for long-running agents, url: "https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents", source: Anthropic Engineering, minutes: 14, why: "How an agent picks up its own work after a break. Mostly with simple files."}
interview:
  - q: Your agent crashes after sending an email but before saving that it did. What happens after the restart?
    level: advanced
    a: Without protection it sends the email again, since its saved state says that this step is still open. I can't make "send" and "save" one atomic step across two systems. So the action gets a key that is derived from the run and the step, and the key is saved before sending. The mail service, or a small table in front of it, rejects a second request with the same key. Then a retry does no harm.
  - q: How do you design an approval that may take three days?
    level: intermediate
    a: The run saves its state and the proposed action, sets the status to waiting, and ends. No process and no connection stays open. The person gets a message with exactly what will happen. Their click writes the decision and starts the run again from the saved state. I also decide what happens after a deadline, and check again before carrying it out, since the world may have changed in three days.
deeper: [llm-platform/agent-platform]
---
A chat answer takes ten seconds. If something goes wrong, the user presses "Try again".

An agent that moves 400 customer records to a new system works for fifty minutes. In minute 37 the server is restarted because of an update. What now? Start from the beginning? Then 290 customers are moved twice.

As soon as agents work for longer, an old topic comes back: **reliable processes on unreliable machines**.

## Save after each step

An agent's state is small: the conversation so far, the plan, and where it stands. Save it after each step in a database. Then the process that does the work is replaceable. If it dies, another takes over at the last saved point.

:::slides
title: A crash in the middle of the work
nodes:
  q: queue 0,1.5 Task
  a: worker 4.4,0 Worker 1
  b: worker 4.4,3 Worker 2
  d: db 9,1.5 Saved state
  x: service 13.4,1.5 Customer system
frames:
  - title: Work and save
    text: After each customer, the worker saves where it is.
    links: ["q ~> a: 400 customers", "a ~> x: move no. 290", "a ~> d: 290 done"]
  - title: The worker is gone
    text: A restart, a full memory, a pulled cable. The reason doesn't matter. The task's status is still “in progress”, but nobody reports in any more.
    links: ["d -> x"]
    hot: [a]
  - title: Another one takes over
    text: After a minute without a sign of life, the task is handed out again. Worker 2 reads the saved state.
    links: ["q ~> b: again", "d ~> b: 290 done"]
  - title: It continues with 291
    text: The first 290 aren't touched. The user notices nothing, except perhaps a short pause.
    links: ["b ~> x: move no. 291", "b ~> d: 291 done"]
:::

You don't have to build this yourself. There are tools for durable workflows, and many agent frameworks can save their state. There are two approaches. Some store **what has happened** and run through it again quickly after a crash. Others store a **picture of the current state**. For the first kind, your code must take the same path when it is run again, so the results of model calls have to be saved and not requested anew.

## Not twice

One gap remains. The worker sends the invoice, and *before* it can write "sent", it dies. Its successor sees "not sent" and sends it again.

This gap can't be closed completely, because sending and saving happen in two different systems. But you can make the repetition **harmless**.

:::compare
title: Three ways to avoid doubles
tabs:
  - label: A key
    text: |
      Each action gets a fixed identifier, such as `run-812/step-14`. The receiver remembers it and ignores a second request with the same one.

      Payment providers and many other services offer this. It's called an *idempotency key*.
  - label: Look first
    text: |
      Before the action, ask: "Is there already an invoice for order 5512?"

      It's simple and helps nearly everywhere, as long as two workers don't do it at the very same moment.
  - label: Set, don't change
    text: |
      "Set the stock to 12" can be repeated as often as you like. "Reduce the stock by 1" can't.

      Choose actions that lead to the same state.
:::

:::sort
prompt: What happens if this step runs twice?
buckets: [Harmless, Causes damage]
items:
  - {text: "Read a file", into: Harmless, why: "Reading changes nothing."}
  - {text: "Send an email to a customer", into: Causes damage, why: "They get two. It needs a key."}
  - {text: "Set the status of a ticket to “closed”", into: Harmless, why: "Closed twice is still closed."}
  - {text: "Transfer 50 euros", into: Causes damage, why: "The classic case. Never without a key."}
:::

:::quiz
questions:
  - q: "Why do you save the *answer* of the model after each call, and not only the question?"
    options: ["For billing", "It's shorter", "The provider requires it", "A repeated call might answer differently, and the run would then take another path"]
    answer: 4
    why: "After the restart, the agent has to continue its own story and not begin another one. It's also cheaper."
  - q: "A tool call fails with “service temporarily unavailable”. What's a good reaction?"
    options: ["Try again a few times with growing pauses, then tell the model", "End the run", "Ask the model for its opinion", "Try again without a break until it works"]
    answer: 1
    why: "Short disturbances are your code's business. If it lasts, the model should know, so that it can take another path or report it."
:::

## Waiting for a person

Some actions need consent: deleting, paying, sending. The person is in a meeting, at lunch or on holiday. So the pause can last three minutes or three days.

Don't leave a process waiting for that long. Treat waiting as a **state**. Save everything, end the process, and start again when the decision arrives.

:::order
prompt: An approval in the right order.
items:
  - The agent proposes an action and gives its reasons
  - The state is saved, and the run ends with the status “waiting”
  - The person sees exactly what will happen, and decides
  - The decision wakes the run
  - Check again whether it's still valid, then carry it out
why: "The last step is easy to forget. In three days the price has changed, or someone else has done it already."
:::

Think about **what the person sees**. "The agent wants to use the tool `update_batch`. Allow?" Nobody can judge that. They'll click "Yes", and after the tenth time without reading. Better: *"312 customers will get the new price list from 1 March. For example: Miller Ltd, from 40 to 44 euros. This can be undone for 30 days."*

And ask rarely. A person who has to approve sixty times a day approves everything. Let harmless things through, bundle similar ones, and save their attention for what really matters.

## Limits around it

An agent doesn't know that it's going in circles. Your code has to know:

- a maximum of **steps**, **time** and **cost** for each run
- a **brake** when the same call fails three times in a row
- a **stop button** that really works, checked before each step
- a clean end: what was done, what's still open, how someone can continue

:::note
kind: insight
title: Nothing new under the sun
text: "Queues, saved states, keys against doubles, pauses between attempts. All of this existed long before language models, for payments and orders. If you've built such systems, you know half of agent engineering already. Only the worker is new, and it improvises."
:::

:::video
youtube_id: svCnShDvgQg
title: "Two Roads to Durable Agents: Replay vs. Snapshot"
channel: AI Engineer
minutes: 16
why: "If you have to choose a tool for this, watch it first. It explains what each approach demands of your code."
:::

:::think
prompt: |
  An agent books business trips: flight, hotel, hire car. The flight is booked, and then the hotel is full. How should the system deal with that?
answer: |
  There's no “undo everything” across three companies, so you need a plan for halfway. Before the first booking, check that all three are available, and choose an order: first the things that can be cancelled for free, such as the hotel and the car, and the flight last. For each step, know the way back: book and cancel. If a step fails, there are two possibilities. The agent looks for a replacement within the approved limits, such as another hotel at a similar price. Or it goes back and cancels what has been done, with a key for each cancellation too. If neither works, a person gets a clear message: “The flight is booked and can be cancelled until 6 pm. No hotel under 150 euros. Your options are…” The worst solution is a cheerful “Trip booked!” with no bed.
:::
