---
title: What a container really is
level: beginner
minutes: 12
summary: It isn't a small computer. A container is an ordinary process that's been given blinkers and a ration.
outcomes:
  - Explain a container without using the word "virtual machine"
  - Name what namespaces, cgroups and images each contribute
  - Decide when a container is enough and when it isn't
key_points:
  - A container is a normal process on the host, with a restricted view and a limited ration.
  - Namespaces limit what it sees. Cgroups limit what it uses.
  - An image supplies its files, so it runs the same everywhere.
  - All containers on a machine share one kernel. That makes them light, and the wall between them thinner than with virtual machines.
references:
  - {kind: video, title: Containers From Scratch, url: "https://www.youtube.com/watch?v=8fi7uSYlOdc", source: GOTO Conferences, minutes: 43, why: "Liz Rice writes a container live in a few dozen lines of Go. After this, the magic's gone and the understanding stays."}
  - {kind: article, title: "What even is a container: namespaces and cgroups", url: "https://jvns.ca/blog/2016/10/10/what-even-is-a-container/", source: Julia Evans, minutes: 4, why: "The same idea in four minutes, with commands to try."}
  - {kind: docs, title: "What is a container?", url: "https://docs.docker.com/learn/content/what-is-a-container/", source: Docker docs, minutes: 13, why: "The official introduction with the vocabulary."}
  - {kind: article, title: "Don't panic: Kubernetes and Docker", url: "https://kubernetes.io/blog/2020/12/02/dont-panic-kubernetes-and-docker/", source: Kubernetes blog, why: "Clears up what Docker is, what containerd is and why images work with both."}
interview:
  - q: What's the difference between a container and a virtual machine?
    level: beginner
    a: A virtual machine emulates hardware and brings its own kernel. A container is a process on the host's kernel, separated by namespaces and limited by cgroups. So it starts in well under a second and needs little memory, but a hole in the kernel concerns all the containers. For strangers' code I'd add a stronger wall, such as gVisor or a micro-VM.
  - q: Is a container secure?
    level: intermediate
    a: It separates, but it isn't a safe. Many containers run as root by default, and all share the kernel. I run as an ordinary user, take away capabilities, make the file system read-only and never mount the Docker socket. Whoever has that socket has the host.
---
"It works on my machine." "Then we'll ship your machine."

That old joke is the idea of the container in one sentence. The program doesn't travel alone. It brings its libraries, its settings and its little file system with it. Then it runs on your laptop just as it does on the server.

But what's actually running there? Not a small computer in the computer. Something much simpler.

## A process with blinkers

Start a container, and ask it about itself:

```text
$ docker run --rm python:3.13-slim sh -c 'echo $$; hostname; id -u'
1
17d172af482d
0
```

It believes that it's process number 1, that its computer is called `17d172af482d`, and that it's root. On the host it's one process among hundreds, with quite a different number. The kernel is telling it a story.

:::slides
title: The same process, seen from two sides
nodes:
  k: gateway 9,1.7 Kernel | the host's
  a: worker 0,0 python | PID 48211
  b: worker 0,1.7 python | PID 48390
  c: worker 0,3.4 postgres | PID 48501
frames:
  - title: Ordinary processes
    text: "Seen from the host, there are three processes. There's no machine, no box. You could stop them with kill."
    hot: [a, b, c]
  - title: Namespaces, the blinkers
    text: "Each gets its own view of process numbers, network, host name and file system. Each believes it's alone and is number 1."
    hot: [a]
  - title: Cgroups, the ration
    text: "The kernel counts what each one uses. At most half a processor, at most 256 MB. Anyone who takes more is slowed down or stopped."
    hot: [b]
  - title: One kernel for all
    text: "There's only one kernel. That's why starting is so quick, and why a hole in it concerns everyone."
    links: ["a -> k", "b -> k", "c -> k"]
    hot: [k]
:::

