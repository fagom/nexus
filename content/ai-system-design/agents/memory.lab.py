# %% [lab] 35 | Short-term and long-term memory
# %%
import nexus_lab
from langgraph.store.memory import InMemoryStore

store = InMemoryStore()
store.put(("users", "ada"), "diet", {"fact": "vegetarian"})
[(i.key, i.value) for i in store.search(("users", "ada"))]
# %% [task] Remember, recall and compact
# Write `remember(store, user, key, fact)`, `recall(store, user)` returning facts sorted by key, and
# `compact(model, messages, keep=4)`: if there are more than `keep` messages, replace the older ones with one
# `("system", "Summary: ...")` written by the model.
# %% [starter]
def remember(store, user, key, fact):
    pass

def recall(store, user):
    return []

def compact(model, messages, keep=4):
    return messages
# %% [solution]
def remember(store, user, key, fact):
    store.put(("users", user), key, {"fact": fact})

def recall(store, user):
    return [i.value["fact"] for i in sorted(store.search(("users", user)), key=lambda i: i.key)]

def compact(model, messages, keep=4):
    if len(messages) <= keep:
        return messages
    old, recent = messages[:-keep], messages[-keep:]
    summary = model.invoke("Summarise:\n" + "\n".join(f"{r}: {t}" for r, t in old)).content
    return [("system", f"Summary: {summary}"), *recent]
# %% [check]
s = InMemoryStore()
remember(s, "bo", "b", "likes tea"); remember(s, "bo", "a", "lives in Pune"); remember(s, "bo", "a", "lives in Goa")
assert recall(s, "bo") == ["lives in Goa", "likes tea"], recall(s, "bo")
assert recall(s, "cy") == [], "One user must not see another's memory"
msgs = [("user", f"m{i}") for i in range(10)]
m = nexus_lab.model(["earlier chat"])
out = compact(m, msgs, 4)
assert out == [("system", "Summary: earlier chat"), *msgs[-4:]]
assert compact(nexus_lab.model([]), msgs[:3], 4) == msgs[:3], "Short histories need no model call"
