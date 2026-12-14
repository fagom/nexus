# %% [task] Harder: the agent games the test
# Write `review(diff_files, tests_passed)`: `diff_files` maps changed path to added text. Return a sorted
# list of reasons to reject: `"tests failed"`, `"edited tests"` (a path under `tests/`), `"skipped test"`
# (added `skip` or `xfail`), `"ci change"` (a path under `.github/`).
# %% [starter]
def review(diff_files, tests_passed):
    return [] if tests_passed else ["tests failed"]
# %% [solution]
def review(diff_files, tests_passed):
    reasons = set() if tests_passed else {"tests failed"}
    for path, added in diff_files.items():
        if path.startswith("tests/"):
            reasons.add("edited tests")
        if path.startswith(".github/"):
            reasons.add("ci change")
        if "pytest.mark.skip" in added or "pytest.mark.xfail" in added or "pytest.skip(" in added:
            reasons.add("skipped test")
    return sorted(reasons)
# %% [check]
assert review({"app/a.py": "x = 1"}, True) == []
assert review({"tests/test_a.py": "@pytest.mark.skip\ndef test_x(): ..."}, True) == ["edited tests", "skipped test"]
assert review({".github/workflows/ci.yml": "if: false", "conftest.py": "pytest.skip('x')"}, False) == ["ci change", "skipped test", "tests failed"]
