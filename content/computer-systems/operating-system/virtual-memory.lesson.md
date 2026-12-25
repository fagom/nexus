---
title: Every process gets its own world
level: intermediate
minutes: 13
summary: No program ever sees the real memory. It gets a map on which everything looks free, and the kernel fills it in only when somebody really steps on it.
outcomes:
  - Explain how an address becomes a place in memory
  - Tell apart mapped and really used memory
  - Say why the order in which you read counts
key_points:
  - Memory is divided into pages of 4 KB. A table translates them.
  - Reserving costs nothing. Only the first write brings in a real page.
  - Processes can share pages, and that's why libraries are only in memory once.
  - Neighbouring data is fast, because the processor fetches it in blocks.
references:
  - {kind: video, title: Virtual Memory Explained (including Paging), url: "https://www.youtube.com/watch?v=fGP6VHxqkIM", source: BitLemon, minutes: 8, why: "The translation with pages, beautifully animated."}
  - {kind: video, title: "But, what is Virtual Memory?", url: "https://www.youtube.com/watch?v=A9WLYbE0p-I", source: Tech With Nikola, minutes: 20, why: "The same in more detail, starting with the problems that it solves."}
  - {kind: article, title: "How does virtual memory work?", url: "https://drewdevault.com/2018/10/29/How-does-virtual-memory-work.html", source: Drew DeVault, why: "A short text, to read afterwards."}
  - {kind: article, title: Latency Numbers Every Programmer Should Know, url: "https://colin-scott.github.io/personal_website/research/interactive_latency.html", source: Colin Scott, minutes: 6, why: "How far memory, SSD and network are from each other. With a slider for the year."}
interview:
  - q: What's a page fault, and is it bad?
    level: intermediate
    a: The program touches an address that has no real page yet. The processor hands over to the kernel. Usually that's harmless, as the kernel assigns an empty page or finds it in the page cache, which is called minor. If it has to be fetched from a disk, it's major and thousands of times slower. If the address isn't allowed, there's a segmentation fault.
  - q: What's the TLB?
    level: advanced
    a: A small, very fast store in the processor for translations that have already been looked up. Without it, every access would need several more to walk through the page table. Programs with very large, scattered memory miss it a lot, and huge pages of 2 MB help there, since one entry covers 512 times as much.
---
In a hotel, every guest has a room 1. Really. When you call "room 1" from your room, reception looks at who's asking, and puts you through to **your** room 1, which is really number 417.

That's how each process lives. It believes that it has the entire memory, from zero up to a giant number. Reception is the processor, together with a table that the kernel maintains.

## Pages

Translating every single byte would take a table larger than the memory. So it's done in blocks: **pages** of 4 KB (16 KB on Apple's newer computers).

:::slides
title: From an address to a place
nodes:
  a: doc 0,0 Process A | page 1
  b: doc 0,3.2 Process B | page 1
  t: gateway 4.8,1.6 Page tables
  x: dataset 9.6,0 Frame 417
  y: dataset 9.6,1.6 Frame 88
  z: dataset 9.6,3.2 Frame 902
frames:
  - title: Same address, different place
    text: "Both read from their page 1. Each process has its own table, and so they end up in different places. Neither can even **name** the other's memory."
    links: ["a ~> t", "t ~> x", "b ~> t", "t ~> z"]
  - title: Sharing
    text: "The table may lead to the same place twice. That's how the C library is in memory only once, although 300 programs use it."
    links: ["a -> t", "b -> t", "t ~> y: both"]
    hot: [y]
  - title: Nothing there yet
    text: "The table may also say: \"Nothing here.\" The processor stops and calls the kernel. That's a **page fault**, and usually quite normal."
    links: ["a ~> t", "t ..> x: empty"]
    hot: [t]
:::

The translation has to be fast, as it happens at every access. So the processor remembers the last few in a tiny store, the **TLB**.

## Promised isn't delivered

I had a program reserve 1 GB, and then write to only 100 MB of it:

:::bars
title: What the system shows
unit: " MB"
caption: "Measured with /proc/self/status. Reserving changes only the map (VmSize). Real memory (RSS) grows only when you write to it."
items:
  - {label: "Map before", value: 20}
  - {label: "Real before", value: 15}
  - {label: "Map after reserving", value: 1044}
  - {label: "Real after reserving", value: 15}
  - {label: "Real after writing 100 MB", value: 115}
