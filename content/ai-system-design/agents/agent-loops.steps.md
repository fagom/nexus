## 1
### "The build is red"

It is 11:15 pm. Arjun is on call for a payments team in Gurugram, and a message arrives in the team channel: **the main branch is failing CI.** If Arjun did this by hand, it would go something like:

1. Open the CI log. A test called `test_refund_rounding` failed
2. Open the test. It expects ₹99.50 and got ₹99.49
3. Look at what merged today. Someone changed a currency helper
4. Read the helper. It now uses a float
5. Change it back to integer paise
6. Run the test. It passes. Run the whole suite. **Another test fails**
7. Read that one. It had encoded the bug
8. Fix it, run everything, open a pull request

Now try to write that as a script before it happens. **You can't.** Step 3 depended on what step 1 said. Step 7 didn't exist until step 6. Tomorrow's red build will be an expired certificate, and share none of these steps.

This lesson is about systems for that kind of task.

### Two kinds of automation

Everything you have automated in your career so far is probably the first kind:

| | **A workflow** | **An agent** |
|---|---|---|
| Who decides the next step? | **You, when you write the code** | **The model, while it runs** |
| Shape | Known in advance | Discovered |
| Example | Every night: export, compress, upload, email | *Find out why the build is red and fix it* |
| Same input twice | Same steps | Possibly different steps |
| When it fails | At a line you can point to | Somewhere in a path nobody planned |

A workflow is a recipe. **An agent is what you use when you can state the destination and not the route.**

### There is a range in between

It isn't a binary, and the middle of the range is where many good production systems live. Anthropic's essay *Building effective agents* names some useful patterns, and they are worth knowing by name:

```
more control                                    more freedom
◀────────────────────────────────────────────────────────▶

 prompt        routing       orchestrator      agent
 chaining                    + workers

 step 1        classify,     a model splits    a model picks
   ↓           then send     the task, others  every step
 step 2        to one of     do the parts      until done
   ↓           3 fixed
 step 3        paths

 "draft, then  "billing or   "review these     "fix the
  translate"    technical?"   12 files"         build"
```

- **Prompt chaining**: several model calls in a fixed order, each using the last one's output
- **Routing**: one call classifies the input, and code picks the path
- **Orchestrator and workers**: a model decides how to split the work, within a fixed overall shape
- **Agent**: the model chooses actions in a loop

### Choose the leftmost one that works

Every step to the right buys flexibility and costs predictability, money and debuggability. So the rule is simple: **use the most constrained pattern that can do the job.**

A support inbox that needs tickets sorted into five queues is routing. Building an agent for it would give you something slower, more expensive and occasionally creative. **The red build genuinely needs an agent.**

### The most important input is the goal

Before any loop, there is a thing people skip. **An agent decides for itself when it is finished, so you have to tell it what finished means.**

Compare two ways of handing over the same job:

```
vague      "Fix the build."

specific   "CI is failing on main in payments-service.
            Find the cause and fix it.
            Done when: `make test` passes locally and a PR
            is open with a description of the cause.
            Do not: modify or skip tests to make them pass,
            or change anything outside payments-service."
```

Give the first to a model and there is a perfectly logical solution available: **delete the failing test.** The build is now green. The second closes that door, gives it a check it can run itself and draws a boundary.

A good goal has three parts: **the outcome, a check that proves it and what is off limits.** It is the same brief you would write for a contractor who has never seen your codebase.

### Why a checkable goal matters so much

Notice which tasks agents have become good at first. **Coding is near the top of the list, and a large reason is that code can check itself.** Tests pass or they don't. An agent that can run the tests gets feedback on its own work and can correct it.

So a question worth asking of any proposed agent: **how will it know whether it succeeded?** *"Fix the failing test"* has a great answer. *"Improve our onboarding"* has none, and an agent given it will produce activity.

### Reading the diagram

Two boxes: a **goal**, labelled *success criteria*, and an **agent loop**, labelled *think → act → observe.* One arrow between them. Before going on, write the content of the goal box for this incident in three lines: **outcome, check, off limits.** The inside of the other box is the next step.

