---
title: The control room
level: advanced
minutes: 10
summary: "A shop has cameras. Useful only if somebody looks at the monitors and knows what they're looking for. Langfuse is the control room for LLM applications: traces, costs, ratings, prompt versions. How to connect it, and what you do there in the first week."
outcomes:
  - Connect LangChain and LangGraph to Langfuse
  - Name traces, sessions, users and scores sensibly
  - Choose between cloud and running it yourself
  - Set up a weekly routine that improves something
key_points:
  - "One callback, and everything's recorded."
  - "Without a user, session and version, traces can hardly be found."
  - Scores make a collection of traces into something measurable.
  - Reading a few traces every week is worth more than ten dashboards.
references:
  - {kind: docs, title: "Langfuse documentation", url: "https://langfuse.com/docs", source: Langfuse, minutes: 10, why: "The entry. The SDK has changed a lot, so always look here for the current names."}
  - {kind: docs, title: "Tracing data model", url: "https://langfuse.com/docs/observability/data-model", source: Langfuse, minutes: 8, why: "Trace, observation, session, score, in one picture."}
  - {kind: docs, title: "OpenTelemetry integration", url: "https://langfuse.com/integrations/native/opentelemetry", source: Langfuse, minutes: 10, why: "How to send there from any language, without the SDK."}
  - {kind: docs, title: "Self-host with Docker Compose", url: "https://langfuse.com/self-hosting/deployment/docker-compose", source: Langfuse, minutes: 10, why: "To try it out on your own computer."}
interview:
  - q: What do you use a tool like Langfuse for?
    level: intermediate
    a: "For four questions. What happened in this one conversation, so tracing. What does it cost, per feature and customer. Is it good and getting better, through scores from users, code and model judges. And which prompt version was that. I could collect it with OpenTelemetry in a general system too, but the view of conversations, tokens and prompts would be missing there."
  - q: Cloud or self-hosted?
    level: intermediate
    a: "I look at the data first. If there are health or bank data in the conversations, or a contract demands it, I host it myself or take a region that fits. Otherwise the cloud's faster. Self-hosting means running Postgres, ClickHouse, Redis and object storage, with backups and updates. That isn't free, only paid for differently."
---
Behind the shop there's a small room with monitors. Till 1, till 2, entrance, storeroom. If something happens, you go in, wind back, and **see** what happened. And once a week the manager looks where queues form.

The cameras alone don't help. Somebody has to look. And they have to know which camera shows what, otherwise you wind back through hours of film.

**Langfuse** is such a control room for LLM applications: open source, in the cloud or on your own server.

## Connecting it

```bash
pip install langfuse
export LANGFUSE_PUBLIC_KEY=…  LANGFUSE_SECRET_KEY=…  LANGFUSE_BASE_URL=https://cloud.langfuse.com
```

```python
from langfuse.langchain import CallbackHandler
handler = CallbackHandler()
agent.invoke(
    {"messages": [("user", question)]},
    config={
        "callbacks": [handler],
        "metadata": {
            "langfuse_user_id": "u_4711",            # internal number, no email address
            "langfuse_session_id": "chat_889",       # the whole conversation
            "langfuse_tags": ["support", "prompt-v12"],
        },
    },
)
```

(As of the Python SDK version 5, December 2026.) That's all. Every model call, every tool and every node appears, nested, with tokens and costs.

In scripts and serverless functions, call `get_client().flush()` at the end. It's sent in the background, and if the process is over sooner, the last traces are missing.

:::diagram
title: How it's ordered
nodes:
  s: panel 0,1.4 Session | one conversation
  t1: doc 4.6,0 Trace | question 1
  t2: doc 4.6,2.8 Trace | question 2
  g: llm 9.2,0 Generation | model, tokens, price
  o: tool 9.2,1.9 Span | tool, node
  c: guardrail 9.2,3.8 Score | thumbs down
links: ["s -> t1", "s -> t2", "t2 -> g", "t2 -> o", "t2 -> c"]
hot: [t2]
caption: "Session → trace → steps. A score can hang on each of them."
:::

