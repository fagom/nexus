# %% [lab] 40 | Routing descriptions
# %%
skills = {
    "review": "Review a diff for real bugs. Use when asked to review changes or a pull request.",
    "pr-summary": "Summarize a pull request for reviewers. Use when asked to describe or summarize a pull request.",
    "format": "Format source files with the project formatter. Use when asked to tidy or format code.",
    "helper": "Helps with things.",
}
STOP = {"a", "an", "the", "to", "for", "of", "or", "and", "use", "when", "asked", "with", "in", "on", "is", "it", "this", "that"}
print(sorted(skills))
# %% [task] Score a description
# Write `check_description(desc)` returning a list of findings in this order: `"too short"` under 40 characters; `"too long"` over 300; `"no trigger"` when it lacks `use when` (any case); `"vague"` when it contains any of the words `helps`, `things`, `stuff`, `various`, `misc` (whole words, any case). A good description returns `[]`.
# %% [starter]
def check_description(desc):
    return []
# %% [hint]
# Split the lowercased text into words with a regular expression for the vague check.
# %% [solution]
import re

def check_description(desc):
    out, low = [], desc.lower()
    if len(desc) < 40:
        out.append("too short")
    if len(desc) > 300:
        out.append("too long")
    if "use when" not in low:
        out.append("no trigger")
    if set(re.findall(r"[a-z]+", low)) & {"helps", "things", "stuff", "various", "misc"}:
        out.append("vague")
    return out
# %% [check]
assert check_description(skills["review"]) == [] and check_description(skills["format"]) == []
assert check_description(skills["helper"]) == ["too short", "no trigger", "vague"], check_description(skills["helper"])
assert check_description("x" * 301 + " use when") == ["too long"] or check_description("x" * 301 + " use when") == ["too long"]
assert check_description("Handles various chores for the whole team. Use when the user asks for chores.") == ["vague"]
assert check_description("A" * 50) == ["no trigger"]
# %% [task] Find overlaps
# Write `keywords(desc)` returning the set of lowercase words (letters only) of at least 4 letters that are not in `STOP`. Then `overlaps(skills, threshold=0.4)` returning a list of `(a, b, score)` for every pair of skill names (sorted by name, `a < b`) whose Jaccard score
# (shared keywords divided by all keywords of both) is at least `threshold`, rounded to 2 decimals, ordered by score descending and then by names. Skills with no keywords are ignored.
# %% [starter]
def keywords(desc):
    return set()

def overlaps(skills, threshold=0.4):
    return []
# %% [hint]
# `itertools.combinations(sorted(skills), 2)` gives each pair once.
# %% [solution]
import itertools

def keywords(desc):
    return {w for w in re.findall(r"[a-z]+", desc.lower()) if len(w) >= 4 and w not in STOP}

def overlaps(skills, threshold=0.4):
    kw = {k: keywords(v) for k, v in skills.items()}
    out = []
    for a, b in itertools.combinations(sorted(skills), 2):
        if not kw[a] or not kw[b]:
            continue
        score = len(kw[a] & kw[b]) / len(kw[a] | kw[b])
        if score >= threshold:
            out.append((a, b, round(score, 2)))
    return sorted(out, key=lambda t: (-t[2], t[0], t[1]))
# %% [check]
assert keywords("Review a diff for real bugs. Use when asked") == {"review", "diff", "real", "bugs"}
r = overlaps(skills, 0.2)
assert r and r[0][:2] == ("pr-summary", "review"), r
assert all(a < b for a, b, _ in r)
assert overlaps(skills, 0.9) == []
assert overlaps({"a": "", "b": ""}, 0.0) == []
same = overlaps({"x": "Deploy services to staging", "y": "Deploy services to staging"}, 0.5)
assert same == [("x", "y", 1.0)], same
