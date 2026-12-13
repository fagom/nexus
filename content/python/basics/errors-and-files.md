## Exceptions

`try`, `except SomeError as e`, `else` for the success path, `finally` for cleanup. Define an exception class when callers need to tell your failures apart.

## Files

`with open(path, encoding="utf-8") as f:` then iterate lines for large files instead of reading everything.
