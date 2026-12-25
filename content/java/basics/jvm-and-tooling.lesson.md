---
title: From recipe to running programme
level: beginner
minutes: 10
summary: "Your grandmother's recipe, a translator, and a cook who only reads numbered cards. That's how Java works, and why the same file runs on every computer. With the few tools you need every day."
outcomes:
  - Explain what javac, bytecode and the JVM do
  - Run a first program
  - Say why Java gets faster while it runs
  - Know which Java version to use
key_points:
  - javac translates into bytecode. The JVM runs it, on every operating system.
  - Errors in types are found before the program starts.
  - What runs often is translated into machine code while running (JIT).
  - Take an LTS version. Today that's 25, many companies are on 21.
  - A build tool fetches libraries, tests and packages.
references:
  - {kind: docs, title: "Getting Started with Java", url: "https://dev.java/learn/getting-started/", source: dev.java, minutes: 15, why: "The official entry: install, first program, launching."}
  - {kind: docs, title: "Introduction to the Dependency Mechanism", url: "https://maven.apache.org/guides/introduction/introduction-to-dependency-mechanism.html", source: Apache Maven, minutes: 15, why: "Later, when you want to know where all these libraries come from."}
  - {kind: docs, title: "JDK 25", url: "https://openjdk.org/projects/jdk/25/", source: OpenJDK, minutes: 5, why: "What's new in the current long-term version, as a list of linked proposals."}
interview:
  - q: What's the difference between JDK, JRE and JVM?
    level: beginner
    a: "The JVM executes bytecode. The JRE was the JVM plus the standard library, enough for running. The JDK contains the tools as well, such as the compiler javac, jshell and jcmd. Since Java 11 there's usually no separate JRE any more, you install the JDK, or build a small runtime of your own with jlink."
  - q: Why is a Java service slow at first and fast after a minute?
    level: intermediate
    a: "At the beginning classes are loaded and the bytecode's interpreted. The JVM counts what runs often, and the JIT compiles these methods into machine code, optimised using what it has observed. So the first requests are slower. That's why I warm services up before they get traffic, and look at ahead-of-time caches if start-up time is important."
---
Your grandmother in Madurai writes down a recipe in Tamil. A cook in Delhi is to cook it. They don't read Tamil, only numbered cards: *1. Heat oil. 2. Add mustard seeds.*

So there's a **translator** in between. They don't cook. They turn the recipe into cards, and notice nonsense: "It says two kilos of salt here."

- The recipe: `Main.java`, what you write.
- The translator: **`javac`**, the compiler.
- The cards: `Main.class`, **bytecode**.
- The cook: the **JVM**. There's one for Windows, one for Mac, one for Linux. All read the same cards.

:::slides
title: From text to result
nodes:
  s: doc 0,1.4 Main.java | your text
  c: worker 4,1.4 javac
  b: note 8,1.4 Main.class | bytecode
  j: server 12,1.4 JVM
frames:
  - title: "Translate"
    text: "`javac Main.java`. If a type's wrong, you find out **now** and not at 3 o'clock at night in operation."
    links: ["s ~> c", "c ~> b"]
    hot: [c]
  - title: "Run"
    text: "`java Main`. The JVM loads the class, checks it and interprets it."
    links: ["s -> c", "c -> b", "b ~> j"]
    hot: [j]
  - title: "Get faster"
    text: "What's run often is translated by the JVM **into real machine code**, while it's running. That's called JIT, just in time."
    links: ["s -> c", "c -> b", "b -> j"]
    hot: [j]
:::

## The first program

```java
public class Main {
    public static void main(String[] args) {
        int bill = 250;
        System.out.println("Bill: ₹" + bill);
    }
}
Main.main(new String[0]);          // Bill: ₹250
```

