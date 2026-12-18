## 1
### The request: a model, a limit and the whole conversation

Everything Claude does through the API goes through a single endpoint, `POST /v1/messages`. Whether you are classifying a support ticket, running a coding agent or answering a chat question, you build the same kind of request and read the same kind of reply. Learning that shape once pays for every other lesson in this module. The first diagram node is your code, the second is that endpoint.

A request has a few required parts and several optional ones:

- **`model`**: which model answers, as an exact id string. The current family has ids such as `claude-opus-5-5`, `claude-sonnet-5-5` and `claude-haiku-5-5`. Use the strings exactly as published: they are complete, and adding a date suffix you remember from an older model gives an invalid id. Do not construct ids by pattern.
- **`max_tokens`**: required. The most the model may generate in this reply. It is a cap, not a target, and it is part of what you are billed against because generated tokens cost money.
- **`messages`**: the conversation so far, a list of objects with a `role` (`user` or `assistant`) and `content`. The first message must be from the user. Content can be a plain string, or a list of typed blocks when you need images, documents, tool results and so on.
- **`system`** (optional): instructions that frame the whole conversation, kept apart from the turns so they are not mistaken for something the user said.
- Others you will meet: `tools`, `tool_choice`, `output_config` (structured output and effort), `thinking`, `stop_sequences`, `stream`, and `cache_control`.

You send it with an API key in the `x-api-key` header, normally through an official SDK, which handles authentication, retries and typing for you. Prefer the SDK to hand-written HTTP in an application: for Python that is the `anthropic` package, and the zero-argument client reads credentials from the environment. Where credentials live, and how to sign in without pasting keys into a file, is covered by the `ant auth login` flow documented with the SDKs, and the standing rule applies: keys belong in environment variables or a secret store, never in source control.

#### The first lab task

