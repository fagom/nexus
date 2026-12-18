## The loop is a control system

An agent loop is a feedback controller with a noisy, expensive, partially trustworthy actuator. Good control design asks standard questions. What is the setpoint (a verifiable definition of done)? What are the sensors (tool results, tests, lint output, the model's own reports, ranked by reliability)? What are the limits (turns, tokens, time, spend)? What happens on saturation (a guard trips) and on oscillation (repeated calls)? Agents that work well in production almost always have an externally verifiable definition of done: tests that pass, a schema that validates, a ticket field that is set. Agents without one drift, because the model's own judgement of completion is the weakest sensor in the system.

## Verification beats persuasion

Where a result can be checked mechanically, check it in the loop and feed failures back: run the tests after the edit, validate the JSON, re-read the file that was written. This turns open-loop generation into closed-loop correction and is the single largest reliability lever for coding agents. Design tools so that verification is cheap and its output is concise and specific. Where a result cannot be checked mechanically, use an independent reviewer (a second call with a rubric, or a human) rather than asking the generating call to grade itself in the same context.

## Failure taxonomy

Agent runs fail in recurring ways: **non-termination** (loops, endless refinement), **premature termination** (declaring success without doing the work), **tool misuse** (wrong tool, wrong arguments, ignoring errors), **context failure** (forgetting earlier results, drowning in a long history), **goal drift** (solving an easier adjacent problem), **specification gaps** (the task did not say what mattered), and **environmental failures** (timeouts, permissions, flaky tools). Label every failed run with one of these. The distribution tells you where to invest: stuck detection and budgets for the first, verification for the second, tool design for the third, context management for the fourth.

## Safety and trust

Treat every tool result as untrusted input and every tool call as a proposal. Keep authorisation in code, scope credentials narrowly, require confirmation for irreversible actions, and keep read access to sensitive data separate from the ability to send data outward. Prompt injection is not a bug you patch; it is a property of systems that mix instructions and data, so the defence is architectural: capability separation, approvals and containment. Record decisions so that an audit can reconstruct who or what authorised each side effect.

## Cost and latency engineering

Agent cost is turns multiplied by growing context. Reduce it by trimming results, caching the stable prefix, clearing stale tool output, using cheaper models for easy subtasks through subagents, and limiting turns. Latency is dominated by the number of sequential model calls; parallelise independent reads, give tools that return what is needed in one call, and use streaming so users see progress. Always report cost per completed task, since a retry-heavy cheap configuration can lose to a pricier, reliable one.

## Decisions and trade-offs

Workflow versus agent: predictability and cost versus adaptivity. Strict approvals versus autonomy: safety versus throughput and user patience. One agent versus several: simplicity and shared context versus parallelism and isolation. Tight limits versus generous ones: bounded cost versus the chance of finishing hard tasks. Verbose logging versus privacy and storage cost.

## How it fails

Agents fail without limits (runaway cost), with weak definitions of done (premature or endless work), with sloppy tool results (context bloat, misleading output), with permissive tools (damage from mistakes or injection), and without observability (no way to learn from failures). They also fail by being deployed where a workflow would do.

## In production

Teams ship the loop as a small, tested library with explicit statuses, limits from configuration, guards for repetition, structured logs per run, a replay tool for failed traces, an approval layer for risky tools, and an eval suite of representative tasks that gates changes to prompts, tools and models.

## Interview angles

- "Workflow or agent?" A workflow when the steps are known: cheaper, faster, testable. An agent when the path depends on what is found, with the loop bounded and verified.
- "How do you stop a runaway agent?" Turn, token and time limits, repeated-call detection, and an explicit status returned to the caller.
- "How do you make an agent safe to act?" Least-privilege tools, authorisation in code, approval for irreversible actions, sandboxing, idempotency and logs.
- "What is the most important reliability technique?" A verifiable definition of done in the loop, such as running tests and feeding failures back.
- "How do you debug a bad run?" Replay the logged trace, classify the failure, fix the tool, prompt or limit responsible, and add the case to the eval set.
