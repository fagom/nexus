# Contributing to Nexus

Thank you for helping. Fixes to a lesson are as welcome as code.

## Set up

Follow the [quick start](README.md#quick-start), then:

```bash
./nexus hooks     # check commit messages locally (./nexus start and dev do this too)
./nexus dev       # hot reload
```

## Workflow

1. Open an issue first for anything large, so we can agree on the approach.
2. Fork the repository and branch from `main` (`feat/…`, `fix/…`, `docs/…`).
3. Make one focused change, with a test where behaviour changes.
4. Run `./nexus test`. If you touched problems, solutions or labs, run `./nexus test --full`.
5. Open a pull request that says what changed and why, with a screenshot for UI changes.

## Commit messages

[Conventional Commits](https://www.conventionalcommits.org) are required. A hook checks them locally and
a GitHub Action checks them on pull requests.

```
type(scope): short summary in the imperative
```

Types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `revert`.
Add `!` for a breaking change. Keep the first line within 100 characters. Pull request titles follow the
same format.

```
feat(labs): add a lab on vector quantisation
fix(planner): keep Python modules in teaching order
docs: explain how to add a problem
```

AI co-author lines (`Co-Authored-By: <assistant>`) and "generated with" lines are not accepted. You are
the author of what you submit: read it, run it and be able to explain it.

## Releases

`main` is where work lands. A release happens only when the `release` branch
changes.

1. On `main`, set the new number in `VERSION`, `apps/web/package.json` and `services/api/pyproject.toml`
   (then run `uv lock` in `services/api`).
2. In `CHANGELOG.md`, move what is under *Unreleased* into a `[x.y.z] - date` section. If upgrading needs
   anything extra, add a `### x.y.z` note to `UPGRADING.md`.
3. Run `./nexus test --full`, then `python3 scripts/release/notes.py` to read the release notes.
4. Publish: open a pull request from `main` into `release` titled `chore(release): x.y.z`, and merge it
   with a merge commit (not squash or rebase, which would make the two branches drift apart).

The workflow in `.github/workflows/release.yml` checks the code, tags `vx.y.z` and creates the GitHub
release. It fails if that tag already exists.

## Content

- Write in your own words. Do not copy text, diagrams or problem statements from books, courses, sites
  such as LeetCode, or repositories whose licence does not allow it. Link to them instead.
- Every step-through lesson needs at least three steps, learning goals, a summary and interview questions.
- **Problems:** one YAML file in `content/problems/` with tests and a reference solution per language.
- **Reading lessons** (the format for new courses): one `content/<track>/<module>/<slug>.lesson.md` file, listed in
  `content/tracks.yaml`. The blocks are described at the top of `services/api/nexus/article.py`; any Claude
  lesson is an example. State only facts you checked, and link the source.
- **Step-through lessons:** `content/<track>/<module>/<slug>.yaml` and `.md`, listed in `content/tracks.yaml`.
- **Labs:** `<slug>.lab.py` or `<slug>.lab.java` next to the lesson. The formats are described at the top of
  `services/api/nexus/labs.py`. Every task needs a starter that fails its check and a solution that passes.
  Extra tasks can go in `<slug>.harder.py`, which is appended to the lab and survives regeneration.
- **Depth:** `<slug>.depth.md` is appended to the write-up. Cover trade-offs, failure modes and production
  concerns; DSA lessons cover real costs and where the idea is used. A claim about a named company needs a
  public engineering post or talk, linked in the lesson.
- **Generated content:** edit the source, not the output. Step diagrams come from `scripts/steps/*.txt`,
  the Python and Java tracks from `scripts/python/*.txt` and `scripts/java/*.txt`, and much of the DSA and low-level design material from
  `scripts/dsa` and `scripts/lld`.

```bash
./nexus check                                   # validate content
(cd services/api && uv run python -m nexus.cli verify-labs python/)   # run some labs
(cd services/api && uv run python -m nexus.cli verify-links)          # linked sources still resolve
python3 scripts/python/build.py                 # rebuild the Python and Java tracks from their sources
(cd services/api && uv run python ../../scripts/steps/build.py)       # rebuild step diagrams
```

## Reporting problems

Open an [issue](https://github.com/fagom/nexus/issues) with what you did, what you expected and what
happened. Never paste API keys or `.env` contents. For a security problem, do not put details in a public issue; open one asking
for a private way to share them.

## Licence

By contributing you agree that your work is licensed under the [AGPL-3.0](LICENSE).
