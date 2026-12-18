## 1
### Process: an isolated address space

Picture two flats in the same apartment building in Bengaluru. Each flat has its own door, its own kitchen and its own fridge. A resident of flat 4B cannot open the fridge of flat 5A unless someone in 5A lets them in or passes food through the door. If a fire starts in 5A's kitchen, it may be contained there. That separation is exactly what an operating system gives to **processes**.

A **process** is a running program together with the **memory** the operating system has set aside for it. It has its own **address space**: a private map of memory addresses. When process A reads address `0x7ffd1000`, it sees A's data; when process B reads the *same number*, it sees B's data, or an error. The numbers are **virtual addresses**, translated by the hardware and the operating system into real memory, so the two never collide.

### What a process owns

```
process
 ├─ code            (the instructions being run)
 ├─ heap            (memory allocated while running: objects, lists, dictionaries)
 ├─ stack(s)        (function calls and local variables)
 ├─ open files and network connections
 └─ an id (PID), user, limits, environment
```

The picture shows two boxes: `process` and `shared heap`. For now, the heap belongs to this single process and nobody else.

### Why isolation is useful

- **Safety:** a crash (a wild pointer, a segmentation fault) in one process does not corrupt another. A browser runs each tab as its own process for exactly this reason: one bad page can't take down the others
- **Security:** one user's program cannot read another's passwords from memory
- **Simplicity:** inside a process you needn't worry about someone else rewriting your variables behind your back (until you add threads, next step)

### What isolation costs

Processes are **hard to talk to**. To share anything, you must ask the operating system for help:

| Way to communicate | How it works | Cost |
|---|---|---|
| **Pipe / socket** | Write bytes in one end, read at the other | Data is copied through the kernel |
| **Shared memory** | The OS maps the same physical pages into both address spaces | Fast, but now you have a sharing problem again |
| **Files** | One writes, the other reads | Slow, needs coordination |
| **Message queues, signals** | OS-provided messaging | Limited sizes |

Starting a process is also relatively **expensive**: allocate an address space, load code, set up descriptors. Often milliseconds, and tens of megabytes of memory.

### A concrete example in Python

```python
import multiprocessing as mp

counter = 0

def bump():
    global counter
    counter += 1
    print("child sees", counter)

if __name__ == "__main__":
    p = mp.Process(target=bump)
    p.start(); p.join()
    print("parent sees", counter)
```

Output: `child sees 1` then `parent sees 0`. The child **changed its own copy** of `counter`; the parent's is untouched. That's isolation at work, and why using several processes to run Python code in parallel needs explicit sharing (`mp.Value`, `mp.Queue`) or message passing.

### Process vs program

A **program** is a file on disk (instructions). A **process** is a running instance. Start the same program twice and you get two processes with two separate address spaces, like two copies of the same board game being played in two rooms.

### Real-world picture

A web server with 8 worker **processes** (a common Gunicorn setup): each worker has its own memory. A cache stored in a Python dictionary inside worker 1 is invisible to worker 2. That is both the safety (no data races between workers) and the limitation (no shared in-memory cache without something like Redis).

### Reading the diagram

Two boxes: `process` and `shared heap`. **At this stage there is just one owner of the heap.** Say which two words in this step explain why a bug in another process cannot overwrite your variables.

### What an interviewer will push on

*"What is a process?"* "A running program with its own virtual address space, so its memory is private. Another process can't read or write it without the operating system setting up some form of sharing, such as a pipe, a socket or shared memory."

*"Why do browsers use a process per tab?"* "Isolation: a crash or compromise in one page doesn't corrupt or read the memory of others, which gives both stability and security."

> **New words**
> - **Process:** a running program with its own memory.
> - **Address space:** the private map of memory addresses a process sees.
> - **Virtual address:** an address translated by the OS to real memory.
> - **Heap:** memory allocated while the program runs.
> - **Stack:** memory holding function calls and local variables.
> - **IPC (inter-process communication):** ways for processes to exchange data.

### Check yourself

**1. Why doesn't the parent see the child's change to `counter`?**
The child has its own copy of the address space, so it changed only its own variable.

**2. Name two costs of using processes.**
They are slow to start and heavy on memory, and sharing data needs explicit OS mechanisms.

## 2
### Threads: sharing by default

Back to the flat. Now imagine **one flat with several people living in it**: they share the kitchen, the fridge and the living room, but each has their own bedroom and their own to-do list. If one person finishes the milk, everyone is affected. Communication is trivial (shout across the room), and so is trouble (two people reach for the last roti).

A **thread** is a path of execution **inside** a process. A process starts with one thread; it may create more. The caption: *"Threads have their own stacks and share the heap. That makes communication free and mistakes easy."*

### What is private and what is shared

| | Per thread (private) | Shared by all threads of the process |
|---|---|---|
| **Stack** | Yes: local variables, function-call chain | |
| **Registers, program counter** | Yes: where this thread is in the code | |
| **Heap** (objects, lists, dicts) | | **Yes** |
| **Global and class variables** | | **Yes** |
| **Open files and sockets** | | **Yes** |
| **Code** | | Yes (read-only) |

