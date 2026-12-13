## Three units of execution

A **process** has its own address space, file descriptors and at least one thread. Isolation is its strength: a crash or memory corruption stays inside. Communication costs something: pipes, sockets or explicitly shared memory, and usually serialisation.

A **thread** runs inside a process and shares its heap. It has its own stack and registers. The operating system schedules it and may preempt it between any two instructions.

A **lightweight task** (goroutine, Java virtual thread, asyncio task) is scheduled by a language runtime onto a small number of OS threads. It starts with a tiny stack and switches without entering the kernel.

| | Memory | Switch cost | Practical count |
|---|---|---|---|
| Process | isolated | highest | hundreds |
| OS thread | shared | moderate | thousands |
| Goroutine or virtual thread | shared | low | hundreds of thousands |

The numbers are orders of magnitude, not guarantees.

## Concurrency and parallelism

Concurrency means a program is organised as several independent activities. Parallelism means some of them execute at the same instant. A single core can be concurrent without being parallel. Amdahl's law bounds what parallelism can give: if a tenth of the work must be serial, no number of cores makes it more than ten times faster.

## The three languages

**Python.** Standard CPython has a global interpreter lock. Threads overlap nicely for I/O, because the lock is released while waiting, and barely at all for pure-Python computation. Use `multiprocessing` or a process pool for CPU work. Recent CPython versions offer an optional free-threaded build without the lock; code that relied on the lock by accident is exactly the code that breaks there.

**Go.** `go f()` starts a goroutine. The scheduler multiplexes goroutines over threads, up to `GOMAXPROCS` running Go code at once. A blocking system call does not stall other goroutines.

**Java.** Platform threads map to OS threads. Since Java 21, virtual threads make thread-per-request practical for blocking I/O. They do not make computation faster, and pooling them is unnecessary.

## The memory model

The surprising part of concurrency is not interleaving but visibility. Without synchronisation, a thread may keep a value in a register, the compiler may move a read out of a loop, and the processor may make writes visible in a different order than the program issued them. A loop such as `while not done: pass` can spin for ever even after another thread sets `done`.

Each memory model defines a **happens-before** relation. If action A happens before action B, then B sees A's effects. It is created by releasing and later acquiring the same lock, sending and receiving on a channel, writing and later reading a volatile or atomic, starting a thread, and joining it. Without such a chain between a write and a read in different threads, with at least one write, you have a data race, and the program's behaviour is not what the source suggests.

## What to say in an interview

State which unit you are using and why. Name the shared mutable state. Say what synchronises it. If asked how many threads, reason from the work: CPU-bound work is limited by cores, waiting is limited by memory and by whatever you are waiting on.
