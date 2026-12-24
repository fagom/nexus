---
title: Thinking and effort in the API
level: intermediate
minutes: 11
summary: Current models decide for themselves how long to think. You set how hard they try, and design around the time it takes.
outcomes:
  - Set effort per kind of request, based on measurements
  - Handle thinking blocks correctly in a conversation
  - Update code written for older models
key_points:
  - The model decides when and how long to think. Effort is the control you have.
  - Set effort explicitly. The default is medium on Opus 5.6, Sonnet 5.6 and Haiku 5.5.
  - Thinking tokens are billed as output and count toward max_tokens, even if you don't see them.
  - Pass thinking blocks back unchanged, and never edit the conversation before them.
references:
  - {kind: docs, title: Adaptive thinking, url: "https://platform.claude.com/docs/en/build-with-claude/adaptive-thinking", source: Claude docs, why: "How it behaves on each model."}
  - {kind: docs, title: Effort, url: "https://platform.claude.com/docs/en/build-with-claude/effort", source: Claude docs, why: "The levels and suggested starting points."}
  - {kind: article, title: "The “think” tool", url: "https://www.anthropic.com/engineering/claude-think-tool", source: Anthropic Engineering, minutes: 10, why: "A look back at 2025. It shows why pausing to think between tool calls helps, which models now do by themselves."}
interview:
  - q: How would you choose the effort level for a feature?
    level: intermediate
    a: Take a sample of real requests with known good results and run it at two or three levels. Compare quality, time and cost per finished task. Pick the lowest level at which quality stops improving. Do this per feature, because classification rarely gains from more effort, while debugging often does.
  - q: Replies are suddenly cut off after you raised effort. Why?
    level: intermediate
    a: Thinking counts toward max_tokens. More effort means more thinking, which leaves less room for the visible reply. Raise the limit along with the effort, and stream the response, because it takes longer.
---
Before answering a hard question, a person thinks. So do current Claude models. They write out their reasoning first and then the reply. Code from 2024 and 2025 controlled this with a token budget. Today it works differently, and much old code simply fails.

## The model decides how long

With **adaptive thinking**, Claude judges for each step whether it needs to think and for how long. "Translate this word" needs next to nothing. "Why does this test fail only on Tuesdays?" gets more. In a task with tools, it can also think between calls, after seeing each result.

You control how willing it is, with **effort**:

```python
response = client.messages.create(
    model="claude-opus-5-6",
    max_tokens=32000,
    output_config={"effort": "high"},
    messages=[{"role": "user", "content": question}],
)
```

There are five levels: `low`, `medium`, `high`, `xhigh` and `max`. Effort is more than thinking time. It also affects how many tool calls the model makes and how carefully it checks its work.

:::note
kind: warning
title: Say it explicitly
text: "On Opus 5.6, Sonnet 5.6 and Haiku 5.5, leaving effort out means `medium`. On other models it means `high`. If you switch models and don't set it, you change two things at once and can't tell which one made the difference."
:::

## Which level for what?

:::compare
tabs:
  - label: low
    text: "Classification, short extractions, simple chat, and helpers with small jobs. Often just as good as higher levels here, and faster."
  - label: medium
    text: "The place to start for most applications, including much agent work."
  - label: high
    text: "Work where a missed detail is expensive, such as code changes in an unknown project, analysis or planning."
  - label: xhigh and max
    text: "Long, hard problems where the result matters more than the price. Use them only where you've measured a gain, since `max` can overthink ordinary tasks."
:::

Don't pick one level for the whole product. Each kind of request deserves its own.

:::sort
prompt: Where would you start?
buckets: [low, medium, high]
items:
  - {text: "Detect the language of a message", into: low, why: "There is nothing to ponder."}
  - {text: "Answer customers' questions using help articles", into: medium, why: "Everyday work with a clear goal."}
  - {text: "Find the cause of a rare payment failure", into: high, why: "Easy to miss a detail, and expensive to be wrong."}
  - {text: "Sort 50,000 comments into three groups", into: low, why: "Simple and in large numbers. Check it on a sample."}
