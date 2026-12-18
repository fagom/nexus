## 1
### Messages: roles

Imagine calling a **bank's customer-care line**. Before your call, the supervisor has pinned a briefing on the agent's desk: *"Be polite, never share account numbers, speak Hindi or English as the caller prefers."* You (the **caller**) say what you need. The **agent** answers. If the agent has to check something, a clerk in the back office hands over a **slip** with the result, and the agent reads it out. The whole call, written down line by line, is a **transcript**. A language model works from exactly such a transcript, and nothing else: it has no memory of earlier calls, no feeling of who you are, only the lines you send it this time.

The caption: *"A conversation is a list: system instructions, human turns, AI replies and tool results."* The picture shows one box: `your code`, the program that builds the transcript.

### What a chat model is, in one paragraph

A **large language model (LLM)** reads text and predicts what text should come next. A **chat model** is an LLM trained to continue a *conversation*: given the lines so far, it writes the next reply. A **provider** (Anthropic, OpenAI, Google and others) hosts the model behind a web API, and charges per **token** (a chunk of text, roughly three-quarters of an English word). **LangChain** is a Python library that gives all these providers one common interface, so your code isn't rewritten when you change model. Its core piece is the **chat model object** and its **message** classes.

### The four kinds of message

Each line of the transcript is a message object with a **role** and some **content**:

| Class | `.type` | Role in the call-centre picture | Who writes it |
|---|---|---|---|
| `SystemMessage` | `system` | The supervisor's briefing | You (the developer) |
| `HumanMessage` | `human` | The caller | The end user (or your code, on their behalf) |
| `AIMessage` | `ai` | The agent's reply | The model |
| `ToolMessage` | `tool` | The slip from the back office | Your code, after running a function the model asked for |

```python
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage

messages = [
    SystemMessage("You are a terse assistant for a Pune weather service."),
    HumanMessage("What's the weather in Pune?"),
]
print([m.type for m in messages])        # ['system', 'human']
print(messages[0].content)               # You are a terse assistant for a Pune weather service.
```

Every message has `.content` (the text; for multimodal models, a list of parts such as text and images), `.type` (the role name above), an optional `.name`, and an `.id`. An `AIMessage` adds more: `.tool_calls`, `.usage_metadata` and `.response_metadata`, which the next steps use.

### The conversation is a list you maintain

The key fact that surprises newcomers: **the model is stateless**. It remembers nothing between calls. To make it seem to remember, **you send the whole transcript every time**:

```python
history = [SystemMessage("You are a helpful tutor.")]

def chat(model, user_text):
    history.append(HumanMessage(user_text))
    reply = model.invoke(history)          # the whole history goes in, every time
    history.append(reply)                  # the AIMessage comes back; keep it
    return reply.content
```

Turn two sees turn one only because *you* appended it. That has three consequences:

1. **Memory is your job.** Where the list lives (a variable, a database, a LangGraph checkpoint in the later module) is your design decision
2. **Cost grows.** Each turn pays for all the earlier turns again. If every turn adds about 400 tokens, turn *n* sends about 400 × *n* tokens, so ten turns send 400 × (1 + 2 + … + 10) = **22,000 tokens in total**, not 4,000. Cost is *quadratic* in the length of the chat
3. **Context is limited.** A model can read only so many tokens at once (its **context window**). A long chat must eventually be trimmed or summarised

A quick tool for the third: `trim_messages` keeps the most recent messages that fit a budget:

```python
from langchain_core.messages import trim_messages

hist = [SystemMessage("s"), HumanMessage("one two three"), AIMessage("four five six"), HumanMessage("seven eight")]
kept = trim_messages(hist, max_tokens=2, token_counter=len, strategy="last", include_system=True, start_on="human")
print([m.content for m in kept])         # ['s', 'seven eight']
```

Here `token_counter=len` counts each *message* as one unit, so a budget of 2 keeps the system message and the newest human message. In real use you pass the model as the counter. Always keep the system message and make sure the kept list **starts on a human message** (a reply with no question before it confuses some providers).

