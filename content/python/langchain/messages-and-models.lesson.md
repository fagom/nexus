---
title: The model has no memory
level: intermediate
minutes: 10
summary: "You call the bank, and every time a different employee answers. So you read out the whole history each time. That's how every chat with a language model works, and this is why long chats get expensive."
outcomes:
  - Name the message types and their purpose
  - Hold a conversation by sending the history along
  - Read token usage and estimate costs
  - Say what LangChain does here and what it doesn't
key_points:
  - A call to a model is stateless. Whatever isn't sent, it doesn't know.
  - System, human, AI, tool. Four kinds of message.
  - The history is sent again on every turn, and paid for again.
  - Every answer says how many tokens it used. Record it from the first day.
references:
  - {kind: docs, title: "Messages", url: "https://docs.langchain.com/oss/python/langchain/messages", source: LangChain, minutes: 12, why: "All message types with their fields."}
  - {kind: docs, title: "Models", url: "https://docs.langchain.com/oss/python/langchain/models", source: LangChain, minutes: 15, why: "How to create models from different providers, with invoke, stream and batch."}
  - {kind: docs, title: "Prompt caching", url: "https://platform.claude.com/docs/en/build-with-claude/prompt-caching", source: Anthropic, minutes: 12, why: "How the part that stays the same gets cheaper. Important as soon as conversations get longer."}
interview:
  - q: How does a chatbot remember what I said earlier?
    level: beginner
    a: "The model itself doesn't. The application stores the messages and sends them all again with every call. So the application decides what the model remembers. With long conversations I have to shorten, for example summarise the old part or keep only the last turns, because the context is limited, and because every token is paid for on every turn."
  - q: Why use LangChain for this and not the provider's SDK?
    level: intermediate
    a: "For a single call to one provider, the SDK is simpler, and has new features first. LangChain is worthwhile if I want to swap providers, if I use its agents, middleware and LangGraph, or tracing that understands them. The price is another layer that can lag behind the API. So I check what's really sent, when something behaves strangely."
---
You call your bank's hotline. Each time **a different employee** answers, friendly, clever, without any idea of who you are. So you start again each time: "My name's Asha, yesterday I reported my card as lost, your colleague said …"

This is precisely how a language model works. Every call starts from zero.

```python
from langchain.chat_models import init_chat_model

model = init_chat_model("claude-sonnet-5-6", model_provider="anthropic", max_tokens=2000)

model.invoke("My name is Asha.").text       # 'Nice to meet you, Asha!'
model.invoke("What's my name?").text        # "I don't know your name."
```

## So send everything along

```python
from langchain.messages import SystemMessage, HumanMessage

history = [
    SystemMessage("You are a friendly bank assistant. Answer in one sentence."),
    HumanMessage("My name is Asha."),
]
history.append(model.invoke(history))                   # append the answer too!
history.append(HumanMessage("What's my name?"))
model.invoke(history).text                              # 'Your name is Asha.'
```

:::slides
title: What's sent each time
frames:
  - title: "Turn 1"
    text: "Two messages go out, one comes back."
    viz:
      - {type: lines, title: "sent", values: [system, "human: I'm Asha"], tones: {0: violet, 1: blue}}
  - title: "Turn 2"
    text: "**Everything again**, plus the answer, plus the new question."
    viz:
      - {type: lines, title: "sent", values: [system, "human: I'm Asha", "ai: Hello!", "human: my name?"], tones: {0: violet, 1: dim, 2: dim, 3: blue}}
  - title: "Turn 20"
    text: "40 messages for one short question. The model reads (and you pay for) the entire history."
    viz:
      - {type: lines, title: "sent", values: [system, "…", "38 old ones", "…", "human: thanks"], tones: {0: violet, 1: dim, 2: dim, 3: dim, 4: blue}}
:::

:::cards
title: Four kinds of message
items:
  - {front: "SystemMessage", back: "The instructions from you, the developer. Role, rules, style. Comes first."}
  - {front: "HumanMessage", back: "What the user says."}
  - {front: "AIMessage", back: "The model's answer. Contains text, or the wish to call a tool, and the token usage."}
  - {front: "ToolMessage", back: "The result of a tool, for the model to read. Two lessons further on."}
:::

