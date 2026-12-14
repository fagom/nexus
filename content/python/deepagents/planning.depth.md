## The plan as external memory

`write_todos` records steps with a status of pending, in progress or completed. It changes nothing in the world. Its value is that the plan stays in view as the conversation grows, so the agent can see what remains, and people watching can see its intentions.

## Good plans

Steps should be checkable: "run the tests and confirm they pass", not "improve quality". Plans should change when facts change; a step that turns out wrong should be revised, not marked done.

## Worked example: verifying the claim

```python
def finished_honestly(result, required_files):
    open_items = [t["content"] for t in result.get("todos", []) if t["status"] != "completed"]
    missing = [f for f in required_files if f not in result.get("files", {})]
    return {"ok": not open_items and not missing, "open": open_items, "missing": missing}
```

A final message saying the work is complete is only a claim. This checks the plan and the outputs, which are facts in the state. It still cannot show the content is correct: for that, run tests, validate a schema or review a sample.

## Decisions and trade-offs

- **Plan first or act first?** Planning helps long tasks and adds a turn to short ones.
- **Show the plan to the user?** It builds trust and invites correction before effort is spent.
- **Require approval of the plan** for expensive or risky work.

## How it fails

- A plan written once and ignored.
- Items marked complete without the work, especially after a tool error.
- Very fine steps that cost more in bookkeeping than in work.
- The original requirement missing from the plan and therefore never met.

## In production

Store plan snapshots with the trace; comparing them with tool calls shows where runs go wrong. Alert on runs where the same step stays in progress for many turns. For important tasks, have code or a separate reviewer check the deliverable against the original request rather than against the agent's own plan.

## Debugging it

Read the sequence of todo updates, not only the last one. Healthy runs add detail as facts arrive and close items one at a time. Warning signs are a list rewritten from scratch every few steps, many items marked done in one update with no tool calls between them, and an item that stays in progress while the agent works on something else. Each points to a different fix: a clearer goal, a verification step, or smaller items.

## Testing it

The plan is data, so check it with code. Assert that at most one item is in progress, that completed items do not silently disappear, and that the run does not report success while items remain open. In evaluations, compare the claims in the plan with the world: if it says the tests pass, run them.

## Writing tasks that can be verified

A good item names an outcome that someone else could check: "add a failing test for the empty input case", not "look into the parser". Items should be small enough to finish in a few steps and ordered so that risky unknowns come early. If discovering something changes the approach, the plan should change and say why. A plan that never changes on a hard task usually means it is not being consulted.

## Interview follow-ups

**Why keep the plan outside the conversation?** It survives summarising and stays visible after many steps, when early messages have lost influence or been removed.

**Does planning always help?** No. For a two-step task it adds calls and tokens. It pays off on long tasks with several dependent parts.

**How do you stop an agent declaring victory?** Require evidence for completion, check it in code or with a separate reviewer, and treat its own report as a claim.

**What should a person see?** The list with statuses. It is a cheap, readable progress view and a natural point to interrupt and redirect.

## Under load

Every update to the plan is a model call's worth of tokens and the list is carried in later calls, so hundreds of tiny items are expensive and unhelpful. Keep a plan to a screenful and group detail into files. For work that outlives one run, store the plan somewhere durable with a timestamp, and treat it as possibly stale on return: check the world before continuing, because files may have changed and items may already be done by someone else.

## Failure to plan for

An item that cannot be completed. The agent needs a way to mark it blocked in words, say why and either continue with independent items or ask. Without that, it tends to retry until the step limit or to mark the item done anyway, which is the worse of the two.

## Check yourself

Write a five-item plan for adding pagination to an endpoint, with a check for each item. Then suppose item two shows that the database query cannot be ordered stably: rewrite the plan and say what you would tell the user.
