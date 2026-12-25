---
title: The recipe library in the basement
level: advanced
minutes: 11
summary: "The cook doesn't carry all the recipes upstairs in the morning. Each comes up when somebody first orders it. And whoever cooks a dish a thousand times no longer reads. That explains slow starts, odd measurements, and errors at the first request."
outcomes:
  - Explain when classes are loaded and initialised
  - Interpret class loading errors
  - Say what the JIT does and when it reverses it
  - Measure correctly and shorten the start
key_points:
  - Classes are loaded at first use.
  - Static initialisation runs exactly once. If it fails, the class is broken for good.
  - Interpreter, then C1, then C2 for the hot methods.
  - The JIT bets on what it's observed. If the bet's wrong, it goes back.
  - Use JMH for micro-measurements. Never a stopwatch.
references:
  - {kind: docs, title: "JVM Specification, Chapter 5: Loading, Linking, and Initializing", url: "https://docs.oracle.com/javase/specs/jvms/se21/html/jvms-5.html", source: Oracle, minutes: 30, why: "The exact rules. 5.5 says what triggers initialisation."}
  - {kind: docs, title: "JVM Anatomy Quarks", url: "https://shipilev.net/jvm/anatomy-quarks/", source: Aleksey Shipilëv, minutes: 30, why: "Short pieces, each on one optimisation, with measurement and machine code."}
  - {kind: docs, title: "JEP 483: Ahead-of-Time Class Loading & Linking", url: "https://openjdk.org/jeps/483", source: OpenJDK, minutes: 15, why: "How Java 24 remembers the work of starting for next time."}
interview:
  - q: What's the difference between ClassNotFoundException and NoClassDefFoundError?
    level: intermediate
    a: "ClassNotFoundException comes if code looks for a class by name, for example Class.forName, and doesn't find it. NoClassDefFoundError means that the class was there when compiling but can't be loaded now. A frequent cause is a failed static initialiser: the first access gives an ExceptionInInitializerError with the real cause, every further one only NoClassDefFoundError. So look for the first error in the log."
  - q: What's deoptimisation?
    level: advanced
    a: "The JIT makes assumptions from the profile, for example that an interface has only one implementation in use, and inlines it behind a cheap check. If a second one appears, the assumption's wrong, the compiled code is dropped and execution goes on in the interpreter until it's recompiled. That's normal. It only matters if it happens constantly, or if a measurement ran only in the lucky state."
---
A restaurant with 5,000 recipes in the basement. Does the cook carry them all up in the morning? No. When somebody orders masala dosa for the **first** time, the card is fetched, checked for legibility, and put on the shelf. The first guest waits a little longer.

And after the thousandth dosa the cook no longer looks at the card. Their hands know what to do.

Both halves are in the JVM: **loading classes** and the **JIT**.

## Only when needed

```java
class Recipe {
    static { System.out.println("card fetched from the basement"); }
    static void cook() { System.out.println("cooking"); }
}
System.out.println("open");
Recipe.cook();
Recipe.cook();
// open / card fetched from the basement / cooking / cooking
```

The static block runs exactly **once**, at the first use. The JVM makes sure of that, with several threads too.

:::order
prompt: "What happens at first use?"
items:
  - "Load: find the .class file on the classpath, read it"
  - "Check: is this valid bytecode?"
  - "Prepare: static fields to 0 or null"
  - "Initialise: run static blocks and assignments"
  - "Now the method runs"
why: "With a Spring service that's 10,000 to 20,000 classes. That's where the seconds at start-up go."
:::

If the static block fails, things get confusing:

```java
class Broken { static final int PORT = Integer.parseInt("80a"); static void go() {} }
try { Broken.go(); } catch (Throwable t) { System.out.println(t.getClass().getSimpleName()); }   // ExceptionInInitializerError
try { Broken.go(); } catch (Throwable t) { System.out.println(t.getClass().getSimpleName()); }   // NoClassDefFoundError
```

The real reason is only in the **first** message. After that, for the rest of its life the JVM only says "class not available". So scroll up in the log.

:::quiz
questions:
  - q: "In the log there are 4,000 × `NoClassDefFoundError: Could not initialize class Config`. Where do you look?"
    options: ["At the very first error: there's an ExceptionInInitializerError with the cause", "At the classpath", "At the last one", "Reinstall Java"]
    answer: 1
    why: "\"Could not **initialize**\" is the hint. The class was found, but its static block failed."
  - q: "You measure `sort` with `System.nanoTime()`, once: 4 ms. How long does it take in operation?"
    options: ["4 ms", "Longer", "Unknown. You've measured loading and interpreting. Warm, perhaps 0.1 ms", "0"]
    answer: 3
    why: "The first time's the most atypical of all."
:::

## Hands that know what to do

:::slides
title: From reading to knowing
nodes:
  b: doc 0,1.4 Bytecode
  i: worker 4,1.4 Interpreter | counts along
  c1: worker 8,1.4 C1 | quick, simple
  c2: worker 12,1.4 C2 | slow, very good
