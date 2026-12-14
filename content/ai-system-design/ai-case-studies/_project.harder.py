# %% [task] Harder: the model is down
# Write `answer(question, models, cache)`: return `cache[question]` if present. Otherwise try each
# `(name, fn)` in order, skipping ones that raise `ConnectionError` or `TimeoutError` or return an empty
# string. Return `(text, source)` with source `"cache"`, the model name, or `("Please try again later.",
# "none")`. Cache only model answers.
# %% [starter]
def answer(question, models, cache):
    name, fn = models[0]
    cache[question] = fn(question)
    return cache[question], name
# %% [solution]
def answer(question, models, cache):
    if question in cache:
        return cache[question], "cache"
    for name, fn in models:
        try:
            text = fn(question)
        except (ConnectionError, TimeoutError):
            continue
        if text:
            cache[question] = text
            return text, name
    return "Please try again later.", "none"
# %% [check]
def down(q):
    raise ConnectionError
cache = {}
models = [("big", down), ("empty", lambda q: ""), ("small", lambda q: "hi")]
assert answer("q", models, cache) == ("hi", "small")
assert answer("q", [("big", down)], cache) == ("hi", "cache")
assert answer("z", [("big", down)], cache) == ("Please try again later.", "none")
assert "z" not in cache, "do not cache the failure"
