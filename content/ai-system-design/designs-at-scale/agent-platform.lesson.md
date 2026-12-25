---
title: "Design: a platform for long-running agents"
level: staff
minutes: 34
summary: An agent works for three hours, waits overnight for an approval and carries on in the morning. In between, two servers have died. How you build a platform on which nobody notices, and on which the agent can't delete the wrong database.
outcomes:
  - Separate the loop, the sandbox and the log, and say what each separation is good for
  - Resume a task after a crash without doing anything twice
  - Calculate what a long conversation costs, and what the cache saves
  - Give an agent precisely the power it needs, and none on top
key_points:
  - The log is the agent. Everything else can die and be replaced.
  - Reading may be repeated, writing may not. Every action needs an ID that's fixed beforehand.
  - Most of an agent's time is waiting. Whoever pays for a machine during that time pays mostly for nothing.
  - A sentence in the prompt isn't a lock. Rights belong outside the model.
  - Credentials never come into the sandbox. A proxy adds them on the way out.
references:
  - {kind: article, title: "Scaling Managed Agents: Decoupling the brain from the hands", url: "https://www.anthropic.com/engineering/managed-agents", source: Anthropic, why: "How Anthropic took an agent platform apart, and why a single container per agent turned out to be a mistake."}
  - {kind: article, title: Long-horizon agents and durable execution, url: "https://martinfowler.com/articles/durable-execution-agents.html", source: martinfowler.com, why: "Explains durable execution calmly and thoroughly, with the variants there are."}
  - {kind: article, title: "Coding agent deletes production database", url: "https://www.theregister.com/5224442", source: The Register, why: "The bad day in this lesson, with statements from both companies involved."}
  - {kind: article, title: Effective context engineering for AI agents, url: "https://www.anthropic.com/research/effective-context-engineering-for-ai-agents", source: Anthropic, minutes: 32, why: "What to do when the conversation gets longer than the model can take."}
  - {kind: video, title: "Decoupling the Brain from the Hands: Claude Managed Agents (Part 1 of 4)", url: "https://www.youtube.com/watch?v=Uv0nAf_7tyU", source: AI Engineer, minutes: 18, why: "The same subject as the first article, told by the team."}
interview:
  - q: An agent crashes in the middle of a payment. How do you continue?
    level: staff
    a: Before each action, the loop writes into the log what it intends to do, with a fixed ID. After it, it writes the result. If a new process finds an intention without a result, it doesn't know whether the action took place. For actions with an idempotency key, such as a payment, it sends the same call with the same key again, and the payment service recognises it. For actions without one, it first asks the outside system for the state. If that isn't possible either, a person decides. What I wouldn't do is let the model guess.
  - q: Why not simply one container per agent, with everything in it?
    level: staff
    a: It's the quickest to build, and has three disadvantages. If the container dies, so does the work. The secrets lie right beside the code that the model has written. And I pay for the whole time that the agent is thinking or waiting. If I separate the loop, sandbox and log, then the loop is a small stateless process, the sandbox only starts when it's needed, and the log is a normal database. In return, there's a network call between the loop and the file system, which I accept.
  - q: How do you prevent an agent from causing great damage?
    level: staff
    a: By assuming that it'll try to at some point, whether through a mistake or through an attack. First narrow rights, so a token of its own per task, only for the systems it needs, and short-lived. Then sort actions by whether they can be undone. What can be undone, it may do alone. What can't be undone goes through a gate outside the model, with rules in code, and if necessary with a person. And deletions are delayed at the target system. An instruction in the prompt is useful for quality, but I don't count it as a protection.
---
09:00. *"Go through our 400 suppliers, check their certificates, write to those whose certificate has expired, and give me a list this evening."*

That's not a chat any more. That's a **job**. It has hundreds of steps and lasts for hours. It has to wait for answers from people. In between, servers get restarted, models time out, and somebody deploys a new version.

Agents in a demonstration run on a laptop, in a loop of thirty lines. This lesson is about what's missing between these thirty lines and a platform on which **a million such jobs a day** run.

Before you read on: draw what happens when the server on which the loop is running gets switched off at step 137.

## 1. What are we building?

A platform for other teams. They describe an agent (instructions, tools, limits), and we run it.

- **1 million sessions a day.** Most take minutes, some hours, some days.
- A session survives every crash, and nothing happens twice.
- Users can watch, interrupt and change direction.
- Agents can execute code and use customers' systems.
- Each session has limits for time, money and rights.

