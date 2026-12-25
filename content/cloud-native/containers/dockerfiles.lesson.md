---
title: A good Dockerfile
level: beginner
minutes: 12
summary: Put what rarely changes at the top and what changes often at the bottom. That one habit turns a build of minutes into one of seconds.
outcomes:
  - Order the steps so that the cache does its work
  - Separate building from running with several stages
  - Start the program so that it hears the signal to stop
key_points:
  - If one step changes, all the ones after it run again.
  - Copy the list of dependencies first, install, and copy the code only then.
  - A multi-stage build leaves the compiler and tools behind.
  - Use the exec form for CMD, and an ordinary user instead of root.
references:
  - {kind: docs, title: Building best practices, url: "https://docs.docker.com/build/building/best-practices/", source: Docker docs, minutes: 29, why: "The complete list, with reasons."}
  - {kind: docs, title: Multi-stage builds, url: "https://docs.docker.com/build/building/multi-stage/", source: Docker docs, minutes: 14, why: "From a simple example to stages used for testing."}
  - {kind: video, title: Docker Multi-Stage Builds - Fast and Efficient Dockerfiles, url: "https://www.youtube.com/watch?v=_Q9KSFUZH0c", source: Depot, minutes: 7, why: "Short and practical, from people who speed up builds for a living."}
interview:
  - q: Your image takes six minutes to build after every little change. What do you do?
    level: beginner
    a: "Look at which step stops using the cache. Usually it's COPY . . before the installation, so every change to the code reinstalls everything. I copy only the lock file first, then install, then the code. I also check .dockerignore, and in the pipeline whether the cache is kept between runs at all."
  - q: A container always takes ten seconds to stop. Why?
    level: intermediate
    a: It isn't reacting to SIGTERM, so Docker kills it after ten seconds. Often the shell form of CMD is the reason, since then sh is process 1 and doesn't pass the signal on. The other possibility is that the program itself doesn't handle it, because process 1 has no default behaviour for SIGTERM. The exec form and a handler, or a small init such as tini, solve it.
---
A Dockerfile is a recipe. And as in any kitchen, it isn't only about what goes in, but about the order. Anyone who boils the pasta first and then goes shopping for the sauce waits twice.

## The order decides

Here are two recipes for the same Python app. Which one is better?

:::compare
tabs:
  - label: Version A
    text: |
      ```dockerfile
      FROM python:3.13-slim
      WORKDIR /app
      COPY . .
      RUN pip install -r requirements.txt
      CMD ["python", "app.py"]
      ```
  - label: Version B
    text: |
      ```dockerfile
      FROM python:3.13-slim
      WORKDIR /app
      COPY requirements.txt .
      RUN pip install -r requirements.txt
      COPY . .
      CMD ["python", "app.py"]
      ```
:::

The finished image is identical. The difference shows on the second build, when you've changed one line of code:

:::bars
title: "Rebuilding after changing one line"
unit: " s"
caption: "Measured, with an installation that takes six seconds. In real projects it's often minutes instead of seconds."
items:
  - {label: "Version A, code first", value: 6.75}
  - {label: "Version B, dependencies first", value: 0.51}
:::

Docker remembers every step's result. If the step and everything it copies are unchanged, it takes the result from the cache. But as soon as **one** step is new, all those after it run again.

:::slides
title: Which steps run again?
nodes:
  f: blob 0,1.2 FROM
  r: doc 3,1.2 COPY list
  i: worker 6,1.2 INSTALL
  c: doc 9,1.2 COPY code
frames:
  - title: You change the code
    text: "In version B, the list and the installation come from the cache. Only the last step runs, in half a second."
    links: ["f -> r", "r -> i", "i ~> c: new"]
    hot: [c]
  - title: You add a library
    text: "The list has changed. The installation has to run, and the copying after it as well. That's right, after all."
    links: ["f -> r", "r ~> i: new", "i ~> c: new"]
    hot: [r, i, c]
  - title: The base is new
    text: "Everything runs again. That happens once a month, and brings security updates with it."
    links: ["f ~> r: new", "r ~> i: new", "i ~> c: new"]
    hot: [f, r, i, c]
