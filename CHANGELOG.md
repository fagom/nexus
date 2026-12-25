# Changelog

All notable changes to Nexus. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and versions follow [Semantic Versioning](https://semver.org/). While the version starts with `0.`, a
minor release may need manual upgrade steps; [UPGRADING.md](UPGRADING.md) lists them.

## [Unreleased]

### Added

- **Git track:** 18 lessons from how Git stores history to branching strategies, hooks, worktrees and
  recovering from leaked secrets. Each lab runs real `git` in a throwaway repository and checks the result.
- **Reading courses:** a new lesson format, one `<slug>.lesson.md` file, with walkthroughs, quizzes, sorting and
  ordering exercises, comparisons, videos and article links inside the text.
- **Claude course:** 31 reading lessons in seven modules, from how a model works to Claude Code, the API,
  agents and evals. It replaces the 19 step-through Claude lessons and their labs, which were never released.
- **AI system design course:** rewritten as 52 reading lessons in ten modules, from how language models work to
  retrieval, agents, evals, safety, serving, fine-tuning and six whole designs.
- **Machine Learning System Design track:** the 35 lessons on classic ML, ranking, training large models and
  their case studies, moved out of AI system design with their labs.
- **Every other track is a reading course too:** system design, machine learning system design, low-level design,
  data structures and algorithms, Python, Java, Git and Neovim, 322 lessons rewritten in the new format. Lesson
  addresses stay the same, so progress, notes and bookmarks are kept.
- **Go deeper:** the earlier, longer explanation of those lessons, and of 36 in AI system design, opens section
  by section below the new text.
- **Practise it:** a reading lesson lists the coding problems that use its idea.
- Walkthroughs in reading lessons can show arrays, trees, graphs, lists, stacks, maps and tables as well as diagrams.
- `docs/curriculum.md`: the syllabuses of all eleven courses.
- **Claude Code plugins course:** 21 reading lessons on the manifest, skills, agents, hooks, servers and mods,
  designing plugins for agents, safety review, state and context cost, marketplaces, versions and tags,
  debugging, and plugin evals with `claude plugin eval`.
- Three learning paths: Git essentials, Claude Code engineer and Claude Code plugin developer.
- **Neovim track:** 24 lessons in six modules, from modes, motions and operators through registers, macros, Ex commands and visual blocks, a Lua configuration with lazy.nvim, tree-sitter, LSP, completion and Git, to writing, testing and releasing a plugin. Every lab runs a real headless Neovim (and, for LSP, a real language server process) and checks the editor's state.
- Learning path: Neovim expert (24 lessons over six weeks).
- The Neovim lab image (`nexus-python-ds` tag 4) now includes Neovim and a Python client.
- The three tracks appear in the catalogue, the first-run track picker and the study-plan calendar.

### Changed

- **The app is laid out as a course reader:** a course catalogue on the home page, a page per course with its
  outcomes and contents, and a reader with the course outline beside the lesson. A top bar replaces the sidebar.
  Problems and Playground are in it; Submissions and Snippets are in the account menu.
- Modules run from beginner to advanced. In machine learning system design the case studies come before training at
  scale, in system design interview craft moved, and in data structures and algorithms linked lists come fourth.
- The labs are no longer in the menu. They stay at `/labs` and in study plans.
- Study plans count the reading time of the new lessons.
- In diagrams, two arrows in opposite directions between the same boxes no longer cover each other.
- There are two database migrations. The second moves your progress, notes and lab work to the machine learning
  track, and points notes, bookmarks and study plans at the lessons that replace the old ones. Progress on the
  41 replaced AI lessons, and the code saved in their labs, is not kept. Upgrade as in [UPGRADING.md](UPGRADING.md).

### Removed

- 41 step-through AI system design lessons and their labs, replaced by the reading course.

### Fixed

- Study plans can include the Git, Claude, plugins and Neovim tracks. The API used to reject them.

## [0.4.0] - 2026-12-15

### Added

- **Whiteboard:** an [Excalidraw](https://github.com/excalidraw/excalidraw) board beside any page, opened
  with the **Board** button or Alt+W. One canvas per account, saved as you draw, following the light or
  dark theme. Pictures cannot be inserted, and the AI interviewer does not read it.

### Changed

- The problem, lesson, interview and playground pages lay out by the width left for them, so they stack
  when the whiteboard narrows the page.
- The web app has a new dependency, `@excalidraw/excalidraw` (MIT), and there is one database migration.
  Upgrade as in [UPGRADING.md](UPGRADING.md).

## [0.3.0] - 2026-12-15

### Added

- `deploy/`: scripts for running Nexus on an Ubuntu server behind nginx with HTTPS.
- **Animations:** 125 lessons have a short captioned animation, under **Watch** beside the step diagram,
  with pause, scrub and speed controls. They follow the light or dark theme and have no sound.
- **A longer explanation beside every diagram step**, in all 321 lessons.
- Longer write-ups for the DSA and Java lessons, at 800 words or more.
- **Every lab now says what it is about:** the situation, what you need to know and what you will do,
  and each task states what to write, the rules and what the check expects.

### Fixed

- Grading with Claude now uses its structured output instead of a forced tool call, which current models
  reject or ignore.
- Code sandboxes work on servers where Docker is installed as a snap.
- **Progress vs plan** on the study plan page now shows from the first day: it plots by day, not by week,
  and counts work on the day you did it.
- The Java `CompletableFuture` lab no longer rejects a correct solution on a busy machine.

### Changed

- Code sandboxes now have low CPU priority and are stopped first when memory runs out.
- The web app has a new dependency, `@hyperframes/player` (Apache 2.0), so run `pnpm install` as in
  [UPGRADING.md](UPGRADING.md).

## [0.2.0] - 2026-12-14

### Added

- **Java track:** 53 lessons in 10 modules, from syntax through the JVM and Spring Boot to how large
  systems use it, each with a runnable lab. Spring labs run without network access against an in-memory
  database.
- **Open-ended study plan:** no end date; pick your days per week and the tracks, and the plan shows a
  projected finish date.
- **Depth for every lesson:** trade-offs, failure modes and production concerns, or real costs and uses
  for data structures and algorithms.
- A harder task in every Python and AI lab: bad input, a failure to handle or a scale limit.
- `verify-links` command to check that linked sources still resolve.
- Versioned releases, this changelog and upgrade instructions.

### Changed

- Study plans that have an end date spread the Java modules over their phases, as they do Python.

### Fixed

- Code in the "Python 3.13 + data & AI" playground is highlighted again.
- A failed database migration now stops `./nexus start` instead of being ignored.

### Security

- The local database and its API gateway were reachable from the network with default passwords. They now
  listen on `127.0.0.1` only, and Supabase Studio is no longer started. Upgrade if you run Nexus on a
  shared network or a server.

## [0.1.0] - 2026-12-14

First public version: system design, AI system design, low-level design, DSA and Python lessons, coding
problems with a sandboxed judge, Python and AI labs, a study planner and AI mock interviews.
