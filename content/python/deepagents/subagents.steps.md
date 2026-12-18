## 1
### Define: name, description, prompt

Think of a **busy editor of a news magazine**. One reporter can't cover the cricket final, the budget session and a factory fire all at once, and if the editor personally read every source for every story, they'd drown. So the editor keeps a **bench of specialists**: a sports reporter, a finance correspondent, a fact-checker. Each has a *name*, a *known speciality* (so the editor knows whom to call), and their own *working style* (the brief they work from). The editor says "finance desk, go find the new tax slab numbers", and gets back a short written note, not the reporter's whole notebook.

A **subagent** in a deep agent is exactly such a specialist: a separate agent the main agent can hand a job to, defined by three things.

The caption: *"A dict per specialist."* The picture shows one box: `main`.

### The three fields

```python
researcher = {
    "name": "researcher",
    "description": "Looks up facts.",
    "system_prompt": "You research.",
}
agent = create_deep_agent(model=model, subagents=[researcher])
```

| Field | Who reads it | What it does |
|---|---|---|
| **`name`** | The main agent (as an identifier) | The label used to choose this specialist |
| **`description`** | The **main agent** | Tells the main agent **when to use** this specialist: it is placed in the description of the `task` tool |
| **`system_prompt`** | The **specialist** | Its instructions, role and rules |

The `description` is the most important line you'll write. It's the specialist's advertisement; the main model decides from the descriptions alone who to call. "Looks up facts." is thin; a better description says *what it's good at, what it needs and what it returns*: "Searches the metrics database for latency and error-rate figures. Give it the service name and time window; it returns the numbers with units." Compare it with the tools lesson: a description is an interface, and vague interfaces get misused.

The `system_prompt` tells the specialist how to behave: its role, its output format ("Return findings as 3 bullet points, each with its source"), its limits ("If you can't find a number, say so; never guess"), and when it's done.

### More fields, as needed

