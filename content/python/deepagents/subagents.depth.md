## Delegation

The main agent calls a `task` tool naming a subagent and describing the job. The subagent works with its own fresh context and returns one final message. Intermediate searches and dead ends stay out of the parent's context.

## Briefing

The subagent knows only what the description says, plus its own system prompt. A good brief gives the goal, the constraints, what is already known and the shape of the answer wanted. "Look into the bug" is not a brief.

## Worked example

```python
reviewer = {
    "name": "security-reviewer",
    "description": "Reviews one file for security problems. Give it the path.",
    "system_prompt": (
        "Read the file you are given. Report only problems you can point to by line, "
        "each with an example of how it would be exploited. Reply 'none found' otherwise."
    ),
    "tools": [],
}
# agent = create_deep_agent(model=model, tools=tools, subagents=[reviewer])
```

The description tells the parent when to choose this helper and what to pass. The system prompt demands evidence and allows an empty result, which discourages invented findings. An empty tool list keeps the reviewer from changing anything beyond what the built-in file tools allow, so check which tools a subagent really receives in your version.

## Decisions and trade-offs

- **Delegate or do it directly?** Delegation saves context and costs a cold start: the helper rediscovers what the parent knew.
- **Parallel helpers** reduce elapsed time and multiply cost and load.
- **A cheaper model** for simple subtasks can save much, if evaluated.

## How it fails

- A vague brief producing an answer to a different question.
- The parent accepting the report without checking.
- Two helpers editing the same file.
- Recursive delegation growing without limit.

## In production

Attribute tokens and latency to each subagent. Limit concurrency and depth. Treat a subagent's report as input that may be wrong, and verify anything consequential. Where helpers can write, give them separate areas or serialise the writes.

## Debugging it

Read the brief and the reply for each delegation. A weak result usually follows a weak brief: no goal, no boundaries, no statement of what to return. A parent that ignores a good result often received it as a wall of prose with the answer buried in it. Ask for a fixed shape, such as findings with locations, and what could not be determined.

## Testing it

Test each subagent alone on representative briefs. Test the parent with a stub that returns a good report, a wrong one, an empty one and an error, and check that it verifies before relying on it. Count total tokens across parent and children, since the parent's figure alone hides most of the spend.

## Permissions and limits

Give a subagent only the tools its job needs. A researcher that reads web pages should not be able to send mail or write to the repository, which limits what an injected instruction can do. Cap depth so that subagents do not spawn further subagents without bound, cap how many run at once to respect provider rate limits, and give each a deadline so one stuck worker does not stall the whole task.

## Interview follow-ups

**Main benefit?** Context isolation: the parent receives a conclusion instead of fifty pages of search results.

**Main cost?** The child starts without the parent's knowledge, so it rereads, and anything omitted from the brief is lost.

**When should work run in parallel?** When the parts do not depend on each other and do not write the same things. Otherwise order them.

**Can a child's report be trusted?** Treat it like a colleague's first draft: check anything that will be acted on.

## Under load

Fan-out multiplies everything: ten subagents mean ten growing contexts, ten sets of tool calls and ten chances to hit a rate limit. Cap how many run together, give each a budget of steps and tokens, and make the parent cope with a missing report. Cancel children when the parent is cancelled, or they keep spending after nobody wants the answer. Record each delegation with its brief, duration, cost and outcome, which shows which kinds of delegation are worth keeping and which the parent could do itself.

## Failure to plan for

Two children return findings that contradict each other. The parent should check the source or report the disagreement, not average it away.

## Check yourself

Write the brief for a subagent that must find why a nightly job is slow. Include the goal, what is already known, what it may touch, when to stop and the exact shape of the reply. Then read it as someone with no other context and ask what you would have to guess.

Finally, say how the parent would check the top finding before acting on it, what it would do if the reply said that no cause could be found, and how much that whole delegation is allowed to cost in tokens and minutes.
