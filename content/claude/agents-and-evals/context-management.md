## Why it matters

A run that reads files and runs commands accumulates tool results. Every turn pays for all of them again, and the model's attention thins. Quality, cost and latency all worsen as history grows, long before the window is full.

## Three tools

**Context editing**: the API can clear tool results and thinking blocks past thresholds you set, keeping recent ones. **Compaction**: server-side summarisation of earlier context into a block when the conversation nears a limit; keep the returned blocks in your history. **Memory**: the model reads and writes files in a directory, and the state survives restarts.

## Rules

Keep each `tool_use` paired with its `tool_result`. Append rather than edit where you can, because any change to earlier content invalidates the cached prefix from that point.