In the picture: `thread 1(own stack)`, `thread 2(own stack)`, `thread 3(own stack)`, each with an arrow to `shared heap` (`t1>heap`, `t2>heap`, `t3>heap`).

### What "shared" looks like in code

```python
import threading

scores = []                      # lives on the heap, shared

def add(n):
    local = n * 2                # on this thread's stack: private
    scores.append(local)         # on the heap: visible to every thread

threads = [threading.Thread(target=add, args=(i,)) for i in range(3)]
for t in threads: t.start()
for t in threads: t.join()
print(scores)                    # [0, 2, 4] in some order
```

`local` is private to each thread; `scores` is the same list for all of them. No pipe, no copying: one thread appends, and the others can see it immediately. **That's why threads are popular**: handing a big structure from one thread to another costs nothing, because nothing moves; you just share a reference.

### The flip side

Sharing is free; **safe** sharing is not. If thread 1 is in the middle of reorganising a data structure (say splitting a list into two) when thread 2 reads it, thread 2 may see a half-finished state. Most of this track is about preventing that. A rule of thumb to carry through:

> **Shared and mutable is the dangerous combination.** If data is private to one thread, or never changes, you have no problem. If it's shared *and* can change, you need a plan.

### Threads versus processes at a glance

| | Process | Thread |
|---|---|---|
| Memory | Own address space | Shares the process's heap |
| Start-up cost | High | Lower |
| Communication | Via OS (pipes, sockets) | Direct, through shared memory |
| A crash | Contained | Can crash the whole process |
| Typical use | Isolation, parallel Python, many users | Concurrency inside one program |

A crash is worth noting: if one thread dereferences a bad pointer (in languages like C), the **entire process** goes down, all its threads with it. In managed languages an unhandled exception usually kills just that thread, but corrupted shared data may poison the others.

### A mini story: the shared shopping list

Three flatmates keep a shopping list on the fridge (the heap). Each has their own errand plan in their head (the stack). Ravi reads "milk, eggs" and goes to add "bread" at the end. Meanwhile Sneha reads the same list and adds "rice" at the end. If both write to line 3, one entry **overwrites** the other, and a flatmate arrives home without bread. Nobody did anything wrong in isolation; the problem is *two writers sharing one list with no coordination*. That is a **race condition**, the subject of the next lesson.

### What a thread's stack holds

When thread 1 calls `main → handle_request → parse → validate`, each function's local variables and return address sit on **thread 1's stack**. Thread 2, handling another request, has its own separate chain. That is why local variables are generally safe from races: they're only reachable from their own thread. **Danger enters when a local variable's *value* is a reference to a shared object**, or when you capture a variable in a closure that another thread runs.

### Reading the diagram

Five boxes: `process`, `shared heap` and three `thread (own stack)` boxes, each with an arrow to the heap. **All three arrows end at the same box; that single box is where races can happen.** Say which things from your own Python code would live on a thread's stack, and which on the heap.

### What an interviewer will push on

*"How do threads differ from processes?"* "Threads of one process share its heap and globals but each has its own stack and registers. So communication is just reading shared memory, which is cheap but needs synchronisation, whereas processes are isolated and communicate through the OS."

*"Why are local variables usually thread-safe?"* "They live on the calling thread's own stack and aren't reachable by others, unless a reference to a shared object is stored in them."

> **New words**
> - **Thread:** a path of execution inside a process.
> - **Stack:** per-thread memory for function calls and locals.
> - **Shared mutable state:** data that several threads can change.
> - **Reference:** a pointer to an object; copying it doesn't copy the object.
> - **Closure:** a function carrying variables from where it was defined.

### Check yourself

**1. Which memory is private to a thread, and which is shared?**
The stack (locals) is private; the heap and globals are shared.

**2. What is the dangerous combination?**
Data that is both shared between threads and mutable.

## 3
### Cores: concurrent is not parallel

Many people use "concurrent" and "parallel" as synonyms. They aren't. The caption: *"Three threads on one core take turns; on several cores they truly run together. Correct code must survive both."*

### Two ideas

- **Concurrency** is about **structure**: several tasks are *in progress* during the same period. They may be interleaved on one worker
- **Parallelism** is about **execution**: several tasks are *literally running at the same instant* on different hardware

A chai-stall owner serving three customers by switching between them (pour for one, take money from another, hand a cup to the third) is **concurrent**. Three owners serving one customer each at the same moment is **parallel**.

### What the CPU does

A **core** can run one thread's instructions at a time. The operating system's **scheduler** decides which threads get to run:

```
One core, three threads (time → )
core 1:  [T1][T2][T3][T1][T2][T3][T1] ...        each runs for a short slice (milliseconds)
```

The OS **pre-empts** a running thread when its slice ends, saves its state (**context switch**), and loads another's. To a human it looks simultaneous; in reality it's rapid turn-taking.