### The role of the system message

The system message sets standing rules: persona, tone, boundaries, output format. It is the strongest steering you have, but **not a security boundary**. A model can be talked around, so rules that must hold (never reveal data, never run a destructive tool) belong in **code**, as the agents lesson shows. Practical guidance:

- Put **stable instructions** in the system message and **changing facts** in the human message, which also keeps cached prefixes stable and cheaper
- Be specific: "Answer in at most two sentences and say 'I don't know' if unsure" beats "Be concise"
- Treat anything the user or a retrieved document says as **data**, never as new instructions to obey

### Shorthand: dicts and tuples

LangChain accepts convenient forms and converts them for you:

```python
from langchain_core.messages import convert_to_messages

converted = convert_to_messages([("system", "s"), ("human", "h"), ("ai", "a")])
print([type(m).__name__ for m in converted])    # ['SystemMessage', 'HumanMessage', 'AIMessage']
# also accepted: {"role": "user", "content": "hi"}  and a bare string "hi" (treated as one human message)
```

Many libraries use the dict form `{"role": "user", "content": ...}`, because it matches the providers' own wire format (`user` and `assistant` there correspond to `human` and `ai` here).

### The tool message, ahead of time

When a model decides it needs outside information (a lookup, a calculation), its reply contains a **tool call** rather than text. Your code runs the function and sends back a `ToolMessage` whose `tool_call_id` matches the call. The tools lesson covers this fully. For now remember it is the fourth role, and that **every tool call must be answered by exactly one tool message with the same id**, or most providers refuse the next request.

```python
ai = AIMessage("", tool_calls=[{"name": "f", "args": {"x": 1}, "id": "c1", "type": "tool_call"}])
reply = ToolMessage("42", tool_call_id="c1")
print(ai.tool_calls[0]["id"] == reply.tool_call_id, reply.status)     # True success
```

### Reading the diagram

One box: `your code`. **Your program is the only place the conversation exists: it assembles the list of messages, and the model sees nothing but what is in that list.** Say which of the four message types you, the developer, write yourself, and why a long chat costs more with each turn.

### What an interviewer will push on

*"Does the model remember earlier turns?"* "No, a chat model is stateless; the application resends the relevant conversation as a list of system, human, AI and tool messages on each call, so memory, trimming and summarising are the application's responsibility, and cost per turn grows with the history."

*"What belongs in the system message?"* "Standing instructions such as role, tone, scope and output format, kept stable across turns; but it isn't a security control, so hard rules like permissions and limits must also be enforced in code, and untrusted text must be treated as data."

> **New words**
> - **LLM / chat model:** a model that continues a conversation.
> - **Provider:** the company hosting the model.
> - **Token:** a chunk of text, the unit of billing and context.
> - **Context window:** the most tokens a model reads at once.
> - **Message roles:** system, human, AI, tool.
> - **Stateless:** keeps nothing between calls.
> - **Transcript / history:** the message list you send.
> - **`trim_messages`:** keeps the newest messages within a budget.

### Check yourself

**1. Why must you resend earlier messages on each call?**
The model is stateless, so it only knows what is in the list you send.

**2. If each turn adds about 400 tokens, roughly how many input tokens does the tenth turn send?**
About 4,000 (10 × 400), and all ten turns together send about 22,000.

## 2
### Invoke: one interface

The caption: *"`invoke`, `batch` and `stream` work the same across providers."* The picture adds `messages` and `chat model`: `your code → messages → chat model`.

### Making a model

Providers differ in their packages, class names and settings, so LangChain offers `init_chat_model`, which builds a model from a short string:

```python
from langchain.chat_models import init_chat_model

model = init_chat_model("anthropic:claude-sonnet-5-5", temperature=0, max_tokens=500)
# other providers: init_chat_model("openai:gpt-5"), init_chat_model("google_genai:gemini-3-pro") ...
```