(The last line isn't part of it. It only starts the program here.) In a terminal, for a single file, one command's enough: `java Main.java`. It translates and runs.

Since Java 25, small programs may do without the frame:

```text
void main() {
    IO.println("Bill: ₹250");
}
```

It's meant for learning and small scripts. In real projects you'll keep seeing the long form.

For trying things out there's `jshell`: type a line, see the result at once, without a file.

:::quiz
questions:
  - q: "You translate on a Mac and copy the .class file onto a Linux server. What happens?"
    options: ["You have to translate again", "It runs only on Macs", "It gets converted", "It runs, provided the JVM there is new enough"]
    answer: 4
    why: "Bytecode doesn't know an operating system. But a file translated for Java 25 doesn't run on a Java 21 JVM (UnsupportedClassVersionError). The other way round it does."
  - q: "`int bill = \"250\";` When do you notice the mistake?"
    options: ["When the customer pays", "At the start", "When translating: javac refuses", "Never"]
    answer: 3
    why: "That's the main advantage of a statically typed language. The bigger the project, the more it's worth."
:::

## Slow start, fast afterwards

A cook who prepares the same dish a thousand times a day no longer reads the card. The JVM **watches** what's run often, and translates exactly that into machine code, matched to what it has observed.

:::compare
title: What that means for you
tabs:
  - label: A server that runs for weeks
    text: |
      Ideal. After a minute or so it's warm and really fast.
  - label: A small command
    text: |
      A tenth of a second goes on starting. For a tool that's called a thousand times, noticeable.
  - label: Measuring
    text: |
      Measure one method once with a stopwatch and you're measuring the cold phase. For real measurements there's JMH.
:::

## Which version?

A new Java comes out every six months. Every two years one of them is an **LTS** version (long-term support), which gets updates for years: 17, 21, **25**.

:::sort
prompt: Which one do you take?
buckets: [An LTS version, The newest one]
items:
  - {text: "A new project at work", into: An LTS version, why: "25, if your libraries support it. Otherwise 21."}
  - {text: "Trying out new language features at the weekend", into: The newest one, why: "That's what they're for."}
  - {text: "A bank that upgrades every three years", into: An LTS version, why: "From LTS to LTS."}
:::

The JDK itself exists from several makers: Eclipse Temurin, Amazon Corretto, Azul, Oracle and others. They're built from the same source. Temurin is a good free default.

## The build tool

A real project has 300 files and 80 libraries. Nobody types that into `javac`. **Maven** and **Gradle** do it:

:::order
prompt: "What happens with `./mvnw verify`?"
items:
  - "Download libraries that are missing"
  - "Translate your code"
  - "Translate the tests and run them"
  - "Pack everything into a .jar file"
  - "Run integration tests"
why: "A .jar is a zip file full of .class files. `./mvnw` (the wrapper) also fetches the right Maven version, so that everybody has the same one."
:::

:::cards
title: Tools from the JDK that you should know by name
items:
  - {front: "`jshell`", back: "Try things out, line by line."}
  - {front: "`jcmd`", back: "Ask a running JVM: what are the threads doing, what's in memory?"}
  - {front: "`jdeps`", back: "What does this .jar depend on?"}
  - {front: "`jlink`", back: "Build a small Java runtime with only what your program needs."}
:::

:::note
kind: tip
title: Take an IDE
text: "IntelliJ IDEA (there's a free edition) or VS Code with the Java extension. They show type errors while you're typing, rename safely across 300 files, and start tests with a click. In Java the IDE helps more than in most languages, because the types are known."
:::

:::video
youtube_id: 0vvCgTM-tLI
title: "What is JDK, JVM, JRE, javac, Byte code, JIT ? Complete Execution Process !"
channel: Engineering Digest
minutes: 12
why: "The whole way from file to machine code, drawn step by step."
:::

:::think
prompt: |
  A colleague says: "Java's slow, I've tried it out: Hello World takes 80 ms, in C it takes 1 ms." What's right about it, and what do you reply?
answer: |
  What's right: the start is slower. The JVM reserves memory, starts helper threads, loads several hundred classes. For a program that prints one line, that's nearly all the time.

  But it measures the **start**, not the **speed**. A server starts once and then answers questions for four weeks. Compared with that, 80 ms or even 5 seconds are nothing. And once it's warm, compiled Java code often comes close to C, because the JIT optimises for exactly what's really happening.

  When is the start important? With command-line tools, and with functions in the cloud that are started anew for every request. For that there are answers: an ahead-of-time cache (since Java 24), or GraalVM Native Image, which builds a finished machine programme.

  The general lesson: a measurement answers exactly the question it measures. "How fast is Hello World?" is almost never the question you have.
:::