:::quiz
questions:
  - q: "A user complains the bot has forgotten what was said at the start. The conversation has 200 messages, your code sends the last 20. What's the cause?"
    options: ["The model is too small", "Your code: whatever isn't among the 20 doesn't exist for the model", "A provider error", "The temperature"]
    answer: 2
    why: "Memory's the application's job. Summarise the old part, for instance, and put it in front of the last 20."
  - q: "The system message is 3,000 tokens long. The conversation has 10 turns. How many tokens do you send for it alone?"
    options: ["3,000", "300", "None, it's saved", "30,000"]
    answer: 4
    why: "Ten times in full. That's what **prompt caching** is for: the provider remembers the unchanged beginning, and reading it again costs only a fraction."
:::

## The taxi meter

Every answer brings the reading along:

```python
answer = model.invoke("Hi")
answer.usage_metadata          # {'input_tokens': …, 'output_tokens': …, 'total_tokens': …}
```

A token is a piece of a word. The provider bills input and output separately, and output usually costs several times as much.

:::bars
title: Input tokens per turn, with 200 new tokens each time (an example)
unit: tokens
caption: "Each turn sends all earlier ones. Over 20 turns, that adds up to 42,000 tokens, not 4,000."
items:
  - {label: "Turn 1", value: 200}
  - {label: "Turn 5", value: 1000}
  - {label: "Turn 10", value: 2000}
  - {label: "Turn 20", value: 4000}
:::

Record these numbers per user and per feature **from the first day**. If you begin only with the first high bill, you can't explain it.

## Three ways to call

:::compare
title: invoke, stream, batch
tabs:
  - label: invoke
    text: |
      Wait until everything's finished. For jobs in the background.
  - label: stream
    text: |
      ```python
      for piece in model.stream("Tell me about chai"):
          print(piece.text, end="")
      ```
      It arrives in pieces. Whoever sits in front of it sees the first word after half a second rather than after ten.
  - label: batch
    text: |
      ```python
      model.batch(["Hi", "Hello"], config={"max_concurrency": 5})
      ```
      Several at the same time, limited. For evaluating a hundred records.
:::

For web servers there's all of it with an `a` in front: `await model.ainvoke(…)`.

:::note
kind: warning
title: Settings differ between models
text: "In many tutorials there's `temperature=0`. The current Claude models (from Opus 4.7 on, for example Sonnet 5.6) **reject** changed values for `temperature` with an error. Instead, `effort` controls how thoroughly they work. `init_chat_model` makes swapping easy, but it doesn't make models the same: test again after each swap."
:::

:::sort
prompt: Who does it?
buckets: [The model, Your application]
items:
  - {text: "Formulating an answer", into: The model, why: "That's what it's for."}
  - {text: "Storing the conversation", into: Your application, why: "In a database, per conversation."}
  - {text: "Knowing what today's date is", into: Your application, why: "The model doesn't know. Write it into the message."}
  - {text: "Shortening a history that's too long", into: Your application, why: "With a rule, or with a model call of its own."}
  - {text: "Retrying after a network error", into: Your application, why: "LangChain does it for you a few times (`max_retries`)."}
:::

:::order
prompt: "One turn in a chat app"
items:
  - "Load the conversation from the database"
  - "Append the new question"
  - "Send everything, stream the answer to the user"
  - "Store question and answer"
  - "Record token usage"
why: "If you save the answer only at the very end and the connection breaks off, the user has seen half an answer that isn't in the history. So store the question right away."
:::

:::video
youtube_id: J7j5tCB_y4w
title: "LangChain Full Crash Course - AI Agents in Python"
channel: NeuralNine
minutes: 53
why: "From the first call to an agent, everything typed live. The first quarter is enough for this lesson."
:::

:::think
prompt: |
  A customer chat has 30 turns on average. The history is getting expensive. A colleague suggests: "We only send the last three turns." What gets lost, and what would you suggest?
answer: |
  In turn 2 the customer said: "Order 4711, I'm allergic to nuts." In turn 20, that no longer exists for the model. The bot asks again, or worse, recommends a nut cake.

  Better, in this order:

  1. **Prompt caching** first. The history only grows at the end, so the beginning is always the same and gets much cheaper. You lose **nothing**. The prerequisite: don't change anything at the front (no current time in the system message!).
  2. **Pull out facts.** Order number, allergy, name don't belong only in the conversation but in structured fields that go along every time.
  3. **Summarise the old part**, once a limit is reached, and keep the last ten turns word for word. LangChain has the `SummarizationMiddleware` for that.
  4. And measure: is it the history that costs, or a 6,000-token product list in the system message?

  Remember the order: **first make it cheaper, then make it shorter.** Shortening always costs quality, caching doesn't.
:::