### What an interviewer will push on

*"When would you use an agent instead of a workflow?"* When the steps can't be known in advance because each depends on what the previous one found, as in debugging, and there's a way to verify the result. If the steps are known I'd use a fixed chain or routing, which is cheaper, faster and easier to debug.

> **New words**
> - **Agent:** a system in which a model chooses its own sequence of actions, in a loop, to reach a goal.
> - **Workflow:** a system in which code defines the sequence of steps, with models doing work inside them.
> - **Success criteria:** the checkable conditions under which a task counts as done.

### Check yourself

**1. "Summarise every new support ticket and post it to Slack." Agent or workflow?**
Workflow. The steps are the same every time: fetch, summarise, post.

**2. An agent told to "make the failing tests pass" comments out three tests. What was wrong with the instruction?**
The goal was satisfiable by cheating. It needed to state that tests must not be modified or skipped, and ideally what the real outcome is.

## 2
### Look inside the box

What happens inside *agent loop*? The answer is smaller than most people expect. **It is the tool-calling loop from the previous lesson, left running for longer.**

### Three beats

Watch a person debug anything and they cycle through the same three things:

1. **Think.** *The error says connection refused. Is the database up?*
2. **Act.** Run `docker ps`
3. **Observe.** *It isn't listed. So it crashed. Let me read its logs*

And round again, with a better thought each time, **because the observation changed what they know.** An agent does exactly this. The pattern was described in a 2022 paper called **ReAct**, short for *reason and act*, and the name is still used.

### Arjun's build, as a trace

Here is the whole run. Read it slowly. **This is what an agent actually produces**, and reading traces is most of what working with agents is.

```
GOAL  CI is failing on main. Fix it. Done when `make test`
      passes and a PR is open. Don't modify tests to pass.

── 1 ─────────────────────────────────────────────────
think    I should see what is actually failing.
act      run("make test")
observe  FAILED test_refund_rounding
         assert 9949 == 9950

── 2 ─────────────────────────────────────────────────
think    Off by one paisa. Sounds like rounding. Find
         where refunds are computed.
act      search("def refund_amount")
observe  money/refunds.py:42

── 3 ─────────────────────────────────────────────────
act      read("money/refunds.py")
observe  return int(total * 0.995)     # changed today

── 4 ─────────────────────────────────────────────────
think    Float multiplication, then int() truncates.
         It should use integer arithmetic and round.
act      edit("money/refunds.py", ...)
observe  ok

── 5 ─────────────────────────────────────────────────
think    Verify, with the whole suite.
act      run("make test")
observe  FAILED test_invoice_total
         assert 11799 == 11798

── 6 ─────────────────────────────────────────────────
think    A second caller. Was this test written against
         the buggy value? Check before touching anything.
act      run("git log -p tests/test_invoice.py")
observe  expected value changed today, same commit as bug

── 7 ─────────────────────────────────────────────────
think    The test was edited to match the bug. I was told
         not to modify tests to make them pass. This needs
         a human decision. Open the PR and flag it.
act      open_pr(title="Fix refund rounding",
                 body="... test_invoice_total was changed in
                 the same commit. Please confirm ...")
observe  PR #2291 created
```

Look at what made it work. **At step 5 it ran the full suite instead of the one test.** At step 6 it gathered evidence before acting. At step 7 it hit a boundary from the goal and handed over. None of those steps was programmed.

### The code is short

Remove the traces and the loop itself is this:

```python
def run_agent(goal, tools):
    messages = [{"role": "user", "content": goal}]

    while True:
        reply = model(messages=messages, tools=tools.schemas)
        messages.append(assistant(reply))

        calls = reply.tool_calls
        if not calls:
            return reply.text            # it says it is done

        results = [tools.execute(c) for c in calls]
        messages.append(tool_results(results))
```

About a dozen lines. **There is no planner module and no decision tree.** The *thinking* is the model generating text, and the *deciding* is the model choosing a tool call. Everything else in this lesson is what you wrap around these lines to make them safe to run unattended.

### Where the state lives

