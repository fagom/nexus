## 1
### Pause: interrupt

Think of a **bank cashier** with a large withdrawal slip in front of them. For ₹2,000 they just hand over the cash. For ₹8,00,000 they stop, walk the slip to the manager's desk, and **wait for a signature** before they continue. The customer isn't dropped; the cashier doesn't forget the slip; the manager may take ten minutes, or until after lunch. When the signature comes, the cashier carries on from exactly where they stopped. An AI system that can *do things* (send money, delete data, email customers, deploy code) needs this same ability: **stop before the risky step, show a person exactly what is about to happen, and continue only on their answer.** In LangGraph that is the `interrupt` function.

The caption: *"The graph stops and returns the question."* The picture shows one box: `propose`, the node that works out what it would like to do.

### The smallest working example

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt, Command

class State(TypedDict):
    amount: int
    status: str

def pay(s: State):
    ok = interrupt({"question": "Send payment?", "amount": s["amount"]})
    return {"status": "sent" if ok else "cancelled"}

g = StateGraph(State)
g.add_node("pay", pay)
g.add_edge(START, "pay")
app = g.compile(checkpointer=InMemorySaver())         # a checkpointer is REQUIRED

cfg = {"configurable": {"thread_id": "1"}}             # and so is a thread id
paused = app.invoke({"amount": 500, "status": "new"}, cfg, version="v2")
print(paused.interrupts[0].value)                      # {'question': 'Send payment?', 'amount': 500}
print(paused.value)                                    # {'amount': 500, 'status': 'new'}
```

Read it slowly:

1. The node calls `interrupt(payload)`. The **payload** can be any JSON-friendly value: here a dictionary with a question and the amount. It is what you want to show the person
2. `interrupt` **stops the graph on the spot**. The call to `app.invoke(...)` *returns* (it does not hang); the node's later lines (`return {...}`) have not run
3. With `version="v2"`, the return value is an object with two parts: `.value` is the state so far (`status` is still `'new'`, nothing was sent) and `.interrupts` is a list of the questions waiting for an answer. Without `version="v2"` (the older shape), the result is the state dictionary with an extra key `__interrupt__` holding the same list
4. Because a **checkpointer** is attached, the whole situation (state, and "stopped at `pay`") is **saved** under the thread id

Nothing has been paid. The graph is *asleep* and costs nothing while it waits; you can check the saved state later with `app.get_state(cfg)`: its `next` field is `('pay',)`, meaning "`pay` is waiting to continue", and `tasks[0].interrupts[0].value` shows the question again.

### Why a checkpointer is mandatory

To pause, the graph must be able to **forget everything in memory and still continue later**. The checkpointer's saved state is what makes that possible. Without one, the pause is only a marker:

```python
r = g.compile().invoke({"amount": 1, "status": "x"})     # no checkpointer
print(r["__interrupt__"][0].value)                        # the question comes back...
# ...but nothing was saved, so there is no thread to resume
```

In our check, this did **not** raise an error: the call returned the state with an `__interrupt__` entry, as usual. The danger is quiet: you can show the question to a person, but when their answer arrives there is no saved run to continue, so the work is simply lost. Human-in-the-loop *depends on* persistence, so treat a missing checkpointer as a bug. The thread id says *which* paused run you mean, so many people can have many paused runs at once.

### Interrupt versus approve-by-prompt

You could ask in the system prompt: "Always ask the user before paying." That is a request to the model, which might forget or be talked out of it. An `interrupt` placed in code is a **mechanical stop**: the payment line cannot run until a person's answer arrives. For anything that matters, build the stop into the graph (the agents-and-middleware lesson made the same point about guards).

### Where to put interrupts

| Place an interrupt before… | Why |
|---|---|
| Irreversible actions: delete, send, publish, deploy | You can't undo them |
| Spending money or consuming a quota | Cost control |
| Contacting outsiders: emailing customers, posting publicly | Reputation, legal exposure |
| Using a person's authority: signing, approving | Accountability |
| Low-confidence decisions | Let a person resolve ambiguity |
| **Not** before every step | A system that asks about everything is ignored and trains people to click "approve" |

A useful rule: ask for approval **by risk**, not by default. Reading data runs freely; small, reversible writes run with a log; large or irreversible writes pause. The lab's task is exactly that: "amounts up to 100 are sent without asking, larger amounts interrupt."

```python
def pay(s: State):
    if s["amount"] <= 100:
        return {"status": "sent"}                       # small: no question asked
    answer = interrupt({"question": "Send payment?", "amount": s["amount"]})
    ...
