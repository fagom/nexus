## Going deeper

Three built-in loaders (bootstrap, platform, application) delegate upwards, and frameworks add their own for plugins or reloading. A class is identified by its name and its loader. Tiered compilation starts with the interpreter, then a fast compiler that gathers profiles, then the optimising one. A call site that sees one type is inlined; one that sees many stays virtual. On-stack replacement compiles a long loop while it runs.

## Harder questions, answered

**Why does class metadata grow on each redeploy?** Something outside still references the old loader, such as a thread local or a driver registration, so none of its classes can be unloaded.

**How do you cut start-up time?** Do less at start-up, use class data sharing, or compile ahead of time with a native image, trading build time and some dynamic features.

## A worked example

```java
class Settings {
    static final Map<String, String> VALUES = load();   // runs on first use

    private static Map<String, String> load() { ... }
}
```

The map is loaded when the class is first initialised, not when the program starts. The JVM guarantees this happens once even with many threads, which makes a static holder class the simplest safe lazy singleton. If `load` throws, the class is marked broken for the rest of the process.

To watch compilation and loading, run with `-Xlog:class+load` or `-XX:+PrintCompilation`. To measure code, use JMH: it warms up, runs forks and stops the compiler from deleting a result nobody uses.

## Common mistakes

- Timing one iteration and drawing conclusions from interpreted code.
- Sending full traffic to a freshly started instance, then seeing a latency spike.
- Two versions of a library on the classpath, so which class loads depends on order.
- Heavy work or network calls in static initialisers.
- Holding references that stop a class loader being collected in servers that redeploy, filling metaspace.

## What interviewers probe

Describe the delegation model: a loader asks its parent before looking itself, so application code cannot replace `java.lang.String`. Distinguish `ClassNotFoundException`, a failed explicit lookup by name, from `NoClassDefFoundError`, a class that was present at compile time and cannot be used now. On the compiler side, mention inlining, escape analysis, which can avoid heap allocation for objects that never leave a method, and deoptimisation. Then give the practical consequence: warm up before taking traffic, and consider class data sharing or native images when start-up matters.

## Check yourself

**Why can Java be faster than ahead-of-time compiled code in places?** The compiler sees the actual behaviour and can optimise for it, then undo the decision if behaviour changes.

**What identifies a class at run time?** Its full name together with its class loader. The same bytes loaded by two loaders are two different types, which explains puzzling cast errors in plugin systems.

## Practice

Run a small loop with `-XX:+PrintCompilation` and watch your method appear at a low tier and later at a higher one. Time the first hundred iterations and the last hundred. Then add a static initialiser that prints a message, reference a constant from the class, and see that a compile-time constant does not trigger initialisation while calling a method does.

These experiments give you concrete statements to make about warm-up and laziness, which sound far stronger than recited definitions. Mention them when asked how you know.

## In one minute

Classes load and initialise on first use. Code is interpreted, then compiled as it proves hot, with speculation that can be undone. So warm up before measuring or serving full load, and read the first initialisation error, not the later ones.

Both facts affect deployments.

Plan releases around this.