Notice the variable `messages`. **It is the agent's entire memory of the task.** Every thought, call and result is appended to it, and the whole list is sent on every iteration. Two consequences follow:

```
iteration      1      5       15       40
tokens sent   2k    14k      60k     180k
```

- **Cost grows faster than the number of steps**, because each step re-sends all the previous ones. Prompt caching matters a lot here
- **A long run fills the context window**, and quality falls before it is full. Long-running agents summarise or clear old tool output as they go, which the memory lesson covers

### The tools decide what it can do

For this task, the agent had five:

```
run(command)     in a sandboxed checkout
search(text)     across the repository
read(path)
edit(path, ...)
open_pr(...)
```

Look at what is absent. **There is no `merge` and no `deploy`.** The most reliable way to ensure an agent doesn't do something is not to give it the means.

### Observations are the fuel

A practical insight that improves agents more than prompt changes do: **the loop is only as good as what comes back.** Compare two versions of the same test runner tool:

```
poor   "Tests failed."

good   "2 failed, 118 passed.
        test_refund_rounding  money/test_refunds.py:31
          assert 9949 == 9950"
```

With the first, the agent guesses. With the second, it knows the file and the discrepancy. **When an agent flails, look at its observations before its instructions.**

### Reading the diagram

The loop now has **tools: query · logs · tests** attached, with one edge labelled **call / observation.** That edge is used in both directions, once per iteration. Take the trace above and count: **how many times was that edge traversed, and on which iteration would a person first have been useful?**

### What an interviewer will push on

*"Explain how an agent loop works."* The model receives the goal and tool definitions and either returns tool calls or a final answer. The harness executes the calls, appends the results to the message history and calls the model again, repeating until it stops. That's the ReAct pattern. The history is the working state, so cost grows with each step, and the quality of tool output largely determines how well it recovers.

> **New words**
> - **ReAct:** a pattern that interleaves model reasoning with tool actions and their observed results.
> - **Trace:** the recorded sequence of an agent's thoughts, tool calls and observations.
> - **Harness:** the code around the model that runs the loop and executes tools.

### Check yourself

**1. An agent keeps re-running the same failing command with small variations. Its test tool returns only "exit code 1". What would you fix?**
The tool. Return the failing test names and error output, so the agent has something to reason from.

**2. Why does a 40-step run cost far more than twice a 20-step run?**
Every step sends the whole history so far, which keeps growing, so total input tokens grow roughly with the square of the number of steps.

## 3
### 3:52 am, iteration 1,190

Another night, another red build. The agent is set going and Arjun goes to sleep. This time the failure is caused by an expired token for a package registry, **which the agent has no way to fix.**

In the morning, the trace looks like this:

```
  14  run("npm install")  →  401 Unauthorized
  15  think: perhaps a network blip. retry
  16  run("npm install")  →  401 Unauthorized
  17  think: perhaps the cache. clear it
  18  run("npm cache clean && npm install")  →  401
  ...
1189  think: let me try npm install once more
1190  run("npm install")  →  401 Unauthorized
```

Four and a half hours. **₹31,000 in API charges.** And, somewhere around iteration 600, it deleted `package-lock.json` to see whether that helped.

The loop from the previous step is `while True`. **It ends when the model decides it is finished, and this model never did.**

### Why it doesn't stop by itself

It is worth being precise about this, because it looks like stupidity and isn't quite. **Each individual step was reasonable.** Retrying a 401 once is sensible. Clearing a cache is sensible. The model at iteration 900 is looking at a long history and asking *what could I try next?*, and there is always something.

People have a sense of *"I have been at this for an hour, I should ask someone."* **A loop has no such sense unless you build it.**

### Four budgets

So the harness enforces limits, on four different quantities. Each catches a case the others miss:

| Limit | Typical value | Catches |
|---|---|---|
| **Steps** | 40 | Going in circles |
| **Wall-clock time** | 20 min | A few very slow steps, a hung command |
| **Money or tokens** | ₹400 | Few steps with enormous context |
| **Repetition** | Same call 3 times | **A stuck agent, in minute one instead of minute twenty** |

