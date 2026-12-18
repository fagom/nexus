## 1
### Plan: write it down

Think of **packing for a month-long trek**. If you pack by memory, you'll get the heavy items right, then reach the trailhead and discover there's no torch. Experienced trekkers write a **list**, and as they pack, they tick items off. The list doesn't make them smarter; it makes sure nothing falls through the gap between *deciding* and *doing*, and it lets a friend glance at it and say "you've forgotten the first-aid kit". Language models working on long tasks have the same weakness: with no written plan, they drift, repeat steps, or declare victory with half the work undone. A **todo list** the agent writes and updates gives it, and you, an explicit record of what the work consists of.

The caption: *"`TodoListMiddleware` adds `write_todos` and a `todos` state key."* The picture shows one box: `task`.

### Adding the planning tool

In the pinned version, a deep agent doesn't include the planner by default; you add it as **middleware** (the agents lesson's hook mechanism):

```python
import nexus_lab
from deepagents import create_deep_agent
from langchain.agents.middleware import TodoListMiddleware

agent = create_deep_agent(model=model, middleware=[TodoListMiddleware()])
```

`TodoListMiddleware` does two things:

1. It adds a tool, **`write_todos`**, to the model's toolbox. Our check listed the tools with the middleware in place: `delete, edit_file, execute, glob, grep, ls, read_file, task, write_file, write_todos`
2. It adds a **`todos` key to the state**, where the list lives. After a run the result has `files`, `messages` and `todos`

The tool's own description tells the model *when* a list is worthwhile: complex multi-step tasks, yes; a trivial request that takes fewer than three steps, no. Planning costs tokens, so a good agent doesn't plan "what's 2 + 2".

### What a todo looks like

Each item is a tiny dictionary:

```python
{"content": "gather", "status": "in_progress"}
```

| Field | Meaning |
|---|---|
| `content` | A short description of the step ("gather the sales figures") |
| `status` | One of **`pending`** (not started), **`in_progress`** (being worked on now), **`completed`** (done) |

Only those three statuses are allowed. If the model writes a different one, such as `"done"`, the tool rejects it. In our test the tool message was an error ("Error invoking tool 'write_todos' ... " with the validation details), the model saw it, and could correct itself. Strict values mean your code can reliably count what's open.

### A scripted plan, step by step

The lab builds a tiny deterministic run with a scripted model: three steps named `gather`, `analyse`, `report`:

```python
def todos(*statuses):
    return {"tool": "write_todos", "args": {"todos": [
        {"content": name, "status": s} for name, s in zip(["gather", "analyse", "report"], statuses)]}}

model = nexus_lab.model([
    todos("in_progress", "pending", "pending"),      # first write: start on the first item
    todos("completed", "completed", "in_progress"),  # second write: two done, one in progress
    "Draft ready.",                                  # final answer
])
state = create_deep_agent(model=model, middleware=[TodoListMiddleware()]).invoke(
    {"messages": [("user", "Write the report")]})

print([m.type for m in state["messages"]])
# ['human', 'ai', 'tool', 'ai', 'tool', 'ai']
print(state["todos"])
# [{'content': 'gather', 'status': 'completed'}, {'content': 'analyse', 'status': 'completed'}, {'content': 'report', 'status': 'in_progress'}]
```

Read it as a story:

| # | Message | What it means |
|---|---|---|
| 1 | human | "Write the report" |
| 2 | ai | Calls `write_todos` with the three items: `gather` in progress, others pending |
| 3 | tool | "Updated todo list to [...]" (the tool confirms what it stored) |
| 4 | ai | Second `write_todos`: gather and analyse **completed**, report **in progress** |
| 5 | tool | Confirmation again |
| 6 | ai | "Draft ready." |

Now look at the final `todos`: **`report` is still `in_progress`**. The agent *said* "Draft ready." but its own list says the last item wasn't marked complete. That gap between what an agent **claims** and what its **state shows** is the heart of step 3.

### Why a written plan helps

