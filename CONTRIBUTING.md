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

## Content

- Write in your own words. Do not copy text, diagrams or problem statements from books, courses, sites
  such as LeetCode, or repositories whose licence does not allow it. Link to them instead.
- Every lesson needs at least three steps, learning goals, a summary and interview questions.
- **Problems:** one YAML file in `content/problems/` with tests and a reference solution per language.
- **Lessons:** `content/<track>/<module>/<slug>.yaml` and `.md`, listed in `content/tracks.yaml`.
- **Labs:** `<slug>.lab.py` next to the lesson. The format is described at the top of
  `services/api/nexus/labs.py`. Every task needs a starter that fails its check and a solution that passes.
- **Generated content:** edit the source, not the output. Step diagrams come from `scripts/steps/*.txt`,
  the Python track from `scripts/python/*.txt`, and much of the DSA and low-level design material from
  `scripts/dsa` and `scripts/lld`.

```bash
./nexus check                                   # validate content
(cd services/api && uv run python -m nexus.cli verify-labs python/)   # run some labs
python3 scripts/python/build.py                 # rebuild the Python track from its sources
(cd services/api && uv run python ../../scripts/steps/build.py)       # rebuild step diagrams
```

## Reporting problems

Open an [issue](https://github.com/fagom/nexus/issues) with what you did, what you expected and what
happened. Never paste API keys or `.env` contents. For a security problem, do not put details in a public issue; open one asking
for a private way to share them.

## Licence

By contributing you agree that your work is licensed under the [AGPL-3.0](LICENSE).
