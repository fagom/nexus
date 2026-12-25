---
title: When memory runs short
level: advanced
minutes: 12
summary: Linux gets by for a long time with little memory, then it gets sluggish, and in the end it shoots a process. You can see it coming if you look in the right place.
outcomes:
  - Read free, PSI and the kernel's log
  - Explain whom the OOM killer chooses and influence it
  - Tell a leak from a cache that's simply growing
key_points:
  - What counts is available, not free.
  - Before the end comes the thrashing. The computer lives, but does nothing useful.
  - The OOM killer takes the largest process, and it's often the wrong one.
  - PSI measures how long somebody had to wait. It's the best early warning.
references:
  - {kind: docs, title: PSI - Pressure Stall Information, url: "https://docs.kernel.org/accounting/psi.html", source: Linux kernel documentation, minutes: 5, why: "Short, and explains the three files exactly."}
  - {kind: article, title: "In defence of swap: common misconceptions", url: "https://chrisdown.name/2018/01/02/in-defence-of-swap.html", source: Chris Down, minutes: 17, why: "By a kernel developer. It'll probably change your mind."}
  - {kind: video, title: "What Happens When Linux Runs Out of Memory?", url: "https://www.youtube.com/watch?v=Cm3-6cOwICU", source: Nir Lichtman, minutes: 3, why: "Three minutes, tried out live."}
  - {kind: article, title: Help! Linux ate my RAM!, url: "https://www.linuxatemyram.com/", source: linuxatemyram.com, minutes: 3, why: "The answer to the most common question about it."}
interview:
  - q: How does the OOM killer choose its victim?
    level: intermediate
    a: It calculates a score for each process, which mainly depends on how much memory it uses, including swap. The value in oom_score_adj is added, from -1000, which means never, to +1000. The highest score is killed with SIGKILL. In a cgroup with its own limit, only processes in that group are considered.
  - q: A service's memory rises by 50 MB a day. How do you find out whether it's a leak?
    level: advanced
    a: I look at whether it levels off. A cache grows until it's full, and a leak goes on. Then I take heap profiles a few hours apart and compare what has increased. If the heap is stable and only RSS rises, the culprit is more likely fragmentation, native memory from a library, or threads that aren't ended.
---
A desk. At first there's plenty of room. Later you put things away in the cupboard before you take something new out. At some point you're doing nothing but walking back and forth between desk and cupboard. And in the end somebody comes along, and throws your largest folder out of the window.

Linux goes through exactly these four phases.

## Four phases

:::slides
title: From relaxed to over
nodes:
  a: service 0,1.6 Your programs
  k: gateway 5,1.6 Kernel
  c: cache 10,0 Page cache | files
  s: db 10,3.2 Swap | disk
frames:
  - title: Plenty
    text: "What's free is used by the kernel for files. `free` is small and `available` large. All's well."
    links: ["a -> k", "k ~> c: fills up"]
    hot: [c]
  - title: Clearing up
    text: "A program needs more. The kernel throws out pages of files that nobody's used for a long time. It can read them again whenever it likes. You notice nothing."
    links: ["a ~> k: more please", "c ~> k: released"]
  - title: Walking back and forth
    text: "Now it has to throw out pages that are **needed right away**, even the program code itself. It reads them again, throws others out, reads those. The disk's glowing, and nobody's getting anywhere. That's **thrashing**."
    links: ["k <-> c: again and again", "k <-> s: again and again"]
    hot: [k]
  - title: The window
    text: "Nothing's left to release. The kernel picks out a process and ends it with SIGKILL."
    links: ["k ..> a: SIGKILL"]
    hot: [a]
:::

Phase 3 is the worst. A dead process gets restarted. A computer that's thrashing answers no SSH, drops out of the load balancer, comes back again, and can go on like that for half an hour.

## Reading the numbers

```text
$ free -h
               total   used   free  shared  buff/cache  available
Mem:            15Gi  6.9Gi  3.5Gi   120Mi       4.8Gi      7.7Gi
```

**`available`** is the kernel's estimate of what programs could still get without swapping. Only that number counts.

It tells you **how much** is left, though, and not whether it hurts. For that there's **PSI**:

```text
$ cat /proc/pressure/memory
some avg10=12.40 avg60=4.10 avg300=0.90 total=...
full avg10=6.20  avg60=1.80 avg300=0.40 total=...
```