frames:
  - title: "Interpret"
    text: "Command by command. Slow, but ready at once. At the same time, counting: how often, with which types?"
    links: ["b ~> i"]
    hot: [i]
  - title: "Called a few hundred times"
    text: "C1 translates into simple machine code, and goes on observing."
    links: ["b -> i", "i ~> c1"]
    hot: [c1]
  - title: "Thousands of times"
    text: "C2 takes its time and uses what's been observed. Only for the few hot methods."
    links: ["b -> i", "i -> c1", "c1 ~> c2"]
    hot: [c2]
:::

What does C2 do? The most important thing is **inlining**: instead of calling a small method, it inserts its content. After that, much more can be seen and simplified. Therefore: small methods don't cost anything, quite the opposite.

And it **bets**. "So far, `sender` was always an `EmailSender`. So I'll insert its code directly, with a tiny check in front of it." If an `SmsSender` comes along one day: bet lost, back to the interpreter, translate anew. That's called **deoptimisation**.

:::compare
title: Why simple measurements lie
tabs:
  - label: Not warm
    text: |
      You're measuring the interpreter.
  - label: Result not used
    text: |
      `for (…) compute(x);`, and nobody uses the result. The JIT notices, and **removes the calculation**. "0.3 ns! Incredible!" Exactly.
  - label: Only one type seen
    text: |
      In the test there's one implementation, in operation there are three. The bet wins only in the test.
  - label: JMH
    text: |
      The tool of the JVM's makers. Warms up, prevents removal, starts several JVMs. If you want to compare small things, take this one, or don't.
:::

## Shorten the start

:::bars
title: What a typical Spring service's start consists of
unit: "%"
caption: "An example for orientation. Measure yours with -Xlog:startuptime or the start-up report of Spring Boot."
items:
  - {label: "Loading and checking classes", value: 40}
  - {label: "Building beans", value: 35}
  - {label: "Connections (database …)", value: 15}
  - {label: "The JVM itself", value: 10}
:::

:::cards
title: What helps
items:
  - {front: "AOT cache (from Java 24)", back: "A training run remembers which classes were loaded and linked. The next start reads them ready-made. Often takes off 40% or so, without a change in the code."}
  - {front: "CDS (older)", back: "The same idea for older versions."}
  - {front: "Native Image (GraalVM)", back: "Everything translated beforehand. Starts in milliseconds, little memory. In return long builds, no JIT, and difficulties with reflection."}
  - {front: "Warm up", back: "Send a few hundred typical requests before the service reports itself as ready."}
:::

:::sort
prompt: What helps in which case?
buckets: [AOT cache or warm-up, Native Image, Nothing necessary]
items:
  - {text: "A service that runs for weeks", into: Nothing necessary, why: "20 seconds of starting per month."}
  - {text: "Scaling in peaks, new copies have to help quickly", into: AOT cache or warm-up, why: "And don't report ready until warm."}
  - {text: "A command-line tool", into: Native Image, why: "It lives 50 ms. The JIT never gets its turn."}
  - {text: "A function in the cloud that's started from zero", into: Native Image, why: "Or the AOT cache, if native causes too much trouble."}
:::

:::note
kind: warning
title: Where classes live for ever
text: "Classes are in the **metaspace**, outside the heap. If a program keeps creating new ones (proxies, scripts, badly used JSON mappers), it grows until the container's full. Many thousands of classes, and more every day? That's a leak."
:::

:::video
youtube_id: DrU_DJXgE70
title: "Inside the JVM: Class Loading Explained"
channel: TheCodeAlchemist
minutes: 18
why: "Loading, linking, initialising, with small experiments on the side."
:::

:::think
prompt: |
  After each deployment, the first 30 seconds are bad: 5% of requests take over 2 seconds. Afterwards all's well. The team deploys ten times a day. What's happening there, and which three things do you change?
answer: |
  The new copies report "ready" as soon as the port's open, and get full traffic at once. But then:

  - many classes are only loaded at the first request of their kind,
  - the code runs in the interpreter, ten to fifty times slower than later,
  - the JIT itself needs CPU to translate, precisely now,
  - connection pools and caches are empty.

  With 2 CPUs per container, translating and answering compete. So requests pile up.

  1. **Warm up before "ready".** At the start, send yourself the ten most important requests, some hundred times. Only then let the readiness probe turn green. That's the greatest effect for the least effort.
  2. **Traffic gradually.** Many load balancers know "slow start": a new copy gets 10% first, then more.
  3. **CPU for the start.** Don't cut too tightly: without a CPU limit (only a request), the JIT may briefly take more. Or Java 24+ with an AOT cache.

  And then measure: the 99th percentile in the first 60 seconds after a deployment, as a number of its own. In the daily average, you'll never see this problem.
:::
