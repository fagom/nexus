### What this is about
An agent can read files, write them and call the network, and it can be tricked by text it reads. So a **policy** in code decides what is allowed. Both checks here are classic places where naive string matching is bypassed.

### What you need to know
- **Deny by default**: anything not explicitly allowed is refused.
- `posixpath.normpath(posixpath.join(ROOT, path))` resolves `..`.
- `startswith("/work/repo")` also matches `/work/repo-evil`: include the slash.
- `urllib.parse.urlsplit(url)` gives `scheme`, `hostname`, `port`, `username`. Never search the URL as text.

### What you'll do
Run the first cell to see how `..` escapes a folder. Then do both tasks.

## Task 1
Write `allowed_path(path)`: True only if the path, resolved against `ROOT`, is `ROOT` or inside it, and the file name does not start with `.env`.

Write `decide(action, target)`:
| action and target | answer |
|---|---|
| read an allowed path | `"allow"` |
| write an allowed path | `"ask"` |
| network to `pypi.org` | `"ask"` |
| anything else | `"deny"` |

## Task 2
Write `allowed(url, hosts)`: True only for an `https` URL whose host is **exactly** one of `hosts`, on no port or 443, with no user name or password. A malformed URL is False, not an exception.
