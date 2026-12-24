"""nexus-cli: seed content, verify videos and reference solutions, pull runtimes.

    uv run python -m nexus.cli seed               validate content/ and load it into the database
    uv run python -m nexus.cli check              validate content/ only (no database)
    uv run python -m nexus.cli verify-videos      every YouTube id resolves (oEmbed)
    uv run python -m nexus.cli verify-links       every linked source still resolves
    uv run python -m nexus.cli verify-solutions   every reference solution is Accepted by the judge
    uv run python -m nexus.cli runtimes           pull the language images
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys

import httpx

from nexus.content import Content, ContentError, seed
from nexus.settings import get_settings


def _content(allow_missing: bool = False) -> Content:
    try:
        return Content(get_settings().content_dir, allow_missing=allow_missing)
    except ContentError as e:
        print(f"✗ content error:\n{e}", file=sys.stderr)
        sys.exit(1)


def cmd_check(_: argparse.Namespace) -> None:
    c = _content()
    ready = sum(1 for l in c.lessons.values() if l.steps or l.article)
    print(f"✓ {len(c.lessons)} lessons ({ready} full, {len(c.lessons) - ready} outlines), "
          f"{len(c.problems)} problems, {len(c.lists)} lists, {len(c.paths)} paths, {len(c.plans)} plan templates, "
          f"{len(c.interviews)} interview prompts")
    thin = c.thin_lessons()
    if thin:
        print(f"! {len(thin)} lessons have no steps and no full explanation yet: {', '.join(thin[:8])}"
              + (" …" if len(thin) > 8 else ""))


def cmd_seed(args: argparse.Namespace) -> None:
    from nexus.db import get_engine
    c = _content(args.allow_missing)
    if c.missing:
        print(f"! {len(c.missing)} lessons not written yet (placeholders seeded)")
    counts = seed(get_engine(), c)
    print("✓ seeded " + ", ".join(f"{v} {k}" for k, v in counts.items()))


def cmd_verify_videos(args: argparse.Namespace) -> None:
    c = _content(allow_missing=True)
    vids: dict[str, list[str]] = {}
    for lid, v in c.videos():
        vids.setdefault(v.youtube_id, []).append(lid)
    bad = []

    async def one(client: httpx.AsyncClient, vid: str) -> tuple[str, int, str]:
        r = await client.get("https://www.youtube.com/oembed",
                             params={"url": f"https://www.youtube.com/watch?v={vid}", "format": "json"})
        title = r.json().get("title", "") if r.status_code == 200 else ""
        return vid, r.status_code, title

    async def run():
        async with httpx.AsyncClient(timeout=20, headers={"User-Agent": "nexus-content-check"}) as client:
            sem = asyncio.Semaphore(8)

            async def guarded(v):
                async with sem:
                    return await one(client, v)
            return await asyncio.gather(*(guarded(v) for v in vids))

    for vid, status, title in asyncio.run(run()):
        if status != 200:
            bad.append((vid, status))
            print(f"✗ {vid} ({status}) used in {', '.join(vids[vid])}")
        elif args.verbose:
            print(f"✓ {vid}  {title}")
    if bad:
        sys.exit(1)
    print(f"✓ {len(vids)} videos resolve")


_MARKDOWN_LINK = re.compile(r"\]\((https?://(?:[^\s()]|\([^\s()]*\))+)\)")
_FENCE = re.compile(r"```.*?```", re.S)


def linked_sources(content: Content) -> dict[str, list[str]]:
    """Every source a reader can click, mapped to where it appears. Links inside code are examples."""
    found: dict[str, set[str]] = {}

    def walk(value, where: str) -> None:
        if isinstance(value, dict):
            for key, item in value.items():
                if key == "url" and isinstance(item, str) and item.startswith("http"):
                    found.setdefault(item, set()).add(where)
                else:
                    walk(item, where)
        elif isinstance(value, list):
            for item in value:
                walk(item, where)
        elif isinstance(value, str):
            for url in _MARKDOWN_LINK.findall(_FENCE.sub("", value)):
                found.setdefault(url, set()).add(where)

    for group in (content.lessons, content.problems, content.paths, content.plans, content.interviews):
        for key, model in group.items():
            walk(model.model_dump() if hasattr(model, "model_dump") else model, key)
    return {url: sorted(where) for url, where in sorted(found.items())}


def cmd_verify_links(args: argparse.Namespace) -> None:
    links = linked_sources(_content(allow_missing=True))

    async def run():
        sem = asyncio.Semaphore(8)
        headers = {"User-Agent": "Mozilla/5.0 (compatible; nexus-content-check)", "Accept": "text/html,*/*"}
        async with httpx.AsyncClient(timeout=30, headers=headers, follow_redirects=True) as client:
            async def one(url: str) -> tuple[str, int | str]:
                async with sem:
                    try:
                        async with client.stream("GET", url) as r:
                            return url, r.status_code
                    except httpx.HTTPError as e:
                        return url, type(e).__name__
            return await asyncio.gather(*(one(u) for u in links))

    broken = unchecked = 0
    for url, status in asyncio.run(run()):
        if status == 200:
            if args.verbose:
                print(f"✓ {url}")
            continue
        gone = status in (404, 410)
        broken += gone
        unchecked += not gone
        print(f"{'✗' if gone else '?'} {url} ({status}) in {', '.join(links[url][:4])}")
    print(f"{'✗' if broken else '✓'} {len(links) - broken - unchecked}/{len(links)} links resolve, "
          f"{broken} broken, {unchecked} could not be checked (open those by hand)")
    if broken:
        sys.exit(1)


def cmd_verify_solutions(args: argparse.Namespace) -> None:
    from nexus.judge import judge
    from nexus.runner import Runner

    c = _content(allow_missing=True)
    runner = Runner(concurrency=args.jobs)
    failures = []

    async def one(slug, lang, code):
        p = c.problems[slug]
        tests = [t.model_dump(exclude_none=True) for t in p.tests + p.hidden]
        try:
            res = await judge(runner, lang, p.signature, code, tests, compare=p.compare, timeout_s=p.timeout_s,
                              support=p.support.get(lang, ""))
        except Exception as e:  # report and keep going: one bad problem must not hang the whole run
            from nexus.judge import Judgement
            res = Judgement("internal_error", 0, len(tests), None, [], "", "", f"{type(e).__name__}: {e}")
        return slug, lang, res

    async def run():
        jobs = [one(s, lang, code) for s, p in c.problems.items() if not args.only or s in args.only
                for lang, code in p.solutions.items() if not args.lang or lang == args.lang]
        return await asyncio.gather(*jobs)

    for slug, lang, res in asyncio.run(run()):
        if res.verdict != "accepted":
            failures.append((slug, lang))
            fail = next((t for t in res.tests if not t.passed), None)
            print(f"✗ {slug} [{lang}] {res.verdict}: {res.message}")
            if fail:
                print(f"    input={json.dumps(fail.input)[:200]} expected={json.dumps(fail.expected)[:120]} "
                      f"got={json.dumps(fail.got)[:120]} error={(fail.error or '')[:300]}")
            if res.stderr:
                print("    " + res.stderr[-600:].replace("\n", "\n    "))
        elif args.verbose:
            print(f"✓ {slug} [{lang}] {res.ms} ms")
    missing = [s for s, p in c.problems.items() if set(p.solutions) != {"python", "go", "java"}]
    if missing and args.verbose:
        print(f"! {len(missing)} problems lack a reference solution in some language: {', '.join(missing[:20])}")
    if failures:
        sys.exit(1)
    print("✓ all reference solutions accepted")


def cmd_verify_code(args: argparse.Namespace) -> None:
    """Run every lesson code sample in every language it has; fail on non-zero exit or timeout."""
    from nexus.runner import Runner

    c = _content(allow_missing=True)
    runner = Runner(concurrency=args.jobs)
    jobs = [(lid, cs.title, lang, getattr(cs, lang), cs.stdin)
            for lid, l in c.lessons.items() for cs in l.code for lang in ("python", "go", "java") if getattr(cs, lang)]

    async def one(lid, title, lang, code, stdin):
        r = await runner.run(lang, code, stdin)
        ok = r.exit_code == 0 and not r.timed_out and not r.error
        if args.verbose or not ok:
            print(f"{'✓' if ok else '✗'} {lid} · {title} [{lang}] {r.ms} ms" + ("" if ok else f"\n    {(r.error or r.stderr)[-400:]}"))
        return ok

    async def main():
        return await asyncio.gather(*(one(*j) for j in jobs))

    res = asyncio.run(main())
    bad = res.count(False)
    print(f"{'✓' if not bad else '✗'} {len(res) - bad}/{len(res)} code samples ran cleanly")
    sys.exit(1 if bad else 0)


def cmd_reset_password(_: argparse.Namespace) -> None:
    import getpass

    from sqlalchemy import text

    from nexus.api.auth import auth_from_settings, password_problem
    from nexus.db import LOCAL_USER_ID, get_engine

    engine = get_engine()
    auth = auth_from_settings(get_settings(), engine)
    if auth is None:
        raise SystemExit("Sign-in is off: there is no password to reset.")
    with engine.connect() as c:
        user = c.execute(text("select id::text as id, username from app_users where id <> cast(:l as uuid)"),
                         {"l": LOCAL_USER_ID}).mappings().first()
    if user is None:
        raise SystemExit("No account yet. Open Nexus in the browser to create it.")
    password = getpass.getpass(f"New password for {user['username']}: ")
    problem = password_problem(password)
    if problem:
        raise SystemExit(problem)
    if getpass.getpass("Repeat it: ") != password:
        raise SystemExit("The passwords do not match.")
    auth.set_password(user["id"], password)
    print("Password updated. Sign in again.")


def cmd_verify_labs(args: argparse.Namespace) -> None:
    """In the real sandbox: every cell runs, every solution passes its check, every starter fails it."""
    from nexus import labs
    from nexus.runner import MAX_LAB_OUTPUT, Runner

    content = _content()
    ids = [i for i in content.labs if not args.only or any(i.startswith(p) for p in args.only)]

    async def one(runner: Runner, lab_id: str) -> list[str]:
        lab, bad = content.labs[lab_id], []
        items = lab["items"]

        async def run(index: int, code: dict, check: bool = False):
            runtime, source = labs.request(lab, index, code, check=check)
            res = await runner.run(runtime, source, max_output=MAX_LAB_OUTPUT, timeout_s=120)
            return res, labs.split_output(res.stdout)

        for i, item in enumerate(items):
            if item["type"] == "code":
                res, _ = await run(i, {})
                if res.exit_code != 0:
                    bad.append(f"cell at item {i}: {res.stderr.strip()[-600:]}")
            elif item["type"] == "task":
                res, out = await run(i, {i: item["solution"]}, check=True)
                if not (out.result and out.result["passed"]):
                    bad.append(f"task {item['title']!r}: solution fails: {out.result} {res.stderr.strip()[-600:]}")
                _, out = await run(i, {}, check=True)
                if out.result and out.result["passed"]:
                    bad.append(f"task {item['title']!r}: the starter already passes")
        return bad

    async def all_labs() -> int:
        runner, failures = Runner(concurrency=4), 0
        results = await asyncio.gather(*(one(runner, i) for i in ids))
        for lab_id, bad in zip(ids, results):
            for msg in bad:
                failures += 1
                print(f"✗ {lab_id}: {msg}")
        return failures

    failures = asyncio.run(all_labs())
    tasks = sum(i["type"] == "task" for x in ids for i in content.labs[x]["items"])
    if failures:
        print(f"✗ {failures} problems in {len(ids)} labs")
        sys.exit(1)
    print(f"✓ {len(ids)} labs, {tasks} tasks: cells run, solutions pass, starters fail")


def cmd_runtimes(args: argparse.Namespace) -> None:
    from nexus.runner import Runner, languages

    r = Runner()
    if args.check:
        st = asyncio.run(r.status())
        if not st["docker"]:
            print("✗ Docker is not reachable")
            sys.exit(1)
        for k, ok in st["images"].items():
            print(f"{'✓' if ok else '✗'} {languages()[k].label}")
        sys.exit(0 if all(st["images"].values()) else 1)
    for lang in languages():
        print(f"▸ {'building' if languages()[lang].build else 'pulling'} {languages()[lang].image} …", flush=True)
        asyncio.run(r.pull(lang))
    print("✓ runtimes ready")


def main() -> None:
    ap = argparse.ArgumentParser(prog="nexus-cli")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check").set_defaults(fn=cmd_check)
    vl = sub.add_parser("verify-labs")
    vl.add_argument("only", nargs="*", help="lab id prefixes; default all")
    vl.set_defaults(fn=cmd_verify_labs)
    sd = sub.add_parser("seed")
    sd.add_argument("--allow-missing", action="store_true", help="seed placeholders for unwritten lessons (dev)")
    sd.set_defaults(fn=cmd_seed)
    v = sub.add_parser("verify-videos")
    v.add_argument("-v", "--verbose", action="store_true")
    v.set_defaults(fn=cmd_verify_videos)
    ln = sub.add_parser("verify-links")
    ln.add_argument("-v", "--verbose", action="store_true")
    ln.set_defaults(fn=cmd_verify_links)
    s = sub.add_parser("verify-solutions")
    s.add_argument("-v", "--verbose", action="store_true")
    s.add_argument("-j", "--jobs", type=int, default=4)
    s.add_argument("--lang")
    s.add_argument("only", nargs="*")
    s.set_defaults(fn=cmd_verify_solutions)
    vc = sub.add_parser("verify-code")
    vc.add_argument("-v", "--verbose", action="store_true")
    vc.add_argument("-j", "--jobs", type=int, default=4)
    vc.set_defaults(fn=cmd_verify_code)
    sub.add_parser("reset-password").set_defaults(fn=cmd_reset_password)
    rt = sub.add_parser("runtimes")
    rt.add_argument("--check", action="store_true", help="only report which images are present")
    rt.set_defaults(fn=cmd_runtimes)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