```

### `interrupt_before`: a pause by node name

A second way to pause is at compile time: `g.compile(checkpointer=..., interrupt_before=["pay"])` stops **before the named node runs**, every time, with no code inside the node. The paused run shows `next == ('pay',)`, and you continue with `app.invoke(None, cfg)`. It's a coarse tool (always pause here), useful for debugging and fixed approval gates. `interrupt()` inside a node is more flexible: conditional, with a custom payload, and the answer comes back as a value.

### What the person sees

The graph returns a payload, not a screen. **Your application** turns it into a decision UI: a card saying "Send ₹500 to Ada Traders? [Approve] [Reject] [Edit amount]", an email with two buttons, a Slack message, or a ticket in a review queue. Design the payload with everything a reviewer needs *to decide without opening anything else*: what, how much, to whom, why the agent wants to, and what it will do if approved.

```python
interrupt({
    "action": "send_payment",
    "to": "Ada Traders",
    "amount_inr": 500,
    "reason": "Invoice 1042 is due tomorrow",
    "if_approved": "Bank transfer will be made immediately",
})
```

### Reading the diagram

One box: `propose`. **The graph works out a proposal (here, "pay ₹500") and stops there; nothing has been done yet. The proposal is the thing the person will approve or refuse.** Say what `interrupt` returns to the caller, what is *not* run, and why a checkpointer is required.

### What an interviewer will push on

*"How do you add a human approval step to an agent?"* "I call `interrupt` with a payload describing the pending action inside the node that precedes it; with a checkpointer and thread id the graph saves its state and returns the question to the caller instead of continuing; the application shows it to a reviewer and later resumes the same thread with the decision, so the action can't execute without approval."

*"Why is a prompt instruction not enough for approvals?"* "A prompt only asks the model to be careful, whereas an interrupt in the graph is a mechanical stop: the code that performs the action cannot run until a person's answer arrives, so it can't be forgotten or argued around."

> **New words**
> - **`interrupt(payload)`:** pause the graph and return the payload to the caller.
> - **Payload:** the information shown to the person.
> - **`.interrupts` / `__interrupt__`:** the list of pending questions in a result.
> - **`version="v2"`:** the newer result shape with `.value` and `.interrupts`.
> - **`interrupt_before`:** pause before named nodes, set at compile time.
> - **Approval gate:** a pause that needs a person's go-ahead.
> - **Reversible / irreversible:** whether an action can be undone.
> - **Checkpointer:** the saved-state component that makes pausing possible.

### Check yourself

**1. What does `invoke` do when a node calls `interrupt`?**
It returns right away with the question; the rest of the node has not run, and the state is saved.

**2. Which actions deserve an interrupt, and which don't?**
Irreversible, costly or outward-facing ones do; reads and small reversible steps should run freely.

## 2
### Decide: out of band

The caption: *"It can wait days; state is saved."* The picture adds `interrupt` and `human`: `propose → interrupt → human`.

### The graph and the person live on different clocks

The cashier's slip waits on the manager's desk; the cashier isn't standing frozen. In software, that means the paused graph **uses no CPU, no thread and no memory**. All that exists is a row in the checkpoint database saying "thread 1, waiting at `pay`, here is the state". The decision can come:

| When | How it might happen |
|---|---|
| In seconds | A chat UI shows buttons; the user clicks |
| In hours | A manager gets an email or Slack message and approves from their phone |
| In days | A weekly review queue; an approver on leave |
| From a different machine | A different server instance handles the "approve" request |
| After a restart or deploy | The saved checkpoint is all that's needed |

This is called **out-of-band** decision-making: the answer arrives through a different channel and at a different time from the original request. It's why the checkpointer must be **durable** in production (the Postgres saver, not an in-memory one): an in-memory saver loses every pending approval when the process restarts.

### Your application's role

LangGraph provides the pause and the resume; **you** provide everything in between:

```python
# 1. The request that starts the run
def start_payment(user_id, amount):
    thread_id = new_uuid()                                   # server-generated, tied to this user
    save_pending(thread_id, owner=user_id, status="running")
    result = app.invoke({"amount": amount, "status": "new"},
                        {"configurable": {"thread_id": thread_id}}, version="v2")
    if result.interrupts:                                    # it paused: ask a person
        question = result.interrupts[0].value
        create_review_task(thread_id, question, approver_group="finance")
        notify_approvers(thread_id, question)
        save_pending(thread_id, status="waiting_for_approval")
    return thread_id