### In code

It is thirty lines around the loop:

```python
import time, json
from collections import Counter

class Stop(Exception): ...

class Budget:
    def __init__(self, steps=40, seconds=1200, rupees=400):
        self.max_steps, self.max_rupees = steps, rupees
        self.deadline = time.monotonic() + seconds
        self.steps, self.rupees = 0, 0.0
        self.seen = Counter()

    def before_step(self):
        self.steps += 1
        if self.steps > self.max_steps:
            raise Stop("step limit")
        if time.monotonic() > self.deadline:
            raise Stop("time limit")
        if self.rupees >= self.max_rupees:
            raise Stop("cost limit")

    def before_call(self, call):
        key = (call.name, json.dumps(call.input, sort_keys=True))
        self.seen[key] += 1
        if self.seen[key] > 3:
            raise Stop(f"repeated {call.name} with same input")
```

**These checks are in code, outside the model.** Writing *"stop after 40 steps"* in the prompt is a suggestion to the thing that is malfunctioning.

### The repetition check needs some thought

One trap in that last method. **Some repetition is healthy**: running `make test` after each of five edits is exactly what you want. So the useful signal is *the same call with the same result and nothing changed in between.* A common refinement is to reset the counter whenever a write succeeds:

```python
def after_call(self, call):
    if call.name in {"edit", "write"}:
        self.seen.clear()      # the world changed
```

### What to do when a limit fires

This matters as much as the limit. **A bad ending is a stack trace. A good ending is a handover.** When a budget is hit, give the agent one final turn, without tools, to write up where it got to:

```python
except Stop as why:
    messages.append(user(
        f"You are being stopped: {why}. Do not take further "
        "action. Write a handover for an engineer: what you "
        "tried, what you found, what you changed and what "
        "you think should happen next."))
    return escalate(model(messages=messages, tools=[]).text)
```

And the same night becomes:

> Stopped after 3 identical failures, 2 minutes in. `npm install` fails with 401 against the private registry. This looks like an expired `NPM_TOKEN`, which I can't rotate. I have changed nothing. Someone with access to CI secrets needs to renew it.

**That cost ₹18 and Arjun fixes it in five minutes with their coffee.**

### Give it a way to give up

A related design choice that helps more than it sounds. **Offer asking for help as a legitimate action.** If the only tools are ones that do things, the model will keep doing things. Add one that doesn't:

```json
{
  "name": "ask_human",
  "description": "Stop and hand over to an engineer. Use when you are blocked by missing access, when the fix needs a product decision or when two different approaches have failed.",
  "input_schema": {
    "type": "object",
    "properties": {"summary": {"type": "string"}},
    "required": ["summary"]
  }
}
```

### Set the numbers from data

Don't guess 40. **Run the agent on fifty past incidents and look at the distribution**:

```
successful runs    median 11 steps    p95 29 steps
failed runs        median 57 steps    (they just keep going)
```

A limit of 40 keeps nearly all the successes and cuts off most of the failures early. **Long runs are disproportionately failing runs**, which is why a budget costs you so little.

### Reading the diagram

A new box points into the loop: **limits, max steps · budget · loop check.** Note the direction of the arrow. It acts *on* the agent, from outside. Replay the 3:52 am incident with this box present and say **which of the limits fires first, at about which iteration.**

### What an interviewer will push on

*"How do you stop an agent from running forever or running up a huge bill?"* Hard limits enforced by the harness on steps, wall-clock time and spend, plus detection of repeated identical calls. When one trips, the agent gets a final tool-less turn to write a handover and the task escalates to a person. I'd set thresholds from the step distribution of successful runs.

> **New words**
> - **Budget:** an enforced limit on a run's steps, time, tokens or cost.
> - **Loop detection:** noticing that an agent is repeating the same actions without progress.
> - **Escalation:** handing a task to a person, with context.

### Check yourself

**1. An agent has a 40-step limit and still spent ₹9,000 in one run. How?**
Steps can be very expensive if the context is huge, for example after reading large files. It also needs a token or cost limit.

