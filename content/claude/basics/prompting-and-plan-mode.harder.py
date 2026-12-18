# %% [task] Harder: Plan first, then act
# `run_loop(model, tools, messages, max_turns=8)` is provided (it is the loop from the last lesson; it returns the
# final text and the messages). Write `plan_then_act(plan_model, act_model, tools, readonly, prompt)`.
# Phase 1 (plan mode): run the loop with every tool NOT in `readonly` replaced by a function that returns the string
# `not allowed in plan mode` and does nothing else. The final text is the plan.
# Phase 2: run the loop with the real tools, starting from the message `prompt + "\n\nApproved plan:\n" + plan`
# and `act_model`. Return `(plan, result)`.
# %% [starter]
def plan_then_act(plan_model, act_model, tools, readonly, prompt):
    pass
# %% [hint]
# Build `guarded = {n: (f if n in readonly else (lambda **kw: "not allowed in plan mode")) for n, f in tools.items()}`.
# %% [solution]
def plan_then_act(plan_model, act_model, tools, readonly, prompt):
    guarded = {n: (f if n in readonly else (lambda **kw: "not allowed in plan mode")) for n, f in tools.items()}
    plan, _ = run_loop(plan_model, guarded, [{"role": "user", "content": prompt}])
    result, _ = run_loop(act_model, tools, [{"role": "user", "content": prompt + "\n\nApproved plan:\n" + plan}])
    return plan, result
# %% [check]
edits = []
tools = {"read": lambda path: "code", "edit": lambda path, text: edits.append((path, text)) or "done"}
call = lambda i, n, inp: [{"type": "tool_use", "id": i, "name": n, "input": inp}]
say = lambda t: [{"type": "text", "text": t}]
plan_replies = iter([call("1", "read", {"path": "a.py"}), call("2", "edit", {"path": "a.py", "text": "x"}), say("PLAN: change a.py")])
seen = []
def plan_model(messages):
    seen.append(messages)
    return next(plan_replies)
act_replies = iter([call("3", "edit", {"path": "a.py", "text": "y"}), say("edited")])
act_seen = []
def act_model(messages):
    act_seen.append(messages)
    return next(act_replies)
plan, result = plan_then_act(plan_model, act_model, tools, {"read"}, "Change a.py")
assert plan == "PLAN: change a.py" and result == "edited", (plan, result)
assert edits == [("a.py", "y")], f"Only the act phase may edit: {edits}"
blocked = seen[-1][-2]["content"][0]
assert blocked["content"] == "not allowed in plan mode", blocked
assert "Approved plan:\nPLAN: change a.py" in act_seen[0][0]["content"], act_seen[0][0]
