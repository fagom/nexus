# %% [lab] 45 | Project: a chat service core
# Assemble prompts, stay inside a budget and account for every token.
# %%
import nexus_lab

def count(text):
    return len(str(text).split())

model = nexus_lab.model(lambda m: f"reply to: {m[-1].content[:20]}")
model.invoke("hello there").content
# %% [task] Build the request
# Write `build(system, history, user, budget)` returning a list of `(role, text)`: system first, the new
# user message last, and as many of the most recent history turns as fit in `budget` words.
# %% [starter]
def build(system, history, user, budget):
    return [("user", user)]
# %% [solution]
def build(system, history, user, budget):
    used = count(system) + count(user)
    kept = []
    for role, text in reversed(history):
        if used + count(text) > budget:
            break
        used += count(text)
        kept.append((role, text))
    return [("system", system), *reversed(kept), ("user", user)]
# %% [check]
h = [("user", "a b c"), ("assistant", "d e f"), ("user", "g h")]
assert build("s", h, "u", 100) == [("system", "s"), *h, ("user", "u")]
assert build("s", h, "u", 7) == [("system", "s"), h[1], h[2], ("user", "u")], build("s", h, "u", 7)
# %% [task] The session
# Write `Session(model, system, budget)` with `send(text) -> str` using `build`, remembering both turns, and
# adding the reply's `usage_metadata` into `self.tokens` (keys `input_tokens`, `output_tokens`).
# %% [starter]
class Session:
    def __init__(self, model, system, budget=200):
        self.model, self.tokens = model, {"input_tokens": 0, "output_tokens": 0}

    def send(self, text):
        return ""
# %% [solution]
class Session:
    def __init__(self, model, system, budget=200):
        self.model, self.system, self.budget, self.history = model, system, budget, []
        self.tokens = {"input_tokens": 0, "output_tokens": 0}

    def send(self, text):
        reply = self.model.invoke(build(self.system, self.history, text, self.budget))
        self.history += [("user", text), ("assistant", reply.content)]
        for k in self.tokens:
            self.tokens[k] += reply.usage_metadata[k]
        return reply.content
# %% [check]
sizes = []
def script(messages):
    sizes.append(sum(count(m.content) for m in messages))
    return "ok " * 10
s = Session(nexus_lab.model(script), "be brief", budget=40)
for i in range(6):
    assert s.send(f"question {i}").strip().startswith("ok")
assert max(sizes) <= 40, f"A request went over budget: {sizes}"
assert len(sizes) == 6 and sizes[1] > sizes[0], "History should be included"
assert s.tokens["output_tokens"] > 0 and s.tokens["input_tokens"] > s.tokens["output_tokens"] / 2
