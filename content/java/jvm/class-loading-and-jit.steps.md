## 1
### Load: on first use

Think of a **restaurant kitchen with a huge recipe library in the basement**. The chef doesn't carry every recipe upstairs at opening time; when an order for "masala dosa" arrives for the first time, someone fetches that recipe card, checks it's complete and legible, and only then does the cook start. Java behaves the same way: your program is thousands of **classes** stored as files, and the JVM brings each one into memory **only when it is first needed**.

The caption: *"The class loader finds bytes and the verifier checks them."* The picture shows one box: `class file (on classpath)`.

### What a class file is

`javac` doesn't produce machine code. It turns each `.java` file into one or more **`.class` files** containing **bytecode**: compact instructions for a *virtual* machine (the JVM), plus a table of constants, field and method descriptions and metadata.

```
Hello.java  --javac-->  Hello.class  (bytecode)  --JVM-->  runs on x86, ARM, anything with a JVM
```

That's the "write once, run anywhere" promise. The cost is that bytecode must be translated for the real CPU at run time, which is what the JIT (steps 2 and 3) does.

You can look at it: `javap -c Hello` prints the bytecode, e.g. `iload_1; iload_2; iadd; ireturn` for `a + b`.

### The lifecycle of a class

```
Loading → Linking (Verification → Preparation → Resolution) → Initialisation → Use → Unloading
```

| Phase | What happens |
|---|---|
| **Loading** | A **class loader** finds the bytes (a file on the classpath, inside a jar, over the network, generated at run time) and creates a `Class` object |
| **Verification** | The **bytecode verifier** checks the class is well-formed and *safe*: valid instructions, correct stack discipline, no illegal jumps, types used consistently, final classes not extended, access rules respected |
| **Preparation** | Memory for **static fields** is allocated and set to default values (`0`, `null`, `false`) |
| **Resolution** | Symbolic references (names like `java/util/List.add`) are replaced by direct references, often lazily on first use |
| **Initialisation** | **Static initialisers** and static field assignments run, exactly once, in a thread-safe way (the class init lock) |

Verification is a big part of Java's security and stability story: untrusted or corrupt bytecode can't forge pointers, overflow the operand stack or call private methods, which is how applets once ran safely in browsers, and why a bad class file produces a `VerifyError` instead of a crashed machine.

### When does a class load?

**Lazily**, on first *active use*: creating an instance (`new`), calling a static method, reading or writing a non-constant static field, reflection (`Class.forName`), or initialising a subclass. Merely mentioning a type in a variable declaration doesn't load it.

```java
class Report {
    static { System.out.println("Report initialised"); }
}
Report r;                     // nothing printed: no use yet
r = new Report();             // "Report initialised" printed now, once
```

This saves start-up time and memory (a large application may ship 20,000 classes but touch 5,000 in a given run), but means a missing class or a failing static initialiser can surface **late**, in the middle of a request:

