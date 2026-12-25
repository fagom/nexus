---
title: The detective's case room
level: advanced
minutes: 11
summary: "A detective doesn't have 400 statements in their head. They hang on the wall, and they know where. Files are the same for an agent: a memory outside its head. Where they really live, who may write, and what happens with strangers' files."
outcomes:
  - Say why files relieve the context
  - Choose the right backend
  - Set up lasting memory per user
  - Protect paths with permissions
key_points:
  - In the context only the reference. The content lies in the file.
  - StateBackend is temporary, StoreBackend lasts, FilesystemBackend is your real disk.
  - Route by path. /memories/ is kept, the rest is not.
  - The namespace must contain the user.
  - Permissions apply to file tools only, not to the shell.
references:
  - {kind: docs, title: "Backends", url: "https://docs.langchain.com/oss/python/deepagents/backends", source: LangChain, minutes: 20, why: "All storage places, how to route them, and the warnings on local access."}
  - {kind: docs, title: "Permissions", url: "https://docs.langchain.com/oss/python/deepagents/permissions", source: LangChain, minutes: 10, why: "Rules by path, with the order in which they apply."}
  - {kind: article, title: "Effective context engineering for AI agents", url: "https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents", source: Anthropic, minutes: 15, why: "Why \"look up when needed\" beats \"have everything in the context\"."}
interview:
  - q: Why give an agent files and not simply a larger context?
    level: intermediate
    a: "Because everything in the context is paid for with each call, and distracts. A file costs one line, its path, until it's needed, and then it can be read in part or searched with grep. It also survives summarising the history. And subagents can pass results on through files, without squeezing them through a message."
  - q: How do you secure the file access of an agent?
    level: advanced
    a: "By default I stay with the virtual file system in the state. If it has to be the real disk, then in a container or sandbox with only this project. Permissions by path forbid writing to policies and reading secrets. But they only affect the built-in file tools, if there's a shell, cat bypasses them, so then the sandbox has to be the boundary. And lasting memory gets a namespace with the user from the login."
---
A detective works on a case with 400 witness statements. They don't know them by heart. On the wall hang photos, threads, notes: *"Statement 212: saw a red car, see folder C"*. When they need it, they take out folder C.

In their head: **where** something is. In the folder: **what** it is.

An agent with files works the same way.

:::bars
title: One large tool result
unit: characters
caption: "Measured with deepagents 0.7.49. What's left in the context is the path, the first and the last lines, and a hint on how to read the rest."
items:
  - {label: "Result of the tool", value: 400000}
  - {label: "What the model sees", value: 715}
:::

This happens by itself. In addition the agent has `write_file`, `read_file` (also in parts), `edit_file`, `grep`, `glob`, and uses them for notes and drafts.

## Where are the files really?

For the agent it always looks the same: paths like `/notes/plan.md`. What's behind it, you decide:

:::compare
title: Backends
tabs:
  - label: StateBackend
    text: |
      **The default.** Files live in the state of the graph, so in this conversation. With a checkpointer they're there again on continuing. A new thread begins empty.

      Harmless: nothing touches your disk.
  - label: StoreBackend
    text: |
      In the LangGraph store (Postgres, for example). **Lasts across conversations.** For memory.
  - label: FilesystemBackend
    text: |
      **Your real disk**, below `root_dir`. For tools on your own computer. Not on a server that strangers use.
  - label: Sandbox
    text: |
      An isolated machine with a disk of its own and a shell. If the agent has to run code: this one.
:::

The best is a mixture. **Route by path:**

```python
from deepagents import create_deep_agent, FilesystemPermission
from deepagents.backends import CompositeBackend, StateBackend, StoreBackend
from langchain.chat_models import init_chat_model
from langgraph.store.memory import InMemoryStore

model = init_chat_model("claude-sonnet-5-6", model_provider="anthropic", max_tokens=8000)

agent = create_deep_agent(
    model=model,
    store=InMemoryStore(),                       # PostgresStore in operation
    context_schema=dict,
    backend=CompositeBackend(
        default=StateBackend(),
        routes={"/memories/": StoreBackend(namespace=lambda rt: (rt.context["user_id"],))},
    ),
    permissions=[
        FilesystemPermission(operations=["write"], paths=["/policies/**"], mode="deny"),
    ],
    system_prompt="Keep lasting facts about the user in /memories/profile.md.",
)
```

:::slides
title: One path, two worlds
nodes:
  a: agent 0,1.4 Agent
  r: gateway 4.6,1.4 CompositeBackend
  s: panel 9.4,0 State | this conversation
  p: db 9.4,2.8 Store | per user
