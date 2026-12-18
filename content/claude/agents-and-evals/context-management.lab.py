# %% [lab] 45 | Trim, compact, remember
# %%
import json

def count(messages):
    return len(json.dumps(messages)) // 4

def tu(i, name="read"):
    return {"role": "assistant", "content": [{"type": "tool_use", "id": f"t{i}", "name": name, "input": {"n": i}}]}

def tr(i, text):
    return {"role": "user", "content": [{"type": "tool_result", "tool_use_id": f"t{i}", "content": text}]}

history = [{"role": "user", "content": "Audit the repo."}, tu(1), tr(1, "A" * 400), tu(2), tr(2, "B" * 400), tu(3), tr(3, "C" * 400),
           {"role": "assistant", "content": [{"type": "text", "text": "Found two issues."}]}]
print(count(history))
# %% [task] Clear stale tool results
# Write `clear_old_tool_results(messages, keep=2, placeholder="[cleared]")` returning a NEW list in which every `tool_result` block except the last `keep` of them
# (counting across all messages, oldest first) has its `content` replaced by `placeholder`. Keep each block's `tool_use_id` and everything else. The input must not change.
# %% [starter]
def clear_old_tool_results(messages, keep=2, placeholder="[cleared]"):
    return messages
# %% [hint]
# Deep-copy first, collect references to the tool_result blocks in order, then overwrite all but the last `keep`.
# %% [solution]
import copy

def clear_old_tool_results(messages, keep=2, placeholder="[cleared]"):
    out = copy.deepcopy(messages)
    blocks = [b for m in out if m["role"] == "user" and isinstance(m["content"], list)
              for b in m["content"] if b.get("type") == "tool_result"]
    for b in blocks[:max(0, len(blocks) - keep)]:
        b["content"] = placeholder
    return out
# %% [check]
c = clear_old_tool_results(history, keep=2)
assert c[2]["content"][0]["content"] == "[cleared]" and c[2]["content"][0]["tool_use_id"] == "t1"
assert c[4]["content"][0]["content"] == "B" * 400 and c[6]["content"][0]["content"] == "C" * 400
assert history[2]["content"][0]["content"] == "A" * 400, "the input must not change"
assert count(c) < count(history)
assert clear_old_tool_results(history, keep=0, placeholder="-")[6]["content"][0]["content"] == "-"
assert clear_old_tool_results(history, keep=5) == history
assert [m["role"] for m in c] == [m["role"] for m in history]
# %% [task] Compact the history
# Write `compact(messages, summarize, count, threshold, keep_last=4)`. If `count(messages) <= threshold` return `messages` unchanged. Otherwise choose a cut index starting at
# `len(messages) - keep_last` and moving EARLIER until `messages[cut]` is an assistant message (so no tool_result is separated from its tool_use). If the cut would be below 1, return `messages` unchanged.
# Otherwise return `[{"role": "user", "content": "Summary of the earlier conversation:\n" + summarize(messages[:cut])}] + messages[cut:]`.
# %% [starter]
def compact(messages, summarize, count, threshold, keep_last=4):
    return messages
# %% [hint]
# `while cut >= 1 and messages[cut]["role"] != "assistant": cut -= 1`.
# %% [solution]
def compact(messages, summarize, count, threshold, keep_last=4):
    if count(messages) <= threshold:
        return messages
    cut = len(messages) - keep_last
    while cut >= 1 and messages[cut]["role"] != "assistant":
        cut -= 1
    if cut < 1:
        return messages
    summary = {"role": "user", "content": "Summary of the earlier conversation:\n" + summarize(messages[:cut])}
    return [summary] + messages[cut:]
# %% [check]
asked = []
def summarize(msgs):
    asked.append(len(msgs))
    return f"{len(msgs)} messages about auditing."
assert compact(history, summarize, count, 10**6) is history and asked == []
out = compact(history, summarize, count, 100, keep_last=3)
assert asked == [5], asked
assert out[0] == {"role": "user", "content": "Summary of the earlier conversation:\n5 messages about auditing."}
assert out[1] == history[5] and out[1]["role"] == "assistant" and len(out) == 4
assert [m["role"] for m in out] == ["user", "assistant", "user", "assistant"]
tu_ids = {b["id"] for m in out for b in m["content"] if isinstance(m["content"], list) and b.get("type") == "tool_use"}
tr_ids = {b["tool_use_id"] for m in out for b in m["content"] if isinstance(m["content"], list) and b.get("type") == "tool_result"}
assert tr_ids <= tu_ids, "every tool_result still has its tool_use"
cut_back = compact(history, summarize, count, 100, keep_last=4)
assert cut_back[1] == history[3], "a cut that lands on a tool_result moves back to the assistant message before it"
assert compact(history[:2], summarize, count, 1, keep_last=4) == history[:2]
