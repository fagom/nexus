---
title: Your program has to ask
level: intermediate
minutes: 12
summary: A program can compute by itself. For everything else, from opening a file to printing a letter, it has to ask the kernel. You can listen in on that conversation.
outcomes:
  - Explain what a process has and what the kernel does for it
  - Follow fork, exec and wait
  - Use strace to find out what a program's really doing
key_points:
  - A process is a running program with its own memory, its own number and its open files.
  - System calls are the only door to the outside. They cost around ten times as much as a function call.
  - New processes come from fork, and exec then loads a different program.
  - A finished process stays as a zombie until its parent asks about it.
references:
  - {kind: course, title: "Operating Systems: Three Easy Pieces", url: "https://pages.cs.wisc.edu/~remzi/OSTEP/", source: Remzi and Andrea Arpaci-Dusseau, why: "The best textbook on it, and free. Begin with the chapters on processes."}
  - {kind: article, title: A zine about strace, url: "https://jvns.ca/blog/2015/04/14/strace-zine/", source: Julia Evans, why: "Drawn, short, and you'll want to try it out immediately."}
  - {kind: video, title: "Spying on Running Programs (strace, ltrace, system calls vs function calls)", url: "https://www.youtube.com/watch?v=2AmP7Pse4U0", source: Jacob Sorber, minutes: 4, why: "Four minutes, and you can do it."}
interview:
  - q: What happens during a system call?
    level: intermediate
    a: The program puts a number and arguments into registers and runs a special instruction. The processor switches to kernel mode and jumps to a fixed place in the kernel. It checks the arguments and permissions, does the work, and switches back with a result. If the program has to wait, for the disk for example, another one runs in the meantime.
  - q: What's the difference between fork and exec?
    level: intermediate
    a: fork copies the calling process. Afterwards there are two, which differ only in the return value. The memory's shared at first, and only copied when somebody writes. exec replaces the program in the existing process with another one, and the process number stays. A shell does both, first fork, then exec in the child.
---
You're in a restaurant. You may talk, think and write on your napkin as you please. But you can't go into the kitchen. If you want something, you order it, and somebody brings it.

A program lives like that. It may do arithmetic and use its own memory. The kitchen with the disk, network, screen and other programs is the **kernel's** domain. The order is called a **system call**.

## What a process has

:::cards
title: "In the kernel's file on each process"
items:
  - {front: "A number", back: "The PID, and its parent's too."}
  - {front: "Its own memory", back: "It sees only its own. Two processes can have the same address, and mean two different things."}
  - {front: "Open files", back: "A numbered list. 0 is the input, 1 the output, 2 the errors. Connections are in there as well."}
  - {front: "An identity", back: "Which user, which rights, which environment variables."}
  - {front: "One or more threads", back: "That's what really gets computed. All of them share everything above."}
:::

On Linux you can look at all this, since it's laid out as files: `ls -l /proc/1234/fd` shows the open files, `/proc/1234/environ` the environment variables. So that's one more reason not to leave secrets lying around there.

## Asking costs something

:::bars
title: Measured in Python, per call
unit: " ns"
caption: "Linux in a VM on a laptop. getppid does practically nothing in the kernel, so it's nearly all the cost of the way there and back (and of Python). Writing includes copying 4 KB."
items:
  - {label: Empty function, value: 22}
  - {label: System call getppid, value: 169}
  - {label: "Write 4 KB to a file", value: 399}
:::

That sounds like nothing, and for one it's nothing. But read a file of 2 MB **byte by byte**, with one system call each, and it takes 0.53 s. If Python fetches larger pieces and hands out the bytes from its own memory, it's 0.05 s. That's what **buffering** is, and that's why it's in nearly every library.

## How new processes are made

You type `ls` into the shell:

:::slides
title: fork, exec, wait
nodes:
  s: service 0,1.5 Shell | PID 100
  c: service 5,0 Copy | PID 101
  l: worker 10,1.5 ls | PID 101
frames:
  - title: fork
    text: "The shell copies itself. Now there are two, and both continue at the same line. In one the answer is 101, in the other 0. That's how each knows who it is."
    links: ["s ~> c: fork"]
    hot: [c]
  - title: exec
    text: "The copy says: \"Replace me with /bin/ls.\" The number stays 101, and so do the open files. The program is a completely new one."
    links: ["c ~> l: exec"]
    hot: [l]
  - title: Ending
    text: "ls prints its list and ends with a number. 0 means that everything's fine. The kernel keeps this number."
    hot: [l]
  - title: wait
    text: "The shell collects the number. Only now does the entry disappear completely."
    links: ["l ~> s: exit code 0"]
    hot: [s]