```
Two cores, three threads
core 1:  [T1][T1][T1][T2][T1] ...
core 2:  [T3][T3][T2][T3][T3] ...      T1 and T3 truly run at the same time
```

The picture: `core 1`, `core 2`, with `t1>cpu1` and `t3>cpu2`: thread 1 on core 1, thread 3 on core 2, while thread 2 waits its turn.

### Why correct code must survive both

Here's the subtle bit. Your code does not control **when** a thread gets pre-empted. The OS may switch between *any* two machine instructions. So a bug that needs "thread 2 runs right now, between these two lines" can occur:

- On **one core**, when the scheduler happens to switch at the wrong moment
- On **many cores**, when thread 2 is simply running at the same instant on another core

A test machine with a single core (a small cloud instance) may rarely show the bug; production with 32 cores shows it daily. Or the reverse. The rule: **write code that is correct for every possible interleaving**, not just the ones you tried.

### A trace of the same code, three ways

```python
x = shared.value        # (1) read
shared.value = x + 1    # (2) write
```

Two threads A and B each run both lines.

```
Schedule 1 (A finishes first):  A1 A2 B1 B2   →  value goes 7 → 8 → 9   ✓
Schedule 2 (interleaved):       A1 B1 A2 B2   →  both read 7, both write 8   ✗ (one lost)
Schedule 3 (parallel):          A1‖B1  A2‖B2  →  same as schedule 2   ✗
```

Schedule 2 happens on a single core when the scheduler switches after A1; Schedule 3 happens on two cores with no help from the scheduler. **Same bug, different cause.**

### How many orders are there?

If thread A has `m` instructions and B has `n`, the number of possible interleavings is `C(m+n, m)`. For two threads with just 10 instructions each: `C(20, 10) = 184,756` different schedules. You cannot test them all, so you must **reason** about correctness with locks and the memory model, not hope.

### I/O-bound versus CPU-bound

| Workload | Threads help? | Why |
|---|---|---|
| **I/O-bound** (waiting for network, disk, database) | Yes, even on one core | While one thread waits, another runs |
| **CPU-bound** (computing) | Only with several cores (and, in CPython, only with processes; see GIL) | Extra threads on one core just take turns |

Most web services spend time waiting, so threads or async code give large wins even on one core.

### Counting cores and choosing sizes

`os.cpu_count()` tells you the number of logical cores. A common starting rule for **CPU-bound** thread/process pools: about one worker per core. For **I/O-bound** pools: many more (tens or hundreds), because most workers are asleep waiting. Choose by measurement.

### Time slices and fairness

A thread isn't guaranteed any particular share of time. Priorities, system load and other processes affect the schedule. Never assume "my thread will finish this block before another starts" or that thread start order equals execution order. `t1.start(); t2.start()` doesn't mean t1's first line runs first.

### Reading the diagram

New boxes `core 1` and `core 2`, with arrows `t1>cpu1` and `t3>cpu2`; thread 2 has no core arrow. **Only two threads can be running at this instant; the third waits.** Say what would change if there were only `core 1`.

### What an interviewer will push on

*"Concurrency versus parallelism?"* "Concurrency is structuring a program as tasks that overlap in time, which may be interleaved on one core. Parallelism is tasks actually executing at the same instant on several cores. Concurrent code must be correct under any interleaving, whether or not it's truly parallel."

*"Why might a race only show up in production?"* "Production often has more cores and heavier load, producing interleavings the test machine rarely hits. A race is timing-dependent, so passing tests isn't proof."

> **New words**
> - **Concurrency:** several tasks in progress during the same period.
> - **Parallelism:** several tasks running at the same instant.
> - **Core:** one processing unit able to run one thread at a time.
> - **Scheduler:** the OS component that decides which thread runs.
> - **Pre-emption:** the OS pausing a running thread to run another.
> - **Context switch:** saving one thread's state and loading another's.
> - **Interleaving:** one possible ordering of steps from different threads.

### Check yourself

**1. Can concurrency exist on a single core?**
Yes: threads take turns, so tasks overlap in time without running simultaneously.

**2. Why can't you test all interleavings?**
There are combinatorially many (184,756 for two 10-step threads), so you must design for correctness under any order.

## 4
### Cost: heavy and light

How many threads can a program have? The caption: *"An OS thread reserves a large stack and switches through the kernel. Goroutines and virtual threads are multiplexed onto few threads."* And the callout: *"Ten thousand blocked OS threads strain a server; ten thousand goroutines are routine."* The difference is in what each costs.

### The price of an OS thread

An **OS thread** (also called a kernel or platform thread) is created and scheduled by the operating system:

| Cost | Typical size |
|---|---|
| **Stack memory reserved** | 1 MB on Linux for Java threads (8 MB default for the main thread; configurable) |
| **Kernel bookkeeping** | A few KB for the thread structure |
| **Context switch** | Roughly 1–10 microseconds including cache effects |
| **Creation time** | Tens of microseconds |

