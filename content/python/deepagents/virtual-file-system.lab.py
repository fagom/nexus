# %% [lab] 30 | Work through files
# %%
import nexus_lab
from deepagents import create_deep_agent
from deepagents.backends.utils import create_file_data

model = nexus_lab.model([{"tool": "read_file", "args": {"file_path": "/brief.md"}},
                         {"tool": "write_file", "args": {"file_path": "/summary.md", "content": "Ship on Friday."}},
                         "Saved."])
state = create_deep_agent(model=model).invoke({
    "messages": [("user", "Summarise the brief")],
    "files": {"/brief.md": create_file_data("The release is planned for Friday.")},
})
{path: f["content"] for path, f in state["files"].items()}
# %% [task] Offload long tool results
# Write `offload(files, name, text, limit=200)`: if `text` is longer than `limit`, save it in the dict
# `files` at `/results/<name>.txt` and return `"saved to <path>: <first 50 characters>"`; otherwise return
# the text unchanged.
# %% [starter]
def offload(files, name, text, limit=200):
    return text
# %% [solution]
def offload(files, name, text, limit=200):
    if len(text) <= limit:
        return text
    path = f"/results/{name}.txt"
    files[path] = text
    return f"saved to {path}: {text[:50]}"
# %% [check]
files = {}
assert offload(files, "a", "short") == "short" and not files
long = "x" * 500
note = offload(files, "search", long)
assert files == {"/results/search.txt": long}, "Keep the full text in the file"
assert note == "saved to /results/search.txt: " + "x" * 50, note
