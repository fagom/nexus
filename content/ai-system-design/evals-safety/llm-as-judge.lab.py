# %% [lab] 35 | Trust, but calibrate, the judge
# %%
import nexus_lab

def biased(messages):
    a, b = messages[-1].content.split("\nA: ")[1].split("\nB: ")
    return "A" if len(a) >= len(b) else "B"      # this judge likes long answers

nexus_lab.model(biased).invoke("Q: capital?\nA: Paris\nB: It could be many cities").content
# %% [task] Cancel position bias and measure agreement
# Write `judge_pair(judge, q, x, y)`: ask with x first and y first; return `"x"` or `"y"` only if both orders
# agree, else `"tie"`. Write `kappa(human, model)`: Cohen's kappa for two equal-length label lists.
# %% [starter]
def judge_pair(judge, q, x, y):
    return "x" if judge.invoke(f"Q: {q}\nA: {x}\nB: {y}").content == "A" else "y"

def kappa(human, model):
    return sum(a == b for a, b in zip(human, model)) / len(human)
# %% [solution]
def judge_pair(judge, q, x, y):
    ask = lambda a, b: judge.invoke(f"Q: {q}\nA: {a}\nB: {b}").content.strip()
    first, second = ask(x, y), ask(y, x)
    if first == "A" and second == "B":
        return "x"
    if first == "B" and second == "A":
        return "y"
    return "tie"

def kappa(human, model):
    n = len(human)
    observed = sum(a == b for a, b in zip(human, model)) / n
    expected = sum(human.count(l) * model.count(l) for l in set(human) | set(model)) / n**2
    return 1.0 if expected == 1 else (observed - expected) / (1 - expected)
# %% [check]
assert judge_pair(nexus_lab.model(biased), "q", "a long wordy answer", "ok") == "x"
assert judge_pair(nexus_lab.model(lambda m: "A"), "q", "one", "two") == "tie", "A judge that always says A must give a tie"
assert abs(kappa([1, 1, 0, 0], [1, 1, 0, 0]) - 1) < 1e-9
assert abs(kappa([1] * 9 + [0], [1] * 10)) < 1e-9, "Always saying yes is no better than chance"
