# %% [lab] 35 | A better request
# %%
files = {"src/client.py": "def retry(): ...\n", "tests/test_client.py": "def test_retry(): ...\n"}
prompt = "Make @src/client.py stop retrying after five attempts, then run the tests."
print(prompt)
# %%
# The loop from the last lesson, provided: it runs the model until it answers without a tool call.
def run_loop(model, tools, messages, max_turns=8):
    for _ in range(max_turns):
        reply = model(messages)
        messages.append({"role": "assistant", "content": reply})
        calls = [b for b in reply if b["type"] == "tool_use"]
        if not calls:
            return "".join(b["text"] for b in reply if b["type"] == "text"), messages
        results = [{"type": "tool_result", "tool_use_id": c["id"], "content": str(tools[c["name"]](**c["input"]))} for c in calls]
        messages.append({"role": "user", "content": results})
    raise RuntimeError("turn limit")
# %% [task] Expand @ mentions
# Write `expand_mentions(prompt, files)`. `files` maps path to content. Find each `@path` in the prompt (a path is made of
# letters, digits, `.`, `_`, `/` and `-`, and the `@` is not preceded by a letter or digit, so an email is not a mention).
# Keep the prompt text unchanged and append, for each DISTINCT mention that exists in `files`, in order of first appearance,
# a section `\n\n[<path>]\n<content>`. Mentions of unknown paths add nothing.
# %% [starter]
def expand_mentions(prompt, files):
    return prompt
# %% [hint]
# `re.findall(r"(?<![A-Za-z0-9])@([\w./-]+)", prompt)` finds the paths. Trailing punctuation such as a final `.` belongs to the
# sentence: strip trailing dots from each path before looking it up.
# %% [solution]
import re

def expand_mentions(prompt, files):
    seen, out = [], prompt
    for path in re.findall(r"(?<![A-Za-z0-9])@([\w./-]+)", prompt):
        path = path.rstrip(".")
        if path in files and path not in seen:
            seen.append(path)
            out += f"\n\n[{path}]\n{files[path]}"
    return out
# %% [check]
files = {"a.py": "A\n", "b/c.py": "C\n"}
assert expand_mentions("no mentions", files) == "no mentions"
got = expand_mentions("Compare @b/c.py with @a.py and @b/c.py again, ask me@a.py", files)
assert got == "Compare @b/c.py with @a.py and @b/c.py again, ask me@a.py\n\n[b/c.py]\nC\n\n\n[a.py]\nA\n", repr(got)
assert expand_mentions("Look at @missing.py.", files) == "Look at @missing.py."
assert expand_mentions("Fix @a.py.", files) == "Fix @a.py.\n\n[a.py]\nA\n"
# %% [task] Find the gaps in a request
# Write `request_gaps(prompt)`. Return the list of missing parts, in this order, from `["goal", "scope", "check"]`.
# `goal` is missing when the prompt has fewer than four words. `scope` is missing when it contains no `@` mention
# and no path (a word containing `/` or ending in `.py`, `.ts`, `.js`, `.java` or `.md`). `check` is missing when it
# contains none of the words test, tests, run, verify, check, lint, build, passes (case-insensitive, whole words).
# This is a heuristic, a teaching aid and not a judge of quality.
# %% [starter]
def request_gaps(prompt):
    return []
# %% [hint]
# Use `re.findall(r"[A-Za-z']+", prompt.lower())` for words, and a set for the check words.
# %% [solution]
import re

def request_gaps(prompt):
    words = prompt.split()
    lower = set(re.findall(r"[a-z']+", prompt.lower()))
    gaps = []
    if len(words) < 4:
        gaps.append("goal")
    has_path = any("/" in w or w.rstrip(".,").endswith((".py", ".ts", ".js", ".java", ".md")) for w in words)
    if "@" not in prompt and not has_path:
        gaps.append("scope")
    if not lower & {"test", "tests", "run", "verify", "check", "lint", "build", "passes"}:
        gaps.append("check")
    return gaps
# %% [check]
assert request_gaps("Fix it") == ["goal", "scope", "check"], request_gaps("Fix it")
assert request_gaps("Make retry stop after five attempts in src/client.py") == ["check"]
assert request_gaps("Make @src/client.py stop after five attempts, then run the tests") == []
assert request_gaps("Improve the error messages in the client") == ["scope", "check"]
assert request_gaps("Run the tests") == ["goal", "scope"] or request_gaps("Run the tests") == ["goal", "scope"]
