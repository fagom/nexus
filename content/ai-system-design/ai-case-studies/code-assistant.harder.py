# %% [task] Harder: keep secrets out of the prompt
# Write `context(files, budget)`: `files` is a list of `(path, text)` in priority order. Skip `.env` files
# and any file containing `"PRIVATE KEY"`; replace values of lines like `API_KEY = "..."` (names ending
# `KEY`, `TOKEN` or `SECRET`) with `"[removed]"`. Add whole files while total length stays within `budget`.
# %% [starter]
def context(files, budget):
    return "".join(t for _, t in files)[:budget]
# %% [solution]
import re

def context(files, budget):
    out = ""
    for path, text in files:
        if path.split("/")[-1].startswith(".env") or "PRIVATE KEY" in text:
            continue
        text = re.sub(r'(\w*(?:KEY|TOKEN|SECRET)\s*=\s*)(["\']).*?\2', r'\1"[removed]"', text)
        if len(out) + len(text) <= budget:
            out += text
    return out
# %% [check]
files = [(".env", "A=1\n"), ("k.pem", "-----BEGIN PRIVATE KEY-----"), ("a.py", 'API_KEY = "sk-123"\nx = 1\n'),
         ("big.py", "y" * 500), ("b.py", "DB_TOKEN='abc'\n"), ("src/.env.local", "Z")]
out = context(files, 100)
assert "sk-123" not in out and "abc" not in out and "PRIVATE" not in out and "A=1" not in out and "Z" not in out
assert out == 'API_KEY = "[removed]"\nx = 1\nDB_TOKEN="[removed]"\n', out