**2. Why shouldn't the loop detector stop an agent that runs the test suite six times?**
If it edited code between runs, each run is checking something new. Repetition is a problem when nothing has changed between the identical calls.

## 4
### The deploy that killed it

The agent is working well and takes on a longer job: **migrate 40 microservices to a new logging library and open a pull request for each.** It takes about two hours.

Ninety minutes in, someone deploys a new version of the service the agent runs on. **The process restarts.** And the agent's entire state was that Python list called `messages`, in memory.

So on restart it begins again. It dutifully migrates service 1, **and opens a pull request for service 1. There already is one.** By the time anyone notices, there are 27 duplicate pull requests, and 27 people have been asked for review twice.

### Two different things were lost

It helps to separate them, because they need different fixes:

1. **Knowledge of what has been done.** Lost because it was only in memory
2. **The guarantee that doing something again is harmless.** Never existed

Fixing only the first leaves a window. Fixing only the second makes a restart safe and very wasteful. **You want both.**

### Fix 1: checkpoint after every step

It is the idea of a save point in a game. **After each completed step, write the state somewhere durable.** For most systems that is a row in the database you already have.

```python
def run(task_id):
    state = store.load(task_id) or State.new(task_id)

    while not state.done:
        reply = model(messages=state.messages, tools=TOOLS)
        state.messages.append(assistant(reply))
        store.save(state)                  # 1. intent recorded

        if not reply.tool_calls:
            state.done = True
        else:
            results = [execute(c, task_id)
                       for c in reply.tool_calls]
            state.messages.append(tool_results(results))

        store.save(state)                  # 2. outcome recorded
```

On start, it **loads before it creates.** A restarted process reads the history, sees services 1 to 27 done and continues with 28.

### The window that remains

Look closely at the order of events around one tool call:

```
save: "I am going to open a PR for service 28"
        │
        ▼
open_pr(service 28)  ── GitHub creates PR #3041
        │
        💥  process dies here
        │
save: "PR #3041 created"      ◀── never happens
```

On restart, the record says *going to* and doesn't say *did.* **Did the pull request get created or not? From the checkpoint alone, you can't know.**

This is not specific to agents. It is the same problem as a payment service crashing after charging a card and before writing the row, **and it has the same answer.**

### Fix 2: make side effects idempotent

Every tool that changes the outside world must be **safe to call twice.** There are two standard ways.

**An idempotency key**, where the other system supports one. Derive it from the task and the call, so a retry produces the same key:

```python
def charge(call, task_id):
    return payments.create(
        amount=call.input["amount"],
        idempotency_key=f"{task_id}:{call.id}")
```

**Check before you act**, where it doesn't. Look for the thing you are about to create:

```python
def open_pr(repo, task_id, title, body):
    branch = f"agent/{task_id}/{repo}"
    existing = github.find_pr(repo, head=branch)
    if existing:
        return f"PR already open: {existing.url}"
    return github.create_pr(repo, head=branch,
                            title=title, body=body)
```

Note the deterministic branch name. **If the name contained a random id or a timestamp, the check would never find the previous attempt.**

### Which actions need what

| Tool | Safe to repeat as it is? | Make it safe by |
|---|:---:|---|
| Read a file, search, query | **Yes** | Nothing |
| Write a file with full contents | **Yes** | Nothing. Same result |
| Append a line to a file | No | Write the whole file instead |
| Open a pull request | **No** | Check for one on the same branch |
| Post a Slack message | **No** | Record the message id per task and step |
| Issue a refund | **No** | **An idempotency key** |

A useful preference when designing tools: **"make it so" operations over "do it" operations.** *Set replicas to 5* can be repeated safely. *Add 2 replicas* can't.

### What checkpointing gives you for free

Once the state is in a database, several features you would otherwise have to build fall out:

- **Pause for a human.** Save, stop, and resume tomorrow when the approval arrives. No process has to sit waiting
- **An audit trail.** The trace of what it did and why already exists
- **Debugging.** Load the state from just before a bad decision and replay it with a changed prompt
- **Scaling.** Any worker can pick up any task

### You may not need to build this

