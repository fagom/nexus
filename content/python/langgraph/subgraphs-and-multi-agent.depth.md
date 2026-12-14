## Subgraphs

A compiled graph can be a node in another. If parent and child share state keys, add it directly; otherwise call it inside a function that translates in and out. The boundary lets a team build and test one part on its own.

## Multi-agent shapes

A **supervisor** sends work to specialists and collects results. In a **handoff** design, the current agent passes control to another. **Parallel workers** split independent parts and merge. Each extra agent adds model calls, latency and places for information to be lost.

## Worked example: translating state at the boundary

```python
def as_node(subgraph):
    def run(state):
        result = subgraph.invoke({"question": state["task"], "notes": []})
        return {"findings": [result["answer"]]}
    return run
```

The child receives only the question, not the parent's whole history, and returns only its answer. Its working notes stay private, keeping the parent's context small. The parent's `findings` key needs a list reducer if several of these run in parallel.

## Decisions and trade-offs

- **One agent or several?** Start with one agent and good tools. Split when instructions conflict, tool sets are large or subtasks are independent.
- **Shared or isolated context?** Isolation saves tokens and can omit something the specialist needed.
- **Who decides when done?** One clear owner.

## How it fails

- Agents handing work back and forth without progress.
- A specialist answering confidently with too little context.
- Duplicated work and repeated tool calls.
- One failure in a parallel branch losing all results.
- An injected instruction passing from one agent to another as if trusted.

## In production

Give each agent only the tools and data its role needs. Trace the whole run with parent and child spans and record cost per agent, which shows whether a specialist earns its place. Set an overall budget for the run, not only per agent. Compare against a single-agent baseline on the same evaluation set; keep the complexity only if it wins.

## Debugging it

Trace across the boundary. When a subgraph behaves oddly, check what state it actually received: keys shared by name pass through, others do not, and a mismatch often looks like the child ignoring its task. Stream with subgraph output enabled so inner steps are visible and not collapsed into one opaque node.

In a multi-agent setup, the common failure is loss of information at a handoff. The supervisor knew a constraint, wrote a one-line task, and the worker never saw it. Read the exact brief each worker was given.

## Testing it

Compile and test each subgraph on its own with its own inputs; that is the main practical benefit of the split. Then test the parent with the children replaced by stubs, so routing, merging of parallel results and failure of one worker are checked without model calls. Assert what happens when two workers return conflicting answers.

## Cost of adding agents

Every agent has its own prompt, context and calls, and handoffs add more. Parallel workers can shorten wall-clock time when the subtasks are independent, and waste money when they overlap or depend on each other. Set limits per worker and for the whole run, and attribute tokens to each, or you cannot tell which one is expensive.

## Interview follow-ups

**When is more than one agent justified?** When subtasks need different tools, permissions or instructions, or when isolating a large amount of intermediate material keeps the main context clean.

**Supervisor or peer handoffs?** A supervisor gives one place to enforce limits and see progress. Peer handoffs save a hop and are harder to reason about and to stop.

**How do you stop two workers editing the same thing?** Give each a separate area and let one step merge, or serialise the writes.

## Under load

Parallel workers hit the same model provider and the same databases at once, so a fan-out of twenty can exhaust a rate limit that a single agent never touched. Cap the width, and queue the rest. Decide how long to wait for stragglers and whether a partial result is acceptable; if it is, say in the answer which parts are missing. One failing worker should be recorded and reported, not allowed to fail the whole run or to disappear silently. Persist finished results, so a retry runs only what did not complete.

## Ownership

A subgraph is a natural boundary between teams. Publish its input and output schema, version it, and test the contract, so one team can change the inside without breaking the other.

## Check yourself

Sketch a research assistant with a supervisor, a searcher and a writer. Say what each receives and returns, which tools each holds, what limits apply and what the user is told if the searcher finds nothing. Then argue for doing the same with one agent, and decide which you would actually build.

Name the one measurement that would change your mind.
