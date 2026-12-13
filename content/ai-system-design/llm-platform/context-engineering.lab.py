# %% [lab] 45 | Offload and compact
# %%
import nexus_lab

history = [{"role": "user", "text": "find the failing test"},
           {"role": "tool", "text": "LOG " * 500},
           {"role": "assistant", "text": "It is test_login."},
           {"role": "tool", "text": "short result"},
           {"role": "user", "text": "fix it"}]
sum(len(m["text"].split()) for m in history)
# %% [task] Keep the window small and recoverable
# Write `compact(history, files, max_words=50)`: replace every **tool** message longer than `max_words` with
# `"[saved to tool_<i>.txt]"`, putting the full text in `files`. Return a new list; keep other messages as
# they are.
# %% [starter]
def compact(history, files, max_words=50):
    return history
# %% [solution]
def compact(history, files, max_words=50):
    out = []
    for i, m in enumerate(history):
        if m["role"] == "tool" and len(m["text"].split()) > max_words:
            name = f"tool_{i}.txt"
            files[name] = m["text"]
            m = {"role": "tool", "text": f"[saved to {name}]"}
        out.append(m)
    return out
# %% [check]
files = {}
out = compact(history, files)
assert out[1]["text"] == "[saved to tool_1.txt]" and files == {"tool_1.txt": history[1]["text"]}
assert out[3] == history[3] and out[0] == history[0] and len(out) == 5
assert history[1]["text"].startswith("LOG"), "Do not modify the original"
assert sum(len(m["text"].split()) for m in out) < 30
