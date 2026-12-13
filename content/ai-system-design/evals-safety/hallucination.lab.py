# %% [lab] 30 | Check claims against sources
# %%
import re

source = "The library opens at 9 and closes at 18 on weekdays. Membership costs 500 rupees."
answer = "The library opens at 9. Membership costs 900 rupees. It has a cafe."
re.split(r"(?<=\.)\s+", answer)
# %% [task] Flag unsupported sentences
# Write `unsupported(answer, source)` returning sentences that contain a number not in the source, or whose
# words of 4+ letters overlap the source by less than half.
# %% [starter]
def unsupported(answer, source):
    return []
# %% [solution]
def unsupported(answer, source):
    words = lambda t: set(re.findall(r"[a-z]{4,}", t.lower()))
    nums, known = set(re.findall(r"\d+", source)), words(source)
    bad = []
    for s in re.split(r"(?<=\.)\s+", answer.strip()):
        w = words(s)
        if not set(re.findall(r"\d+", s)) <= nums or (w and len(w & known) / len(w) < 0.5):
            bad.append(s)
    return bad
# %% [check]
out = unsupported(answer, source)
assert out == ["Membership costs 900 rupees.", "It has a cafe."] or out == ["Membership costs 900 rupees."], out
assert "Membership costs 900 rupees." in out
assert unsupported("Membership costs 500 rupees.", source) == []
assert unsupported("Parking is completely free forever.", source), "Invented facts without numbers count too"