Most of the stack is *reserved address space*, not actually used memory (the OS commits pages as they're touched), but there are real limits: with 10,000 threads × 1 MB reserved, that's **10 GB of address space** and 10,000 entries for the scheduler to juggle. Context switching among thousands of runnable threads wastes CPU, and the number of threads allowed per process or user is limited.

### The classic problem: one thread per connection

A simple server design: for each incoming connection, start a thread that reads the request, queries the database, and replies. Most of that thread's life is **blocked, waiting**: for the network, for the database. With 10,000 simultaneous slow clients you'd have 10,000 threads that mostly sleep. They use memory, make the scheduler's work harder, and strain the server. This is called the **C10K problem** (handling ten thousand concurrent connections), and it shaped modern server design.

### Lighter alternatives

Three ideas share a theme: **many cheap tasks multiplexed onto a few OS threads.**

| Technology | What it is | Typical cost per task |
|---|---|---|
| **Goroutine (Go)** | A function run by the Go runtime's own scheduler | Starts with ~2 KB of stack that grows as needed |
| **Virtual thread (Java 21+)** | A thread managed by the JVM, mounted on a small pool of "carrier" OS threads | Few hundred bytes to KB; blocked ones are unmounted |
| **async task (Python `asyncio`, JavaScript, Rust)** | A coroutine that yields at `await` | A small object |
| **Erlang process** | A runtime-managed lightweight process | ~300 words of memory |

The trick: when a goroutine or virtual thread **blocks** (waiting for the network), the runtime parks it and runs *another* one on the same OS thread. So a handful of OS threads (about one per core) can serve **hundreds of thousands** of parked tasks.

```go
// Go: a million of these is fine
for i := 0; i < 100_000; i++ {
    go func(id int) {
        time.Sleep(time.Second)       // parks; costs no OS thread while sleeping
    }(i)
}
```

```java
// Java 21+: virtual threads
try (var ex = Executors.newVirtualThreadPerTaskExecutor()) {
    for (int i = 0; i < 100_000; i++) {
        ex.submit(() -> { Thread.sleep(Duration.ofSeconds(1)); return null; });
    }
}
```

The first runs happily; the equivalent with `new Thread(...)` ×100,000 would probably fail with out-of-memory errors or hit the OS limit.

### What the lighter ones do not fix

- **CPU-bound work** still needs cores; a million goroutines computing primes run no faster than the number of cores allows
- **Shared mutable state** is just as dangerous: lightweight tasks still share the heap, and the race conditions are the same
- **Blocking calls that hold an OS thread** (some native or system calls, `synchronized` blocks pinning a virtual thread in some Java versions) can starve the small carrier pool
- **Back-pressure** is still needed: a million tasks all hitting a database that handles 100 connections at once will overload it (use a semaphore; see the later lesson)

### Choosing a thread count (a worked example)

A service has 8 cores. Each request spends 10 ms computing and 90 ms waiting for the database.

```
CPU fraction per request = 10 / (10 + 90) = 10%
To keep the 8 cores busy: threads ≈ cores × (1 + wait/compute) = 8 × (1 + 90/10) = 8 × 10 = 80 threads
```

Eighty OS threads is perfectly fine. With 5 ms compute and 495 ms wait (a slow dependency), you'd need `8 × 100 = 800` threads, which starts to hurt: this is when async or virtual threads pay off. This rule of thumb (Little's law in disguise) is a good thing to say in an interview.

### A table to remember

| | OS thread | Goroutine / virtual thread / async task |
|---|---|---|
| Scheduled by | Operating system | Language runtime |
| Memory per task | ~1 MB reserved | KB or less |
| Blocking call | Holds an OS thread | Runtime parks the task |
| Count that's practical | Hundreds to a few thousand | Hundreds of thousands to millions |
| Preemption | By the OS at any instruction | Cooperative or runtime-managed |
| Parallel on many cores | Yes | Yes (Go, Java); one core per event loop (async) |

### Reading the diagram

The diagram is unchanged: `process`, `shared heap`, three threads and two cores. **Imagine ten thousand more thread boxes beneath it:** that's the picture the callout is warning about. Say what the runtime does with a goroutine that is waiting for the network.

### What an interviewer will push on

*"Why not a thread per connection?"* "OS threads each reserve a stack and are scheduled by the kernel, so thousands of mostly-waiting threads waste memory and scheduler time. Lightweight tasks such as goroutines or virtual threads are multiplexed onto a few OS threads and are parked while blocked, so tens of thousands are routine."

*"How many threads should a pool have?"* "For CPU-bound work about one per core. For mixed work, roughly cores times one plus the ratio of wait time to compute time, then I'd measure. A service with 8 cores and 10% CPU per request needs around 80 threads."

> **New words**
> - **OS (platform, kernel) thread:** a thread scheduled by the operating system.
> - **Goroutine:** Go's lightweight task.
> - **Virtual thread:** a JVM-managed lightweight thread.
> - **Multiplexing:** running many tasks on a few workers.
> - **C10K problem:** serving ten thousand concurrent connections.
> - **Carrier thread:** the OS thread a virtual thread runs on.
> - **Coroutine:** a function that can pause and resume.

