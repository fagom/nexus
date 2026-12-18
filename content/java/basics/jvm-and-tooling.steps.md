## 1
### Source: from text to a class file

Think of a recipe written in Tamil by a grandmother in Madurai, which has to be cooked by a chef in a restaurant in Delhi who only reads a simplified, numbered kitchen card. Before anything is cooked, someone translates the recipe into that card and, while translating, spots mistakes: "this says add two kilos of salt", "this ingredient isn't in the pantry". The translator doesn't cook anything. Their job is to produce a clean card, or refuse and point at the problem.

In Java, that translator is **`javac`**, the compiler. Your recipe is a **`.java` source file**; the kitchen card is a **`.class` file** full of **bytecode**. The caption: *"`javac` checks types and turns each class into a `.class` file of bytecode. Type errors stop here, before anything runs."* The picture so far shows one box, `Main.java (source)`.

### The smallest program

```java
// Main.java
public class Main {
    public static void main(String[] args) {
        int rupees = 250;
        System.out.println("Bill: ₹" + rupees);
    }
}
```

Terms to know, one at a time:

- **Class:** Java code lives inside classes. `Main` is a class
- **`main` method:** the entry point, the method the runtime calls first. It must be `public static void main(String[] args)`; `static` means it belongs to the class, so no object has to exist yet. (Java 21+ previews "unnamed classes and instance main methods" to shorten this, but the long form is what you'll see everywhere)
- **`System.out.println`:** prints a line to standard output
- **File name:** a `public` class must live in a file with the same name, `Main.java`

### What `javac` does

```
$ javac Main.java      →  produces Main.class
```

The compiler works in stages:

1. **Parsing:** turns the text into a tree and rejects bad syntax (`int x = ;`)
2. **Name and type checking:** resolves every name (`System`, `println`) and checks types
3. **Code generation:** writes **bytecode** instructions into the `.class` file, one file **per class** (a class with a nested class makes `Outer.class` and `Outer$Inner.class`)

Typical errors it catches:

```java
int count = "five";                 // error: incompatible types: String cannot be converted to int
String s = null; s.fooBar();        // error: cannot find symbol  fooBar
int x = 5; int x = 6;               // error: variable x is already defined
return;                              // in a method that must return int → error: missing return value
```

These stop the build. Nothing runs, nobody is affected. The principle behind Java's reputation for being "safe at scale": **move mistakes to compile time**, where they cost seconds to fix, rather than leaving them for production, where they cost incidents.

### What bytecode is

Bytecode is a compact instruction set for an imaginary machine, the **Java Virtual Machine (JVM)**. It is not Intel, not ARM; it is a portable middle language. You can look at it:

```
$ javap -c Main
  0: sipush  250          // push the constant 250
  3: istore_1             // store it in local variable 1 (rupees)
  4: getstatic  System.out
  ...
  invokevirtual println
```

Each instruction is one byte (hence "byte"code) plus operands. The JVM is a **stack machine**: instructions push values on an operand stack and pop them to compute. You don't write this by hand, but knowing it exists explains many things: why the same `.class` file runs on Windows, Linux and macOS ("write once, run anywhere"), and why other languages (Kotlin, Scala, Groovy, Clojure) can run on the JVM: they compile to the same bytecode.

### JDK, JRE, JVM: three letters that confuse beginners

| Name | What it is | Contains |
|---|---|---|
| **JVM** | The virtual machine that runs bytecode | Class loader, interpreter, JIT compiler, garbage collector |
| **JRE** | Java Runtime Environment: JVM plus the standard library | `java` command, `java.base` classes |
| **JDK** | Java Development Kit: JRE plus developer tools | `javac`, `jar`, `javadoc`, `jshell`, `jcmd`, `jlink`, … |

Today you install a **JDK** (the JRE as a separate download has been retired since Java 11). Distributions differ in packaging and support: Eclipse Temurin, Amazon Corretto, Oracle JDK, Azul Zulu, Microsoft Build of OpenJDK, all built from the same OpenJDK source.

### Versions and the release train

Java ships a new feature release **every six months** (March and September), with a **long-term support (LTS)** release every two years: 8, 11, 17, 21, 25. Production services mostly run LTS versions. When an interviewer asks "which version do you use?", the expected answer names an LTS and a reason ("21 for virtual threads and pattern matching").

### Everyday tools around the compiler

| Tool | Job |
|---|---|
| `java` | Launch the JVM and run a class (or, since 11, a single source file: `java Main.java`) |
| `jshell` | A REPL: try `1 + 1` or `"abc".length()` without a class |
| `jar` | Package many `.class` files into one `.jar` (a zip with a manifest) |
| `javap` | Disassemble a class |
| `jcmd`, `jstack`, `jmap` | Inspect a running JVM: thread dumps, heap, flags |
| **Maven / Gradle** | Build tools: download dependencies, compile, test, package. You rarely call `javac` by hand |
| **IDE** (IntelliJ IDEA, Eclipse, VS Code) | Compile as you type, refactor, debug |

A real project is built by Maven or Gradle, which call `javac` with the right classpath, run tests, and produce a jar:

```
mvn package        # compile → test → jar in target/
gradle build
```

### Reading the diagram

One box: `Main.java (source)`. **This is the only thing a human writes; everything else in the pipeline is produced from it.** Say which of the errors above would be caught before any box to its right exists.

### What an interviewer will push on

*"What does `javac` do, and why does it matter?"* "It parses and type-checks the source and emits bytecode, one class file per class. Type and name errors stop there, so whole classes of bugs never reach runtime, which is a big part of why Java scales to large teams."

*"JDK versus JRE versus JVM?"* "The JVM runs bytecode; the JRE is the JVM plus the standard library; the JDK adds the developer tools such as the compiler. Today you install a JDK."

> **New words**
> - **Source file (`.java`):** the text you write.
> - **Compiler (`javac`):** translates source to bytecode and checks types.
> - **Bytecode / class file (`.class`):** portable instructions for the JVM.
> - **JVM:** the virtual machine that executes bytecode.
> - **JDK / JRE:** the developer kit / the runtime kit.
> - **LTS:** a long-term-support release, supported for years.
> - **Build tool (Maven, Gradle):** automates compiling, testing, packaging.

### Check yourself

**1. At what stage is `int x = "hi";` rejected?**
At compile time, by `javac`, before any bytecode exists.

**2. Why can Kotlin code run on the JVM?**
It compiles to the same bytecode the JVM understands.

## 2
### Run: the JVM takes over

Now the kitchen card goes to the chef. The caption: *"`java` loads classes as they are first used, verifies them and starts interpreting."* The picture adds `javac (compiler)` after the source: `Main.java → javac`.

### What `java Main` does

```
$ java Main
Bill: ₹250
```

The `java` launcher starts a JVM process, and the JVM goes through these phases:

1. **Start-up:** reserves memory (heap, metaspace), starts helper threads (garbage collector, JIT compiler threads, signal handlers), parses flags like `-Xmx2g`
2. **Class loading:** finds `Main.class` on the **classpath** (the list of directories and jars to search), reads the bytes, and creates a runtime representation
3. **Linking**, in three parts:
   - **Verification:** checks the bytecode is well-formed and safe: stack never underflows, types of operands match instructions, no jumping into the middle of an instruction. This is why the JVM can run code from untrusted sources without corrupting memory
   - **Preparation:** allocates static fields and gives them default values (`0`, `null`, `false`)
   - **Resolution:** turns symbolic names (`java/lang/System.out`) into direct references, often lazily
4. **Initialisation:** runs the class's **static initialisers**, then calls `main`
5. **Execution:** runs bytecode; other classes are loaded **lazily**, the first time they're needed

### Lazy loading, shown

```java
public class Main {
    static class Heavy {
        static { System.out.println("Heavy loaded"); }
    }
    public static void main(String[] args) {
        System.out.println("start");
        if (args.length > 0) new Heavy();     // loaded only if we get here
    }
}
```

`java Main` prints just `start`; `java Main x` prints `start` then `Heavy loaded`. Classes are loaded **the first time they are used**, not all at start. A large application may load 10,000+ classes (Spring Boot apps often load 8,000–15,000), so start-up time is proportional to how many classes it touches.

### Class loaders

A **class loader** is the component that turns a name into a class. There's a hierarchy:

- **Bootstrap:** loads core classes (`java.lang.*`) from the runtime image
- **Platform:** loads other JDK modules
- **Application (system):** loads your classpath

Loaders follow **parent-first delegation**: ask the parent before loading it yourself, so nobody can replace `java.lang.String` with a fake one. Application servers and frameworks add their own loaders (one per web app) to isolate versions, and that's the source of the dreaded `ClassNotFoundException` and `NoClassDefFoundError` puzzles (a class is present in one loader but not visible from another).

### Classpath and module path

```
java -cp "app.jar:lib/*" com.example.Main
```

The **classpath** is searched in order; the first match wins. Two jars with different versions of the same library on the classpath, and the order decides which one you get: "JAR hell". Since Java 9, **modules** (`module-info.java`) let you declare dependencies explicitly, and the JVM checks them at start-up; most applications still use the classpath, with Maven or Gradle resolving versions.

### The interpreter

At first the JVM **interprets** bytecode: a loop that reads an instruction, does it, reads the next. This starts instantly (no compile wait) but is slow, perhaps 10–50 times slower than native code. That is acceptable for code that runs once; step 3 deals with code that runs a million times.

### A tiny trace

```
java Main
 │  start JVM, allocate heap
 │  load Main.class  → verify → prepare → initialise
 │  call Main.main(args)
 │      interpret: push 250, store, getstatic System.out
 │      load java.io.PrintStream (if not loaded yet)
 │      invokevirtual println → text appears
 │  main returns; no non-daemon threads left
 └─ JVM exits with status 0
```

The JVM exits when `main` returns **and** all non-daemon threads have finished. A forgotten non-daemon thread keeps the process alive forever, a common reason a "finished" program doesn't exit.

### Exit codes and errors at run time

| Event | Result |
|---|---|
| Normal finish | exit code 0 |
| Uncaught exception in `main` | Stack trace printed to stderr, exit code 1 |
| `System.exit(2)` | Exit with that code immediately (runs shutdown hooks) |
| `OutOfMemoryError` | The JVM may keep running or die depending on flags (`-XX:+ExitOnOutOfMemoryError` is recommended in containers) |
| Class missing | `NoClassDefFoundError` / `ClassNotFoundException` |
| Wrong Java version | `UnsupportedClassVersionError` (a class compiled for a newer JVM than the one running) |

### The key flags to know

| Flag | Meaning |
|---|---|
| `-Xmx2g` / `-Xms2g` | Maximum / initial heap size |
| `-XX:+UseG1GC`, `-XX:+UseZGC` | Choose a garbage collector |
| `-Xss512k` | Thread stack size |
| `-Dkey=value` | A system property (read with `System.getProperty`) |
| `-XX:+PrintFlagsFinal` | List every flag and its value |
| `-Xlog:gc*` | GC logging |
| `-XX:MaxRAMPercentage=75` | Heap as a share of container memory |

### Reading the diagram

`Main.java` flows into `javac (compiler)`. **The arrow shows that source never meets the JVM directly; the compiler's output does.** Say which two of the phases above (load, verify, prepare, initialise) happen before the first line of your `main` runs.

### What an interviewer will push on

*"What happens when you run `java Main`?"* "The JVM starts, the class loader finds `Main.class` on the classpath, the bytecode is verified, static state is prepared and initialised, and `main` is called. Other classes load lazily on first use. At first everything is interpreted."

*"What is `ClassNotFoundException` versus `NoClassDefFoundError`?"* "The first is thrown when code asks for a class by name and it isn't found; the second when a class that was present at compile time can't be found or initialised at run time, often a missing jar or a failed static initialiser."

> **New words**
> - **Class loader:** finds and loads classes by name.
> - **Classpath:** the places searched for classes.
> - **Verification:** checking bytecode is safe before running.
> - **Static initialiser:** code run once when a class is initialised.
> - **Lazy loading:** loading on first use.
> - **Interpreter:** executes bytecode one instruction at a time.
> - **Daemon thread:** a background thread that doesn't keep the JVM alive.
> - **Exit code:** the number a process returns to its parent.

### Check yourself

**1. Is `Heavy` loaded when `main` starts?**
No. Classes load lazily, when first used.

**2. Why does the JVM verify bytecode?**
So malformed or malicious code can't corrupt memory or break type safety.

## 3
### Hot code: compiled while running

Interpreting is slow, so the JVM adds a second trick. The caption: *"Methods that run often are compiled to machine code using what the JVM has observed, so long-running services get faster as they warm up."* The picture now shows `Main.class (bytecode)` and `JVM (load and verify)`.

### Why a "just-in-time" compiler

A restaurant that cooks the same dish thousands of times a day would be foolish to re-read the recipe card every time. The JVM watches which methods and loops run often (**hot spots**; the HotSpot JVM is named for this) and **compiles those to native machine code** while the program runs. That's the **JIT (just-in-time) compiler**.

```
call count of  computeBill():  1 … 100 … 1,000 … 10,000 → threshold crossed → compile to native
```

Thresholds are on the order of thousands of invocations or loop iterations (about 200 for tier-3 and ~5,000+ for tier-4 in HotSpot, tunable).

### Tiered compilation

HotSpot has two JIT compilers working in tiers:

| Tier | Compiler | Behaviour |
|---|---|---|
| 0 | Interpreter | Runs at once; collects profile data (which branches are taken, which types appear) |
| 1–3 | **C1** (client compiler) | Compiles quickly, modest optimisation; with profiling in tier 3 |
| 4 | **C2** (server compiler) | Compiles slowly but heavily optimises using the collected profile |

Hot methods climb from interpreter → C1 → C2. The result is peak performance often close to C/C++ for steady-state workloads.

### Why profile-guided compilation can beat ahead-of-time

Because the JIT sees **real behaviour**, it makes bets a static compiler can't:

- **Inlining:** replace a call by the callee's body (removing call overhead and enabling further optimisation). It can inline even through virtual calls if profiling shows only one implementation is ever seen (**monomorphic call site**)
- **Speculative optimisation:** "this `if` has never been taken, so compile as if it can't be"; if the assumption breaks, the JVM **deoptimises** (falls back to the interpreter) and recompiles
- **Escape analysis:** if an object never escapes a method, allocate it on the stack or eliminate it entirely (scalar replacement)
- **Loop unrolling, bounds-check elimination, lock elision, intrinsics** (replacing known methods with CPU instructions)

```java
long sum = 0;
for (int i = 0; i < list.size(); i++) {
    sum += list.get(i);        // after warm-up: inlined, bounds check removed, loop unrolled
}
```

### Warm-up

The consequence: **a Java process is slowest at the beginning and gets faster**. A rough pattern:

```
time since start →   0–2 s     2–30 s       1–5 min    steady
speed             →   slow     improving    near peak  peak
```

For a service that runs for days, this is irrelevant. But it explains several things that surprise newcomers:

- **Benchmarks lie** if you time a method once: you measure the interpreter. Use **JMH** (Java Microbenchmark Harness), which handles warm-up, forks and dead-code elimination
- **The first requests after a deploy are slower**: p99 latency spikes. Mitigations: **warm-up traffic** before joining the load balancer, readiness probes that wait for warm-up, a rolling deployment with a canary, or CDS/CRaC/AOT features (next step)
- **A fresh pod under load** may need a minute to reach full speed; autoscaling policies should account for it

### Seeing the JIT at work

```
java -XX:+PrintCompilation Main
    142   10   3   java.lang.String::hashCode (55 bytes)
    148   12   4   Main::computeBill (28 bytes)
```

Columns: milliseconds since start, compile id, tier level, method. You can also use `-XX:+UnlockDiagnosticVMOptions -XX:+PrintInlining` to see inlining decisions, and JDK Flight Recorder for production profiles.

### Memory: a glance at what the JVM manages

While the code runs, the JVM manages memory in regions (covered fully in the JVM track):

- **Heap:** all objects; reclaimed by the **garbage collector**; you don't call `free`
- **Stacks:** one per thread, holding local variables and call frames
- **Metaspace:** class metadata
- **Code cache:** the JIT-compiled machine code

"No manual memory management" is a major reason teams pick Java: no use-after-free, no double free, no buffer overruns in normal code.

### Reading the diagram

The boxes now read `Main.java → javac → Main.class (bytecode) → JVM (load and verify)`. **Bytecode is the hand-off: `javac` produces it, the JVM consumes it, and the JIT (next box) improves the hot parts of it.** Say what the JVM is doing with a method that has run only twice.

### What an interviewer will push on

*"How does the JVM get fast?"* "It starts by interpreting bytecode, profiles what runs, and compiles hot methods to native code in tiers, quick C1 first and then optimising C2 using observed behaviour: inlining, escape analysis, speculative optimisations with deoptimisation as a safety net. So long-running services reach near-native speed after warm-up."

*"Why is my first benchmark result misleading?"* "It measured interpreted or partially compiled code, and the JIT might also remove dead code. I'd use JMH, which warms up the code and guards against those effects."

> **New words**
> - **JIT compiler:** compiles bytecode to native code while the program runs.
> - **HotSpot:** the standard JVM implementation; named for finding hot spots.
> - **C1 / C2:** the quick and the heavily optimising JIT compilers.
> - **Inlining:** replacing a call with the callee's body.
> - **Deoptimisation:** abandoning compiled code when an assumption fails.
> - **Escape analysis:** proving an object doesn't leave a method.
> - **Warm-up:** the period before the JIT has optimised the hot paths.
> - **JMH:** the standard Java micro-benchmark harness.

### Check yourself

**1. Why is the JVM slowest right after starting?**
Hot code is still interpreted or lightly compiled; the optimising compiler needs profile data first.

**2. What does deoptimisation protect against?**
A speculative optimisation turning out wrong: the JVM discards the compiled code and falls back safely.

## 4
### Trade-off: start-up versus peak speed

Everything above is a choice. The caption: *"That design favours long-lived processes. Short commands and scale-to-zero functions pay the start-up cost every time."* The final picture adds `JIT (hot code to native)` to the chain: `source → javac → bytecode → JVM → JIT`.

### The cost side

| Cost | Typical size |
|---|---|
| JVM boot (hello world) | 40–100 ms |
| Spring Boot web app start | 2–15 seconds (class scanning, reflection, proxies) |
| Time to peak performance | seconds to minutes |
| Memory baseline | ~30–50 MB for the JVM itself, plus heap, plus metaspace and code cache |
| First-request latency | Often several times the steady-state latency |

For a service up for two weeks, a 10-second start-up is 0.0008% of its life. For a **command-line tool** run 200 times a day, or an **AWS Lambda** function that cold-starts per request burst, or a pod that autoscales up in 20 seconds, it matters a lot. Compare with Go or Rust binaries starting in 10 ms with a few MB of memory.

### The remedies

| Technique | What it does | Trade-off |
|---|---|---|
| **Class Data Sharing (CDS / AppCDS)** | Pre-parses and memory-maps loaded classes from an archive | Faster start (20–40%), an archive to maintain |
| **GraalVM Native Image** (ahead-of-time compile to a native executable) | Start in milliseconds, tiny memory | Closed-world assumption: reflection, proxies and dynamic class loading need configuration; longer builds; peak throughput usually below C2's; different tooling |
| **Project CRaC** (Coordinated Restore at Checkpoint) | Checkpoint a warmed-up JVM and restore it in milliseconds | Needs support from the runtime and libraries; resources (sockets, files) must be handled at checkpoint |
| **Project Leyden** (JDK roadmap) | AOT caching of class loading, linking and profile data | Evolving; check JDK release notes |
| **Tiered-compilation flags** (`-XX:TieredStopAtLevel=1`) | Only C1: faster warm-up, lower peak | Fine for short tools |
| **Fewer classes and lazy beans** | Less to load | Design discipline |
| **Warm-up before traffic** | Hit the endpoints before serving | Needs orchestration |
| **Keep it warm** | Don't scale to zero; reserved or provisioned concurrency (Lambda SnapStart is a managed checkpoint-restore) | Costs money |

### Matching the runtime to the workload

| Workload | Good fit |
|---|---|
| Long-running web services, batch, streaming, high throughput | **Standard HotSpot JVM** |
| CLI tools, short scripts, scale-to-zero functions | Native image, or a different language |
| Latency-sensitive services needing instant scale-out | CRaC/SnapStart/native, pre-warmed pools |
| Memory-tight containers (128 MB) | Native image or careful tuning (`-Xmx`, `-XX:MaxRAMPercentage`, class-count discipline) |

The honest interview answer isn't "Java is slow to start": it's **"it's a deliberate trade for sustained speed, and we can reduce the cost with CDS, CRaC or native image when the workload needs it."**

### The JVM in a container, in one paragraph

Modern JVMs read container limits (cgroups), so `-XX:MaxRAMPercentage=75` sizes the heap from the container's memory limit, and the number of GC and JIT threads follows the CPU quota. A container limit of 1 CPU can make JIT compilation compete with request threads for the whole warm-up period: another reason start-up under tight limits is slow (a later lesson digs into this).

### A mini experiment to try

```
// Hello.java
public class Hello { public static void main(String[] a) { System.out.println("hi"); } }
```
```
time java Hello.java              # compiles in memory and runs: ~0.3-0.6 s
javac Hello.java; time java Hello # run only: ~0.04-0.1 s
time java -XX:TieredStopAtLevel=1 -Xshare:auto Hello
```

Seeing 40 ms for hello-world versus seconds for a framework app teaches you where the time goes: **it's mostly your classes, not the JVM.**

### The whole answer, in one minute

> "`javac` type-checks source and compiles each class into bytecode, so type errors stop at build time. `java` starts the JVM, which loads classes lazily from the classpath, verifies them, and starts by interpreting. It profiles as it runs and the JIT compiles hot methods to native code in tiers, C1 quickly and C2 with heavy optimisation such as inlining and escape analysis, deoptimising if a speculation fails. That makes long-running services very fast at steady state but slow to start and warm, so short-lived commands and scale-to-zero functions pay the cost every time. When that matters I'd use class data sharing, CRaC or a GraalVM native image, accepting their restrictions, or keep instances warm."

### Reading the diagram

The chain is now complete: `Main.java (source) → javac (compiler) → Main.class (bytecode) → JVM (load and verify) → JIT (hot code to native)`. **Everything left of the JVM happens once, at build time; the JVM and JIT boxes repeat on every start and every warm-up.** Say which box a native image removes from the runtime path.

### What an interviewer will push on

*"Why is Java slow to start, and what can you do?"* "It boots a VM, loads and verifies thousands of classes (frameworks add scanning and reflection), and begins interpreting until the JIT has profiled. It's the price for high steady-state throughput. I'd reduce it with AppCDS, fewer classes and lazy initialisation, checkpoint/restore with CRaC, or a GraalVM native image, which trades peak speed and dynamic features for millisecond start."

*"When would you not choose a native image?"* "For a long-running throughput-heavy service, since C2's profile-guided optimisation usually wins at steady state, and when the code relies heavily on reflection or dynamic proxies that would need extensive build-time configuration."

> **New words**
> - **Cold start:** the first launch with nothing cached or warmed.
> - **AppCDS:** archive of preprocessed classes for faster start.
> - **GraalVM Native Image:** ahead-of-time compilation to a native executable.
> - **Closed-world assumption:** all code must be known at build time.
> - **CRaC:** checkpoint and restore of a warmed JVM.
> - **Scale to zero:** shutting down all instances when idle.
> - **Throughput versus latency:** work done per second versus time per request.

### Check yourself

**1. Name two ways to cut Java start-up time.**
For example class data sharing, a GraalVM native image, CRaC checkpoint/restore, or fewer classes and lazy initialisation.

**2. Why might a native image have lower peak throughput than HotSpot?**
It lacks the run-time profile-guided optimisation that the C2 JIT applies, since compilation happens ahead of time.