A subagent dictionary can carry more (reading the type's keys in the pinned version):

| Key | Purpose |
|---|---|
| `tools` | **Its own tools**, separate from the main agent's |
| `model` | A different (cheaper or stronger) model for this specialist |
| `middleware` | Its own limits, retries, redaction |
| `interrupt_on` | Its own approval rules |
| `permissions` | Its own file path rules |
| `skills` | Instruction files it can load |
| `response_format` | A schema for its result |

A specialist with its own tools demonstrates the point: we gave the researcher a `search_db` tool and the main agent didn't have one (`parent has search_db: False`), yet the delegated run worked: the specialist called `search_db`, got `p99=420ms`, and returned "p99 is p99=420ms" to the main agent. **Capabilities are partitioned**: a long tool list is split across several focused specialists rather than overloading one agent, and risky tools can live in only one place.

### Does every deep agent already have one?

Yes: a **general-purpose** subagent exists by default. In our check, the `task` tool's description listed both `researcher` (ours) and `general-purpose` (built in). The general-purpose helper has the same tools as the main agent and no special persona; it's useful simply for **isolating context** ("go read these ten pages and tell me the three that matter"), even without a specialist.

### When to define specialists

| Define a subagent when | Don't |
|---|---|
| A sub-job generates lots of intermediate text (research, log analysis, code reading) | The job is one quick tool call |
| A part needs a **different prompt** that would clash with the main one | One prompt covers it |
| A part needs a **different model** (cheap for extraction, strong for reasoning) | One model is fine |
| A part needs **tools or permissions** the rest shouldn't have | The main agent needs them everywhere |
| Work can run **in parallel** | Steps are strictly sequential and tiny |
| The result is clear and **summarisable** | Results need the full detail anyway |

Each subagent costs extra model calls and an extra place for things to go wrong. A realistic deep agent has **two to five** specialists with clearly different jobs, not twenty.

### Testing the definition

The lab's task is to write `specialists()` returning two dictionaries, `researcher` and `reviewer`; its check asserts the names, and that when the main agent delegates a review, the reviewer sees only the brief. Writing the definitions is easy; the care is in the descriptions, which determine whether a real model delegates correctly. In evals, test delegation separately: for a set of tasks, did the main agent choose the right specialist (or none)?

### Reading the diagram

One box: `main`. **The main agent is alone in the picture because, until it delegates, it is the only one working; the specialists are defined in advance and wait, described in a line each in the main agent's toolbox.** Say which of the three fields the main agent reads to decide whom to call, and what makes a good one.

### What an interviewer will push on

*"How do you define a subagent in `deepagents`?"* "As a dictionary with a name, a description and a system prompt, optionally with its own tools, model, middleware and permissions; the description is shown to the main agent to decide when to delegate, and the system prompt guides the specialist itself."

*"Why would you give a specialist its own tools?"* "It keeps each agent's toolbox short enough for reliable tool choice, limits risky capabilities to one place, and keeps the main agent's context free of tool schemas it doesn't need."

> **New words**
> - **Subagent:** a specialist agent the main agent delegates to.
> - **`name` / `description` / `system_prompt`:** its identity, advertisement and instructions.
> - **General-purpose subagent:** the built-in default helper.
> - **Specialist:** a subagent with a narrow job.
> - **Partitioned capabilities:** tools split across agents.
> - **Delegation:** handing a job to another agent.
> - **Per-subagent model:** a different model for one specialist.
> - **Bench:** the set of subagents available.

### Check yourself

**1. Which field tells the main agent when to use a subagent?**
The `description`.

**2. Which subagent exists even if you define none?**
The general-purpose subagent.

## 2
### Delegate: the task tool

The caption: *"The parent writes the brief."* The picture adds `task` and `specialist`: `main → task → specialist`.

### How delegation works

The main agent delegates with one tool, **`task`**. Its two arguments:

| Argument | Meaning |
|---|---|
| `description` | The **brief**: a self-contained description of the job, written by the main agent |
| `subagent_type` | Which specialist (`"researcher"`, `"general-purpose"`, ...) |

The lab's scripted run:

```python
def script(messages):
    if "You research" in str(messages[0].content):          # the specialist is speaking
        return "Found: p99 latency is 420 ms."
    if messages[-1].type == "tool":                          # the main agent has the result
        return f"Report: {messages[-1].content}"
    return {"tool": "task", "args": {"description": "Find the p99 latency.", "subagent_type": "researcher"}}

researcher = {"name": "researcher", "description": "Looks up facts.", "system_prompt": "You research."}
agent = create_deep_agent(model=nexus_lab.model(script), subagents=[researcher])
for m in agent.invoke({"messages": [("user", "How slow are we? Internal ref 991.")]})["messages"]:
    print(f"{m.type:6} {m.content!r}")
# human  'How slow are we? Internal ref 991.'
# ai     ''
# tool   'Found: p99 latency is 420 ms.'
# ai     'Report: Found: p99 latency is 420 ms.'
```

(One scripted model plays both roles by looking at the system message: if it's the researcher's prompt, answer as the researcher.) The sequence:

1. The user asks the main agent a question (with an internal reference, `991`, the main agent knows)
2. The main agent decides it needs a fact and calls `task` with a brief ("Find the p99 latency.") and `subagent_type="researcher"`
3. The harness **starts the researcher** as a separate run with its own system prompt, gives it the brief as its task, and lets it work, possibly for many steps with its own tools
4. When the researcher finishes, its **final message** comes back as the `task` tool's **result**: the `tool` message `Found: p99 latency is 420 ms.`
5. The main agent reads it and writes its answer

From the main agent's point of view, delegation is **just another tool call that happens to be smart**. The transcript shows one tool message regardless of how much work happened inside.

### The brief is everything

Because the specialist sees **only the brief** (next step), the quality of the brief decides the quality of the result. The `task` tool's own argument description says it plainly: "A detailed description of the task for the subagent to perform autonomously. Include all necessary context and specify the expected output format."

Compare a bad and a good brief for the same job:

| Bad | Good |
|---|---|
| "Check the numbers." | "In /data/q3_sales.csv, compute total revenue and average order value for each region. Return a table with columns region, revenue_inr, avg_order_inr, sorted by revenue descending. Note any rows you had to skip and why." |
| "Research the vendor." | "Find the vendor's refund policy for physical goods bought online in India. Return: the number of days, who pays return shipping, and one source URL for each claim. If you can't verify something, write 'unverified'." |

A good brief states the **goal**, the **inputs** (file paths, names, ids), the **constraints**, the **output format** and what to do when stuck. The specialist can't ask the main agent clarifying questions mid-run (it works autonomously and returns once), so anything missing from the brief is simply missing. Teach the main agent this in its system prompt: "When delegating, write briefs that a stranger could complete without asking questions."

### Several tasks at once

A model can emit **several `task` calls in one message**, which run in parallel (the same parallel tool-call mechanism as in the tools lesson). Three researchers each checking one competitor take about as long as one; the main agent receives three tool messages and combines them. Parallelism cuts latency but multiplies cost and rate-limit pressure, so cap it for your provider (a "no more than 4 parallel tasks" line in the prompt).

### Unknown names fail politely

If the model invents a specialist, the tool returns a clear error that the model can read and correct:

```
We cannot invoke subagent nobody because it does not exist, the only allowed types are `general-purpose`, `researcher`
```

That error message lists the real choices, so a retry usually lands. (It's also a reminder that the main agent *only* knows the specialists from the `task` tool description, which is built from your definitions.)

### What the specialist can reach

| Resource | Shared with the main agent? |
|---|---|
| **Conversation history** | **No**: only the brief (step 3) |
| **Todo list** | Each agent can keep its own plan |
| **Files (state backend)** | **Yes**: the same virtual file system. In our check, a specialist's `write_file("/found.md", ...)` appeared in the main agent's final `files` |
| **Tools** | Its own `tools` list if given; otherwise the same tools as the main agent |
| **Model** | Its own `model` if given |
| **Approval rules** | Its own `interrupt_on` if given |

Shared files are the **handoff channel**: a researcher writes `/research/competitors.md` with its findings in detail and returns a three-line summary mentioning the path; the writer subagent later reads the file. The conversation stays small; the material is still reachable.

### Handoff patterns

| Pattern | How |
|---|---|
| **Return a summary** | The specialist's final message is the result: short, structured |
| **Write detail to a file, return the path** | Best for large outputs; the parent reads the file only if it needs to |
| **Return structured data** | `response_format` on the subagent so the result is a validated object |
| **Chain** | Researcher → file → analyst → file → writer; the main agent just sequences them |
| **Review loop** | Writer drafts, reviewer critiques, main agent decides whether to revise (with a round cap) |

### Cost and latency

Every delegation is a **new agent run**: its own model calls, its own tokens. A 5-step research subagent costs five model calls even though the main agent sees one tool message. Worth it when the alternative is a bloated main context re-read on every later call; wasteful for a lookup that one tool call could answer. Count both: tokens spent inside specialists, and tokens saved in the main transcript, and measure total cost per completed task.

### Reading the diagram

Three boxes: `main`, `task` and `specialist`. **The `task` box in the middle is the hand-off: the main agent writes a brief into it, the specialist picks the brief up and works, and whatever the specialist finally says travels back out through the same box as a single tool result.** Say what the two arguments of `task` are, and why a vague brief produces a vague result.

### What an interviewer will push on

*"How does a deep agent delegate work?"* "Through the built-in `task` tool: the main agent supplies a description, the brief, and a subagent type; the harness runs that specialist as a separate agent with its own prompt and tools, and its final message returns as the tool result, so delegation appears as one tool call in the main transcript."

*"What makes a good delegation brief?"* "It's self-contained: the goal, the inputs such as file paths and ids, the constraints, the exact output format and what to do if blocked, because the specialist sees nothing else and can't ask follow-up questions."

> **New words**
> - **`task` tool:** the built-in delegation tool.
> - **Brief:** the self-contained description of the job.
> - **`subagent_type`:** which specialist should do it.
> - **Autonomous run:** a specialist working without further questions.
> - **Parallel delegation:** several `task` calls in one message.
> - **Handoff channel:** shared files used to pass material.
> - **Structured result:** a validated object returned via `response_format`.
> - **Round cap:** a limit on review-and-revise loops.

### Check yourself

**1. What comes back to the main agent when the specialist finishes?**
The specialist's final message, as the result of the `task` tool call.

**2. What do the main agent and a specialist share by default?**
The virtual file system (state files); the conversation history is not shared.

## 3
### Isolate: only the result returns

The caption: *"The parent's context stays small."* The picture's last box: `report`.

### The point of subagents: a clean context

A subagent is not mainly about parallelism or personas. Its biggest value is **context isolation**. When the researcher reads twelve documents, tries four searches, hits two dead ends and finally concludes "p99 is 420 ms", the main agent receives **only the conclusion**. The twelve documents and the dead ends live and die inside the specialist's own run.

Think of a manager who sends an analyst to the archive for a day. The manager doesn't want the analyst's footsteps; they want a one-page note. If the analyst dumped the whole archive on the manager's desk, the manager couldn't think.

### What the isolation looked like in our test

The lab's check ran a main agent that delegated a review. We recorded what the specialist's model received:

```
roles seen by the specialist: ['system', 'human']
human messages it saw:       ['Find p99.']
```

Just **two messages**: its own system prompt and the brief. The user's original message, `"secret-77: how slow?"`, was **not** in what the specialist saw. The lab's assertion is: `assert "secret-77" not in str(seen["reviewer"])`, "the subagent sees only the brief, not your conversation". So:

| | Main agent sees | Specialist sees |
|---|---|---|
| The user's message | Yes | **No** (unless the brief quotes it) |
| Earlier tool results in the main run | Yes | **No** |
| The brief | Wrote it | Yes: it's its whole task |
| The specialist's search results and reasoning | **No** | Yes |
| The specialist's final message | Yes (as a tool result) | Wrote it |
| Shared files | Yes | Yes |

(One subtlety from our test: the specialist's own system prompt does not include the `description` field: that text is only for the main agent's use. It saw `system_has_desc: False`.)

### Why this matters, with numbers

Illustrative arithmetic. A main agent plans a report with 6 later model calls. A research step produces 30,000 tokens of raw material.

| Design | Tokens re-read by the main agent over the 6 calls | Remarks |
|---|---|---|
| Research done in the main context | 6 × 30,000 = **180,000** | Plus the risk of the window filling |
| Research in a subagent returning a 400-token summary | 6 × 400 = **2,400** | The subagent's own 30,000 tokens are spent **once**, inside its run |

The subagent isn't free (its own calls cost money), but its big context is paid for once instead of on every later call. The saving grows with the number of later steps.

### Four benefits, four risks

| Benefit | Related risk or cost |
|---|---|
| **Smaller main context**: cheaper, more focused | The specialist's work is **invisible** to the main agent; a wrong conclusion arrives with no reasoning to inspect (make specialists return sources) |
| **Focus**: a specialist with one prompt does one thing well | **Information loss**: a good detail left out of the brief or summary is gone |
| **Safety**: untrusted content is read in a sandboxed corner | A summary is only as honest as its writer: a hostile page can still influence what the specialist says |
| **Parallelism and model choice** | More calls, more cost and more points of failure |

### Controlling what comes back

You want the **result to be small and useful**. Tools for that:

1. **A strict output format in the specialist's prompt**: "Return at most 5 bullets, each with a number and a source. No preamble."
2. **`response_format`** on the subagent: a schema (e.g. `Findings(summary: str, sources: list[str], confidence: float)`) so the result is validated, not free prose
3. **Write detail to files, return a pointer**: "Save the full notes to /research/<topic>.md; return a 3-line summary and that path"
4. **Honesty rule**: "If you could not verify something, list it under `unverified`. Never fill a gap with a guess."

On the main agent's side, the prompt can say: "Treat specialist results as claims; check anything important against the saved sources before relying on it."

### Isolation as a security feature

The reader-and-actor split is among the most effective defences against prompt injection:

```
untrusted web pages ──▶ [researcher subagent]        tools: search, read_url   (NO send, NO delete, NO file writes outside /research)
                                │  returns: short, structured findings + sources
                                ▼
                        [main agent]                  tools: its own, plus approval gates (interrupt_on) on anything consequential
```

A malicious page can try to hijack the researcher, but the researcher *has no dangerous tools*. Whatever it returns reaches the main agent as **data in a tool result**, filtered through a schema. Combined with approval on the main agent's consequential tools, an attacker would need to win several independent defences. Isolation never makes content "trusted"; it limits what a compromised step can do.

### Failure and debugging

| Symptom | Likely cause | Fix |
|---|---|---|
| Specialist's answer is off-topic | Vague brief | Strengthen the delegation guidance and show an example brief in the main prompt |
| The main agent never delegates | The `description` doesn't match its tasks | Rewrite descriptions as "use when..." |
| It delegates everything, even trivial lookups | Overeager prompt; descriptions too broad | Say when **not** to delegate |
| Duplicated work between agents | Overlapping responsibilities | Sharpen each specialist's scope |
| Results lose a key detail | The summary was too short or the format unhelpful | Return structured fields and a file path |
| Cost doubled | Specialists run more steps than the main context would have | Cap specialist steps (middleware `ModelCallLimitMiddleware`), cheaper model for them |
| Can't tell what a specialist did | Result only | Trace each run (observability module); have it log a short work note to a file |

### Testing subagents

1. **Unit-test the specialist** like any agent: scripted model, fixed brief, assert on its result
2. **Test the main agent's delegation** with a scripted model and a fake specialist: does it call `task` with the right `subagent_type` for a research request and not for a trivial one?
3. **Assert isolation**: the lab's two lines (`seen["reviewer"]` contains the brief, not the user's secret) are a template for a privacy test
4. **End-to-end evals on a real model**: success, cost and latency with and without delegation, on tasks of different lengths; delegation should win on long, bulky tasks and lose on short ones
5. **Failure drills**: an unknown specialist name, a specialist returning nothing, a specialist that errors; the main agent should recover or say so

### The whole answer, in one minute

> "A deep agent delegates to subagents, defined as dictionaries with a name, a description the main agent reads to choose, and a system prompt for the specialist, optionally with their own tools, model, middleware and permissions; a general-purpose subagent exists by default. The main agent calls the built-in `task` tool with a self-contained brief and a subagent type; the harness runs that specialist as a separate agent and its final message comes back as a single tool result. The specialist sees only the brief, not the user's conversation or the parent's tool results, while the file system is shared as a handoff channel, so the main context stays small, which cuts re-read tokens and keeps the main model focused, and risky or untrusted work can be confined to a specialist with narrow tools. The costs are extra calls, lost detail and an opaque intermediate process, so I define few specialists with sharp descriptions, require structured results with sources, write bulky output to files, cap steps, and test delegation, isolation and cost against a no-subagent baseline."

### Reading the diagram

Four boxes: `main`, `task`, `specialist` and `report`. **Everything between the `task` box and the specialist stays in that corner, and only the finished `report` travels back to the main agent, which is why the main agent's own context stays small however much work the specialist did.** Say what the specialist's model received in our test, and why that is a privacy feature as well as a cost saving.

### What an interviewer will push on

*"What does a subagent see, and what comes back?"* "It sees only its own system prompt and the brief the main agent wrote, not the user's conversation or the parent's tool results, though the virtual file system is shared; only its final message returns, as the result of the `task` call, so its intermediate searches and reasoning never enter the parent's context."

*"When is delegation a bad idea?"* "For short tasks or single lookups, where the extra model calls cost more than the context they save; when the detail must reach the main agent intact; or when too many overlapping specialists create duplicated work and routing mistakes. I measure cost and quality against a no-subagent baseline."

> **New words**
> - **Context isolation:** keeping a specialist's working text out of the parent.
> - **Final message:** the only thing a subagent returns.
> - **Brief-only view:** the specialist sees the brief and nothing else.
> - **Information loss:** details dropped in the brief or the summary.
> - **Structured result:** a schema-validated return value.
> - **Reader–actor split:** untrusted reading separated from consequential acting.
> - **Delegation baseline:** the no-subagent version to compare against.
> - **Failure drill:** a deliberate test of error handling.

### Check yourself

**1. How many messages did the specialist's model see in our test, and what were they?**
Two: its system prompt and the brief; the user's original message was not included.

**2. Why is isolation described as a cost saving?**
The specialist's large working context is paid for once inside its run instead of being re-read on every later call of the main agent.
