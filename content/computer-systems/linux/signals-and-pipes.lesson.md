---
title: How processes talk to each other
level: intermediate
minutes: 12
summary: A tap on the shoulder, a pipe between two programs, a shared table. The means are fifty years old, and you use them every day, from Ctrl-C to a clean deployment.
outcomes:
  - Say what SIGTERM, SIGKILL and SIGINT do and who may refuse
  - Explain what happens in a pipeline when one side is slower
  - Choose between pipe, socket and shared memory
key_points:
  - SIGTERM is a request. SIGKILL isn't, and the program never finds out.
  - In a pipe both run at the same time. If it's full, the writer waits.
  - An exit code over 128 means that a signal did it. 137 is 128 + 9.
  - Do as little as possible in a signal handler. Set a flag and return.
references:
  - {kind: docs, title: signal(7), url: "https://man7.org/linux/man-pages/man7/signal.7.html", source: Linux man-pages, minutes: 20, why: "The full list, with what happens by default."}
  - {kind: article, title: "Should you be scared of Unix signals?", url: "https://jvns.ca/blog/2016/06/13/should-you-be-scared-of-signals/", source: Julia Evans, minutes: 7, why: "Why a handler can interrupt your program in the most unsuitable place."}
  - {kind: video, title: "Basic Unix signals with `kill`", url: "https://www.youtube.com/watch?v=mIcdOWq4MME", source: You Suck at Programming, minutes: 5, why: "Four and a half minutes at the terminal."}
interview:
  - q: How do you end a service cleanly?
    level: intermediate
    a: On SIGTERM it stops accepting new work, finishes what's under way within a limit, closes connections and ends with 0. Whoever stops it waits for that time and then sends SIGKILL. The work has to survive the SIGKILL as well, because the power can always fail, so nothing important may exist only in memory.
  - q: In cat big.log | grep error | head -1, does cat read the whole file?
    level: intermediate
    a: No. After the first hit, head ends and closes its end of the pipe. The next time grep writes, it gets a SIGPIPE and ends, and then cat does as well. So they read only a little further than the first hit, by what fits into the buffers.
---
You're working with headphones on. Someone taps you on the shoulder: "We're closing in ten minutes." You save, tidy up and leave. That's **SIGTERM**.

If someone pulls the plug on the whole building, that's **SIGKILL**. Nobody asks you.

## Signals

A signal is a small number that the kernel delivers to a process. There's no text and no details, just "it's 15".

| Signal | Number | From whom | Can it be refused? |
|---|---|---|---|
| SIGINT | 2 | Ctrl-C | Yes |
| SIGTERM | 15 | `kill`, systemd, Docker, Kubernetes | Yes |
| SIGKILL | 9 | `kill -9`, the OOM killer | **No** |
| SIGHUP | 1 | Terminal closed. By custom also: reread your configuration | Yes |
| SIGPIPE | 13 | You're writing to a pipe that nobody's reading | Yes |
| SIGSEGV | 11 | Forbidden memory access | In theory |
| SIGCHLD | 17 | One of your children has ended | Yes |

If a signal ends a process, the shell reports **128 + the number**. So 137 is a SIGKILL, 143 a SIGTERM and 130 a Ctrl-C. When you see 137 in a container, memory is the first suspect.

:::order
prompt: How does a service stop without losing a request?
items:
  - "SIGTERM arrives, and the handler sets a flag"
  - "The service no longer accepts new connections"
  - "Requests that are under way are finished"
  - "It closes database connections and files"
  - "It ends with exit code 0"
why: The order matters. Whoever first closes the database makes the requests under way fail. If it takes too long, SIGKILL comes, often after 10 or 30 seconds.
:::

:::note
kind: warning
title: kill -9 as a habit
text: |
  With `-9` a program can't tidy up: temporary files stay behind, locks stay set, children are orphaned. First `kill`, wait a few seconds, and only then `-9`. If a process survives even `-9`, it's in state `D` and is stuck in the kernel, usually with a disk or a network drive that isn't answering. Then the drive's the problem, and not the process.
:::

A handler can interrupt your program **anywhere**, even in the middle of allocating memory. So do as little as possible in it. Setting a flag that the main loop looks at is the proven way. Go, Node and asyncio already do that for you.

## Pipes

`cat access.log | grep 500 | wc -l`. The three don't run one after another, but **at the same time**:

:::slides
title: What's in the pipe
nodes:
  a: worker 0,1.4 cat
  p: queue 4.2,1.4 Pipe | 64 KB
  b: worker 8.4,1.4 grep
  h: worker 12.6,1.4 head -1