### Check yourself

**1. Why is a goroutine cheaper than an OS thread?**
It starts with a tiny growable stack and is scheduled by the runtime, which parks it when it blocks.

**2. 8 cores, 5 ms compute and 95 ms wait per request: roughly how many threads keep the cores busy?**
`8 × (1 + 95/5) = 8 × 20 = 160`.

## 5
### GIL: one bytecode at a time

Python has a famous feature, or limitation: the **Global Interpreter Lock**, the **GIL**. The caption: *"Standard CPython runs one thread's Python code at any moment. It releases the lock while waiting, and it can switch between your read and your write."* Understanding it prevents two opposite misconceptions: "Python threads are useless" and "the GIL makes my code thread-safe".

### What it is

CPython (the standard Python implementation) has one lock that protects the interpreter's internals, such as reference counts for memory management. **A thread must hold the GIL to run Python bytecode.** So even with 8 cores and 8 threads, only **one** thread executes Python code at any instant. The picture shows that: three threads, but only `core 1`.

```
Thread 1: [run][........waiting for GIL........][run]
Thread 2: [....][run][...........][run]
Thread 3: [.......][run]...
```

### Consequences

| Workload | With threads in CPython |
|---|---|
| **CPU-bound Python code** (loops, maths) | **No speed-up**, often slightly slower due to switching |
| **I/O-bound** (network, disk, `sleep`) | **Works well**: the GIL is *released* while waiting, so others run |
| **C extensions** (NumPy, hashing, compression) | Often release the GIL during heavy work, so they do run in parallel |

```python
import threading, time

def count(n):
    while n: n -= 1

t0 = time.time()
count(50_000_000); count(50_000_000)
print("sequential:", time.time() - t0)

t0 = time.time()
a = threading.Thread(target=count, args=(50_000_000,))
b = threading.Thread(target=count, args=(50_000_000,))
a.start(); b.start(); a.join(); b.join()
print("two threads:", time.time() - t0)         # about the same, or worse
```

For CPU-bound parallelism in CPython, use **processes** (`multiprocessing`, `concurrent.futures.ProcessPoolExecutor`), each with its own interpreter and GIL, or native extensions. (Recent Python versions have an optional free-threaded build without the GIL, and sub-interpreters, but the standard build still has the lock; say "as of the standard build".)

### The misconception: "the GIL makes my code safe"

The callout: *"The GIL protects the interpreter, not your invariants."* The GIL guarantees that the **interpreter's own data structures** don't get corrupted. It does **not** guarantee that your *sequence of operations* is atomic. The interpreter can switch threads **between bytecode instructions**, by default every 5 milliseconds or when a thread blocks.

Consider `counter += 1`. Look at its bytecode:

```python
import dis
def bump(): global counter; counter += 1
dis.dis(bump)
#   LOAD_GLOBAL  counter
#   LOAD_CONST   1
#   BINARY_OP    +=
#   STORE_GLOBAL counter
```

Four steps. The interpreter can switch threads after `LOAD_GLOBAL` and before `STORE_GLOBAL`. Then:

```
Thread A: LOAD counter (7)
   --- switch ---
Thread B: LOAD counter (7), +1, STORE counter (8)
   --- switch ---
Thread A: +1 → 8, STORE counter (8)       # B's increment is lost
```

You can demonstrate this: run two threads each doing `counter += 1` a million times; the final value is typically **less than 2,000,000** on a loaded system (and in some versions it happens to come out right, which is the dangerous part: it varies by version and timing).

### What is atomic under the GIL?

A single bytecode operation implemented in C, such as `list.append(x)`, `dict[key] = value` or `queue.put()`, is effectively atomic: the GIL can't be released in the middle. But:

| Statement | Atomic? |
|---|---|
| `lst.append(x)` | Yes (one C call) |
| `d[k] = v` | Yes |
| `x = d[k]` | Yes |
| `counter += 1` | **No** (load, add, store) |
| `if k not in d: d[k] = make()` | **No** (check-then-act) |
| `d[k] = d.get(k, 0) + 1` | **No** |
| `lst.sort()` while another thread appends | Individual operations safe, combination not |

Relying on "this happens to be atomic" is fragile: it's an implementation detail that can change between versions (and in free-threaded builds, the rules change). Use locks or queues for anything that matters.

### The GIL and waiting

When a thread blocks (a network read, `time.sleep`, waiting on a lock), it **releases the GIL**, so other threads run. That is why a Python web scraper with 50 threads, each waiting for a response, finishes in roughly the time of the slowest request, not 50 times a single one. **Threads still deliver concurrency for I/O**; they just don't deliver CPU parallelism.

### The switch interval

```python
import sys
sys.getswitchinterval()       # 0.005 seconds by default
```

Every 5 ms, a thread waiting for the GIL asks the running one to give it up. It's a fairness mechanism, which also means a race can occur between *any* two bytecodes, at any time.

