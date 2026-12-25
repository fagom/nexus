---
title: Looking inside the box
level: advanced
minutes: 12
summary: You already know what a container is for. Now look at the two parts of the kernel it's made of, build one with a single command, and read its limits straight from the files.
outcomes:
  - Name the namespaces and what each one hides
  - Read limits and events in /sys/fs/cgroup
  - Judge what a container does and doesn't protect against
key_points:
  - Namespaces decide what you see. Cgroups decide how much you get.
  - Both are ordinary kernel features. unshare and a few files are enough.
  - The files in /sys/fs/cgroup know more than your program does.
  - Root in the container is, without a user namespace, root on the host.
references:
  - {kind: docs, title: namespaces(7), url: "https://man7.org/linux/man-pages/man7/namespaces.7.html", source: Linux man-pages, minutes: 9, why: "All the kinds in a table."}
  - {kind: docs, title: Control Group v2, url: "https://docs.kernel.org/admin-guide/cgroup-v2.html", source: Linux kernel documentation, minutes: 87, why: "The reference. Look up memory.high and cpu.max."}
  - {kind: article, title: "What even is a container: namespaces and cgroups", url: "https://jvns.ca/blog/2016/10/10/what-even-is-a-container/", source: Julia Evans, minutes: 4, why: "The same discovery, in four minutes."}
  - {kind: video, title: "How Docker Containers Really Work: Namespaces & cgroups Explained", url: "https://www.youtube.com/watch?v=dFGPOr_gInY", source: Bit Byte Talks, minutes: 11, why: "Both parts, animated."}
interview:
  - q: Build a container without Docker. What do you need?
    level: advanced
    a: A directory with a file system, for instance an unpacked image. Then unshare with new namespaces for processes, mounts, network and host name, a switch of the root directory with pivot_root, and a fresh /proc. For the limits I create a cgroup, write into memory.max and cpu.max and put the process into it. For security, I drop capabilities and add a seccomp filter.
  - q: What's the difference between memory.high and memory.max?
    level: advanced
    a: At memory.max it's over. If the kernel can't reclaim enough, the OOM killer strikes in that group. At memory.high the group is slowed down and has to give back memory, but nothing is killed. So high is a brake and max is the wall.
---
A theatre with several stages. Each audience sees only its own set, and thinks that's the whole world. That's what **namespaces** do. In the cellar there's a fuse box, which decides how much power each stage may draw. Those are **cgroups**.

In the course on containers you've seen what that's good for. Here you'll take off the cover.

## What you see: namespaces

:::cards
title: "Eight kinds of blinkers"
items:
  - {front: "pid", back: "Your own process numbers. The first is 1."}
  - {front: "mnt", back: "Your own file system tree."}
  - {front: "net", back: "Your own network cards, addresses, ports, firewall rules."}
  - {front: "uts", back: "Your own host name."}
  - {front: "ipc", back: "Your own shared memory areas."}
  - {front: "user", back: "Your own user numbers. Root inside, nobody outside."}
  - {front: "cgroup", back: "Your own view of the limits."}
  - {front: "time", back: "Your own clock since booting. Rarely used."}
:::

Every process is in one of each kind. It's in `/proc/self/ns`:

```text
$ ls -l /proc/self/ns        # in a container
net  -> net:[4026536097]
pid  -> pid:[4026536096]
user -> user:[4026531837]    # the same number as on the host!
time -> time:[4026531834]    # the same
```

Same number means same namespace. So in this container, `user` **isn't** separated. That's Docker's default, and we'll come back to it.

You can build one yourself, without any Docker:

```bash
sudo unshare --pid --fork --mount-proc --uts bash
hostname box      # only applies in here
ps aux            # two processes. bash is number 1
```

And you can climb into an existing one: `sudo nsenter -t 1234 -n ss -tlnp` runs `ss` in the **network** of process 1234, but with the programs of the host. That's ideal when there are no tools in the container.

## How much you get: cgroups

A cgroup is a **directory** in `/sys/fs/cgroup`. You create one with `mkdir`, and you set limits by writing into files. There's no more to it than that.

:::slides
title: A tree of groups
nodes:
  r: gateway 0,1.6 Root | 8 cores, 16 GB
  s: service 4.8,0 system.slice | sshd, logs
  k: service 4.8,3.2 kubepods | at most 14 GB
  a: worker 9.8,1.8 shop | max 512 MB
  b: worker 9.8,4.4 search | max 2 GB
