## 1
### What an agent is, and when you want one

By now you have seen the parts: a model that can ask for tools, a request shape that carries the conversation, results that go back as the next message. An **agent** is nothing more mysterious than those parts wired into a loop. The model looks at the task and the history, chooses either to call tools or to answer, your code runs the tools and appends the results, and the cycle repeats until the model decides it is finished. Claude Code is exactly this loop with a large tool set, permissions and memory around it. The first diagram node is the task entering the loop.

```text
messages = [the task]
repeat:
    reply = model(messages)
    if the reply asks for no tools: finished
    run the requested tools
    append the assistant reply and the results
```

Because the model chooses the steps, an agent can handle work whose path cannot be written down in advance: fixing a bug whose cause is unknown, researching a question across many sources, completing a ticket in a codebase it has never seen. That flexibility is also its cost. More model calls, more tokens, higher latency, and behaviour that varies from run to run.

#### A ladder of designs

Anthropic's own guidance on building effective agents is to climb the ladder only as far as needed:

1. **A single call**, with a good prompt and perhaps retrieved context. Most classification, extraction and drafting needs nothing more.
2. **A workflow**: several calls whose order your code controls. Common shapes are *prompt chaining* (one call's output feeds the next, with checks between), *routing* (classify first, then send to a specialised prompt), *parallelisation* (independent calls run side by side, then merged) and *evaluator-optimiser* (one call drafts, another critiques, repeat).
3. **An agent**: the model picks the steps, within the tools and limits you give it.

The deciding questions: can you write the steps down? If yes, a workflow is cheaper, faster, easier to test and easier to explain. Does the value of the outcome justify extra cost and latency? Is the model good at this kind of task? Can mistakes be caught and undone (tests, review, rollback)? If any answer is no, stay lower on the ladder. A common production shape is a workflow with one agentic step inside it, where the open-ended part is isolated and bounded.

#### The harness around the model

Most of what makes an agent good or bad is not the model but the **harness**: the system prompt, the tools, the loop, the limits and the way results are shaped. The tool-use lesson covered the tools; this lesson covers the loop's exits and the autonomy dial; the next covers context. Three design principles recur:

- **Keep it simple.** Every extra component is another thing to debug. Add one only when a measurement shows the need.
- **Make the model's plan visible.** Show its reasoning or steps to a user or a log. A transparent agent is debuggable.
- **Invest in the interface between the model and its tools** as carefully as in a human-facing interface: clear names, narrow purposes, informative errors.

**Try it.** Take a task you do at work and write the sentence that would justify an agent for it, and the sentence that would justify a workflow. Which is harder to write honestly?

## 2
### Exits: finished, turn limit, budget and stuck

Every loop is only as safe as its ways out. The model decides when it is *finished*, and you cannot rely on that alone. Models loop on a failing command, re-read the same file, chase a goal that cannot be reached, or keep "improving" past usefulness. An unbounded loop turns each of those into an open-ended bill. So design **four exits**, on purpose. The second diagram node is the guard that checks them.

1. **Finished.** The reply has no tool requests, which for the API means `stop_reason` is `end_turn` rather than `tool_use`. This is the happy path.
2. **Turn limit.** A hard cap on model calls. Pick it from the task: five for a simple lookup, fifty for a coding job. The SDK's tool runner exposes this as `max_iterations`, and Claude Code's headless mode and the GitHub action expose a turn cap through their arguments.
3. **Budget.** A cap on tokens (and therefore money). Count each turn's usage and stop when the total passes the limit. Claude Code has a budget flag for headless runs for the same reason.
4. **Stuck detection.** Repeated identical tool calls are the signature of a loop that is going nowhere. If the same call with the same input has been made three times, more turns will not help.

Add **time** (a wall-clock deadline) in real systems too, because a hung tool or a slow model call is a different failure from a chatty one. And decide in advance what each exit *means*: a finished run's text is an answer; a cut-off run's text is, at best, partial work, so the caller must be told which it got.

#### The guard

The first lab task, `LoopGuard`, is a small class that does the bookkeeping. You call `check(tokens, calls)` after every turn that asked for tools. It counts turns, adds token use, and counts each identical call. Study the order of its checks, which the lab pins down: **stuck first, then budget, then turn limit**. If a run is both repeating and out of turns, "stuck" is the more useful diagnosis, because it points to a cause rather than a symptom. And look at what counts as "identical": the same tool name and the same input *regardless of key order*, so the guard serialises inputs with sorted keys. A different argument is a different call, since reading file after file is progress, not a loop.

#### The loop that uses it

The second lab task, `run`, puts the guard in the loop: call the model, return `("done", text, turns)` when it stops asking for tools; otherwise consult the guard, and on a trip return `(reason, "", turns)`. If all is well, append the assistant content **as returned** and the single user message of results, exactly as in the tool-use lesson. The checks run four scripted conversations: a normal finish, a loop of identical calls (stuck at turn 3), a token overrun (budget at turn 2) and a turn cap. Notice that the function's return is a **status**, not just text. Callers need to branch on it, show "stopped: budget" to a user, and log it. A loop that returns only text hides whether the text is an answer.

#### What to do when a guard trips

Stopping is the start of handling, not the end. Options: return the partial work with a clear label; ask the model for a final summary of what it did and what remains (one more call, with tools disabled); hand the task to a human with the transcript; or retry with a different approach, such as a stronger model or a decomposed task. The right response depends on the stakes. A coding agent that hits its turn limit can usually still leave a branch with the partial work for review.

**Try it.** Write `LoopGuard`, then write the check you would add for a wall-clock deadline. Where in the loop would it be tested?

## 3
### Autonomy: what runs free and what asks first

An agent's usefulness comes from acting without being asked about every step, and its danger comes from the same place. The third diagram node is the person who is asked. The design question is a dial, set tool by tool.

#### Classify tools by consequence

- **Read-only and reversible** (search, read a file, list records): let them run freely. The worst outcome is wasted tokens, which the budget bounds.
- **Reversible writes** (edit a file in a version-controlled branch, create a draft): allow with logging and a way back (the Git track is the safety net here).
- **Irreversible or outward-facing** (send an email, charge a card, delete data, push to production, post publicly): require **approval**, or an **idempotency key** and policy limits, or both.

Claude Code embodies this: reads are allowed, edits and commands prompt, and you pre-approve narrow patterns as you learn what is safe. Your own agents need the same shape, built into the harness rather than the prompt, because a prompt can be argued with, and code cannot.

#### Approval in the loop

The third lab task, `run_with_approval`, adds the mechanism. A set of `risky` tool names, and an `approve(name, input)` callback. When the model requests a risky tool, the callback decides. If it declines, **the function is not called**, and the model receives an error result saying `declined by user`, so it can explain, choose another approach or ask the user. The check makes the point sharply: the declined email must not appear in the "sent" list, and the model must still receive a well-formed result for it (every `tool_use` needs its `tool_result`). Note also that approval can look at the *input*, not only the tool name: sending to the team's address may be fine, sending to a stranger is not.

In an interactive product `approve` shows a dialog. In a batch job there is no one to ask, so the answer comes from policy (an allow list) or the call is deferred to a queue for a human, and the agent finishes the rest. The SDK's tool runner and the manual loop both support this, with the documentation noting that the manual loop is the natural place for human-in-the-loop approval, and that in the runner you can gate inside the tool function instead.

#### Reducing the blast radius

Beyond approval, several design moves limit what a mistake can cost:

- **Least privilege credentials.** The agent's database user should be able to do only what its tools need.
- **Scoped, per-session identity.** The authenticated user comes from the session, not from the model's arguments.
- **Dry runs.** A "plan" mode that reports what would happen, then a separate, approved "apply".
- **Sandboxes.** Run code and shell commands in a container with no network and a limited filesystem.
- **Idempotency.** Writes that are safe to repeat, so a retry cannot double a charge.
- **Rate and size limits** on tools.
- **Rollback.** Know how to undo what the agent can do before you let it do it.
- **Logging with enough detail to replay** a run: prompts, tool calls, arguments, results and the reason for stopping.

#### Multi-agent designs

Splitting work across several agents (an orchestrator that delegates to workers, as in the subagents lesson) helps when subtasks are independent, when context would otherwise overflow, or when different tools and permissions are needed. It costs more tokens and adds coordination failure modes. Start with one agent and add helpers when measurements show a benefit.

#### Common mistakes

- **No turn, token or time limit.**
- **Treating the model's text as a status.** Return an explicit status.
- **Stuck detection by turn count only**, instead of repeated calls.
- **Approvals only in the prompt**, not in code.
- **Letting the model supply identity** or authorisation.
- **No logs**, so incidents cannot be explained.
- **Jumping to agents** for tasks a workflow handles.
- **Tools that return huge outputs**, which quickly exhaust the budget.

**Try it.** Do the harder task and then add a rule to `approve` that declines any email outside your company's domain. Which kinds of mistakes does it prevent, and which does it not?

#### A worked scenario: a ticket-triage agent

Dana's team builds an agent that reads new support tickets, looks up the customer's orders and drafts a reply, with the option to issue small refunds. The first prototype has no limits; in testing, one ticket references an order that does not exist, and the model keeps calling the order lookup with slight variations of the id for forty turns. The bill for that single run is larger than a day of normal traffic. Dana adds a guard (ten turns, 40,000 tokens, three repeats), and the same ticket now stops as `stuck` after three calls, with a status the system turns into "needs a human: order not found". She splits tools by consequence: lookups run freely; drafting a reply writes to a drafts folder; refunds are gated, with `approve` enforcing a per-day cap, requiring an idempotency key and queuing anything over twenty dollars for a person. The agent's identity comes from the ticket's customer record, never from its arguments. Every run logs its status, turns, tokens and tool calls. Within a month, the logs show that 6% of runs stop on `turn_limit`, mostly for tickets with attachments, which tells the team what to improve next. The loop is still about thirty lines. The safety is in the exits and the gates.

#### Questions people ask at this point

**How many turns should the limit be?** Look at the distribution of turns in successful runs and set the limit comfortably above the 95th percentile, then investigate every run that hits it.

**Should the agent plan first?** For long tasks a plan step helps, and Claude Code offers plan mode for this. A plan also gives you something to approve before any side effects.

**Can the model decide it is stuck?** It can notice, but you should not depend on that. Detect repetition in code.

**What about parallel tool calls?** Fine for independent reads. For writes, run sequentially or ensure independence.

**Where does evaluation come in?** The last two lessons: you measure agents by running fixed tasks and grading the outcomes, because "it seemed to work" does not survive a model or prompt change.
