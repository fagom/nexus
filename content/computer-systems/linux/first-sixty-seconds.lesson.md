---
title: The first sixty seconds on a slow server
level: advanced
minutes: 12
summary: You're logged in, everyone's watching, and the computer's slow. Eight commands in a fixed order, and you'll know which resource it is.
outcomes:
  - Go through the usual commands and know what to look for in each
  - Use the USE method on any resource
  - Avoid jumping to a conclusion in the first ten seconds
key_points:
  - For each resource ask about utilisation, saturation and errors.
  - Saturation, so the queue, hurts. Utilisation alone doesn't.
  - First the overall view, then the process, then the function.
  - Write down what you see before you change anything.
references:
  - {kind: article, title: "Linux Performance Analysis in 60,000 Milliseconds (PDF)", url: "https://www.brendangregg.com/Articles/Netflix_Linux_Perf_Analysis_60s.pdf", source: Brendan Gregg and the Netflix performance team, why: "The original of this list."}
  - {kind: article, title: The USE Method, url: "https://www.brendangregg.com/usemethod.html", source: Brendan Gregg, minutes: 16, why: "The method behind it. There are ready-made lists for Linux too."}
  - {kind: video, title: Linux Performance Analysis in 60 seconds, url: "https://www.youtube.com/watch?v=ZdVpKx6Wmc8", source: Brendan Gregg, minutes: 1, why: "It really does take just over a minute."}
  - {kind: video, title: "Linux Performance Tools, Brendan Gregg, part 1 of 2", url: "https://www.youtube.com/watch?v=FJW8nGV4jxY", source: Brendan Gregg, minutes: 54, why: "If you want to go in properly afterwards."}
interview:
  - q: A server is slow. What do you do in the first minute?
    level: intermediate
    a: I get an overall picture and change nothing yet. uptime for the load and its direction, dmesg for messages from the kernel, vmstat for CPU, memory and swap, mpstat for single full cores, iostat for the disks, free for memory, sar or ss for the network, and top at the end for the processes. For each resource I ask about utilisation, saturation and errors.
  - q: What's the difference between utilisation and saturation?
    level: intermediate
    a: Utilisation is how busy something is, and saturation is how much is waiting for it. A CPU at 100 percent without a queue is well used. At 100 percent with 30 threads waiting it's a problem. Averages hide a lot here, since 60 percent over a minute can be ten seconds of 100 percent with a long queue.
---
A doctor in A&E doesn't begin with "It's probably the appendix". They measure pulse, blood pressure, temperature and oxygen, always in the same order. It takes a minute. After that they know where to look more closely.

Brendan Gregg made such a list for Linux, back when he was at Netflix. It's become the standard.

## The list

:::order
prompt: In which order do you look?
items:
  - "uptime: is the load high, and is it rising or falling?"
  - "dmesg -T | tail: has the kernel already reported something?"
  - "vmstat 1: overall picture of CPU, memory and swap"
  - "mpstat -P ALL 1: is just a single core full?"
  - "iostat -xz 1: how are the disks?"
  - "free -m: is there still memory available?"
  - "ss -s and sar -n DEV 1: network"
  - "top: only now, who is it?"
why: From the whole to the detail. Whoever begins with top sees the largest process and holds it responsible, though it may only be the victim.
:::

## What to look for

**`uptime`**: `load average: 30.02, 26.43, 19.02`. Rising from right to left, so it's getting worse. How many cores? `nproc`.

**`dmesg`**: two lines here can save an hour. `Out of memory: Killed process`, `TCP: request_sock_TCP: Possible SYN flooding`, `I/O error`.

**`vmstat 1`** is the most valuable one:

```text
procs -----------memory---------- ---swap-- -----io---- -system-- ------cpu-----
 r  b   swpd   free   buff  cache   si   so    bi    bo   in   cs us sy id wa st
34  0      0 200889 73708 591828    0    0     0     5    6   10 96  1  3  0  0
```

:::cards
title: Reading vmstat
items:
  - {front: "r", back: "Running or waiting for a core. More than you have cores? Then the CPU is **saturated**."}
  - {front: "b", back: "Stuck, usually because of a disk."}
  - {front: "si, so", back: "Swap in and out. If it's regularly not 0, memory's running short."}
  - {front: "us, sy", back: "Time in programs and in the kernel. A lot of sy: very many system calls, or a lot of network."}
  - {front: "wa", back: "Idle, while something's waiting for a disk."}
  - {front: "st", back: "Stolen by the virtual computer next door. You can't do anything about it, except move."}
:::

The **first line** is the average since booting. Ignore it.

**`mpstat -P ALL 1`**: 12 percent on average with 8 cores can mean that **one** is at 100. Then a program's computing in a single thread, and seven more cores won't help it.

**`iostat -xz 1`**: `await` is how long a request takes, waiting included. `aqu-sz` is the queue. `%util` at 100 meant "full" for old disks. SSDs process many at once, so there it means "always something to do", and no more.