### Other languages

Java, Go, C#, Rust, C++ have **no GIL**: threads run in parallel on many cores, and the memory model (next steps) matters even more. Python's GIL is a CPython choice, not a feature of the language; Jython and IronPython don't have it, and PyPy has its own.

### Reading the diagram

Three threads but only `core 1`, joined by `t1>cpu1`. **In CPython only one thread runs Python bytecode at a time, however many cores exist.** Say which of the two (the GIL or a lock you create) stops two threads from losing an increment of `counter`.

### What an interviewer will push on

*"Does the GIL make Python threads thread-safe?"* "No. It keeps the interpreter's internals consistent, but it can switch threads between bytecodes, so compound operations like `counter += 1` or check-then-act sequences still race. I'd use a lock or a thread-safe queue."

*"When do Python threads help?"* "For I/O-bound work, since the GIL is released while waiting, and for C extensions that release it. For CPU-bound work I'd use processes or native code."

> **New words**
> - **GIL (Global Interpreter Lock):** CPython's lock allowing one thread to run Python bytecode at a time.
> - **Bytecode:** the low-level instructions Python executes.
> - **CPU-bound / I/O-bound:** limited by computation / by waiting.
> - **Switch interval:** how often CPython considers changing threads.
> - **Free-threaded build:** an optional CPython without the GIL.
> - **C extension:** a library written in C for use in Python.

### Check yourself

**1. Why does `counter += 1` race despite the GIL?**
It compiles to several bytecodes (load, add, store) and the interpreter can switch threads between them.

**2. For CPU-bound Python, what replaces threads?**
Processes (each has its own GIL) or native extensions.

## 6
### Visibility: writes can linger

Even if you have only a single read and a single write, with no obvious interleaving, there's a deeper trap. The caption: *"Compilers and processors reorder and cache. Another thread may see a stale value, or two writes in the wrong order."* This is the problem of **visibility**: *when does a change made by one thread become visible to another?* You'd expect "immediately". The truth is "not necessarily".

### Why not immediate: the memory hierarchy

Memory isn't one flat blackboard. Each core has its own **cache** (and often **registers** and **store buffers**) between itself and main memory:

```
core 1: registers → L1 cache ─┐
core 2: registers → L1 cache ─┼→ shared L3 cache → main memory (the heap)
```

When thread T3 on core 2 writes `ready = True`, the value may sit in core 2's **store buffer** or cache for a while before it reaches a place where core 1 can see it. Meanwhile T1 on core 1 keeps reading its own cached `ready = False`. The picture shows `core cache` with arrows `t3>cache` and `cache>heap`: **a write goes through the cache before reaching the heap.** Hardware has protocols to keep caches coherent, but they don't promise *when* or in what *order* other cores see each change unless you ask.

### Reordering: compilers and CPUs

Independently, **compilers** and **processors** are allowed to **reorder** operations that don't depend on each other *as seen by a single thread*, to go faster:

```python
# Thread 1                      # Thread 2
data = 42                       while not ready:
ready = True                        pass
                                print(data)        # expected: 42
```

Thread 1 writes `data` then `ready`. You'd expect Thread 2, after seeing `ready` is True, to see `data == 42`. But the compiler or CPU may **reorder the two writes** (they look independent to Thread 1), or Thread 2's core may see the new `ready` before the new `data` arrives. Thread 2 can print `0`, or an older value. In C, C++, Java and Go this is a real hazard; CPython's GIL happens to impose enough ordering in most cases, but you shouldn't rely on it.

### The stale-read loop

```java
// Java: a thread waits for a flag
boolean running = true;            // not volatile
void worker() { while (running) { doWork(); } }      // thread A
void stop()   { running = false; }                   // thread B
```

The compiler may notice that `worker` never changes `running` inside the loop and **hoist the read out of the loop** ("read once, keep in a register"), turning it into `while (true)`. Thread A **never sees the stop**. The program hangs forever, though the code "obviously" works. This is a real, classic bug.

### x86 versus ARM

Different processors give different guarantees:

| Processor family | Memory ordering | Effect |
|---|---|---|
| **x86 / x86-64** (most laptops and servers) | Fairly strong (total store ordering): writes appear in order, though a later read can pass an earlier write | Many bugs stay hidden |
| **ARM** (phones, Apple Silicon, AWS Graviton) | **Weak**: many reorderings allowed | The same code can fail on ARM that "always worked" on x86 |

This is why the callout in the next step says *"works on my machine" is not evidence.* A program that passes on an Intel laptop may fail on an ARM server.

### The "two writes in the wrong order" example

```python
class Config:
    def __init__(self):
        self.value = compute()      # (1) write the field
shared = None
def publish():  global shared; shared = Config()      # (2) publish the reference
def reader():   if shared: use(shared.value)          # may see shared set but value not yet written
```

If the writes in `__init__` and the publication of `shared` are reordered or become visible out of order, the reader might get a **partially built object**. This is the famous bug in "double-checked locking" without proper memory ordering.

