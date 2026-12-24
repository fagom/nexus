"""Labs: parsing, program building, output parsing, the API (real sandbox) and the live-model bridge."""
import asyncio
import re

import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from nexus import labs, live
from nexus.ai.llm import AIConfig, override
from nexus.api.app import create_app
from nexus.settings import get_settings
from nexus.runner import MARK_PREFIX, Runner
from tests.test_account import test_engine  # noqa: F401  (a throwaway, seeded database)

LAB = """# %% [lab] 5 | Tiny
# Intro.
# %%
base = 10
print("earlier output")
# %% [task] Add one
# Write `add`.
# %% [starter]
def add(x):
    return x
# %% [solution]
def add(x):
    return x + 1
# %% [check]
assert add(base) == 11, "add one"
# %%
print(add(1))
"""


def test_parse_and_blocks():
    lab = labs.parse(LAB)
    assert [i["type"] for i in lab["items"]] == ["md", "code", "task", "code"]
    later = labs.blocks_until(lab, 3, {})
    assert [b["name"] for b in later] == ["cell 1", "earlier task 'Add one'", "cell 2"]
    assert "x + 1" in later[1]["src"]                       # an unpassed task falls back to the solution
    assert "x + 5" in labs.blocks_until(lab, 3, {2: "def add(x):\n    return x + 5"})[1]["src"]


@pytest.mark.parametrize("bad", [
    "# %% [lab] 5 | No task\n# %%\nx = 1\n",
    "# %% [lab] 5 | Half\n# %% [task] T\n# do\n# %% [starter]\nx = 1\n",
    "# %% [lab] 5 | Broken\n# %% [task] T\n# do\n# %% [starter]\n(\n# %% [solution]\n1\n# %% [check]\n1\n",
])
def test_bad_labs_are_rejected(bad):
    with pytest.raises(labs.LabError):
        labs.parse(bad)


def test_output_is_separated_from_api_messages():
    out = labs.split_output(f'hi{MARK_PREFIX}{{"image": "abc"}}\nbye\n{MARK_PREFIX}{{"result": {{"passed": true}}}}')
    assert out.stdout == "hi\nbye" and out.images == ["abc"] and out.result == {"passed": True}


async def test_bridge_answers_and_enforces_the_call_limit():
    bridge = live.Bridge(AIConfig("anthropic", "test-model"))
    with override(FakeListChatModel(responses=["pong"])):
        request = {"messages": [{"type": "human", "data": {"content": "ping"}}], "tools": []}
        assert (await bridge(request))["content"] == "pong"
        bridge.calls = live.MAX_CALLS
        assert "limit" in (await bridge(request))["error"]


def test_every_lab_says_what_it_is_about_and_what_to_write(content):
    headings = ["What this is about", "What you need to know", "What you'll do"]
    for lab_id, lab in content.labs.items():
        brief = lab.get("brief") or ""
        assert [line[4:] for line in brief.splitlines() if line.startswith("### ")] == headings, lab_id
        text = (get_settings().content_dir / f"{lab_id}.brief.md").read_text(encoding="utf-8")
        tasks = sum(item["type"] == "task" for item in lab["items"])
        numbers = [int(n) for n in re.findall(r"^## Task (\d+)$", text, re.M)]
        assert numbers == list(range(1, tasks + 1)), f"{lab_id}: every task needs its statement"


@pytest.mark.docker
def test_run_check_and_progress(test_engine, content):  # noqa: F811
    lab_id = "machine-learning/ml-foundations/training-loop"
    client = TestClient(create_app(test_engine, checkpointer=object()))
    r = client.get(f"/api/labs/{lab_id}/detail")
    assert r.status_code == 200, r.text
    detail = r.json()
    task = next(i for i, x in enumerate(detail["items"]) if x["type"] == "task")
    assert all("solution" not in x and "check" not in x for x in detail["items"])

    wrong = client.post(f"/api/labs/{lab_id}/check", json={"item": task, "code": {}}).json()
    assert wrong["result"]["passed"] is False
    good = client.get(f"/api/labs/{lab_id}/solution/{task}").json()["solution"]
    right = client.post(f"/api/labs/{lab_id}/check", json={"item": task, "code": {task: good}}).json()
    assert right["result"] == {"passed": True, "message": "All checks passed."}
    assert "-2.50" in right["stdout"]
    assert next(x for x in client.get("/api/labs").json() if x["id"] == lab_id)["passed"] == 1

    client.post("/api/reset", json={"scopes": ["submissions"], "confirm": "RESET"})
    assert next(x for x in client.get("/api/labs").json() if x["id"] == lab_id)["passed"] == 0


