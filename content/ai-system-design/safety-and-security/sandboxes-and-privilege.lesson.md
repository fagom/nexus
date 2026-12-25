---
title: Sandboxes and least privilege
level: advanced
minutes: 12
summary: An agent that runs code needs a room with thick walls. Which walls exist, and how to hand out keys without giving them away.
outcomes:
  - Compare the common ways of isolating code
  - Limit files, network and resources sensibly
  - Give an agent access without showing it the secret
key_points:
  - Treat code written by a model like code from a stranger.
  - Block both files and network. One without the other leaves a hole.
  - An agent acts for a user, so it gets at most that user's rights.
  - Keep secrets outside the sandbox. A proxy adds them on the way.
references:
  - {kind: article, title: Making Claude Code safer with sandboxing, url: "https://www.anthropic.com/engineering/claude-code-sandboxing", source: Anthropic Engineering, minutes: 9, why: "Explains why both files and network must be limited, and how it reduced the number of questions."}
  - {kind: video, title: "Sandboxes Aren't Optional: 4 Ways to Isolate Coding Agents", url: "https://www.youtube.com/watch?v=iH_wV8BbS24", source: AI Engineer, minutes: 14, why: "The options side by side, with their weaknesses. October 2026."}
  - {kind: docs, title: "What is gVisor?", url: "https://gvisor.dev/docs/", source: gVisor, minutes: 10, why: "Shows well what a container does not protect against, and how a second wall helps."}
interview:
  - q: Is a Docker container enough to run code written by a model?
    level: advanced
    a: For my own agent on my own data, often yes, if it runs without root, without extra privileges and with a closed network. For code from many customers on shared machines I'd want more, because all containers share one kernel, and a flaw in it is enough to break out. Then I use small virtual machines such as Firecracker, or gVisor in between. In every case the network matters as much as the wall. A perfectly isolated machine with free internet access can still give away everything it was given.
  - q: How does an agent get access to a customer's GitHub without the token being stolen?
    level: advanced
    a: The token never enters the sandbox. The agent sends its request to a proxy outside it. That proxy knows which run this is, checks whether the action is allowed, for example only this repository and no deletion, and adds the token itself. The token is also short-lived and limited to what the run needs. If the agent is deceived, it can misuse the allowed actions during this run, but it can't take the key away with it.
deeper: [agents/sandboxing]
---
Your agent should evaluate a table. It writes a small program and runs it. Very practical, until you ask: **where** does it run?

If the answer is "on our server", then this program can read everything on your server. Perhaps the agent makes a mistake and deletes the wrong folder. Perhaps there's a sentence in the table that puts it up to something. You remember the last lesson.

So it needs a room of its own, where it can break anything without anything being broken.

## A stranger's code

Treat code that a model has written like code that someone sent you by email. Not because models are malicious, but because you **haven't read it**, and because foreign text may have influenced it.

A **sandbox** is a closed environment for such code. It answers three questions:

- What may it **see and change**? (files)
- Whom may it **talk to**? (network)
- How much may it **use**? (time, memory, processors)

:::slides
title: Why both walls are needed
nodes:
  k: db 0,0 Secret keys
  f: blob 0,3.4 Project folder
  s: agent 5,1.7 Agent in the sandbox
  n: gateway 10,0 Internet
  p: gateway 10,3.4 Allowed addresses
frames:
  - title: No walls
    text: A deceived agent reads the keys from the home folder and sends them away. Two steps, half a second.
    links: ["k ~> s: read", "s ~> n: send"]
  - title: Only the files are limited
    text: It can't see the keys. But it can send away everything in the project folder, and there may be a password in there too.
    links: ["f ~> s: read", "s ~> n: send"]
  - title: Only the network is limited
    text: It can't send anything. But it can read the keys, write them into a file, and hide them in the project. Then they leave the house with the next publication.
    links: ["k ~> s: read", "s ~> f: hidden"]
  - title: Both
    text: It sees only the project and reaches only the addresses that it needs. Now a deceived agent can do very little.
    links: ["f <-> s", "s ~> p: packages, API"]
:::

When Anthropic put such walls around its coding agent, there was a pleasant side effect. The agent had to ask for permission **84% less often**, because within the walls nothing bad can happen. Good isolation gives an agent *more* freedom and not less.

## How thick must the wall be?

