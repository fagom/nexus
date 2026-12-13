## Workflows vs agents

There's a spectrum of how much control you give the model:

- **Workflows**: your code defines the steps and their order; LLM calls fill in specific steps. Predictable, testable, cheaper.
- **Agents**: the model decides what to do next — which tool to call, when to stop — in a loop, based on observations. Flexible for open-ended tasks, but less predictable, slower and more expensive.

A good principle (widely shared by teams building these systems): **use the simplest pattern that works.** Many "agents" are better as workflows; reach for autonomy only when the steps genuinely can't be known in advance.

## Common workflow patterns

**Prompt chaining**: break a task into fixed steps, each an LLM call that uses the previous output — e.g. outline → draft → edit for tone. Add **gates** (code checks) between steps: is the outline valid JSON, does it have 3–7 sections?

**Routing**: classify the input, then send it to a specialised prompt, tool set or model — billing vs technical vs sales questions; easy vs hard questions to small vs large models.

**Parallelisation**: run independent LLM calls at once — **sectioning** (review a contract's clauses separately) or **voting** (run the same check 3 times and take the majority for robustness).

**Orchestrator–workers**: a lead LLM breaks the task into subtasks it decides at runtime, workers execute them (in parallel where possible), and the orchestrator combines results. Useful when subtasks aren't known in advance — e.g. "update every file affected by this API change".

**Evaluator–optimiser**: one call produces, another critiques against criteria, and the loop repeats until the evaluator passes it or a limit is reached — e.g. translation, writing to a style guide, code that must pass tests.

## The agent loop (ReAct)

The classic agent pattern interleaves **reasoning** and **acting**:

```
loop:
  model sees: goal + history of (thoughts, tool calls, observations)
  model outputs: either a tool call, or a final answer
  if tool call: execute it, append the observation, continue
  if final answer, or a limit is hit: stop
```

Modern models do this natively through tool calling: the "thought" is the model's reasoning, the "action" is a tool call, and the "observation" is the tool result. Frameworks like LangGraph represent the loop as a **graph** with explicit state, which makes it easier to add checkpoints, human approvals and branching.

## Keeping agents on track

Agents fail in characteristic ways: looping on the same failing action, wandering off task, giving up early, declaring success without checking, or running up huge costs.

- **Clear goal and success criteria** in the prompt; give the agent a way to **verify** its work (run tests, re-query data) before finishing.
- **Ground truth from the environment**: tool results, test outputs and errors are more reliable than the model's beliefs.
- **Hard limits**: maximum steps, maximum tokens and cost, wall-clock timeouts; on reaching a limit, stop and report progress rather than silently failing.
- **Loop detection**: same tool with the same arguments repeatedly → intervene.
- **Checkpoints**: persist state after each step so a crash or a pause for human approval can resume.
- **Human in the loop** for irreversible actions, and for ambiguous decisions ("I found two customers named Lee — which one?").
- **Context management**: long runs overflow the context window; summarise or prune old observations (see the memory lesson).

## Evaluating agents

Evaluate **outcomes** on realistic tasks (did the PR pass tests, was the ticket resolved correctly) plus **trajectory** metrics: steps taken, tool errors, cost, time, and how often humans had to intervene. Keep a regression suite of tasks; agents are sensitive to prompt and model changes.

## Worked example: invoice processing

Requirement: extract invoice data, match it to purchase orders, and flag discrepancies.

- **Workflow, not agent**: steps are known. (1) Parse PDF → (2) LLM extraction into a strict schema → (3) code validation (totals add up, dates valid) → (4) deterministic lookup of the PO → (5) LLM comparison for line-item mismatches → (6) route to auto-approve or human review.
- Only step 5 needs judgment. Result: predictable cost (~2 LLM calls per invoice), easy testing, and a 92% auto-approval rate.
- An agent would add flexibility nobody needed, plus variance and cost.

Contrast: "investigate why last night's data pipeline produced 3% fewer rows" — the steps depend on what's found, so an agent with read-only query tools, logs access and a step budget fits.

## What interviewers probe

- **Senior:** workflow patterns vs agents, the ReAct loop, limits and verification.
- **Staff:** choosing the least autonomous design that solves the problem, state and checkpoints (graph-based orchestration), human approval points, failure modes and loop detection, cost control, and outcome-plus-trajectory evaluation.