### The takeaway

Without synchronisation, you have **no guarantee** about:

1. **Whether** another thread ever sees your write (it may be stuck in a cache or a register)
2. **When** it sees it
3. **In what order** it sees several writes

Races on *compound operations* (previous steps) are about interleaving. This problem is about **visibility and ordering of even simple reads and writes**. The fix is not to "sprinkle sleeps" but to use a **synchronisation mechanism** that creates a defined ordering (the next step).

### What is guaranteed, in practice

- **Within one thread**, you always see your own writes in program order (as-if sequential semantics). Reordering is invisible *to that thread*
- **Across threads**, only synchronisation actions give guarantees

### Reading the diagram

New boxes: `core cache` with arrows from thread 3 (`t3>cache`) and then to the heap (`cache>heap`). **A write by thread 3 reaches the heap only via the cache, so thread 1 may still read the old value.** Say which two things, besides caches, are allowed to reorder your operations.

### What an interviewer will push on

*"What is the visibility problem?"* "A write by one thread isn't guaranteed to be seen by another promptly, or in the same order, because of CPU caches, store buffers, and reordering by the compiler and processor. Without synchronisation there's no guarantee about whether, when, or in which order other threads see changes."

*"How can a `while (!stopped)` loop never terminate?"* "The compiler may read the flag once and keep it in a register, since the thread never writes it. Marking it volatile, or using an atomic or a synchronisation primitive, forces fresh reads."

> **New words**
> - **Visibility:** whether and when one thread sees another's write.
> - **Cache coherence:** hardware keeping cores' caches consistent.
> - **Store buffer:** a queue of pending writes inside a core.
> - **Reordering:** executing or exposing operations in a different order than written.
> - **Hoisting:** moving a read out of a loop.
> - **Memory model:** the rules defining what threads may observe.

### Check yourself

**1. Name two reasons another thread might see a stale value.**
The write is still in a cache or store buffer, or the compiler/CPU reordered or hoisted operations.

**2. Why can ARM expose bugs x86 hides?**
ARM allows more reordering, so code relying on x86's stronger ordering breaks.

## 7
### Ordering: synchronisation creates a guarantee

If unsynchronised access gives no guarantees, what *does* give them? The caption: *"Unlocking and then locking, channel send and receive, or a volatile access establishes 'happens before'. Use one of them."* The core idea is the **happens-before relationship**.

### Happens-before

Say action A **happens before** action B if: *everything A did (all its writes) is guaranteed to be visible to B, and A is ordered earlier.* Without a happens-before edge between two actions on different threads, the memory model lets either order, or stale views, occur.

The language specifications (the Java Memory Model, the C++ memory model, the Go memory model) each list the operations that **create** such edges. They are remarkably similar:

| Synchronisation action | Edge it creates |
|---|---|
| **Unlock then lock** the same mutex | Everything done before `unlock` is visible to the thread that next `lock`s it |
| **Send then receive** on a channel / queue | Everything before the send is visible after the receive |
| **Volatile / atomic write then read** of the same variable | Writes before the volatile write are visible after the read |
| **Thread start**: `t.start()` | Everything before `start` is visible inside the new thread |
| **Thread join**: `t.join()` | Everything the thread did is visible after `join` returns |
| **Future completion**: `future.result()` | Work done by the task is visible to the waiter |

### The earlier example, fixed

```python
# Thread 1                         # Thread 2
with lock:                         with lock:
    data = 42                          ok = ready
    ready = True                   if ok: print(data)      # guaranteed 42
```

Thread 1's `unlock` (leaving the `with`) *happens-before* Thread 2's later `lock`. So if Thread 2 sees `ready = True`, it must also see `data = 42`, because both writes occurred before Thread 1's unlock.

Or, in Java:

```java
volatile boolean ready;      // volatile write/read gives happens-before
int data;
// T1: data = 42; ready = true;
// T2: while (!ready) {}; print(data);    // guaranteed to print 42
```

`data = 42` is *before* the volatile write to `ready`; T2's read of `ready == true` is a volatile read, so everything before that write is visible. The write to `data` need not itself be volatile; it **rides on** the edge.

In Go, the same guarantee comes from channels:

```go
go func() { data = 42; done <- true }()   // send
<-done                                    // receive: data is visible
fmt.Println(data)                         // 42
```

### Why the guarantee is a "contract" and not a hint

Memory models are **contracts** with the compiler and CPU: *if you synchronise properly, we promise this behaviour; if you don't, anything may happen.* "Anything" includes stale values, torn reads, values you never wrote (in some languages), and, in C and C++, undefined behaviour that can break the entire program, not just that variable.

### The callout: "it works on my machine"

*"'It works on my machine' is not evidence: memory models differ between processor families."* A racy program that runs perfectly on an x86 laptop 10,000 times can fail on ARM, on a different compiler version, under more load, or after a JIT recompiles a hot loop. Absence of failure is not proof of correctness. The only evidence is **reasoning from the memory model**: showing a happens-before edge between every write and every read of shared data. Practical tools:

