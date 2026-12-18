# %% [lab] 45 | A guarded loop
# %%
import json

def results_message(response, registry):
    out = []
    for b in response["content"]:
        if b.get("type") != "tool_use":
            continue
        block = {"type": "tool_result", "tool_use_id": b["id"]}
        fn = registry.get(b["name"])
        if fn is None:
            block.update(content=f"unknown tool: {b['name']}", is_error=True)
        else:
            try:
                res = fn(**b["input"])
                block["content"] = res if isinstance(res, str) else json.dumps(res)
            except Exception as e:
                block.update(content=f"error: {e}", is_error=True)
        out.append(block)
    return {"role": "user", "content": out} if out else None

def text_of(response):
    return "".join(b["text"] for b in response["content"] if b.get("type") == "text")

def scripted(responses):
    it = iter(responses)
    def call(messages):
        return next(it)
    return call

def tool_turn(name, input, id="t", tokens=100):
    return {"stop_reason": "tool_use", "usage": {"input_tokens": tokens, "output_tokens": 0},
            "content": [{"type": "tool_use", "id": id, "name": name, "input": input}]}

def final(text, tokens=100):
    return {"stop_reason": "end_turn", "usage": {"input_tokens": tokens, "output_tokens": 0},
            "content": [{"type": "text", "text": text}]}
print(text_of(final("ready")))
# %% [task] Write the guard
# Write a class `LoopGuard(max_turns=10, max_tokens=50000, max_repeats=3)` with a method `check(tokens, calls)`. Call it once after every model turn that asked for tools:
# `tokens` is that turn's total token use and `calls` is a list of `(tool_name, input_dict)` pairs. It counts turns, adds up tokens and counts how often each identical
# call (same name and same input) has been seen. It returns `None` to carry on, or the first reason that applies, checked in this order: `"stuck"` when any identical call has now been made
# `max_repeats` times, `"budget"` when total tokens exceed `max_tokens`, `"turn_limit"` when the number of checked turns has reached `max_turns`.
# %% [starter]
class LoopGuard:
    def __init__(self, max_turns=10, max_tokens=50000, max_repeats=3):
        pass

    def check(self, tokens, calls):
        return None
# %% [hint]
# Keep a `Counter` keyed by `(name, json.dumps(input, sort_keys=True))`.
# %% [solution]
from collections import Counter

class LoopGuard:
    def __init__(self, max_turns=10, max_tokens=50000, max_repeats=3):
        self.max_turns, self.max_tokens, self.max_repeats = max_turns, max_tokens, max_repeats
        self.turns, self.tokens, self.seen = 0, 0, Counter()

    def check(self, tokens, calls):
        self.turns += 1
        self.tokens += tokens
        for name, inp in calls:
            self.seen[(name, json.dumps(inp, sort_keys=True))] += 1
        if any(n >= self.max_repeats for n in self.seen.values()):
            return "stuck"
        if self.tokens > self.max_tokens:
            return "budget"
        if self.turns >= self.max_turns:
            return "turn_limit"
        return None
# %% [check]
g = LoopGuard(max_turns=3)
assert g.check(10, [("a", {})]) is None and g.check(10, [("b", {})]) is None
assert g.check(10, [("c", {})]) == "turn_limit"
g = LoopGuard(max_tokens=100)
assert g.check(60, []) is None and g.check(50, []) == "budget"
g = LoopGuard(max_repeats=3)
assert g.check(1, [("read", {"path": "a", "n": 1})]) is None
assert g.check(1, [("read", {"n": 1, "path": "a"})]) is None, "same input in a different key order is the same call"
assert g.check(1, [("read", {"path": "b"})]) is None, "different input is a different call"
assert g.check(1, [("read", {"path": "a", "n": 1})]) == "stuck"
g = LoopGuard(max_turns=1, max_repeats=1)
assert g.check(1, [("x", {})]) == "stuck", "stuck is reported before turn_limit"
# %% [task] Run the loop
# Write `run(call_model, registry, prompt, guard)`. Start with the user message `prompt`. Loop: call the model; if `stop_reason` is not `tool_use` return `("done", text, turns)`
# where `text` comes from `text_of` and `turns` counts model calls. Otherwise list its tool calls as `(name, input)`, ask the guard with the turn's tokens
# (`input_tokens + output_tokens` from `usage`), and if the guard gives a reason return `(reason, "", turns)`. If not, append the assistant content as returned and the `results_message`, and continue.
# %% [starter]
def run(call_model, registry, prompt, guard):
    return ("done", "", 0)
# %% [hint]
# `calls = [(b["name"], b["input"]) for b in resp["content"] if b["type"] == "tool_use"]`.
# %% [solution]
def run(call_model, registry, prompt, guard):
    messages, turns = [{"role": "user", "content": prompt}], 0
    while True:
        resp = call_model(messages)
        turns += 1
        if resp["stop_reason"] != "tool_use":
            return ("done", text_of(resp), turns)
        calls = [(b["name"], b["input"]) for b in resp["content"] if b["type"] == "tool_use"]
        tokens = resp["usage"]["input_tokens"] + resp["usage"]["output_tokens"]
        reason = guard.check(tokens, calls)
        if reason:
            return (reason, "", turns)
        messages.append({"role": "assistant", "content": resp["content"]})
        messages.append(results_message(resp, registry))
# %% [check]
reg = {"read": lambda path: f"contents of {path}", "add": lambda a, b: a + b}
ok = run(scripted([tool_turn("read", {"path": "a"}), tool_turn("add", {"a": 1, "b": 2}), final("All done.")]), reg, "Go", LoopGuard())
assert ok == ("done", "All done.", 3), ok
loop = run(scripted([tool_turn("read", {"path": "a"}) for _ in range(10)]), reg, "Go", LoopGuard(max_repeats=3))
assert loop == ("stuck", "", 3), loop
big = run(scripted([tool_turn("read", {"path": str(i)}, tokens=600) for i in range(10)]), reg, "Go", LoopGuard(max_tokens=1000))
assert big == ("budget", "", 2), big
short = run(scripted([tool_turn("read", {"path": str(i)}) for i in range(10)]), reg, "Go", LoopGuard(max_turns=4))
assert short == ("turn_limit", "", 4), short
assert run(scripted([final("Nothing to do.")]), reg, "Go", LoopGuard()) == ("done", "Nothing to do.", 1)