@pytest.mark.docker
async def test_live_run_talks_to_the_model_through_the_bridge():
    from nexus.runner import Runner

    lab = labs.parse("# %% [lab] 1 | L\n# %% [task] t\n# t\n# %% [starter]\n"
                     "import nexus_lab\nprint(nexus_lab.model(['scripted']).invoke('ping').content)\n"
                     "# %% [solution]\n1\n# %% [check]\nassert 0\n")
    bridge = live.Bridge(AIConfig("anthropic", "test-model"))
    source = labs.program(labs.blocks_until(lab, 0, {}), mode="live")
    with override(FakeListChatModel(responses=["from the bridge"])):
        res = await Runner().run("python-ds", source, bridge=bridge, timeout_s=90)
    assert res.exit_code == 0, res.stderr
    assert labs.split_output(res.stdout).stdout.strip() == "from the bridge"
    assert bridge.usage()["calls"] == 1


JAVA_LAB = """// %% [lab] 5 | Tiny Java
// %% [task] Add one
// Write `add`.
// %% [starter]
class Sum {
    static int add(int x) { return x; }
}
// %% [solution]
class Sum {
    static int add(int x) { return x + 1; }
}
// %% [check]
class Check {
    public static void main(String[] args) { Expect.equal(11, Sum.add(10), "add one"); }
}
"""


def test_java_labs_parse_and_keep_sources_apart():
    lab = labs.parse(JAVA_LAB, "tiny", "java")
    assert lab["language"] == "java" and lab["items"][0]["text"] == "Write `add`."
    runtime, script = labs.request(lab, 0, {}, check=True)
    assert runtime == "java-lab"
    assert "src/lab/Solution.java" in script and "package lab; class Sum" in script and "lab.Grade" in script
    assert "/opt/data" not in script and "/opt/security" not in script
    assert "Press Check" in labs.request(lab, 0, {})[1]
    assert "/opt/data/*" in labs.java_program("import org.springframework.jdbc.core.JdbcTemplate;\nclass Main {}")
    with pytest.raises(labs.LabError):
        labs.parse(JAVA_LAB.replace("class Check", "class Other"), "tiny", "java")


@pytest.mark.docker
def test_java_check_passes_fails_and_reports_compile_errors():
    lab = labs.parse(JAVA_LAB, "tiny", "java")
    runner = Runner()

    def grade(code):
        runtime, script = labs.request(lab, 0, code, check=True)
        res = asyncio.run(runner.run(runtime, script))
        return labs.split_output(res.stdout).result, res.stderr

    assert grade({0: lab["items"][0]["solution"]})[0]["passed"]
    assert grade({})[0] == {"passed": False, "message": "add one (expected 11, got 10)"}
    result, stderr = grade({0: "class Sum {\n    static int add(int x) { return y; }\n}"})
    assert result["message"] == "The code did not compile." and "Solution.java:2" in stderr


def test_a_brief_adds_context_and_replaces_task_statements():
    lab = {"items": [{"type": "md", "text": "x"}, {"type": "task", "text": "short"}]}
    labs.add_brief(lab, "### About\nWhy.\n\n## Task 1\nThe fuller statement.\n")
    assert lab["brief"] == "### About\nWhy." and lab["items"][1]["text"] == "The fuller statement."
    with pytest.raises(labs.LabError):
        labs.add_brief(lab, "## Task 2\nNo such task.")
