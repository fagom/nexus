---
title: Seeing where the time goes
level: advanced
minutes: 13
summary: You know that the CPU's full. But which line of code is it? Flame graphs answer that at a glance, and eBPF answers questions nobody had thought of beforehand.
outcomes:
  - Read a flame graph correctly
  - Tell on-CPU from off-CPU time
  - Ask a running kernel a question with a bpftrace line
key_points:
  - A profiler looks a hundred times a second at what's running. That's cheap and enough.
  - In a flame graph the width counts. Left to right isn't time.
  - If a program's waiting, a CPU profile shows nothing. For that there's off-CPU analysis.
  - eBPF runs small, checked programs in the kernel, safely and in production too.
references:
  - {kind: article, title: Flame Graphs, url: "https://www.brendangregg.com/flamegraphs.html", source: Brendan Gregg, minutes: 22, why: "By their inventor, with examples you can click on."}
  - {kind: docs, title: "What is eBPF?", url: "https://ebpf.io/what-is-ebpf/", source: ebpf.io, minutes: 27, why: "How it works, and why the kernel trusts these programs."}
  - {kind: docs, title: bpftrace one-liner tutorial, url: "https://github.com/bpftrace/bpftrace/blob/master/docs/tutorial_one_liners.md", source: bpftrace, why: "Twelve lines, from simple to astonishing."}
  - {kind: video, title: "Visualizing Performance - The Developers' Guide to Flame Graphs", url: "https://www.youtube.com/watch?v=VMpTU15rIZY", source: Brendan Gregg, minutes: 50, why: "How to read them, with real cases."}
interview:
  - q: How do you read a flame graph?
    level: intermediate
    a: Each box is a function, and what's on top of it was called by it. The width is the share of samples in which it was on the stack. I look for wide boxes at the top, the plateaus, because that's where the CPU itself is being used. The order from left to right is alphabetical and not a sequence, and colours usually mean nothing.
  - q: The service is slow, but the CPU profile is almost empty. What now?
    level: advanced
    a: Then it's waiting. I'd look at off-CPU time, so where threads go to sleep and for how long, for instance with offcputime from bcc, or with the runtime's own block and mutex profiles. A distributed trace often shows it even faster, because usually it's waiting for another service or for a free connection.
---
You'd like to know what your flatmate does all day. You could write down every movement. Or you look into the room a hundred times a day and note: "Kitchen. Sofa. Sofa. Sofa. Kitchen." In the evening you've got a pretty accurate picture, and they were hardly disturbed.

A **sampling profiler** does the second one.

## Looking a hundred times a second

```bash
sudo perf record -F 99 -g -p 1234 -- sleep 30   # look 99 times per second
py-spy record -o out.svg --pid 1234             # Python, without a restart
go tool pprof -http=: http://localhost:6060/debug/pprof/profile
```

Each time, it notes the whole **stack**: who called whom, down to the function that's running right now. Why 99 and not 100? So that it doesn't march in step with something that happens exactly a hundred times a second.

Thousands of such notes are unreadable. So they're stacked:

:::slides
title: From notes to a flame graph
frames:
  - title: Ten notes
    text: "Each is one look: from below upwards, who called whom."
    viz:
      - type: table
        cols: [stack, how often]
        cells: [["main > handle > parse", 6], ["main > handle > db", 1], ["main > log", 3]]
  - title: Same things merge
    text: "At the bottom is main, in all ten. Above it are handle with seven and log with three. The width shows how many."
    viz:
      - type: table
        cols: ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10"]
        cells: [[" ", " ", " ", " ", " ", " ", " ", " ", " ", " "], [h, h, h, h, h, h, h, l, l, l], [m, m, m, m, m, m, m, m, m, m]]
        tones: {"1,0": blue, "1,1": blue, "1,2": blue, "1,3": blue, "1,4": blue, "1,5": blue, "1,6": blue, "1,7": violet, "1,8": violet, "1,9": violet, "2,0": dim, "2,1": dim, "2,2": dim, "2,3": dim, "2,4": dim, "2,5": dim, "2,6": dim, "2,7": dim, "2,8": dim, "2,9": dim}
  - title: The plateau
    text: "At the top is parse, six wide. That's where 60 percent of the CPU time goes. handle is wider, but does almost nothing itself. It just calls."
    viz:
      - type: table
        cols: ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10"]
        cells: [[d, p, p, p, p, p, p, " ", " ", " "], [h, h, h, h, h, h, h, l, l, l], [m, m, m, m, m, m, m, m, m, m]]
        tones: {"0,0": blue, "0,1": bad, "0,2": bad, "0,3": bad, "0,4": bad, "0,5": bad, "0,6": bad, "1,0": blue, "1,1": blue, "1,2": blue, "1,3": blue, "1,4": blue, "1,5": blue, "1,6": blue, "1,7": violet, "1,8": violet, "1,9": violet, "2,0": dim, "2,1": dim, "2,2": dim, "2,3": dim, "2,4": dim, "2,5": dim, "2,6": dim, "2,7": dim, "2,8": dim, "2,9": dim}
:::