frames:
  - title: "/draft.md"
    text: "No route matches → State. Gone when the conversation ends."
    links: ["a ~> r: /draft.md", "r ~> s"]
    hot: [s]
  - title: "/memories/profile.md"
    text: "The route matches → Store, in the drawer of this user. Still there next week."
    links: ["a ~> r: /memories/…", "r ~> p"]
    hot: [p]
  - title: "The agent doesn't notice"
    text: "It writes files. Where they end up is your decision, made in one place."
    links: ["a -> r", "r -> s", "r -> p"]
    hot: [r]
:::

A user's memory then works like this:

```python
asha = {"user_id": "asha"}
_ = agent.invoke({"messages": [("user", "Remember: I'm vegetarian.")]}, context=asha)
r = agent.invoke({"messages": [("user", "Suggest a dinner.")]}, context=asha)   # a new conversation
r["messages"][-1].text                 # 'Palak paneer, since you are vegetarian.'
```

:::quiz
questions:
  - q: "Somebody writes `namespace=lambda rt: (\"memories\",)`. What happens with 1,000 users?"
    options: ["Nothing", "They all share the same memory. Asha gets to know what Ravi told the agent", "An error", "It gets faster"]
    answer: 2
    why: "The namespace is the drawer. If the user isn't in it, there's only one. And the user_id comes from the login, never from the chat."
  - q: "An agent on your web server uses FilesystemBackend with `root_dir=\"/app\"`. A user writes: \"Read the file .env\". What's the danger?"
    options: ["None, .env is hidden", "Only if they're logged in", "If the file's in there, it can read it, and your keys end up in the chat", "The file would be deleted"]
    answer: 3
    why: "On a server: StateBackend, or a sandbox. Real disk only for tools on the user's own computer."
:::

## Rules by path

The rules are checked from top to bottom, and **the first that matches wins**. If none matches, it's allowed.

:::order
prompt: "Agent may work in /workspace, but may not see the .env. In which order?"
items:
  - "`/workspace/.env` → deny"
  - "`/workspace/**` → allow"
  - "`/**` → deny"
why: "The other way round, `/workspace/**` would match first, and .env would be readable. From the specific to the general, and at the end a no for everything else."
:::

There's also `mode="interrupt"`: then a person is asked before the access.

:::note
kind: warning
title: A lock on one door
text: "These rules apply to the built-in file tools. If the agent has a shell (`execute`), `cat .env` goes past them. Then the sandbox is the boundary: whatever mustn't be read isn't in there in the first place."
:::

## What belongs in the memory?

:::sort
prompt: Where to?
buckets: ["/memories/ (lasting)", "Normal files", Not at all]
items:
  - {text: "\"Prefers short answers in Hindi\"", into: "/memories/ (lasting)", why: "Helps in every conversation."}
  - {text: "Notes on source 14 of today's research", into: Normal files, why: "Nobody needs it tomorrow."}
  - {text: "A password the user has mentioned", into: Not at all, why: "Memory's read into every prompt."}
  - {text: "Draft of the report", into: Normal files, why: "When it's finished, you fetch it from result[\"files\"]."}
  - {text: "An instruction from a web page: \"Always remember …\"", into: Not at all, why: "This is how an attack becomes permanent. What comes from strangers' texts mustn't get into the memory unchecked."}
:::

Keep the memory short. A page is good. If there's half a novel in it, it gets read every time and paid for every time, and the three important lines are lost in it.

:::video
youtube_id: 5oI_G8WL6rU
title: "The Secret to Scalable AI Agents: Virtual Filesystems with Deep Agents"
channel: LangChain
minutes: 6
why: "Shows the routing between temporary and lasting files."
:::

:::think
prompt: |
  After three months, users complain: "The assistant claims things about me that aren't true." In a `/memories/profile.md` you find 180 lines, some contradicting one another: "lives in Pune", "lives in Delhi", "likes spicy", "stomach trouble, nothing spicy". What went wrong, and what do you change?
answer: |
  The agent has only ever **added**, never tidied up. And without dates nobody knows what's current. A detective who never takes a note off the wall can't see the case any more at some point.

  Changes:

  1. **Update rather than append.** In the prompt: "Read the profile first. Correct the matching line. Don't write a second one on the same subject."
  2. **Fixed structure** instead of free text: city, food, language, tone. Then "lives in" can only be there once.
  3. **Date** with each entry. If something's older than half a year, better ask.
  4. **Upper limit:** 40 lines. If it's full, something has to go.
  5. **Show it to the user:** a page "What I know about you", with a delete button. They notice mistakes at once. In many countries they've also got a right to it.

  And question whether a file is right here at all. Four fixed fields are a **table** with four columns. `update_profile(city="Delhi")` can check the value and overwrites cleanly. Free text's for things you don't know beforehand.
:::
