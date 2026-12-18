# %% [task] Harder: A safe memory
# Write a class `Memory` holding files in a dict. `write(path, text)` stores text, `read(path)` returns it (raise `FileNotFoundError` when missing) and `list(prefix="")` returns the sorted
# paths that start with `prefix`. Clean every path first: split on `/`, drop empty and `.` segments, and join with `/`. Raise `ValueError` for an absolute path (starts with `/`),
# for a `..` segment, and for a path that is empty after cleaning.
# %% [starter]
class Memory:
    def __init__(self):
        self.files = {}

    def write(self, path, text):
        pass

    def read(self, path):
        return ""

    def list(self, prefix=""):
        return []
# %% [hint]
# One `_clean(path)` method used by all three, and the prefix in `list` should be cleaned too when it is not empty.
# %% [solution]
class Memory:
    def __init__(self):
        self.files = {}

    def _clean(self, path):
        if path.startswith("/"):
            raise ValueError("absolute path")
        parts = [p for p in path.split("/") if p not in ("", ".")]
        if ".." in parts:
            raise ValueError("path escapes the memory directory")
        if not parts:
            raise ValueError("empty path")
        return "/".join(parts)

    def write(self, path, text):
        self.files[self._clean(path)] = text

    def read(self, path):
        key = self._clean(path)
        if key not in self.files:
            raise FileNotFoundError(key)
        return self.files[key]

    def list(self, prefix=""):
        p = self._clean(prefix) if prefix else ""
        return sorted(k for k in self.files if k.startswith(p))
# %% [check]
m = Memory()
m.write("notes/api.md", "Use v2.")
m.write("./notes//todo.md", "Ship it.")
m.write("prefs.md", "Short answers.")
assert m.read("notes/todo.md") == "Ship it." and m.read("./prefs.md") == "Short answers."
assert m.list() == ["notes/api.md", "notes/todo.md", "prefs.md"]
assert m.list("notes") == ["notes/api.md", "notes/todo.md"]
for bad in ("../secrets.txt", "/etc/passwd", "notes/../../x", "", "./"):
    try:
        m.write(bad, "x")
        raise AssertionError(f"expected ValueError for {bad!r}")
    except ValueError:
        pass
try:
    m.read("missing.md")
    raise AssertionError("expected FileNotFoundError")
except FileNotFoundError:
    pass
