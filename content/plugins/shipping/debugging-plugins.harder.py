# %% [task] Harder: Explain a hook exit
# Write `explain_exit(code, stderr="")` returning `(kind, advice)`. Exit `0` is `("ok", "")`. Exit `2` is `("blocked", stderr)` (the message goes to Claude). Exit `126` is `("not-executable", "chmod +x the script and check its path")`. Exit `127` is `("not-found", "check the command path and that the interpreter exists")`.
# Any other non-zero code is `("error", "non-blocking error: <first line of stderr or 'no output'>")`. Codes above 128 and up to 192 (a signal) are `("killed", "terminated by signal <code - 128>")`, checked before the generic error.
# %% [starter]
def explain_exit(code, stderr=""):
    return ("ok", "")
# %% [hint]
# An if-chain in the order given.
# %% [solution]
def explain_exit(code, stderr=""):
    if code == 0:
        return ("ok", "")
    if code == 2:
        return ("blocked", stderr)
    if code == 126:
        return ("not-executable", "chmod +x the script and check its path")
    if code == 127:
        return ("not-found", "check the command path and that the interpreter exists")
    if 128 < code <= 192:
        return ("killed", f"terminated by signal {code - 128}")
    first = stderr.strip().splitlines()[0] if stderr.strip() else "no output"
    return ("error", f"non-blocking error: {first}")
# %% [check]
assert explain_exit(0) == ("ok", "")
assert explain_exit(2, "blocked: use --force-with-lease") == ("blocked", "blocked: use --force-with-lease")
assert explain_exit(126)[0] == "not-executable" and explain_exit(127)[0] == "not-found"
assert explain_exit(1, "boom\ntrace") == ("error", "non-blocking error: boom") and explain_exit(1) == ("error", "non-blocking error: no output")
assert explain_exit(137) == ("killed", "terminated by signal 9") and explain_exit(143)[1].endswith("15")
assert explain_exit(3, "  \n")[1] == "non-blocking error: no output"