```

The pieces you must design:

1. **A thread id per run**, generated by your server and recorded with its owner, so a decision can be matched to the right paused run
2. **A review task**: the question, who may answer it, when it was raised, and its status (waiting, approved, rejected, expired)
3. **A notification**: where approvers learn something is waiting
4. **An authorisation check**: when the "approve" request arrives, confirm the person is *allowed* to approve **this** action (a requester shouldn't approve their own payment)
5. **A timeout policy**: what happens if nobody answers within, say, 48 hours (usually *expire and cancel*; **never auto-approve**)
6. **An audit record**: who decided, when, what they saw, what they chose: the payment equivalent of a signature

### Looking at what is waiting

```python
state = app.get_state(cfg)
print(state.next)                                        # ('pay',)       the node waiting to continue
print(state.tasks[0].interrupts[0].value)                # {'question': 'Send payment?', 'amount': 500}
```

`get_state` is how a review dashboard can list pending items without resuming anything. The saved question is exactly what the node passed to `interrupt`, so the UI can be built from it directly.

### What the reviewer can answer

The value the reviewer supplies is **passed back to the node as `interrupt`'s return value**. It can be anything JSON-friendly, which allows richer answers than yes/no:

| Answer shape | Meaning |
|---|---|
| `True` / `False` | Approve / reject |
| A number or text | "Approve, but send ₹450 instead" or "use this wording" |
| A dict like `{"decision": "edit", "args": {...}}` | Approve with corrections |
| A dict with `"reason"` | Feedback to the model that proposed the action |

The lab's second half uses exactly this: `True` sends the proposed amount, `False` cancels, and a **number** sends that amount instead. The node interprets the answer; the graph doesn't care about its shape.

### The important gotcha: the node runs again from the top

Here is the single most misunderstood fact about `interrupt`. When the graph resumes, **the paused node does not continue from the interrupt line. It starts again from its first line**, and this time `interrupt()` returns the person's answer instead of pausing. We can see it by recording what runs:

```python
calls = []
def pay(s):
    calls.append("start")
    ok = interrupt("ok?")
    calls.append("after")
    return {"status": str(ok)}

# first invoke: pauses.   second invoke with Command(resume=True): finishes.
print(calls)       # ['start', 'start', 'after']
```

`start` appears **twice**: once before the pause, once on re-entry. The consequences are practical rules:

| Rule | Why |
|---|---|
| **Put no side effects before `interrupt` in the same node** | Anything above the interrupt (sending an email, charging a card, writing a row) would run again on resume: a duplicate |
| Make code above the interrupt **cheap and repeatable** (read state, build the payload) | It is re-run |
| Put the **risky action after** the interrupt, or in a **separate node** | It then runs exactly once, after approval |
| If you need several questions in one node, order matters | Each `interrupt` call is matched to answers by its position in the node |
| Keep the *decision* in one node and the *action* in the next | The cleanest pattern, shown in step 3 |

So the right shape is **propose → (interrupt) → act**: the diagram's three boxes.

### Handling timeouts and withdrawals

A real approval system must say what happens if nobody answers:

- Expire the review task, mark the run cancelled, and (optionally) tell the requester
- Provide a way for the *requester* to withdraw the request
- Never let a stale approval apply to **changed** circumstances: if the amount or the invoice was edited after the question was shown, discard the pending run and start again, or include a version or hash of the request in the payload and check it on resume

### Security notes for out-of-band approval

- **Verify the approver** (login, role) on every decision request: the endpoint that resumes a run is as sensitive as the action itself
- **Don't trust the client's claim of what they approved**: resume with the *decision*, and rely on the saved state for the details, so a modified request can't approve something different from what was shown
- **Prevent replay**: once a thread has been resumed, a second resume does nothing harmful (the saved state has moved on); still, record and reject duplicates
- **Log the payload that was shown**, not only the decision

### Reading the diagram

Three boxes: `propose`, `interrupt` and `human`. **The arrow from `interrupt` to `human` is not a function call: it is a message that leaves your system, and the answer comes back later by another door; between them the graph is only a saved record.** Say why the node runs from its first line again on resume, and what that means for code placed above the `interrupt`.

### What an interviewer will push on

*"How long can a LangGraph run stay paused?"* "As long as the checkpoint exists. A paused run costs nothing but a stored state, so it can wait hours or days and resume on another server or after a restart, provided the checkpointer is durable, such as Postgres, rather than in memory."

*"What is the main pitfall when writing a node that calls `interrupt`?"* "On resume the node restarts from its first line, with `interrupt` returning the answer, so any side effect before the interrupt would run twice; I keep the code above it repeatable and put the risky action after it or in the next node."

> **New words**
> - **Out of band:** the answer arrives via a different channel and time.
> - **Review task:** a record of a pending decision.
> - **Durable checkpointer:** one that survives restarts, such as Postgres.
> - **`state.next`:** nodes waiting to continue.
> - **`state.tasks`:** pending work, including interrupts.
> - **Re-entry:** the node starts again from its first line on resume.
> - **Timeout policy:** what happens when no one answers.
> - **Audit record:** who decided what, and when.

### Check yourself

**1. How many times does code above the `interrupt` line run for one pause and one resume?**
Twice: once before the pause and once on resume.

**2. What should happen when nobody answers within the deadline?**
The request expires and is cancelled; it must never be approved automatically.

## 3
### Resume: `Command`

The caption: *"The answer becomes the return value of `interrupt`."* The picture's last box: `act`.

### Continuing with the answer

You resume by invoking the same graph on the same thread with a **`Command(resume=...)`** instead of a normal input:

```python
out = app.invoke(Command(resume=True), cfg, version="v2")
print(out.value)             # {'amount': 500, 'status': 'sent'}
print(out.interrupts)        # ()        nothing is waiting any more
```

What happened:

1. LangGraph loaded the checkpoint for thread `1` and saw the graph was stopped at `pay`
2. It re-entered `pay` from the top (step 2's rule)
3. This time `interrupt(...)` **did not pause**: it returned `True`, the value from `resume`
4. The node continued: `"sent" if ok else "cancelled"` → `sent`
5. The run finished; `out.value` is the final state

Rejecting works the same way with the other value:

```python
cfg2 = {"configurable": {"thread_id": "2"}}
app.invoke({"amount": 500, "status": "new"}, cfg2, version="v2")         # paused
print(app.invoke(Command(resume=False), cfg2, version="v2").value)        # {'amount': 500, 'status': 'cancelled'}
```

Both calls used the **same graph object and the same thread id** as the original pause. The `Command` tells LangGraph "this isn't new input: it's the answer to the question this thread is waiting on."

### A richer decision: approve, reject or edit

```python
def pay(s: State):
    if s["amount"] <= 100:
        return {"status": "sent"}
    answer = interrupt({"question": "Send payment?", "amount": s["amount"]})
    if answer is False:
        return {"status": "cancelled"}
    amount = s["amount"] if answer is True else answer         # a number means "send this amount instead"
    return {"status": "sent", "amount": amount}