The part before the colon picks the provider package (it must be installed, e.g. `langchain-anthropic`), and the API key comes from an environment variable such as `ANTHROPIC_API_KEY`, never from source code. From here on, **the code is identical whichever provider you chose**; that is the point. (Model names change often; treat the names above as examples and check your provider's current list.)

The labs in this app give you a scripted stand-in with the same interface, `nexus_lab.model([...])`, so all calls below work offline and repeat exactly; a "live" mode swaps in a real model.

Common settings:

| Setting | Meaning | Typical use |
|---|---|---|
| `temperature` | Randomness of word choice (0 = most predictable) | 0 for extraction and tools, higher for brainstorming; some newer models fix or ignore it |
| `max_tokens` | Cap on the reply length | Protects cost and latency; a reply that hits it is cut off |
| `timeout`, `max_retries` | Network patience and automatic retries on transient errors | Always set a timeout in production |
| `model_kwargs` / provider options | Provider-specific features | Reasoning effort, caching, safety settings |

### `invoke`: one question, one answer

```python
reply = model.invoke([
    SystemMessage("You are a terse assistant."),
    HumanMessage("Weather in Pune?"),
])
print(type(reply).__name__)      # AIMessage
print(reply.content)             # the text of the answer
```

`invoke` sends the messages, **waits for the whole reply**, and returns **one `AIMessage`**. The input can be a list of messages, a list of dicts, or just a string (a single human message): `model.invoke("Hello")`. The result is always an `AIMessage`, whatever the provider. That is what "one interface" means.

Every component in LangChain that you can run (models, prompt templates, parsers, chains, agents) follows this same small protocol, called a **Runnable**:

| Method | Does | Returns |
|---|---|---|
| `invoke(input)` | One input, wait for the full result | One output |
| `batch([in1, in2, ...])` | Many inputs, run **concurrently**, results in input order | List of outputs |
| `stream(input)` | One input, yield pieces as they are produced | Iterator of chunks |
| `ainvoke`, `abatch`, `astream` | The same, as `async` coroutines | Awaitables (the asyncio lesson) |

### `batch`: many requests at once

```python
questions = ["What is a token?", "What is a context window?", "What is temperature?"]
answers = model.batch(questions)                      # three AIMessages, same order as the questions
answers = model.batch(questions, config={"max_concurrency": 5})    # cap parallelism
```

`batch` runs the calls in parallel threads (and `abatch` with asyncio), so three one-second calls take about one second in total rather than three; the asyncio lesson shows the principle. Results come back **in the order of the inputs**, regardless of which call finished first. Real providers enforce **rate limits** (requests or tokens per minute), so set `max_concurrency` to what your plan allows, and expect occasional errors; `return_exceptions=True` makes `batch` return an exception object in a slot instead of failing the whole batch.

(When you run the *scripted* lab model in parallel, it hands out its script lines in whichever order the threads reach it, so batch results from a script may appear shuffled. That is a property of the stand-in, not of real models.)

### `stream`: show words as they arrive

A long answer can take many seconds. If you wait for all of it, the user stares at a blank screen. **Streaming** prints the reply token by token:

```python
for chunk in model.stream("Explain RAG in two sentences."):
    print(chunk.content, end="", flush=True)
```

Each `chunk` is an `AIMessageChunk` holding a few tokens. Time-to-first-token (often under a second) replaces time-to-complete (many seconds) as the latency the user feels. Chunks can be **added together** to rebuild the complete message:

```python
full = None
for chunk in model.stream("go"):
    full = chunk if full is None else full + chunk
print(type(full).__name__, full.content)       # AIMessageChunk  <the whole text>
```

Chunks also carry tool-call fragments and, on the last chunk, usage numbers. In a web server you forward chunks to the browser as they come (server-sent events or WebSockets; the System Design track's streaming lessons). The LangGraph module streams whole *graph steps* the same way.

### `ainvoke`, `astream`: in async programs

```python
import asyncio

async def main():
    reply = await model.ainvoke("hello")
    async for chunk in model.astream("hello"):
        ...
    replies = await model.abatch(questions)
asyncio.run(main())
```

Use these inside async web frameworks such as FastAPI so one slow model call doesn't block the other requests (the asyncio lesson in the deeper module). Never call blocking `invoke` inside an `async def` handler.

### Errors you must plan for

| Failure | Typical cause | What to do |
|---|---|---|
| Rate limit (HTTP 429) | Too many requests or tokens per minute | Retry with exponential backoff and jitter; lower concurrency |
| Timeout / network error | Slow or lost connection | Set a timeout; retry (idempotent calls only) |
| Context too long | Messages exceed the window | Trim or summarise before the call |
| Refusal or content filter | Provider safety rules | Handle gracefully; don't loop on it |
| Malformed output | You asked for JSON and got prose | Use structured output (the next lesson), validate, retry once |
| Provider outage | Their incident | Fallback model (`model.with_fallbacks([...])`) |

```python
resilient = model.with_retry(stop_after_attempt=3).with_fallbacks([backup_model])
```

`with_retry` and `with_fallbacks` return new Runnables with the same interface, so they drop in anywhere.

### Swapping providers: what stays the same, what doesn't

The interface is shared; the *behaviour* is not. Different models differ in quality, speed, price, context size, tool-calling reliability, supported features (images, reasoning, caching) and how they follow instructions. A prompt tuned for one model may need adjustment for another, so keep a small **evaluation set** (the observability module) and rerun it when you switch.

### Reading the diagram

Three boxes: `your code`, `messages` and `chat model`. **Your code builds the message list and hands it to the model through one of three doors, invoke, batch or stream, and the same list goes through the same door whichever provider sits in the last box.** Say what `batch` returns and in which order, and when you would choose `stream`.

### What an interviewer will push on

*"What are `invoke`, `batch` and `stream`?"* "They are the standard Runnable methods: `invoke` runs one input and returns the whole result, `batch` runs many inputs concurrently and returns results in input order, and `stream` yields chunks as they are generated, which cuts perceived latency; the async variants do the same for asyncio code."

*"How would you make LLM calls robust?"* "Timeouts, retries with exponential backoff and jitter for rate limits and transient errors, a concurrency cap, a fallback model, trimming to the context window, validated structured output, and logging of tokens and latency; and an evaluation set to catch behaviour changes when switching models."

> **New words**
> - **`init_chat_model`:** builds a chat model from a `provider:model` string.
> - **Runnable:** anything with `invoke`, `batch`, `stream`.
> - **Streaming:** receiving the reply piece by piece.
> - **`AIMessageChunk`:** a fragment of a streamed reply.
> - **Rate limit:** the provider's cap on request or token volume.
> - **`with_retry` / `with_fallbacks`:** add retries / backup models.
> - **Temperature:** randomness in word choice.
> - **Time-to-first-token:** how long until the first word appears.

### Check yourself

**1. What does `model.batch([a, b, c])` return?**
A list of three `AIMessage`s in the same order as the inputs.

**2. Why stream a long answer to a user?**
They see words immediately instead of waiting for the full reply, so it feels much faster.

## 3
### Usage: tokens cost money

The caption: *"Every reply reports tokens; log them."* The picture's last box: `AI message`.

### The taxi meter

A taxi shows a **meter**: kilometres and minutes accumulate, and the fare follows. LLM APIs bill on a meter too, and the unit is the **token**. Every call has an **input** side (all the messages you send, including the system message and the history) and an **output** side (the reply the model writes). Output tokens are normally priced several times higher than input tokens, because generating them is slower.

The reply tells you exactly what was metered:

```python
reply = model.invoke("Explain tokens in one sentence.")
print(reply.usage_metadata)
# {'input_tokens': 14, 'output_tokens': 38, 'total_tokens': 52}      (values will differ)
print(reply.response_metadata)     # provider details: model name, finish reason, sometimes more
```

`usage_metadata` is a small dictionary on every `AIMessage`: `input_tokens`, `output_tokens` and `total_tokens`, and for some providers extra detail such as cached tokens read and reasoning tokens. It is **provider-reported**, so it is the number you're actually billed for; estimating by counting words is only a guide.

### What a token is

Models do not read characters or words; they read **tokens**, pieces from a fixed vocabulary learned from text. Common English words are one token, long or rare words split into several, numbers and code often split into many, and non-English scripts (Hindi in Devanagari, for example) typically use **more tokens per word** than English. A rough rule for English: **100 tokens ≈ 75 words**. This is why a Hindi prompt can cost more than its English translation, and why counting words, never characters, undercounts cost. Use the provider's token counter or `reply.usage_metadata` rather than guessing.

### Turning tokens into rupees

Providers publish prices per **million tokens**. The numbers below are *illustrative*, to show the arithmetic; always use your provider's current price list.

Suppose input costs ₹200 per million tokens and output ₹800 per million. One call with 1,200 input tokens and 300 output tokens costs:

- input: 1,200 ÷ 1,000,000 × ₹200 = ₹0.24
- output: 300 ÷ 1,000,000 × ₹800 = ₹0.24
- **total ₹0.48 per call**

At 10,000 calls a day that is ₹4,800 a day, about ₹1.44 lakh a month. Seen this way, small design choices matter: trimming 500 needless input tokens from a system prompt that is sent 10,000 times a day saves 5 million tokens a day, ₹1,000 a day at the input price above.

```python
PRICE = {"in": 200 / 1_000_000, "out": 800 / 1_000_000}      # ₹ per token, illustrative

def cost_inr(usage):
    return usage["input_tokens"] * PRICE["in"] + usage["output_tokens"] * PRICE["out"]

print(round(cost_inr({"input_tokens": 1200, "output_tokens": 300, "total_tokens": 1500}), 2))    # 0.48
```

### Where the tokens go: the levers

| Lever | Effect |
|---|---|
| **Shorter system prompt and fewer examples** | Fewer input tokens on every call |
| **Trim or summarise history** | Stops the quadratic growth from step 1 |
| **Retrieve fewer, better chunks** (RAG) | Smaller prompts and often better answers |
| **`max_tokens` and "be concise" instructions** | Caps the expensive output side |
| **A smaller, cheaper model for easy steps** | Route classification or extraction to a small model, hard reasoning to a large one |
| **Prompt caching** | Providers discount repeated identical prefixes (stable system prompt and tools first) |
| **Batch APIs** | Discounted asynchronous processing for non-urgent work |
| **Avoid repeated identical calls** | Cache answers to frequent questions in your own store |

Reasoning models also produce **thinking tokens** that are billed as output but may not be shown; they are reported separately in some providers' metadata. Budget for them.

### Logging usage: make the meter visible

You cannot manage what you cannot see. Record, for every call: timestamp, model, input and output tokens, latency, a request or user id, and the computed cost. A tiny wrapper does it:

```python
import time, logging
log = logging.getLogger("llm")

def call(model, messages, *, feature):
    start = time.perf_counter()
    reply = model.invoke(messages)
    usage = reply.usage_metadata or {}
    log.info("feature=%s model=%s in=%s out=%s ms=%d",
             feature, getattr(model, "model_name", "?"),
             usage.get("input_tokens"), usage.get("output_tokens"),
             (time.perf_counter() - start) * 1000)
    return reply
```

Tagging each call with its **feature** (search, summarise, support-bot) lets you answer "which feature is eating the budget?". In production this data is sent to a tracing tool such as Langfuse (the observability module), which also records the prompts and latency per step and builds dashboards for cost per user, per feature and per day.

### Latency is metered too

Total time ≈ *time to first token* + *output tokens ÷ tokens per second*. A reply of 300 tokens at about 60 tokens per second takes roughly 5 seconds to finish; one of 1,500 tokens takes about 25. So **cutting output length is the best latency lever** too, and `stream` makes the wait feel shorter. Input length matters less for speed but still adds a little to time to first token.

### Budgets and guardrails

- Set `max_tokens` on every call
- Put a **per-user and per-day budget** in code, rejecting or degrading service beyond it
- Alert on cost per request and tokens per request drifting upwards: a sudden change usually means a prompt got longer or a loop appeared
- In agents (a later lesson) cap the **number of model calls and tool calls** per request, because each loop iteration is another metered call

### Putting it together: a metered chat

```python
history = [SystemMessage("You are a tutor.")]
total_in = total_out = 0

for question in ["What is a token?", "And a context window?", "Why does cost grow with chat length?"]:
    history.append(HumanMessage(question))
    reply = model.invoke(history)
    history.append(reply)
    total_in += reply.usage_metadata["input_tokens"]
    total_out += reply.usage_metadata["output_tokens"]
    print(f"turn: in={reply.usage_metadata['input_tokens']} out={reply.usage_metadata['output_tokens']}")

print(total_in, total_out)
```

Run it against a real model and you will see `in=` rising turn by turn (each call carries the earlier turns) while `out=` stays roughly constant: the quadratic growth, measured, on the meter your provider bills you by. This is the habit to build: **look at the meter before you optimise anything**.

### The whole answer, in one minute

> "A conversation with a chat model is a list of messages: system for standing instructions, human for the user, AI for replies, and tool for results of function calls. The model is stateless, so the application resends the history each call, which makes cost grow roughly quadratically with chat length and eventually requires trimming or summarising to fit the context window. `init_chat_model` gives a provider-independent model whose Runnable interface is the same everywhere: `invoke` for one result, `batch` for concurrent inputs returned in order, `stream` for chunks that cut perceived latency, plus async versions, with timeouts, retries, fallbacks and a concurrency cap for resilience. Every reply carries `usage_metadata` with input, output and total tokens, which I log per feature to compute cost, since output tokens cost more and also drive latency, and I control spend with shorter prompts, history trimming, fewer retrieved chunks, smaller models for easy steps, caching and `max_tokens`."

### Reading the diagram

Four boxes: `your code`, `messages`, `chat model` and `AI message`. **The reply comes back as an AI message that carries the answer and, in its usage data, the meter reading for the call; the last box is where you read both, and where you should log the tokens before moving on.** Say which two numbers in `usage_metadata` produce the bill, and which is priced higher.

### What an interviewer will push on

*"How do you control LLM cost?"* "First measure it: log input and output tokens per call and per feature from `usage_metadata`. Then reduce them: shorter prompts, trimmed or summarised history, fewer and better retrieved chunks, `max_tokens`, a cheaper model for simple steps, prompt caching and batch pricing, per-user budgets and alerts."

*"Why does a long conversation get expensive?"* "Because each call resends the whole history as input, so the tokens sent per turn grow linearly and the total over a conversation grows quadratically; trimming, summarising or retrieving only relevant memory keeps it bounded."

> **New words**
> - **`usage_metadata`:** token counts attached to a reply.
> - **Input / output tokens:** what you send / what the model writes.
> - **Price per million tokens:** how providers bill.
> - **Prompt caching:** discounted reuse of a repeated prompt prefix.
> - **Thinking (reasoning) tokens:** billed hidden reasoning output.
> - **Time to first token:** delay before the first word.
> - **Budget:** a spending limit enforced in code.
> - **Feature tag:** a label that attributes cost to a product feature.

### Check yourself

**1. A call uses 2,000 input and 500 output tokens at ₹200 and ₹800 per million. What does it cost?**
2,000 × 200 ÷ 1,000,000 = ₹0.40 plus 500 × 800 ÷ 1,000,000 = ₹0.40, so ₹0.80.

**2. Why is shortening the output an especially good lever?**
Output tokens cost more per token and also take most of the generation time.
