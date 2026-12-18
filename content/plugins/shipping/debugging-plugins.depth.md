## Debugging as elimination

Plugin faults are configuration and plumbing far more often than logic. The efficient strategy is elimination in dependency order: the marketplace must exist before an install can succeed, an install before enabling, enabling before loading, loading before the session sees it. Each step has a command that proves it. Work from the top, record what each command said, and the first discrepancy is the fault. People skip to the interesting part (the hook logic) and lose an hour to a disabled plugin.

## Observability you build in

A plugin that cannot explain itself is hard to debug on someone else's machine. Give hooks and servers an opt-in debug log in the data directory, with the event received, the rule that fired and the exit decision, and keep it free of secrets and conversation content. Have scripts print a one-line reason on failure, since that line reaches the user. Provide a self-check command or skill that reports the plugin version, the options it sees and whether its prerequisites (interpreters, binaries) are present. These cost little and turn a back-and-forth with a user into one message.

## Reproducibility

Reproduce in a clean environment: a scratch home directory, a fresh clone, no other plugins. Bugs that vanish there were interactions: a duplicate hook, a competing skill, an override at another scope. Bugs that remain are yours. Keep a minimal reproduction recipe in the issue template: version, scope, operating system, the validate output and the exact event for a hook.

## Exit codes as an interface

A hook's contract with the harness is its exit code and its output. Exit 2 is a decision; 126 and 127 are environment faults; other non-zero codes are crashes that the harness tolerates. Because a crashing guard allows the action, a security-relevant guard should be written so that unexpected exceptions result in an explicit decision, deliberately, and tested. For convenience guards, failing open is acceptable, but log the failure so it does not hide.

## A support playbook

Write the answers to the five most common reports before they arrive. "Nothing happens": walk the chain. "It ran twice": look for the original project configuration. "Permission denied": check the executable bit and the path. "It asks for a value I already gave": check the scope the option was stored under. "It worked yesterday": check whether an update arrived, compare the capability diff and pin the previous version while you investigate. A playbook turns a stressful report into a checklist, and each answer can link to the lesson step that explains it.

## Keeping the evidence

When something fails, capture before changing anything: the validate output, the list and details output, the version, the scope and the exact event or request. Changing things first destroys the state you were trying to understand. A habit of saving a short report file for each investigation also builds a library of failure modes that informs the next release's tests.

## Decisions and trade-offs

Verbose logging helps debugging and risks leaking data and bloating context; make it opt-in and bounded. Defensive scripts that swallow errors keep sessions running and hide faults; log what you swallow. Strict validation in CI finds problems early and may block harmless changes; choose strict for released plugins and lenient for experiments.

## How it fails

Debugging goes wrong by skipping steps, trusting a stale session, testing against the wrong copy, mistaking an environment fault for a logic fault, and ignoring the validator's warnings until one of them is the cause. Plugins fail to be debuggable when they emit no reasons, depend on tools they do not check for, or store state that cannot be inspected.

## In production

Teams keep a troubleshooting section in each plugin's README that mirrors the five-step chain, ship sample events for each hook rule, run validate and the hook tests in CI, and ask reporters for the version, scope, validate output and debug log.

## Interview angles

- "A plugin's skill does not appear. What do you check?" Marketplace added, plugin installed and enabled at the expected scope, load errors in the panel, validate on the source, then reload; also look for a replaced default folder.
- "How do you tell a hook that blocked from one that crashed?" Exit 2 is a block; 126 and 127 are start failures; other non-zero codes are non-blocking errors.
- "Do hooks cost context?" No; they run in the harness. Skills, agents and server tools do.
- "Why test in a clean directory?" To rule out the original configuration also loading.
- "How would you make a plugin supportable?" A self-check, an opt-in debug log, clear error messages and a troubleshooting section.
