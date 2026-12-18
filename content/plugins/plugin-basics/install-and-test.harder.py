# %% [task] Harder: Where does a marketplace come from
# Write `marketplace_source(s)` returning `(kind, ref)`. `kind` is `"local"` for a path starting with `./` or `../`; `"hosted-json"` for an `https://` URL ending in `marketplace.json`; `"git"` for any other `https://`, `http://` or `ssh://` URL, or one starting with `git@`; and `"github"` for `owner/repo`
# (letters, digits, `_`, `.` and `-` in each part), optionally followed by `#<ref>` to pin a branch or tag. `ref` is the part after `#` for github and `None` otherwise. Anything else raises `ValueError`.
# %% [starter]
def marketplace_source(s):
    return ("local", None)
# %% [hint]
# Test the URL and path forms first; the owner/repo form is a regex.
# %% [solution]
import re

def marketplace_source(s):
    if s.startswith(("./", "../")):
        return ("local", None)
    if s.startswith("https://") and s.endswith("marketplace.json"):
        return ("hosted-json", None)
    if s.startswith(("https://", "http://", "ssh://", "git@")):
        return ("git", None)
    m = re.fullmatch(r"([\w.-]+/[\w.-]+)(?:#(.+))?", s)
    if m:
        return ("github", m.group(2))
    raise ValueError(f"unrecognised marketplace source: {s!r}")
# %% [check]
assert marketplace_source("./my-marketplace") == ("local", None) and marketplace_source("../shared/market") == ("local", None)
assert marketplace_source("https://example.com/team/marketplace.json") == ("hosted-json", None)
assert marketplace_source("https://github.com/acme/plugins.git") == ("git", None)
assert marketplace_source("git@github.com:acme/plugins.git") == ("git", None)
assert marketplace_source("acme/plugins") == ("github", None)
assert marketplace_source("acme/plugins#v2") == ("github", "v2")
for bad in ("plugins", "", "my market", "a/b/c"):
    try:
        marketplace_source(bad)
        raise AssertionError(f"expected ValueError for {bad!r}")
    except ValueError:
        pass
