## The path from source to process

Every Java program is a set of classes. `javac` compiles each to bytecode, a compact instruction set for a virtual machine. `java` starts that machine, which loads classes on first use, verifies that the bytecode is safe, and interprets it. A profiler inside the JVM watches which methods are hot and compiles them to native code, inlining small calls and specialising for the types it has actually seen.

`public static void main(String[] args)` is the classic entry point. Since Java 25 a small program can omit the class and `static`, which is handy for scripts, but production code still uses the full form. Java 11 and later can also run a single source file directly: `java Main.java`.

## The tools you will use

- **JDK** builds: `javac`, `jar`, `jshell` (a REPL), `jcmd`, `jfr`.
- **Build tools:** Maven or Gradle resolve dependencies, compile, test and package.
- **IDE:** IntelliJ IDEA is the common choice; learn its debugger early.

## Reading a stack trace

A trace lists frames from the failure outwards. Read the exception type and message, then the first line that is in your own code. In wrapped errors, the deepest `Caused by` is usually the real problem.

## Decisions and trade-offs

- **Which version?** Pick a long-term-support release and plan the next upgrade before you need it. Staying several versions behind means a harder jump later.
- **Which distribution?** OpenJDK builds from Eclipse Temurin, Amazon Corretto, Azul Zulu, Oracle and others are largely interchangeable; they differ in support terms and patch timing.
- **JIT or native image?** Ahead-of-time compilation with GraalVM starts far faster and uses less memory, but builds are slower, some reflection needs configuration and peak throughput can be lower. Choose it for command-line tools and functions, not by default.

## How it fails

- `UnsupportedClassVersionError`: compiled for a newer Java than the one running it. Set the compiler's `--release` to match production.
- `NoClassDefFoundError` or `NoSuchMethodError` at run time: two versions of a library on the classpath. Inspect the dependency tree.
- Slow first requests after a deploy, which can trip timeouts and health checks.

## In production

Run the same major version in development, CI and production. Put the version, the commit and the start time in a health or info endpoint so an on-call engineer can tell what is running. Patch the JDK as routinely as any dependency: it has security fixes every quarter.

## At large companies

A 2023 talk on Java at Netflix (see Further reading) reported about 2,800 Java applications, an OpenJDK distribution from Azul, Gradle and IntelliJ, and a 20% drop in CPU use after moving from Java 8 to 17, mostly from a better garbage collector. The lesson for you: the platform version is a performance decision, not only housekeeping.
