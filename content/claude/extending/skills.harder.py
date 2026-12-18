# %% [task] Harder: Pass arguments in
# Write `substitute_args(body, args, names=())`. `args` is the text typed after `/name`; split it on whitespace into words.
# In `body`, `$ARGUMENTS` becomes the whole `args` text, and `$<name>` becomes the word at the same position as `<name>` in
# `names`. If NO placeholder was used and `args` is not empty, append `"\n\nARGUMENTS: " + args`. Unknown `$words` stay as written.
# %% [starter]
def substitute_args(body, args, names=()):
    return body
# %% [hint]
# `re.sub(r"\$(\w+)", fn, body)`: in `fn` look the word up (`ARGUMENTS`, or a name), set a `used` flag, or return the match unchanged.
# %% [solution]
import re

def substitute_args(body, args, names=()):
    words, used = args.split(), []
    def fn(m):
        word = m.group(1)
        if word == "ARGUMENTS":
            used.append(1)
            return args
        if word in names and names.index(word) < len(words):
            used.append(1)
            return words[names.index(word)]
        return m.group(0)
    out = re.sub(r"\$(\w+)", fn, body)
    if not used and args:
        out += "\n\nARGUMENTS: " + args
    return out
# %% [check]
assert substitute_args("Fix issue $ARGUMENTS now", "123 urgent") == "Fix issue 123 urgent now"
assert substitute_args("Deploy $env from $branch", "staging main", ["env", "branch"]) == "Deploy staging from main"
assert substitute_args("Run the checks.", "extra words") == "Run the checks.\n\nARGUMENTS: extra words"
assert substitute_args("Run the checks.", "") == "Run the checks."
assert substitute_args("Cost is $5 and $HOME", "x") == "Cost is $5 and $HOME\n\nARGUMENTS: x"