:::

The rule: **sort by how often something changes.** Rare things at the top, frequent ones at the bottom.

## Build in one place, run in another

For building you need a compiler, tools and test libraries. For running you don't. With several stages you leave them behind:

```dockerfile
FROM golang:1.26 AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 go build -o /app ./cmd/api

FROM gcr.io/distroless/static:nonroot
COPY --from=build /app /app
CMD ["/app"]
```

Only what's in the **last** stage ends up in the image. The first contained the Go toolchain, at hundreds of megabytes. The second contains your program and a few certificates. No shell, no package manager.

The same works for a web app: build with Node in the first stage, and copy only the finished files into a small web server in the second.

## Starting properly

```dockerfile
CMD ["python", "app.py"]      # exec form: python is process 1
CMD python app.py             # shell form: sh is process 1, python its child
```

It looks like a matter of taste. When stopping, it isn't. `docker stop` sends **SIGTERM** ("please finish"), waits ten seconds and then kills. A shell in between often doesn't pass the signal on.

I tried both: with a shell in front, stopping took **10.4 seconds** and ended with code 137, so it was killed. With a program that hears the signal itself, 0.3 seconds and code 0. In those ten seconds, a real service would've broken off open requests without a word.

:::note
kind: tip
title: Process 1 is special
text: |
  An ordinary process is ended by SIGTERM even if it does nothing about it. For process 1, the kernel leaves that default out. So your program has to handle the signal explicitly, or you put a small init in front with `docker run --init`.
:::

## The rest in five lines

:::order
prompt: Put a good Dockerfile for a Node app in order.
items:
  - "FROM with a precise, slim base"
  - "WORKDIR /app"
  - "COPY package.json and the lock file"
  - "RUN npm ci"
  - "COPY . . (with a .dockerignore)"
  - "USER node"
  - "CMD in the exec form"
why: Dependencies before code, for the cache. USER comes only after the installation, which often still needs root, and before the start, so that the program doesn't have it.
:::

`.dockerignore` deserves a mention of its own. Without it, `COPY . .` also brings `.git`, `node_modules` from your Mac and perhaps `.env`. That makes the build slow, the cache useless and, in the worst case, the password public.

:::quiz
questions:
  - q: "Why do you copy package.json before the rest of the code?"
    options: ["So that the installation only runs again if the dependencies have changed", "Because npm can't work otherwise", "To make the image smaller", "So that the code isn't overwritten"]
    answer: 1
    why: The image is the same size. What you save is time, on every single build.
  - q: "docker stop always takes ten seconds. What's the most likely reason?"
    options: ["The image is too large", "The disk is slow", "The network has to be closed down", "The program doesn't get the SIGTERM, or ignores it"]
    answer: 4
    why: After ten seconds Docker sends SIGKILL. You can tell by exit code 137.
  - q: "What ends up in the finished image with a multi-stage build?"
    options: ["All the stages, compressed", "Only what's in the last stage", "The largest stage", "Everything that isn't in .dockerignore"]
    answer: 2
    why: From the earlier ones you take exactly what you fetch with COPY --from.
:::

:::video
youtube_id: _Q9KSFUZH0c
title: Docker Multi-Stage Builds - Fast and Efficient Dockerfiles
channel: Depot
minutes: 7
why: "Seven minutes, with before and after."
:::

:::think
prompt: |
  The build is quick on your laptop, and takes the full six minutes in the pipeline every time, even though nothing's changed. The Dockerfile is in good order. Why?
answer: |
  The pipeline usually runs on a fresh machine. It has no cache at all, so every layer has to be made anew. You have to put the cache somewhere and fetch it again, for example in the image registry with `--cache-to` and `--cache-from`, or in the pipeline's own cache. And check whether something changes in every run **before** the expensive step, such as `ARG BUILD_DATE` or `ARG COMMIT` at the top. Move that as far down as possible.
:::