| Benefit | How |
|---|---|
| **Fewer forgotten parts** | The list is re-read on every model call (it's in the context), so the model keeps seeing what remains |
| **Less repetition** | "gather: completed" tells the model not to gather again |
| **Visible progress** | A UI can show a checklist filling in, which is far more reassuring than a spinner |
| **Debuggability** | Reviewing a failed run, you can see what the agent *intended* and where it stopped |
| **Steering** | A person can read the plan early (via streaming) and correct it before work is wasted |
| **A hook for checks** | Code can inspect `todos` to verify completeness (step 3) |

### What makes a good plan

Plans written by models are helpful when items are:

- **Concrete and checkable**: "extract the three refund-policy clauses" rather than "understand refunds"
- **Ordered by dependency**: gathering before analysing, analysing before reporting
- **Small enough** to complete in a few model steps each
- **Few**: 3 to 8 items; a 40-item plan is noise
- **Revisable**: the first plan is a guess, so the agent should add, remove or reorder items as it learns more

You can steer this in the system prompt: "For research tasks, plan the sub-questions first. After each step update the plan. Do not mark an item completed until its output has been saved to a file."

### Planning versus the other two kinds of structure

| | Todo list (this lesson) | Graph (LangGraph) | Subagent delegation (lesson 4) |
|---|---|---|---|
| Who decides the steps | The **model**, at run time | **You**, at design time | The model, per task |
| Enforced by code | No (advisory, but inspectable) | Yes (edges decide) | Partly |
| Flexibility | High | Low to medium | High |
| Best for | Open-ended work whose shape varies | Known procedures | Parallel or isolated sub-jobs |

A todo list is **a plan the model keeps**, not a mechanism that forces it to follow the plan; that's why step 3 adds checks.

### Reading the diagram

One box: `task`. **The task arrives, and the very first thing a planning agent does is turn it into a list of smaller jobs and write it down, before doing any of them.** Say which three statuses a todo can have, and what our lab run's final list showed about `report`.

### What an interviewer will push on

*"Why give an agent a todo list?"* "It keeps the plan visible in the context on every call, reducing forgotten parts and repetition, gives users a progress view, and gives developers and code a record of what the agent intended; it matters for long tasks, and for trivial requests the agent should skip it."

*"How is a todo list in a deep agent different from a LangGraph graph?"* "The graph's structure is fixed by me and enforced by edges, whereas the todo list is written by the model at run time and is advisory, so it's flexible for open-ended work, but I verify it in code if completeness matters."

> **New words**
> - **Todo list:** the agent's written plan.
> - **`write_todos`:** the tool that replaces the plan.
> - **`TodoListMiddleware`:** adds the tool and the `todos` state key.
> - **`pending` / `in_progress` / `completed`:** the three item statuses.
> - **`todos` (state key):** where the current plan is stored.
> - **Advisory plan:** a plan the model keeps but is not forced to follow.
> - **Decomposition:** splitting a task into smaller steps.
> - **Checkable item:** a step whose completion can be verified.

### Check yourself

**1. Which three statuses may a todo have?**
`pending`, `in_progress` and `completed`.

**2. In our scripted run, which item was not completed at the end?**
`report`, which was still `in_progress`.

## 2
### Update: mark progress

The caption: *"Each call replaces the list with new statuses."* The picture adds `todos` and `work`: `task → todos → work`.

### `write_todos` replaces the whole list

An important detail of the tool: **each call to `write_todos` sends the complete list again**, and that new list **replaces** the old one. There's no "tick item 2" command. To mark progress, the model re-sends all items with updated statuses:

```
call 1:  gather (in_progress)   analyse (pending)     report (pending)
call 2:  gather (completed)     analyse (completed)   report (in_progress)
```

The state key `todos` always holds the latest version. Our streamed `updates` for the first call showed the planning node's output: `[('gather', 'in_progress'), ('analyse', 'pending'), ('report', 'pending')]`, written by the `tools` node.

Whole-list replacement has consequences:

| Consequence | Meaning |
|---|---|
| **Simple and robust** | No ids to track; the list is always self-consistent |
| **The model can rewrite the plan freely** | Add a step, drop one, reorder, rename: all in one call |
| **It can also lose items by accident** | If it re-sends only two of three, the third silently disappears: so checks should compare against the plan you expect |
| **Costs tokens** | A 6-item list re-sent after every step is a few hundred tokens each time; fine, but one more reason to keep lists short |
| **`todos` is a replace-style key** | Contrast with `messages`, which appends via a reducer |

### The rhythm of a well-behaved agent

The working pattern looks like this:

1. **Plan**: write the list; mark the first item `in_progress`
2. **Work**: use tools (search, read files, write notes) for that item
3. **Update**: call `write_todos` with that item `completed` and the next `in_progress`
4. **Repeat** until nothing is pending
5. **Finish**: final answer, with every item `completed`

Two good habits to prompt for: keep **exactly one** item `in_progress` at a time (it shows where the agent is, and a UI can highlight it), and **update immediately** when an item is finished rather than batching updates at the end (batched updates make the list useless during the run, and lose progress if the run is cut short).

### Watching the plan change

Streaming (the LangGraph module) turns the list into a live checklist:

```python
agent = create_deep_agent(model=model, middleware=[TodoListMiddleware()])
for event in agent.stream({"messages": [("user", "Write the report")]}, stream_mode="updates"):
    for node, update in event.items():
        if isinstance(update, dict) and "todos" in update:
            print([(t["content"], t["status"]) for t in update["todos"]])
# [('gather', 'in_progress'), ('analyse', 'pending'), ('report', 'pending')]
# [('gather', 'completed'), ('analyse', 'completed'), ('report', 'in_progress')]
```

Each `write_todos` call produces one update carrying the new list. A front end renders icons by status (☐ pending, ▶ in progress, ☑ completed) and the user watches the report take shape. Streaming the list also lets a **person intervene early**: if the plan leaves out the legal review, they see it in the first second, not after ten minutes of work.

### When plans change, and when they shouldn't

A plan is a hypothesis. Reality intrudes: the data source is empty, a document is missing, the user's request had a hidden second part. Good agents **revise the plan visibly**: add a "find another source" item, mark the dead end completed with a note, or reorder. Bad agents silently abandon items. Prompt for the first behaviour: "If the plan changes, update the list *before* continuing and keep completed items in it for the record."

Counter-signals worth watching in traces:

| Signal | Likely cause |
|---|---|
| The same item flips `in_progress` → `pending` → `in_progress` repeatedly | The agent is stuck in a loop on that step |
| The list is rewritten from scratch several times | The task wasn't understood; the first step should have been to clarify |
| 20+ items | Over-decomposition; ask for coarser steps |
| Never calls `write_todos` on a long task | The prompt doesn't encourage planning, or the model isn't suited to it |
| All items `completed` at once in the final call | Updates were batched at the end; the plan gave no guidance during the work |

### Plans and context cost

The list is part of the context on every call: a 6-item list with short entries is perhaps 100 tokens, trivial. But completed work **elsewhere in the transcript** is the bigger cost, which is why planning pairs with **files** (lesson 3, bulky results go to disk) and **subagents** (lesson 4, a long sub-investigation returns only its summary). The three features support each other: the plan says *what*, files hold *the material*, subagents do *the detail*.

### Tuning it

You can influence planning behaviour:

- **System prompt**: when to plan ("for any task with more than three steps"), how detailed, when to update, what counts as completed
- **`TodoListMiddleware` options**: its prompts can be customised in versions that expose them (check your installed version's arguments), e.g. to change the guidance given to the model
- **Model choice**: stronger models plan and track more reliably; a small model may forget to update statuses, which is exactly why step 3's verification exists

### Reading the diagram

Three boxes: `task`, `todos` and `work`. **The plan sits between the request and the actual work, and the arrow from the work back to the plan is the update: finished steps are ticked and the next one is started, again and again.** Say what a `write_todos` call replaces, and what could go wrong when the model re-sends only some of the items.

### What an interviewer will push on

*"How does an agent update its plan?"* "It calls `write_todos` again with the complete list and new statuses; the call replaces the stored list rather than patching it, so the model can also add, remove or reorder steps, which is flexible but means an accidentally dropped item vanishes unless I verify the list in code."

*"What does a healthy plan trace look like?"* "A short, concrete list written early, exactly one item in progress at a time, updates immediately after each step, visible revisions when reality changes, and everything completed at the end; repeated rewrites, flip-flopping items or one giant update at the end are red flags."

> **New words**
> - **Whole-list replacement:** each call sends the full list.
> - **Status transition:** a move such as `pending` → `in_progress`.
> - **Live checklist:** the plan shown updating as work proceeds.
> - **Batched update:** updating many items late, in one call.
> - **Revision:** a visible change to the plan.
> - **Over-decomposition:** splitting into too many tiny steps.
> - **Trace signal:** a pattern in a run that hints at a problem.
> - **Replace-style key:** a state key whose new value overwrites the old.

### Check yourself

**1. Does `write_todos` change one item or send the whole list?**
It sends the whole list, which replaces the previous one.

**2. How many items should be `in_progress` at once, ideally?**
Exactly one, so the current step is clear.

## 3
### Verify: trust the state, check the work

The caption: *"Code can refuse an answer while items are open."* The picture's last box: `done`.

### The agent said "done"; was it?

In our scripted run, the final message read "Draft ready." Yet the saved plan showed `report` still `in_progress`. In real runs, such mismatches come from many sources: the model forgot to update the list, ran out of steps, hit an error on the last item and glossed over it, or was simply overconfident. If you only look at the final message, you'd ship an unfinished job. If you **also look at the state**, you can tell.

This is a theme worth remembering: **the model's words are a claim; the state is evidence.** Anything that matters should be verified from the state or from the outside world, not from the model's own report.

### Two small checks in code

The lab's task asks for two helpers:

```python
def open_items(state):
    return [t["content"] for t in state.get("todos", []) if t["status"] != "completed"]

def answer(state):
    left = open_items(state)
    return f"unfinished: {', '.join(left)}" if left else state["messages"][-1].content
```

`open_items` returns the content of every todo **not** completed (anything pending or in progress). `answer` returns the agent's final message **only if nothing is open**; otherwise it returns `"unfinished: ..."` naming what's left. Applied to our run:

```python
print(open_items(state))                       # ['report']
print(answer(state))                           # unfinished: report

done = {**state, "todos": [{"content": "x", "status": "completed"}]}
print(answer(done))                            # Draft ready.
print(open_items({"messages": []}))            # []     no todos at all: nothing is open
```

Details to notice:

| Detail | Why it matters |
|---|---|
| `state.get("todos", [])` | A run that never planned has no `todos` key; the default avoids a `KeyError` |
| `!= "completed"` rather than `in ("pending", "in_progress")` | Safer: any unknown status counts as open |
| The helper takes the **state**, not the text | You inspect structured data, never parse prose |
| A run with **no plan** is treated as "nothing open" | Fine for trivial tasks; for tasks that *must* plan, also require that `todos` exists |

### What to do when items are open

Refusing to show the answer is the beginning, not the end. Options, from simple to robust:

1. **Show an honest status**: "The agent stopped with 1 item unfinished (report)", with the partial work. Better than a confident wrong answer
2. **Nudge and continue**: invoke the agent again on the same thread with a message such as "These items are not completed: report. Finish them or explain why they can't be done." (needs a checkpointer; the thread continues from the saved state)
3. **Enforce in the loop** with middleware: an `after_model` hook that, when the model tries to finish with open todos, sends it back for another step (with a cap on retries so it can't loop forever)
4. **Escalate** to a person (an interrupt) when repeated nudges fail
5. **Fail the task** in your system and alert, if the job was important and unattended

Every one of these needs a **budget**: nudging forever is just a new infinite loop.

### Verify the work, not just the list

A checked-off list can still hide poor work: the agent may mark `gather` completed after finding nothing. Layers of verification, from cheap to thorough:

| Check | Example |
|---|---|
| **Plan complete** | No open todos (this lesson) |
| **Artefacts exist** | The files the task required are in `state["files"]` (e.g. `/report.md`), and not empty |
| **Structure** | The report has the required sections; numbers parse; a JSON output validates against its schema |
| **Evidence** | Every claim cites a source from the saved research notes |
| **Rules** | Word count, banned phrases, units present, no placeholder text such as "TODO" |
| **A second look** | A reviewer subagent or a different model grades the draft against a rubric |
| **A human** | Sampling, or review of the important ones |

Many of these are plain Python over the result: `"/report.md" in state["files"]` is one line and catches a whole class of failures (the agent *said* it wrote the report but never did).

```python
def verify(state):
    problems = []
    open_ = open_items(state)
    if open_:
        problems.append(f"open items: {', '.join(open_)}")
    report = state.get("files", {}).get("/report.md")
    if not report or not report["content"].strip():
        problems.append("report.md is missing or empty")
    return problems          # an empty list means it passed
```

### Evaluating planning behaviour

Add the plan to your eval set (the observability module):

- **Completion rate**: the fraction of runs ending with all items completed
- **Plan quality**: do the items cover the request's parts (a rubric or model grader)
- **Honesty**: when the plan *couldn't* be completed (a source was missing), did the agent say so, or claim success? Include such cases deliberately
- **Efficiency**: number of `write_todos` calls and total steps per task
- **Cost**: tokens and ₹ per completed task, with and without planning, since planning should *pay for itself* on long tasks and be skipped on short ones

Run the same tasks with and without `TodoListMiddleware` and compare completion and cost; don't assume planning helps every workload.

### Putting the module's tools together so far

| Tool | Answers the question |
|---|---|
| **Todos** | *What is the work?* |
| **Files** (next lesson) | *Where is the material and the result?* |
| **Subagents** | *Who does the detailed work, in a clean context?* |
| **Interrupts** | *Who must approve before the world changes?* |
| **Verification code** | *Did it really finish, and is the result acceptable?* |

### The whole answer, in one minute

> "A deep agent can plan by adding `TodoListMiddleware`, which gives the model a `write_todos` tool and a `todos` key in the state. Each item has content and one of three statuses, pending, in_progress or completed, and each call replaces the whole list, so the model can update progress and also revise the plan. The list stays in context so the model keeps seeing what's left, a UI can stream it as a live checklist, and developers can read the intended steps in a trace. Because the plan is advisory, I never trust the final message alone: I inspect the state, refusing to present an answer while any todo isn't completed, checking that required files exist and validate, and when something is open I show an honest status, nudge the agent to continue with a retry budget, or escalate to a person. I evaluate completion, plan quality, honesty on impossible tasks and cost, and only plan for tasks long enough to repay the overhead."

### Reading the diagram

Four boxes: `task`, `todos`, `work` and `done`. **The `done` box should be reached only when the list in the `todos` box says every item is completed and the checks on the work have passed; the agent announcing it is finished doesn't open that door.** Say what `answer(state)` returned for our run and why.

### What an interviewer will push on

*"How do you know a long-running agent actually finished the job?"* "I don't rely on its final message; I check the state: all todos completed, required artefacts present and valid, claims backed by saved evidence, and for important jobs a reviewer or sample check, and if something is open I show an honest status or nudge it with a limited retry budget."

*"Does adding a todo list always improve results?"* "No. It adds tokens and steps, so I measure completion rate and cost with and without it on representative tasks; it tends to help long, multi-part work and is wasted on short requests, which the agent should handle without planning."

> **New words**
> - **Claim versus evidence:** what the model says versus what the state shows.
> - **Open item:** a todo that is not `completed`.
> - **Verification:** checking the result in code or by review.
> - **Artefact:** a file or output the task must produce.
> - **Nudge:** a follow-up message telling the agent to finish.
> - **Retry budget:** a cap on nudges.
> - **Completion rate:** the share of runs that finish all items.
> - **Honesty case:** an eval where the right behaviour is to say it couldn't.

### Check yourself

**1. What does `answer(state)` return for our lab run, and why?**
`"unfinished: report"`, because the `report` item is not completed.

**2. Why check for files in addition to the todo list?**
A checked list can hide missing work, and an artefact check catches an agent that claimed to have produced something it didn't.
