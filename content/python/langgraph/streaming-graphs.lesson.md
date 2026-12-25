---
title: The thali comes bit by bit
level: advanced
minutes: 10
summary: "In a busy restaurant you don't wait for the whole thali. First the papad, then the dal. Nobody minds waiting if something's happening. How to stream words, steps and progress from a graph, up to the browser."
outcomes:
  - Choose the right stream mode
  - Send progress from inside a node
  - Bring the stream safely to the browser
  - Handle disconnections and errors in the middle
key_points:
  - messages for words, updates for steps, custom for your own messages.
  - "With version='v2' every part looks the same: type, ns, data."
  - Show what's happening, not only that something is happening.
  - Whatever has been shown can't be taken back. So check before showing.
  - A disconnected browser shouldn't cost any work.
references:
  - {kind: docs, title: "Streaming", url: "https://docs.langchain.com/oss/python/langgraph/streaming", source: LangChain, minutes: 20, why: "All modes with examples, including streaming from subgraphs."}
  - {kind: article, title: "Building effective agents", url: "https://www.anthropic.com/engineering/building-effective-agents", source: Anthropic, minutes: 20, why: "On why an agent should make its steps visible."}
  - {kind: docs, title: "Persistence", url: "https://docs.langchain.com/oss/python/langgraph/persistence", source: LangChain, minutes: 20, why: "Saved state is what makes reconnecting possible."}
interview:
  - q: How do you stream an agent to a browser?
    level: intermediate
    a: "On the server graph.astream with the modes messages, updates and custom, and I send every part as a server-sent event with a type of my own. I don't pass on LangGraph's internal format but translate into a small, stable one. The proxy mustn't buffer. On the client I handle the types, append text, show steps. And there's a final event, so that the browser can tell finished from broken off."
  - q: The user closes the tab in the middle. What should happen?
    level: advanced
    a: "That depends on the task. With a chat answer I stop, to save costs. With long work it should carry on, so it doesn't run in the request but in a background worker, saves its events, and the browser reads from there. On returning it sends the last event ID and gets the rest. The mistake is to tie the lifetime of the work to that of the connection."
---
A busy restaurant, a thali with ten small bowls. The waiter could wait until everything's ready: 15 minutes of an empty table. Or: papad at once, then rice, then dal. The food isn't finished any **sooner**. But nobody gets restless.

An agent often needs 30 seconds. 30 seconds of a spinning wheel, and people reload the page.

## What can you watch?

```python
from typing import TypedDict
from langchain.chat_models import init_chat_model
from langgraph.config import get_stream_writer
from langgraph.graph import StateGraph, START, END

model = init_chat_model("claude-sonnet-5-6", model_provider="anthropic", max_tokens=2000)

class Job(TypedDict):
    question: str
    found: list[str]
    reply: str

def search(s: Job) -> dict:
    tell = get_stream_writer()
    for i, src in enumerate(["policy.md", "faq.md"], 1):
        tell({"step": f"reading {src}", "done": i, "of": 2})
    return {"found": ["five working days"]}

def answer(s: Job) -> dict:
    return {"reply": model.invoke(f"How long do refunds take? Source: {s['found']}").text}

g = StateGraph(Job)
g.add_node(search)
g.add_node(answer)
g.add_edge(START, "search")
g.add_edge("search", "answer")
g.add_edge("answer", END)
graph = g.compile()

for part in graph.stream({"question": "refunds?"}, version="v2",
                         stream_mode=["updates", "messages", "custom"]):
    if part["type"] == "custom":
        print("…", part["data"]["step"])
    elif part["type"] == "messages":
        print(part["data"][0].text, end="|")
    elif part["type"] == "updates":
        print("\n✓", list(part["data"])[0])
```

The output:

```text
… reading policy.md
… reading faq.md

✓ search
Within |five |working |days |[refunds.md].|
✓ answer
```

:::compare
title: The modes
tabs:
  - label: messages
    text: |
      The model's **words**, piece by piece, from any node. With metadata about which node they come from. For the running text.
  - label: updates
    text: |
      After each node: **what it returned**. For "✓ searched, ✓ checked".
  - label: custom
    text: |
      **Your own messages** from inside a node, with `get_stream_writer()`. For "page 14 of 80".
  - label: values
    text: |
      The entire state after each step. Practical for debugging, too much for a browser.
:::

:::note
kind: tip
title: "Take version=\"v2\""
text: "Without it, the format depends on the settings: sometimes a dict, sometimes a pair, sometimes a triple. With `version=\"v2\"` every part is `{\"type\", \"ns\", \"data\"}`. `ns` says which subgraph it comes from. (Older examples on the net use the old form.)"
:::

