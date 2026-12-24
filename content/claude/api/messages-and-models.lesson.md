---
title: Your first API call, and the ones after it
level: intermediate
minutes: 13
summary: One endpoint does it all. Understand the request, the reply and the reason it stopped, and you understand most of the Claude API.
outcomes:
  - Read a Messages request and its response with confidence
  - Handle every reason a reply can stop
  - Build a conversation on an API that remembers nothing
key_points:
  - Almost everything goes through one endpoint, Messages. You send the full conversation each time.
  - A reply is a list of blocks, and not a string. Check the type of each block.
  - Look at stop_reason before you use the content.
  - Append to the history and never rewrite it. That keeps caching and thinking intact.
references:
  - {kind: docs, title: Get started with Claude, url: "https://platform.claude.com/docs/en/get-started", source: Claude docs, why: "Set up a key and make the first call in your language."}
  - {kind: docs, title: Working with the Messages API, url: "https://platform.claude.com/docs/en/build-with-claude/working-with-messages", source: Claude docs, why: "Common request patterns with full examples."}
  - {kind: docs, title: Handling stop reasons, url: "https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons", source: Claude docs, why: "What each value means and what to do about it."}
  - {kind: docs, title: Models overview, url: "https://platform.claude.com/docs/en/about-claude/models/overview", source: Claude docs, why: "Current model names, prices and limits."}
interview:
  - q: The Messages API is stateless. What does that mean for the design of a chat product?
    level: intermediate
    a: Your service owns the conversation. You store the messages, send the full list on each turn, and decide what to keep as it grows. The benefits are that any server can handle any request and that you can inspect everything the model saw. The price is that input grows with each turn, and caching deals with most of that.
  - q: What do you do about a rate limit error?
    level: intermediate
    a: The SDK already retries a few times with growing pauses. Beyond that, slow down on purpose. Queue the work, limit how many requests run at once, and move anything that can wait to the Batch API. Retrying at once in a loop makes it worse.
---
The Claude API is smaller than most people expect. There is one main endpoint, called **Messages**. Tools, images, structured output and agents are all options on that one request. So it pays to understand the plain version really well.

## A request and its reply

```python
import anthropic

client = anthropic.Anthropic()   # finds your credentials by itself

response = client.messages.create(
    model="claude-opus-5-6",
    max_tokens=16000,
    system="You answer questions about our refund policy. Be brief.",
    messages=[
        {"role": "user", "content": "Can I return a gift without a receipt?"}
    ],
)

for block in response.content:
    if block.type == "text":
        print(block.text)
```

| Part | What it means |
|---|---|
| `model` | Which model, by its exact name |
| `max_tokens` | A hard limit on the reply, including the model's thinking. It doesn't make the model write more or less |
| `system` | Your standing instructions, separate from what users write |
| `messages` | The conversation so far, with the roles `user` and `assistant` |

The reply's `content` is a **list of blocks**. There may be a thinking block first, then text, then a request to use a tool. That is why the code checks the type. Taking `content[0].text` works in a demo and fails later.

:::note
kind: warning
title: Keep the key on your server
text: Never put an API key in a web page or a mobile app. Anyone can read it there. Your app talks to your server, and your server talks to Claude.
:::

## Why did it stop?

Every reply has a `stop_reason`. New developers tend to skip it, and most strange production bugs hide behind it.

:::compare
title: What each stop reason asks of you
tabs:
  - label: end_turn
    text: "The model finished. Use the reply."
  - label: max_tokens
    text: "The reply hit your limit and was **cut off**. It may end in the middle of a sentence or a JSON object. Raise the limit, or ask for less."
  - label: tool_use
    text: "The model wants you to run a tool. Run it, send the result back, and continue. That is the [next lesson](/learn/claude/api/tool-use)."
  - label: pause_turn
    text: "A long job on Anthropic's side, such as web search, took a break. Send the reply back unchanged, and it carries on."
  - label: refusal
    text: "The model or a safety check declined. This arrives as a **successful** response, so your error handling won't notice it. Show a sensible message, or set up a fallback model."
  - label: schema_enforcement_failed
    text: "You asked for a fixed format and the output never fitted. Throw the reply away. Trying again can work."
