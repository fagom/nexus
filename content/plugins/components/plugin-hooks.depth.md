## Hooks are deterministic control in a probabilistic system

A prompt asks the model to behave; a hook makes a behaviour happen regardless. That is the reason to use hooks for anything that must always hold: formatting, blocking dangerous commands, logging for audit, injecting context at session start. The cost is that hooks are code you must maintain and test, and that they run on the user's machine with the user's permissions. Use a hook when you need a guarantee, and a skill when you need judgement.

## Testing without a session

Treat the hook script as a thin adapter over a pure function. The adapter reads standard input, parses JSON, calls the function and maps its result to an exit code and standard error. The function is easy to test with a table of events and expected verdicts, and the table doubles as documentation of the policy. Keep a directory of sample events (one per rule, including the near misses), run it in CI, and add a case for every incident. Also test the adapter once end to end by piping a sample event through the real script, since path and permission bugs live there.

## Exit codes and feedback

Blocking with exit 2 and a message makes the model part of the control loop: it reads the reason and adapts. Messages should state the rule and the alternative. Avoid noisy output on success, since it is added to context and costs tokens. Non-zero codes other than 2 surface as errors without blocking, which is a useful signal for a guard that is misbehaving but a poor way to enforce policy.

## Matchers, cost and blast radius

Each hook invocation is a process spawn. A hook matched to every tool call runs hundreds of times in a long session. Narrow matchers reduce latency and reduce the chance that a bug in the hook affects unrelated work. For security-relevant hooks, narrow matchers also make it clear what is covered and what is not. Document the coverage honestly: a guard that matches the shell tool does not cover a command run through a server's tool.

## Merging and precedence

Hooks from the plugin file, the manifest and the marketplace entry combine under defined rules, and plugin hooks run alongside the user's and project's hooks. Because several hooks can match one call, design for composition: each should do one thing, be idempotent, and not assume it runs first or last. When two disagree, a block from any pre-call hook wins.

## Decisions and trade-offs

Guard in a hook or in permission rules: permission rules are the real boundary and are simpler for allow and deny lists; hooks handle logic that rules cannot express, such as inspecting a command's content. Fail open or closed: availability versus assurance. One hooks file or several: simplicity versus separation of concerns. Shell script or another language: a shell script is dependency-free; a compiled or interpreted program can be more testable but needs its runtime on the user's machine.

## How it fails

Hooks fail by missing the executable bit, by wrong paths after install, by blocking with the wrong code, by slow startup repeated on every call, by dependence on tools not present on the user's machine, by state lost on update, and by a guard whose pattern a variant command slips past. A hook that fails quietly looks like a hook that was never installed, so log to the data directory when debugging.

## In production

Teams keep policy as a tested function, ship small scripts, narrow matchers, keep state in the data directory, document what each hook enforces, review hook changes as security-relevant, and back guards with permission rules.

## Interview angles

- "How does a command hook communicate?" Event JSON on standard input; exit code and standard error out; 0 allows, 2 blocks.
- "How do you test a hook?" Put the logic in a function, test it with sample events, and pipe one through the real script.
- "Why not rely on a prompt for a safety rule?" A prompt is advisory; a hook is enforced.
- "Where does a plugin hook keep state?" In the persistent data directory, not the root.
- "Is a regex guard a security boundary?" No; back it with permission rules.