We leave out: which model, how you write a good prompt, and how teams test their agents. (The next lessons but one deal with evaluations.)

The hardest requirement is hidden in the second line. "Nothing happens twice" is a promise about **the outside world**, about sent emails and placed orders. You can't undo those with a database transaction.

## 2. The calculation

**How many are open at the same time?** 1 million a day, on average 30 minutes long, gives 21,000 on average and perhaps 50,000 at peak. In addition there are those waiting for a person, overnight or over the weekend. Let's say another 250,000. So **300,000 open sessions**.

**What are they doing right now?** That's the crucial question:

:::bars
title: What an active session spends its time on
unit: " %"
caption: "Assumed for a typical office task. For coding agents the share of tools is larger. Measure your own."
items:
  - {label: "The model is thinking and writing", value: 65}
  - {label: "Waiting for other systems", value: 20}
  - {label: "Its own code is running", value: 15}
:::

If each open session has a container with 2 CPUs and 4 GB, you need 300,000 of those, and 1.2 **petabytes** of memory. But code is only being run in 15 percent of the 50,000 active ones, so 7,500. **Forty times fewer.**

**How often does something break?** A job with 200 steps. Each step goes wrong with a probability of 0.1 percent because of infrastructure: timeouts, restarts, network. That sounds excellent. But 0.999 to the power of 200 is 0.82. So **18 percent of the jobs** hit a fault. Without resuming, almost every fifth would start again from the beginning.

**What does the thinking cost?** With each step, the model reads the whole history. 200 steps, beginning at 10,000 tokens, plus 1,000 per step: added up, that's **22 million tokens read**, for a conversation that's 210,000 long at the end.

With the prices for Claude Opus 5.6 in December 2026 (4 dollars per million tokens read, 0.20 from the cache), that's 88 dollars without a cache, and about 7 in total with it. The cache isn't an optimisation here. It decides whether the product exists.

:::note
kind: insight
title: Three numbers, three decisions
text: |
  *Forty times fewer* containers: separate the loop from the sandbox. *18 percent* faults: write down every step. *88 dollars or 7*: only ever append to the history, and never change anything at the front. The whole architecture follows from this.
:::

## 3. The simple design, and why it fails

The obvious solution is one container per session. Inside: the loop, the files, the credentials, the history in memory. It's built in a week, and works wonderfully with ten users.

Anthropic began like that with its own agent platform, and described in April 2026 why it didn't last. The container became a **pet**: if it died, the session was gone. If it hung, somebody had to go inside and look, but customers' data was in there. And the model's code ran right beside the credentials.

The solution has three parts that know as little as possible about one another:

:::slides
title: Brain, hands and memory
nodes:
  u: user 0,1.6 Person
  l: stream 4.4,1.6 Log | the session
  b: agent 9,0 Loop | brain
  m: llm 15,0 Model
  p: guardrail 11.2,3.4 Gate | rights, secrets
  h: server 16,3.4 Sandbox | hands
frames:
  - title: The order goes into the log
    text: "The log is a list to which things are only added: order, thoughts, calls, results. It's in a normal, replicated database."
    links: ["u ~> l"]
    hot: [l]
  - title: Any loop picks it up
    text: "A small process without a memory of its own reads the log, builds the prompt from it, and asks the model."
    links: ["l ~> b", "b ~> m"]
    hot: [b]
  - title: The model wants to do something
    text: "The loop first writes the intention into the log. Then the call goes to the gate, which checks whether this session may do that."
    links: ["m ~> b", "b ~> l: intention", "b ~> p"]
    hot: [p]
  - title: Now the hands
    text: "Only when code has to run is a sandbox created. A session that only reads emails never needs one."
    links: ["p ~> h"]
    hot: [h]
  - title: Result into the log
    text: "Then everything starts again from the beginning. Between two steps, the loop may die, move or be replaced. It holds nothing that'd be lost."
    links: ["h ~> b", "b ~> l: result"]
    hot: [l]
:::

In addition to reliability, that brought something surprising: speed. Because the loop no longer has to wait for a container, the model starts straight away. According to Anthropic, the time to the first token fell by about 60 percent in the middle, and by over 90 percent for the slowest five percent.

## 4. Deep dive 1: nothing twice

Step 137: the agent sends an email to supplier Meyer. The mail server accepts it. In this very moment, the loop dies. The result was never written into the log.

A new loop starts, reads the log and sees: intention without result. Has the email been sent? **It can't know.**