frames:
  - title: Dividing up from the top
    text: "Each group can only pass on what it has itself. This way, all the pods together can never crush the system's own services."
    links: ["r -> s", "r -> k", "k -> a", "k -> b"]
  - title: shop reaches its limit
    text: "The kernel first tries to release pages **within this group**. If that isn't enough, it kills within this group. search and sshd notice nothing."
    links: ["k -> a: full"]
    hot: [a]
  - title: CPU works differently
    text: "Nobody's killed for CPU. Whoever's used up their share is paused until the next period, 100 ms by default."
    links: ["k -> b: paused"]
    hot: [b]
:::

The important files:

| File | What's in it |
|---|---|
| `memory.max` | The hard limit. Mine said `268435456`, so 256 MB. |
| `memory.high` | From here on it's slowed down. |
| `memory.events` | How often it's hit the limit, and how often something was killed. |
| `cpu.max` | `200000 100000`: 200 ms per 100 ms, so two cores. `max` means unlimited. |
| `cpu.stat` | `nr_throttled`: how often it was paused. |
| `memory.pressure` | PSI, only for this group. |

I had a program in a container of 256 MB simply collect more and more:

```text
Killed
$ cat /sys/fs/cgroup/memory.events
max 37          # hit the limit 37 times, and cleared up each time
oom_kill 1      # and once it was over
```

That's in **every** container, without any monitoring. When someone claims that memory isn't the problem, look in there.

:::note
kind: tip
title: Without containers too
text: |
  systemd does the same for ordinary services. `systemd-run --scope -p MemoryMax=2G -p CPUQuota=150% ./import.sh` runs a script with a limit. That's wonderful for a risky job on a computer on which other things are running. `systemd-cgtop` shows who's using how much.
:::

## What the box doesn't protect against

There's only **one kernel**. Whoever finds a hole in it is outside. So the walls are reinforced:

- **Capabilities.** Root's power is split into about 40 pieces. Docker takes most of them away from containers. `--privileged` gives everything back, and with it the host.
- **Seccomp.** A list of permitted system calls. What isn't needed can't be attacked.
- **User namespace.** Root in the box is a nobody outside. The most effective of the three. Podman without root works like that, and in Kubernetes it's `hostUsers: false`.

:::sort
prompt: Dangerous or harmless?
buckets: [Practically root on the host, Fine]
items:
  - {text: "docker run --privileged", into: Practically root on the host, why: "All the capabilities, all the devices."}
  - {text: "/var/run/docker.sock mounted in a container", into: Practically root on the host, why: "Whoever can talk to Docker can start a privileged one."}
  - {text: "A user other than root, with a read-only file system", into: Fine, why: "That's how it should be."}
  - {text: "A memory limit of 256 MB", into: Fine, why: "And it even protects the neighbours."}
:::

If you run code from strangers, that isn't enough. Then you need a wall with its own kernel: gVisor or a tiny virtual machine such as Firecracker.

:::quiz
questions:
  - q: "Which part ensures that a container can't see the host's processes?"
    options: ["A cgroup", "Seccomp", "The PID namespace", "The image"]
    answer: 3
    why: Namespaces are for seeing, and cgroups for how much.
  - q: "Where do you see whether a container was throttled?"
    options: ["nr_throttled in cpu.stat", "memory.events", "/proc/self/ns", "docker images"]
    answer: 1
    why: That's how many periods it was paused in. CPU limits cause slowness, and never a kill.
  - q: "In a container, the user namespace has the same number as on the host. What does that mean?"
    options: ["The container is broken", "It has no user", "It's especially well protected", "Root inside is the same user number as root outside"]
    answer: 4
    why: If it breaks out, it's root. So don't run programs as root, or switch on user namespaces.
:::

:::video
youtube_id: dFGPOr_gInY
title: "How Docker Containers Really Work: Namespaces & cgroups Explained"
channel: Bit Byte Talks
minutes: 11
why: "A good summary of both parts in motion."
:::

:::think
prompt: |
  Two containers on one computer, with no limits. One runs a large import, and the other, a small API, becomes slow. In the API's cgroup, memory and CPU look excellent. What's going on, and where do you see it?
answer: |
  Its own usage says nothing about how long it has to **wait**. The API needs little CPU, but it isn't getting it when it wants it. Or the import's keeping the disk busy, or pushing the API's files out of the page cache. You see it in the API's **pressure** files: `cpu.pressure`, `io.pressure`, `memory.pressure`. If `some` is high there, it's suffering from its neighbour. Solution: give both a weight (`cpu.weight`, in Kubernetes the requests), limit the import's memory and disk (`io.max`), and guarantee the API's memory with `memory.low`. The rule: usage shows who's taking, and pressure shows who's suffering.
:::
