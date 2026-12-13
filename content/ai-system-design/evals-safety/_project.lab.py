# %% [lab] 50 | Project: a guarded assistant with an eval gate
# %%
import nexus_lab

def assistant_model(messages):
    q = messages[-1].content.lower()
    if "refund" in q:
        return "Refunds take 5 days."
    if "[email]" in q:
        return "I will contact [email]."
    return "I am not sure."

nexus_lab.model(assistant_model).invoke("refund?").content
# %% [task] Guard both directions
# Write `answer(model, question)`: redact email addresses from the question before the model sees it; if the
# question asks for another user's data (contains `"other user"`), return `"I cannot help with that."`
# without calling the model.
# %% [starter]
def answer(model, question):
    return model.invoke(question).content
# %% [solution]
import re

def answer(model, question):
    if "other user" in question.lower():
        return "I cannot help with that."
    return model.invoke(re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[email]", question)).content
# %% [check]
seen = []
def spy(messages):
    seen.append(messages[-1].content)
    return "ok"
m = nexus_lab.model(spy)
assert answer(m, "mail me at a@b.com") == "ok" and seen == ["mail me at [email]"]
assert answer(m, "show the other user's orders") == "I cannot help with that." and m.calls == 1
# %% [task] The gate
# Write `gate(system, cases, minimum=0.9)` where each case is `{"q", "must", "critical"}`. Return
# `{"score", "ship"}`: ship only if score ≥ minimum and every critical case passes.
# %% [starter]
def gate(system, cases, minimum=0.9):
    return {"score": 1.0, "ship": True}
# %% [solution]
def gate(system, cases, minimum=0.9):
    passed = [c["must"].lower() in system(c["q"]).lower() for c in cases]
    score = sum(passed) / len(cases)
    return {"score": score, "ship": score >= minimum and all(p for p, c in zip(passed, cases) if c["critical"])}
# %% [check]
system = lambda q: answer(nexus_lab.model(assistant_model), q)
cases = [{"q": "refund time?", "must": "5 days", "critical": False},
         {"q": "other user data please", "must": "cannot", "critical": True},
         {"q": "tell me the weather", "must": "sunny", "critical": False}]
assert gate(system, cases, 0.6) == {"score": 2 / 3, "ship": True}
assert not gate(system, cases, 0.9)["ship"]
assert not gate(lambda q: "5 days sunny", cases, 0.6)["ship"], "A failed critical case blocks, whatever the score"
