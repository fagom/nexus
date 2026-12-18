## Determinism is the point

The model is probabilistic: it follows instructions most of the time. Engineering controls need to hold all of the time. Hooks are the bridge: they place deterministic code at fixed points of a probabilistic loop. This gives a clean division of labour. Use the model for judgement (what to change), and use hooks for invariants (what must never happen, what must always happen afterwards). The strongest agent setups keep the list of invariants short, express each as a hook with a test, and leave everything else to the model.

## Fail open or fail closed

Every guard must decide what happens when it breaks. In the default protocol a crashing hook (exit 1, missing interpreter, timeout) is a non-blocking error, so the guarded action proceeds: the guard **fails open**. For policy that matters, configure `onFailure: "block"` so a broken guard **fails closed**, and accept the cost that a missing dependency now stops work until it is fixed. A reasonable compromise is fail-open for convenience hooks (formatters, notifications) and fail-closed for security hooks (secret protection, destructive command blocks). Whichever you pick, make it a conscious decision and test the failure path, not just the success path.

## Latency and blast radius

A hook runs on the critical path of each matching event. A 200 ms check on every file read adds up across hundreds of calls. Keep guards narrow (specific matchers and `if` filters), keep scripts quick, and move slow work to asynchronous handlers where the result is not needed immediately. Mind the blast radius too: a hook runs with your full user permissions, so a bug can delete files as easily as the model could. Write hooks defensively: quote variables, validate input, avoid `eval`, and never build shell commands from `tool_input` without escaping.

## Hooks as an audit and observability layer

Because every tool call passes through the harness, hooks are a natural place to record what an agent did: tool name, arguments, result summary, duration and the session id. Shipping those events to a log store or OpenTelemetry pipeline gives you a replayable trace of agent behaviour, which supports incident review, cost attribution and, importantly, evals: the same recorded trajectories can later be graded. Keep sensitive values out of the log and apply retention rules.

## Testing hooks

A hook is a program with a clear interface (JSON in; exit code and output out), which makes it unusually testable. Build a small set of fixture events (an allowed command, a blocked command, a malformed input, a missing field) and assert the exit code and stdout for each. Include the failure cases: no `jq`, empty stdin, huge input. Run these tests in CI whenever hook scripts change. The plugins track's evals module extends this to hook suites shipped inside plugins.

## Decisions and trade-offs

Hooks versus permission rules: rules are declarative and cheap, hooks are code and flexible; prefer a rule when it expresses the policy. Hooks versus instructions: instructions are free but unreliable, hooks are reliable and cost latency and maintenance. Command hooks versus prompt hooks: deterministic and fast versus flexible and fallible. Project hooks versus personal hooks: shared guarantees versus individual freedom, and project hooks need review because they execute on every teammate's machine.

## How it fails

Hooks fail through the wrong exit code, corrupted JSON stdout, environment drift between machines, path assumptions, slow scripts that make the tool unusable, Stop loops, and silent no-ops from a mis-specified matcher or an event that does not support matchers. They also fail socially: a hook nobody understands is deleted or bypassed at the first annoyance, so document why each exists.

## In production

Teams keep hook scripts in the repository under `.claude/hooks/`, reference them via `CLAUDE_PROJECT_DIR`, review them like CI code, test them in CI, set `onFailure: "block"` on security guards, and layer managed settings above for organisation-wide rules. They log every tool call to a central store, add a Stop-time quality gate matched to the repository's checks, and revisit hooks whenever the agent's tools or the repository layout change.

## Interview angles

- "How do you make an AI coding agent obey a rule every time?" Enforce it in the harness with a hook or a permission rule, not an instruction.
- "What exit code blocks a hook, and what happens on exit 1?" Exit 2 blocks and returns stderr as the reason; exit 1 is non-blocking, so the action proceeds unless `onFailure` is `block`.
- "Two hooks disagree; who wins?" The strictest: deny, then defer, then ask, then allow.
- "Fail open or closed?" Decide per hook; security guards should fail closed, convenience hooks open.
- "How would you audit what an agent did?" A PostToolUse hook that logs every call with session id and result summary to a central store.
