# %% [lab] 40 | A safe CI command
# %%
import json
ok = json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "Fixed the test.", "session_id": "s1", "total_cost_usd": 0.12})
print(json.loads(ok)["result"])
# %% [task] Build the command line
# Write `claude_command(prompt, allowed=(), mode=None, budget=None, bare=False, output="json", schema=None, append=None)` returning the argument list.
# Start with `["claude", "-p", prompt]`, then add in this order when set: `--bare`; `--output-format <output>`; `--allowedTools` with the
# tools joined by commas; `--permission-mode <mode>`; `--max-budget-usd <budget as text>`; `--json-schema` with the schema as compact JSON
# (`json.dumps(schema, separators=(",", ":"))`); `--append-system-prompt <append>`. A schema needs the `json` output format: otherwise raise `ValueError`.
# %% [starter]
def claude_command(prompt, allowed=(), mode=None, budget=None, bare=False, output="json", schema=None, append=None):
    return ["claude", "-p", prompt]
# %% [hint]
# Build a list and extend it step by step; keep the order given.
# %% [solution]
import json

def claude_command(prompt, allowed=(), mode=None, budget=None, bare=False, output="json", schema=None, append=None):
    if schema is not None and output != "json":
        raise ValueError("--json-schema needs --output-format json")
    cmd = ["claude", "-p", prompt]
    if bare:
        cmd.append("--bare")
    cmd += ["--output-format", output]
    if allowed:
        cmd += ["--allowedTools", ",".join(allowed)]
    if mode:
        cmd += ["--permission-mode", mode]
    if budget is not None:
        cmd += ["--max-budget-usd", str(budget)]
    if schema is not None:
        cmd += ["--json-schema", json.dumps(schema, separators=(",", ":"))]
    if append:
        cmd += ["--append-system-prompt", append]
    return cmd
# %% [check]
assert claude_command("hi") == ["claude", "-p", "hi", "--output-format", "json"]
c = claude_command("fix", allowed=["Read", "Bash(git commit *)"], mode="dontAsk", budget=2.5, bare=True, append="Be brief.")
assert c == ["claude", "-p", "fix", "--bare", "--output-format", "json", "--allowedTools", "Read,Bash(git commit *)",
             "--permission-mode", "dontAsk", "--max-budget-usd", "2.5", "--append-system-prompt", "Be brief."], c
s = claude_command("x", schema={"type": "object"})
assert s[-2:] == ["--json-schema", '{"type":"object"}'], s
try:
    claude_command("x", output="text", schema={})
    raise AssertionError("expected ValueError")
except ValueError:
    pass
# %% [task] Did the run work
# Write `judge_run(exit_code, stdout)` returning `(status, payload)`. A non-zero exit code is `("failed", "exit <code>")`. Otherwise parse
# `stdout` as JSON; text that is not JSON is `("failed", "not json")`. If `is_error` is true the status is `("failed", <result text>)`, even when
# `subtype` is `"success"`. If the object has `structured_output`, return `("ok", that value)`; otherwise `("ok", <result text>)`.
# %% [starter]
def judge_run(exit_code, stdout):
    return ("ok", "")
# %% [hint]
# Check things in order: exit code, parse, is_error, structured_output.
# %% [solution]
import json

def judge_run(exit_code, stdout):
    if exit_code != 0:
        return ("failed", f"exit {exit_code}")
    try:
        data = json.loads(stdout)
    except ValueError:
        return ("failed", "not json")
    if not isinstance(data, dict):
        return ("failed", "not json")
    if data.get("is_error"):
        return ("failed", data.get("result", ""))
    if "structured_output" in data:
        return ("ok", data["structured_output"])
    return ("ok", data.get("result", ""))
# %% [check]
assert judge_run(0, ok) == ("ok", "Fixed the test.")
assert judge_run(1, ok) == ("failed", "exit 1")
assert judge_run(0, "Authentication failed") == ("failed", "not json")
err = json.dumps({"type": "result", "subtype": "success", "is_error": True, "result": "Rate limit reached"})
assert judge_run(0, err) == ("failed", "Rate limit reached"), "exit 0 and subtype success can still be an error"
st = json.dumps({"is_error": False, "result": "done", "structured_output": {"verdict": "pass"}})
assert judge_run(0, st) == ("ok", {"verdict": "pass"})
assert judge_run(0, "[1, 2]") == ("failed", "not json")