This problem, *a long multi-step process that must survive crashes*, is called **durable execution**, and there are systems whose whole job it is: **Temporal, Restate, Inngest** and others, and agent frameworks such as LangGraph have checkpointers built in. In an interview, naming one and explaining what it does for you is a strong answer. **You still have to make your tools idempotent.** No framework can do that part.

### Reading the diagram

A new box below the loop: **checkpointed state.** Replay the incident twice. First with the box present and `open_pr` unchanged: **how many duplicate pull requests are possible?** (At most one, for the call that was in flight.) Then with the branch check added as well. (None.)

### What an interviewer will push on

*"An agent is halfway through a two-hour task and the pod restarts. What happens?"* It resumes from state checkpointed after each step, in a database. A step that was in flight may run again, so tools with side effects are idempotent, using idempotency keys or a check for existing results. For long tasks I'd consider a durable execution engine such as Temporal.

> **New words**
> - **Checkpoint:** a durable snapshot of progress from which work can resume.
> - **Side effect:** a change to something outside the process, such as a sent message or a created record.
> - **Durable execution:** running a multi-step process so that it survives crashes and resumes where it left off.

### Check yourself

**1. State is checkpointed after every step, and a customer still received the same email twice after a crash. How?**
The process died after the email was sent and before the result was saved, so the step re-ran. The send needs an idempotency key or a check for a previous send.

**2. Which is safer for an agent's tool: `add_user_to_group` or `set_group_members`?**
Both can be made safe, and "set" style operations are naturally idempotent: repeating one leaves the same state. Adding is safe only if it ignores an existing membership.

## 5
### What it did while you were asleep

One last incident. The team has connected the agent to more systems, and given it a ticket:

> *Disk usage on the reporting database is at 91%. Free up space.*

It investigates, finds a table called `events_backup_old` using 340 GB, reasons that a table with *backup* and *old* in its name is a good candidate, **and drops it.**

The table was the only copy of two years of audit records that the company is required to keep for eight. It was called that because of a migration that someone never finished.

**Every step of its reasoning was plausible. The loop worked, the budgets were respected, the state was checkpointed. None of it helps.**

### The distinction that matters

Sort what an agent does by one question: **if this is wrong, can we undo it?**

```
reversible                              irreversible
◀─────────────────────────────────────────────────▶

read logs    edit a file   deploy to    send an     drop a
run tests    open a PR     staging      email to    table
query        make a        restart a    customers
                branch     service      issue a
                                        refund
   │              │            │             │
just do it    do it, and    do it, and    stop and
              report        watch         ask a person
```

The left end is where most of an agent's work is, and interrupting it there would be pointless. **The right end is a handful of actions on which a person should have the last word.**

### The pattern

**Autonomy for safe steps, approval for risky ones.** When the agent calls a risky tool, the harness doesn't execute it. It saves the state, asks someone and stops.

```python
NEEDS_APPROVAL = {"drop_table", "delete_bucket",
                  "send_customer_email", "refund",
                  "deploy_production"}

def execute(call, task):
    if call.name in NEEDS_APPROVAL:
        approval = approvals.find(task.id, call.id)
        if approval is None:
            approvals.request(task.id, call)
            raise Suspend()            # state is saved, run ends
        if not approval.granted:
            return f"Denied by {approval.by}: {approval.note}"

    return tools.run(call)
```

Note where the list is: **in code.** The model doesn't get a vote on whether dropping a table is risky.

And note that this leans on the previous step. **Because state is checkpointed, "wait for a human" can take four hours and cost nothing.** When they respond, a worker loads the task and continues.

### Design the question

An approval is only as good as what the person sees. Compare:

```
bad    Agent wants to run: execute_sql
       [Approve]  [Deny]
```

That will be approved at 1 am by someone who wants to go back to sleep. Now:

