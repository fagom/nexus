## 1
`int("abc")` raises `ValueError`. If the current function does not handle it, the caller gets it, and so on up the stack until something does, or the program stops with a traceback. Read a traceback from the bottom: the last line names the error and the lines above show the path.

## 2
`except FileNotFoundError:` handles the case you expect and lets bugs surface. A bare `except:` also swallows typos and Ctrl-C. To add context, `raise ConfigError(f"cannot load {path}") from e` keeps the original as the cause. Use `finally` for cleanup that must happen.

## 3
`with open(path) as f:` closes the file when the block ends, whether it ends normally or by an exception. The same form releases locks and database transactions. Without it, a failure between open and close leaks the handle, and enough leaks stop the program opening anything.

## 4
`json.load(f)` turns a file into dictionaries and lists. `csv.DictReader` yields each row as a dictionary, and all values arrive as strings. State `encoding="utf-8"` rather than relying on the machine's default. Treat file contents from others as untrusted and check them.
