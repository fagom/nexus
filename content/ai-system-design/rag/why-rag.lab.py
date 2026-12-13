# %% [lab] 25 | Answer with and without the facts
# %%
import nexus_lab

POLICIES = {"refunds": "Refunds are accepted within 45 days.", "shipping": "We ship within two days.",
            "warranty": "Hardware has a one year warranty."}

def script(messages):
    text = messages[0].content
    return "45 days." if "45 days" in text else "Usually 30 days, I think."

nexus_lab.model(script).invoke("How long do I have to ask for a refund?").content
# %% [task] Put the fact in the prompt
# Write `lookup(question)` returning the policy whose key appears in the question (or `""`), and
# `answer(model, question)` that puts that policy in a system message before asking.
# %% [starter]
def lookup(question):
    return ""

def answer(model, question):
    return model.invoke(question).content
# %% [solution]
def lookup(question):
    return next((text for key, text in POLICIES.items() if key.rstrip("s") in question.lower()), "")

def answer(model, question):
    return model.invoke([("system", f"Use only this: {lookup(question)}"), ("human", question)]).content
# %% [check]
assert lookup("How long do I have to ask for a refund?") == POLICIES["refunds"]
assert lookup("tell me a joke") == ""
assert answer(nexus_lab.model(script), "How long for a refund?") == "45 days."
