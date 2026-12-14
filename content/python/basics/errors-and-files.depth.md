## The exception hierarchy

Catch the most specific class you can act on. `except Exception` catches ordinary errors; a bare `except` also catches `KeyboardInterrupt` and `SystemExit`, which makes programs hard to stop. When translating a low-level error into one meaningful to your caller, use `raise ConfigError(...) from e` so the original cause stays in the traceback.

Python favours trying and handling failure over checking first. Checking that a file exists and then opening it leaves a gap in which it can disappear; opening it and catching `FileNotFoundError` does not.

## Context managers

`with` guarantees cleanup on success, exception and early return. It applies to files, locks, database transactions and anything with an `__enter__` and `__exit__`, or a generator wrapped by `contextlib.contextmanager`.

Since Python 3.11, `ExceptionGroup` and `except*` represent several failures at once, as happens when concurrent tasks fail together.

## Files and paths

Use `pathlib.Path` for joining and inspecting paths. Text mode decodes bytes using an encoding; always pass `encoding="utf-8"` so behaviour does not depend on the machine. Binary mode is for anything that is not text. For CSV, open with `newline=""` and use the `csv` module, which handles quoting that `split(",")` does not.

## Writing safely

Writing directly over a file destroys the old content at the moment of opening. A crash part way leaves a truncated file. Write to a temporary file in the same directory, flush and `os.fsync` if it must survive power loss, then `os.replace` it over the target, which is atomic on the same filesystem.

## Worked example: saving state without corrupting it

```python
import json, os, tempfile
from pathlib import Path

class StateError(Exception):
    pass

def load(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise StateError(f"{path} is damaged") from e

def save(path: Path, state: dict) -> None:
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(state, f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
```

`load` treats two failures differently. A missing file is a normal first run. A damaged file is not: returning `{}` would let the next save overwrite the only copy of the data, so it raises instead, keeping the cause attached with `from e`.

`save` writes a temporary file in the same directory, because a rename across filesystems is not atomic. `fsync` asks the operating system to put the bytes on disk before the rename. `os.replace` then swaps the file in one step, so a reader sees either the old version or the new one. The `finally` removes the temporary file if anything failed. This protects against crashes, not against two writers; concurrent updates need a lock or a database.

## Decisions and trade-offs

- **Handle or propagate?** Handle where you can do something useful: retry, use a fallback, or tell the user. Elsewhere let it travel up.
- **Exceptions or return values?** Exceptions cannot be ignored by accident. A returned `None` or result object suits outcomes that are expected and frequent.
- **Custom classes** are worth it when callers branch on them.
- **Read all or stream?** Reading all is simple and fine for configuration. Stream anything whose size you do not control.

## How it fails

- `except Exception: pass` turns a bug into silent wrong data, discovered much later.
- Logging only `str(e)` loses the traceback; some exceptions have an empty message.
- A platform default encoding works on a laptop and fails in a container.
- A path built from user input, such as `../../etc/passwd`, escapes the intended folder. Resolve it and check it is still inside the base directory.
- Partial writes leave a corrupt file that crashes the next start.
- Disk full or permission errors surface only on flush or close.

## In production

Log an exception once, at the place that handles it, with `logger.exception` to keep the stack, and with identifiers that let you find the affected request. Logging and re-raising at every layer produces five copies of one failure.

At the top of a request handler or job, catch everything, record it and return a clean error without internal details. Elsewhere be narrow.

Assume files are temporary in containers: the filesystem usually disappears with the instance, so durable data belongs in a database or object storage. Set size limits on uploads and on decompressed archives, clean up temporary files with `tempfile` context managers, and never trust a file name supplied by a user.

## Debugging it

Read a traceback from the bottom: the last line says what failed, the frames above say how you got there. When an exception was wrapped, the "direct cause" section holds the original, which is why `raise New(...) from error` matters. A swallowed exception shows up much later as a strange value, so search for broad `except` blocks when a bug seems to have no origin.

## Testing it

Assert that the right exception type is raised for bad input, and test the cleanup path: after a failure, is the temporary file gone and the old file intact? Use `tmp_path` in pytest so tests never touch real data.

In review, ask of every handler: what exactly can be caught here, can this code do something useful about it, and will someone be able to find out that it happened? A handler that answers no to all three should be removed.