`build_request` writes the request as a plain dictionary and rejects mistakes before any network call. Look at the failure cases it must catch, because each is a real API error you would otherwise pay a round trip to discover: a `max_tokens` that is zero, negative, a string or a boolean (Python's `True` is an `int`, which is why the check includes it), an empty conversation, a conversation that starts with the assistant, and a role that is not `user` or `assistant`. Cheap validation before the call is a habit worth keeping, particularly in code that builds requests from user data.

#### Choosing a model

The model is the biggest lever on quality, speed and cost, and it is a decision you make per task, not once per project. A rough shape of the lineup: the largest models do the hardest reasoning and long-horizon agent work and cost the most; the mid-tier models are the everyday workhorses for coding and enterprise tasks; the small models are fast and cheap, good for classification, extraction and high-volume steps. All current models have large context windows. Prices differ by an order of magnitude, quoted per million tokens, and input and output are priced separately, with output costing several times as much as input.

How to choose: start with the most capable model that your latency and budget allow to establish what is *possible*, then try smaller models on the same task and measure whether quality holds. That measurement is the subject of the evals module. Two practical points:

1. **Pin the model id in configuration**, not in scattered string literals, so changing it is one edit followed by an eval run.
2. **Look capabilities up, do not assume them.** The Models API (`GET /v1/models`, and `GET /v1/models/{id}`) reports a model's context window and which features it supports, so code can ask instead of guessing. Features differ by model: thinking options, effort levels, structured outputs, forced tool choice. Later lessons show cases where a parameter valid on one model returns an error on another.

**Try it.** Write `build_request` and then read your own code base: where does a model id appear as a string literal more than once?

## 2
### The response: blocks, usage and a stop reason

The reply is a `message` object. Three parts matter. The second diagram node is the list of content blocks.

#### content: a list of typed blocks

`content` is **a list**, not a string. Each element has a `type`. A plain answer is one `text` block, but a reply can contain several blocks of different kinds: `text`, `tool_use` (the model asking you to run a tool, next lesson), `thinking` (reasoning, covered in the last lesson) and others for server-side tools. A single turn might read "I'll check that" as text, then a `tool_use` block, so code that grabs `content[0]["text"]` works in the demo and breaks in production. The robust way to get the words is to **join every `text` block**, which is exactly what the second lab task's `handle` does.

#### usage: what you were billed for

`usage` reports `input_tokens` and `output_tokens`, plus cache fields (`cache_creation_input_tokens`, `cache_read_input_tokens`) that the caching lesson uses. Log it for every request. Cost, latency and quality problems all show up in these numbers first, and per-request token counts are how you notice a prompt that quietly doubled in size. For planning before you send, there is a token counting endpoint (`POST /v1/messages/count_tokens`), which counts without generating.

#### stop_reason: why it ended

This field is the one beginners skip and professionals check first, **before reading the content**. The values:

| `stop_reason` | Meaning | What your code should do |
|---|---|---|
| `end_turn` | the model finished naturally | use the answer |
| `stop_sequence` | it produced one of your stop sequences | use the answer |
| `max_tokens` | it hit your cap mid-answer | **do not treat as complete**: raise the cap or continue |
| `tool_use` | it wants you to run a tool | run it, send the result, call again |
| `refusal` | a safety classifier declined | do not retry blindly; show a handled message |
| `pause_turn` | a server-side tool loop paused | send the response back unchanged to resume |

`handle` maps each reason to an action and raises on a value it does not know. That last part is a deliberate design choice: new stop reasons appear as the API grows, and code that treats an unknown value as "done" will silently pass a half-finished or refused response downstream. Failing loudly on the unexpected is cheaper than failing quietly on it.

Refusals deserve a particular note. On the most capable models, safety classifiers can decline a request: you still get an HTTP 200, and a `stop_reason` of `refusal` with details about the category. Code that reads `content` without checking will often find it empty or partial. The platform offers fallback options for refusal, documented per model; the habit to build now is simply to branch on the reason.

**Try it.** Write `handle`, then add a seventh case of your own. What would your application show a user for `refused`?

## 3
### Stateless conversations, truncation and continuing

The API **remembers nothing between requests.** There is no session on the server. If you want a three-turn conversation, the third request carries all three user turns and both assistant replies. The model sees exactly what the request contains and nothing else, which has three practical consequences. The third diagram node is the history you keep.

**You own the history.** Your application stores the messages, decides what to send, trims old turns when they get long, and can edit or summarise them. That flexibility is the basis of agent memory and context management (a later lesson). Cost grows with the conversation length, because every request pays for the whole history as input; this is the main reason prompt caching exists.

**Append the assistant's blocks exactly as returned.** When continuing, add `{"role": "assistant", "content": response.content}`, the whole list, not just the text. In a tool conversation the `tool_use` blocks must be there for your later `tool_result` to refer to, and thinking blocks must be passed back unchanged. Extracting only the text string and appending that is a classic source of broken tool loops and lost reasoning.

**Instructions in `system` persist because you resend them.** There is no setting that makes the model remember them for you.

#### Truncation

If the reply reaches `max_tokens`, the text stops wherever it was. You have two choices. One is to raise `max_tokens` and run again (for long outputs, use streaming, which keeps the connection alive and avoids request timeouts; the SDK's final-message helper returns the complete reply if you do not need the events). The other is to **continue**: append the partial assistant content and a short user message such as "Continue.", and call again, joining the pieces. The third lab task, `complete`, does the second, with a limit on continuations so a runaway cannot loop for ever, and it works on a copy so the caller's list is not changed behind their back. Some newer models reject prefilling the assistant turn (starting the reply for it), which is why continuation uses a user message instead of a half-written assistant one.

#### Errors and reliability

Real code needs the unhappy paths: rate limits (HTTP 429), overload and server errors (5xx), invalid requests (400) and authentication failures (401). The SDKs retry the transient ones with backoff by default; set sensible timeouts, log request ids from responses, and never retry a 400, since the same bad request will fail again. For batch workloads, the Message Batches API runs many requests asynchronously at a lower price, trading latency for cost.

#### Streaming

For long outputs or interactive UIs, set `stream: true` (or use the SDK's streaming helper) to receive the reply as events while it is generated. You get lower time to first token and avoid timeouts on long generations. You pay the same tokens. Streaming changes how you consume the reply, not what the reply is, so everything in this lesson still applies once the final message is assembled.

#### Common mistakes

- **Reading `content[0].text`** and ignoring other blocks.
- **Not checking `stop_reason`**, so truncated or refused output looks like an answer.
- **Hard-coding model ids** in many places.
- **Appending only text** to the history in tool conversations.
- **Treating the API as stateful.**
- **Retrying every error**, including 400s.
- **Logging nothing from `usage`**, then being surprised by the bill.
- **Putting secrets in the prompt** or the code.

**Try it.** Write `complete`, then change `max_continues` to 0 and read the failure. When would you prefer an error over a continuation?

#### A worked scenario: a summariser that never lies about being done

Kai's team summarises long support threads. The first version called the API with `max_tokens=300` and displayed `content[0].text`. In production, about one summary in twenty ended in the middle of a sentence, and a few were empty. Kai changes three things. First, a wrapper reads `stop_reason` and joins all text blocks, so an empty `refusal` becomes a clear "could not summarise" message instead of a blank box. Second, `max_tokens` rises to 600 and any `max_tokens` stop triggers one continuation, with the join logged as a metric so the team can see how often it happens. Third, the model id moves into configuration and the wrapper logs `usage` with each call. A week later the metrics show that 3% of calls continue and that the average input size has crept up because a template added a long disclaimer to every prompt. Both findings come from fields that were in every response from the start.

#### Questions people ask at this point

**Do I need the SDK?** For applications, yes: it gives retries, typing, streaming helpers and credential handling. Use raw HTTP only for shell scripts, unsupported languages or when you have a specific reason.

**Can I change the system prompt mid-conversation?** You resend it each time, so you can, but changing it changes the prompt prefix, which affects caching. The platform also offers a way to add operator instructions mid-conversation without editing the top-level prompt; see the caching lesson.

**How long can a conversation be?** Up to the model's context window, which is large on current models, but cost and attention quality get worse long before the limit. Context management is a later lesson.

**What is the difference between this and Claude Code?** Claude Code is an application built on this API: it adds tools, a loop, permissions and memory around exactly the requests described here.

**Is temperature settable?** Sampling parameters such as temperature are rejected on newer models, and the API is removing them across models, so do not build behaviour on them. Control style with the prompt and, where available, effort.