```

| Caller resumes with | Result |
|---|---|
| `Command(resume=True)` | `status: sent`, amount unchanged |
| `Command(resume=False)` | `status: cancelled` |
| `Command(resume=450)` | `status: sent`, `amount: 450` |
| (amount was 80) no interrupt | `status: sent` straight away |

Notice `answer is False` comes **before** the check for a number: in Python `False` is equal to 0 and `True` is equal to 1, and `is` keeps the three cases cleanly separate. Validate the edited value too (is 450 a sensible amount, an int, within the allowed range?): a human-supplied value is still input.

### Propose, interrupt, act: three nodes

The cleanest structure, matching the diagram, separates deciding from doing:

```python
class State(TypedDict):
    amount: int
    approved: bool
    status: str

def propose(s):   return {}                                           # work out the action (a model might draft it)
def review(s):
    decision = interrupt({"question": "Send payment?", "amount": s["amount"]})
    return {"approved": bool(decision)}
def act(s):
    return {"status": "sent"} if s["approved"] else {"status": "cancelled"}

g = StateGraph(State)
g.add_node("propose", propose); g.add_node("review", review); g.add_node("act", act)
g.add_edge(START, "propose"); g.add_edge("propose", "review"); g.add_edge("review", "act"); g.add_edge("act", END)
```

Because the **risky side effect lives in `act`**, which only starts after `review` has completed, it runs **exactly once**, and the re-entry rule from step 2 never repeats it. `review` re-runs harmlessly (it only builds a payload). You can route on `approved` with a conditional edge too: approved → `act`, rejected → a node that tells the requester why not.

### Several interrupts and several waiting runs

- **Multiple interrupts in one run** (an approval at step 3 and another at step 7): each `invoke` on the thread runs until the next pause; resume again with the next answer. Each pause has its own question
- **Parallel nodes that each interrupt**: the result's `.interrupts` list has several entries; resume with a mapping from interrupt id to answer (`Command(resume={interrupt_id: answer, ...})`)
- **Many runs waiting at once**: each has its own thread id; the dashboard lists threads whose `get_state(...).next` is non-empty

### Failure and edge cases

| Situation | Behaviour |
|---|---|
| Resume on a thread that isn't paused | Nothing sensible to answer; your app should check the thread's status first and refuse |
| Resume on an unknown thread id | A fresh, empty thread: your ownership check should have rejected the request |
| Two reviewers click "approve" simultaneously | Guard in your app (a status update with a condition) so only one resume is sent |
| The state changed while waiting | Version the request in the payload and verify on resume |
| The server restarted while waiting | Fine with a durable checkpointer; the checkpoint is all that's needed |
| The model proposed something unsafe | The reviewer rejects; pass the **reason** back to the model so it can propose again (a loop: propose → review → back to propose) |

### Human-in-the-loop inside agents

The `HumanInTheLoopMiddleware` from the LangChain agents lesson is this same machinery packaged for tool calls: `interrupt_on={"delete_user": True}` pauses before that tool, the result carries `__interrupt__` with the pending action, and `Command(resume={"decisions": [{"type": "approve"}]})` continues (or `reject` with a message, or `edit` with new arguments). Use the middleware for "approve this tool call" and raw `interrupt` when you need custom questions: "which of these three drafts?", "fill in the missing delivery address", "confirm this plan".

`interrupt` isn't only for approvals. Any time the graph needs **information a person has**, it can ask:

| Use | Payload | Answer |
|---|---|---|
| Approval | The pending action | Yes / no / edit |
| Clarification | "Which account: savings or current?" | A choice |
| Missing data | "What is the delivery pincode?" | A string |
| Review and edit | A draft message | Edited text |
| Escalation | A hard case, with context | A human's reply |

### Testing human-in-the-loop

```python
def make():
    b = StateGraph(State)
    b.add_node("pay", pay)
    b.add_edge(START, "pay")
    return b.compile(checkpointer=InMemorySaver())     # a fresh saver for each test: tests don't share threads
