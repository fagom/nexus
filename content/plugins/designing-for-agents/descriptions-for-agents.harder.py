# %% [task] Harder: A tiny router
# Write `route(skills, request, min_hits=2)` returning the name of the skill whose keywords overlap the request's words the most, counting shared keywords (use `keywords` on the request too). Return `None` when the best count is below `min_hits`, or when two skills tie for best.
# %% [starter]
def route(skills, request, min_hits=2):
    return None
# %% [hint]
# Compute a count per skill, then look at the top two.
# %% [solution]
def route(skills, request, min_hits=2):
    words = keywords(request)
    counts = sorted(((len(keywords(d) & words), n) for n, d in skills.items()), reverse=True)
    if not counts or counts[0][0] < min_hits:
        return None
    if len(counts) > 1 and counts[1][0] == counts[0][0]:
        return None
    return counts[0][1]
# %% [check]
cases = [("please review the diff for bugs", "review"), ("summarize this pull request for reviewers", "pr-summary"),
         ("tidy and format the code", "format"), ("what is the weather", None), ("pull request", None)]
for req, want in cases:
    got = route(skills, req)
    assert got == want, (req, got, want)
assert route({}, "anything") is None
# the table is the point: every should-not-trigger row must hold as well
table = {"format the source files": "format", "describe this pull request": "pr-summary"}
assert all(route(skills, q) == w for q, w in table.items()), {q: route(skills, q) for q in table}