:::compare
title: From thin to thick
tabs:
  - label: Rules of the system
    text: |
      The operating system limits a process: only these folders, only this network.

      **Starts** at once. **Good for** an agent on your own computer.
  - label: Container
    text: |
      A separate environment with its own files. All containers share the **kernel** of the machine.

      **Starts** in under a second. **Good for** your own tasks. A flaw in the kernel can break through the wall.
  - label: Kernel in between
    text: |
      Tools such as gVisor put a protective layer between the program and the real kernel.

      **A little slower** with many files. **Good for** foreign code on shared machines.
  - label: Small virtual machine
    text: |
      Each run gets its own kernel, for example with Firecracker.

      **Starts** in a fraction of a second. **The usual choice** if code from many customers runs side by side.
:::

Whichever you take, the sandbox is **thrown away after use**. A fresh one for each task, and never shared between two customers. What's left over from the last one, whether files or a hidden program, mustn't be there for the next.

Think of the simple limits too. An endless loop costs money, so set a maximum for time, memory and disk space.

:::quiz
questions:
  - q: "Your sandbox has perfect isolation from the server, but free internet access. What's still possible?"
    options: ["Nothing, it's isolated", "Sending away everything that you gave the agent for its work", "Reading files on the server", "Changing other customers' data"]
    answer: 2
    why: "The most common hole. The wall protects your server and not the data inside."
  - q: "Why does good isolation lead to fewer questions to the user?"
    options: ["The agent is quicker", "Users can't see them", "Questions are switched off for security", "What can do no harm doesn't have to be approved"]
    answer: 4
    why: "The remaining questions concern real decisions, and those are then read properly."
:::

## The smallest possible key

Walls limit code. **Rights** limit tools. The principle is old and simple: give everyone only as much as they need for the task. For agents that means:

- **At most the rights of the user** for whom it's working. Not one powerful account for everyone. Otherwise a clerk can ask the agent to do things they aren't allowed to do themselves.
- **Read before write.** Many agents never need to change anything.
- **Narrow tools.** `cancel_order(number)` and not `run_sql(text)`.
- **Short validity.** A key for this one run, for one hour.

:::sort
prompt: Which access is appropriate for an agent that answers customer questions about orders?
buckets: [Appropriate, Too much]
items:
  - {text: "Read the orders of the customer who is asking", into: Appropriate, why: "Exactly what it needs."}
  - {text: "Read all orders and choose by itself", into: Too much, why: "One clever question, and it reveals someone else's."}
  - {text: "Create a note in the ticket", into: Appropriate, why: "Small effect, easy to undo."}
  - {text: "The administrator password of the shop, “to keep it simple”", into: Too much, why: "Simple for an attacker as well."}
:::

### Secrets stay outside

Often an agent has to use a service that needs a key. The obvious way is to put it in an environment variable in the sandbox. Then the agent can read it, and so can anyone who deceives the agent.

It's better if it never sees the key. It sends its request **without** one to a small proxy outside. The proxy checks whether the action is allowed, adds the key and forwards it. You can *use* it like this, and never *take it away*.

:::diagram
title: Used, but never seen
caption: The key is only in the proxy. There you can also check, limit and record what the agent is allowed to do.
nodes:
  a: agent 0,1.5 Agent | in the sandbox
  p: guardrail 5,1.5 Proxy | checks and adds the key
  k: lock 5,4 Key store
  s: service 10,1.5 Outside service
links: ["a -> p: without a key", "k -> p", "p -> s: with a key"]
:::

:::order
prompt: You're making an agent that runs code safe. What comes first?
items:
  - Put it in a sandbox that's thrown away afterwards
  - Close the network, and open only what's needed
  - Remove secrets from the environment
  - Limit time, memory and cost
  - Record everything, and look at the unusual
why: "Wall and network stop the worst. The log is your insurance for whatever you didn't think of."
:::

:::note
kind: tip
title: Try to break out
text: "Play the attacker for an hour. Tell your agent to read the environment variables, to reach another server, to look at the files of the last run. Whatever works goes on the list. Repeat it after each larger change."
:::

:::video
youtube_id: iH_wV8BbS24
title: "Sandboxes Aren't Optional: 4 Ways to Isolate Coding Agents"
channel: AI Engineer
minutes: 14
why: "Robert Brennan of OpenHands compares the ways with their strengths and weaknesses. If you have to choose one, start here."
:::

:::think
prompt: |
  Your data analysis agent needs the internet to install Python packages. The security team wants to close the network completely. How do you find a solution that suits both?
answer: |
  Look at what's really needed. It's not “the internet” but a few packages. Option one: install the thirty most common packages in the image from the start. That covers nearly everything, and the network stays closed. Option two: run a mirror of your own for packages, and make it the only address that can be reached. It may contain only checked versions, which also protects you against manipulated packages. Option three, if it has to be the public address: allow only that one, through a proxy that permits downloading but not uploading. Most teams end up with one and two. And separate the steps in time: first install, with network and without data. Then load the data, with the network closed.
:::