```

Test each branch with its own thread: small amounts finish without an interrupt; a large amount pauses (`result.interrupts` has one entry whose payload shows the amount); `True` resumes to `sent`; `False` to `cancelled`; a number sends that number; and the side effect (a list your fake `send` appends to) holds **exactly one** entry in the approved case and **none** in the rejected one. That last assertion is the one that catches the "ran twice" bug.

### The whole answer, in one minute

> "Human-in-the-loop in LangGraph means calling `interrupt(payload)` inside a node: with a checkpointer and thread id the graph saves its state and `invoke` returns the pending question, here `.interrupts` with `version='v2'`, while nothing after the interrupt runs. The paused run costs only a stored checkpoint, so my application shows the payload to a reviewer through any channel, enforces who may approve, handles timeouts by expiring and never auto-approving, and later resumes the same thread with `Command(resume=answer)`; that answer becomes the return value of `interrupt`, and it can be a yes or no or an edited value. Because the node restarts from its first line on resume, I keep side effects out of the code above the interrupt and structure the graph as propose, review, act, so the risky action runs exactly once, and I test the approved, rejected and edited branches plus that single execution. The same mechanism powers `HumanInTheLoopMiddleware` for tool calls and can ask for clarification or missing data."

### Reading the diagram

Four boxes: `propose`, `interrupt`, `human` and `act`. **Only after the `human` box answers does the flow reach `act`, the box that really changes the world, and it is reached by the resume, exactly once, with the person's answer already in hand.** Say what `Command(resume=450)` does in the payment graph, and why `act` should be a separate node.

### What an interviewer will push on

*"How do you resume a paused LangGraph run?"* "Invoke the same compiled graph with the same thread id and `Command(resume=value)`; LangGraph restores the checkpoint, re-enters the paused node and `interrupt` returns the value instead of pausing, so the node completes and the graph continues to its end or the next interrupt."

*"How do you make sure an approved action happens exactly once?"* "I put the side effect in its own node after the review node, so re-entry on resume only repeats harmless payload-building; I use idempotency keys for external calls, guard against double resumes in my application, and test that the effect happened once when approved and never when rejected."

> **New words**
> - **`Command(resume=value)`:** continue a paused run with an answer.
> - **Resume value:** what `interrupt` returns after the pause.
> - **Approve / reject / edit:** the three common decisions.
> - **Idempotency key:** makes a repeated external call take effect once.
> - **Review node / act node:** deciding and doing, kept separate.
> - **Interrupt id:** names one pending question among several.
> - **Clarification interrupt:** asking a person for missing information.
> - **Double resume:** two answers for one pause, to be guarded against.

### Check yourself

**1. What does `Command(resume=False)` do in the payment graph?**
`interrupt` returns `False`, so the node returns `status: cancelled` and nothing is sent.

**2. Why put the payment itself in a node after the review?**
It then runs only once, after the decision, and is not repeated when the review node re-enters on resume.