:::cards
title: Three parts, three questions
items:
  - {front: "Namespaces: what do I see?", back: "Separate views of processes, network, file system, host name and users. What you can't see, you can't touch."}
  - {front: "Cgroups: what may I use?", back: "Limits for processor, memory and the number of processes. The basis for everything Kubernetes calls \"limits\" later on."}
  - {front: "Image: what do I bring?", back: "The files, packed in layers. The next lesson is about them."}
:::

"Container" isn't something the kernel knows. It's our name for these three together. Docker, Podman and containerd are tools that set them up.

## Compared with a virtual machine

:::compare
tabs:
  - label: Container
    text: |
      - Shares the host's kernel
      - Starts in a fraction of a second (0.8 s on my laptop, including Docker's own preparations)
      - A few megabytes of extra memory
      - Linux containers need a Linux kernel. On a Mac or Windows, Docker therefore runs a small virtual machine in the background
  - label: Virtual machine
    text: |
      - Brings its own kernel on imitated hardware
      - Starts in seconds to minutes
      - Hundreds of megabytes just for the operating system
      - A much stronger wall. The cloud separates its customers with these
  - label: In between
    text: |
      Micro-VMs such as Firecracker start in a fraction of a second and still have a kernel of their own. gVisor puts a second, protective kernel in front of the real one. Both are popular for running **strangers'** code, for example from AI agents.
:::

:::note
kind: warning
title: Root in the container is nearly root
text: |
  In many images the process runs as user 0. The blinkers usually hold. But if there's a hole in them, it's root on the outside as well. So add a `USER` line to your image. And never pass `/var/run/docker.sock` into a container: anyone who may talk to Docker can start a container with full access to the host.
:::

## What containers are good for

They solve **one** problem extremely well: everybody runs exactly the same thing. New colleagues are ready in ten minutes. The test in the pipeline uses the same files as production. And ten different programs, each wanting a different version of Python, get along on one server.

:::sort
prompt: Does a container solve this by itself?
buckets: ["Yes", "No"]
items:
  - {text: "Two programs need different versions of the same library", into: "Yes", why: "Each brings its own."}
  - {text: "The server crashes, and the program should go on somewhere else", into: "No", why: "That needs something that watches over several machines. That's what Kubernetes does."}
  - {text: "One program eats up all the memory", into: "Yes", why: "With a limit, only that one is stopped."}
  - {text: "Data should survive when the container is replaced", into: "No", why: "What's written inside is lost. It takes a volume for that."}
  - {text: "The program should run the same in the test and in production", into: "Yes", why: "Exactly what images were invented for."}
:::

:::quiz
questions:
  - q: "What are you running on a Linux server when you start a container?"
    options: ["A small virtual machine", "A copy of the operating system with its own kernel", "An ordinary process with a restricted view and a ration", "An emulator"]
    answer: 3
    why: From the outside you can find it in the list of processes, like any other.
  - q: "A container is only allowed 256 MB of memory. Which mechanism makes sure of that?"
    options: ["Cgroups", "Namespaces", "The image", "The network"]
    answer: 1
    why: Cgroups count and limit. Namespaces only decide what's visible.
:::

:::video
youtube_id: 8fi7uSYlOdc
title: Containers From Scratch • Liz Rice • GOTO 2018
channel: GOTO Conferences
minutes: 43
why: "You don't have to know Go. Watch how the host name, the process list and the memory limit appear one after the other."
:::

:::think
prompt: |
  A colleague says: "Our container runs Ubuntu, and the server Debian. So we've got two operating systems running." What's right, and what's wrong?
answer: |
  There's **one** kernel running, the server's. What's "Ubuntu" in the container are only the files: the shell, the package manager, the libraries. Programs talk to the kernel through a very stable interface, so Ubuntu's files get along with Debian's kernel. You can check: `uname -r` shows the same version in both. That's also why a container can't bring its own kernel module, and why a kernel update on the server concerns every container at once.
:::
