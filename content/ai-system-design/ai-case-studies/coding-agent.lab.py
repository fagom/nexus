# %% [lab] 45 | An agent that must make the tests pass
# A scripted model proposes code; your harness runs the tests and feeds failures back.
# %%
import nexus_lab

def run_tests(source):
    ns = {}
    try:
        exec(source, ns)
        assert ns["add"](2, 3) == 5, "add(2, 3) should be 5"
    except Exception as e:
        return f"{type(e).__name__}: {e}"
    return "ok"

run_tests("def add(a, b): return a - b")
# %% [task] The edit, test, retry loop
# Write `solve(model, task, max_attempts=3)`: ask the model for source, run `run_tests`; if it fails, add the
# attempt and the failure to the messages and ask again. Return `(source, attempts)` on success, or
# `(None, max_attempts)`.
# %% [starter]
def solve(model, task, max_attempts=3):
    return model.invoke(task).content, 1
# %% [solution]
def solve(model, task, max_attempts=3):
    messages = [("user", task)]
    for attempt in range(1, max_attempts + 1):
        source = model.invoke(messages).content
        result = run_tests(source)
        if result == "ok":
            return source, attempt
        messages += [("assistant", source), ("user", f"Tests failed: {result}")]
    return None, max_attempts
# %% [check]
good, bad = "def add(a, b): return a + b", "def add(a, b): return a - b"
def script(messages):
    return good if "should be 5" in messages[-1].content else bad
assert solve(nexus_lab.model(script), "write add") == (good, 2), "Feed the failure back to the model"
m = nexus_lab.model(lambda x: bad)
assert solve(m, "write add") == (None, 3) and m.calls == 3
