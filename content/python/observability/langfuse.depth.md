## What it provides

Langfuse is an open-source platform for traces, prompt versions, datasets and scores, and can be self-hosted, which keeps data on your own machines. Your application sends events to it with its SDK or through OpenTelemetry. The SDK interfaces change between major versions, so follow the documentation for the version you install.

## What to send

One trace per request, with a session and a user identifier that is meaningless outside your system, the release, spans for each step and scores when feedback or evaluation arrives.

## Worked example: keeping secrets out

```python
import re

PATTERNS = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[email]"),
    (re.compile(r"\b(?:sk|pk)-[A-Za-z0-9_-]{8,}"), "[key]"),
    (re.compile(r"\b\d(?:[ -]?\d){12,18}\b"), "[number]"),
]

def mask(value):
    if isinstance(value, str):
        for pattern, label in PATTERNS:
            value = pattern.sub(label, value)
        return value
    if isinstance(value, dict):
        return {k: mask(v) for k, v in value.items()}
    if isinstance(value, list):
        return [mask(v) for v in value]
    return value
```

Applying this before export, through the SDK's masking hook, means sensitive strings never leave the process. Patterns catch common shapes only; names and free-text secrets slip through, so also avoid sending fields you do not need.

## Decisions and trade-offs

- **Hosted or self-hosted?** Hosting saves operations work; self-hosting keeps control of data and makes you the operator of its database and upgrades.
- **Capture content or only metadata?** Content helps debugging and raises privacy obligations.
- **Sampling** reduces cost and may miss the rare bad run.

## How it fails

- Keys committed to the repository.
- A self-hosted instance with no backups or access control.
- Events lost because a short script exits before flushing.
- Treating the dashboard as monitoring: it needs alerts as well.

## In production

Keep the keys in a secret store, restrict who can read traces, set retention, and test that a user's data can be deleted. Make the application work normally when the platform is unreachable.

## Debugging it

If traces do not show up, check in order: the keys and host are set in the process that runs the code, that host is reachable from it, the client is flushed before the process exits, and the server's own logs show the ingestion. A short script that sends one trace and prints any error settles it quickly. Traces split into many single-span entries mean the parent context was not carried through your calls.

## Testing it

Make observability optional in tests: with no keys configured, the application must behave the same. Test your masking function on its own, since it is the last guard before data leaves. Never let a tracing failure fail a user request; export in the background and swallow and count export errors.

## Running it yourself

Self-hosting keeps prompts and outputs on your infrastructure and makes you the operator. That means backups, upgrades and their migrations, disk growth, access control and retention. A trace store holds some of the most sensitive data in the system, because it records exactly what users typed. Limit who can read it, delete on a schedule, and be able to remove one person's data.

Check the current documentation of the version you run for attribute names and SDK calls; these tools change quickly.

## Interview follow-ups

**What do you gain over application logs?** Nested view of a whole run, token and cost accounting, linking of scores to the exact trace, and datasets built from real traffic.

**How do you use traces to improve quality?** Sample low-scored or complained-about runs, find the failing step, add the case to an evaluation set, fix, and confirm with that set before release.

**What is the cost?** Storage, an extra dependency to operate, and care over privacy. Sampling and short retention reduce all three.

## Under load

A busy agent produces many observations per request, so the trace store grows faster than the application database. Estimate it from requests per day, observations per request and the size of prompts and outputs, then set sampling and retention to fit. Send from a background queue with a bounded size, and make sure an unreachable server costs a request nothing. Separate projects or environments so test traffic does not distort production dashboards.

## Using what you collect

Traces that nobody reads are cost without benefit. Set a regular time to look at the worst and a random sample, score them, and turn recurring failures into evaluation cases.

## Check yourself

Plan the rollout: what is masked, who can log in, how long traces are kept, how test traffic is separated and how you would delete one user's records on request. Then stop the Langfuse server in a test environment and confirm that the application does not notice, apart from a counted warning.

Name the person who will upgrade it and restore it from a backup.