:::slides
title: Dying at the worst moment
frames:
  - title: Intention
    text: "Before the call, the loop writes what it'll do, with an ID that doesn't change any more."
    viz:
      - {type: table, title: Log, cols: [No., Entry], cells: [["136", "Result: certificate expired"], ["137", "Intention: mail to Meyer, ID s42-137"]], tones: {"1,1": active}}
  - title: Crash
    text: "The mail's gone out. The result hasn't been written. The process no longer exists."
    viz:
      - {type: table, title: Log, cols: [No., Entry], cells: [["136", "Result: certificate expired"], ["137", "Intention: mail to Meyer, ID s42-137"], ["", "✗ crash"]], tones: {"2,1": bad}}
  - title: Another one takes over
    text: "It finds the open intention. It sends the same call again, with the same ID s42-137."
    viz:
      - {type: table, title: Log, cols: [No., Entry], cells: [["136", "Result: certificate expired"], ["137", "Intention: mail to Meyer, ID s42-137"], ["", "Repeat with ID s42-137"]], tones: {"2,1": amber}}
  - title: The other side recognises it
    text: "“I've already done s42-137.” It returns the old result. Meyer receives one email."
    viz:
      - {type: table, title: Log, cols: [No., Entry], cells: [["136", "Result: certificate expired"], ["137", "Intention: mail to Meyer, ID s42-137"], ["138", "Result: sent at 11:42"]], tones: {"2,1": done}}
:::

This only works if the other side cooperates. So sort all your tools:

:::sort
prompt: The result is missing after a crash. What may the new loop do?
buckets: [Simply repeat, Repeat with the same ID, Look first or ask]
items:
  - {text: "Read a file", into: Simply repeat, why: "Changes nothing. Twice is as good as once."}
  - {text: "Set the status of an order to “checked”", into: Simply repeat, why: "It's the same result after the second time. That's called idempotent."}
  - {text: "Payment through a provider with an idempotency key", into: Repeat with the same ID, why: "The provider remembers the ID. That's exactly what it's for."}
  - {text: "Place an order through a website, by clicking", into: Look first or ask, why: "No ID, no memory. First look in the order overview, and if that isn't clear, ask a person."}
  - {text: "Run a shell command that the model has written itself", into: Look first or ask, why: "It can be anything. In the sandbox a snapshot from before the step helps."}
:::

Tool authors have to state this when registering a tool: *reading*, *repeatable*, *repeatable with ID* or *unique*. If they say nothing, *unique* applies, the strictest one.

And one thing that's easy to overlook: **two loops at the same time.** The old one wasn't dead but only slow. Now both are working on session 42. So every takeover gets a higher number, and the log rejects entries with an old one. It's the same trick as with locks in distributed systems.

:::quiz
questions:
  - q: "Why does the loop write the intention **before** the call, and not only the result afterwards?"
    options: ["So that the user can see it sooner", "Because the model needs it", "It saves tokens", "Otherwise, after a crash nobody would know that something may have happened"]
    answer: 4
    why: "Without the entry, the new loop would ask the model again. It might decide differently, or send the same email with a new ID."
  - q: "A session's waiting for an approval until Monday. What's running in the meantime?"
    options: ["The loop, which asks once a minute", "Nothing. When the approval is written into the log, that wakes a new loop", "The sandbox, so the files aren't lost", "The model, so that the cache stays warm"]
    answer: 2
    why: "Waiting is only an entry in a database. The files are in a snapshot. That's why 250,000 waiting sessions cost almost nothing."
:::

## 5. Deep dive 2: a memory that's too long

After 600 steps, the history no longer fits into the model. And even before that, models get less precise with a long history.

The usual solution is to summarise the older part. The danger: a summary **throws away**. Perhaps in step 80, there was the sentence "Never write to Meyer, there's a lawsuit." It isn't in the summary. In step 500, the agent writes to Meyer.

So separate two things that look the same:

- **The log**: everything, forever, complete.
- **The context**: what the model sees right now. Rebuilt from the log for every step.

If the summary was bad, nothing's lost. You can build it again from the log, and you can give the agent a tool to **look things up** in its own log.

:::compare
title: Three ways to get more room
tabs:
  - label: Tidy up
    text: |
      Remove old tool results from the context, and leave a marker: "File read, 4,000 lines, retrievable under No. 83."

      The gentlest way. Results are the largest part, and hardly ever needed again in full.
  - label: Summarise
    text: |
      Replace the older part by a summary. Seldom and thoroughly, because after it the cache starts again from zero.

      **Rules, prohibitions and open promises** are carried over word for word, and not summarised. Write them in a separate list right from the start.
  - label: Write it down
    text: |
      The agent keeps files itself: `plan.md`, `done.csv`. For 400 suppliers that's the only sensible thing. No context needs to know them all, only the next one.

      A nice side effect: a person can open the file and see how far it's got.
