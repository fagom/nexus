# %% [task] Harder: when the documents do not answer
# Write `grounded(question_words, passages, answer)`: passages are texts. Return `answer` only if some
# passage shares at least two words with the question and every `[n]` in the answer refers to a real
# passage, with at least one citation; otherwise `"I don't know."`.
# %% [starter]
def grounded(question_words, passages, answer):
    return answer
# %% [solution]
import re

def grounded(question_words, passages, answer):
    q = {w.lower() for w in question_words}
    relevant = any(len(q & set(re.findall(r"\w+", p.lower()))) >= 2 for p in passages)
    cited = [int(n) for n in re.findall(r"\[(\d+)\]", answer)]
    ok = relevant and cited and all(1 <= n <= len(passages) for n in cited)
    return answer if ok else "I don't know."
# %% [check]
p = ["Express shipping costs 12 dollars.", "Returns are accepted within 30 days."]
q = ["express", "shipping", "price"]
assert grounded(q, p, "It is 12 dollars [1].") == "It is 12 dollars [1]."
for bad in (grounded(q, p, "12 dollars."), grounded(q, p, "12 [3]"), grounded(["moon", "landing"], p, "1969 [1]"), grounded(q, [], "x [1]")):
    assert bad == "I don't know."
