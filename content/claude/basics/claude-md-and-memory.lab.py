# %% [lab] 40 | Build the context
# %%
files = {
    "/home/me/.claude/CLAUDE.md": "personal",
    "/work/CLAUDE.md": "company",
    "/work/app/CLAUDE.md": "project",
    "/work/app/CLAUDE.local.md": "mine",
}
print(sorted(files))
# %% [task] Which files load, and in what order
# Write `load_order(files, cwd, home)`. `files` maps absolute paths to text. Return the list of paths that load, in order:
# first the user file `<home>/.claude/CLAUDE.md` if present, then for each directory from `/` down to `cwd` (the outermost first)
# `CLAUDE.md`, then `.claude/CLAUDE.md`, then `CLAUDE.local.md` of that directory, for each one that exists.
# %% [starter]
def load_order(files, cwd, home):
    return []
# %% [hint]
# Build the directory chain: for `/work/app` it is `/`, `/work`, `/work/app`. Join names carefully for the root (`/CLAUDE.md`).
# %% [solution]
def load_order(files, cwd, home):
    order = []
    user = f"{home}/.claude/CLAUDE.md"
    if user in files:
        order.append(user)
    parts = [p for p in cwd.split("/") if p]
    dirs = ["/"] + ["/" + "/".join(parts[:i]) for i in range(1, len(parts) + 1)]
    for d in dirs:
        base = "" if d == "/" else d
        for name in ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md"):
            path = f"{base}/{name}"
            if path in files:
                order.append(path)
    return order
# %% [check]
files = {
    "/home/me/.claude/CLAUDE.md": "p", "/CLAUDE.md": "root", "/work/CLAUDE.md": "c",
    "/work/app/CLAUDE.local.md": "l", "/work/app/CLAUDE.md": "a", "/work/other/CLAUDE.md": "not mine",
    "/work/app/api/CLAUDE.md": "below the cwd",
}
assert load_order(files, "/work/app", "/home/me") == [
    "/home/me/.claude/CLAUDE.md", "/CLAUDE.md", "/work/CLAUDE.md", "/work/app/CLAUDE.md", "/work/app/CLAUDE.local.md"]
assert load_order({"/w/.claude/CLAUDE.md": "x"}, "/w", "/h") == ["/w/.claude/CLAUDE.md"]
assert load_order({}, "/w", "/h") == []
# %% [task] Expand imports
# Write `expand_imports(path, files, depth=4)`. Return the text of `files[path]` with imports expanded. A line that is
# exactly `@relative/path` (resolved from the directory of the file that contains it) is replaced by the imported file's
# expanded text, if that file exists in `files`; otherwise the line stays. Follow at most `depth` hops: imports found
# deeper than that stay as written. Lines inside a fenced block (between lines starting with three backticks) are
# never imports. Also remove lines that are only an HTML comment (`<!-- ... -->`).
# %% [starter]
def expand_imports(path, files, depth=4):
    return files[path]
# %% [hint]
# Recurse with `depth - 1`, and stop expanding when depth is 0. Track `in_fence`, flipping it on each line that starts
# with three backticks. Resolve with `posixpath.normpath(posixpath.join(posixpath.dirname(path), rel))`.
# %% [solution]
import posixpath, re

def expand_imports(path, files, depth=4):
    out, in_fence = [], False
    for line in files[path].split("\n"):
        if line.startswith("```"):
            in_fence = not in_fence
            out.append(line)
            continue
        if not in_fence and re.fullmatch(r"\s*<!--.*-->\s*", line):
            continue
        m = None if in_fence else re.fullmatch(r"@(\S+)", line.strip())
        if m and depth > 0:
            target = posixpath.normpath(posixpath.join(posixpath.dirname(path), m.group(1)))
            if target in files:
                out.append(expand_imports(target, files, depth - 1))
                continue
        out.append(line)
    return "\n".join(out)
# %% [check]
files = {
    "/p/CLAUDE.md": "# Project\n@docs/style.md\n<!-- note to self -->\n```\n@docs/style.md\n```\n@missing.md",
    "/p/docs/style.md": "Use tabs.\n@more.md",
    "/p/docs/more.md": "Be kind.",
}
assert expand_imports("/p/CLAUDE.md", files) == "# Project\nUse tabs.\nBe kind.\n```\n@docs/style.md\n```\n@missing.md", repr(expand_imports("/p/CLAUDE.md", files))
chain = {f"/c/{i}.md": f"level {i}\n@{i + 1}.md" for i in range(7)}
text = expand_imports("/c/0.md", chain)
assert text.split("\n")[:5] == ["level 0", "level 1", "level 2", "level 3", "level 4"], text
assert text.endswith("@5.md"), "Imports are followed at most four hops deep"
