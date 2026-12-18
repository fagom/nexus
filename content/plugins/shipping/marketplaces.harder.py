# %% [task] Harder: Install by name
# Write `find_plugin(marketplaces, ref, manifests)`. `marketplaces` maps a marketplace name to its data; `ref` is `name@marketplace`; `manifests` maps an entry name to the `name` found in that plugin's own `plugin.json`. Return the entry dict on success. Raise `LookupError` with these messages: `'Marketplace "<m>" is not added'` when the marketplace is missing; `'Plugin "<n>" not found in marketplace "<m>"'` when no entry has that name.
# If the entry exists but `manifests[entry name]` differs from the entry name, raise `LookupError("<entry> installs as <entry> but its manifest name is <manifest>: use the same name in both")`. A malformed ref (no `@`) raises `ValueError`.
# %% [starter]
def find_plugin(marketplaces, ref, manifests):
    return {}
# %% [hint]
# Split the ref first, then look up the marketplace, then the entry, then compare names.
# %% [solution]
def find_plugin(marketplaces, ref, manifests):
    if ref.count("@") != 1 or ref.startswith("@") or ref.endswith("@"):
        raise ValueError(f"bad plugin reference: {ref!r}")
    name, m = ref.split("@")
    if m not in marketplaces:
        raise LookupError(f'Marketplace "{m}" is not added')
    entry = next((p for p in marketplaces[m]["plugins"] if p["name"] == name), None)
    if entry is None:
        raise LookupError(f'Plugin "{name}" not found in marketplace "{m}"')
    inner = manifests.get(name, name)
    if inner != name:
        raise LookupError(f"{name} installs as {name} but its manifest name is {inner}: use the same name in both")
    return entry
# %% [check]
mk = {"team-market": market}
assert find_plugin(mk, "demo-tools@team-market", {})["name"] == "demo-tools"
for ref, msg in (("demo-tools@other", 'Marketplace "other" is not added'), ("nope@team-market", 'Plugin "nope" not found in marketplace "team-market"')):
    try:
        find_plugin(mk, ref, {})
        raise AssertionError("expected LookupError")
    except LookupError as e:
        assert str(e) == msg, e
try:
    find_plugin(mk, "mono@team-market", {"mono": "monorepo-tools"})
    raise AssertionError("expected LookupError")
except LookupError as e:
    assert "manifest name is monorepo-tools" in str(e), e
try:
    find_plugin(mk, "demo-tools", {})
    raise AssertionError("expected ValueError")
except ValueError:
    pass
