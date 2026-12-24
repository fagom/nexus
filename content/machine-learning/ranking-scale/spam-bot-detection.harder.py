# %% [task] Harder: act gradually
# Write `action(score, history, verified)`: from a bot score in 0 to 1 return `"allow"`, `"challenge"`,
# `"limit"` or `"block"`: thresholds 0.5, 0.75, 0.95. Each past passed challenge in `history` lowers the
# score by 0.1 (at most 0.3); a verified account is never blocked, only limited.
# %% [starter]
def action(score, history, verified):
    return "block" if score > 0.5 else "allow"
# %% [solution]
def action(score, history, verified):
    score -= min(0.3, 0.1 * history.count("passed"))
    if score >= 0.95:
        return "limit" if verified else "block"
    if score >= 0.75:
        return "limit"
    return "challenge" if score >= 0.5 else "allow"
# %% [check]
assert [action(s, [], False) for s in (0.2, 0.6, 0.8, 0.97)] == ["allow", "challenge", "limit", "block"]
assert action(0.97, [], True) == "limit"
assert action(0.97, ["passed"] * 9, False) == "challenge", "the discount is capped"
assert action(0.55, ["passed", "failed"], False) == "allow"
