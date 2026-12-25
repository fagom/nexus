## Questions to ask first

What may agents do in the outside world, how long can a run last, who approves risky actions, and what isolation do tenants require?

## Requirements

"Design a platform to run agents that work for minutes to days, safely." This is the newest common question, and it is a distributed systems problem wearing AI clothes.

**Functional:** start a task; the agent plans, calls tools, waits for people or events; resume after failures; inspect and cancel.

**Non-functional:** survive restarts without repeating side effects; isolate code execution; bounded cost; full audit; thousands of concurrent runs.

## Numbers

10,000 concurrent agents, each making a model call of 20k tokens every 15 seconds, is about 13M input tokens a second. Model capacity and **prompt caching** dominate the bill; the orchestration layer is comparatively small. Most runs are waiting at any moment, so they must not hold threads or sandboxes while idle.

## Core idea: durable execution

An agent run is a long workflow. Record every step's result in an append-only **event history**; on restart, replay the history to rebuild state instead of repeating work.

Temporal's documentation describes this model: workflow code is re-run from the start against recorded history, so it must be deterministic; anything non-deterministic (model calls, tool calls, clocks) runs as an **activity** whose result is recorded and not executed again.

A model call is non-deterministic, so it is an activity. That single sentence solves most of "what happens when the worker dies".

## Side effects

A crash after the tool call but before recording repeats it. So tools that change the world take an **idempotency key** derived from run and step, or check before acting. Actions that cannot be made safe need confirmation and at-most-once handling.

## API and data model

```
POST /runs {agent, goal, budget, permissions}     GET /runs/{id}/events (stream)
POST /runs/{id}/signal (approval, message)        DELETE /runs/{id}
run(id, state, budget_used)   event(run_id, seq, type, payload_ref)
```

Large payloads (files, long outputs) go to blob storage and are referenced.

## Architecture

API → run queue → **orchestrator workers** (stateless, replay history) → model gateway, tool gateway, sandbox pool. A timer and signal service wakes waiting runs.

## Sandboxes

Each run that executes code gets an isolated microVM or container with resource limits, a fresh filesystem and an egress allow-list. Keep a warm pool for fast start; snapshot the workspace so a run can be suspended and restored. Credentials are **not** placed in the sandbox: a tool gateway outside it holds them and applies policy.

## Permissions

The run acts with a narrowed version of the requesting user's rights. Policy per tool: allow, ask, deny. Text from web pages or tool results is data and never expands permission. Destructive or external actions pause for approval, and the run sleeps cheaply until the signal arrives.

## Limits and loops

Cap steps, tokens, wall time and money. Detect repeated identical actions. When a budget ends, stop with a report of what was done, not silently.

## Observability

A trace per run: prompts, tool calls, results, decisions, cost. This is the debugging tool and the audit record, so redact secrets and set retention.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Worker crash | run paused | replay from history |
| Duplicate side effect | double action | idempotency keys |
| Code upgrade mid-run | replay diverges | version workflows |
| Model API outage | stalled runs | retries with backoff, fallback model |
| Runaway loop | cost | budgets, loop detection |
| Prompt injection | unsafe action | privilege separation, approvals |

## Rollout, operations and cost

Release new agent versions to new runs only; let old runs finish on their version. Evaluate on a task suite before release. Watch success rate, steps and cost per successful task, approval wait time and sandbox start latency. Cost levers: cache stable prefixes, compact history, use smaller models for routine steps, suspend idle sandboxes.

## Interview pacing

Durable execution first, then side effects, sandboxing, permissions, limits. Many candidates talk only about the model loop.

## Going deeper: versioning and long-running code

Replay requires the same code path. If you add a step while a run is mid-flight, replay sees history that no longer matches and fails. Either pin each run to the version it started on and keep old workers alive until those runs finish, or add explicit version branches in the workflow. Set a maximum run age so old versions can eventually be removed.

History also grows. A run with thousands of steps replays slowly, so periodically summarise state into a new history segment.

## Tool gateway design

Give each tool a schema, a risk class, a rate limit and a timeout. The gateway validates arguments, checks the run's permissions, injects credentials, records the call and truncates the result. Centralising this means one place to revoke a misbehaving tool and one audit log across every agent.

## Evaluating before release

Keep a suite of tasks in a simulated environment with reset state, including adversarial inputs. Gate on completion rate, unsafe actions (must be zero) and cost per success.

## Debugging a failed run

A support request says "the agent did something strange". The platform should make that answerable from the record alone. For every step store the exact prompt sent, the model and version, the raw response, the tool chosen with its arguments, the tool's result, the time and the cost. Then a run can be replayed: feed the recorded responses back through the code to reproduce control flow, or re-run a single model call with a changed prompt to see whether the decision changes. Without the recorded prompt, you are guessing at what the model saw.

Classify failures, because each class has a different fix. The model chose the wrong tool (improve tool descriptions or reduce the number offered). The arguments were malformed (tighten the schema and return a useful error so it can retry). The tool failed (retries, timeouts, idempotency). The context lost something important (change what is kept). The goal was impossible (the agent should say so). A dashboard of failure classes turns "agents are flaky" into a work list.

## Memory across runs

Long-lived agents need more than the current context. Separate three things: the transcript of this run, which is complete and append-only; working notes the agent writes for itself, which are small and re-read each step; and durable knowledge about a user or project, which outlives runs. Durable memory needs rules for who may write it, how it is corrected, and how it is deleted on request. Text written into memory from a web page or a document is untrusted input that will be read as context later, which makes memory a route for persistent prompt injection. Record where each item came from and do not let retrieved content silently become an instruction.

## Scheduling many runs

Most of an agent's wall-clock time is waiting: for a model, a tool or a person. Do not hold a process per run. Persist state after each step and let any worker pick up the next one from a queue, with a lease so that a crashed worker's run is taken over. A run waiting days for an approval should cost a row in a database and nothing else. Fairness matters when one customer starts ten thousand runs: queue per tenant and cap concurrency, or their batch starves everyone's interactive requests.

## Cost control

An agent loop can spend without bound. Give every run a budget in steps, tokens, money and time, check it before each model call, and end with a clear partial result when it is exhausted. Detect repetition, such as the same tool call with the same arguments three times, and interrupt. Route easy steps to a smaller model and keep the stable prefix of the prompt identical from step to step so that provider-side caching applies; in long runs this is often the largest single saving.

## Arguing the alternative

Ask whether this needs an agent at all. A fixed workflow with a model call at two points is cheaper, faster, testable and predictable. Use an open-ended loop where the path cannot be known in advance. Saying this, and naming what would push you from one to the other, is usually the strongest moment of the interview.

## Harder follow-ups, answered

**The model version is retired while runs are waiting.** Pin versions per run, warn ahead, and test paused runs against the successor before forcing them over.

**How do you undo an agent's actions?** Only where the tool offers a reversal. Record a compensating action with each step, and require approval for those that have none.

## The two-minute answer

"Runs are durable state machines: each model call and tool result is persisted so any worker can resume. Tools go through a gateway with permissions, idempotency and approval; code runs in sandboxes; budgets and loop detection bound cost. Every step is traced for replay, and evaluations gate changes to prompts, tools or models."

## Follow-up questions

**Why not keep state in memory with checkpoints?** You can; an event history also gives audit, replay debugging and exact recovery.

**Multi-agent?** Child runs with their own budgets and narrower permissions.

**Human takes days to approve?** The run is persisted and consumes nothing but storage.
