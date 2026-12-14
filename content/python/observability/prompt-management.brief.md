### What this is about
Prompts change often, and a bad edit should be undone in seconds. So keep every version, point a **label** at the live one, and check before moving it.

### What you need to know
- Versions are numbered and never edited.
- A label such as `production` points at one version; rolling back is moving it.
- `string.Formatter().parse(template)` lists the `{variables}` a template uses.
- A new version must take the same variables as the code supplies.

### What you'll do
Run the first cell for a simple template. Then do both tasks.

## Task 1
Write `Prompts`:
- `add(name, text)`: returns the new version number, starting at 1.
- `release(name, version, label="production")`: unknown version raises `KeyError`.
- `get(name, label="production")`: `(version, text)`.

## Task 2
Write `promote(registry, name, version, required, score, minimum)`, where `registry[name]` is `{"versions": {n: template}, "production": n}`.

Raise `ValueError` and change nothing if the version is missing, its variables are not exactly `required`, or `score(template) < minimum`. Otherwise move `production` and **return** the previous number.
