# %% [task] Harder: beat the baseline or do not ship
# Write `should_ship(labels, model_preds, rule_preds, margin=0.02)`: True only if the model's accuracy
# beats both the rule and always predicting the commonest label by at least `margin`. Empty input is
# False.
# %% [starter]
def should_ship(labels, model_preds, rule_preds, margin=0.02):
    return sum(a == b for a, b in zip(labels, model_preds)) / len(labels) > 0.9
# %% [solution]
def should_ship(labels, model_preds, rule_preds, margin=0.02):
    if not labels:
        return False
    acc = lambda preds: sum(a == b for a, b in zip(labels, preds)) / len(labels)
    majority = max(labels.count(v) for v in set(labels)) / len(labels)
    return acc(model_preds) >= max(acc(rule_preds), majority) + margin
# %% [check]
y = [0] * 95 + [1] * 5
assert not should_ship(y, [0] * 100, [1] * 100), "95% by always saying no"
assert should_ship(y, [0] * 95 + [1] * 4 + [0], [0] * 100)
assert not should_ship(y, y, y)
assert not should_ship([], [], [])
