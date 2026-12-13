"""Judge pieces that need no Docker."""
import json

from nexus.judge import MARK, TestOutcome as Outcome, Signature, judge_result, matches, remap_lines, starters
from nexus.runner import RunResult


def test_compare_modes():
    assert matches([0, 1], [0, 1])
    assert not matches([1, 0], [0, 1])
    assert matches([1, 0], [0, 1], "unordered")
    assert matches([["b", "a"], ["c"]], [["c"], ["a", "b"]], "unordered_nested")
    assert matches(0.1 + 0.2, 0.3, "float")
    assert matches(None, [])  # empty list/tree returned as null
    assert matches([], None)


def test_null_expected_is_dropped_by_storage_but_still_judged():
    # Tests are stored with exclude_none, so an empty-tree answer arrives without an "expected" key.
    out = MARK + json.dumps({"i": 0, "ok": True, "out": None, "ms": 0.1})
    res = judge_result("python", RunResult(out, "", 0, 5), [{"args": [[]]}], 1, "exact")
    assert res.verdict == "accepted"


def test_hidden_tests_reveal_nothing():
    o = Outcome(3, False, True, 12.0, got=[1], expected=[2], input=[[5]], error="boom")
    pub = o.public()
    assert pub.get("input") is None and pub.get("expected") is None and pub.get("got") is None


def test_starters_for_all_languages():
    sig = Signature.parse({"function": "twoSum", "params": [{"name": "nums", "type": "int[]"}, {"name": "target", "type": "int"}],
                           "returns": "int[]"})
    s = starters(sig)
    assert "def twoSum" in s["python"] and "func twoSum" in s["go"] and "twoSum(int[] nums, int target)" in s["java"]


def test_error_lines_point_into_user_code():
    err = 'File "/work/main.py", line 27, in twoSum\n  File "/work/main.py", line 3, in <module>'
    out = remap_lines(err, 24, 5)
    assert 'line 3, in twoSum' in out          # 27 - 24
    assert 'line 3, in <module>' in out        # outside the user range → unchanged
