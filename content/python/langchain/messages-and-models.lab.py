# %% [lab] 20 | Talk to a model
# The model is scripted unless you press "Run with real model".
# %%
import nexus_lab
from langchain_core.messages import SystemMessage, HumanMessage

model = nexus_lab.model(["A vector database stores embeddings and finds the nearest ones."])
reply = model.invoke([SystemMessage("Answer in one sentence."), HumanMessage("What is a vector database?")])
print(reply.content)
reply.usage_metadata
# %%
for chunk in nexus_lab.model(["Streaming shows words as they arrive."]).stream("Why stream?"):
    print(chunk.content, end="|")
# %% [task] Keep the conversation
# Write `Chat` with `ask(text) -> str`. It must send the **system message and the whole history** every
# time, and remember both sides.
# %% [starter]
class Chat:
    def __init__(self, model, system: str):
        self.model = model
        self.history = []

    def ask(self, text: str) -> str:
        return self.model.invoke(text).content
# %% [solution]
class Chat:
    def __init__(self, model, system: str):
        self.model = model
        self.history = [SystemMessage(system)]

    def ask(self, text: str) -> str:
        self.history.append(HumanMessage(text))
        reply = self.model.invoke(self.history)
        self.history.append(reply)
        return reply.content
# %% [check]
seen = []
def answer(messages):
    seen.append([m.type for m in messages])
    return f"reply {len(seen)}"
chat = Chat(nexus_lab.model(answer), "be brief")
assert chat.ask("one") == "reply 1" and chat.ask("two") == "reply 2"
assert seen[0] == ["system", "human"], seen
assert seen[1] == ["system", "human", "ai", "human"], f"Send the history each time, got {seen[1]}"