`some avg10=12.40`: during the last ten seconds, for 12.4 percent of the time **at least one** task was waiting for memory. `full`: **all** of them were waiting at the same time, so nothing useful was going on at all. Close to 0 is healthy. If `full` stays at several percent, you're in phase 3.

The same exists for `cpu` and `io`, and also for each container. That's a much better alarm than "85 percent memory used", which may be perfectly fine.

## The one with the window

:::note
kind: definition
title: OOM killer
text: |
  Out of memory. The kernel gives each process points, essentially for the memory it uses. The one with the most is ended.
:::

The largest is rarely the guilty one. A tiny script asks for the last megabyte, and your database is shot. So:

- **Protect:** `OOMScoreAdjust=-900` in the systemd service of the database.
- **Offer up:** `+500` for things that may go.
- **Fence in:** give everything its own limit (cgroup, container). Then the OOM killer looks only within the group, and whoever's greedy is hit themselves.

You find the traces in `dmesg -T | grep -i "killed process"` or `journalctl -k`. **The program's own log contains nothing**, since SIGKILL doesn't give any warning. "It just disappeared, without an error" is therefore the typical description.

:::compare
tabs:
  - label: With swap
    text: |
      Pages that have been forgotten about, such as the start-up code of a service, move to the disk. That leaves more room for what matters. When memory runs short, it gets slower gradually, and you have time to react.

      With PSI as an alarm, that's a sensible choice.
  - label: Without swap
    text: |
      Memory of programs can't be moved at all. So only the pages of files are left to throw out, and thrashing therefore exists **even without swap**. The end comes sooner and more suddenly.

      For clusters where a quick death is better than a slow life. Kubernetes long required it, and now it can handle swap.
:::

## Leak, or just full?

:::sort
prompt: What does it look like?
buckets: [Probably a leak, Probably normal]
items:
  - {text: "Rises for two hours after starting, then stays flat", into: Probably normal, why: "Caches and pools have filled up."}
  - {text: "Rises evenly for days, up to the crash", into: Probably a leak, why: "Never levels off. That's the sign."}
  - {text: "Goes up with a large job, and doesn't come down again", into: Probably normal, why: "Many languages keep memory for next time and don't return it immediately."}
  - {text: "Rises exactly along with the number of requests, never with the time", into: Probably a leak, why: "Something's left behind per request. A list, a listener, a goroutine."}
:::

A typical leak in languages with a garbage collector: not forgotten memory, but memory that **isn't forgotten**. A global dictionary as a cache, without a limit. A listener that nobody unsubscribes.

:::quiz
questions:
  - q: "free shows 300 MB free and 9 GB available, out of 16. What do you do?"
    options: ["Nothing", "Restart the computer", "Buy memory", "Empty the page cache"]
    answer: 1
    why: The memory's being used for files, and is released as soon as someone needs it.
  - q: "Your database disappeared at 3:12 without any message in its own log. Where do you look first?"
    options: ["In the network", "In the DNS", "In the file permissions", "In the kernel's log, for \"Killed process\""]
    answer: 4
    why: With SIGKILL, the program can't write anything any more. The kernel does.
  - q: "Which alarm tells you most about a real shortage of memory?"
    options: ["used over 85 percent", "Memory pressure (PSI) stays above a few percent", "free under 1 GB", "Swap isn't 0"]
    answer: 2
    why: It measures that work is standing still because of it. The others can occur on perfectly healthy computers.
:::

:::video
youtube_id: Cm3-6cOwICU
title: What Happens When Linux Runs Out of Memory?
channel: Nir Lichtman
minutes: 3
why: "You see it happen, instead of only reading about it."
:::

:::think
prompt: |
  A container with a limit of 512 MB is regularly killed by OOM. But the heap profile of the Java program shows no more than 380 MB. Where's the rest?
answer: |
  The limit counts **everything** that the group uses, and not only the heap. With Java that includes the class metadata, compiled code, the stacks of all the threads (up to 1 MB each), direct buffers of network libraries, and the garbage collector's own. 100 to 200 MB on top is quite normal. Files that the container reads count too, though they're released first. Set the heap to about 60 to 75 percent of the limit (`-XX:MaxRAMPercentage=70`), and look at the remainder with Native Memory Tracking. The same trap exists in every language: Go has `GOMEMLIMIT` for it, and in Node it's `--max-old-space-size`, which also only covers part of it.
:::
