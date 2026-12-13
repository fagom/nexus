"""End-to-end judging in the sandbox, every language: correct, wrong, compile error, time limit."""
import asyncio

import pytest

from nexus.judge import judge
from nexus.runner import Runner

pytestmark = pytest.mark.docker

WRONG = {
    "python": "class Solution:\n    def twoSum(self, nums, target):\n        return [0, 0]\n",
    "go": "func twoSum(nums []int, target int) []int {\n\treturn []int{0, 0}\n}\n",
    "java": "class Solution {\n    public int[] twoSum(int[] nums, int target) { return new int[]{0, 0}; }\n}\n",
}
BROKEN = {
    "python": "class Solution:\n    def twoSum(self, nums, target)\n        return []\n",
    "go": "func twoSum(nums []int, target int) []int {\n\treturn nope\n}\n",
    "java": "class Solution {\n    public int[] twoSum(int[] nums, int target) { return nope; }\n}\n",
}
SLOW = {
    "python": "class Solution:\n    def twoSum(self, nums, target):\n        while True: pass\n",
    "go": "func twoSum(nums []int, target int) []int {\n\tfor {\n\t}\n}\n",
    "java": "class Solution {\n    public int[] twoSum(int[] nums, int target) { while (true) {} }\n}\n",
}


def _run(content, lang, code, timeout=None):
    p = content.problems["two-sum"]
    tests = [t.model_dump(exclude_none=True) for t in p.tests + p.hidden]
    return asyncio.run(judge(Runner(), lang, p.signature, code, tests, hidden_from=len(p.tests),
                             timeout_s=timeout))


@pytest.mark.parametrize("lang", ["python", "go", "java"])
def test_accepted(content, lang):
    r = _run(content, lang, content.problems["two-sum"].solutions[lang])
    assert r.verdict == "accepted" and r.passed == r.total


@pytest.mark.parametrize("lang", ["python", "go", "java"])
def test_wrong_answer(content, lang):
    assert _run(content, lang, WRONG[lang]).verdict == "wrong_answer"


@pytest.mark.parametrize("lang", ["python", "go", "java"])
def test_compile_error(content, lang):
    assert _run(content, lang, BROKEN[lang]).verdict == "compile_error"


@pytest.mark.parametrize("lang", ["python", "go", "java"])
def test_time_limit(content, lang):
    assert _run(content, lang, SLOW[lang], timeout=6).verdict == "time_limit"
