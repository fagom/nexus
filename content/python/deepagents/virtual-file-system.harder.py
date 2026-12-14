# %% [task] Harder: paths that cannot escape
# Write class `Files(root, limit)` with `write(path, text)`: paths are resolved inside `root` (POSIX),
# raise `PermissionError` if they escape it, and `ValueError` if the total size would exceed `limit`
# characters. `read(path)` returns the text.
# %% [starter]
class Files:
    def __init__(self, root, limit):
        self.root, self.data = root, {}

    def write(self, path, text):
        self.data[self.root + "/" + path] = text

    def read(self, path):
        return self.data[self.root + "/" + path]
# %% [solution]
import posixpath

class Files:
    def __init__(self, root, limit):
        self.root, self.limit, self.data = root.rstrip("/"), limit, {}

    def _path(self, path):
        full = posixpath.normpath(posixpath.join(self.root, path))
        if not full.startswith(self.root + "/"):
            raise PermissionError(path)
        return full

    def write(self, path, text):
        key = self._path(path)
        if sum(len(v) for k, v in self.data.items() if k != key) + len(text) > self.limit:
            raise ValueError("over the size limit")
        self.data[key] = text

    def read(self, path):
        return self.data[self._path(path)]
# %% [check]
f = Files("/work", 10)
f.write("a/b.txt", "12345")
assert f.read("a/./b.txt") == "12345"
f.write("a/b.txt", "1234567890")
for bad in ("../x", "/etc/passwd", "a/../../x", "../workshop/x"):
    try:
        f.write(bad, "")
        raise AssertionError(bad)
    except PermissionError:
        pass
try:
    f.write("c", "1")
    raise AssertionError("limit")
except ValueError:
    pass