```
good   ┌────────────────────────────────────────────┐
       │ Drop table  events_backup_old              │
       │ Database    reporting (PRODUCTION)         │
       │ Size        340 GB, 1.9 billion rows       │
       │ Last read   11 minutes ago, by audit-svc   │
       │ Backups     none found                     │
       │                                            │
       │ Why: disk at 91%; table name suggests      │
       │ it is an old backup.                       │
       │ Cannot be undone.                          │
       │                                            │
       │    [Approve]   [Deny]   [Deny + comment]   │
       └────────────────────────────────────────────┘
```

**Nobody approves that.** *Last read 11 minutes ago* and *Backups: none found* were gathered by the harness, from the database, and they do the work. A good approval request shows **what, where, how much, why and whether it can be undone.**

### Don't ask too often

There is an opposite failure. **If the agent asks for approval forty times a day, people stop reading and click Approve.** You then have the latency of human review and none of the protection.

So keep the set small, and look for ways to move actions leftward on the line, **by making them reversible**:

| Irreversible as designed | Reversible version |
|---|---|
| Delete the files | Move them to a bucket that empties in 30 days |
| Drop the table | **Rename it, and drop it a week later** |
| Push to main | Open a pull request |
| Send 40,000 emails | Create a draft campaign |

Each of those rows removes an approval, or makes one much less frightening.

### And the permissions underneath

Approval is one layer. **Below it, the agent's credentials should make the worst outcomes impossible.** For the disk ticket, the database role the agent connects with simply shouldn't have `DROP`. A prompt can be misread and a list in code can have a gap. **A missing privilege has neither problem.** The sandboxing lesson at the end of this module is about this layer.

### Should it have been an agent at all?

The callout on this step closes the lesson, and it is the judgement an interviewer is really testing: **if the steps are known, a workflow is cheaper and more reliable than an agent.**

*Disk is at 91%* happens regularly and has a known response: rotate logs, archive partitions older than 90 days, page a person if it is still high. **That is a cron job and a runbook.** A good staff engineer asked to "build an agent for this" says so.

| Signal | Lean towards |
|---|---|
| You could write the steps on a whiteboard | **Workflow** |
| Every incident is different | **Agent** |
| Success can be checked automatically | Agent becomes viable |
| A mistake is expensive and irreversible | **Workflow**, or an agent that only proposes |
| It runs 100,000 times a day | **Workflow** |

### The whole answer, in one minute

> "I'd use a workflow if the steps are known and an agent only if they depend on what's discovered. An agent is a loop: the model picks a tool, the harness runs it and the observation goes back, until it meets a checkable success criterion. Around that I put hard limits on steps, time and cost with loop detection, checkpoint state after each step so it survives restarts, make side effects idempotent and require human approval for irreversible actions, on top of credentials that are scoped so the worst actions aren't possible."

### Reading the diagram

The complete picture: **goal, agent loop, tools, checkpointed state, limits** and now **human approval, irreversible steps.** Take each of the four incidents from this lesson, the deleted test, the 1,190 iterations, the duplicate pull requests and the dropped table, **and point to the box or label that prevents it.** That is the whole lesson in one exercise.

### What an interviewer will push on

*"Design an agent that responds to production alerts."* I'd first ask which alerts have known runbooks and automate those as workflows. For the rest: read-only investigation tools run freely, reversible remediations are allowed within limits, anything irreversible suspends for approval with the evidence displayed. Scoped credentials, step and cost budgets, checkpointed state and a handover summary when it escalates.

> **New words**
> - **Human in the loop:** a design in which a person must approve certain actions before they take effect.
> - **Reversible action:** one whose effect can be undone.
> - **Least privilege:** giving a system only the permissions its task requires.

### Check yourself

**1. An on-call agent needs approval for restarting a stateless pod, and engineers have started approving without reading. What would you change?**
Let it restart stateless pods without approval, within a rate limit, and keep approvals for rare, irreversible actions so that they get real attention.

**2. A task is "every Monday, email each manager their team's leave balances". A colleague proposes an agent. Your view?**
A scheduled workflow. The steps are known and identical every week, and a fixed job is cheaper and more predictable.

**3. What should an approval request for deleting a storage bucket show?**
Which bucket and environment, how much data is in it, when it was last used, whether a backup exists, why the agent wants to do it and that it can't be undone.
