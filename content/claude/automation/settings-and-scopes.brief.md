### What this is about
Claude Code reads settings from several layers. You model how they combine into one result, which model ends up being used, and what a folder you do not yet trust is allowed to change.

### What you need to know
- Precedence from highest: managed, command line, project local, shared project, user.
- A scalar takes the value of the highest layer that sets it; list keys combine across layers without duplicates; `fallbackModel` and `modelPicker` take one whole value.
- The model is chosen by `--model`, then `ANTHROPIC_MODEL`, then the `model` setting.
- In an untrusted folder, `permissions.allow` from project and local files is ignored, `deny` and `ask` still apply, and the default modes `auto` and `bypassPermissions` from those files never take effect.

### What you'll do
Run the cell to see three layers. Then do the tasks: merge them, pick the model, and apply trust.

## Task 1
Write `merge_settings(layers)` for a list of layers from lowest to highest precedence.

## Task 2
Write `effective_model(settings, env, flag=None, default="default")`.

## Task 3
Write `apply_trust(layers, trusted)` returning a filtered copy without changing the input.
