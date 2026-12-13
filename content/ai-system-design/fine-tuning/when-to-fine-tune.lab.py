# %% [lab] 20 | Prompt, retrieve or fine-tune?
# %%
cases = {
    "answers must cite this week's policy": "needs changing facts",
    "output must always be our JSON style, prompt already tried": "needs consistent behaviour",
    "summarise a document the user pastes": "the model can already do it",
}
list(cases)
# %% [task] Encode the decision
# Write `choose(facts_change, behaviour_gap, prompt_tried, examples)` returning `"retrieval"` when the need
# is changing facts, otherwise `"fine-tune"` only when there is a behaviour gap that prompting did not close
# **and** at least 200 examples; otherwise `"prompting"`.
# %% [starter]
def choose(facts_change, behaviour_gap, prompt_tried, examples):
    return "fine-tune"
# %% [solution]
def choose(facts_change, behaviour_gap, prompt_tried, examples):
    if facts_change:
        return "retrieval"
    if behaviour_gap and prompt_tried and examples >= 200:
        return "fine-tune"
    return "prompting"
# %% [check]
assert choose(True, True, True, 9999) == "retrieval"
assert choose(False, True, True, 500) == "fine-tune"
for args in [(False, True, False, 500), (False, True, True, 50), (False, False, False, 0)]:
    assert choose(*args) == "prompting", args
