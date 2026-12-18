# %% [task] Harder: Ask before risky actions
# Write `run_with_approval(call_model, registry, prompt, guard, risky, approve)`. It works like `run`, but a tool whose name is in `risky` is first offered to
# `approve(name, input)`. If that returns False the function is NOT called and the result is an error block: `{"type": "tool_result", "tool_use_id": id, "content": "declined by user", "is_error": True}`.
# Otherwise results are built as in `results_message` (all in one user message). Return `(status, text, turns)` as before.
# %% [starter]
def run_with_approval(call_model, registry, prompt, guard, risky, approve):
    return ("done", "", 0)
# %% [hint]
# Build the result blocks yourself in the loop, so you can skip the call for declined tools.
# %% [solution]
def run_with_approval(call_model, registry, prompt, guard, risky, approve):
    messages, turns = [{"role": "user", "content": prompt}], 0
    while True:
        resp = call_model(messages)
        turns += 1
        if resp["stop_reason"] != "tool_use":
            return ("done", text_of(resp), turns)
        uses = [b for b in resp["content"] if b["type"] == "tool_use"]
        tokens = resp["usage"]["input_tokens"] + resp["usage"]["output_tokens"]
        reason = guard.check(tokens, [(b["name"], b["input"]) for b in uses])
        if reason:
            return (reason, "", turns)
        out = []
        for b in uses:
            if b["name"] in risky and not approve(b["name"], b["input"]):
                out.append({"type": "tool_result", "tool_use_id": b["id"], "content": "declined by user", "is_error": True})
                continue
            msg = results_message({"content": [b]}, registry)
            out += msg["content"]
        messages.append({"role": "assistant", "content": resp["content"]})
        messages.append({"role": "user", "content": out})
# %% [check]
sent = []
reg = {"read": lambda path: "ok", "send_email": lambda to: sent.append(to) or "sent"}
asked = []
def approve(name, inp):
    asked.append((name, inp))
    return inp["to"] == "team@example.com"
script = [tool_turn("read", {"path": "a"}, id="r1"), tool_turn("send_email", {"to": "stranger@evil.test"}, id="e1"),
          tool_turn("send_email", {"to": "team@example.com"}, id="e2"), final("Finished.")]
seen = []
def model(messages):
    seen.append(list(messages))
    return scripted_iter()
it = iter(script)
def scripted_iter():
    return next(it)
res = run_with_approval(model, reg, "Go", LoopGuard(), {"send_email"}, approve)
assert res == ("done", "Finished.", 4), res
assert asked == [("send_email", {"to": "stranger@evil.test"}), ("send_email", {"to": "team@example.com"})], asked
assert sent == ["team@example.com"], "a declined call must not run"
declined = seen[2][-1]["content"][0]
assert declined == {"type": "tool_result", "tool_use_id": "e1", "content": "declined by user", "is_error": True}, declined