- **Thread sanitizers:** ThreadSanitizer (`-fsanitize=thread` in C/C++, `go test -race`, Java's race detectors) detect unsynchronised accesses at run time
- **Stress tests on varied hardware**, including ARM
- **Code review** with the question "what orders these two accesses?"
- **Prefer higher-level tools:** queues, executors, futures, which bundle the edges for you

### A procedure for thinking about shared data

1. **List** every variable that two or more threads touch, where at least one writes
2. For each, **name the mechanism** that orders the accesses: lock X, channel Y, volatile, thread start/join
3. If you can't name one, you have a bug (maybe a latent one)
4. Prefer **not sharing at all** (next lessons: ownership transfer and immutability)

### Immutability and safe publication

An **immutable object** (fields set once in the constructor and never changed) can be shared freely, **provided it's published safely**: handed to other threads through a synchronised channel, a volatile field, or a lock-protected variable. In Java, `final` fields get a special guarantee: after the constructor finishes, other threads see their values even when the reference was published unsafely, which is another reason to prefer `final` and immutable classes. In Python, frozen dataclasses and tuples serve the same design purpose, though the GIL hides most publication problems.

### Atomics and ordering levels

Atomic variables (C++ `std::atomic`, Java `AtomicInteger`, Go `sync/atomic`, Rust `Atomic*`) offer **ordering levels**: sequentially consistent (the default, simplest: all threads agree on one order), and weaker ones (acquire/release, relaxed) for experts squeezing performance. In an interview or in application code, **use the default** and say so: "I'd use sequentially consistent atomics unless a profile showed otherwise."

### A summary table for the whole lesson

| Concept | One-line answer |
|---|---|
| Process | Isolated memory; talks via the OS |
| Thread | Own stack; shares the heap; sharing is free and risky |
| Concurrent vs parallel | Overlapping in time vs running at the same instant |
| OS thread cost | ~1 MB stack, kernel switches; goroutines and virtual threads are cheap |
| GIL | One Python bytecode thread at a time; protects the interpreter, not your logic |
| Visibility | Writes may linger in caches or be reordered |
| Happens-before | Locks, channels, volatiles, start/join create guarantees |

### The whole answer, in one minute

> "A process has its own address space; threads inside it have their own stacks but share the heap, so communication is free and mistakes are easy. Concurrency means overlapping tasks, parallelism means running at the same instant, and correct code must survive any interleaving on any number of cores. OS threads are heavy, about a megabyte of stack and kernel scheduling, so servers use goroutines, virtual threads or async tasks multiplexed onto a few OS threads. In CPython the GIL lets one thread run bytecode at a time, which helps I/O-bound work but doesn't make compound operations like `counter += 1` safe. Beyond interleaving, caches and reordering mean another thread may not see a write, or may see writes out of order. Only synchronisation, an unlock followed by a lock, a channel send then receive, a volatile or atomic access, thread start and join, creates a happens-before guarantee, so I name that mechanism for every shared variable, and I don't treat 'works on my machine' as evidence."

### Reading the diagram

The final picture combines everything: the process, the shared heap, three threads with their own stacks, two cores and the `core cache` in between. **A happens-before edge is an invisible line from one thread's write to another's read; without one, the cache and the reordering in the picture can hide the write.** Pick a pair of the three threads and say which synchronisation action you'd place between them.

### What an interviewer will push on

*"What is happens-before?"* "A guarantee that if action A happens before B, then A's writes are visible to B and ordered before it. Memory models create it through synchronisation actions: unlocking then locking the same mutex, sending then receiving on a channel, volatile or atomic write then read, thread start, and join."

*"My code works in all my tests. Is it correct?"* "Not necessarily: races depend on timing, hardware and compiler. I'd show a happens-before edge for each shared access, run a race detector such as `go test -race` or ThreadSanitizer, and test on different architectures, including ARM."

*"How do you safely share an object?"* "Make it immutable and publish it through a synchronised mechanism, such as a queue, a volatile reference or a lock, so other threads see it fully constructed."

> **New words**
> - **Happens-before:** a guarantee that one action's effects are visible to a later one.
> - **Memory model:** the contract defining what threads can observe.
> - **Volatile:** a variable whose reads and writes are synchronised.
> - **Safe publication:** sharing an object so others see it fully built.
> - **Data race:** unsynchronised access where at least one is a write.
> - **ThreadSanitizer:** a tool that detects data races.
> - **Undefined behaviour:** code the language doesn't define, so anything may happen.

### Check yourself

**1. Name three actions that create a happens-before edge.**
Unlock then lock of a mutex, send then receive on a channel, a volatile or atomic write then read (also start and join).

**2. Why isn't "it passed 10,000 runs" evidence of correctness?**
Races depend on timing and hardware, so a different machine, load or compiler can expose them; only reasoning from the memory model proves safety.

**3. What makes an immutable object safe to share?**
Its state never changes, so once it is published through a synchronised mechanism every thread sees the same complete values.