| Error | Meaning |
|---|---|
| `ClassNotFoundException` | Asked for a class by name (`Class.forName`, a framework config) and no loader could find it |
| `NoClassDefFoundError` | The class existed at compile time but is missing (or failed to initialise) at run time |
| `ExceptionInInitializerError` | A static initialiser threw; later uses throw `NoClassDefFoundError` ("Could not initialize class X") |
| `UnsupportedClassVersionError` | Class compiled for a newer Java than the running JVM (e.g. Java 21 bytecode on a Java 17 JVM) |
| `VerifyError` / `ClassFormatError` | Corrupt or mismatched bytecode |
| `LinkageError` / `NoSuchMethodError` | Incompatible versions of a library (the packages lesson's JAR hell) |

### Class loaders: who finds the bytes

A **class loader** is an object that turns a class name into bytes and then into a `Class`. Three built-in loaders form a hierarchy:

```
Bootstrap loader          core JDK classes (java.base: String, List, ...), part of the JVM
   ↑
Platform loader           other JDK modules (java.sql, ...)
   ↑
Application (system) loader   your classpath: your classes and your libraries
```

**Parent delegation:** when asked to load `com.shop.Order`, a loader first asks its **parent**; only if the parent can't find it does it look itself. So `java.lang.String` always comes from the bootstrap loader: you can't sneak in a malicious `String` on the classpath, and core classes are shared and consistent.

Different loaders can load **different copies of a class with the same name**, and each copy is a different type. `ClassCastException: com.shop.Order cannot be cast to com.shop.Order` (same name, different loaders) is the classic symptom in app servers, plugin systems and hot-reload tools.

Custom loaders power:

- **Application servers** (Tomcat gives each web app its own loader so two apps can use different library versions)
- **Plugin systems and OSGi**
- **Hot reload** in development (a new loader per reload, discarding the old one)
- **Frameworks that generate classes at run time** (Spring AOP proxies, Hibernate, Mockito, lambdas)

### What loading costs

A class costs time to find (searching jars: the classpath is scanned in order), read, parse, verify, and memory in **Metaspace** (native memory holding class metadata, separate from the heap). Large Spring or Hibernate applications load tens of thousands of classes, a main reason a "hello world" starts in 40 ms while a typical Spring Boot service takes 3–10 seconds.

Ways to reduce start-up:

| Technique | Idea |
|---|---|
| **Class Data Sharing (CDS / AppCDS)** | Pre-parse and memory-map classes in an archive shared across JVM runs: 20–40% faster start |
| **Fewer classes / lazy beans** | Avoid scanning and creating what you don't use |
| **Spring AOT / GraalVM native image** | Do class loading and initialisation at **build time**, produce a native executable starting in tens of milliseconds, at the cost of reflection limits and no JIT |
| **Project CRaC / checkpoint-restore** | Snapshot a warmed-up JVM and restore it quickly |
| **Smaller jars and classpath** | Less to search |

### Reading the diagram

One box: `class file (on classpath)`. **A class file sitting on the classpath is just bytes on disk; nothing has happened to it until the first piece of running code asks for it.** Say which error you would expect if a library jar is missing from production but your code references one of its classes.

### What an interviewer will push on

*"Walk through how a class gets loaded."* "On first active use, the class loader locates the bytes, delegating to its parent first, then the verifier checks the bytecode is valid and safe, static fields get default values, symbolic references are resolved, and finally the static initialisers run once. Classes load lazily, so errors like `NoClassDefFoundError` can appear late."

*"What is parent delegation and why?"* "A loader asks its parent before searching itself, so core classes always come from the trusted bootstrap loader and can't be replaced from the classpath, and classes shared between components are loaded once."

> **New words**
> - **Bytecode:** the instruction set of the JVM, stored in `.class` files.
> - **Class loader:** finds a class's bytes and defines the class.
> - **Verifier:** checks bytecode is well-formed and safe.
> - **Parent delegation:** asking the parent loader first.
> - **Metaspace:** native memory holding class metadata.
> - **Static initialiser:** code run once when a class is initialised.
> - **Class Data Sharing (CDS):** archived class metadata shared across runs.
> - **Classpath:** where the JVM searches for classes and jars.

### Check yourself

**1. When does a class normally get loaded?**
Lazily, on its first active use such as `new` or a static call.

**2. Why can `ClassCastException: Order cannot be cast to Order` happen?**
The two `Order` classes were loaded by different class loaders, so they are different types.

## 2
### Profile: watch what happens

Bytecode must become machine code. The caption: *"Invocation and branch counts guide compilation."* The picture adds `loader (find and verify)` and `interpreter (profile)`: `class file → loader → interpreter`.

### Interpret first, compile later

A naive JVM could interpret bytecode one instruction at a time: simple, quick to start, 10–50× slower than native code. A naive alternative compiles everything before running: fast to run, slow to start (compile thousands of methods you may never call). The JVM does something smarter, a **tiered, adaptive** strategy:

1. **Start interpreting.** Execution begins immediately, with zero compile delay
2. **Profile.** While interpreting, the JVM counts how often each method is called and how often each loop iterates, and records what actually happens at branches and call sites
3. **Compile the hot parts.** Methods that cross a threshold ("hot spots", hence the name **HotSpot**) are compiled to optimised machine code in a background thread
4. **Switch.** Later calls use the compiled version

The insight (the 90/10 rule): most programs spend ~90% of their time in ~10% of their code. Only that 10% deserves the expensive compilation.

### The tiers

HotSpot has two compilers:

| Compiler | Speed of compiling | Quality of code | Role |
|---|---|---|---|
| **C1** (client) | Fast | Moderate optimisations | Gets code running quickly; adds profiling |
| **C2** (server) | Slow, uses lots of CPU and memory | Highly optimised | The "peak performance" compiler for the hottest code |

**Tiered compilation** levels (simplified):

```
Tier 0: interpreter (profiles)
Tier 3: C1 with full profiling          ← most methods graduate here after ~200 invocations
Tier 4: C2 with aggressive optimisation ← after thousands of invocations / loop iterations (~5,000–15,000)
```

Approximate thresholds: a method becomes a C1 candidate after about 200 invocations (or 2,000 loop back-edges) and a C2 candidate after about 5,000 (or ~15,000 loops), tuned by many flags. The exact numbers matter less than the **shape**: slow start, then speeding up.

### Warm-up: why the first requests are slow

A freshly started JVM is **cold**: most code is still interpreted, caches are empty, classes are still loading. Response times follow a curve:

```
latency
 │ ████
 │     ███
 │        ██
 │          ▄▄▄___________________   ← steady state after warm-up (tens of seconds to minutes)
 └────────────────────────────────── time since start
```

Typical numbers: the first request to an endpoint might take 500 ms, the 100th 50 ms, the 10,000th 5 ms. Consequences:

- **Benchmarks that run once or briefly are meaningless**: use JMH, which warms up and measures steady state
- **Load tests** must include a warm-up period before measurement
- **Deployments:** a new instance behind a load balancer receiving full traffic immediately will show a latency spike and may fail health checks: use slow-start, a warm-up routine (replay representative requests), or gradual traffic shifting (canary)
- **Autoscaling** and **serverless** (cold starts) are hit hard by warm-up: this motivates native images and CRaC
- **CPU spikes after start** are partly the JIT compiler threads working

### What gets profiled

The JVM records facts the *source code* can't tell it:

| Profiled fact | Used for |
|---|---|
| How often is this method called? | Decide what is hot |
| How many times does this loop run? | Loop optimisations, on-stack replacement |
| At this `if`, which branch is taken 99.9% of the time? | Lay out the likely path as straight-line code |
| At this `list.add(x)` call, which class is `list` really? (receiver type profile) | Devirtualisation and inlining |
| Does this cast ever fail? Does this array index ever go out of range? | Remove checks speculatively |
| What type do values actually have here? | Specialise arithmetic |

An ahead-of-time compiler (C, Go) must guess about all of this; the JIT **observes the actual workload** and tailors the machine code to it. That is why long-running Java services can match or beat statically compiled code on some workloads.

### Seeing it

```
java -XX:+PrintCompilation App          # logs each method as it is compiled: tier, size, flags
java -XX:+UnlockDiagnosticVMOptions -XX:+PrintInlining App     # inlining decisions
jcmd <pid> Compiler.codecache           # code cache usage
jcmd <pid> Compiler.queue               # waiting compilation tasks
```

Sample `PrintCompilation` lines: `  412  105   3  shop.Pricing::total (42 bytes)` (timestamp ms, compile id, tier, method, bytecode size) and later `  980  310   4  shop.Pricing::total (42 bytes)`: the same method promoted to tier 4. A line ending with `made not entrant` means an optimised version was thrown away (next step).

### The code cache

Compiled code lives in the **code cache** (default ~240 MB with tiered compilation; `-XX:ReservedCodeCacheSize`). If it fills up, the JVM stops compiling (`CodeCache is full. Compiler has been disabled`) and **performance collapses to interpreter speed** silently. Large applications with lots of generated classes occasionally hit this; monitor it.

### Common misconceptions

| Myth | Reality |
|---|---|
| "Java is interpreted so it's slow" | Hot code is compiled to native machine code with profile-guided optimisation |
| "Compilation happens once at start" | It's continuous and adaptive, on background threads |
| "More JIT flags = faster" | Defaults are well tuned; most flags hurt more than they help |
| "The first request time is representative" | It's the slowest; steady state matters for throughput, first-hit latency for user experience |
| "Micro-benchmark in `main` tells me which is faster" | Dead-code elimination, constant folding and cold code make naive timing misleading |

### Reading the diagram

Three boxes: `class file (on classpath)`, `loader (find and verify)` and `interpreter (profile)`. **The interpreter box doesn't just run code, it takes notes: counts and observed types that the next box, the JIT compiler, will use to decide what to optimise and how.** Say why the first request after a deployment is slower than the thousandth.

### What an interviewer will push on

*"What is the JIT and why does Java need warm-up?"* "The JVM starts by interpreting bytecode while profiling invocation counts, loop counts, branches and receiver types, then compiles hot methods, first with C1 and then C2 at higher optimisation. Until that happens the service runs slower, so benchmarks and load tests need a warm-up and new instances need gradual traffic."

*"Why can a JIT sometimes beat ahead-of-time compilation?"* "It optimises using real run-time profile data, for example which branch is taken or which concrete class a call site sees, so it can specialise code for the actual workload, something a static compiler can only guess."

> **New words**
> - **Interpreter:** executes bytecode instruction by instruction.
> - **JIT (just-in-time) compiler:** compiles bytecode to machine code at run time.
> - **HotSpot:** the main JVM implementation; named for finding hot spots.
> - **C1 / C2:** the quick and the optimising compilers.
> - **Tiered compilation:** moving code through compilation levels.
> - **Warm-up:** the period before code is fully optimised.
> - **Profile:** recorded run-time behaviour used to optimise.
> - **Code cache:** memory holding compiled machine code.

### Check yourself

**1. What two compilers does HotSpot use, and which handles the hottest code?**
C1 (fast, light optimisation) and C2 (slow to compile, heavily optimised) which handles the hottest code.

**2. Why are one-shot timing loops in `main` poor benchmarks?**
They measure cold, interpreted code and can be distorted by dead-code elimination; JMH warms up properly.

## 3
### Optimise: speculate

The clever part. The caption: *"Inline the common case, with a guard for the rest."* The picture's last box: `JIT (optimise)`.

### The central trick: speculative optimisation

A chess player doesn't consider all moves equally; they assume the opponent will most likely play a sensible one, prepare for it, and quickly adapt if surprised. The JIT does the same: it **bets on what the profile shows**, generates fast code for the bet, and inserts a cheap **guard** to detect when the bet is wrong. If the guard fails, it **deoptimises**: it throws the optimised code away and returns to the interpreter, then recompiles with the new facts.

### Inlining: the most valuable optimisation

Calls are expensive relative to the work in small methods: argument passing, stack frames, preventing other optimisations. **Inlining** copies the callee's body into the caller:

```java
int total(Item i) { return price(i) * qty(i); }
int price(Item i) { return i.price; }
int qty(Item i)   { return i.qty; }

// after inlining
int total(Item i) { return i.price * i.qty; }              // no calls remain
```

The real prize is that, with the body visible, the compiler can optimise **across** the former boundary: remove redundant loads, fold constants, eliminate allocations. It's why small, well-named methods are free in Java: the JIT erases them (methods under ~35 bytecode bytes inline readily, hot ones up to ~325 bytes).

### Virtual calls: guessing the class

Java methods are virtual by default: `shape.area()` could run `Circle.area` or `Square.area`. Normally that needs a table lookup at run time and blocks inlining. But the profile says: *at this call site, 99.9% of the time `shape` is a `Circle`*.

```java
for (Shape s : shapes) total += s.area();
```

The JIT compiles:

```
if (s.getClass() == Circle.class) {      // guard: one comparison
    total += s.radius * s.radius * PI;   // Circle.area inlined, fully optimised
} else {
    deoptimize();                         // the bet failed: back to the interpreter, learn, recompile
}
```

Variants: **monomorphic** call sites (one class seen) get inlined with a guard; **bimorphic** (two classes) get two guarded inlined branches; **megamorphic** (3 or more) fall back to a slower virtual dispatch (a table lookup). A design lesson: a hot loop calling an interface method on 5 different implementations is slower than one calling a single implementation; and a `Class Hierarchy Analysis` shortcut even lets the JIT treat a method as non-virtual when only one implementation is loaded (undone, with a deopt, if a second class is loaded later).

### More speculative and standard optimisations

| Optimisation | What it does |
|---|---|
| **Inlining** | Removes call overhead, enables the rest |
| **Escape analysis + scalar replacement** | If an object never escapes the method, don't allocate it on the heap at all; keep its fields in registers (a `new Point(x, y)` used only locally vanishes) |
| **Lock elision / coarsening** | Remove `synchronized` on objects that never escape a thread; merge adjacent locks |
| **Loop unrolling and vectorisation** | Process several elements per iteration; use SIMD instructions (AVX) |
| **Bounds-check elimination** | Prove an array index is in range, and skip the check |
| **Null-check elimination** | If the profile shows never-null, use a trap instead of an explicit test |
| **Branch layout** | Put the common path as straight code, the rare path out of line |
| **Dead code elimination, constant folding** | Remove or precompute |
| **Intrinsics** | Replace some methods (`Math.sqrt`, `String.indexOf`, `System.arraycopy`, CRC32, AES) with hand-tuned CPU instructions |
| **On-stack replacement (OSR)** | Switch a long-running loop from interpreted to compiled code mid-execution |

### Deoptimisation: the safety net

Optimised code is built on assumptions (a class hierarchy, observed types, a branch never taken). When an assumption breaks (a new subclass is loaded, a never-seen type arrives, a rare branch is taken), the JVM **deoptimises**: it transfers the running frame back to the interpreter with exactly the state it should have, marks the compiled code "made not entrant", and later recompiles using the new profile.

Visible effects in production:

- A sudden **latency blip** when an unusual input first appears (the first request using a new payment type, an exception path that never ran)
- **Performance cliffs** after a deployment changes the mix of types
- `PrintCompilation` showing `made not entrant` repeatedly for the same method: a **deopt storm**, which can happen when code keeps seeing "new" types (megamorphic) or reflective/dynamic class generation hits the call sites

### Writing code the JIT can optimise

Mostly: **write clear, simple code** and let the JIT work. Specific, evidence-backed habits:

1. **Small methods** inline; don't hand-inline
2. **Final / sealed / records** limit hierarchy and help devirtualisation (modestly)
3. **Avoid megamorphic hot loops** where it matters; prefer data layouts like arrays of one type
4. **Avoid needless allocation in hot paths**, but trust escape analysis for short-lived local objects (don't pool small objects: pooling defeats scalar replacement and adds contention)
5. **Prefer primitives and arrays** in numeric hot loops (`int[]` over `List<Integer>`)
6. **Avoid exceptions for control flow** in hot paths (stack trace creation is expensive)
7. **Don't over-trust micro-benchmarks:** use JMH, with `Blackhole` to defeat dead-code elimination
8. **Measure with a profiler** before optimising anything (next lessons)

### Beyond HotSpot

| Technology | Idea |
|---|---|
| **GraalVM JIT (Graal compiler)** | An alternative C2 written in Java; strong inlining and escape analysis |
| **GraalVM Native Image** | **Ahead-of-time** compile the whole app to a native executable: ~20–50 ms start, small footprint, no warm-up, but lower peak throughput (no run-time profile unless using profile-guided optimisation), closed-world assumptions, reflection configuration |
| **Project Leyden / AOT cache** | Store class-loading and profile information from a training run so the next start is warm sooner |
| **CRaC** | Checkpoint a warmed-up process and restore it instantly |

### Reading the diagram

Four boxes: `class file (on classpath)`, `loader (find and verify)`, `interpreter (profile)` and `JIT (optimise)`. **The final arrow is a bet: the JIT turns the interpreter's notes into fast code with guards, and a failed guard sends execution back to the interpreter box.** Say what the compiled code does when a call site profiled as always-`Circle` suddenly sees a `Square`.

### What an interviewer will push on

*"What is speculative optimisation and deoptimisation?"* "The JIT compiles assuming what the profile showed, for example that a call site always sees one class, and inserts a guard. If the assumption fails, the JVM deoptimises, moves execution back to the interpreter and recompiles with new information, which can appear as a brief latency spike."

*"Do small methods and interfaces cost performance in Java?"* "Hardly: hot small methods are inlined, and monomorphic or bimorphic call sites are devirtualised and inlined with guards. Megamorphic call sites in hot loops are where virtual dispatch really costs."

> **New words**
> - **Inlining:** copying a method's body into its caller.
> - **Speculative optimisation:** optimising on an assumption that is checked by a guard.
> - **Deoptimisation:** abandoning compiled code and returning to the interpreter.
> - **Monomorphic / bimorphic / megamorphic:** one / two / many classes seen at a call site.
> - **Escape analysis:** proving an object doesn't leave a method.
> - **Scalar replacement:** keeping an object's fields in registers instead of allocating it.
> - **Intrinsic:** a method replaced by a hand-tuned CPU instruction sequence.
> - **OSR (on-stack replacement):** switching to compiled code mid-loop.
> - **JMH:** the Java Microbenchmark Harness.

### Check yourself

**1. What does the JIT do when its guard `s.getClass() == Circle.class` fails?**
It deoptimises: returns to the interpreter and later recompiles with the updated profile.

**2. Why is pooling small short-lived objects often counterproductive?**
It defeats escape analysis and adds contention, while allocation of short-lived objects is nearly free.