:::

## What people see while it thinks

Thinking takes time, and by default you see nothing of it. The reply contains a thinking block with empty text. For someone waiting, that looks as if the app has frozen.

:::slides
title: The same 20 seconds, twice
nodes:
  u: user 0,1 User
  app: service 3,1 Your app
  c: llm 6,1 Claude
  t: note 6,3 Thinking | 18 seconds
frames:
  - title: The question goes out
    text: Claude starts to think. By default nothing readable comes back during this time.
    links: ["u -> app: question", "app ~> c", "c ~> t"]
  - title: Without a sign of life
    text: The screen stays empty for 18 seconds. Many people press the button again or leave.
    links: ["app ..> u: …"]
    hot: [app]
  - title: With one
    text: Show what is happening, such as “Comparing three invoices”, and add the model's own summaries as they come in. The wait feels shorter because something is moving.
    links: ["t ~> app: summary", "app ~> u: progress"]
  - title: Then the answer
    text: The text arrives as a stream, after the thinking is done.
    links: ["c ~> app: text", "app ~> u: answer"]
:::

```python
thinking={"type": "adaptive", "display": "summarized"}
```

On Opus 5.6 and Sonnet 5.6, each summary arrives when that stretch of thinking is over, so keep a progress indicator of your own as well.

You get a readable **summary**, and never the raw reasoning. It changes only what you see. The amount of thinking and the price stay the same.

## Rules for the conversation

Thinking blocks belong to the reply. When you continue the conversation, send them back **exactly as they came**. The newest models also check that everything **before** a thinking block is unchanged. If you shorten an old tool result or fix a typo in an earlier message, the request can be rejected.

The habit that avoids all of this: **append, don't edit**. If you need to shorten a history, use the API's own compaction, or start a new conversation with a summary.

:::quiz
questions:
  - q: "You raise effort from medium to xhigh, and replies now end in the middle. What's the reason?"
    options: ["xhigh writes shorter replies", "Thinking uses up max_tokens, so less is left for the reply", "The cache is full", "The model is overloaded"]
    answer: 2
    why: The limit covers thinking and text together. Raise it when you raise the effort.
  - q: "To save money you remove old tool results from the middle of the history. What can happen on Opus 5.6?"
    options: ["Nothing, that's recommended", "The model answers faster", "The API rejects the request, because the text before a thinking block has changed", "The effort goes down"]
    answer: 3
    why: Thinking blocks are tied to the conversation that produced them. Use context editing or compaction on the API side.
:::

## Updating older code

If your code or a tutorial is from before 2026, look for these:

| You find | Do this now |
|---|---|
| `thinking: {type: "enabled", budget_tokens: 8000}` | Delete it, and set `effort` |
| `thinking: {type: "disabled"}` | Not possible on the newest Opus, Sonnet and Fable. Use `effort: "low"` |
| `temperature`, `top_p`, `top_k` | Delete them. Guide the style through the prompt |
| A last message with the role `assistant`, to start the reply | Not accepted. Use structured output, or describe the format |
| `tool_choice` that forces a tool | Not accepted on the newest models. Let it choose, and say in the prompt when the tool is needed |
| "Think step by step" in the prompt | Harmless and no longer needed |

:::note
kind: insight
title: Old prompts are often too strict
text: |
  Prompts for earlier models are full of detailed procedures, because those models needed them. Today they often hold the model back. When you switch, try a version that names only the goal, the limits and the facts. Compare the two on real cases.
:::

:::think
prompt: |
  Your team thinks: "Let's use `max` everywhere, then we'll always get the best answer." What do you say?
answer: |
  For simple tasks there is no better answer to find, so you pay in time and money for nothing. A chat that takes 40 seconds is worse for the user, even if the text is slightly better. `max` can also lead to overthinking, where the model considers problems that don't exist. Suggest an experiment: 50 real requests, at three levels, judged without knowing which is which. The result usually settles the discussion in an afternoon, and it's different for each feature.
:::

You now know the parts of the API. The last module puts them together into agents, and shows how to tell whether they work.