## The method behind it

You can forget the commands. Remember three questions for every resource (**USE**):

| | Utilisation | Saturation | Errors |
|---|---|---|---|
| **CPU** | `mpstat` | `r` in vmstat, PSI | rare |
| **Memory** | `free` | `si`/`so`, PSI | OOM in dmesg |
| **Disk** | `iostat %util` | `aqu-sz`, `await` | dmesg |
| **Network** | `sar -n DEV` | drops, retransmits | `ip -s link` |

This works for things that aren't hardware too: **connection pools** (how many are taken, how many are waiting, how many timed out), thread pools, open files. With ordinary web services, it's very often one of those and not a processor.

:::slides
title: Following the lead
nodes:
  u: clock 0,1.7 uptime | load 30
  c: worker 4.6,0 CPU | r is 2
  d: db 4.6,1.7 Disk | await 180 ms
  m: dataset 7.4,3.4 Memory | si, so busy
  p: search 11.4,3.4 Process | who is it?
frames:
  - title: The load is 30
    text: "With 8 cores that's far too much. Many would now say: \"We need more CPU.\""
    hot: [u]
  - title: It isn't the CPU
    text: "vmstat shows r = 2. Hardly anybody's waiting for a core. But b = 28: they're stuck, usually because of a disk."
    links: ["u ..> c: no", "u ~> d: b = 28"]
    hot: [d]
  - title: Why's the disk busy?
    text: "iostat shows a long queue. And vmstat shows si and so in the thousands. So the disk's busy with **swapping**."
    links: ["u -> d", "d ~> m: swap"]
    hot: [m]
  - title: Only now, who?
    text: "Sorted by memory, top shows an import that's using 14 of 16 GB. Three steps, from \"we need more CPU\" to the real cause."
    links: ["u -> d", "d -> m", "m ~> p: top"]
    hot: [p]
:::

:::sort
prompt: Which resource is it?
buckets: [CPU, Memory, Disk, None of these]
items:
  - {text: "r = 40 with 8 cores, us = 97", into: CPU, why: "Full, and there's a queue."}
  - {text: "si and so in the thousands, b = 6", into: Memory, why: "The disk's working, but only because memory's short. A symptom, and not the cause."}
  - {text: "await = 180 ms, aqu-sz = 25, CPU idle", into: Disk, why: "Everyone's queuing for the disk."}
  - {text: "Everything's quiet, but requests take 5 seconds", into: None of these, why: "Then it's waiting: for a lock, a database, another service, or a free connection."}
:::

The last case is the most common with web services. The computer's bored, and still everything's slow. Then this list has nevertheless told you something valuable: stop looking here, and go to where it's **waiting**.

:::note
kind: warning
title: Write first, then restart
text: |
  After a restart, all is usually well, and the cause is gone for good. If the damage allows it, take a minute beforehand and save: `vmstat`, `top -b -n1`, `ss -s`, `dmesg`, a stack dump of the program. If users are suffering, take one of several servers out of the load balancer and keep it, instead of restarting it.
:::

:::quiz
questions:
  - q: "8 cores, 13 percent CPU on average, and a batch job is slow. What do you check?"
    options: ["Whether more memory helps", "Whether a single core is at 100 percent", "Whether the network's full", "Nothing, 13 percent is fine"]
    answer: 2
    why: An eighth is 12.5 percent. That looks suspiciously like exactly one thread running at full speed.
  - q: "Why isn't top the first command?"
    options: ["It's too slow", "It needs root", "It shows wrong numbers", "It leads you to a process before you know which resource is short"]
    answer: 4
    why: The largest process may just be the one that suffers most.
  - q: "CPU at 100 percent, r = 8 with 8 cores, answers are fast. A problem?"
    options: ["No, it's fully used without a queue", "Yes, restart immediately", "Yes, more cores are needed urgently", "That can't be"]
    answer: 1
    why: There's no saturation. But you have no reserve left, so keep an eye on it.
:::

:::video
youtube_id: ZdVpKx6Wmc8
title: Linux Performance Analysis in 60 seconds
channel: Brendan Gregg
minutes: 1
why: "The shortest video in this course. Afterwards, run the commands on your own computer while it's healthy."
:::

:::think
prompt: |
  You run the list, and all of it looks normal. Your colleague says: "I can't see anything." Why was it worth having run it a week ago, too, when everything was fine?
answer: |
  Because "normal" can only be judged by comparison. Is an `await` of 4 ms a lot? 20,000 context switches? 3,000 connections? On one computer yes, and on another not. Whoever knows the healthy numbers sees at a glance what's **different**, and difference is the best lead there is. That's what monitoring is for: it runs the list permanently and remembers. If you have none, then run the commands on a good day and put the output in a file. Two minutes' work. On the bad day that file is worth more than any manual.
:::