:::

The kernel hands out promises, like an airline with overbooked flights. That works because hardly anyone uses everything they reserve. If they do after all, it gets tight, and that's the subject of a later lesson.

So in `top`, **VIRT** is unimportant. A Go or Java program with 20 GB there is quite normal. **RES** is what really lies in memory, including shared pages.

:::cards
title: Four words that get mixed up
items:
  - {front: "Virtual (VSZ, VIRT)", back: "The map's size. Costs nothing."}
  - {front: "Resident (RSS, RES)", back: "What's really in memory. Shared things are counted in full by everyone."}
  - {front: "PSS", back: "Like RSS, but shared things are divided up. The only one of them that you may add up."}
  - {front: "Swap", back: "Pages that were moved out to a disk. Fine for forgotten ones, terrible for those in use."}
:::

## Files as memory

With `mmap` you can put a **file** on the map. Then you read it like an array, and the kernel fetches the pages as needed. Programs themselves are loaded this way: starting a program of 200 MB only reads the parts that are really used. SQLite and many search engines use it too, and so do the tools that start a language model from a file in no time.

The catch: every access can now secretly be a disk access. Your program just stops, and can't do anything else in the meantime.

## Neighbours are fast

Between processor and memory there are further stores, the **caches**. They fetch 64 bytes at a time (128 on Apple's). So whoever needs the next number already has it.

| Where is it? | About |
|---|---|
| L1 cache | 1 ns |
| L2 cache | 4 ns |
| Main memory | 100 ns |
| SSD | 20,000–100,000 ns |

:::compare
tabs:
  - label: Row by row
    text: |
      ```c
      for (y = 0; y < N; y++)
        for (x = 0; x < N; x++)
          sum += a[y][x];
      ```
      Each step is right next to the last one. For every 16 numbers, there's **one** trip to memory, and the processor sees what's coming.
  - label: Column by column
    text: |
      ```c
      for (x = 0; x < N; x++)
        for (y = 0; y < N; y++)
          sum += a[y][x];
      ```
      The same sum, the same number of steps. But each jumps a whole row further, and so nearly every one goes to memory. With large tables it's several times slower.
:::

It's the same reason that an array usually beats a linked list, even where the textbook says something else. And why databases for analysis store columns together.

:::note
kind: definition
title: Segmentation fault
text: |
  The program has touched an address that isn't on its map at all, or has written where it may only read. The processor notices, and the kernel ends it. Annoying, but the alternative would be to destroy somebody else's data silently.
:::

:::quiz
questions:
  - q: "A Go program shows 12 GB VIRT and 80 MB RES. How much memory is it really using?"
    options: ["12 GB", "12.08 GB", "Around 80 MB", "None"]
    answer: 3
    why: VIRT is only the map. Go reserves a lot of it, so as to have room.
  - q: "What does a page fault mean in most cases?"
    options: ["A page is being used for the first time, and the kernel is assigning it", "The memory's faulty", "The program's crashing", "The disk is full"]
    answer: 1
    why: These are the harmless minor ones. Only the major ones, from the disk, are expensive.
  - q: "Why is going through an array usually faster than going through a linked list of the same length?"
    options: ["Arrays are smaller", "Lists need locks", "Arrays aren't translated", "Neighbouring elements arrive together in the cache"]
    answer: 4
    why: With a list, each element may lie somewhere quite different, and so each step costs a trip to memory.
:::

:::video
youtube_id: fGP6VHxqkIM
title: Virtual Memory Explained (including Paging)
channel: BitLemon
minutes: 8
why: "See the table and the pages in motion once. After that it sticks."
:::

:::think
prompt: |
  A program allocates 10 GB on a computer with 8 GB. The call succeeds. It crashes three minutes later in a harmless-looking loop, without an error message of its own. Why there?
answer: |
  The allocation was only a **promise**. No page was assigned yet. The loop writes to the memory for the first time, and with every new page the kernel has to deliver. At some point it has nothing left, and looks for a process to end. The program couldn't have handled the error at all, as the allocation did report success. In the kernel's log (`dmesg`) it says "Out of memory: Killed process". Whoever wants to know at the start does as databases do: touch all the pages once when starting up, or forbid the overbooking (`vm.overcommit_memory=2`). Then it fails early, and at the right place.
:::