:::quiz
questions:
  - q: "You've recorded traces for a month, but without session and user. What can't you do?"
    options: ["See costs", "Follow one customer's conversation over several questions, or look at a complaint", "Anything", "See the models"]
    answer: 2
    why: "And you can't add it later. So set these three from the first day: user, session, version."
  - q: "Langfuse is unavailable. What happens to your app?"
    options: ["It stops", "It gets slower with every request", "Answers are wrong", "Nothing: it's sent in the background. Only these traces are missing"]
    answer: 4
    why: "Observation must never bring down what's being observed. Test it once: set a wrong address, and see whether the app keeps running."
:::

## Scores: from looking to measuring

A trace says *what* happened. A **score** says *how good* it was. Three sources:

:::compare
title: Who rates?
tabs:
  - label: Users
    text: |
      Thumbs up/down. Real, but rare: often only one in a hundred clicks. Better are **actions**: did they copy the answer? Ask again? Demand a human?
  - label: Code
    text: |
      "Is there a source? Does the order number exist? Under 200 words?" On all of them, for free. Begin here.
  - label: A model as judge
    text: |
      "Does the answer follow from the sources?" On a sample. Only trust it once you've compared it with your own judgements (two lessons further on).
:::

```python
langfuse.create_score(trace_id=trace_id, name="has_source", value=1, data_type="BOOLEAN")
```

Then you can filter: *all traces of yesterday with `has_source = 0`*. That's the list you read.

Don't start with ten scores. One that shows your most frequent mistake is enough for the first month. Every further one has to be maintained, and a score that nobody believes any more does more harm than none, because it takes away trust in the others.

:::order
prompt: "The first week"
items:
  - "Connect it, with user, session and version"
  - "Read 30 conversations in full"
  - "Note what goes wrong, and group it"
  - "Build a code score for the most frequent mistake"
  - "Collect the failed ones in a dataset"
  - "Improve something and compare on the dataset"
why: "Many begin with a dashboard. It shows numbers whose meaning you only know after you've read conversations."
:::

## Cloud or your own?

:::sort
prompt: What argues for what?
buckets: [Cloud, Run it yourself]
items:
  - {text: "Three people, a prototype, no sensitive data", into: Cloud, why: "Running in five minutes."}
  - {text: "Patient conversations, data mustn't leave the building", into: Run it yourself, why: "And even then: mask, and limit access."}
  - {text: "Nobody has time for updates and backups", into: Cloud, why: "There are several databases behind it (Postgres, ClickHouse, Redis, object storage)."}
  - {text: "The contract demands a certain region", into: Cloud, why: "Check first: there are regions in the EU, the USA and Japan. Perhaps that's enough."}
:::

:::note
kind: warning
title: Mask before it leaves
text: "Langfuse can be given a function that masks inputs and outputs **in your process**, before anything's sent. Card numbers, phone numbers, email addresses. What was never sent needn't be deleted either."
:::

There are alternatives: LangSmith (from the LangChain makers), Arize Phoenix, Braintrust and others. The ideas are the same. If you record with OpenTelemetry, changing isn't hard.

:::video
youtube_id: THfB4p2xCFY
title: "Langfuse Walkthrough - Full Demo of Agent Tracing, Evals, Experiments and Prompt Management"
channel: Langfuse
minutes: 14
why: "A tour through the interface with an agent. Afterwards you know where to find what."
:::

:::think
prompt: |
  Three months after its introduction: 2 million traces, twelve dashboards, and nobody looks. The bot hasn't got any better. What's missing, and what would you do with one hour a week?
answer: |
  What's missing is the way **from looking to changing**. Cameras don't stop a theft.

  One hour, always on the same day, two people:

  - **25 min:** read 15 conversations. Five with thumbs down, five where the user asked for a human, five at random. (The random ones show problems that nobody reports.)
  - **10 min:** one line for each: "fine" or what was wrong.
  - **15 min:** choose the most frequent problem. Just one. Who does what by next week?
  - **10 min:** last week's change: did the number move?

  Add the failed cases to the dataset. After three months you have some 150 real, difficult examples. That's more valuable than the bot itself, since it tells you with any new model within minutes whether you can switch.

  Of the twelve dashboards, keep one with four numbers: conversations, share handed over to humans, costs per conversation, p95 duration. A number that wouldn't make you do anything if it changed doesn't need a monitor.
:::