## Up to the browser

:::slides
title: The way of a word
nodes:
  m: llm 0,1.4 Model
  g: agent 3.8,1.4 Graph
  s: server 7.6,1.4 Your server
  p: gateway 11.2,1.4 Proxy
  b: client 14.8,1.4 Browser
frames:
  - title: "It flows"
    text: "`astream` on the server, each part as a server-sent event: `data: {\"kind\": \"text\", …}`."
    links: ["m ~> g", "g ~> s", "s ~> p", "p ~> b"]
    hot: [b]
  - title: "The proxy collects"
    text: "\"Locally it works, on the server everything comes at once.\" Nearly always nginx or a CDN that buffers. `X-Accel-Buffering: no` for nginx."
    links: ["m -> g", "g -> s", "s ~> p"]
    hot: [p]
  - title: "Translate, don't pass through"
    text: "Send your own, small format: `text`, `step`, `done`, `error`. Internal data (prompts, tool arguments) doesn't belong in the browser."
    links: ["m -> g", "g -> s", "s ~> p: 4 types", "p ~> b"]
    hot: [s]
:::

:::quiz
questions:
  - q: "In the browser the text stops in mid-sentence. Finished or broken off?"
    options: ["Can't be told, unless you send an event `done` at the end. If it's missing, it broke off", "Finished", "Broken off", "The browser knows"]
    answer: 1
    why: "The status 200 was sent long ago when the error came. So an error also has to be an event: `{\"kind\": \"error\"}`."
  - q: "You stream answers and check afterwards whether they contain something forbidden. What's the problem?"
    options: ["It's slow", "None", "It costs twice", "The user has already read it. It can't be taken back"]
    answer: 4
    why: "Check section by section, before it's displayed (a buffer of a sentence or two), or don't stream in delicate cases."
:::

## What does a person want to see?

:::sort
prompt: Show it?
buckets: [Show, Leave out]
items:
  - {text: "\"Searching your last 12 invoices\"", into: Show, why: "Understandable, and says what is happening."}
  - {text: "`node: retrieve_docs_v2 finished`", into: Leave out, why: "Your internals."}
  - {text: "\"47 of 200 pages\"", into: Show, why: "A real progress display is the best thing against impatience."}
  - {text: "The complete JSON of a tool", into: Leave out, why: "Or fold it up for those who are interested. Beware of private data."}
  - {text: "The answer, word by word", into: Show, why: "People can begin to read."}
:::

Interestingly, visible steps also make mistakes visible: whoever reads "searching for invoices of **2025**" calls out at once "no, 2026!" and stops it. This saves both sides half a minute.

:::order
prompt: "Introduce streaming, the biggest gain first"
items:
  - "Immediately show that the question has arrived"
  - "Steps in plain words (updates, custom)"
  - "The answer word by word (messages)"
  - "A stop button that really stops"
  - "Reconnecting after a break"
why: "With an agent that searches for 20 seconds first, word-by-word streaming alone helps little: the first word comes only at the end. The steps matter more."
:::

:::video
youtube_id: hrEWqm8JA-w
title: "The Future of Agent UIs: Streaming Subagents in Real Time"
channel: LangChain
minutes: 8
why: "What it looks like when several agents work at once and each one is visible."
:::

:::think
prompt: |
  An analysis takes four minutes. Many users are on mobile phones, switch to WhatsApp in between, and the connection breaks. When they come back: a blank page, and the analysis begins again (and costs again). How do you rebuild it?
answer: |
  The mistake: the work is hanging on the HTTP connection. If it dies, the work dies.

  Separate the two:

  1. `POST /analyses` creates a job, returns **an ID** at once, done. A **worker** does the work.
  2. The worker writes every event down with a sequence number (Redis stream or a table): 1 "reading page 1", 2 "reading page 2" …
  3. `GET /analyses/{id}/events` sends the events as a stream. The browser remembers the last number, and on reconnecting asks "from 48 on, please". (Server-sent events have `Last-Event-ID` for exactly that.)
  4. The checkpointer saves the graph's state, so that even a crashed worker carries on.

  Now the user can put the phone away. When they come back, 60 events rush past and they're up to date. And while you're at it: "We'll notify you when it's finished."

  Two further advantages: the same page can be open on two devices, and in the event of an error you've got the entire sequence written down.

  For a chat answer of 5 seconds, all of this would be too much. As a rule of thumb: from about 30 seconds, or as soon as a repetition costs noticeable money.
:::
