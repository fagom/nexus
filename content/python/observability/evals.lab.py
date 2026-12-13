# %% [lab] 35 | Evaluate before you ship
# %%
import nexus_lab

cases = [{"q": "2+2", "must": "4"}, {"q": "capital of France", "must": "Paris"}, {"q": "3*3", "must": "9"}]
model = nexus_lab.model(lambda m: {"2+2": "4", "capital of France": "It is Paris.", "3*3": "6"}[m[-1].content])
[(c["q"], model.invoke(c["q"]).content) for c in cases]
# %% [task] An eval harness
# Write `evaluate(system, cases)` where `system(q)` returns text. A case passes if `must` appears in the
# answer (ignore case). A case that raises fails. Return `{"score": fraction, "failed": [questions]}`.
# %% [starter]
def evaluate(system, cases):
    return {"score": 1.0, "failed": []}
# %% [solution]
def evaluate(system, cases):
    failed = []
    for c in cases:
        try:
            ok = c["must"].lower() in system(c["q"]).lower()
        except Exception:
            ok = False
        if not ok:
            failed.append(c["q"])
    return {"score": 1 - len(failed) / len(cases) if cases else 0.0, "failed": failed}
# %% [check]
answers = {"2+2": "4", "capital of France": "PARIS", "3*3": "6"}
r = evaluate(answers.__getitem__, cases)
assert r["failed"] == ["3*3"] and abs(r["score"] - 2 / 3) < 1e-9, r
r = evaluate(lambda q: 1 / 0, cases[:1])
assert r == {"score": 0.0, "failed": ["2+2"]}, "An error is a failure, not a crash"