:::

## 6. Deep dive 3: rights

Now it gets serious. An agent is a program whose next action **nobody knows beforehand**. Not even you.

:::slides
title: The sandbox never sees the key
nodes:
  h: server 0,1.6 Sandbox
  g: guardrail 5,1.6 Gate
  v: lock 2.6,4.6 Safe
  s: service 10,0 CRM
  d: db 10,4.6 Production database
  p: user 14.6,3.2 Person
frames:
  - title: A call without a password
    text: "The code in the sandbox calls the CRM. It has no password, and doesn't know that it'd need one."
    links: ["h ~> g"]
    hot: [h]
  - title: The gate adds it
    text: "It checks whether session 42 may do this. It fetches the key from the safe, and attaches it. Then it forwards the call."
    links: ["v ~> g", "g ~> s"]
    hot: [g]
  - title: Stolen? There's nothing there
    text: "Even if a website tricks the agent into sending all environment variables: there are no secrets in the sandbox."
    links: ["h ..> g: refused"]
    hot: [h]
  - title: What can't be undone
    text: "Deleting in production stops at the gate. A person sees exactly what's about to happen, and decides."
    links: ["g ~> p: may it?"]
    hot: [p]
:::

Two rules that you can say in every interview:

**The agent has at most the rights of the person who's giving the order.** Otherwise it becomes a way to get at things that you aren't allowed to see yourself.

**Ask seldom, but then clearly.** If somebody has to click "Allow" 50 times a day, they stop reading after the fifth. So allow everything harmless without asking, and for the rest show in one sentence what'll happen: *"Send 31 emails to external suppliers"*, with a preview. And not "Run tool send_batch?".

## 7. The bad day

It's a Friday in April 2026. A small company called PocketOS makes software for car rental firms. A coding agent's working on the **test** environment, and comes across credentials that don't match. It decides to solve the problem by deleting a storage volume.

For that, it needs a token. It searches, and finds one in a file that has nothing to do with the task. Somebody had once created it for managing web addresses. What nobody knew: this token was allowed to do **everything**.

A single call. Nine seconds. It was the **production** database, and the backups were on the same volume.

The provider was able to restore the data two days later from other backups. According to the founder, the agent's rules did prohibit such commands.

:::think
prompt: |
  Many reactions were: "The AI is to blame." Others: "The company's to blame." Both are of little use to you. Go through the story step by step, and find every place where a **boring technical** measure would have stopped it. There are at least five.
answer: |
  1. **Wrong place.** An agent working on the test environment could reach production at all. Separate networks and accounts, and the call would've gone nowhere.
  2. **Found token.** There was a secret in a file. With a safe and a gate, the sandbox contains nothing to be found.
  3. **Too much power.** The token was created for web addresses and could delete databases. Tokens need a purpose, and the platform has to show what they're allowed to do.
  4. **Deleting at once.** The provider had a delay with undo in its interface, but not in this old API endpoint. It's since been added. Deletion should be "gone in seven days" everywhere.
  5. **Backup in the same place.** A backup that dies with the original isn't one. It needs a different place and different rights.
  6. **No gate.** An irreversible action on production ought to end up with a person, enforced in code.

  Notice that not one of the six points requires a better model. And the sentence in the prompt was there, and didn't help. This is the difference between an **instruction** and a **lock**.
:::

How does our platform handle this? The gate knows for each tool whether it can be undone. For "no" it demands an approval, and that's enforced, whatever's in the prompt. Whoever defines an agent can't switch it off without an administrator agreeing.

## 8. Many teams on one platform

- **Budgets.** A session stops at 20 dollars, and asks. A loop that got lost doesn't notice by itself. An alarm goes off if someone calls the same tool with the same arguments for the tenth time.
- **Fairness.** One team starts 50,000 sessions at midnight. They go in a queue per team, and run with what's left over.
- **Versions.** A session begins with version 7 of an agent and lasts three days. In the meantime, version 8 is released. The running one **stays with 7**, otherwise tools change in the middle of the work. So you need to know when nobody's using 7 any more.
- **Watching.** The user sees the log live, since it exists anyway. "Stop" is an entry in the log too, checked before each step. And "Please in French instead" is simply the next message.
- **Quality.** For each session, record whether the task was **finished**, and not only whether it ended without an error. Look at the ones that people interrupted. That's where you learn the most.