frames:
  - title: Both at work
    text: "cat writes, grep reads. The kernel holds what's in between. A pipe on Linux takes 64 KB. (I filled one: 65,536 bytes, and then it was full.)"
    links: ["a ~> p", "p ~> b"]
  - title: grep is slower
    text: "The pipe fills up, and cat's next write **waits**. That's why you can send a terabyte through with a few megabytes of memory. A brake, built in for free."
    links: ["a ..> p: waits", "p ~> b"]
    hot: [p]
  - title: The last one has had enough
    text: "head prints a line, and leaves. grep's next write gets a SIGPIPE: nobody's reading any more. It ends, and then so does cat."
    links: ["b ..> h: SIGPIPE", "p ..> b", "a ..> p"]
    hot: [h]
:::

One trap: the exit code of a pipeline is that of the **last** one. `failing-backup | gzip > backup.gz` reports success, and the file is empty. In scripts, therefore: `set -o pipefail`. How many backups have consisted of a neatly compressed nothing, nobody knows.

And there's a second output. `2>&1` sends errors to where the ordinary output goes. The order matters: `> file 2>&1` puts both in the file, and `2>&1 > file` doesn't.

## More ways

:::cards
title: From simple to fast
items:
  - {front: "Pipe", back: "One direction, usually between relatives. Text or bytes, in order."}
  - {front: "Unix socket", back: "Like a network connection, but only within the computer, and with a file name. Both directions. Faster than localhost, and you can restrict it with file permissions. Postgres and Docker use it."}
  - {front: "TCP on localhost", back: "A little slower, and works the same way when the other one later moves to another computer."}
  - {front: "Shared memory", back: "Both see the same pages. The fastest, since nothing's copied. In return you need locks, and mistakes are nasty. Databases do this."}
:::

:::sort
prompt: What fits?
buckets: [Signal, Pipe, Unix socket, Shared memory]
items:
  - {text: "\"Please reread your configuration\"", into: Signal, why: "There's nothing more to say than that."}
  - {text: "Send the output of a dump into gzip", into: Pipe, why: "One direction, one after the other."}
  - {text: "nginx passes requests to an app on the same computer", into: Unix socket, why: "Questions and answers, many at a time, not reachable from outside."}
  - {text: "Several processes work on the same video frames, 60 times a second", into: Shared memory, why: "Copying would be the most expensive part."}
:::

## Why is Ctrl-C ignored in my container?

A question that everyone meets sooner or later. The kernel treats **process 1** specially: signals for which it hasn't registered a handler are simply ignored. If your Dockerfile says `CMD python app.py`, a shell is process 1, and it doesn't pass the signal on. So nothing happens, for ten seconds, and then SIGKILL comes. The solution: `CMD ["python", "app.py"]`, a handler in the program, or `--init`.

:::quiz
questions:
  - q: "A container ended with code 137. What happened?"
    options: ["The program called exit(137)", "SIGTERM was handled", "SIGKILL, often due to a lack of memory", "The port was taken"]
    answer: 3
    why: 137 is 128 + 9. Look at whether \"OOMKilled\" is there.
  - q: "What happens in a pipe if the reader is much slower than the writer?"
    options: ["The writer waits once the pipe's full", "Data gets lost", "Memory grows without limit", "The reader is ended"]
    answer: 1
    why: 64 KB fit in. Then write blocks until there's room again.
  - q: "`pg_dump shop | gzip > shop.gz` runs every night, always with exit code 0. What might still be wrong?"
    options: ["gzip damages the data", "Nothing", "Pipes are limited to 64 KB", "pg_dump may have failed, and nobody would see it"]
    answer: 4
    why: Only gzip's code counts, and it's happy. set -o pipefail helps, and so does a trial restore.
:::

:::video
youtube_id: mIcdOWq4MME
title: "Basic Unix signals with `kill` - SIGTERM, SIGINT, SIGKILL, etc. - You Suck at Programming #027"
channel: You Suck at Programming
minutes: 5
why: "Watch the signals arrive, live in the terminal."
:::

:::think
prompt: |
  A worker takes jobs from a queue. On SIGTERM it finishes its current one, and then ends. Mostly that works well, but with a few jobs that take five minutes, they get cut off with every deployment and start again from the beginning. What would you do?
answer: |
  First: who sends SIGKILL, and after what time? In Kubernetes it's 30 seconds by default (`terminationGracePeriodSeconds`). Raising that to six minutes is the quick solution, and it makes every deployment slower. The better question is why a job can't be **interrupted**. If it notes its progress every few seconds ("done up to line 40,000"), then on SIGTERM it can put the rest back in the queue, and the next one carries on from there. That also helps when a computer fails, where nobody gives any warning. And whatever happens, a job that runs twice mustn't do any harm.
:::
