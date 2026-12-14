## What a deep agent adds

`create_deep_agent` wraps the ordinary agent loop with tools for planning (`write_todos`), a file system for working notes (`ls`, `read_file`, `write_file`, `edit_file`), and the ability to delegate to subagents. These address the problems of long tasks: losing the goal, filling the context and doing everything in one thread of thought.

## When it earns its cost

Research across many sources, multi-file changes and other work with many dependent steps benefit. A question answered in one or two calls does not: the extra instructions and tools cost tokens on every turn and give the model more ways to wander.

## Worked example

```python
from deepagents import create_deep_agent

def research_agent(model, search):
    return create_deep_agent(
        model=model,
        tools=[search],
        system_prompt=(
            "Research the question. Plan first. Save each source's key facts to a file "
            "with its address. Write the answer to /report.md, citing those addresses. "
            "If the sources do not settle the question, say so."
        ),
    )

# result = research_agent(model, search).invoke(
#     {"messages": [("human", "...")]}, {"recursion_limit": 60})
# report = result["files"].get("/report.md")
```

The prompt says where intermediate facts go and what the deliverable is, so success can be checked by looking for a file rather than reading a chat reply. The limit bounds a run that would otherwise continue. The caller must handle a missing report.

## Decisions and trade-offs

- **Deep agent, simple agent or workflow?** Choose the least autonomy that does the job.
- **Long runs** produce better results on hard tasks and cost more, and a wrong early assumption propagates further.
- **Frameworks** save work and hide prompts you are paying for; read them.

## How it fails

- Declaring success with the plan unfinished.
- Drifting from the question after many steps.
- Unbounded cost from repeated searching.
- Instructions found in a fetched page being obeyed.

## In production

Run long tasks as background jobs with status, cancellation and a budget in money and time. Keep the trace and the files for audit. Grant no ability to change external systems without approval. Evaluate whole tasks on their outcome, several times each, since results vary between runs.

## Debugging it

Because planning, files and delegation are built in, a failing run can be long. Look at the artefacts first: the todo list shows what the agent believed it was doing, and the files show what it actually produced. A list marked complete beside an empty output file tells you where to read in the transcript. Then check which instructions were in force; your system prompt is added to a substantial built-in one, and contradictions between them produce erratic behaviour.

## Testing it

Use a scripted model to check that your tools, permissions and limits are wired correctly. For behaviour, define tasks with verifiable end states, such as a file with a required content or a passing test, and run each several times. Record success rate, steps, tokens and duration. A change that raises success by a little and triples cost is a decision, not an obvious improvement.

## Limits you should set

Bound the number of steps, total tokens, wall-clock time and the size of what may be written. Decide which tools need approval. Run anything that executes commands in an isolated environment with no credentials it does not need. These limits come from your code and your infrastructure; the model's good intentions are not one of them.

## Interview follow-ups

**What does a deep agent add over a plain tool loop?** Explicit planning, a file system for offloading context, and subagents for isolating work. They help on long tasks and add overhead on short ones.

**How would you decide whether to use it?** Try the simplest design on real tasks first. Move up when you can show that it fails because of context growth or losing track of steps.

**Who is responsible for the result?** You are. Verify outcomes with checks the agent cannot edit.

## Under load

A long-running agent is a background job, with everything that implies: a queue, a worker, saved progress, cancellation and a way to see status. Provider rate limits are shared by the parent and every subagent, so a few concurrent runs can use the whole allowance. Set concurrency per user and in total. Keep the versions of model, prompts and tools with each run's record, or a change in success rate cannot be explained. Watch outcomes over time: completion rate, cost per completed task and the share needing human help.

## Failure to plan for

The run dies half way. Decide which work is kept, which is redone, and which external actions must not happen twice.

## Check yourself

Pick a task, such as upgrading a dependency in a repository. Say what the plan would contain, what goes into files, what a subagent would do, which command proves success and which action needs a person.
