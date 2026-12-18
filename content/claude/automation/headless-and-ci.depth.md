## Probabilistic components in deterministic pipelines

A CI pipeline is valuable because it is predictable: the same commit gives the same verdict. A model step breaks that property, so the architecture should confine it. Put the model where a wrong answer is cheap and visible (a comment, a label, a proposed patch) and keep decisions in deterministic stages (tests, type checks, policy checks, human approval). A useful test of a design: if the model returned the worst plausible answer, what is the worst outcome? If the answer involves production, secrets or the main branch, add a gate or remove the capability.

## Threat model for CI agents

The dangerous combination is untrusted input, secrets and an outbound channel. CI jobs triggered by pull requests from forks, issues from anyone, or logs containing user data feed attacker-controlled text to the model. If the same job holds a deploy key or API token and can run shell commands or make network calls, a prompt injection can turn the agent into a confused deputy. Defences stack: run untrusted-input jobs with no secrets and read-only tokens; give them no shell or a very narrow one; separate the "read untrusted content and summarise" job from the "act with privileges" job and pass only validated, structured data between them; require human approval for privileged actions; and log everything. Treat a pull request description as you would treat user input to a web form.

## Cost, latency and reliability engineering

Model calls have variable cost and latency, and they fail: rate limits, overloads, timeouts. A production job needs retries with backoff (the stream reports API retries as events), a budget per run and per day, a timeout, and a defined behaviour when the call fails (usually: skip and say so, never block unrelated work). Track cost per run and per outcome, because averages hide a long tail from one runaway job. Cache what you can: a prompt that starts with a large stable prefix benefits from prompt caching, covered in the API module.

## Reproducibility

Pin the action version, the CLI version, the model and the flags; pass settings explicitly and use `--bare` so the run does not depend on runner state. Save the prompt, the model, the session id and the result with each run. When behaviour changes, you want to diff the inputs, not guess. Re-run saved inputs through new configurations before rolling them out, which is exactly what the evals module formalises.

## Structured output and validation

When a program consumes the model's output, constrain and validate it. A JSON schema narrows the output shape, but the content still needs checks: enumerated labels from a fixed list, bounded string lengths, line numbers that exist in the diff, URLs from an allow list. Reject and retry or fall back when validation fails. Never pass model output to a shell, a SQL query or a template without the same escaping you would apply to user input.

## Decisions and trade-offs

Interactive mode versus automation mode: human-triggered, auditable context versus unattended coverage. Broad tools versus narrow: capability versus blast radius. One job doing everything versus separated read and act jobs: simplicity versus safety. Fresh sessions versus continuation: reproducibility versus shared context. Cheaper model versus stronger model: cost versus accuracy on your own task, to be measured.

## How it fails

Headless jobs fail by treating exit 0 as success, by silently denied tools (the job "did nothing"), by cost runaway, by prompt injection from inputs, by flaky behaviour across runner images, by expired authentication, by outputs that do not parse, and by gradual quality drift when the model or prompt changes without an eval. Shell string injection around the prompt argument is a classic implementation error.

## In production

Teams standardise a thin wrapper that builds the command from a list, applies a budget and timeout, validates the JSON result, records metrics and handles failures uniformly. Jobs run with scoped tokens, pinned versions and a clear label on AI-generated output. A small suite of saved inputs with expected properties runs on every prompt or configuration change.

## Interview angles

- "How would you add an AI code reviewer to CI safely?" Read-only token, comment-only output, narrow tools, budget and timeout, untrusted-input handling, deterministic gates for merging, logging and a label on the output.
- "What is the failure mode of trusting the exit code?" Some failures are reported in the output; check `is_error` in the JSON, not only the process status.
- "How do you prevent prompt injection in a pipeline?" Separate untrusted input from secrets and side effects, minimise capabilities, validate structured output and require approval for privileged steps.
- "How do you make runs reproducible?" Pin versions and model, use bare mode with explicit settings, record inputs and outputs, and evaluate changes on saved cases.
- "Why pass arguments as a list?" To avoid shell injection from prompts that contain user-controlled text.
