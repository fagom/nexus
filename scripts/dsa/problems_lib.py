"""Practice problems for the DSA track.

Visible tests carry a hand-written expected value (an independent check on the reference solution).
Hidden tests give only the arguments: their expected values are computed by running the Python
solution in the sandbox, and verify-solutions then requires Go and Java to agree.
"""

import json

from lib import CONTENT, code, dump

PROBLEMS = []


def fn(name, params, returns, **extra):
    return {"function": name, "params": [{"name": n, "type": t} for n, t in params], "returns": returns, **extra}


def P(slug, title, difficulty, topics, statement, signature, tests, hidden, py, go, java, hints, editorial,
      complexity, constraints=(), compare="exact", support=None, starter=None):
    PROBLEMS.append(dict(
        slug=slug, title=title, difficulty=difficulty, topics=topics, statement=code(statement), signature=signature,
        compare=compare, tests=tests, hidden=hidden, hints=hints, editorial=editorial, complexity=complexity,
        constraints=list(constraints), solutions={"python": code(py), "go": code(go), "java": code(java)},
        support={k: code(v) for k, v in (support or {}).items()}, starter={k: code(v) for k, v in (starter or {}).items()}))


def _show(sig, args):
    if "function" not in sig:
        return ""
    return ", ".join(f"{p['name']} = {json.dumps(a)}" for p, a in zip(sig["params"], args))


async def write_all():
    from nexus.judge import judge
    from nexus.runner import Runner

    runner = Runner(concurrency=6)

    async def one(p):
        sig = p["signature"]
        tests = []
        for t in p["tests"] + p["hidden"]:
            item = {"args": t[0], "expected": t[1] if len(t) > 1 else None}
            if "class" in sig:
                item = {"ops": t[0][0], "args": t[0][1], "expected": t[1] if len(t) > 1 else None}
            tests.append(item)
        res = await judge(runner, "python", sig, p["solutions"]["python"], tests, compare=p["compare"],
                          support=p["support"].get("python", ""))
        assert len(res.tests) == len(tests), f"{p['slug']}: {res.verdict} {res.message} {res.stderr[-800:]}"
        for i, (t, r) in enumerate(zip(tests, res.tests)):
            assert not r.error, f"{p['slug']} test {i}: {r.error}"
            if i < len(p["tests"]):
                assert r.passed, f"{p['slug']} test {i}: expected {t['expected']} got {r.got}"
            else:
                t["expected"] = r.got
        n = len(p["tests"])
        visible = tests[:n]
        examples = [] if "class" in sig else [
            {"input": _show(sig, t["args"]), "output": json.dumps(t["expected"])} for t in visible[:2]]
        data = {k: p[k] for k in ("title", "difficulty", "topics", "statement", "signature", "compare")}
        data.update(examples=examples, constraints=p["constraints"], hints=p["hints"], editorial=p["editorial"],
                    complexity=p["complexity"], tests=visible, hidden=tests[n:], solutions=p["solutions"])
        data.update({k: p[k] for k in ("support", "starter") if p[k]})
        dump(CONTENT / "problems" / f"{p['slug']}.yaml", data)

    import asyncio
    await asyncio.gather(*(one(p) for p in PROBLEMS))
    print(f"wrote {len(PROBLEMS)} problems")