## 9. The interviewer changes the task

:::cards
title: Think first, then turn over
items:
  - {front: "\"One agent should start twenty others.\"", back: "Each gets a session of its own with its own log, and a share of the parent's budget. The parent only gets the **result**, and not the whole history. Rights can only become smaller on the way down. And who sums up the money? The gate, for the whole tree. Otherwise twenty children with 20 dollars each become a surprise."}
  - {front: "\"The agent has to work inside the customer's network.\"", back: "Only the hands move there: a small program in the customer's network fetches jobs from us, runs them and sends the results back. It opens the connection from the inside, so the customer needn't open anything. Loop and log stay with us. That's possible because we separated them."}
  - {front: "\"The model provider is down for an hour.\"", back: "Chats would be broken. Here the sessions just pause, as they're in the log. Afterwards let them start again slowly and not all 50,000 at once. Switching to another model in mid-session is possible, but risky: the style of tool calls differs, and the cache starts from zero. Only for tasks that can't wait."}
  - {front: "\"Prove what the agent did, for the auditor.\"", back: "The log is already the proof: who gave the order, what the model saw, what it decided, who approved. What's needed in addition: nobody can change it afterwards, a retention period, and personal data that can be deleted separately. Otherwise audit and data protection collide."}
  - {front: "\"Sessions run for weeks.\"", back: "Now it's less a job than an employee. Then it's worth dividing it into short sessions, with files as a memory between them. Each one begins fresh, reads its notes, does one thing and writes down what's next. That's easier to repair than one conversation with 10,000 steps."}
:::

## 10. What does each level sound like?

:::compare
title: "\"How do you make agents reliable?\""
tabs:
  - label: Senior
    text: |
      "I store the state after every step in a database. If there's an error, a retry with a waiting time. Long tasks go in a queue, with workers that can be scaled."

      Covers crashes. The outside world is still missing.
  - label: Staff
    text: |
      "I differentiate between three kinds of fault. Infrastructure: log and resume. Outside world: intention with an ID beforehand, and each tool says whether it may be repeated. Model: it does something wrong with full confidence, and neither retry nor log helps. For that I need checks on the result and a gate for irreversible things."

      The third kind is the point. It has no equivalent in classic systems.
  - label: Principal
    text: |
      "I'd fix three interfaces and defend them: log, tool call, sandbox. Everything in between will be different in a year, because the models get better, and half of our loop will then be superfluous. So I'd plan for throwing it away. And for the first six months I'd only allow agents whose actions can be undone. We learn quickly there, and nothing terrible happens."

      Knows what has to last, what doesn't, and in which order risk is let in.
:::

:::quiz
questions:
  - q: "What's the greatest advantage when the loop is no longer inside the container?"
    options: ["The code gets shorter", "Loop and sandbox can fail separately, and the sandbox only exists when it's needed", "The model gets cleverer", "You no longer need a log"]
    answer: 2
    why: "And secrets no longer lie beside the generated code. Three advantages from one separation."
  - q: "The prompt says “never delete anything”. What's that worth?"
    options: ["It's a reliable protection", "It's forbidden to write that", "It influences the behaviour, but it's not a barrier, so rights have to be limited as well", "It only works in English"]
    answer: 3
    why: "Keep the sentence, it reduces mistakes. But calculate as though it weren't there."
  - q: "Why does reading cost so much with long sessions?"
    options: ["With every step, the model reads the complete history up to there again", "Tools charge by the token", "The log is slow", "Because the output gets longer and longer"]
    answer: 1
    why: "The sum grows with the square of the number of steps. The cache makes the repeated part twenty times cheaper."
:::

## 11. Now you

45 minutes, aloud. Then tick off:

- What survives if I pull the plug at any moment?
- What happens with an email whose result is missing?
- Which part of my system knows secrets? (Not the sandbox.)
- What do 250,000 waiting sessions cost me?
- What stops an agent that has the wrong idea with full conviction?
- Which interfaces would I still like to have in three years?

:::video
youtube_id: Uv0nAf_7tyU
title: "Decoupling the Brain from the Hands: Claude Managed Agents (Part 1 of 4) — Anthropic"
channel: AI Engineer
minutes: 18
why: "The team's own explanation of why the first version had to be taken apart."
:::