:::

:::quiz
q: Your summariser sometimes returns text that ends mid-sentence. No error is logged. What is the likely cause?
options:
  - The network dropped the connection
  - "The stop reason was max_tokens and the code never looked"
  - The model forgot how to end a sentence
  - The API key has expired
answer: 2
why: A cut-off reply is still a successful response. Only stop_reason tells you it isn't complete.
:::

## A conversation on an API with no memory

Each request stands alone. To hold a conversation, **you** keep the list of messages and send all of it every time.

:::slides
title: The second question
nodes:
  u: user 0,1 User
  s: server 3,1 Your server | keeps the history
  db: db 3,3 Messages table
  c: llm 6.4,1 Claude
frames:
  - title: The first question
    text: Your server stores the message and sends a list with one entry.
    links: ["u ~> s: Where is my order?", "s ~> c: 1 message"]
  - title: The first answer
    text: You store the whole reply, with all its blocks, and show the text to the user.
    links: ["c ~> s: reply", "s -> db: save both"]
  - title: “And when does it arrive?”
    text: Alone, that question makes no sense. So your server loads the history and sends all three messages.
    links: ["u ~> s: And when?", "db -> s: history", "s ~> c: 3 messages"]
  - title: It looks like memory
    text: Claude answers as if it remembered. In truth, it has just read the whole conversation again.
    links: ["c ~> s: Tomorrow", "s ~> u: Tomorrow"]
:::

Two habits prevent trouble later:

- **Store the reply as it came**, with every block, and send it back unchanged. Current models tie their thinking blocks to the exact conversation, and an edited history can be rejected.
- **Only append.** Changing an early message also throws away the cache for everything after it.

If your app needs to give a new instruction halfway, add a message with the role `system` at the end. Don't rewrite the first one.

## Which model name?

| Name in the API | Use |
|---|---|
| `claude-opus-5-6` | A good default for anything complex |
| `claude-sonnet-5-6` | Half the price, for well-defined work |
| `claude-haiku-5-5` | High volume and simple tasks |
| `claude-fable-5-2` | The hardest problems |

Keep the name in your configuration and not spread through the code. New versions arrive every few months, and you will want to try one on a copy of your traffic without a code change.

A practical point for companies: the newest Opus and Fable models require that Anthropic keeps data for 30 days. If your contract says "zero data retention", check which models you can use before you design around one.

## Streaming, retries and batches

Three small choices make the difference between a demo and a service.

**Stream long answers.** The reply arrives piece by piece, so people see progress, and long requests don't time out:

```python
with client.messages.stream(
    model="claude-opus-5-6",
    max_tokens=32000,
    messages=messages,
) as stream:
    for text in stream.text_stream:
        print(text, end="", flush=True)
    final = stream.get_final_message()   # the complete reply, with usage
```

**Let the SDK retry.** It repeats requests that failed for a passing reason, such as a rate limit or a server error, with growing pauses. Don't build another retry loop around it.

**Batch what can wait.** The Batch API takes thousands of requests at once and returns the results within 24 hours, often much sooner, at **half the price**.

:::sort
prompt: Which way of calling fits?
buckets: [Stream, Simple request, Batch]
items:
  - {text: "A chat answer someone is waiting for", into: Stream, why: "Seeing words appear feels much faster than an empty screen."}
  - {text: "Classify one incoming email", into: Simple request, why: "A short reply that only your code reads."}
  - {text: "Describe 80,000 products for a new catalogue", into: Batch, why: "Nobody is waiting, and half price adds up."}
  - {text: "Write a long report", into: Stream, why: "Long output can take minutes. Streaming avoids a timeout."}
:::

:::think
prompt: |
  Your support chat costs more every week, although the number of users stays the same. Conversations have become longer. Why does that raise the cost so quickly?
answer: |
  Each turn sends the **whole history** again. Turn 1 sends one message, turn 20 sends all twenty. So the input adds up roughly with the *square* of the number of turns: twice as many turns means about four times the input. Prompt caching cuts most of that cost, since the repeated part is billed at a small fraction. After that, summarise or trim very long chats, and look at whether a long chat is a sign that people aren't getting their answer.
:::

Next, we let the model do something instead of only talking about it.