:::note
kind: warning
title: Three mistakes when reading them
text: |
  **Left to right isn't time.** It's sorted alphabetically, so that identical ones lie next to each other. **High isn't slow**, it's just nested deeply. **Colours** usually mean nothing, or the kind of code. Only the width counts.
:::

The nicest ones are the surprises. Nobody expects that 60 percent goes on parsing dates. Guessing which part is slow goes wrong so often that the rule is: never optimise without a profile.

## If it's waiting

A profile like this only sees what's **running**. If a request takes 2 seconds, and spends 1.95 of them waiting for the database, the flame graph shows the other 50 milliseconds, very precisely and quite uselessly.

:::compare
tabs:
  - label: On-CPU
    text: |
      Where is it computing?

      `perf`, `py-spy`, `pprof`. Right if the CPU is full.
  - label: Off-CPU
    text: |
      Where does it sleep, and for how long?

      `offcputime` from bcc, `py-spy --idle`, block and mutex profiles in Go. Right if the CPU is idle and everything's still slow.
  - label: Distributed trace
    text: |
      Which **service** is taking the time?

      OpenTelemetry. For a request that goes through several, begin here.
:::

## Asking the kernel

What if you want to know something that nobody's prepared? "Which process is writing to this file?" "How long does each disk access take, as a distribution?" In the past you'd have built a kernel module, and crashed the computer with it.

**eBPF** makes it safe. You hand the kernel a small program. A **verifier** checks beforehand that it always ends, and touches no foreign memory. Then it's attached to a place, a system call for instance, and runs there each time.

`bpftrace` turns that into one-liners:

```bash
# Who opens which file?
bpftrace -e 'tracepoint:syscalls:sys_enter_openat { printf("%s %s\n", comm, str(args.filename)); }'

# Which programs make the most system calls?
bpftrace -e 'tracepoint:raw_syscalls:sys_enter { @[comm] = count(); }'

# How long do reads take, as a histogram?
bpftrace -e 'tracepoint:syscalls:sys_enter_read { @s[tid] = nsecs; }
  tracepoint:syscalls:sys_exit_read /@s[tid]/ { @us = hist((nsecs - @s[tid]) / 1000); delete(@s[tid]); }'
```

The third is remarkable. The histogram is made **in the kernel**, and only the finished result is handed over. That's why it costs so little, even with a million events per second. An average would've hidden two groups: many at 5 µs from the page cache, and a few at 8 ms from the disk. The histogram shows both.

For everyday use there are finished tools in the `bcc` collection: `execsnoop` (which programs are being started?), `opensnoop` (files), `tcpconnect`, `biolatency` (disks), `tcpretrans` (lost packets).

:::sort
prompt: Which tool?
buckets: [Flame graph, Off-CPU or trace, bpftrace or bcc]
items:
  - {text: "One core at 100 percent, and nobody knows why", into: Flame graph, why: "It's computing. Look at what."}
  - {text: "Requests take 3 s, and the CPU's at 4 percent", into: Off-CPU or trace, why: "It's waiting."}
  - {text: "Every few seconds a short-lived process flashes up", into: bpftrace or bcc, why: "execsnoop catches it. top is too slow for that."}
  - {text: "Something deletes our file every night", into: bpftrace or bcc, why: "Trace unlink, and wait."}
:::

eBPF is no longer only for looking. Cilium uses it to build Kubernetes networks, others use it to recognise attacks, or to throw away floods of packets before the kernel even unpacks them. And it's what allows monitoring that shows HTTP requests without anything in your program being changed.

:::quiz
questions:
  - q: "In a flame graph, A is to the left of B. What does that mean?"
    options: ["A ran before B", "A is slower", "A calls B", "Nothing, it's sorted by name"]
    answer: 4
    why: Only the width and what lies on top of what have a meaning.
  - q: "What do you look for first?"
    options: ["The highest tower", "Wide boxes with nothing or little above them", "Red boxes", "The function at the bottom"]
    answer: 2
    why: That's where the CPU's really being used, and not just passed on.
  - q: "Why may eBPF programs run in the kernel, when a mistake there would be fatal?"
    options: ["They only run on test systems", "They're written by the kernel developers", "A verifier rejects anything that might not end or touches foreign memory", "They run in a virtual machine of their own computer"]
    answer: 3
    why: The check comes before loading. What it can't prove to be safe isn't let in.
:::

:::read
title: Flame Graphs
url: https://www.brendangregg.com/flamegraphs.html
source: Brendan Gregg
minutes: 22
why: "Click through one of the interactive pictures. Reading them is a matter of practice, and ten minutes are enough."
:::

:::think
prompt: |
  In the profile, `json.dumps` takes 40 percent. A colleague replaces it with a library that's five times as fast. The request only gets 5 percent quicker for users. Was the profile wrong?
answer: |
  No. The question was a different one. The profile says "40 percent **of the CPU time**". For the user what counts is the time on the clock, and most of that was perhaps waiting: 25 ms of computing out of 200. 40 percent of 25 is 10 ms, and now it's 2. So 8 ms out of 200, or 4 percent. It may still have been worth it: the servers can now handle about half as many requests again, since the CPU was the limit there. Two different goals, **throughput** and **latency**, and two different measurements. Decide beforehand which one you want to improve.
:::