:::

Why in two steps? In between, the copy can still set things up: send the output into a file, switch users, take away rights. `ls > list.txt` works in exactly this gap, and `ls` knows nothing about it.

Isn't copying expensive? No, since nothing's copied at first. Both share the memory, and only when one writes to a page is it copied (**copy-on-write**). In my measurement a whole fork cost 1.7 ms.

## Zombies and orphans

If the parent never collects the number, the finished process stays in the list: a **zombie** (`Z` in `ps`). It needs no memory and no CPU, just a number. A few don't matter. A thousand and more are a bug in the parent. You can't kill them, since they're dead already. You have to get at the parent.

If the parent dies first, the child is an **orphan**, and process 1 adopts it. In a container, process 1 is often your own program, which was never meant to be a foster parent. That's why `docker run --init` exists.

## Listening in

`strace` shows every system call. That's as close to a superpower as it gets:

```bash
strace -f -e trace=openat,connect ./app      # start the program under observation
strace -p 1234                               # listen in on a running one
strace -c ./app                              # just count, and add up
```

A program reports "Configuration not found", and doesn't say where it looked:

```text
openat(AT_FDCWD, "/etc/tea/config.yml", O_RDONLY) = -1 ENOENT (No such file or directory)
openat(AT_FDCWD, "/root/.tea/config.yml", O_RDONLY) = -1 EACCES (Permission denied)
```

Now you know. Nobody had to read any source code.

:::sort
prompt: Does it need a system call?
buckets: ["Yes", "No"]
items:
  - {text: Add two numbers, into: "No", why: "Just the processor."}
  - {text: Open a file, into: "Yes", why: "openat"}
  - {text: Sort a list in memory, into: "No", why: "Your own memory, your own business."}
  - {text: Send something over the network, into: "Yes", why: "send or write"}
  - {text: Start a thread, into: "Yes", why: "clone"}
:::

:::note
kind: warning
title: Not on a busy server
text: |
  `strace` stops the program at every single call. It can make it many times slower. On a test computer that's fine, and in production only briefly and with a filter. For the serious cases there's eBPF, which comes later on.
:::

:::quiz
questions:
  - q: "Why does the shell use fork and then exec, and not one single step?"
    options: ["For historical reasons only", "In between, the child can redirect files or change its rights", "Because exec doesn't work without root", "To save memory"]
    answer: 2
    why: Pipes and redirections live from this gap.
  - q: "A program shows up as Z in ps. What do you do?"
    options: ["kill -9 on the zombie", "Restart the computer", "Look at the parent that isn't collecting its children", "Add more memory"]
    answer: 3
    why: The zombie has already ended. Only its parent can clear away the entry.
  - q: "A program writes a file line by line, unbuffered, and is slow. What's the reason?"
    options: ["One system call per line", "Too many processes", "Copy-on-write", "Zombies"]
    answer: 1
    why: Every call costs the way to the kernel and back. Collect them and write in larger pieces.
:::

:::video
youtube_id: 2AmP7Pse4U0
title: Spying on Running Programs (strace, ltrace, system calls vs function calls)
channel: Jacob Sorber
minutes: 4
why: "Short and practical. Try it straight afterwards with a program that you know."
:::

:::think
prompt: |
  A Python service with 2 GB of memory starts eight workers by fork. The monitoring shows 2 GB for each, so 16 GB. The computer only has 8 GB, and is running fine. What's going on, and why does it get tight after a few hours?
answer: |
  Right after the fork, all eight **share** the same 2 GB. The monitoring counts them for each one (RSS counts shared pages in full), and so counts everything several times. The honest figure is PSS, which divides shared pages between their users (`/proc/PID/smaps_rollup`). Over time each worker writes to pages, and each one written to is copied. In Python even **reading** is enough: every object has a reference counter that changes whenever it's used. So the shared pages slowly turn into private ones. Python has `gc.freeze()` for the time before forking, and since 3.12 some objects are "immortal" and don't count any more. That slows it down, but it doesn't stop it entirely.
:::
