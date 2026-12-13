# %% [lab] 35 | Route, store and stream a conversation
# A small simulation of the chat service behind an assistant.
# %%
import nexus_lab

small = nexus_lab.model(lambda m: "Hi there!")
large = nexus_lab.model(lambda m: "Here is a careful step by step answer.")
for chunk in large.stream("explain"):
    print(chunk.content, end="|")
# %% [task] The turn handler
# Write `turn(db, chat_id, text, small, large)`: append the user message to `db[chat_id]`, use `large` when
# the text has more than 20 words or contains `"code"`, else `small`, pass the **whole chat** to the model,
# store the reply and return `(reply_text, "small" | "large")`.
# %% [starter]
def turn(db, chat_id, text, small, large):
    return small.invoke(text).content, "small"
# %% [solution]
def turn(db, chat_id, text, small, large):
    chat = db.setdefault(chat_id, [])
    chat.append(("user", text))
    hard = len(text.split()) > 20 or "code" in text.lower()
    reply = (large if hard else small).invoke(chat).content
    chat.append(("assistant", reply))
    return reply, "large" if hard else "small"
# %% [check]
sizes = []
s = nexus_lab.model(lambda m: (sizes.append(len(m)), "s")[1])
l = nexus_lab.model(lambda m: (sizes.append(len(m)), "l")[1])
db = {}
assert turn(db, 1, "hi", s, l) == ("s", "small")
assert turn(db, 1, "write code for me", s, l) == ("l", "large")
assert turn(db, 2, "word " * 30, s, l)[1] == "large"
assert sizes == [1, 3, 1], f"Send each chat its own history: {sizes}"
assert [r for r, _ in db[1]] == ["user", "assistant", "user", "assistant"]
