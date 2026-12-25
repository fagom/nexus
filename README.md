# Nexus: interview preparation for system design, AI, DSA, Python and Java

[![License: AGPL v3](https://img.shields.io/badge/license-AGPL--3.0-blue.svg)](LICENSE)
[![Conventional Commits](https://img.shields.io/badge/commits-conventional-fe5196.svg)](https://www.conventionalcommits.org)

Nexus is an open-source, self-hosted **interview preparation hub** for software engineers, from junior to
principal level. It puts reading courses, coding practice with a sandboxed judge, runnable Python, Java and
AI labs, a study planner and AI mock interviews in one app that runs on your own machine.

**[Website](https://fagom.github.io/nexus/)** ·
**[Documentation](https://fagom.github.io/nexus/documentation.html)** ·
**[Upcoming features](https://fagom.github.io/nexus/roadmap.html)** ·
**[Contributing](CONTRIBUTING.md)**

![Nexus home page with the next lesson, today's study items and the courses](docs/screenshots/dashboard.png)

## What you get

| | |
|---|---|
| **593 lessons** | System design (100), AI system design (64), Java (53), data structures and algorithms (45), Python (41), machine learning system design (35), Claude (31), frontend engineering (31), containers, Kubernetes and the cloud (25), Neovim (24), Go (24), SQL and databases (23), low-level design (22), Claude Code plugins (21), networking and operating systems (19), Git (18), behavioural interviews (17). Every track is a [reading course](docs/curriculum.md), from beginner to advanced: short written lessons with walkthroughs, quizzes, sorting and ordering exercises, videos, links to good articles, and interview questions. Below most lessons, **Go deeper** opens a longer, step-by-step explanation (trade-offs, failure modes, production concerns). |
| **180 animations** | Short captioned animations with pause, scrub and speed controls, beside the diagrams where movement helps: consistent hashing, the KV cache, two pointers, garbage collection. |
| **164 coding problems** | Solve in Python, Go or Java. Tests run in throwaway Docker containers with no network. |
| **175 hands-on labs** | At `/labs`: runnable cells and 351 auto-checked tasks: Java up to Spring Boot, NumPy, pandas, scikit-learn, LangChain, LangGraph, Deep Agents, and a lab in every machine learning, Git and Neovim lesson (the Neovim labs drive a real headless editor). |
| **Study planner** | Your dates and hours become a day-by-day calendar with spaced reviews, `.ics` export and rebalancing. Or make an open-ended plan: no end date, so many days a week, until you have covered what you chose. |
| **Whiteboard** | An Excalidraw board beside any lesson, lab or problem (Alt+W), saved to your account, for jotting down a design as you go. |
| **Mock interviews** | An AI interviewer for system design and AI system design, graded against a rubric (needs an Anthropic or OpenAI API key). |
| **Observability** | Optional self-hosted [Langfuse](https://langfuse.com) to see traces of your agents and of Nexus's own AI calls. |

## Screenshots

### Courses you read
![A caching lesson with a walkthrough and a quiz, beside the course outline](docs/screenshots/lesson.png)
![The Python course page with its outcomes and contents](docs/screenshots/python-track.png)

### A whiteboard beside any page
![A caching sketch on the whiteboard beside a system design lesson](docs/screenshots/whiteboard.png)
![Working notes on the whiteboard beside a coding problem](docs/screenshots/whiteboard-problem.png)

### Coding problems with a judge
![The Two Sum problem with a Python editor and an accepted result](docs/screenshots/problem-editor.png)

### Playground
![The playground with a Python program and its output](docs/screenshots/playground.png)

### Study plan
![An open-ended study plan laid out on a calendar](docs/screenshots/study-plan.png)

### Mock interviews
![A list of system design and AI system design mock interview prompts](docs/screenshots/interviews.png)

## Quick start

You need [Docker](https://docs.docker.com/get-docker/), [uv](https://docs.astral.sh/uv/),
[pnpm](https://pnpm.io) with Node.js 20.19 or newer, and the
[Supabase CLI](https://supabase.com/docs/guides/cli). Nexus is developed on macOS. Linux should work;
Windows (through WSL) has not been tried.

```bash
git clone https://github.com/fagom/nexus.git
cd nexus
./nexus runtimes   # once: download and build the code sandboxes
./nexus start      # database, migrations, content, web build, app
```

Open http://127.0.0.1:8200. The first visit creates your account.

To use mock interviews, AI code review and "Run with real model" in labs, add a key to
`services/api/.env` and run `./nexus restart`:

```bash
ANTHROPIC_API_KEY=...
# or
OPENAI_API_KEY=...
```

Everything else works without a key. Calls made with your key are billed by the provider.

## Using Nexus

1. **Onboarding:** pick your level, interview date, study days and focus areas.
2. **Study plan:** create a plan (with a date, or *Custom, no end date*) and work through "Today" on the dashboard. Missed days? Press *Rebalance*.
3. **Learn:** read a lesson, try its quizzes, then answer the interview questions. Open **Go deeper** when you want the long version.
4. **Practise:** solve problems, run the labs, and take mock interviews.
5. **Review:** reviews come back after 3, 10 and 30 days. Keep notes, snippets and bookmarks as you go.

## Commands

| Command | What it does |
|---|---|
| `./nexus start` / `stop` / `restart` | Run the app in the background (`stop --all` also stops the database) |
| `./nexus dev` | Hot reload: API on :8200, web on http://127.0.0.1:5190 |
| `./nexus status` / `logs` | Is it up, are the sandboxes ready |
| `./nexus seed` | Reload `content/` into the database |
| `./nexus test` | Content check, API tests, web tests and type check (`--full` also runs every solution and lab) |
| `./nexus observability up` / `down` | Start or stop Langfuse |
| `./nexus reset-password` | Set a new sign-in password |
| `./nexus hooks` | Check commit messages on your clone |

## Releases and upgrading

Releases are on [GitHub](https://github.com/fagom/nexus/releases), with what changed in
[CHANGELOG.md](CHANGELOG.md). To move to a newer one, follow [UPGRADING.md](UPGRADING.md).

## Local development

```bash
./nexus dev          # API and web with hot reload
./nexus test         # before you push
```

| Path | Contents |
|---|---|
| `apps/web` | React, TypeScript, Vite, Tailwind CSS |
| `services/api` | FastAPI: curriculum, code runner, judge, labs, planner, AI interviewer (LangChain, LangGraph) |
| `content` | Tracks, lessons, problems, labs, study plans, interview prompts |
| `runner` | Sandbox languages and the data and AI image |
| `scripts` | Sources for generated content |
| `supabase` | Database migrations (Postgres through the Supabase CLI) |
| `observability` | Docker Compose file for Langfuse |

## Security

Nexus is built to run on your own computer. The app, and the database that `./nexus` starts, listen on
`127.0.0.1` only. Start the database with `./nexus`: a plain `supabase start` publishes it on every network
interface with default passwords. Code you run goes into a container with no network and limited memory,
CPU and processes.

Nexus has a single account and has **not** been hardened as a public, multi-user service. On a server,
keep a firewall that allows only SSH and HTTPS, create your account before making the app reachable (the
first visitor becomes the administrator), and put an HTTPS proxy or a private network in front of it.

## Contributing

Bug reports, lesson fixes, new problems and labs are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md);
commit messages follow [Conventional Commits](https://www.conventionalcommits.org).

## Licence

Copyright (C) 2026 Subhashis Pradhan.

Nexus is free software under the [GNU Affero General Public License v3.0](LICENSE). If you run a modified
version as a network service, you must offer its source to the users of that service.

Parts of the web app come from [Paperclip](https://github.com/paperclipai/paperclip) (MIT), and the
bundled fonts are under the SIL Open Font License. See
[THIRD_PARTY_NOTICES.md](apps/web/THIRD_PARTY_NOTICES.md). Linked videos and articles belong to their
authors.
