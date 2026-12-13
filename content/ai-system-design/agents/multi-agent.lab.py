# %% [lab] 35 | Orchestrator and workers
# %%
import asyncio
import nexus_lab

def worker_script(messages):
    return f"notes on {messages[-1].content}"

(await nexus_lab.model(worker_script).ainvoke("latency")).content
# %% [task] Plan, fan out, combine
# Write `async orchestrate(planner, worker, writer, goal)`: the planner returns one subtask per line; run
# the worker on every subtask **concurrently**; give the writer the goal and all notes, in subtask order.
# A failing subtask contributes `"(failed: <subtask>)"`.
# %% [starter]
async def orchestrate(planner, worker, writer, goal):
    return writer.invoke(goal).content
# %% [solution]
async def orchestrate(planner, worker, writer, goal):
    plan = [s.strip() for s in planner.invoke(goal).content.splitlines() if s.strip()]
    results = await asyncio.gather(*(worker.ainvoke(s) for s in plan), return_exceptions=True)
    notes = [f"(failed: {s})" if isinstance(r, Exception) else r.content for s, r in zip(plan, results)]
    return writer.invoke(f"Goal: {goal}\n" + "\n".join(notes)).content
# %% [check]
seen = []
def write(messages):
    seen.append(messages[-1].content)
    return "report"
def work(messages):
    t = messages[-1].content
    if t == "cost":
        raise RuntimeError("boom")
    return f"notes:{t}"
out = await orchestrate(nexus_lab.model(["latency\ncost\n\nrisk\n"]), nexus_lab.model(work), nexus_lab.model(write), "review")
assert out == "report"
body = seen[0]
assert "review" in body and body.index("notes:latency") < body.index("(failed: cost)") < body.index("notes:risk"), body
